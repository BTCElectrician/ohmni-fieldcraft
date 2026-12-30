# Calculations: the engine

Fieldcraft has one calculation engine. It carries its own code tables and asks
only for job facts: sizes, lengths, counts, nameplates, readings. Use it first
for voltage drop, box fill, conduit fill, fault current, transformers, power,
equipment grounds, cable pulling, wire ampacity and derating, continuous loads,
and adding load to a service. It also covers motors and motor feeders, air
conditioning and refrigeration units, lighting layouts, offsets and rack bends, pull boxes, trapeze racks, power factor and harmonics, arc-flash
data sheets and a whole one-line.

## Choose the edition for the job

Ask for the jurisdiction and the date the adoption ordinance uses. Read the
worksheet's code basis and the job's adoption record separately. The engine
has 2017 and 2023 NEC tables. Some methods are edition-independent. Others
have their own default edition. An unresolved edition or a job under 2020
can put the code check on hold. Depending on the method, the worksheet may
show a provisional comparison or compare both supported editions. Report
only the comparisons actually returned. Keep the hold visible even when
the numbers agree. Never substitute a supported edition for the adopted one.
The
`commercial-service-study` selects NEC 2017 or 2023 from those job facts.
It checks phase load, neutral ampacity and minimum size, copper ampacity
and direct service protection from a complete sourced demand schedule for
one ordinary four-wire wye service. Read
[its skill](../../src/ohmni_calc/skills/commercial-service-study/SKILL.md).
For a national study, give the intended edition directly. Confirm the
schedule edition in `load_basis_edition` before comparing.

For a permit authority outside the built-in routes, use the
[job code profile](../sources/job-code-profile.md). Confirm
the actual permit issuer and the date event from this job's records. Read
the authority's adoption source and save the permit facts and sourced
profile as `job_code` in the calculation input. Use an empty or partial
`job_code` when the evidence is missing so the local check stays on HOLD.
Use this input by itself, without the older `jurisdiction` or town inputs.
The worksheet separates any supported local finding from the NEC comparison.

For Naperville, the [fictional DPU-E service](../../examples/calculations/naperville-commercial-service-study.json)
shows the job records needed for a bounded local check. Ask which dated utility
letter, schedule, one-line and nameplates support the actual job before supplying
those fields. For Chicago, record the service-entrance raceway and disconnect
location. The worksheet identifies the Title 14E comparisons and remaining site review.

When the drawing prints a load study for an existing board (a peak demand
row, a 25 percent row citing 220.87, added and removed loads), or the utility
or an engineer gives the existing demand as a figure, run
[existing-plus-new-load](../../src/ohmni_calc/skills/existing-plus-new-load/SKILL.md).
Raw meter readings go to `load-study`.

When the drawing prints a phase-assigned panel schedule but no engineer's
phase calculation, run
[panel-schedule-loads](../../src/ohmni_calc/skills/panel-schedule-loads/SKILL.md)
first. Write each schedule row down (or, when the job folder holds an Ohmni
Oracle export, copy them with `oracle-panel-rows` as
[use an Oracle export](../../workflows/use-an-oracle-export.md) says), mark each row continuous,
nonlinear and receptacle or not from the drawing, run the tool, and merge its
`commercial_service_study_input` into the study. That gives the study its
loads with `load_basis_established` true and the label "Fieldcraft
reconstruction from <sheet>, not the engineer's phase calculation", and the
current-carrying conductor count to use. Label anything else the drawing does
not say (30°C ambient, 90°C insulation, an ordinary installation) as assumed
for the electrician to confirm. Leave the fault check open unless a utility
fault record and the device interrupting rating are in hand.

For a public sealed drawing run all the way through, see the
[Bullhead City restroom service](../../examples/calculations/bullhead-city-service/README.md).
It is a national 2017 study. Each input that is not on the drawing is labeled
as assumed in its own basis field.

A local job where edition, local amendments or required table evidence is
unresolved returns HOLD. When the edition is known and the supporting job
inputs agree, the worksheet may show provisional arithmetic. Other engine
methods name the edition they can use and place incompatible comparisons on
HOLD.

## Long or large feeders: work the pull too

A feeder check is not finished at ampacity and voltage drop when the run is
long or the wire is big (a 200 ft run of 4/0, say). Also work the pull.
Never write "not checked" for a pull the tools can do.

- When the route is drawn or the electrician can describe it (straights,
  bends, risers, pull points), run the engine's
  [pulling-tension](../../src/ohmni_calc/skills/pulling-tension/SKILL.md) for
  600 V building wire in conduit. For a cable it does not list, or to compare
  pull directions section by section, use
  [cable route](cable-route.md), [cable pull](cable-pull.md),
  [cable bend](cable-bend.md) and [cable bend pressure](cable-sidewall.md)
  with the maker's weight and friction.
- When the drawings show only the two ends and a length, say plainly that the
  route is not drawn, so the pull cannot be worked yet, and ask for the route
  (or a field walk) that would let you work it. Do not invent bends.

## Before you run anything

Read the current job facts and use the shop profile for vocabulary and
explanation depth. Ask about the exact part of the job being checked. One
job can include MC branch runs, conduit feeders and several kinds of
boxes. Choose a tool for the actual question. For box fill on a nonmetallic
box, ask for its marked volume and confirm what enters or occupies this
box, including the wiring, grounds, devices and internal clamps. Follow the
calculator's own input list. For a fill check on the box in front of them,
set `existing_box_only` to true so the worksheet stays with its marked or
verified volume and confirmed contents. If the cable, connector, box or local
installation requirement is outside the verified comparison, report that
separate question as unresolved. A volume result is evidence only for the
fill comparison. Ask for the actual raceway and contents when the
electrician wants conduit fill.

1. Read the engine's front door,
   [ohmni-field-engineer](../../src/ohmni_calc/skills/ohmni-field-engineer/SKILL.md).
   It picks the calculator, says which ones chain, and says what never to do.
2. Read that calculator's own skill, `src/ohmni_calc/skills/<name>/SKILL.md`
   (`uv run fieldcraft tools <name>` prints its path as `ask_from` and an example
   input). Ask what it lists, one or two questions at a time, in the
   electrician's own words. Never fill in a missing fact.
3. Read live inputs back and get a yes. When reviewing a print set, use
   the [drawing-study rule](../../workflows/print-checks.md) for facts established on paper.

## Run it

From the unzipped Fieldcraft folder, use Python 3.12+ and uv.
Replace the example paths with the approved private job folder. Use only the
`example` field of the first response as a practice input. For real work,
write a separate input from confirmed job facts, never from sample defaults.

```bash
uv run fieldcraft tools voltage-drop
uv run fieldcraft calculate voltage-drop --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
```

Run each command separately. The second prints the worksheet and saves
the input, result, `sheet.md` and, when available, `sheet.svg` together in
a new folder. Run it once. Do not chain commands or redirect the output.
With the installed Fieldcraft package, use the same commands without
`uv run` from the environment containing `fieldcraft`.

Ask what town the job is in. For the City of Chicago, add
`"jurisdiction": "chicago"` to the input. For a DuPage County town (31 towns and
unincorporated DuPage), add the town, for example `"jurisdiction": "naperville"`;
a town the engine does not know is refused with the list. A town run can also
need `permit_date`, `occupancy`, `nm_use`, `use_insulation` or `circuit_kind`;
the engine asks for them by name when they matter. Chicago uses Title 14E
with the 2017 NEC as its base. Supply the Chicago permit application date
when known, especially for older jobs. For Naperville use the date plans
were submitted. Its 2023 edition applies from April 1, 2026. Its 2017
adoption covers submissions from March 1, 2019 through March 31, 2026.
Earlier submissions need confirmation from the city. For jobs outside
the listed jurisdictions, use the job code profile above and read back
the exact local question the worksheet can support.

Name a raceway by what it is: EMT, rigid, IMC, PVC 40. A bare "steel" is only
the voltage drop column for steel pipe, never a fill or bend pipe, and a bare
"galvanized" or "plastic" is refused. If the engine refuses a word, ask the
electrician what the pipe or cable is; do not pick one for them.

## Read the answer back

Answer first, in one or two lines. Then say every failed or marginal check and
every warning. The worksheet names the adopted code, the edition the
calculator used, and the references checked against the printed code, with
their dates. Give the scope the worksheet reports, including anything not yet
checked. If it says **CODE CHECK ON HOLD**, keep the numbers provisional and
name the missing table, permit date or local rule. If it says **OVERALL
CONCLUSION OPEN**, there is no overall answer yet: say what was established
and what failed, then name each open check and the document or fact it
still needs. Read any "Local code in
<Town>" question to the electrician.

## When the engine does not have the value

The engine reads code values only from its own tables. When the job needs a
value the tables do not hold, use the Fieldcraft tool that takes it from the
user, and keep the source of that value:

| The job has | Use |
| --- | --- |
| A manufacturer's or engineer's R and X for the conductor | [voltage drop with a given impedance](voltage-drop.md), or [conductor options](conductor-options.md) to compare several |
| A supplied round raceway and individual round insulated wires, including mixed diameters | [2023 conduit fill study](conduit-fill-study.md) |
| Draw the fill from dimensions, including a round cable as one object | [conduit fill picture](visual-toolkit.md) |
| A load to size a transformer from, with the maker's list of sizes | [transformer calculations](transformer-capacity.md) |
| A cable the engine does not list, with its weight and friction from the maker | [cable pull](cable-pull.md), [cable bend](cable-bend.md), [cable bend pressure](cable-sidewall.md) |
| An ampacity from a table or condition the engine does not carry (tray, free air, 1250 kcmil and up, DC, engineering supervision) | [2023 branch ampacity](branch-ampacity-2023.md) or [2023 feeder ampacity](feeder-ampacity.md) |
| A calculated baseline (not meter data) for a load addition | [commercial load addition](commercial-addition.md) |
