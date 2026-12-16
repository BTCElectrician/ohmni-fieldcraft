<img src="../../docs/assets/blue-hour-guide.jpg" width="540" alt="Ohmni Fieldcraft — Chicago at blue hour">

# Finchglass Bindery · practice job

**Want to check the answer yourself?** Start with the [foreman's question](challenge.pdf).
Read the four sheets before opening the [marked answer](marked-answer.pdf).
Both PDFs contain links to the full sheets. No account is needed.

The [two readings for the air handler](second-opinion.json) show the
numbers behind the comparison. Ask your agent to run that file, then
test a separate copy with only the first length changed to 240 ft.
The worksheet should stop on the mismatch. Matching entries still need
a check against the actual note. Keep the original example intact.


We have a rack to lay out and equipment to order. A revised plan just came in.
What would you hold up, and why?

Open Fieldcraft in your AI app and say this.

> Work from the four PDFs in the practice job's [Prints folder](Prints/).
> Treat the values you can verify on the current sheets as confirmed for
> this exercise. Ignore the worked answer. Before I order equipment or
> rough in, show me what changed, what the numbers say and which details
> you still need. Show me where you found each issue.

Everything here is fictional. Keep any new worksheets in a separate practice
folder outside Fieldcraft.

[Open the sample field brief with the marked route and all four sheets](field-brief.pdf).

## What the crew should catch

**Hold the exhaust fan order.** The [one-line](Prints/E-001_rev0_2026-11-18.pdf)
and [power plan, note 2](Prints/E-201_rev1_2026-11-18.pdf) show 480 V
three-phase from MDP-1 to EF-4. The
[mechanical schedule, EF-4 and M-2](Prints/M-601_rev0_2026-11-18.pdf)
calls for a factory 208 V three-phase package with no step-down transformer.
Get a coordinated answer on the package, supply and disconnect. The
penetration detail 4/M-503 is missing. The dashed line gives no length or
elevation. Leave the wall opening and footage open.

**Recheck the air-handler branch before committing to the rack or wire.**
[The old plan](Prints/E-201_rev0_2026-11-04.pdf) showed a 240 ft direct run.
The issue register on E-001 replaces it with E-201 Rev 1. Note 1 now takes
AHU-2 around the production floor on the north rack, **420 ft one way**.
Use the 63 A and 0.88 lagging power factor from M-601 and the #6 copper
impedance and 480 V basis from E-001. Holding everything but length constant
gives the following running voltage-drop estimates.

| Route | Drop | Compared with the job's 3% limit |
| --- | --- | --- |
| 240 ft, historical length only | 12.38 V · 2.58% | Below |
| 420 ft, current drawing | 21.66 V · 4.51% | Above by 7.26 V |

Ask for the revised conductor or route decision and check its effect on
raceway, terminations and the pull. These estimates cover running voltage
drop alone. The 3% criterion came from this job.

**Keep T-1 separate.** The stated 185 A balanced load at 208 V is 66.65 kVA,
or 88.87% of the 75 kVA nameplate. E-001 shows T-1 feeding LP-1. The two
mechanical branches come from MDP-1. The remaining arithmetic capacity
doesn't establish an alternate supply for the fan.

## Check the work

The [four selected checks](checks.json) include the current route, transformer,
equipment conflict and missing route. The expected comparison failure is
intentional. Ask the agent to use the [grouped check workflow](../../workflows/print-checks.md)
and explain all four results. Ask for a separate historical comparison
changing just the route length. No code, fault-duty, protection, installation
or purchase approval is implied.
