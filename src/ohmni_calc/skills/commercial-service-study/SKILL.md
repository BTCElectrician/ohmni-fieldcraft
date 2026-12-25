---
name: ohmni-commercial-service-study
description: Study an ordinary commercial wye service under NEC 2017 or 2023 from an established load schedule, with phase and neutral currents, conductor ampacity, and direct service protection.
---

When asked to check a commercial service, check the job records first for
the jurisdiction and when its permit application or plans were submitted.
Ask only for facts you cannot establish. Pass the jurisdiction and the
applicable date (`jurisdiction`, `permit_date`). For Naperville, give the
plan-submission date as `permit_date`. For Chicago, use the permit
application date when known. Fieldcraft selects the adopted edition for the
job. For a national practice calculation, pass the edition (`nec_edition`)
and label the result as a study.

Read the current one-line and established Article 220 load schedule. Find
the edition on the schedule or in a design-basis record that explicitly
governs it. Cite that record in `load_basis` and put the schedule's edition
in `load_basis_edition`. Confirm it matches the job's governing edition.

If the worksheet reports a missing or conflicting schedule edition, check
the current job records and revisions before going back to the electrician.
If those records resolve the discrepancy, update the input and rerun the
study in the same conversation. When the schedule was prepared under a
different edition than the job requires, look for an updated study that
applies to the same service. Use it if available. If the records leave a
gap, name the exact missing or conflicting fact and ask for the governing
schedule or confirmation. Show any independently supported findings while
you wait. When the evidence arrives, rerun with it and save the completed
result beside the earlier worksheet.
Confirm line-to-line and line-to-neutral voltages, ABC sequence and every
line-to-line or line-to-neutral connection, the fundamental VA and displacement
power factor, the leading or lagging direction, and the continuous load
classification. Preserve each source and ask which demand treatments were
already applied. This tool cannot derive an occupancy schedule or fill a
missing load from an equipment guess.

Confirm conservative harmonic bounds and the independently established neutral
ampacity floor with its source. The study checks both neutral ampacity and the grounded
conductor's minimum size from the applicable table. The study uses unreduced
neutral load.
The fundamental neutral current describes the supplied phase arrangement.
The neutral is worked two ways. The safe bound adds every line-to-neutral
current on all three phases, so it never depends on load cancellation, and the
neutral passes only on that. It fails only when it cannot carry the heaviest one
phase's line-to-neutral current or the supplied minimum. In between it is
MARGINAL, which is common on a balanced board: the engineer's maximum
unbalanced load (220.61) with the harmonics settles it. Each phase is worked two ways: with the phase angles, the way a
panel schedule counts a phase, and with every load's current added straight,
the safe bound. A phase conductor or main comparison passes only on the
straight sum, fails when it fails even with the angles, and reads MARGINAL in
between: the engineer's demand for that phase settles it. Read both figures
back. Confirm local amendments and the ordinary service scope before using
either conductor result.

This first version covers one ordinary nondwelling service above two
branch circuits, one set of 90°C insulated copper conductors in raceway,
75°C listed terminals, 30°C design ambient including any applicable rooftop
temperature adder, and three or four current-carrying conductors. Another
ambient or count holds only the after-adjustment comparisons and a protection
check that would need them; the terminal comparisons, and any failure that
does not depend on the adjustment, still stand. For three,
give a `neutral_exclusion_basis` identifying the source that confirms the neutral
carries only imbalance, nonlinear loads are not predominant, and exclusion is
permitted under the selected edition. This bounded method also requires a
zero conservative RMS neutral harmonic bound to use three. Four counts the
neutral and applies the reviewed adjustment. Use reviewed sizes from #8
through 4/0 and reviewed standard fixed-trip device ratings from 60 through
200 A. Confirm protection conditions including equipment limits and the
actual voltage.
For the fault checks, supply a complete independently established maximum
available fault value at the applicable line terminals with the device
interrupting and equipment short-circuit ratings. Set
`fault.complete_terminal_basis_confirmed` to true only after confirming the
maximum applies at the studied terminals and the ratings apply to that device
and equipment at actual voltage. A transformer-secondary estimate alone
leaves these comparisons on HOLD. Leave a rating or fault value out when it
is not known: a zero is refused as a typo. Equipment listing, coordination and the
full fault path still need separate review.

The agent runs `uv run fieldcraft calculate commercial-service-study` and saves
the inputs and worksheet in the job folder. Read any HOLD and its reason
before giving a conclusion. When the worksheet opens with OVERALL CONCLUSION
OPEN, the service is not approved. Read back the established and failed
checks with their numbers, then each open check and what it still needs.
When the drawing prints a phase-assigned panel schedule but no engineer's
phase calculation, do not stop at OVERALL CONCLUSION OPEN. Follow
[When the drawing prints a panel schedule](#when-the-drawing-prints-a-panel-schedule).
Only a drawing with no phase-assigned schedule at all is saved with
`load_basis_established` set to false and an empty `loads` list; the
worksheet then lists the stated values and every open item. Other copper sizes, other temperature ranges,
unverified local amendments, parallel sets, supply-side bonding, and
protection exceptions require separate review. Code-source verification
does not establish qualified technical or installation approval.

## When the drawing prints a panel schedule

1. Write the schedule rows down and mark each one continuous, nonlinear and
   receptacle or not, from the drawing. The
   [panel-schedule-loads skill](../panel-schedule-loads/SKILL.md) says how.
2. Run `uv run fieldcraft calculate panel-schedule-loads` with the same
   `nec_edition` or `jurisdiction` this study will use.
3. Merge its `commercial_service_study_input` into this study's input. That
   sets `load_basis_established` to true with the label "Fieldcraft
   reconstruction from <sheet>, not the engineer's phase calculation", and
   fills the loads, harmonic bounds, neutral minimum, conductor count and,
   for 3 conductors, `neutral_exclusion_basis`. Use that conductor count.
4. Take conductor sizes, terminal rating, the service device and the
   equipment rating from the drawing. Where the drawing is silent, state the
   standard assumption in `installation_basis` with the word "Assumed" and
   ask the electrician to confirm it: 30°C design ambient, 90°C insulation,
   one ordinary service, ABC phase sequence, power factor 1.
5. Do not invent fault values. Give the available fault only from a utility
   record or a drawing note that credits one, and the device interrupting
   rating and equipment SCCR only from the drawing, a submittal or the
   electrician. A rating you infer from a printed fuse class is an
   assumption: say so in `fault.source`. Without both, leave the fault
   fields out and the fault check stays open.
6. Read the worksheet back as usual. Say plainly that the loads are a
   Fieldcraft reconstruction, not the engineer's calculation.

## City service records

For Naperville, the engine workflow links a fictional example with the
`naperville_service` object filled in. Ask for the plans submission date,
permanent wiring method, serving utility, applicable standards revision,
individual metering, service and disconnect ratings, and the main disconnect's
type and position relative to the meter. Use the utility's dated demand in kW
for `utility_demand_kw`. Its service-class check uses demand established by
the utility. Identify the records for phase
balance, conductor approval, equipment approval, and utility fault data.
Set `utility_project_records_confirmed` only after checking that those
records apply to this exact schedule and equipment. Recheck their applicability
when a what-if changes conductor sizes, phase assignments, or equipment.
Record overhead or underground supply in `service_supply_method`, confirm
the identified full-size grounded conductor, and record the socket rating in
`meter_socket_rating_a`. The ordinary 208Y/120 V comparison uses
`standard_meter_socket_confirmed` for the DPU-E-approved ringless, seven-jaw
Form 16S lever-bypass arrangement. An underground service also needs the
job-specific DPU-E disposition on the disconnect arrangement in
`underground_disconnect_approval_source`.
Transformer-secondary fault data alone cannot establish the maximum available
fault at the service equipment. The documented DPU-E 2026.1 comparison covers
one permanent, individually metered 208Y/120 V service through 200 A.

For Chicago, use `chicago_service.source` to identify the one-line and
entry detail. Record `raceway`, `disconnect_location` (`outdoor`,
`nearest_point_of_entry`, or `other`), and `raceway_length_in_building_ft`
where known. Record `disconnect_readily_accessible`, `disconnect_in_bathroom`,
`ordinary_path_confirmed` and `existing_installation_addition` from the
job documents. The ordinary path excludes special high-rise multiple-service
and remote-control arrangements. Leave unknown facts out. The worksheet can
show a verified conductor adjustment, an unresolved service route, and a
known wiring failure on the same job.

## Source basis for this study

The worksheet lists each edition's sections, reviewed table selections and
printed pages. The neutral sizing rule uses 250.24(C)(1) in 2017 and
250.24(D)(1) in 2023. Both use the selected copper rows of Table 250.102(C)(1).
The original 2023 direct protection rule in 230.90(A) is on printed page
70-115. [NFPA Errata 70-23-5](https://docinfofiles.nfpa.org/files/AboutTheCodes/70/Errata%2070_23_5.pdf)
corrects a cross-reference in 250.24(D). Human technical review remains open.

## Run this check

From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

```bash
uv run fieldcraft tools commercial-service-study
uv run fieldcraft calculate commercial-service-study --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
```
