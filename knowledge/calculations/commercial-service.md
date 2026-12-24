# Commercial service load

<img src="../../docs/assets/spellbook/service-load.svg" width="100%" alt="Bar chart of phase A worked two ways. The bid needs 107 A with the phase angles and 117 A added straight, under the 125 A main. The addendum with 30 kW of heat needs 149 A with the angles and 165 A added straight: over the 125 A main either way, and inside the 150 A 1/0 copper only with the angles.">

[Back to the spell book](../../tools/README.md) · [Method record](#method-record)

## Learn it yourself

A service has to carry its load on its worst phase. Add up the amps on each
phase. Anything that runs three hours or more counts at 125%; that's a
**continuous** load. The rest counts at 100%. Then hold that number up
against three things: the main, the wire at its terminals, and the wire
after derating.

### The math

| Step | How |
| --- | --- |
| 120 V load on one phase | VA ÷ 120 |
| 208 V load across two phases | VA ÷ 208, on **both** phases it touches |
| Minimum for the main and the terminals | continuous × 1.25 + noncontinuous |
| Load for the derated wire | continuous + noncontinuous, no 1.25 |

**Two ways to add up a phase.** A 208 V load's current on a phase sits 30
degrees off the 120 V loads there, and two 208 V loads that meet on one phase
are 60 degrees apart. Added at those angles, the phase comes out lower. That's
the figure a panel schedule shows. Added straight, as if every current were in
line, you get a safe bound that is never too low. The check works every phase
both ways:

- **PASS**: it passes even added straight.
- **FAIL**: it fails even with the angles.
- **MARGINAL**: it passes with the angles but not added straight. That goes to
  the engineer, who owns the demand figures.

Three checks, and all three have to pass:

1. **The main** is at least the minimum.
2. **The wire at its terminals** (the 75°C column) is at least the minimum.
3. **The wire after derating** (90°C column × the derating factor) is at
   least the plain load.

The main also has to protect the wire. This check holds the main at or
below what the wire carries after derating. The code's next-size-up rule
can allow one size more; this check doesn't use it (see below).

### Worked example

This is the [Northline practice job](../../examples/calculations/northline/README.md),
208Y/120 V, 1/0 copper, a 125 A main. Phase A carries 1,200 VA of lighting and
1,200 VA of air handling (both continuous) and 2,400 VA of plug load
(noncontinuous), all at 120 V. The electric heat is split into three equal
banks, A-B, B-C and C-A, so phase A carries two of them. The heat counts as
continuous.

**At bid, 18 kW of heat,** 6,000 VA a bank:

1. Lighting and air handling: 1,200 ÷ 120 + 1,200 ÷ 120 = 20 A
2. Each heat bank: 6,000 ÷ 208 = 28.846 A. Added straight, the two make
   57.692 A. With the angles they're 60 degrees apart:
   2 × 28.846 × 0.866 = 49.96 A.
3. Noncontinuous: 2,400 ÷ 120 = 20 A
4. Minimum, added straight: (20 + 57.692) × 1.25 + 20 = **117.12 A**.
   With the angles: (20 + 49.96) × 1.25 + 20 = **107.45 A**.
5. Main 125 A, pass. 1/0 at terminals 150 A, pass. 1/0 after derating
   (the practice job counts four current-carrying wires, neutral included):
   170 × 0.80 = 136 A against 97.69 A added straight, pass.

**After the addendum, 30 kW of heat,** 10,000 VA a bank:

1. Each heat bank: 10,000 ÷ 208 = 48.077 A. Added straight: 96.154 A.
   With the angles: 2 × 48.077 × 0.866 = 83.27 A. That's about what a panel
   schedule shows: 10,000 VA on the phase ÷ 120 V.
2. Minimum with the angles: (20 + 83.27) × 1.25 + 20 = **149.09 A**.
   Added straight: (20 + 96.154) × 1.25 + 20 = **165.19 A**.
3. Load for the derated wire: 123.27 A with the angles, 136.15 A added
   straight.
4. Main 125 A: **FAIL** either way. 1/0 at its terminals, 150 A:
   **MARGINAL**, it covers 149.09 A but not 165.19 A. 1/0 after derating,
   136 A: **MARGINAL**, it covers 123.27 A but not 136.15 A.

Only the main truly fails. The wire is the engineer's call: with the angles
it carries the addendum, by less than an amp at its terminals.

**Why a bigger main alone falls short.** The main has to cover phase A and
stay at or below what the wire carries after derating. On the 1/0 that's
136 A, and phase A needs 149.09 A even with the angles. No breaker fits in
between, so the wire has to change too. The practice job tries the fixes in
turn:

- 150 A main on 2/0 (175 A terminals, 156 A derated): the wire passes. The
  main covers 149.09 A with the angles but not 165.19 A added straight:
  **MARGINAL**, a hair inside. It goes to the engineer.
- 175 A main on 2/0: the main covers 165 A, but it's bigger than the 156 A
  the wire can carry after derating. **FAIL**. The next-size-up rule might
  allow it; that's the engineer's call, not this check's.
- 175 A main on 3/0 (200 A terminals, 180 A derated): passes either way.

So it's a bigger main **and** bigger wire, a change order, not a breaker
swap. Price the 175 A on 3/0, which passes either way, and ask the engineer
whether the 150 A on 2/0 will do.

### Try these

1. Phase A has 60 A continuous and 30 A noncontinuous. The wire is good for
   115 A at its terminals. The main is 100 A. What passes?
2. A 12,000 VA heater, a continuous load, is connected A-B at 208 V. Phase A
   also has 20 A of continuous lighting. Does a 100 A main cover phase A?

<details>
<summary>Answers</summary>

1. 60 × 1.25 + 30 = 105 A. The wire passes (115 A). The main fails
   (100 A). They're separate checks.
2. Heater: 12,000 ÷ 208 = 57.7 A. Added straight: 57.7 + 20 = 77.7 A
   continuous, × 1.25 = 97.1 A. With the angles (the heater current sits
   30 degrees off the lighting) it's about 94.6 A. A 100 A main covers it
   either way, barely. Check the other phases and the derated wire before
   you call it good.

</details>

### When to stop and ask

- **The phases aren't the same.** Run every phase. The worst one decides.
- **The load list came from someone else's demand figures.** This check uses
  the loads it's given. The engineer owns the demand calculation.
- **It reads MARGINAL, or passes or fails by a hair.** Get the engineer's
  answer in writing before you price around it.
- **You want the next size up.** This check doesn't take any next-size-up
  allowance for the main. Ask before you rely on one.
- **The neutral, grounding, fault current or utility are in question.**
  Each of those is its own check.

Ampacities and sizes come from the job's drawings and the code tables, not
from this page.

### Have your agent check you

> Run commercial-service-study on the Northline Bid and Addendum inputs.
> Show me phase A, and show me why changing the main alone falls short.

## Method record

The lesson above uses `commercial-service-study`, which checks a wye
service phase by phase. Its method is on its
[agent page](../../src/ohmni_calc/skills/commercial-service-study/SKILL.md)
and in the [Northline worksheets](../../examples/calculations/northline/README.md).
The record below is for `commercial-service-2023`, the older check for a
single-phase or balanced service, and is what a reviewer checks for that tool.

Supply a conductor-count adjustment as a decimal at or below 1, for example
0.80 for 80%. The bound does not verify the selected factor. Temperature
correction has a separate source and can exceed 1; see the source record in
[feeder ampacity](feeder-ampacity.md).

Use the [workflow](../../workflows/commercial-service.md) to compare a complete established ordinary commercial office load basis with separately sourced service conductor, disconnect and bus ratings. This is a service-specific numerical study, not utility deliverable capacity or installation approval. The [example](../../examples/calculations/commercial-service.json) uses invented non-table data, including an invented64A service minimum; it is not a source lookup.

Original2023 sources were visually checked:230.42(A)(1)/(2)/(B), printed70-110/PDF113, and230.79(A)–(D)/230.80, printed70-113/PDF116. Service conductors have separate ordinary load and post-adjustment requirements, plus a service-category minimum. The narrow path requires one non-dwelling all-others service with more than two branch circuits, one same-voltage single-phase AC supply/disconnect, and a privately sourced confirmed applicable230.79(D) minimum. Grounded-conductor sizing, parallel conductors, multiple services/disconnects, busways, special systems and exception reliance are unsupported. Unknown required scope/source answers hold ALL service arithmetic.

The service load reuses existing raw minimum-lighting, actual driver/luminaire, office receptacle, classification and complete-inventory gates. The whole-service inventory is separately sourced and confirmed; matching a feeder inventory does not by itself establish whole-building service scope. Every category must reconcile, with no silently omitted HVAC, motors, heat, kitchen, EV or other special load. Other ordinary equipment may enter through the established separately sourced/classified current path. Special served loads require another method. Actual lighting below the already-factored source minimum, unknown treatment or a stale/inexact current split remain held. No minimum divide, repeat demand or automatic reclassification occurs.

The retained separate feeder conductor's ratings are never evaluated or used to limit the service. The service candidate has its own base ampacity, adjustment base, temperature/count factors, same-conductor and terminal confirmation, plus independent source-confirmed disconnect/bus ampere ratings at the applicable voltage. Canonical shared kernels provide the ordinary continuous/noncontinuous floor, maximum load, adjustment product and single-phase current-to-kVA conversion. The selected service minimum is conservatively applied at both conductor bases. The ordinary floor/minimum is also used as a conservative sufficient equipment-rating threshold; this is not a claim that230.79 alone mandates that continuous multiplier for every disconnect, and it does not size an overcurrent device.

Output preserves each separate comparison. The lesser supplied disconnect/bus rating is reported as supplied equipment current/kVA capacity only. It is not verified utility supply capacity, a total service approval or an addable spare-load allowance. No rating-minus-load difference is offered as permission to add a load. Adequate supplied ratings under these conservative gates do not resolve protection, grounding, neutrals, listing, utility conditions or all other service rules.

The inspected local source has a specific gap:PDF117 displays printed70-131/Article240 where the service sequence would continue;PDF118 resumes230.95. Full original230.90 protection text was not verified. Protection remains outside this method; a public development report is not automatically adopted law or proof of all exception interactions. The packaged `commercial-service-2023-v1.json` record retains source metadata.

No source table data, protected prose, PDF or page images are shipped. Publishing derived values and citations was decided on 2026-12-01. Governing adoption/amendments remain a separate assertion, with unknown adoption permitting only2023 study context. Qualified technical review and actual field/utility acceptance remain pending.

The shared service load gate requires the established input's `load_basis_confirmed` and `article220_calculated_loads_confirmed` to be true, `special_load_rule` to be false, and no requested exceptional reliance. False/unknown required load assertions withhold the complete service result; they cannot be bypassed by adequate service ratings. The separate feeder's conductor ampacity, same-conductor or adjustment confirmation is not a service-load prerequisite. Unknown unused exception eligibility removes no ordinary requirement.


### Balanced three-phase service capacity

The [invented balanced service example](../../examples/calculations/commercial-service-three-phase.json) preserves the original service inputs plus an explicitly balanced load inventory and separate `balanced_three_phase_service_inventory_and_equipment_scope_confirmed` assertion. Clear the legacy single-phase service assertion. Whole-service scope, service conductor/equipment sources and supplied minimum remain independent of feeder adequacy.

The service uses the exact same canonical raw C/N as the balanced feeder consumer, including its complete-source/balance, upward-display confirmation and prior load-basis gates. It does not recompute from rounded display candidates. Current thresholds apply to the studied balanced ungrounded LINE conductor; equipment ampere ratings are per-line. Canonical E01 converts to WHOLE-SYSTEM kVA using line-to-line voltage and sqrt(3), with no additional factor-of3 or L-N substitution. Equipment capacity is still not utility deliverability, spare-load authorization, protection/neutral/grounding approval or a qualified installation review.
