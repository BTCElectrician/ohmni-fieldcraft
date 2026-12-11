#!/usr/bin/env python3
"""Write a printable sheet for checking every hand-typed table against a code book.

    uv run python ops/calc_pack/make_check_sheet.py OUT_FILE.html

Fieldcraft keeps outputs out of the checkout, so OUT_FILE must be outside it.

Open it in a browser and print it. The tables that feed the most calculators come first.
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

CHECKOUT = Path(__file__).resolve().parents[2]  # Fieldcraft layout: the engine is in src/
ROOT = CHECKOUT / "src" / "ohmni_calc"
sys.path.insert(0, str(ROOT.parent))

import ohmni_calc  # noqa: E402,F401  (importing registers every calculator's own tables)
from ohmni_calc import tables  # noqa: E402

if len(sys.argv) != 2:
    sys.exit(__doc__)
OUT = Path(sys.argv[1]).expanduser().resolve()
if OUT == CHECKOUT or CHECKOUT in OUT.parents:
    sys.exit("Write this outside the Fieldcraft checkout.")
FIRST = ["ampacity_cu", "ampacity_al", "small_conductor_ocpd_limit", "small_conductor_ocpd_limit_al",
         "egc_cu", "egc_al", "standard_ocpd", "bundling_adjustment", "conduit_fill_limit",
         "box_volume_allowance", "box_volume_standard", "transformer_ocpd_percent", "motor_flc_3ph",
         "impedance_cu", "impedance_al", "thhn_diameter_in", "xhhw_diameter_in", "conduit_id_in"]
KIND = {"rule": "Code rule. Check it against your adopted code book.",
        "product": "Product fact. Check it against a manufacturer's catalog or the product standard."}

CSS = """
:root { --ink:#16283c; --accent:#1570EF; --muted:#5b6d7f; --border:#c9d2dc; --risk:#b42318; }
* { box-sizing:border-box; }
body { margin:0; padding:28px 34px; color:var(--ink); background:#fff;
       font:14px/1.45 'Avenir Next','Helvetica Neue',Helvetica,Arial,sans-serif; }
h1 { font-size:24px; margin:0 0 6px; }
h2 { font-size:17px; margin:26px 0 2px; border-top:3px solid var(--ink); padding-top:10px; }
p { margin:4px 0; max-width:78ch; }
.lead { color:var(--muted); }
.how { margin:14px 0 8px; padding-left:20px; }
.how li { margin:3px 0; }
.meta { color:var(--muted); font-size:12.5px; }
.disputed { color:var(--risk); font-weight:600; }
table { border-collapse:collapse; margin:8px 0 4px; }
th, td { border:1px solid var(--border); padding:4px 10px; text-align:left; font-variant-numeric:tabular-nums; }
th { background:#f1f4f8; font-weight:600; }
td.box { width:54px; }
td.fix { width:150px; }
td.key { font-weight:600; }
.sign { margin:8px 0 0; font-size:13px; }
.sign span { display:inline-block; border-bottom:1px solid var(--ink); width:170px; margin:0 14px 0 6px; }
section { break-inside:avoid-page; }
@media print { body { padding:0; font-size:11.5px; } h2 { margin-top:16px; } }
"""


def cell(v) -> str:
    if v is None:
        return "not made"
    if isinstance(v, list):
        return ", ".join(str(x) for x in v)
    return str(v)


def table_html(name: str) -> str:
    t = tables.TABLES[name]
    cols = t.get("columns")
    out = [f'<section id="{name}"><h2>{html.escape(name)}</h2>',
           f'<p>Believed to match: {html.escape(t["believed_to_match"])}</p>',
           f'<p class="meta">{KIND.get(t["basis"], t["basis"])} Fingerprint {tables.table_hash(name)}. '
           f'Status: {html.escape(tables.checked_words(name))}.</p>']
    if t.get("disputed"):
        out.append(f'<p class="disputed">Two readers disagreed: {html.escape(t["disputed"])}</p>')
    rows = t["values"]
    out.append("<table><thead><tr><th>Entry</th>")
    simple = not (cols and all(isinstance(v, list) and len(v) == len(cols) for v in rows.values()))
    if simple:
        out.append("<th>Value</th>")
    else:
        out += [f"<th>{html.escape(str(c))}</th>" for c in cols]
    out.append('<th>Right?</th><th>If wrong, the right value</th></tr></thead><tbody>')
    for k, v in rows.items():
        out.append(f'<tr><td class="key">{html.escape(str(k))}</td>')
        if simple:
            out.append(f"<td>{html.escape(cell(v))}</td>")
        else:
            out += [f"<td>{html.escape(cell(x))}</td>" for x in v]
        out.append('<td class="box"></td><td class="fix"></td></tr>')
    out.append("</tbody></table>")
    out.append('<p class="sign">Whole table checked by<span></span>Date<span></span>Book and edition<span></span></p></section>')
    return "".join(out)


def main() -> int:
    names = [n for n in FIRST if n in tables.TABLES] + [n for n in tables.names() if n not in FIRST]
    count = {"rule": 0, "product": 0}
    for n in names:
        count[tables.TABLES[n]["basis"]] = count.get(tables.TABLES[n]["basis"], 0) + 1
    head = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Ohmni Tables Check Sheet</title>
<style>{CSS}</style></head><body>
<h1>Ohmni Tables: Check Sheet</h1>
<p class="lead">{len(names)} hand-typed tables: {count.get('rule', 0)} code rules and {count.get('product', 0)} product facts.
{sum(1 for n in names if tables.signed_entry(n))} tables, every NEC table in the pack, have been compared cell by cell with the printed
2017 NEC, and their status gives the date. The rest (makers' data, IEEE figures, this pack's own lines and local codes) are not
checked against a printed code, and their status says so.</p>
<p>These are believed to match: {html.escape(tables.EDITION)}</p>
<ol class="how">
<li>Hold each row against your own code book or catalog.</li>
<li>Tick "Right?" if it matches. If it doesn't, write the right value beside it.</li>
<li>When a whole table is right, sign the line under it and note which book and edition you used.</li>
<li>The tables are in the order that matters. Ampacity and grounding feed the most calculators, so they are first.</li>
<li>Where it says "Two readers disagreed," settle that row first.</li>
</ol>
<p class="meta">Numbers computed from a formula (wire area, resistance, weight, temperature correction, bend math) are not on this
sheet. They are checked by the tests.</p>
"""
    OUT.write_text(head + "\n".join(table_html(n) for n in names) + "</body></html>", encoding="utf-8")
    print(f"{len(names)} tables written to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
