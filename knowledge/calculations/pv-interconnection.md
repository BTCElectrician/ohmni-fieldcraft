# Solar on the bus: where the solar ties in

<img src="../../docs/assets/spellbook/pv-interconnection.svg" width="100%" alt="An 800 A board with an 800 A main at the top and four 69.4 A inverters at the far end. 800 + 1.25 × 277.6 = 1,147 A, over 960 A. It does not fit; this bus takes 128 A, about 46 kW.">

[Back to the new technology chapter](../../tools/new-technology.md#solar) · [Method record](#method-record)

## Learn it yourself

When solar backfeeds a panel through a breaker, the bus can carry current
from two places at once: the utility through the main, and the solar
through its breaker. The bus is only built for so many amps. The load-side
rules keep the two together under what the bus can take.

- **The 100 percent rule.** The main plus 125 percent of the inverter
  current, no more than the bus rating. Works anywhere on the bus.
- **The 120 percent rule.** The same sum, no more than 1.2 times the bus,
  when the solar breaker sits at the **opposite end** of the bus from the
  main. With the two feeding from opposite ends, no spot on the bus can see
  both at full. Label the solar breaker so nobody moves it. On a
  center-fed panel it's allowed only in a dwelling, and there the solar
  can sit at either end (2017 adds "not both"; believed 705.12(B)(2)(3)(d)
  in 2017, (B)(4) in 2023; check your book).
- **The sum of the breakers.** Every load breaker plus the solar breaker,
  not counting the main, no more than the bus. Works on a lightly loaded
  board. The panel gets a label saying it has more than one source and the
  breakers can't total more than the bus. Tell the calculator the solar
  breaker you'll use; without it, a fit by this rule is MARGINAL.

The solar breaker is sized from 125 percent of the inverter's own
continuous current, next standard size up. A power control system can
hold the bus current lower, but it doesn't make that breaker smaller.

(Believed to match 705.12(B) in 2017 and 705.12 in 2020 and 2023.)

Why 125 percent of the inverter? The inverter can run at full output for
hours, so it's a continuous load on the bus.

### The math

| Rule | Fits when |
| --- | --- |
| 100 percent | main + 1.25 × inverter amps ≤ bus |
| 120 percent, opposite end | main + 1.25 × inverter amps ≤ 1.2 × bus |
| Sum of the breakers | load breakers + solar breaker ≤ bus |
| Most solar the bus takes | (1.2 × bus − main) ÷ 1.25, or (bus − main) ÷ 1.25 |
| Smaller main that fits | the standard size at or under 1.2 × bus − 1.25 × inverter amps |

Use the inverter's **maximum continuous output current** off the data sheet,
not kW over volts. Many inverters publish a current about 10 percent higher
than that, because they hold their power at low line voltage.

### Worked example

The foreman wants four 25 kW inverters, 69.4 A each at 208 V three-phase,
on an 800 A switchboard with an 800 A main. The solar breaker can go at the
far end of the bus.

1. Solar: 4 × 69.4 = **277.6 A**. × 1.25 = **347 A**.
2. 120 percent rule: 800 + 347 = **1,147 A** against 1.2 × 800 =
   **960 A**. It does not fit. It doesn't fit the 100 percent rule either.
3. Most this bus takes: (960 − 800) ÷ 1.25 = **128 A**. At 208 V three-phase
   that's 128 × 208 × 1.732 ÷ 1000 = **46.11 kW**.

So you tell him: "The 100 kW doesn't fit load-side on this board. The bus
takes about 46 kW. Here are your options."

### The ways out

Each one has something the job has to check before you commit to it.

1. **A smaller main.** 960 − 347 = 613 A, so a **600 A main** makes it fit
   with the solar at the far end. Needs: a load calculation, or a year of
   demand data, showing the building runs on 600 A, and a 600 A main that
   fits the board.
2. **A supply-side connection.** Tie the solar in ahead of the main,
   between the meter and the service disconnect (230.82(6)). The rule
   changed in 2020:
   - **2020 and 2023 (705.11):** add up the continuous output current of
     every source on the service, this solar and any already there. That
     sum can't be more than the service conductors' ampacity. Here 277.6 A
     against 800 A conductors fits. With no conductor size, the calculator
     uses one standard size under the main (240.4(B), 800 A and under),
     and a house service sized by the 83 percent rule (310.12) can be
     smaller still, so read their size.
   - **2017 (705.12(A)):** add up the ratings of the overcurrent devices
     on every source. That sum can't be more than the service rating. Here
     a 350 A solar device against an 800 A service fits.

   Needs: the utility's approval and its rules
   for where a tap may go (many don't allow one in the meter can), gear
   listed or approved for the tap, a fused disconnect for the solar close to
   the tap, and the tap conductors sized and bonded.
3. **A power control system.** A listed system that holds the solar's
   current at this board to 128 A makes it fit: 800 + 160 = 960 A. Needs: a
   system listed for it, the setting locked and labeled, and the inspector's
   acceptance. It's in the code from 2020 on (705.13); on a 2017 job ask the
   inspector first.
4. **Another tie-in point.** Put 128 A here and the rest on another board or
   a feeder with room, or split the inverters. A feeder needs ampacity for
   its breaker plus 125 percent of the solar on the part past the tie.

### Which code applies to you

| | NEC 2017 | NEC 2020 | NEC 2023 |
| --- | --- | --- | --- |
| Load-side busbar rules | 705.12(B)(2)(3)(a) to (c); center-fed dwelling at (d), solar at either end but not both; engineering supervision at (e) | 705.12(B)(3), six methods (1) to (6); 120 percent at (B)(3)(2); center-fed dwelling at (B)(3)(4), either end | 705.12(B), six methods (1) to (6); 120 percent at (B)(2); center-fed dwelling at (B)(4), either end |
| Feeders and taps | 705.12(B)(2)(1) and (2) | 705.12(B)(1) and (2) | 705.12(A) |
| Supply-side connections | 705.12(A): source devices against the service rating; 230.82(6) | 705.11: every source's continuous current against the service conductors; 230.82(6) | Same as 2020 |
| Power control systems | Not in this edition | 705.13 | 705.13 |
| Inverter output current | 690.8(A)(3) | 705.28(A) | 705.28(A) |

Every section number here is believed to match and is not yet checked
against the printed book. Check your book.

Your city may amend Article 705, and **your utility has its own
interconnection rules**: an application and approval before the solar runs,
size limits, a meter, sometimes a visible lockable disconnect. Those can stop
a job the code allows. Here's how to check both: the
[new technology local rules workflow](../../workflows/check-local-rules-new-tech.md).

### Try these

1. A house: 200 A bus, 200 A main, solar breaker at the bottom. What's the
   biggest inverter current that fits?
2. A 225 A bus with a 200 A main. One 40 A inverter at the opposite end.
   Does it fit?

<details>
<summary>Answers</summary>

1. (1.2 × 200 − 200) ÷ 1.25 = 40 ÷ 1.25 = **32 A**, about 7.68 kW at 240 V.
   200 + 40 = 240 A against 240 A: right at the line.
2. 200 + 1.25 × 40 = 250 A against 1.2 × 225 = 270 A. **It fits.** This bus
   would take up to 56 A.

</details>

### When to stop and ask

- **You don't know which end the main is on,** or the panel is center-fed.
- **The board is main-lug only.** The device protecting the bus is upstream.
  Use that one.
- **Only kW is known** and the answer is close. Get the data sheet current.
- **A smaller main.** Never pick one without a load calculation. The
  calculator flags one under half the present main as rarely practical.
- **A supply-side tap.** The utility decides where it can go.
- **Fault current.** A backfed breaker still has to be rated for the fault
  current where it sits. That's a separate check.

### Have your agent check you

> Run pv-interconnection for an 800 A bus with an 800 A main, four inverters
> at 69.4 A, 208 V three-phase, solar at the opposite end, not center-fed,
> service equipment. Show me the worksheet and the ways out.

## Method record

The calculator is `pv-interconnection` in the calc engine. Its contract,
`src/ohmni_calc/contracts/pv-interconnection.md`, lists every input, the
safe side of each default and the hand cases it has to hit.

### Equations

Let B be the bus rating, M the device protecting the bus, I the inverters'
continuous output current (or a power control setting), L the load
breakers' total, S the solar breaker.

- 100 percent: M + 1.25 I ≤ B.
- 120 percent: M + 1.25 I ≤ 1.2 B, solar at the opposite end; on a
  center-fed board only in a dwelling, solar at either end.
- Sum of the breakers: L + S ≤ B. S is at least the next standard size at
  or over 1.25 times the inverters' own current, power control system or
  not. Not given, that smallest S is used and the fit is MARGINAL.
- Most solar current: (1.2 B or B − M) ÷ 1.25.
- Smaller main: the largest standard size at or under (1.2 B or B) − 1.25 I.
- Supply side, 2020 and 2023: the sum of every source's continuous current
  against the service conductor ampacity; not given, at 800 A and under the
  bound is one standard size under the main (240.4(B)).
- Supply side, 2017: the sum of the source devices' ratings against the
  service rating.

### Safe side

- Opposite end not said: a pass has to hold on the 100 percent rule. One
  that needs the 120 percent rule is MARGINAL until you say where the
  breaker lands. Not at the far end: a fail, and moving it is a way out
  when that fits.
- From kW, the heavy end is 1.10 × kW over volts. A board that fits only at
  the light end is MARGINAL, asking for the data sheet.

### Values and sources

| Value | Where it lives | Status |
| --- | --- | --- |
| 1.2 bus multiplier, 1.25 inverter multiplier | `interconnection_busbar_factors`, shared with the battery check | Believed to match 705.12; not yet checked |
| Rule locations by edition | `interconnection_code_sections`, shared with the battery check | Believed to match 705.11, 705.12, 705.13 and 230.82(6); not yet checked |
| 1.10 inverter current from kW | `pv_design_figures` | Fieldcraft's own figure, not a code value |
| Standard device sizes | `standard_ocpd` | Checked against the printed 2017 and 2023 NEC |

See the [solar sources](../../docs/solar-sources.md) for what has and has
not been compared.
