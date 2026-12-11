# Work through an ordinary 2023 feeder study

> Start with [the engine](engine-calculations.md)'s `wire-derating` and `continuous-load`. Use this one only when the ampacity comes from somewhere other than the engine's NEC ampacity table (Table 310.16 in 2023, 310.15(B)(16) in 2017): cable tray, free air, 1250 kcmil and up, an engineer's figure, or a DC feeder. This study names NEC 2023.

**For the electrician:** say “Check this feeder against its calculated load”
and show the load calculation and conductor information. The agent gathers
missing sources, runs the two comparisons and preserves unresolved questions.

**Study only.** This is not complete feeder/service sizing or a conductor,
breaker or installation approval. Qualified technical review is pending.

**Agent instructions:** read the [method and source limits](../knowledge/calculations/feeder-ampacity.md).
Use available private documents and host-assisted authorized-reference lookup
before asking short questions. Show exact source values/citations for electrician
confirmation, then run the canonical script. Do not hand them a form or terminal
assignment, copy a table into the toolkit or infer values from memory.

## Confirm what the supplied calculation means

Confirm an ordinary **ungrounded feeder conductor**, nominal voltage within
1000 V ac or 1500 V dc, no parallel conductors and no applicable/unknown
215.2(C) service-conductor-minimum condition. Neutral/grounded or equipment-ground
sizing, special-load rules and those unsupported conditions require separate
methods; never relabel them to obtain a comparison.

Ask for the applicable Article 220 calculated-load document, method/edition,
source location/revision and its continuous/noncontinuous current split for
this particular conductor. Confirm that demand calculations and phase allocation
were established externally and that the currents have **not already received**
the continuous-load multiplier. Do not sum branch-breaker ratings or apply
demand/continuous factors twice.

Obtain sourced pre-adjustment conductor ampacity and either sourced adjusted
ampacity or the complete sourced adjustment base and both temperature and
conductor-count factors. Confirm the bases apply to the same conductor and
installation conditions. Use host lookup for exact private-reference cells and
footnotes; have the electrician confirm selected values before using them.
The tool does not choose a temperature column, factor, gauge or material.

Explicitly select the ordinary path without relying on the full 100%-assembly,
qualifying pressure-connector portion or grounded-conductor exceptions. Unknown
eligibility for an unused optional exception is not a blocker, but requested
reliance is unsupported and must be withheld. The proposed fourth exception in
NFPA Public Input 495 is not an adopted rule here.

## Execute and explain the two bases

The agent can run the authored fictional example:

```sh
uv run fieldcraft calculate feeder-ampacity --input examples/calculations/feeder-ampacity.json --format markdown
uv run fieldcraft calculate feeder-ampacity --input examples/calculations/feeder-ampacity.json --json
uv run fieldcraft tools feeder-ampacity
```

Use a quoted input path in the authorized private job folder. If execution is
unavailable, explain that boundary and do not substitute model arithmetic.
Correct from evidence and rerun affected calculations.

Explain the ordinary continuous/noncontinuous floor separately from the
post-adjustment maximum-load threshold; do not turn them into a single maximum
on an unspecified ampacity basis. Use the returned values and substituted math.
Zero continuous current leaves the separate maximum-load check active. A
`completed` execution can still return withheld comparisons for unsupported or
unknown applicability. Read disposition/reasons before explaining a result.

Unknown adoption can remain an explicit 2023 study; it does not establish
governing law. Keep 110.14(C) terminations, other 215.2 minima, 215.3 protection,
product instructions, local amendments and final conductor/service selection
open until separately checked.

For a long or large feeder, also work the pull when the route is known, and
say plainly when it is not drawn; see
[long or large feeders](engine-calculations.md#long-or-large-feeders-work-the-pull-too).

Offer paired readable and structured output with snapshots, calculated-load
source, selected private ampacities/factors, method/reference identity, hashes,
precision and limits. Save a new authorized result outside the toolkit,
preserving earlier results and user edits. Host tools handle Word/PDF; sharing
needs authorization. Never copy the source's text, notes or page images. Label
any rehearsal confirmation as authored simulation, never a real electrician's
confirmation.
