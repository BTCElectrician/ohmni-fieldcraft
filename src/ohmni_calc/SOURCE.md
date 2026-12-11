# Where this engine came from

This package is Fieldcraft's one calculation engine. It was last synced on
2026-11-20 from the Ohmni HQ repository:

- Repository: `ohmni-hq` (private)
- Commit: `c40c6b1bf6fb4b5d5d5d9796d8a5062891680fe0` on `main`
  ("fix: every text read and write in the calc pack names utf-8 (#368)")
- Folder: `artifacts/content/2026-11-18_ohmni-engineering-skills-v1/pack/`
- First copied from `3ce118ff00ccc3ee14af6ae51eab6c79c9624432` the same day, then
  synced to `645a429edc9aca56bcfa6ff02eda90e7e33a874a`.

Fieldcraft extends this copy with the native `commercial-service-study`,
shared commercial math, dated adoption records, edition-specific source
review and the Chicago and Naperville commercial service checks. It also adds
the `independent_checks` registration in `core.py` and `edition_policy.py`:
when the code basis is resolved, one open check keeps the overall conclusion
on hold without withdrawing the other checks. Since the sync Fieldcraft has
also added the 2023 NEC as the default edition (`nec2023.py` for the 2023
values and section numbers, `verified_2023.json` for the 2023 sign-offs, and
the edition choice by town and permit date), and the calculators
`panel-schedule-loads`, `existing-plus-new-load`, `hvac-equipment` and
`motor-feeder`, the last two sharing `motor_common.py` with `motor-circuit`.
Keep those changes and their tests when merging a later HQ refresh.
Coordinate the next engine sync with HQ before replacing its runtime files.

To re-sync, three-way merge the runtime, tests, skills and tools using the
Fieldcraft copy, the old HQ version and the new HQ version. Preserve the
Fieldcraft changes above and the path differences below. Import table evidence
along with its reviewed values and rerun the edition checks.

## What was copied, and where it went

| HQ `pack/` | Fieldcraft |
| --- | --- |
| `ohmni_calc/*.py`, `ohmni_calc/verified.json` | `src/ohmni_calc/`, with the extensions above |
| `skills/` | `src/ohmni_calc/skills/`, with the commercial service study added |
| `contracts/` | `src/ohmni_calc/contracts/`, changed since for the 2023 edition and the calculators added here |
| `README.md`, `BUILD_SPEC.md` | `src/ohmni_calc/`, changed since for the 2023 edition and the Fieldcraft paths |
| `tests/*.py` | `tests/calc_pack/`, path lines changed (below) |
| `tools/*.py` | `ops/calc_pack/`, path lines changed (below) |
| `../review_evidence/contract_reviews/**` | `tests/calc_pack/review_evidence/contract_reviews/`, only the 186 saved inputs the tests read |

The HQ review notes for the DuPage town codes and the table check
(`review_evidence/dupage/`, `review_evidence/tables/`) are not copied; no test
reads them.

Not copied: `gallery/` and `TABLE_CHECK_SHEET.html` (both are generated; run the
tools in `ops/calc_pack/` to make them outside the checkout), the rest of
`review_evidence/`, and the HQ review notes beside the pack.

## Local changes

The following import-time baseline differences predate the 2023 commercial extension:

- `tests/calc_pack/test_{fault_current,load_study,motor_circuit,one_line_study,pulling_tension,trapeze_weight}.py`:
  the `PACK`, `EVIDENCE` and `SECOND` path constants point at
  `src/ohmni_calc/` and `tests/calc_pack/review_evidence/`. `PACK / "ohmni_calc" / x`
  became `PACK / x`. One test imports its picture helpers with
  `from .test_fault_current import ...` instead of adding `tests/` to `sys.path`,
  because Fieldcraft has its own `tests/acceptance/test_fault_current.py`.
- `tests/calc_pack/__init__.py` is new, for the same reason.
- `tests/calc_pack/test_tables_signoff.py`: the utf-8 check scans
  `src/ohmni_calc/`, `tests/calc_pack/` and `ops/calc_pack/` instead of the
  pack's `ohmni_calc/`, `tests/` and `tools/`, and fails if a folder is empty.
- `tests/calc_pack/test_load_study.py`: `saved()` opens the saved inputs with
  `encoding="utf-8"`. HQ `c40c6b1` still opens them without one (its check
  looks only for `read_text` and `write_text`); fix it in HQ, then re-sync.
- `ops/calc_pack/make_gallery.py` and `make_check_sheet.py`: find the engine in
  `src/`, and take a required output path that must be outside the checkout.
- `pyproject.toml` exempts these three folders from Fieldcraft's extra lint
  rules (the engine's own `BUILD_SPEC.md` governs its style).

## Publishing the tables

The code tables in `tables.py` (150 keyed tables; NEC 2023 by default, NEC 2017
for jobs in a city still on 2017, with the 2023 changes in `nec2023.py`), the
City of Chicago amendments in `chicago.py` and the DuPage County town codes in
`local_codes.py` were first typed from an AI model's memory. `verified.json`
signs 56 tables, every NEC table in the pack, compared cell by cell with the
printed 2017 NEC on 2026-11-20 or 2026-12-09, and `verified_2023.json` signs the
same 56 against the printed 2023 NEC on 2026-12-10; the other 94 (makers' data,
IEEE figures, this pack's own lines and local codes) report themselves
unverified.
That is an accuracy item: each result already says which of its tables are
not checked against a printed code.

On 2026-12-01 Collin decided that these values, and the worksheets, pictures,
skills, tests and saved review inputs that repeat them, may be published. Keep
the package free of NFPA's prose, notes and page images; values, table and
section numbers and our own descriptions are fine. The maintainers' public
release plan records the reasoning.
