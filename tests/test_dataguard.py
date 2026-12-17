
import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dataguard.schema import Schema, ColumnRule, load_schema, infer_schema
from dataguard.loader import load_dataset, LoadError
from dataguard.validator import validate_rows, validate_dataset
from dataguard.checks import check_type
from dataguard.report import to_text, to_json, to_html
from dataguard.cli import main

def schema(**kw):
    base={"columns":[{"name":"id","type":"int","required":True,"nullable":False,"unique":True},
                     {"name":"email","type":"email","required":True,"nullable":False},
                     {"name":"age","type":"int","min":0,"max":130},
                     {"name":"status","type":"string","allowed":["active","inactive"]}]}
    base.update(kw); return Schema.from_dict(base)

GOOD=[{"id":"1","email":"a@x.com","age":"30","status":"active"},{"id":"2","email":"b@x.com","age":"40","status":"inactive"}]
COLS=["id","email","age","status"]

class TestTypes(unittest.TestCase):
    def test_int_ok(self): self.assertTrue(check_type("42","int")[0])
    def test_int_rejects_float(self): self.assertFalse(check_type("4.2","int")[0])
    def test_float_ok(self): self.assertTrue(check_type("4.2","float")[0])
    def test_bool_variants(self):
        self.assertEqual(check_type("yes","bool"),(True,True)); self.assertEqual(check_type("no","bool"),(True,False)); self.assertFalse(check_type("maybe","bool")[0])
    def test_date_ok_and_bad(self): self.assertTrue(check_type("2026-01-31","date")[0]); self.assertFalse(check_type("2026-13-01","date")[0])
    def test_email(self): self.assertTrue(check_type("a@b.co","email")[0]); self.assertFalse(check_type("nope","email")[0])
    def test_url(self): self.assertTrue(check_type("https://example.com/x","url")[0]); self.assertFalse(check_type("ftp://x.com","url")[0]); self.assertFalse(check_type("example.com","url")[0])

class TestValidation(unittest.TestCase):
    def test_good_passes(self):
        r=validate_rows(COLS,GOOD,schema()); self.assertTrue(r.passed, r.issues); self.assertEqual(r.score,100)
    def test_duplicate_unique(self):
        rows=[dict(GOOD[0]),dict(GOOD[0])]; r=validate_rows(COLS,rows,schema())
        self.assertIn("duplicate_value",[i.code for i in r.issues])
    def test_null_not_allowed(self):
        rows=[{"id":"","email":"a@x.com","age":"1","status":"active"}]; r=validate_rows(COLS,rows,schema())
        self.assertIn("null_value",[i.code for i in r.issues])
    def test_type_error(self):
        rows=[{"id":"abc","email":"a@x.com","age":"1","status":"active"}]; r=validate_rows(COLS,rows,schema())
        self.assertIn("type_error",[i.code for i in r.issues])
    def test_range(self):
        rows=[{"id":"1","email":"a@x.com","age":"999","status":"active"}]; r=validate_rows(COLS,rows,schema())
        self.assertIn("above_max",[i.code for i in r.issues])
    def test_allowed(self):
        rows=[{"id":"1","email":"a@x.com","age":"9","status":"banned"}]; r=validate_rows(COLS,rows,schema())
        self.assertIn("not_allowed",[i.code for i in r.issues])
    def test_missing_column(self):
        r=validate_rows(["id"],[{"id":"1"}],schema()); self.assertIn("missing_column",[i.code for i in r.issues])
    def test_extra_column_warning(self):
        rows=[dict(GOOD[0], extra="x")]; r=validate_rows(COLS+["extra"],rows,schema())
        self.assertIn("extra_column",[i.code for i in r.issues]); self.assertTrue(r.passed)  # warning only
    def test_duplicate_row_warning(self):
        # distinct ids avoid unique error; identical other fields but full-row key includes id, so craft same full row via non-unique schema
        s=Schema.from_dict({"columns":[{"name":"a","type":"string"}]})
        r=validate_rows(["a"],[{"a":"x"},{"a":"x"}],s); self.assertIn("duplicate_row",[i.code for i in r.issues])
    def test_unique_together(self):
        s=Schema.from_dict({"columns":[{"name":"a","type":"string"},{"name":"b","type":"string"}],"unique_together":[["a","b"]]})
        r=validate_rows(["a","b"],[{"a":"1","b":"2"},{"a":"1","b":"2"}],s); self.assertIn("duplicate_key",[i.code for i in r.issues])
    def test_min_rows(self):
        r=validate_rows(COLS,[],schema(min_rows=5)); self.assertIn("too_few_rows",[i.code for i in r.issues])
    def test_pattern_and_length(self):
        s=Schema.from_dict({"columns":[{"name":"code","type":"string","pattern":"^[A-Z]{3}$","min_length":3,"max_length":3}]})
        r=validate_rows(["code"],[{"code":"ab"}],s); codes=[i.code for i in r.issues]
        self.assertIn("pattern_mismatch",codes); self.assertIn("too_short",codes)
    def test_stats(self):
        r=validate_rows(COLS,GOOD,schema()); self.assertEqual(r.stats["age"]["min"],30.0); self.assertEqual(r.stats["age"]["mean"],35.0)

class TestLoadersAndSchema(unittest.TestCase):
    def test_csv_and_jsonl(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.csv"; p.write_text("id,email\n1,a@x.com\n")
            cols,rows=load_dataset(p); self.assertEqual(cols,["id","email"]); self.assertEqual(rows[0]["id"],"1")
            p2=Path(d)/"b.jsonl"; p2.write_text('{"id":1}\n{"id":2}\n')
            cols,rows=load_dataset(p2); self.assertEqual(len(rows),2)
            p3=Path(d)/"c.json"; p3.write_text('[{"id":1},{"id":2,"x":3}]')
            cols,rows=load_dataset(p3); self.assertEqual(cols,["id","x"])
    def test_missing_file(self):
        with self.assertRaises(LoadError): load_dataset("/nonexistent/nope.csv")
    def test_bad_json(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.json"; p.write_text("[{bad")
            with self.assertRaises(LoadError): load_dataset(p)
    def test_schema_errors(self):
        with self.assertRaises(ValueError): Schema.from_dict({"columns":[{"name":"a","type":"nope"}]})
        with self.assertRaises(ValueError): Schema.from_dict({"columns":[]})
        with self.assertRaises(ValueError): ColumnRule(name="a", min=5, max=1)
        with self.assertRaises(ValueError): Schema.from_dict({"columns":[{"name":"a"},{"name":"a"}]})
    def test_infer(self):
        s=infer_schema([{"id":"1","price":"1.5","mail":"a@b.co"}],["id","price","mail"])
        self.assertEqual([c.type for c in s.columns],["int","float","email"])

class TestReportsAndCli(unittest.TestCase):
    def test_html_escapes(self):
        s=Schema.from_dict({"columns":[{"name":"v","type":"int"}]})
        r=validate_rows(["v"],[{"v":"<script>alert(1)</script>"}],s)
        h=to_html(r); self.assertNotIn("<script>alert",h); self.assertIn("&lt;script&gt;",h)
    def test_json_report(self):
        r=validate_rows(COLS,GOOD,schema()); d=json.loads(to_json(r)); self.assertTrue(d["passed"]); self.assertEqual(d["rows_checked"],2)
    def test_cli_validate_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(__file__).resolve().parent.parent
            self.assertEqual(main(["validate",str(root/"examples/customers.csv"),"--schema",str(root/"examples/schema.json")]),0)
            self.assertEqual(main(["validate",str(root/"examples/customers-bad.csv"),"--schema",str(root/"examples/schema.json")]),1)
            self.assertEqual(main(["validate","/nope.csv","--schema",str(root/"examples/schema.json")]),2)
    def test_cli_inspect_and_sample(self):
        with tempfile.TemporaryDirectory() as d:
            out=str(Path(d)/"s.json"); root=Path(__file__).resolve().parent.parent
            self.assertEqual(main(["inspect",str(root/"examples/customers.csv"),"--output",out]),0)
            self.assertIn("columns", json.loads(Path(out).read_text()))
            self.assertEqual(main(["sample-schema"]),0)
            self.assertEqual(main(["--version"]),0)
            self.assertEqual(main([]),2)
    def test_validate_dataset_file(self):
        root=Path(__file__).resolve().parent.parent
        r=validate_dataset(root/"examples/customers.csv", load_schema(root/"examples/schema.json")); self.assertTrue(r.passed)
        r2=validate_dataset(root/"examples/customers-bad.csv", load_schema(root/"examples/schema.json")); self.assertFalse(r2.passed)

if __name__=="__main__": unittest.main()

class TestAuditRegressions(unittest.TestCase):
    def test_invalid_regex_is_value_error(self):
        with self.assertRaises(ValueError): Schema.from_dict({"columns":[{"name":"a","pattern":"[unclosed"}]})
        with self.assertRaises(ValueError): Schema.from_dict({"columns":[{"name":"a","pattern":123}]})
    def test_schema_numeric_types_validated(self):
        for bad in ({"columns":[{"name":"a","min":"x"}]},{"columns":[{"name":"a"}],"min_rows":"5"},{"columns":[{"name":"a","min_length":-1}]},{"columns":[{"name":"a","required":"yes"}]}):
            with self.assertRaises(ValueError): Schema.from_dict(bad)
    def test_unknown_top_level_key(self):
        with self.assertRaises(ValueError): Schema.from_dict({"columns":[{"name":"a"}],"bogus":1})
    def test_unique_together_structure(self):
        with self.assertRaises(ValueError): Schema.from_dict({"columns":[{"name":"a"}],"unique_together":"ab"})
    def test_nan_inf_rejected(self):
        self.assertFalse(check_type("nan","float")[0]); self.assertFalse(check_type("inf","float")[0]); self.assertFalse(check_type("1_000","int")[0])
    def test_bool_allowed_from_csv_string(self):
        s=Schema.from_dict({"columns":[{"name":"ok","type":"bool","allowed":[True]}]})
        r=validate_rows(["ok"],[{"ok":"true"}],s); self.assertTrue(r.passed, r.issues)
    def test_csv_ragged_and_duplicate_header(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"r.csv"; p.write_text("a,b\n1,2,EXTRA\n")
            with self.assertRaises(LoadError): load_dataset(p)
            p.write_text("a,a\n1,2\n")
            with self.assertRaises(LoadError): load_dataset(p)
    def test_empty_dataset_warning(self):
        s=Schema.from_dict({"columns":[{"name":"a","type":"string"}]})
        r=validate_rows(["a"],[],s); self.assertIn("empty_dataset",[i.code for i in r.issues]); self.assertTrue(r.passed)
    def test_infer_no_unique_and_empty_safe(self):
        s=infer_schema([],["a"]); self.assertFalse(s.columns[0].unique); self.assertFalse(s.columns[0].required)
        s2=infer_schema([{"a":"1"},{"a":"2"}],["a"]); self.assertFalse(s2.columns[0].unique)
