# Solar and battery on one bus

<img src="../../docs/assets/spellbook/ess-interconnection.svg" width="100%" alt="An 800 A bus with an 800 A main and three inverter breakers at the far end: two 48 A solar and one 60 A battery. 1.25 × 156 A = 195 A. 800 + 195 = 995 A against 120 percent of the bus, 960 A: over by 35 A.">

[Back to the spell book](../../tools/README.md) · [Method record](#method-record)

## Learn it yourself

A panel or switchboard bus is rated for the current its main lets in. When
you backfeed a breaker from an inverter, current can come in from both
ends. So the code makes you add the inverters to the main and compare the
total with the bus.

Here is the part people miss: **a battery inverter counts the same as a
solar inverter.** On a sunny afternoon with the battery discharging, both
push current at once. Add every inverter on the bus, solar and battery
together.

### The math

1. Add the rated maximum continuous **output current** of every inverter on
   the bus. Read it in amps off the nameplate or data sheet, not kW.
2. Count it at 125 percent: it can run at full output for hours.
3. Add the main breaker. That total has to fit one of these:

| Option | Fits when | Catch |
| --- | --- | --- |
| 100 percent | main + 1.25 × inverters ≤ bus | Works anywhere on the bus |
| 120 percent | main + 1.25 × inverters ≤ 1.2 × bus | Inverter breakers at the far end from the main, with a warning label |
| Sum of breakers | every breaker but the main, added up, ≤ bus | Counts the load breakers too; needs a label |
| Power control system (NEC 2020 and later) | main + 1.25 × the PCS setting (in place of the inverters it controls) fits one of the options above | Listed PCS, set and labeled; read 705.13 in your book |

If none fits, the usual ways out are a smaller main (only if a load
calculation says the building fits under it), a PCS setting, a bigger bus,
or a tap on the supply side of the service disconnect.

### Worked example

An office with an **800 A switchboard** and an **800 A main**. Two solar
inverters at **48 A** each on 60 A breakers, and one battery inverter at
**60 A** on an 80 A breaker. All three breakers are at the far end.

1. Inverter output: 48 + 48 + 60 = **156 A**.
2. Counted: 1.25 × 156 = **195 A**.
3. Main plus counted: 800 + 195 = **995 A**.
4. 100 percent: 995 against 800. Over by 195.
5. 120 percent: 995 against 1.2 × 800 = **960 A**. Over by **35 A**.
6. Without the battery it was 800 + 1.25 × 96 = 920 A, which fit. The
   battery pushed it over.

The ways out, worked by the tool:

- Drop the main to the largest standard size at or under 960 − 195 = 765 A:
  **700 A**, if a load calculation shows the building fits under it.
- A PCS holding all three to (960 − 800) ÷ 1.25 = **128 A** or less.
- A bus of at least 995 ÷ 1.2 = 829.2 A: a **1000 A** bus.
- A supply-side tap, with the utility's approval.

Each breaker also checks out: 1.25 × 48 = 60 A on a 60, and 1.25 × 60 = 75 A
on an 80.

### Which code applies to you

| Edition | What changes for this check (believed; check your book) |
| --- | --- |
| NEC 2017 | Load-side rules in 705.12(B)(2)(3), (a) through (e); the tool works (a) through (d). Supply side 705.12(A). Output current and the inverter's breaker 705.60(B). Battery disconnect 706.7. No power control system rule: a PCS needs the inspector's acceptance. |
| NEC 2020 | Renumbered: load side 705.12(B)(3)(1) through (6), the tool working (1) through (4), supply side 705.11, output current 705.28, the inverter's breaker 705.30. New: power control systems, 705.13. Battery disconnect 706.15. |
| NEC 2023 | Renumbered again: load side 705.12(B)(1) through (6), feeders and taps 705.12(A). Supply side, output current, the inverter's breaker, power control and battery disconnect as in 2020. Same arithmetic. |
| NEC 2026 | Not keyed by this pack yet. The tool runs it on the 2023 rules, also works the 2017 rules, shows the stricter where they differ, and holds the code check. |

Your city or state, the fire marshal and the utility may add rules: a
utility may cap the inverter size, require a visible disconnect, or not
allow a supply-side tap at all. Here is how to check:
[check your local rules for new technology](../../workflows/check-local-rules-new-tech.md).
For the battery's location, disconnect and fire code, use the
[battery installation checklist](../../workflows/ess-installation-checklist.md).

### Try these

1. Same 800 A switchboard and 800 A main, solar only: two 48 A inverters at
   the far end. Does it fit?
2. A 400 A panel with a 400 A main. A 40 A battery inverter and a 40 A solar
   inverter, both at the far end. Does it fit? If not, what main would?
3. Question 1, but the solar breakers are right next to the main. Now what?

<details>
<summary>Answers</summary>

1. 1.25 × 96 = 120 A. 800 + 120 = 920 A, under 960 A. Fits by the 120
   percent option.
2. 1.25 × 80 = 100 A. 400 + 100 = 500 A against 1.2 × 400 = 480 A. Over by
   20. A main of 480 − 100 = 380 A or less: the standard size is 350 A, if
   the building's load fits under it. Or a PCS at (480 − 400) ÷ 1.25 = 64 A.
3. The 120 percent option needs the breakers at the far end. 920 A against
   the 800 A bus: over by 120. Move the breakers to the far end.

</details>

### When to stop and ask

- **The output current is only given in kW.** Get the amps off the data sheet.
- **There is a PCS.** The tool counts its setting at 125 percent, like an
  inverter's output: the safe side, believed to match 705.13; check your
  book. The power control section's own method, which works from the
  bus's measured current, can allow more. That is the engineer's design.
- **The bus feeds another bus.** Every bus between the inverters and the
  service gets the same check.
- **Lowering the main.** Only with a load calculation that shows the
  building fits under the smaller main. With a power control system, the
  smaller main is worked on its setting at 125 percent.
- **A supply-side tap.** The gear maker must allow it, and the utility
  usually has to approve it.
- **The board is center fed.** The 120 percent option is believed to apply
  to center-fed boards in a dwelling only, with the sources at either
  end (2017 adds not both ends; believed 705.12(B)(2)(3)(d) in 2017, (B)(4) in 2023;
  check your book). The tool asks every time, and on
  a center-fed board outside a dwelling it works the ways out on the 100
  percent option alone.

### Have your agent check you

> Run ess-interconnection for an 800 A bus with an 800 A main, two 48 A
> solar inverters on 60 A breakers and a 60 A battery inverter on an 80,
> all at the far end. Show me the worksheet.

## Method record

The calculator is `ess-interconnection` in the calc engine,
`src/ohmni_calc/calc_ess_interconnection.py`. Its contract, with every
input, refusal and fourteen hand-worked cases, is
`src/ohmni_calc/contracts/ess-interconnection.md` in the development copy,
and its agent page is
[skills/ess-interconnection](../../src/ohmni_calc/skills/ess-interconnection/SKILL.md).
Sources and status are on the [storage sources page](../../docs/storage-sources.md#ess-interconnection).

The factors (125 percent of inverter output, 120 percent of the bus) and
every section number are **believed to match** the NEC and have **not**
been checked against the printed book. The worksheet lists them under
"What to confirm on this job", and a run that names an edition holds its
code conclusions until they are checked. The common bus ratings it names
are a catalog list, not a code value. The arithmetic is the solar
busbar check's, worked by the same code: bus × 1.2 against main + 1.25 ×
inverter current.
