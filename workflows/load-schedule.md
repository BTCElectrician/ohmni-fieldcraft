# Build a supplied load schedule

Say “Help me organize these loads.” The agent confirms each load and source,
runs Fieldcraft, and shows the entries and totals. This is a study schedule,
not a service or feeder calculation.

## Agent: collect, run, and preserve

Read available nameplates and drawings; show ambiguous values for electrician
confirmation. For each entry, collect apparent power in VA, a demand factor
between 0 and 1, and separate source references for the load and factor.
When a code-based factor is needed, use the host to read the applicable
authorized private reference, identify the edition, provision, selected row
and relevant notes, and show the value and citation for confirmation. Confirm
what the factor represents and its authority. Never invent a demand
factor or convert amps, kW, horsepower, or breaker ratings into VA by guessing;
use an appropriate checked method if its prerequisites are met. The sum of
apparent VA is a simple arithmetic schedule, not exact mixed-power-factor
aggregation or proven coincident demand.
For each entry preserve whether continuous-load treatment was already included,
not included, or unknown. Do not turn the schedule total into an unfactored
branch or feeder input automatically: factors have already been applied, and
the independent load classification and applicable scope still need review.

Each entry applies one supplied factor to its entire VA value. This tool does
not select stepped demand bands or split a load into them; keep a tiered rule
unresolved unless each band and its applicability are separately established.

Use `fieldcraft tools load-schedule` for the schema. Execute `fieldcraft
calculate load-schedule --input <confirmed file> --json` and save the paired
input, result and sheet in the job folder. Preserve original entries when
creating alternatives, rerun the script and explain changes. Missing phase
loading, neutral, motors, continuous loads, demand provisions, adopted edition,
service, feeder and equipment checks stay unresolved. Do not select equipment
or declare code compliance from these totals. Qualified technical review and
real host acceptance remain pending; never substitute model arithmetic when the
script is unavailable.
