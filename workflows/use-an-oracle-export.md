# Workflow: use an Ohmni Oracle export

## Purpose

Some job folders hold an Ohmni Oracle export: the drawing set already read
into tables and text. When one is there, read it before opening drawing
pages. Looking at pages as pictures is the slowest and most expensive thing
you do; the export answers most questions for a fraction of that. The
printed sheet still governs. The export is software's reading of it.

## Recognize it

A folder (often `oracle-export/`) with `panel_schedule.csv`,
`schedule_rows.csv`, `electrical_panels/`, `sheets/`,
`possible_conflicts.json`, `drawings_unified.jsonl` and QA reports. The
[fictional example](../examples/oracle-export/README.md) shows the per-sheet
layout.

## Which file answers what

| Question | Read |
| --- | --- |
| A board's printed load study (220.87: PEAK DEMAND, ADDED and REMOVED LOAD, TOTAL VA LOAD) | That sheet's `_structured.json`, `ELECTRICAL`, `LOAD_STUDIES` (exports from 2026-12-08 on, schema `oracle_load_study.v1`): one record per printed study, found by `board`, with rows as printed, `printed_totals` and `page_address`. Use a study only when `check.status` is `ties`; read its `flags` first. Rows in `unverified_rows` are not on the page. Older exports have no `LOAD_STUDIES`: read the study off the printed sheet. |
| What sheets are there, and what is on one? | `drawings_unified.jsonl`: one record per sheet part, with `sheet_number`, `sheet_title`, `discipline`, `source_file`, `page` and the text in `content`. |
| What feeds a panel, its voltage, main, bus, and each breaker's trip, poles and load name | `panel_schedule.csv`, or the one panel's file in `electrical_panels/`. One row per circuit position, with a `row_id`. A filled `gt_*` column is a reviewer's correction and wins over the extracted column beside it. |
| The load printed under each phase, circuit by circuit | Not in `panel_schedule.csv`. It is in `sheets/<Discipline>/<sheet>/<sheet>_structured.json`, under `ELECTRICAL`, `PANELS`, each panel's `circuits`, `phase_loads`. Oracle flags every one `unit_not_proven`: read VA or kVA off the printed panel heading. |
| Equipment schedules: mechanical units, fixtures, plumbing equipment | `schedule_rows.csv`: `key_json` is the tag, `attributes_json` the printed columns, `flat_kv` the same flattened. |
| Everything else Oracle read on a sheet: notes, legends, plan text | That sheet's `_structured.json`. |
| Where Oracle itself was unsure | `panel_qa_report.csv` (circuit coverage, duplicates, ambiguities by panel), `schedule_qa_report.csv`, `takeoff_exception_report.csv`. Read these first. |
| What Oracle thinks conflicts | `possible_conflicts.json`: `flags` (active), `suppressed_flags`, `located_flags`. Leads only; see below. |

## Do it

1. In the job brief or takeover brief, record the export: its folder, its
   date (from the files if nothing states it), and the `project_id` and
   `schema` in `possible_conflicts.json`, plus any run id the export carries.
   Write "not stated" for what it does not carry.
2. Read the QA reports, so you know which panels and schedules to distrust.
   Then judge coverage: count the panel schedule sheets in
   `drawings_unified.jsonl` against the panels in `panel_schedule.csv`. On
   one large set Oracle kept 6 panels out of hundreds, and its
   `possible_conflicts.json` listed one flag because most electrical checks
   were switched off in its `scope`, not because the drawings agree. Say what
   the export missed, and read those sheets from the PDF.
   A per-sheet `_structured.json` can run to several hundred kilobytes, too big
   to open whole. Search it with Grep or `jq` for the panel, tag or note you
   need.
3. Answer from the export. Cite the sheet and the `row_id` or schedule tag,
   and say it came from the Oracle export.
4. Confirm on the PDF page any value that drives a calculator or goes into an
   RFI. Open only that page and render only the crop you need: the panel
   schedule, the one schedule row, the note. Not the whole set.
5. Treat every `possible_conflicts` flag as a lead to check against the
   printed sheets, never as a finding. In one test a reader judged more than
   half of them false: a tag read as another tag, a section name read as a
   panel. Write an RFI only for what the printed sheets show.
6. Compare the equipment schedules with the panel rows yourself. For each
   piece of equipment: the voltage and phase it is scheduled for against the
   panel that feeds it, its MCA and MOCP against the breaker, and the circuit
   it names against the panel row. Oracle can miss these cross-trade
   conflicts. In one test it missed a unit scheduled at one voltage and fed
   from a panel at another, which a reader caught by comparing the schedules.
7. Check each panel's fed-from against the one-line before you rely on it.
   Oracle has misread a fed-from.

## Panel rows for a calculation

For a service or feeder study, run `oracle-panel-rows` with the export
folder, the panel name, the sheet if the panel name appears on more than one,
and the unit you read off the printed heading (and where you read it). It
copies that panel's rows into a
[panel-schedule-loads](../src/ohmni_calc/skills/panel-schedule-loads/SKILL.md)
input: circuit numbers (a two- or three-pole breaker's positions joined, such
as `3,5`), load name, poles, trip, the load on each phase, and a source
naming the export file, sheet and circuit. It leaves `continuous`,
`nonlinear` and `demand_category` blank for you to mark on each loaded row,
and leaves the edition, voltages and system for you to fill from the heading.

It refuses the whole panel, and writes nothing, when a row names a load but
the export has no phase load for it, when a loaded row has no pole count or
name, when a value is not a plain number, or when a multi-pole breaker's
positions do not add up. Check each one on the printed sheet. When agreeing
source reads show a single `SPACE` position with an explicit zero phase load
and blank or dashed breaker cells, Fieldcraft keeps the row and its marks
in the schedule. It adds no load to the study. A spare or space without a
printed phase load still goes in `confirmed_no_load_circuits` after you
confirm the omission on the sheet.
Otherwise write the panel's rows by hand from the sheet, as the
[engine workflow](../calculators/steps/engine-calculations.md) says. Many panels on a real set
print no per-phase load at all; those always need the sheet.

Read `to_confirm` back: rows Oracle flagged, and rows that read zero. Then
mark the rows, run `panel-schedule-loads`, and carry on with the study.

## Save the complete source schedule

Give the same tool `purpose: "transcription"` when you want the source
schedule even if a load study is on hold. It saves each physical circuit
position, including continuation positions, spares, empty cells, dashes,
repeated marks and printed totals. If the same name appears on the same
sheet more than once, use the reported `panel_occurrence_id` and source crop
to select the printed version. Retain both versions while the job's governing
version is unresolved. You can give `source_file` as the path inside the
export when you know the exact file. Keep repeated circuit labels attached to their own
physical positions and confirm the assignments before using them in the field.

Read `calculation_status` before taking the next step. `ready_for_marks`
means the separate branch-load input still needs the drawing checks and load
marks above. `held` lists what needs confirmation and leaves that input null.
`aggregate_only` keeps the switchboard's printed positions and totals, with
no per-circuit loads to enter. For that transcription you can omit the branch
phase unit. To check whether that switchboard can take its added load, take
its own load study from `LOAD_STUDIES` (above) or the printed sheet (a PEAK
DEMAND row and a row citing 220.87) and run
[existing-plus-new-load](../src/ohmni_calc/skills/existing-plus-new-load/SKILL.md)
from it. Do not invent a phase split from the totals. Use the printed source to confirm any value that drives field work.

## Output

Answers with the sheet, `row_id` or tag they came from and the export noted,
values that drive a calculation or RFI confirmed on the printed page, and a
list of Oracle flags checked, with what the sheets showed for each.

**No-claim:** an Oracle export is software's reading of the sheets. It does not replace the
printed sheets, decide a conflict, or approve anything.
