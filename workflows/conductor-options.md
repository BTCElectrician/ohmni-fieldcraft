# Compare conductor options

> Start with [the engine](engine-calculations.md)'s `voltage-drop`. Use this one to compare several conductor options side by side when each option's ampacity and impedance come from the user, not the code tables. It names no code edition.

Say “Compare these wire options for the longer route.” The agent confirms the
facts, runs Fieldcraft, and explains each constraint separately. This study
comparison does not select a conductor or approve an installation.

## Agent: collect and confirm

First follow [voltage drop](voltage-drop.md), including its scope and source
requirements, for every option. Obtain and confirm an applicable supplied
required ampacity and its source. For each candidate, obtain a separately
identified allowable ampacity that a qualified source has already determined
for the actual installation, with its source and revision. The tool does not
look up or derive conductor ampacity, temperature or conductor-count
adjustments, termination limits, overcurrent rules, motor rules or adopted-code
requirements. If the supplied ampacity does not include a required consideration,
leave that consideration open; never invent a correction or a code table value.

Use `fieldcraft tools conductor-options` for the schema. Confirm all inputs,
execute `fieldcraft calculate conductor-options --input <confirmed file> --json`,
and retain input, readable and structured results together in the job folder.
For a changed route, copy the original confirmed inputs into a new scenario,
change only confirmed facts, rerun and compare. Report whether each option is
below the supplied ampacity requirement and whether its estimated drop exceeds
a supplied limit; without a limit, the latter stays undetermined. Other
constraints, especially protection, short circuit, terminations, installation,
and upstream drop, remain independent. A passing comparison is not a final
wire choice. If the shared tool cannot run, do not substitute mental arithmetic.
Qualified technical review and real-host acceptance remain pending.

For a single comparison containing deliberately different circuit scenarios,
confirm the changes and set `confirmed_distinct_circuit_scenarios` to true.
Otherwise all options must share system, source voltage, load current, route
length, power factor and drop limit. The result calls out changed assumptions;
different conductor impedance alone is expected and does not need this flag.
