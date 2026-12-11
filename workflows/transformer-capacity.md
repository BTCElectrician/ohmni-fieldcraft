# Work through a transformer calculation

> Start with [the engine](engine-calculations.md)'s `transformer`. Use this one to size a transformer from a load (amps, kVA, or kW with power factor) with a reserve and the maker's list of sizes, which the engine does not do. Use the engine's `power` for a quick power or current conversion, and `electrical-power` here when the exact figure carries into another Fieldcraft calculation. This tool names no code edition.

**For the electrician:** say “Help me work through this transformer” and show
your agent the equipment information. It should ask what it needs, run the
calculation, and explain the answer. For a first try, ask for the fictional
sample. See [How to use Fieldcraft](https://github.com/BTCElectrician/ohmni-fieldcraft/blob/main/START-HERE.md).

**Practice and review.** Qualified technical review of this calculator is
pending. Use fictional examples for learning and review. A result is not
installation or equipment approval.

**Agent instructions below:** you collect and confirm inputs in conversation,
prepare the calculation file, execute the commands, and present the result.
Do not hand these steps to the electrician as a form or terminal assignment.
Use available source files before asking questions; confirm ambiguous readings.
When a value is corrected, update the draft inputs and rerun the calculation.

## 1. Establish the question and source

Ask whether the user wants capacity from a load, rated currents from a nameplate,
or an electrical power/current conversion. Read only the supplied equipment
information. Confirm ambiguous nameplate text with the user; do not infer a
rating, phase, or voltage from a photo. Keep private inputs outside this repo.

Read [the method and references](../knowledge/calculations/transformer-capacity.md).
For exact Schneider model EXN75T3H, use the checked data sheet values in the
[transformer module](../modules/transformers/README.md) and its reference
record, then run the same transformer calculator. Explain the data sheet's
conflicting 208.18 A "primary" current row every time; it stays unresolved.
For any other model, read the manufacturer sheet or nameplate the electrician
supplies, show the page or photo each value came from, and confirm the values
before calculating. A similar model name is never the same equipment.
Collect:

- Single-phase or balanced three-phase; RMS voltage basis. Three-phase uses
  line-to-line volts and line amps, not winding current or line-to-neutral volts.
- Transformer primary and secondary voltages, each greater than 0 and at most
  1000 V. The load voltage/system must match the secondary.
- Load basis: amps, total kVA, or electrical input kW. kW needs supplied total
  power factor in (0, 1]; motor shaft kW/HP is not electrical input kW.
- Source labels and a scenario/job identifier. Preserve units and revision in
  the source notes. The calculator does not authenticate the supplied documents.
- For sizing: explicit extra-capacity fraction (0 means none), manufacturer,
  product family, source and candidate kVA ratings. A capacity comparison cannot
  establish voltage, frequency, connection, environmental or listing suitability.
- Whether there is unbalanced loading, motor starting, nonlinear loading, or
  another special requirement (including connection, frequency, ambient/altitude
  or derating questions). Unknown is `null`; only explicit negative answers are
  `false`. Never set every flag false just to obtain a candidate.

For rated currents alone, load is optional. For mixed loads, do not simply add
breaker ratings or treat summed kW as kVA. This version takes a supplied total
load basis; deriving diversified demand, mixed-PF aggregation, split-phase leg
loading, open-delta banks and special-system design is outside its scope.

## 2. Execute the shared tool

Agent: from the toolkit checkout, use Python 3.12+ and uv. This demonstration uses only
fictional data and does not write output files:

```sh
uv run fieldcraft calculate transformer-capacity --input examples/calculations/transformer-capacity.json --format markdown
uv run fieldcraft calculate transformer-capacity --input examples/calculations/transformer-nameplate.json --json
uv run fieldcraft calculate transformer-capacity --input examples/calculations/transformer-withheld.json --json
uv run fieldcraft calculate electrical-power --input examples/calculations/electrical-power.json --json
```

For a real authorized input file, replace the example path with its quoted
private path. See [input examples](../examples/calculations/README.md). Run
`uv run fieldcraft tools transformer-capacity` for the complete input schema
and an example request.

If Python/uv or the package is unavailable, report that limitation and use
[optional tool setup](https://github.com/BTCElectrician/ohmni-fieldcraft/blob/main/tools/README.md). Do not produce a substitute calculated
answer from model memory. This workflow requires no provider API or subscription.

## 3. Read the outcome, not just the exit code

An execution status of `completed` means arithmetic ran, not that sizing was
approved. Inspect `values.disposition`, `values.reasons`, and the record limits:

- `capacity_candidate_only`: smallest supplied rating covering raw calculated
  capacity. Still preliminary, with equipment/application review outstanding.
- `withheld`: unknown/unsupported application, no candidate source, zero load,
  or no supplied rating covering capacity. Explain what is missing; do not pick
  a size anyway. Basic capacity arithmetic may still be present.
- `nameplate_arithmetic_only`: nominal full-rating currents and optional kVA
  loading percentage. These do not include losses, thermal suitability or safe
  available capacity. A percentage over 100 has `capacity_exceeded=true`.
- `incomplete`/`invalid_input`: ask the returned question or correct the input
  from evidence, then rerun. Do not change a documented value to make it pass.

Use the tool's returned quantities, not recomputed numbers in the explanation.
Retain the input snapshot, method/reference version and hashes, supplied source
labels, assumptions, and review state. Offer the returned Markdown calculation
sheet. For a saved calculation, add `--output-directory` with the quoted path
of the user-designated job folder outside the toolkit. Both electrical tools
create a new folder containing `sheet.md`, `result.json`, and `input.json` from
the same calculation. The JSON result carries the complete record and the sheet
shows supplied power factor, reserve, application answers, reported quantities,
and review limits. An identical result returns a conflict; preserve the earlier
folder, including user edits. A corrected input creates a different folder.
Do not overwrite an existing calculation or user-edited export to resolve a
conflict. Document rendering remains the host's responsibility.

## 4. Help the electrician understand the tool

Explain kVA as the apparent-power capacity being evaluated and show which input
changed the result. For example, 40 kW at supplied PF 0.8 is 50 kVA before any
extra capacity; changing an explicitly requested reserve changes the comparison.
Offer one variation if the user wants to learn. Do not force a quiz during work.

If asked for 10 practice problems, use fictional ratings, voltages and/or load
values within the supported balanced three-phase or single-phase inputs. Ask
whether to practice capacity, rated current, or both; default to rated current
one problem at a time. Give the kVA and line-to-line voltages explicitly for a
three-phase rated-current problem, let the electrician work it, and offer a
hint before the answer. Run every variant through the Fieldcraft electrical
calculator. Show the formula, substituted numbers with units, tool-checked
answer, and a quick reasonableness check. If a capacity problem includes motor
starting or unknown application conditions, keep the selection withheld;
never flip those flags merely to produce a selected size. Keep fictional
variations separate from the actual EXN75T3H manufacturer record. When a
printable set is requested, put the answer key after all numbered questions.

Conductor, breaker, grounding, code compliance, and final equipment selection
are separate questions. Preserve them as unresolved instead of implying that
this arithmetic answered them.
