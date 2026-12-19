# Adding a motor

<img src="../../docs/assets/spellbook/adding-a-motor.svg" width="100%" alt="Three motors on a 400 V feeder, 20 A, 10 A and a new 30 A fan motor. The motor group goes from 35 A to 67.5 A and feeder demand from 60 to 82.5 kVA, over the 80 kVA allowed.">

[Back to the spell book](../../tools/README.md) · [Method record](#method-record)

## Learn it yourself

A feeder with several motors carries the biggest motor at 125% and the rest
at 100%. When you add a motor, figure the group before and after. The
difference is what the new motor really adds. If the new one is now the
biggest, the extra 25% moves to it, so it adds more than its own amps.

### The math

| Step | How |
| --- | --- |
| Motor group | biggest motor × 1.25 + all the others |
| Amps added | group after − group before |
| kVA added, three phase | 1.732 × volts × amps added ÷ 1000 |
| New demand | demand before + kVA added |

Compare the new demand with the most the feeder is allowed to carry. That
ceiling comes from the engineer's load calculation, not from the breaker
size.

Motor amps come from the full-load current tables for the horsepower and
voltage (430.6), not from the nameplate.

### Worked example

A feeder has two motors, **20 A** and **10 A**. A new exhaust fan with a
**30 A** motor goes on it. Existing demand is **60.0 kVA**, the ceiling is **80 kVA**, and
the feeder is 400 V. That's a practice voltage that keeps the numbers round;
real jobs are usually 208 or 480.

1. Before: 20 × 1.25 + 10 = **35 A**
2. After: the 30 A unit is now the biggest. 30 × 1.25 + 20 + 10 = **67.5 A**
3. Amps added: 67.5 − 35 = 32.5 A
4. kVA added: 1.732 × 400 × 32.5 ÷ 1000 = **22.5 kVA**
5. New demand: 60.0 + 22.5 = **82.5 kVA**. The ceiling is 80 kVA, so it's
   **over by 2.5 kVA**. Hold and ask the engineer.

The common mistake is leaving the 25% on the old 20 A motor:
20 × 1.25 + 10 + 30 = 65 A. That's 2.5 A low. When the biggest motor
changes, refigure the whole group.

### Try these

1. A feeder has two 15 A motors. You add a 10 A motor. How many amps does
   the group go up?
2. A 480 V feeder has 12 A and 8 A motors. You add a 24 A motor. Existing
   demand is 100 kVA and the ceiling is 125 kVA. Does it fit?

<details>
<summary>Answers</summary>

1. Before: 15 × 1.25 + 15 = 33.75 A. After: 15 × 1.25 + 15 + 10 = 43.75 A.
   It goes up 10 A. The biggest motor didn't change, so the new one adds
   just its own amps.
2. Before: 12 × 1.25 + 8 = 23 A. After: 24 × 1.25 + 12 + 8 = 50 A. Added:
   27 A. kVA: 1.732 × 480 × 27 ÷ 1000 = 22.4 kVA. New demand: 122.4 kVA,
   under 125 kVA. It fits, with 2.6 kVA to spare.

</details>

### When to stop and ask

- **It's a packaged rooftop unit** or other HVAC equipment with a compressor.
  This motor method doesn't apply. Its nameplate shows MCA (minimum circuit
  ampacity) and MOCP (maximum overcurrent protection). Size the branch wire
  from the MCA and keep the breaker at or below the MOCP. The MCA already
  carries the 25% for the unit's own biggest motor, so don't add another
  25% on top. Ask the engineer how the unit counts on the feeder.
- **It's on a drive.** Use the drive's rated input current, not the motor's.
- **The feeder's existing demand isn't known.** Without it, the answer is
  only how much the load goes up, not whether it fits.
- **The phases aren't balanced** or the new load is single phase. Check
  each phase on its own.

Fault current, the neutral and the breaker are separate checks.

### Have your agent check you

> Run commercial-addition. Motors on the feeder are 20 A and 10 A, and
> we're adding a 30 A exhaust fan motor. The feeder is 400 V, demand is 60 kVA
> and the ceiling is 80 kVA. Show me the worksheet.

## Method record

The record below is what the calculator follows and what a reviewer checks.

Keep each source alternative visible. A panel VA entry, a motor output current,
a drive rated input and a packaged unit's minimum circuit ampacity answer
different questions. Resolving a source conflict requires the authorized design
or selected equipment information; the calculator does not choose a winner.
Because recorded conflicts are free text and not scoped to specific boundaries,
any open conflict holds demand and demand-capacity verdicts. The tool retains
conditional arithmetic for each alternative. Separately sourced phase, branch,
neutral and fault comparisons retain their own applicability gates; their
results do not resolve the conflict or approve the installation.

The `commercial-addition` tool preserves separate feeder and service baselines,
adds an independently established demand change, and compares only separately
established demand ceilings. It can recompute a complete ordinary motor/drive
group before and after an addition. It uses the largest current at each boundary;
a new largest motor changes the group's extra allowance. Baselines must already
include the old group, with other loads unchanged. Missing baseline confirmation
leaves a sensitivity result, not a revised demand determination.

For ordinary motors the supplied current must have an independently confirmed
430.6 basis. For drives the group uses applicable rated INPUT current under
430.122(D), not output current, motor FLA or measured operating current. Multiple
drive duty ratings require the selected applicable rating. Bypass, factory
combination equipment, special duties and demand exceptions are excluded from
the group method; an independently established package/group demand delta may
still be studied through the supplied method. Marked package MCA remains a
separate conductor requirement; do not add a second largest-motor allowance to
it without an independently established applicable method.

An unbalanced commercial baseline is not converted to a balanced current.
Optional A/B/C conductor comparisons require separately established baseline
requirements, phase mapping, candidate base/terminal and adjusted ampacities,
and applicable added requirements. A supported balanced motor-group current
change can be used for each confirmed phase boundary; otherwise supply an
independently established phase delta. No phase can pass by averaging the total.
These comparisons check conductor load current only, not protective devices.
The supplied demand-delta method reports a balanced equivalent line current
only when that addition is independently confirmed balanced at that boundary.
An unbalanced or unknown addition is not converted into phase current by
dividing its total VA; independent phase requirements remain usable.

Branch comparisons independently check a supplied MCA against a candidate's
corrected and terminal-limited ampacity, and a supplied MOCP against an OCPD
upper bound. The latter does not establish the required device minimum, type,
listing or starting performance. Available fault, interrupting rating and SCCR
are independent comparisons; the fault value needs its own source and relevant
terminal confirmation, plus a confirmed complete applicable maximum study,
separately from rating sources. An idealized transformer-only estimate is not
that study. The device interrupting
rating and equipment SCCR each need their own source and applicable-voltage or
configuration confirmation; a general rating note alone is insufficient.
Missing fault evidence does not erase known load arithmetic or an independently
established comparison.
A confirmed three-wire addition gives zero direct neutral-connected load delta;
it does not prove existing neutral adequacy or absence of harmonic effects.

### Source record

- NFPA, *NFPA70, National Electrical Code*,2023 edition:220.50(A), printed70-95/
  PDF98;430.24–26,70-345/PDF348;430.122(A)–(D),70-359/PDF362. Relevant original
  pages visually checked2026-11-08. Local source SHA-256:
  `9273516532adc31474eae7710988422d400e8ff6cdf82df4f38850190bcfd221`.
- Publisher access: [NFPA2023 edition](https://link.nfpa.org/free-access/publications/70/2023).
  The inspected local copy carries Free Access restrictions and a third-party
  watermark. No protected text, table rows or PDF are distributed here;
  publishing derived values and citations was decided on 2026-12-01.
- [Schneider Electric 0100DB2301, Load Planning](https://productinfo.se.com/0100db2301_elecdistfunddesignguide/viewer?docidentity=LoadPlanning-A48A0BDD&extension=xml&lang=en&manualidentity=DocumentTypeProductCategoryRangeNam-A482E1D1),
  motor feeder discussion under NEC Basic Feeder Circuit Sizing Requirements,
  read2026-11-08: corroborates the ordinary group method. This manufacturer
  guide is not governing adoption, a selected product submittal or a substitute
  for the original edition. Development proposals were not treated as law.
- Independent hand derivation: existing20A+10A motors give35A; adding30A changes
  the group to67.5A, a32.5A increase. At400V balanced this is
  22,516.6604983954VA. Adding a second10A instead changes35A to45A, a10A increase.
  These are authored numerical exercises, not published job examples.

Calculations use80-digit Decimal arithmetic and unrounded comparisons. Display
rounding is not source accuracy. Qualified technical review, governing adoption
and real-electrician acceptance remain open. Practice/review use
only; no installation approval or universal accuracy claim.
