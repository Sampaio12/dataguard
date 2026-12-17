
"""Text, JSON and HTML reports. HTML escapes every dataset-derived value."""
from __future__ import annotations
import html, json

def to_json(result, indent=2): return json.dumps(result.to_dict(), indent=indent, ensure_ascii=False, allow_nan=False)
def to_text(result):
    lines=["DataGuard report", f"Rows checked: {result.rows_checked}  Columns: {result.columns_checked}",
           f"Score: {result.score}/100  Errors: {len(result.errors)}  Warnings: {len(result.warnings)}",
           f"Result: {'PASS' if result.passed else 'FAIL'}",""]
    if not result.issues: lines.append("No issues found.")
    for i in result.issues:
        loc=f"row {i.row}" if i.row else "dataset"
        col=f" [{i.column}]" if i.column else ""
        lines.append(f"{i.severity:7} {i.code}{col} ({loc}): {i.message}")
    lines.append(""); lines.append("Column statistics:")
    for col,s in result.stats.items():
        lines.append(f"  {col}: nulls={s['nulls']} ({s['null_pct']}%), distinct={s['distinct']}" + (f", min={s.get('min')}, max={s.get('max')}, mean={s.get('mean')}" if "min" in s else ""))
    return "\n".join(lines)+"\n"

def to_html(result):
    e=html.escape
    rows="".join(f"<tr><td>{e(i.severity)}</td><td>{e(i.code)}</td><td>{e(str(i.column or ''))}</td><td>{e(str(i.row or ''))}</td><td>{e(i.message)}</td></tr>" for i in result.issues) or "<tr><td colspan='5'>No issues found.</td></tr>"
    stats="".join(f"<tr><td>{e(c)}</td><td>{s['nulls']}</td><td>{s['null_pct']}%</td><td>{s['distinct']}</td></tr>" for c,s in result.stats.items())
    status="PASS" if result.passed else "FAIL"
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>DataGuard Report</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem}}table{{border-collapse:collapse}}td,th{{border:1px solid #ccc;padding:.4rem .6rem}}</style></head>
<body><h1>DataGuard Report &mdash; {status}</h1><p>Score: {result.score}/100 &middot; Rows: {result.rows_checked} &middot; Errors: {len(result.errors)} &middot; Warnings: {len(result.warnings)}</p>
<h2>Issues</h2><table><tr><th>Severity</th><th>Code</th><th>Column</th><th>Row</th><th>Message</th></tr>{rows}</table>
<h2>Column statistics</h2><table><tr><th>Column</th><th>Nulls</th><th>Null %</th><th>Distinct</th></tr>{stats}</table></body></html>\n"""
