# Load study from meter data

<img src="../../docs/assets/spellbook/load-study.svg" width="100%" alt="Twelve monthly bills peak at 380 kW in July. At 480 V and 0.92 power factor that is 496.8 A, 513.2 A on the heaviest phase. Times 1.25 is 641.5 A, plus 125 A for a new 100 A continuous load, 766.5 A of an 800 A service. It fits at 96 percent, with 158.5 A left as counted.">

[Back to the spell book](../../tools/README.md) · [Method record](#method-record)

## Learn it yourself

The owner wants to add a load to an existing building. Does the service
have room?

You can answer it two ways. One is the load calculation: add up every panel
schedule and nameplate the way the code says for new work. That number
assumes a lot runs at once that never really does, so old buildings often
look full on paper.

The other way is to **ask the meter**. The code lets you use what the
building actually pulled. Take the highest demand in a year, add 25% for
margin, add the new load, and compare with the service rating (believed to
match 220.87; check your book). Measured data often finds room the paper
calculation doesn't.

The catch is the data. Bad data looks just as believable as good data. So
the work is mostly making sure the numbers are the right size and all
there.

### The math

| Step | How |
| --- | --- |
| Peak | the highest 15-minute demand in a year. On bills, the highest month's demand |
| Amps, three phase | kW × 1000 ÷ (1.732 × volts × power factor) |
| Heaviest phase | those amps × (highest clamp reading ÷ average of the clamps) |
| Existing | heaviest phase × 1.25 |
| New load | its amps, × 1.25 if it runs three hours or more |
| Fits when | existing + new load ≤ the service rating |

The bill's demand is the whole building. The breaker trips on the heaviest
phase, so clamp all three phases at a busy hour to see how lopsided it is.

### Worked example

An office on a **480Y/277 V, 800 A** service. The owner wants to add tenant
equipment: **100 A**, three phase, and it runs all day, so it's continuous.
The load calculation on the original drawings came to 760 A. By that, only
40 A is left and the new load doesn't fit.

So you get the last **twelve monthly bills**. Each shows the highest
15-minute demand that month, in kW:

| Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 252 | 248 | 266 | 291 | 334 | 362 | 380 | 376 | 341 | 297 | 262 | 255 |

The bill shows a 0.92 power factor. On a hot afternoon you clamp the
phases: **470, 455 and 440 A**. Nothing on site makes its own power.

1. Peak: July, **380 kW**.
2. Amps: 380 × 1000 ÷ (1.732 × 480 × 0.92) = **496.8 A** on the average
   phase.
3. Heaviest phase: the clamps say the highest leg runs 470 ÷ 455 = 3.3%
   over the average. 496.8 × 1.033 = **513.2 A**.
4. Existing: 513.2 × 1.25 = **641.5 A**.
5. New load: 100 × 1.25 = **125 A**.
6. Total: 641.5 + 125 = **766.5 A** of 800 A, 96%. **It fits.**
7. Room left: 800 − 641.5 = **158.5 A** as counted. That's 126.8 A of
   continuous load before the 1.25.

The paper said full. The meter says the building's worst 15 minutes all
year left room for this load and a little more.

### Try these

1. Same building. The tenant's equipment grows to 140 A, continuous. Does it
   still fit?
2. Same bills and the 100 A load, but nobody clamped the phases. What
   changes?

<details>
<summary>Answers</summary>

1. 140 × 1.25 = 175 A. 641.5 + 175 = 816.5 A, 102% of 800. **It doesn't
   fit.** You knew from the room left: 175 is more than 158.5.
2. Without clamps the calculator can't see how lopsided the phases are, so
   it adds its own 10% allowance: 496.8 × 1.10 = 546.5 A, × 1.25 = 683.1 A,
   plus 125 = 808.1 A. That's over 800. Without the allowance it's 746.0 A.
   It fits one way and not the other, so it comes back **MARGINAL: clamp
   the three phases at a busy hour.** Ten minutes with a clamp meter
   settles it.

</details>

### When to stop and ask

The arithmetic is easy. These are what make it wrong:

- **Solar, wind, a battery, peak shaving or a generator in parallel** is on
  the service. The meter saw the building net of it, less than the building
  used. Its rating gets added back, but the 2020 and later code may not
  allow a recorded demand at all there, even a full year (believed 220.87;
  check your book). The calculator never calls that a pass: it says
  MARGINAL and points you to a full load calculation of the building.
- **The bills aren't 15-minute demand.** Half-hour or hourly demand hides
  a short peak. Get 15-minute interval data from the utility.
- **The bill shows on-peak demand only.** You need the highest demand at
  any hour.
- **There's a meter multiplier on the bill.** Make sure the numbers you
  have already include it.
- **You don't have a year.** Thirty days of recording is allowed only when
  a year of data isn't available, and then you add what wasn't running,
  like the heat in summer or the cooling in winter. A recorder's scale
  has to be checked against your clamps. With solar or other on-site
  generation, or a battery or other peak shaving, the 30-day way can't be
  used at all (believed to match 220.87; check your book). The calculator
  refuses it.
- **Space was empty, or big equipment was down,** during the year. Add it
  back.
- **Some of the load doesn't pass through that meter.**
- **It's a feeder, not the service.** Then the limit is the wire's
  ampacity, not just the breaker.

The study checks one number against one limit. It doesn't size the new
breaker, the wire or the bus, and it doesn't check the fault current or the
neutral.

### Next: how many EV chargers fit

That's the question on a lot of jobs now, and it starts right here: with
the room left on the service. Chargers usually run three hours or more, so
they count as continuous load, at 1.25. In this building, 126.8 A of
continuous load is the ceiling before anything else is added.

### Have your agent check you

> Run load-study on twelve monthly utility bills: 252, 248, 266, 291, 334,
> 362, 380, 376, 341, 297, 262, 255 kW, 15-minute demand, power factor 0.92.
> 480 V three-phase, 800 A service, clamps 470, 455, 440 A, no on-site
> generation. New load 100 A, continuous. Show me the worksheet.

## Method record

The record below is what the calculator follows and what a reviewer checks.

**Tool.** `load-study`, in the Fieldcraft calc engine. The agent follows
[its instructions](../../src/ohmni_calc/skills/load-study/SKILL.md). Its
rules and hand cases are in the engine's contract,
`src/ohmni_calc/contracts/load-study.md`. The worked example's input is
[office-load-study-bills.json](../../examples/calculations/office-load-study-bills.json);
every number above, and in the practice answers, was produced by running it
or a one-line change of it. The 760 A load calculation is a fictional given
from the drawings, not a calculator output. A test reruns the rest so the
card and this page can't drift from the tool.

**What it does.** One service or feeder, one set of meter data, one new
load. It reads a year of interval data, a recording of 30 days or more when
a year isn't available, or twelve monthly bills. It takes the highest
15-minute demand on the highest loaded phase, adds what the meter didn't
see (load not running, on-site generation), multiplies by 1.25, adds the new
load (× 1.25 when continuous), and compares with the service rating or the
conductor ampacity, whichever is lower. Before a fit is clean the data has
to pass two questions: is it the right size (recorder scale against clamps,
power factor, phase split), and is it all there (gaps, zeros that could hide
the peak, frozen or repeated stretches, coarse intervals). A doubt makes a
fit MARGINAL and names how to clear it. With no clamps it raises the
average phase by its own allowance and also works every amp on one phase.
It reports the largest new load that fits, and withholds it while any of
those inputs is unresolved.

**Code values and assumptions.** The 1.25 on the existing peak, the
15-minute window, the 30 days and the year are believed to match 220.87;
the engine checked them against the printed 2023 NEC on 2026-12-10. Check
your book. The 1.25 on a continuous new load is this pack's reading of the
feeder and service rules. The phase allowance used when nobody clamped the
phases (10% on this example's 480 V service), the 15% scale check, the 0.80 working power factor, the coarse-data
raises and the hole rules are this pack's own figures, not code values, and
the worksheet says so.

**What it does not cover.** Sizing the overcurrent device, conductors or
bus, fault current, the neutral, the service's overload protection, credit
for a load being removed, and meter multipliers (the utility's export is
taken at face value). It never says the installation passes inspection.
