"""Command line.

  python3 -m ohmni_calc list
  python3 -m ohmni_calc example <calc>          print an input you can edit
  python3 -m ohmni_calc run <calc> <input.json> [--out DIR]
  python3 -m ohmni_calc demo <calc> [--out DIR]  run the built-in example
  python3 -m ohmni_calc tables [2017|2023]       every table and whether it was checked against the printed code
  python3 -m ohmni_calc check-sheet [2017|2023]  a printable sheet for checking tables against your book
                                                 (default: 2023, the edition the pack runs without a 2017 city)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from . import REGISTRY, run, tables
from .core import to_json
from .json_input import load_json
from .meter_csv import MeterCsvCapture


def _write(result, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{result.calc}.json").write_text(to_json(result), encoding="utf-8")
    (out / f"{result.calc}.txt").write_text(result.worksheet(), encoding="utf-8")
    if result.figure_svg:
        (out / f"{result.calc}.svg").write_text(result.figure_svg, encoding="utf-8")
    return out


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = argv[1]
    out_dir = argv[argv.index("--out") + 1] if "--out" in argv else None
    if cmd == "list":
        for name in sorted(REGISTRY):
            print(f"{name:24} {REGISTRY[name]['summary']}")
        return 0
    if cmd in ("tables", "check-sheet"):
        if len(argv) > 2 and argv[2] not in ("2017", "2023"):
            print(f"{cmd} takes 2017 or 2023, not {argv[2]!r}. The pack keys only those two editions.")
            return 2
        ed = int(argv[2]) if len(argv) > 2 else tables.DEFAULT_EDITION
        if cmd == "check-sheet":
            print(tables.check_sheet(ed))
            return 0
        for name in tables.names():
            t = tables.meta(name)
            e = tables.signed_entry(name, ed)
            said = (f"checked against the printed {ed} NEC on {e.get('date')}" if e else tables.status(name, ed))
            print(f"{name:34} {t['basis']:12} {said}")
        return 0
    if cmd in ("example", "demo", "run"):
        name = argv[2]
        if name not in REGISTRY:
            print(f"No calculator named '{name}'. Run: python3 -m ohmni_calc list")
            return 2
        if cmd == "example":
            print(json.dumps(REGISTRY[name]["example"], indent=2))
            return 0
        try:
            inputs = REGISTRY[name]["example"] if cmd == "demo" else load_json(argv[3], name)
            meter_csv = MeterCsvCapture.for_request(argv[3], inputs) if cmd == "run" and name == "load-study" else None
        except (OSError, ValueError, IndexError) as exc:
            print(f"CANNOT RUN: the input file could not be read ({exc}).")
            return 2
        try:
            result = run(name, inputs, meter_csv=meter_csv)
        except ValueError as exc:
            print(f"CANNOT RUN: {exc}")
            return 2
        print(result.worksheet())
        if out_dir:
            print(f"\nSaved to {_write(result, out_dir)}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
