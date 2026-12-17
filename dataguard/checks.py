
"""Value-level type checks."""
from __future__ import annotations
import math, re
from datetime import date, datetime
from urllib.parse import urlparse

EMAIL_RE=re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def is_null(v): return v is None or (isinstance(v,str) and v.strip()=="")
def check_type(value, type_name):
    """Return (ok, converted_value_or_None)."""
    s=str(value).strip()
    try:
        if type_name=="string": return True, s
        if type_name=="int":
            if "." in s or "_" in s: return False, None
            return True, int(s)
        if type_name=="float":
            if "_" in s: return False, None
            v=float(s)
            return (True, v) if math.isfinite(v) else (False, None)
        if type_name=="bool":
            low=s.lower()
            if low in ("true","yes","1"): return True, True
            if low in ("false","no","0"): return True, False
            return False, None
        if type_name=="date":
            for fmt in ("%Y-%m-%d","%d/%m/%Y","%Y/%m/%d","%Y-%m-%dT%H:%M:%S"):
                try: return True, datetime.strptime(s,fmt).date()
                except ValueError: pass
            return False, None
        if type_name=="email": return (True,s) if EMAIL_RE.match(s) else (False,None)
        if type_name=="url":
            p=urlparse(s); return (True,s) if p.scheme in ("http","https") and bool(p.netloc) else (False,None)
    except (ValueError,TypeError): return False, None
    return False, None
