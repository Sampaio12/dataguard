# DataGuard

**Catch bad data before it breaks your reports, imports and pipelines.**

![DataGuard validating a sample dataset](docs/demo-output.png)

DataGuard is a zero-dependency Python tool that validates **CSV, JSON and JSON Lines**
datasets against a simple JSON schema and tells you exactly what is wrong — which row,
which column, which rule — with a quality score, per-column statistics and reports in
text, JSON or HTML. It runs anywhere Python 3.10+ runs, offline, and its exit codes
(`0` = pass, `1` = data problems, `2` = usage/IO error) make it drop straight into CI.

## Who is it for?

- Data analysts and engineers who receive CSV/JSON files from partners, clients or exports.
- Backend developers who import spreadsheets or feeds and are tired of silent bad rows.
- QA and DevOps teams who want a data-quality gate in CI before a dataset ships.

## Install

```bash
git clone https://github.com/Sampaio12/dataguard.git
cd dataguard
python3 -m dataguard --version   # no installation or dependencies required
# optional: pip install .
```

## Quick start

```bash
# 1. Infer a schema from your data (then edit it)
python3 -m dataguard inspect examples/customers.csv

# 2. Validate against a schema
python3 -m dataguard validate examples/customers.csv --schema examples/schema.json
# DataGuard report — Rows checked: 4, Score: 100.0/100, Result: PASS

python3 -m dataguard validate examples/customers-bad.csv --schema examples/schema.json
# ERROR duplicate_value [id] (row 2): value '1' duplicates row 1
# ERROR null_value [name] (row 2): column 'name' must not be null
# ERROR type_error [email] (row 2): value 'not-an-email' is not a valid email
# ERROR above_max [age] (row 2): value 250 > max 130
# ERROR not_allowed [status] (row 2): value 'unknown' not in allowed values [...]
# Result: FAIL (exit code 1)

# 3. Reports for humans and machines
python3 -m dataguard validate data.csv --schema schema.json --format html --output report.html
python3 -m dataguard validate data.csv --schema schema.json --format json --output report.json

# 4. Print a starter schema
python3 -m dataguard sample-schema
```

## Schema format

```json
{
  "columns": [
    {"name": "id", "type": "int", "required": true, "nullable": false, "unique": true},
    {"name": "email", "type": "email", "required": true, "nullable": false},
    {"name": "age", "type": "int", "min": 0, "max": 130},
    {"name": "status", "type": "string", "allowed": ["active", "inactive", "pending"]}
  ],
  "allow_extra_columns": false,
  "unique_together": [["first_name", "last_name"]],
  "min_rows": 1
}
```

Column rule fields: `type` (`string|int|float|bool|date|email|url`), `required`
(column must exist), `nullable` (values may be empty), `unique`, `min`/`max` (numeric),
`min_length`/`max_length`, `pattern` (regex *search* — anchor with `^...$` for a full match), `allowed` (value whitelist). Schema files are strictly validated: unknown keys, wrong types, invalid regexes and malformed `unique_together` are rejected with a clean error (exit 2), never a traceback.

## What it checks

- Missing required columns, unexpected extra columns (warning), row-count bounds
- Null values in non-nullable columns
- Type errors (int, float, bool, date, email, URL)
- Numeric ranges, string lengths, regex patterns, allowed-value lists
- Duplicate values in unique columns, duplicate full rows, duplicate `unique_together` key combinations
- Per-column statistics: nulls and %, distinct values, min/max/mean for numeric columns
- Quality score (100 minus weighted errors/warnings)

## Library use

```python
from dataguard.schema import load_schema
from dataguard.validator import validate_dataset

result = validate_dataset("customers.csv", load_schema("schema.json"))
print(result.passed, result.score)
for issue in result.errors:
    print(issue.row, issue.column, issue.code, issue.message)
```

## Security notes

- Everything runs locally and offline; no dataset leaves your machine.
- HTML reports escape every dataset-derived value (a `<script>` in your data stays text).
- No credentials, tokens or third-party data are read, stored or logged.

## Project structure

```
dataguard/   loader.py (CSV/JSON/JSONL) · schema.py · checks.py · validator.py · report.py · cli.py
tests/       39 unittest tests (stdlib only)
examples/    customers.csv (good), customers-bad.csv (5 planted errors), schema.json, demo.py
docs/        demo-output.png (real output captured from the bad sample)
TESTES.md    full test matrix (PT-BR) with expected/obtained results and evidence
```

## Known limitations (declared, not hidden)

- Whole file is loaded into memory — designed for files up to a few hundred MB, not streaming big data.
- Ragged CSV rows (more/fewer fields than the header) and duplicate header names are rejected with an explicit error instead of silently dropping data.
- CSV dialect is sniffed from the first 4 KB; exotic delimiters may need a standard `, ; \t |`.
- Dates accept `YYYY-MM-DD`, `DD/MM/YYYY`, `YYYY/MM/DD` and `YYYY-MM-DDTHH:MM:SS`.

## Contributing

Issues and pull requests are welcome: keep the zero-dependency rule, add a test for every
new check, and update `TESTES.md`. Run tests with `python3 -m unittest discover -s tests`.

## License

MIT — © 2026 Marcelo Sampaio. See [LICENSE](LICENSE).
