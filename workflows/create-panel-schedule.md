# Workflow: create a panel schedule

## Purpose

Reconstruct, draft, or analyze a panel schedule while preserving exactly what
is known and exactly what is not. This is schedule formatting, not conductor
sizing, disconnect selection, ampacity compliance, or phase-balancing design.

Support three intents without mixing them in one pass:

- **Reconstruct** a supplied schedule (from a photo, PDF, or prior file).
- **Draft** one from supplied circuit data (no existing schedule).
- **Analyze** a supplied schedule using existing reviewed calculation tools —
  never a new design/optimization feature disguised as formatting.

## Bring

- for reconstruction: an actual accessible photo or document of the panel
  (a filename is not evidence — confirm the image is actually accessible
  before transcribing anything from it);
- for drafting: the circuit data you already have, row by row; and
- panel identity and system information you can state (panel ID, location,
  voltage/system, bus rating, main type) — leave any field you don't know
  blank rather than guessing it.

## Do it

1. Start with a factual extraction preview: one row per circuit position,
   using [templates/panel-schedule.csv](../templates/panel-schedule.csv).
   Mark every row's `state` as `value`, `blank`, `spare`, `space`, or
   `unreadable`. **Unreadable is not blank, space, zero, or a guess** — it
   stays `unreadable` until someone confirms it.
2. Preserve circuit position numbering exactly as supplied, including
   decimal tags (for example `12.1`/`12.2` for a split/tandem position).
   Preserve multipole grouping by giving tied positions the same
   `multipole_group` value; do not allocate a multipole load's VA across
   phases without an explicit supplied basis.
3. Record `phase` only when the source explicitly states it. Never derive a
   phase from an odd/even circuit number or any other inferred rule — leave
   it blank ("unknown" in the preview) instead.
4. If two rows disagree about the same circuit number (a conflicting
   reading), keep both and flag the conflict — never silently pick one.
5. Review the extraction with the user before treating it as checked. A
   review-pending preview and a reviewed schedule are different states; say
   which one you are showing.
6. For **analyze**, use only an existing Fieldcraft calculator for any math
   (there is no panel load calculator yet; say so rather than doing the math
   from memory) and clearly separate: a count,
   a VA/watts value, a measured current, and a calculated demand are four
   different quantities — never conflate them in one column.

`ohmni_fieldcraft.starter.panel_schedule` implements the state-preserving
parse/render and the CSV formula-injection escaping used at export time
(`parse_panel_schedule`, `render_csv`, `render_markdown_preview`,
`write_new_schedule`), tested with blank/spare/space/unreadable states, a
multipole group, a conflicting duplicate reading, and a formula-like
description in both the circuit table and the panel-identity metadata.
Escaping a formula-like value adds a leading marker character that survives a
parse→render round trip; this is deliberate spreadsheet-injection protection,
not a transcription error, and applies only to text that already looked like
a formula.

## Output

An editable panel-schedule CSV plus a Markdown preview. If the electrician
wants an Excel workbook or printable sheet, make it from the reviewed CSV with
your own document tools and save it as a new file. Do not describe the CSV
itself as a finished Excel workbook.

`write_new_schedule` refuses to overwrite an existing file, the same
no-overwrite guarantee `walk-and-punch.md` uses for the punch list — get
approval before replacing an edited export, or write a new, differently
named file.

**No-claim:** this workflow performs no conductor, disconnect, ampacity, or
phase-balancing design. Counts, VA/watts, measured current, and calculated
demand remain distinct facts, never merged into one inferred value.
