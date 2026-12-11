# Compare a commercial motor or air-handler addition

> Start with [the engine](engine-calculations.md)'s `load-study` for an addition backed by meter or billing data. To size the feeder to a group of motors, use the engine's `motor-feeder`; for one unit's branch circuit, its `hvac-equipment` (an air conditioning or refrigeration unit) or `motor-circuit`. Use this one when the baseline is a calculated demand, or to compare several alternatives across several boundaries. This study names NEC 2023.

Start with the existing drawings and the proposed equipment. Read the source
labels back plainly: what is connected load, what is calculated demand, and
what is a motor output, drive input, minimum circuit ampacity or protection limit.
Keep conflicting values as named alternatives. Ask for only the missing facts
that change the answer; do not make the electrician complete a form.
Recorded conflicts are not automatically scoped to a particular source or
boundary. While any remain open, the tool holds established demand and demand
capacity verdicts and shows each arithmetic alternative as a sensitivity.
Separate phase, branch, neutral and fault outcomes still depend on their own
source and scope confirmations; they do not resolve the recorded conflicts.

Look in the job's drawing log and current electrical and mechanical sheets,
panel and service schedules, and saved equipment submittals first. Check the
equipment tag and feeder path across them, and use the selected product's
line-side rating when it is actually available. Keep the sheet or document
identity and revision with each fact. If the current revision, selected product,
or a source's meaning is unclear, say what was found and ask about that gap;
an older schedule or motor output is not a substitute for a selected drive input.

Record the existing feeder and service baselines separately, their exact source
revision and the proposed connected change. If the service headline and category
sum differ, preserve both alternatives. Show connected arithmetic even when the
demand method is unresolved. Do not replace a scheduled load with motor FLA.
When the schedule supplies individual exact entries, check their transcription
and sum them with the `load-schedule` tool before relying on a rounded headline.
Keep both the entry sum and printed headline with their sources; do not invent a
reason for a difference. If only a rounded value is available, label its
precision and keep resulting arithmetic approximate rather than presenting
extra digits as measured precision. Checking the drawing's transcription is
separate from confirming the current revision or installed conditions.

Use the host to read the selected manufacturer submittal and applicable2023
provisions. For ordinary simultaneous motor groups establish every motor's
applicable full-load current and the largest motor before and after. For drives
use the selected rated line-side input under430.122(D); output current is not a
substitute. Bypass, packaged combination equipment, special duty or demand
exceptions require separately established treatment. Retain an unresolved
scenario when the selected product information cannot be obtained.

Run `commercial-addition` using the schema/example the tool supplies. The agent
writes the private input and runs the tool; the electrician does not need JSON
or terminal commands. See [method and source limits](../knowledge/calculations/commercial-addition.md).
Save paired inputs/results/sheets in a new private job folder, preserving earlier
inputs and source conflicts. The motor-group change is added only when the
baseline already includes its old allowance and all other treatment is unchanged.
Otherwise present the number as a sensitivity, not a validated revised demand.
The branch, fault and neutral-connection facts in one study are shared by all
its alternatives. If alternatives use different equipment, ratings or neutral
connections, run separate studies with the applicable source facts for each.

For an unbalanced baseline get the established A/B/C current requirements and
phase mapping. Use the supported balanced motor-group change only at the same
confirmed voltage, or obtain a separately established added phase requirement.
Compare each phase against its own supplied base/terminal and adjusted ampacity;
never divide an unbalanced service total to claim phase capacity. A demand ceiling
must be independently established, not inferred from a breaker or bus rating.
For a supplied demand delta, confirm whether the addition itself is balanced
three-phase at each boundary before reporting its equivalent line current. A
single-phase or unconfirmed addition has no supported balanced-current result;
its independently established demand and phase comparisons can still be shown.

Keep branch conductor MCA, protection MOCP upper-bound and fault/SCCR checks
separate. Report known pass/fail comparisons even if available fault is missing.
The available fault needs its own source, confirmation at each relevant device
or equipment line terminal, and a separately confirmed complete applicable
maximum study. A transformer-only estimate or a protective rating source does
not establish that study. Unknown fault evidence holds the fault checks.
One shared available-fault value and the shared location/voltage confirmation
must apply at all terminals being compared. If values differ, study each
supported terminal separately; do not silently use one for both.
Fault inputs use amperes; convert source ratings in kiloamperes with the shared
`unit-convert` tool and retain both values and units in the source notes.
A panel AIC label alone does not identify a particular device's interrupting
rating or establish the equipment SCCR; source and confirm the actual device's
interrupting rating and the equipment SCCR separately. Either comparison may
remain unknown while the other is established.
No upper-bound check selects an acceptable breaker. A confirmed three-wire
addition contributes no direct neutral-connected load; existing neutral adequacy
still needs its own established study. For an explicitly requested duplicate
of drawn equipment, a separate named what-if may assume the same drawn
three-wire connection and show its zero direct neutral-connected load. State
that this is a conditional drawing-based assumption, not confirmation of the
new selected equipment or its installation; keep existing neutral adequacy
unknown. Record the drawing and assumption in the scenario and source notes,
and apply the connected-basis and connection confirmations only to that
hypothetical scenario. Those scenario inputs do not confirm the electrician's
approval, the actual product or the installed conditions.
The existing unbalanced and protection
tools may be used only when their actual input contracts are supported; do not
invent PF, phase mapping, an ordinary office inventory or a motor-free feeder.

Lead the report with what changes, what was checked and the source conflicts
that control the decision. No engineering or installation approval is implied.
Qualified technical review remains required before engineering-use promotion.
