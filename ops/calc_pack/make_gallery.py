#!/usr/bin/env python3
"""Run every calculator's built-in example and write one page with every picture.

    uv run python ops/calc_pack/make_gallery.py OUT_DIR    writes OUT_DIR/index.html and the files beside it

Fieldcraft keeps outputs out of the checkout, so OUT_DIR must be outside it.

Open gallery/index.html in a browser. Nothing is fetched from the internet.
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

CHECKOUT = Path(__file__).resolve().parents[2]  # Fieldcraft layout: the engine is in src/
ROOT = CHECKOUT / "src" / "ohmni_calc"
sys.path.insert(0, str(ROOT.parent))

import ohmni_calc  # noqa: E402
from ohmni_calc.core import to_json  # noqa: E402

if len(sys.argv) != 2:
    sys.exit(__doc__)
OUT = Path(sys.argv[1]).expanduser().resolve()
if OUT == CHECKOUT or CHECKOUT in OUT.parents:
    sys.exit("Write this outside the Fieldcraft checkout.")

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ohmni Calc Gallery</title>
<style>
  :root {{ --ink:#16283c; --accent:#1570EF; --muted:#5b6d7f; --border:#d9e0e7; --bg:#f7f9fc; }}
  body {{ margin:0; background:var(--bg); color:var(--ink);
         font-family:'Avenir Next','Helvetica Neue',Helvetica,Arial,sans-serif; }}
  header {{ padding:28px 32px 8px; }}
  h1 {{ margin:0 0 6px; font-size:26px; }}
  p.lead {{ margin:0; color:var(--muted); max-width:70ch; line-height:1.5; }}
  nav {{ padding:14px 32px; display:flex; flex-wrap:wrap; gap:8px; }}
  nav a {{ color:var(--accent); text-decoration:none; font-size:14px; border:1px solid var(--border);
          background:#fff; padding:4px 10px; border-radius:6px; }}
  section {{ margin:18px 32px 34px; }}
  h2 {{ font-size:19px; margin:0 0 4px; }}
  .sum {{ color:var(--muted); margin:0 0 12px; font-size:14.5px; }}
  .fig {{ background:#fff; border:1px solid var(--border); border-radius:8px; overflow:auto; }}
  .fig svg {{ display:block; max-width:100%; height:auto; }}
  details {{ margin-top:10px; }}
  summary {{ cursor:pointer; color:var(--accent); font-size:14px; }}
  pre {{ background:#fff; border:1px solid var(--border); border-radius:8px; padding:14px; overflow:auto;
        font:12.5px/1.5 'SFMono-Regular',Menlo,Consolas,monospace; }}
  .bad {{ color:#b42318; font-weight:600; }}
</style></head><body>
<header><h1>Ohmni Calc Gallery</h1>
<p class="lead">Every calculator run on its built-in example. The numbers come from Python. The pictures are drawn
from the same result. Table values were typed by hand. Every NEC table has been checked against the printed 2017 NEC; makers' data and this pack's own figures have not, and each worksheet says which.</p></header>
<nav>{nav}</nav>
{sections}
</body></html>
"""


def main() -> int:
    OUT.mkdir(exist_ok=True)
    nav, sections, failed = [], [], 0
    for name in sorted(ohmni_calc.REGISTRY):
        entry = ohmni_calc.REGISTRY[name]
        nav.append(f'<a href="#{name}">{name}</a>')
        try:
            r = ohmni_calc.run(name, entry["example"])
            (OUT / f"{name}.svg").write_text(r.figure_svg or "", encoding="utf-8")
            (OUT / f"{name}.txt").write_text(r.worksheet(), encoding="utf-8")
            (OUT / f"{name}.json").write_text(to_json(r), encoding="utf-8")
            fig = r.figure_svg or '<p class="bad">No picture.</p>'
            body = (f'<div class="fig">{fig}</div><details><summary>Worksheet</summary>'
                    f"<pre>{html.escape(r.worksheet())}</pre></details>")
        except Exception as exc:  # show the failure on the page instead of hiding it
            failed += 1
            body = f'<p class="bad">Example failed to run: {html.escape(repr(exc))}</p>'
        sections.append(f'<section id="{name}"><h2>{name}</h2><p class="sum">{html.escape(entry["summary"])}</p>{body}</section>')
    (OUT / "index.html").write_text(PAGE.format(nav="".join(nav), sections="\n".join(sections)), encoding="utf-8")
    print(f"{len(sections)} calculators, {failed} failed. Open {OUT / 'index.html'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
