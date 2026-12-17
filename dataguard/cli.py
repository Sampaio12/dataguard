
"""Command line interface: validate / inspect / sample-schema."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from .loader import load_dataset, LoadError
from .schema import load_schema, infer_schema
from .validator import validate_rows
from . import report as report_mod

SAMPLE_SCHEMA={"columns":[
 {"name":"id","type":"int","required":True,"nullable":False,"unique":True},
 {"name":"name","type":"string","required":True,"nullable":False,"min_length":2},
 {"name":"email","type":"email","required":True,"nullable":False},
 {"name":"age","type":"int","min":0,"max":130},
 {"name":"status","type":"string","allowed":["active","inactive","pending"]}],
 "allow_extra_columns":False,"min_rows":1}

def build_parser():
    p=argparse.ArgumentParser(prog="dataguard", description="Validate CSV/JSON datasets against a schema and report data-quality issues.")
    p.add_argument("--version", action="store_true", help="print version and exit")
    sub=p.add_subparsers(dest="command")
    v=sub.add_parser("validate", help="validate a dataset against a schema")
    v.add_argument("dataset"); v.add_argument("--schema", required=True)
    v.add_argument("--format", choices=["text","json","html"], default="text")
    v.add_argument("--output", help="write report to this file instead of stdout")
    v.add_argument("--fail-on-warning", action="store_true")
    i=sub.add_parser("inspect", help="infer a schema from a dataset")
    i.add_argument("dataset"); i.add_argument("--output", help="write inferred schema JSON to this file")
    s=sub.add_parser("sample-schema", help="print a sample schema")
    s.add_argument("--output")
    return p

def _emit(text, output):
    if output: Path(output).write_text(text, encoding="utf-8"); print(f"Report written to {output}")
    else: print(text, end="" if text.endswith("\n") else "\n")

def main(argv=None):
    from . import __version__
    parser=build_parser(); args=parser.parse_args(argv)
    if args.version: print(f"dataguard {__version__}"); return 0
    if not args.command: parser.print_help(); return 2
    try:
        if args.command=="sample-schema":
            _emit(json.dumps(SAMPLE_SCHEMA, indent=2)+"\n", args.output); return 0
        if args.command=="inspect":
            columns, rows = load_dataset(args.dataset)
            schema=infer_schema(rows, columns)
            _emit(json.dumps(schema.to_dict(), indent=2)+"\n", args.output); return 0
        if args.command=="validate":
            schema=load_schema(args.schema)
            columns, rows = load_dataset(args.dataset)
            result=validate_rows(columns, rows, schema)
            text={"text":report_mod.to_text,"json":report_mod.to_json,"html":report_mod.to_html}[args.format](result)
            _emit(text, args.output)
            if not result.passed: return 1
            if args.fail_on_warning and result.warnings: return 1
            return 0
    except (LoadError, ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr); return 2
    return 2

if __name__=="__main__": sys.exit(main())
