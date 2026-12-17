"""Demo: validate the good and the bad sample datasets."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dataguard.schema import load_schema
from dataguard.validator import validate_dataset
from dataguard.report import to_text

base = Path(__file__).parent
schema = load_schema(base / "schema.json")
for name in ("customers.csv", "customers-bad.csv"):
    print(f"===== {name} =====")
    print(to_text(validate_dataset(base / name, schema)))
