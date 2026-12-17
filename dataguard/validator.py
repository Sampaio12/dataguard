
"""Core validation engine."""
from __future__ import annotations
import math, re
from dataclasses import dataclass, field
from .checks import is_null, check_type
from .loader import load_dataset

ERROR="ERROR"; WARNING="WARNING"

@dataclass
class Issue:
    severity: str; code: str; column: str | None; row: int | None; message: str
    def to_dict(self): return vars(self).copy()

@dataclass
class ValidationResult:
    issues: list = field(default_factory=list)
    rows_checked: int = 0
    columns_checked: int = 0
    stats: dict = field(default_factory=dict)
    @property
    def errors(self): return [i for i in self.issues if i.severity==ERROR]
    @property
    def warnings(self): return [i for i in self.issues if i.severity==WARNING]
    @property
    def passed(self): return len(self.errors)==0
    @property
    def score(self):
        if self.rows_checked==0: return 100 if not self.errors else 0
        penalty = len(self.errors)*2 + len(self.warnings)*0.5
        return max(0, round(100 - penalty, 1))
    def to_dict(self):
        return {"passed":self.passed,"score":self.score,"rows_checked":self.rows_checked,
                "columns_checked":self.columns_checked,"error_count":len(self.errors),
                "warning_count":len(self.warnings),"issues":[i.to_dict() for i in self.issues],"stats":self.stats}

def compute_stats(columns, rows):
    stats={}
    for col in columns:
        vals=[r.get(col) for r in rows]
        present=[v for v in vals if not is_null(v)]
        entry={"nulls":len(vals)-len(present),"null_pct":round(100*(len(vals)-len(present))/len(vals),2) if vals else 0.0,
               "distinct":len(set(map(str,present)))}
        nums=[]
        for v in present:
            try:
                fv=float(str(v))
                if math.isfinite(fv): nums.append(fv)
            except (ValueError,TypeError): pass
        if nums and len(nums)==len(present):
            entry.update({"min":min(nums),"max":max(nums),"mean":round(sum(nums)/len(nums),4)})
        stats[col]=entry
    return stats

def _allowed_match(v, conv, allowed):
    if v in allowed or conv in allowed: return True
    if isinstance(conv, bool):
        return any(isinstance(a,str) and a.strip().lower()==str(conv).lower() for a in allowed)
    return str(v) in [str(a) for a in allowed]

def validate_rows(columns, rows, schema):
    result=ValidationResult(rows_checked=len(rows), columns_checked=len(columns))
    result.stats=compute_stats(columns, rows)
    add=result.issues.append
    if len(rows)==0:
        add(Issue(WARNING,"empty_dataset",None,None,"dataset has no rows"))
    # row count bounds
    if schema.min_rows is not None and len(rows)<schema.min_rows:
        add(Issue(ERROR,"too_few_rows",None,None,f"dataset has {len(rows)} rows, minimum is {schema.min_rows}"))
    if schema.max_rows is not None and len(rows)>schema.max_rows:
        add(Issue(ERROR,"too_many_rows",None,None,f"dataset has {len(rows)} rows, maximum is {schema.max_rows}"))
    # columns
    for rule in schema.columns:
        if rule.required and rule.name not in columns:
            add(Issue(ERROR,"missing_column",rule.name,None,f"required column '{rule.name}' is missing"))
    if not schema.allow_extra_columns:
        for col in columns:
            if schema.column(col) is None:
                add(Issue(WARNING,"extra_column",col,None,f"column '{col}' is not in the schema"))
    # duplicate full rows
    seen={}
    for idx,row in enumerate(rows,1):
        key=tuple(str(row.get(c)) for c in columns)
        if key in seen: add(Issue(WARNING,"duplicate_row",None,idx,f"row duplicates row {seen[key]}"))
        else: seen[key]=idx
    # unique_together
    for group in schema.unique_together:
        if not isinstance(group,(list,tuple)): continue
        seen={}
        for idx,row in enumerate(rows,1):
            key=tuple(str(row.get(c)) for c in group)
            if key in seen: add(Issue(ERROR,"duplicate_key",",".join(group),idx,f"combination {group} duplicates row {seen[key]}"))
            else: seen[key]=idx
    # per column
    for rule in schema.columns:
        if rule.name not in columns: continue
        seen_vals={}
        pattern=re.compile(rule.pattern) if rule.pattern else None
        for idx,row in enumerate(rows,1):
            v=row.get(rule.name)
            if is_null(v):
                if not rule.nullable:
                    add(Issue(ERROR,"null_value",rule.name,idx,f"column '{rule.name}' must not be null"))
                continue
            ok, conv = check_type(v, rule.type)
            if not ok:
                add(Issue(ERROR,"type_error",rule.name,idx,f"value {v!r} is not a valid {rule.type}"))
                continue
            if rule.unique:
                k=str(v)
                if k in seen_vals: add(Issue(ERROR,"duplicate_value",rule.name,idx,f"value {v!r} duplicates row {seen_vals[k]}"))
                else: seen_vals[k]=idx
            if isinstance(conv,(int,float)) and not isinstance(conv,bool):
                if rule.min is not None and conv<rule.min: add(Issue(ERROR,"below_min",rule.name,idx,f"value {conv} < min {rule.min}"))
                if rule.max is not None and conv>rule.max: add(Issue(ERROR,"above_max",rule.name,idx,f"value {conv} > max {rule.max}"))
            s=str(v)
            if rule.min_length is not None and len(s)<rule.min_length: add(Issue(ERROR,"too_short",rule.name,idx,f"length {len(s)} < min_length {rule.min_length}"))
            if rule.max_length is not None and len(s)>rule.max_length: add(Issue(ERROR,"too_long",rule.name,idx,f"length {len(s)} > max_length {rule.max_length}"))
            if pattern and not pattern.search(s): add(Issue(ERROR,"pattern_mismatch",rule.name,idx,f"value {v!r} does not match pattern {rule.pattern!r}"))
            if rule.allowed is not None and not _allowed_match(v, conv, rule.allowed):
                add(Issue(ERROR,"not_allowed",rule.name,idx,f"value {v!r} not in allowed values {rule.allowed}"))
    return result

def validate_dataset(path, schema):
    columns, rows = load_dataset(path)
    return validate_rows(columns, rows, schema)
