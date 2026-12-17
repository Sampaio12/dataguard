
"""Schema definition, loading and inference."""
from __future__ import annotations
import json, re
from dataclasses import dataclass, field
from pathlib import Path

VALID_TYPES = {"string","int","float","bool","date","email","url"}

@dataclass
class ColumnRule:
    name: str
    type: str = "string"
    required: bool = False
    nullable: bool = True
    unique: bool = False
    min: float | None = None
    max: float | None = None
    min_length: int | None = None
    max_length: int | None = None
    pattern: str | None = None
    allowed: list | None = None

    def __post_init__(self):
        if self.type not in VALID_TYPES:
            raise ValueError(f"invalid type {self.type!r} for column {self.name!r}; valid: {sorted(VALID_TYPES)}")
        for flag in ("required","nullable","unique"):
            if not isinstance(getattr(self, flag), bool):
                raise ValueError(f"'{flag}' for column {self.name!r} must be a boolean")
        for num in ("min","max"):
            v=getattr(self, num)
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int,float))):
                raise ValueError(f"'{num}' for column {self.name!r} must be a number")
        for num in ("min_length","max_length"):
            v=getattr(self, num)
            if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 0):
                raise ValueError(f"'{num}' for column {self.name!r} must be a non-negative integer")
        if self.allowed is not None and not isinstance(self.allowed, list):
            raise ValueError(f"'allowed' for column {self.name!r} must be a list")
        if self.pattern is not None:
            if not isinstance(self.pattern, str):
                raise ValueError(f"'pattern' for column {self.name!r} must be a string")
            try: re.compile(self.pattern)
            except re.error as e: raise ValueError(f"invalid regex pattern for column {self.name!r}: {e}") from e
        if self.min is not None and self.max is not None and self.min > self.max:
            raise ValueError(f"min > max for column {self.name!r}")
        if self.min_length is not None and self.max_length is not None and self.min_length > self.max_length:
            raise ValueError(f"min_length > max_length for column {self.name!r}")

    @classmethod
    def from_dict(cls, d):
        if not isinstance(d, dict) or "name" not in d:
            raise ValueError("each column rule must be an object with a 'name'")
        allowed_keys = {"name","type","required","nullable","unique","min","max","min_length","max_length","pattern","allowed"}
        unknown = set(d) - allowed_keys
        if unknown:
            raise ValueError(f"unknown keys for column {d.get('name')!r}: {sorted(unknown)}")
        return cls(**d)

    def to_dict(self):
        return {k:v for k,v in vars(self).items() if v is not None and v is not False or k in ("name","type","required","nullable","unique")}

@dataclass
class Schema:
    columns: list = field(default_factory=list)
    allow_extra_columns: bool = False
    unique_together: list = field(default_factory=list)
    min_rows: int | None = None
    max_rows: int | None = None

    def column(self, name):
        for c in self.columns:
            if c.name == name: return c
        return None
    def names(self): return [c.name for c in self.columns]
    @classmethod
    def from_dict(cls, d):
        if not isinstance(d, dict): raise ValueError("schema must be a JSON object")
        unknown_top = set(d) - {"columns","allow_extra_columns","unique_together","min_rows","max_rows"}
        if unknown_top: raise ValueError(f"unknown top-level schema keys: {sorted(unknown_top)}")
        if "allow_extra_columns" in d and not isinstance(d["allow_extra_columns"], bool):
            raise ValueError("'allow_extra_columns' must be a boolean")
        for num in ("min_rows","max_rows"):
            v=d.get(num)
            if v is not None and (isinstance(v, bool) or not isinstance(v, int) or v < 0):
                raise ValueError(f"'{num}' must be a non-negative integer")
        ut=d.get("unique_together",[])
        if not isinstance(ut, list) or any(not isinstance(g,(list,tuple)) or not g or any(not isinstance(c,str) for c in g) for g in ut):
            raise ValueError("'unique_together' must be a list of non-empty lists of column names")
        cols = [ColumnRule.from_dict(c) for c in d.get("columns",[])]
        if not cols: raise ValueError("schema must define at least one column")
        names=[c.name for c in cols]
        if len(names)!=len(set(names)): raise ValueError("duplicate column names in schema")
        return cls(columns=cols, allow_extra_columns=bool(d.get("allow_extra_columns",False)),
                   unique_together=list(d.get("unique_together",[])),
                   min_rows=d.get("min_rows"), max_rows=d.get("max_rows"))
    def to_dict(self):
        return {"columns":[c.to_dict() for c in self.columns],"allow_extra_columns":self.allow_extra_columns,
                "unique_together":self.unique_together,"min_rows":self.min_rows,"max_rows":self.max_rows}

def load_schema(path):
    text = Path(path).read_text(encoding="utf-8")
    try: data=json.loads(text)
    except json.JSONDecodeError as e: raise ValueError(f"invalid JSON in schema file: {e}") from e
    return Schema.from_dict(data)

def infer_schema(rows, columns):
    """Infer a schema from parsed rows (list of dicts of strings/values)."""
    rules=[]
    for col in columns:
        values=[r.get(col) for r in rows]
        present=[v for v in values if v not in (None,"")]
        inferred="string"
        if present and all(_is_int(v) for v in present): inferred="int"
        elif present and all(_is_float(v) for v in present): inferred="float"
        elif present and all(str(v).lower() in ("true","false","yes","no","0","1") for v in present): inferred="bool"
        elif present and all("@" in str(v) and "." in str(v).split("@")[-1] for v in present): inferred="email"
        rules.append(ColumnRule(name=col, type=inferred, required=bool(values) and len(present)==len(values), nullable=not values or len(present)!=len(values), unique=False))
    return Schema(columns=rules)

def _is_int(v):
    try: int(str(v)); return "." not in str(v)
    except (ValueError,TypeError): return False
def _is_float(v):
    try: float(str(v)); return True
    except (ValueError,TypeError): return False
