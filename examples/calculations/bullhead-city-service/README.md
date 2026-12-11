# Bullhead City restroom service: a worked example

This is a public bid job run all the way through Fieldcraft's commercial
service study. The job is the Bullhead City Community Park Restroom, city bid
25-P-003, at 1251 Hwy 95 in Bullhead City, Arizona. The sealed electrical
drawings are public:
[sheet E1.01](https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=1)
and [sheet E2.01](https://www.bullheadcityaz.gov/media/x5hjqlh1/06-electrical-fbo.pdf#page=2)
(permit set issued September 29, 2025).

The service is small: a 200 A, 208Y/120 V, 3-phase 4-wire service entrance
section with a 200 A fused disconnect (Class 'LPN-RK' fuses), fed underground
from a UniSource padmount transformer through 3 #3/0 + #3/0 N copper in 2-inch
conduit. It feeds one 200 A panel, Panel A.

**Read this first.** Some of these inputs are not on the drawing. Each one is
labeled "assumed" or "Fieldcraft reconstruction" in its own basis field in
[input.json](input.json) and in the table below. None of them is the
engineer's calculation or a UniSource record. The example shows how the math
runs on a real drawing. It does not check the engineer's design.

## The result

All seven checks pass. Nothing is left open.

| Check | Numbers | Result |
| --- | --- | --- |
| Phase conductor at terminals | 3/0 Cu at 75°C = 200 A against the worst phase's continuous floor, 99.11 A (phase A) | PASS |
| Phase conductor after adjustment | 3/0 Cu at 90°C = 225 A (three current-carrying conductors, no adjustment) against the worst phase load, 86.68 A (phase A) | PASS |
| Neutral conductor | 3/0 Cu neutral, 200 A at its terminals, against a 123.91 A conservative neutral bound | PASS |
| Grounded conductor minimum size | #3/0 neutral against the #4 minimum for 3/0 phase conductors (Table 250.102(C)(1)) | PASS |
| Direct service protection | 200 A fuse against a 200 A conductor and equipment ceiling | PASS |
| Device interrupting rating | 200,000 A against 13,900 A available | PASS |
| Equipment SCCR | 42,000 A against 13,900 A available | PASS |

The worksheet is [sheet.md](sheet.md); the full result is
[result.json](result.json).

The direct service protection check passes with no room to spare: 3/0 copper
is good for exactly 200 A at its 75°C terminals, and the fuse is 200 A. That
only works if the neutral is not counted as a current-carrying conductor. The
next section shows why it is not counted here.

## Why the neutral is not counted

Under 310.15(B)(5)(a), a neutral that carries only the unbalanced current is
not counted. Under 310.15(B)(5)(c), the neutral of a 3-phase 4-wire wye counts
only when the major portion of the load is nonlinear. "Major portion" means
more than half.

From the printed Panel A rows on E2.01, the nonlinear loads are:

| Load | kVA |
| --- | --- |
| Lighting (circuit 1 lighting 0.144 + circuit 3 0.703) | 0.847 |
| Exhaust fans EF-A1 to EF-A6 (circuit 1) | 0.6 |
| Ceiling fans (circuits 5 and 7) | 1.5 |
| Building sign (circuit 8) | 1.2 |
| Fire alarm panel (circuit 10) | 0.2 |
| Tamper and flow (circuit 12) | 0.2 |
| **Total** | **4.547** |

Every fan is counted as nonlinear to stay on the safe side. That share is:

- 21.7% of the 20.987 kVA connected (8.634 + 5.943 + 6.410; the sheet prints 21);
- 22.3% of the 23.36 kVA demand used here (5.21 kVA);
- 32.0% of the 14.207 kVA connected line to neutral, the only load that can put
  current on the neutral.

The water heater and the outdoor unit are 208 V line-to-line loads with no
neutral current. Receptacles and refrigerators are treated as linear. By every
measure the nonlinear loads are well under half, so the neutral is not
counted and the service has three current-carrying conductors.

The harmonic bounds match that reading. Each phase gets a generous allowance:
harmonic current equal to 50% of its nonlinear loads' current (A 11.85 A,
B 3.7625 A, C 3.34 A). The neutral bound is zero, because this method's
three-conductor path requires it. The real triplen current is small but not
zero. Adding all three phase allowances to the neutral would raise its bound
by about 23.7 A, to about 147.6 A, still well under the neutral's 200 A.

## Getting the loads from the panel schedule

The 20 load rows, the harmonic bounds, the neutral minimum and the conductor
count above were first worked by hand. The
[panel-schedule-loads](panel-schedule-loads/) folder does the same with the
`panel-schedule-loads` calculator. Its [input](panel-schedule-loads/input.json)
is the Panel A schedule written down row by row in kVA, with each row marked
continuous, nonlinear and receptacle or not from E2.01 and E1.01. One row
differs from the printed schedule: OU-A1 is entered as 1.145 kVA on each pole,
splitting E1.01's 2.29 kVA, where E2.01 prints 1.14 kVA per pole.

Merged into this study, its output gives the same loads, the same bounds,
3 current-carrying conductors and the same result: 99.11 A phase floor,
123.91 A neutral bound, all seven checks PASS. It states the nonlinear share
the same three ways: 21.7% of connected, 22.3% of demand and 32.0% of
line-to-neutral load. Its [worksheet](panel-schedule-loads/sheet.md) shows
each row.

## What-if: the neutral counted

The [what-if-neutral-counted](what-if-neutral-counted/) folder keeps an
earlier, deliberately harsher run. It treats every nonlinear load as if all of
its current were harmonic (100%) and all of that were triplen. That forces the
neutral to count, so there are four current-carrying conductors. It changes
nothing else.

| Check | Numbers | Result |
| --- | --- | --- |
| Phase conductor at terminals | 200 A against 113.92 A | PASS |
| Phase conductor after adjustment | 225 A × 0.8 = 180 A against 98.53 A | PASS |
| Neutral conductor | 180 A against 171.28 A | PASS |
| Grounded conductor minimum size | 3/0 against #4 | PASS |
| Direct service protection | 200 A fuse against a 180 A ceiling | **FAIL** |
| Device interrupting rating | 200,000 A against 13,900 A | PASS |
| Equipment SCCR | 42,000 A against 13,900 A | PASS |

With four current-carrying conductors, 3/0 copper takes an 80% adjustment,
from 225 A to 180 A, and a 200 A fuse is too big for it under the direct rule
in 230.90(A). An engineer clears that in either of two ways:

- **Don't count the neutral.** This is the main example above. The nonlinear
  loads are not the major portion, so 3/0 is good for 200 A at its terminals.
- **Next standard size up.** 230.90(A) Exception No. 2 allows a fuse that
  meets 240.4(B), the next standard size above the conductor's ampacity.
  Fieldcraft's direct method does not take that credit.

The what-if's [worksheet](what-if-neutral-counted/sheet.md),
[result](what-if-neutral-counted/result.json) and
[input](what-if-neutral-counted/input.json) are saved beside the main ones.

## Where each input came from

"E2.01" and "E1.01" mean the sealed sheets linked above.

| Input | Value | Source | Why |
| --- | --- | --- | --- |
| Code edition | NEC 2017, national study | E2.01 grounding notes cite the 2017 NEC. Bullhead City [adopted the 2017 NEC with local amendments](https://www.bullheadcityaz.gov/business-development/building-and-renovating/building-permit-forms-and-information/) (council approval April 16, 2024). | Fieldcraft has no Bullhead City or Arizona adoption record, so this runs as a national 2017 study. **Bullhead's local amendments were not checked.** |
| System | 208Y/120 V, 3-phase 4-wire | E2.01 panel heading and service entrance callout | Printed. |
| Phase sequence | ABC | **Assumed** | The drawing does not say. It does not change the sizing bounds. |
| Panel A loads | 20 rows, one per circuit or part of a circuit, on the phases the panel schedule prints | E2.01 Panel A schedule, with E1.01's equipment schedule | Printed. Connected totals rebuild to 8.634 / 5.943 / 6.410 kVA. The sheet prints 8.63 / 5.95 / 6.41. |
| Circuit 1 split | 0.144 kVA lighting + 0.6 kVA exhaust fans | E1.01 puts six 0.1 kVA fans (EF-A1 to A6) on A-1. E2.01's lighting total, 0.847 kVA, equals 0.144 + 0.703. | Printed. |
| Demand treatment by circuit | Lighting, exhaust fans, sign, water heater, outdoor unit at 125% (continuous). Everything else at 100%. | **Fieldcraft reconstruction from E2.01, not the engineer's phase calculation.** E2.01 prints the demand only for the whole building. | Each circuit takes the larger of the two treatments the drawing prints for it: E2.01's demand table or E1.01's equipment calc column. The total comes to 23.36 kVA, against the sheet's 22.6 kVA. |
| Water heater and outdoor unit | 4.5 kVA C-A and 2.29 kVA B-C, entered as 208 V loads | E2.01 circuits 35/37 and 39/41, E1.01 equipment schedule (21.63 A and 11 A) | Printed. Full line-to-line current is counted on both phases, which is more conservative than the panel's half on each pole. |
| Power factor | 1 on every row | **Assumed** | The drawing gives kVA only. The sizing adds current magnitudes, which depend only on kVA and voltage. |
| Harmonic bounds | A 11.85 A, B 3.7625 A, C 3.34 A, neutral 0 | **Assumed** | The drawing gives no harmonic data. See "Why the neutral is not counted". |
| Current-carrying conductors | 3 (neutral not counted) | **Fieldcraft reading of E2.01** under 310.15(B)(5)(a) and (c), not the engineer's statement | Nonlinear loads are 21.7% of connected load. |
| Neutral minimum | 57.25 A | **Fieldcraft reconstruction** under 220.61(A), not the engineer's neutral calculation | Phase A's line-to-neutral demand: 6,870 VA ÷ 120 V. E2.01 prints a full-size 3/0 neutral and NEUTRAL 100%. |
| Conductors | 3/0 Cu phases, 3/0 Cu neutral, one set in 2-inch conduit | E2.01 feeder schedule, line 200 A to SES; general note D (copper) | Printed. |
| Terminals | 75°C | E2.01 feeder schedule note: "75°C 1/0 and above" | Printed. |
| Insulation | 90°C (THWN-2) | **Assumed** | The drawing names no insulation. The method needs 90°C conductors. |
| Ambient | 30°C | **Assumed** | Note C keeps feeders below grade or in ceiling space and out of direct sun. Bullhead City summer air runs far above 30°C. Any conductor length in hot air needs a temperature correction that this method does not cover. |
| Service fuse | 200 A, fixed-trip, direct protection | E2.01 one-line: 200 A, 3P, 200AF, Class 'LPN-RK' | Printed. No exception credit taken. |
| Equipment limit | 200 A | E2.01 service entrance section, 200 A | Printed. |
| Available fault | 13,900 A | E2.01 one-line: "available fault per UniSource = 13,900 A.I.C. symm.", and the fault current schedule | Printed, credited by the engineer to UniSource. That it is the maximum at these exact terminals is **assumed**. |
| Equipment SCCR | 42,000 A | E2.01: "braced @ 42,000 A.I.C." and the fault schedule's SES rating | Printed. That it applies to the installed gear at 208 V is **assumed**. |
| Fuse interrupting rating | 200,000 A | **Assumed** from the fuse class printed on E2.01 | Class R fuses are listed at no less than 200,000 A. The approved submittal was not seen. |

## A cross-check against the drawing

Fieldcraft's fundamental phase currents come out to 72.74 / 49.86 / 53.70 A.
E2.01 prints "total connected amps by phase 72.7 / 49.9 / 53.7". That matches
at the drawing's precision, so the phase placement was read correctly.

## What a real comparison would still need

1. The engineer's own phase-by-phase demand and neutral calculation, with the
   harmonic basis and whether the neutral counts as a current-carrying
   conductor.
2. The approved gear submittal: the service entrance section's listed SCCR
   and the fuse's interrupting rating at 208 V.
3. UniSource's fault record for these service terminals, and transformer
   data if the fault current needs an independent check.
4. Conductor insulation, the actual route and its design ambient, and
   Bullhead City's local amendments.

This example does not cover Panel A. E2.01 lists 10,931 A available at
Panel A against a 10,000 A panel rating, protected by a series-rated
combination. Checking that combination is a separate job.

This is an electrician's study, not a stamped design. The engineer of record
and the inspector still decide.
