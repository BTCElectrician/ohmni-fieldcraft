# Work through a 2023 office minimum-lighting study

**For the electrician:** say “Work through the minimum lighting load for this
office” and show the area and occupancy information. The agent confirms scope,
looks up selected private values, runs the tool and preserves the source's
continuous-load treatment.

**Study only.** This is a minimum general-lighting component, not actual fixture
aggregation, branch-circuit count, complete feeder/service load or approval.
Qualified technical review and real-user/device acceptance remain pending.

**Agent instructions:** read the [method and critical source note](../knowledge/calculations/lighting-load.md).
Use available documents before asking short questions. Prepare and run private
inputs yourself; do not hand the electrician a form, terminal commands or a
table-transcription assignment.

## Establish the correct 2023 path

Confirm one office-type occupancy and the 220.5(C) floor-area basis, with no
mixed or other occupancy substituted. Source classification and footnotes must
support that office type. This slice uses the ordinary 220.42(A) table path;
2023 uses that reference rather than an older 220.12 heading. The energy-code
alternative is a separate, unsupported path here.

Use the host's authorized-private-reference reading capability to identify the
applicable office unit value in VA/ft² and its notes. Then identify the exact
applicable whole-load all-other-occupancies row under 220.45; do not borrow
hotel/motel/warehouse or tiered factors. Record edition, table, occupancy, row,
units, printed/PDF page and source identity. Show the selected values and notes
to the electrician, obtain confirmation, then execute the canonical script.
Do not ship a table or infer values from memory. Source availability and
restrictive notices do not prove a license; keep authorization uncertainty
explicit. Label simulated confirmations as authored simulation.

Confirm this is only the minimum general-lighting component. Actual luminaire/
driver loads, show windows, track/special lighting, receptacles, motors and
other components need their own methods. Do not present a partial component
as the building's full connected or service load.

## Preserve the already-included continuous multiplier

The source table's unit values **already include continuous-load treatment**.
Do not add another multiplier, divide one out, or reclassify the output as
noncontinuous. The returned provenance marks ordinary ampacity handoff as not
ready. A genuinely independent unfactored continuous/noncontinuous split is
required before the branch/feeder ampacity tools. Never set their unfactored
confirmation true just to obtain comparisons. Unknown/false confirmation must
remain held. The source's informational PF context is not a default PF or a
watts-to-VA conversion.

## Execute and explain

The agent can run this explicitly invented non-table example:

```sh
uv run fieldcraft calculate lighting-load-2023 --input examples/calculations/lighting-load.json --format markdown
uv run fieldcraft calculate lighting-load-2023 --input examples/calculations/lighting-load.json --json
uv run fieldcraft tools lighting-load-2023
```

For an authorized task, use a quoted input path in the private job folder. If
the tool cannot run, explain the missing capability and do not substitute model
arithmetic. Correct from evidence and rerun when inputs change.

Use the returned minimum VA/kVA and substituted math. Inspect disposition and
reasons, not only `completed`; unsupported or unknown scope returns no minimum
VA result. Demand is for this component, not branch-circuit number. Unknown
adoption can remain a study; it does not establish governing law. Preserve the
already-factored provenance in both explanation and saved records.

Offer paired sheet/results with source values, notes, area/classification,
snapshots, method/reference identity, hashes, precision and the held downstream
handoff. Save a new authorized result outside the toolkit, preserving prior
calculations and user edits. Host tools handle Word/PDF; sharing needs explicit
authorization. Keep qualified review and complete installation/load acceptance
open until separately established.
