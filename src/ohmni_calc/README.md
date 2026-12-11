# Ohmni Calc Pack

Electrical math an electrician runs by talking to an AI. The AI gathers the job and explains the answer. Python does every bit of the arithmetic, the same way every time, and shows its work.

## Run it

From the Fieldcraft checkout, with Python 3.12 or newer (put `uv run` in front of each command, or install the wheel). The engine needs no other package:

```bash
python3 -m ohmni_calc list
```

```bash
python3 -m ohmni_calc demo one-line-study --out out
```

```bash
python3 -m ohmni_calc example voltage-drop
```

```bash
python3 -m ohmni_calc run voltage-drop my_input.json --out out
```

Every run prints a worksheet and, with `--out`, saves three files: the worksheet as text, the full result as JSON, and a picture as SVG.

## Check it

```bash
uv run pytest tests/calc_pack
```

Every calculator has hand-worked cases in its test file, with the hand calculation written in the comments.

## The tables

```bash
python3 -m ohmni_calc tables
```

```bash
python3 -m ohmni_calc check-sheet
```

The first shows every table and whether it has been checked: 56 tables, every NEC table in the pack, were compared cell by cell with the printed 2017 NEC on 2026-11-20 or 2026-12-09 and with the printed 2023 NEC on 2026-12-10, and the rest (makers' data, IEEE figures, this pack's own lines and local codes) are not checked against a printed code. The second prints a sheet to check from. For a printable form, run `uv run python ops/calc_pack/make_check_sheet.py <file>.html` with a file outside the checkout, and open it in a browser. Until a table is signed off for the run's edition, in `verified.json` (2017) or `verified_2023.json` (2023), every worksheet that uses it says so at the top; a signed table prints as checked against the printed NEC of the run's edition, with its date.

Both take an edition, `2017` or `2023` (default 2023). The 2017 sign-offs are in `verified.json`, the 2023 ones in `verified_2023.json`, and the 2023 values that differ from 2017 in `nec2023.py`. To sign a table off, add an entry with the hash the check sheet for that edition prints:

```json
{"egc_cu": {"hash": "the 12 characters from the check sheet", "by": "your name", "date": "2026-11-19"}}
```

Change one value in the table and the hash changes, so the sign-off drops and the warning comes back.

## What's here

| Folder | What it is |
| --- | --- |
| `ohmni_calc/` | The engine. `core.py` (the result shape and the command line), `tables.py` (the Ohmni tables), `svg.py` (the drawing helpers), and one `calc_*.py` per calculator |
| `skills/` | One `SKILL.md` per calculator, plus `ohmni-field-engineer`, the front door that picks and chains them |
| `tests/calc_pack/` (at the top of the checkout) | Hand-checked cases |
| `BUILD_SPEC.md` | The rules every calculator, picture, test, and skill file follows |

## Use it with an AI

- **Claude (desktop or web, with code execution on):** zip this folder and add it as a skill, or point Claude Code or Cowork at it. Start with `skills/ohmni-field-engineer/SKILL.md`.
- **ChatGPT:** make a custom GPT or a project with code interpreter on, upload the zip, and paste the body of `skills/ohmni-field-engineer/SKILL.md` as the instructions.
- **Fieldcraft:** the calculators run beside Fieldcraft's own through `fieldcraft calculate`. `SOURCE.md` says where this engine came from and what Fieldcraft added.

None of those three has been tried yet. Whether the phone apps will run Python from an uploaded pack is the first thing to test.

## What it is not

A stamped design, a code book, or permission to energize anything. It is an electrician's study.
