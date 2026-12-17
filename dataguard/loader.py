
"""Load CSV, JSON array and JSON Lines datasets into list-of-dict rows."""
from __future__ import annotations
import csv, json
from pathlib import Path

class LoadError(Exception): pass

def load_dataset(path):
    p=Path(path)
    if not p.is_file(): raise LoadError(f"file not found: {path}")
    suffix=p.suffix.lower()
    if suffix==".csv": return load_csv(p)
    if suffix in (".json",".jsonl",".ndjson"): return load_json(p)
    # sniff by first non-space char
    text=p.read_text(encoding="utf-8", errors="strict")
    return load_json_text(text) if text.lstrip()[:1] in "[{" else load_csv(p)

def load_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        try: dialect=csv.Sniffer().sniff(f.read(4096), delimiters=",;\t|")
        except csv.Error: dialect=csv.excel
        f.seek(0)
        reader=csv.DictReader(f, dialect=dialect)
        if reader.fieldnames is None: raise LoadError("CSV has no header row")
        columns=[c.strip() for c in reader.fieldnames]
        if len(columns)!=len(set(columns)): raise LoadError(f"duplicate column names in CSV header: {columns}")
        rows=[]
        for lineno, raw in enumerate(reader, 2):
            if None in raw: raise LoadError(f"CSV line {lineno} has more fields than the header")
            if any(v is None for v in raw.values()): raise LoadError(f"CSV line {lineno} has fewer fields than the header")
            row={}
            for k,v in raw.items():
                row[k.strip()] = v.strip() if isinstance(v,str) else v
            rows.append(row)
    return columns, rows

def load_json(path):
    return load_json_text(Path(path).read_text(encoding="utf-8-sig"))

def load_json_text(text):
    text=text.strip()
    if not text: raise LoadError("empty file")
    if text.startswith("["):
        try: data=json.loads(text)
        except json.JSONDecodeError as e: raise LoadError(f"invalid JSON: {e}") from e
        if not isinstance(data,list): raise LoadError("JSON root must be an array of objects")
        rows=[]
        for i,item in enumerate(data):
            if not isinstance(item,dict): raise LoadError(f"JSON item {i} is not an object")
            rows.append(item)
    else:
        rows=[]
        for i,line in enumerate(text.splitlines(),1):
            if not line.strip(): continue
            try: item=json.loads(line)
            except json.JSONDecodeError as e: raise LoadError(f"invalid JSON on line {i}: {e}") from e
            if not isinstance(item,dict): raise LoadError(f"JSON line {i} is not an object")
            rows.append(item)
    columns=[]
    for r in rows:
        for k in r:
            if k not in columns: columns.append(k)
    return columns, rows
