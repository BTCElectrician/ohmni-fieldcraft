# Estimate voltage drop and compare a route

> Start with [the engine](engine-calculations.md)'s `voltage-drop`. Use this one only when the conductor's resistance and reactance come from the maker or the engineer instead of the code table, for example a cable type or size the engine's table does not list. The tool is `voltage-drop-given-impedance`. It names no code edition and takes the values as given.

Say “The feeder has to go another 140 feet. What changes?” Your agent should
help confirm the facts, run the same calculation for each route, and show
what changed. This is a study method awaiting qualified technical review; it
does not approve the conductor or installation.

## Agent: collect and confirm

Read the [method and source](../knowledge/calculations/voltage-drop.md). Ask
only for missing facts; inspect supplied drawings, product data and photos
when available, and have the electrician confirm what was read. Require AC
single-phase two-wire or balanced three-phase, source voltage across the load
(single-phase) or line-to-line (three-phase), load current, one-way route
length in feet, lagging power factor, and applicable AC resistance and
reactance in ohms per 1,000 feet from an identified source. Confirm that the
impedance reflects operating temperature, conductor configuration, raceway and
frequency. A wire size alone is not impedance data. Record source details,
revision and scenario label. A drop limit is optional but must be supplied and
identified; do not invent one or declare code compliance.

This method assumes one uniform run and a concentrated load at its end, with
negligible shunt capacitance and equal conductors. It does not model leading
power factor, unbalanced legs, parallel sets, distributed loads, starting
transients, or upstream drop. If the case needs these, explain the boundary
instead of forcing it into the inputs. The electrician owns the confirmed job
facts; source values still need verification.

## Run and preserve

Use `fieldcraft tools voltage-drop-given-impedance` for the schema and example. Save the
confirmed JSON in the user's job folder, then run `fieldcraft calculate
voltage-drop-given-impedance --input <file> --json`. Read the returned values, limitations and
record, and offer the readable Markdown from the same result. Do not calculate
or choose a conductor from memory if the tool is unavailable. The percent is
relative to the supplied source voltage; it is not regulation based on load
voltage. If the estimate is at least the source voltage, the load-voltage
estimate is withheld; investigate instead of treating it as a feasible design.

For each what-if, retain the original input and result, create a separate
scenario with only confirmed changes, run the same script, and show both
results and changed assumptions side by side. Never overwrite user edits.
Voltage drop is separate from ampacity, short-circuit, terminations, protection,
code and equipment requirements. No candidate is a complete conductor design.
