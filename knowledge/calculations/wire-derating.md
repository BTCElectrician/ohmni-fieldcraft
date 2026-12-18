# Wire derating

<img src="../../docs/assets/spellbook/wire-derating.svg" width="100%" alt="Three bars for #3 copper THHN: 115 A in the 90°C column, 105.0 A after the 40°C room, 84.0 A after six current-carrying wires in the pipe. The 75°C lugs allow 100 A, so 84.0 A is usable and it carries the 80 A load. Starting from the 75°C column by mistake gives 70.6 A.">

[Back to the spell book](../../tools/README.md) · [Method record](#method-record)

## Learn it yourself

The number in the ampacity table assumes a 30°C room and no more than three
current-carrying wires in the pipe. Real jobs are hotter and fuller. A hot
room leaves the wire less room to heat up, and wires bundled together heat
each other. So you knock the table number down for both. That's derating.

Two rules keep you out of trouble:

1. **Derate from the column the insulation is rated for.** THHN in a dry
   spot is 90°C wire, so you start in the 90°C column. That's the whole
   reason to pay for 90°C wire: it has room to lose.
2. **Then hold it to the lugs.** The breaker and the gear can't take a wire
   running at 90°C. Look up the same wire in the column the lugs are marked
   for, usually 75°C, sometimes 60°C. Use whichever number is smaller: the
   derated one or the lug one.

### The math

| Step | How |
| --- | --- |
| Start | the wire's ampacity in its insulation column (90°C for THHN, dry) |
| Hot room | × the temperature correction for the hottest spot on the run |
| Full pipe | × the adjustment for the number of current-carrying wires: 4 to 6 is 80%, 7 to 9 is 70% |
| Lug limit | the same wire in the lug's column, 75°C or 60°C |
| Usable | the smaller of the derated number and the lug limit |

The temperature correction comes from a table in the book, or from a
square-root formula the code allows in its place:
√((wire °C − room °C) ÷ (wire °C − 30)). The calculator uses the formula.
The table gives nearly the same factor.

Grounds don't count as current-carrying. A neutral that only carries the
unbalance doesn't either. A neutral does count on a wye when most of the
load is computers or LED drivers.

### Worked example

Two 480 V three-phase feeders share one EMT through a mechanical room that
hits **40°C (104°F)**. Each feeder is three **#3 copper THHN**, no neutral,
so that's **six current-carrying wires**. Each feeder carries **80 A**, and
the load doesn't run three hours straight. The breakers and the gear are
marked 75°C.

1. Start: #3 copper in the 90°C column is **115 A**.
2. Hot room: √((90 − 40) ÷ (90 − 30)) = **0.913**. 115 × 0.913 = 105.0 A.
3. Full pipe: six wires is **80%**. 115 × 0.913 × 0.80 = **84.0 A**.
4. Lug limit: #3 copper in the 75°C column is **100 A**.
5. Usable: the smaller of 84.0 and 100 is **84.0 A**. It carries the 80 A
   load, on an 80 A breaker. Because 84.0 isn't a standard size, the next
   size up, 90 A, is the most the wire allows.

Here the derating set the number, not the lugs. In a cooler or emptier pipe
it goes the other way. That's why you always do both.

The common mistakes:

- **Starting from the 75°C column.** 100 × 0.882 × 0.80 = 70.6 A. Now the
  80 A load looks too big, and you'd pull #2 when #3 was fine. That's right
  for 75°C wire, like THWN, but wrong for THHN.
- **Forgetting the lugs.** You end up with a number the gear can't take.
  See the first practice question.

### Try these

1. Same 40°C room, but only one feeder in the pipe: three #3 copper THHN,
   75°C lugs. What can the wire carry?
2. Nine current-carrying #12 copper THHN run through a 35°C ceiling space.
   The lugs aren't marked 75°C. One of the circuits is 16 A of lighting that
   runs all night. Can it go on a 20 A breaker?

<details>
<summary>Answers</summary>

1. Derated: 115 × 0.913 = 105.0 A (three wires take no adjustment). The
   lugs hold it to 100 A, so it's **100 A**. Forget the lugs and you'd call
   it 105 and put a 110 A breaker on it.
2. Derated: 30 × 0.957 × 0.70 = 20.1 A. The lugs aren't marked, so it's
   held to the 60°C column: 20 A. Usable: 20 A. The lighting runs three
   hours or more, so at the lug it counts as 16 × 1.25 = 20 A, which just
   fits. And 16 A of actual load is under the 20.1 A derated. **Yes,
   with nothing to spare.** One more amp of lighting and it doesn't work.

</details>

### When to stop and ask

- **You don't know the hottest temperature on the run.** Use the hottest
  spot, all year. A pipe past a boiler or a steam line runs hotter than the
  room.
- **The run is on a roof in the sun,** close to the roof surface. The sun
  adds heat on top of the air temperature. The calculator asks how high the
  pipe sits.
- **You're not sure what counts as current-carrying,** especially neutrals
  on computer or LED lighting loads. The count moves the answer more than
  anything else.
- **The lugs aren't marked,** on a circuit of 100 A or less or with #1 and
  smaller wire. Assume 60°C until you read the lugs at both ends.
- **It's cable,** like Romex or UF. NM-B is derated from its 90°C wire but
  held to the 60°C column. UF is 60°C start to finish.
- **Any foot of the run is wet.** Plain THHN isn't a wet-location wire, and
  some wire drops to its 75°C rating there.

Voltage drop is a separate check, and so is the breaker size for a motor:
see the [motor branch circuit](motor-circuit.md).

### Have your agent check you

> Run wire-derating for #3 copper THHN, dry, 40°C, six current-carrying
> wires the whole run, not on a roof, lugs marked 75°C, 80 A of
> non-continuous load. Show me the worksheet.

## Method record

The record below is what the calculator follows and what a reviewer checks.

**Tool.** `wire-derating`, in the Fieldcraft calc engine. The agent follows
[its instructions](../../src/ohmni_calc/skills/wire-derating/SKILL.md). The
worked example's input is
[mechanical-room-derating.json](../../examples/calculations/mechanical-room-derating.json);
every number above, and in the practice answers, was produced by running it
or a one-line change of it. A test reruns them so the card and this page
can't drift from the tool.

**What it does.** Starts from the insulation column, corrects for the air
temperature with the square-root formula, adjusts for the count of
current-carrying wires, caps at the terminal column, and reports the usable
ampacity and the largest standard breaker it supports, held to the
small-wire limits. Given a load, it checks two conditions: 1.25 × the
continuous part plus the rest against the terminal column before derating,
and the actual load against the derated ampacity. Then it checks the breaker
both ways and finds the smallest wire that passes all of it. Open questions,
like unmarked lugs or a plain NM jacket, are worked both ways, and a job
that passes only on the good answer is MARGINAL. It reads cable names (NM-B,
NM, Romex, UF-B, UF), wet and damp locations, the rooftop sun adder and the
24-inch short raceway.

**Code values it uses.** All believed to match the 2023 NEC numbering;
check your book. The engine checked these against the printed 2023 NEC on
2026-12-10 and against the printed 2017 NEC for a city still on 2017: the
ampacity table (Table 310.16), the bundling adjustment (Table 310.15(C)(1)),
the temperature-correction formula (310.15(B)(1)), the insulation columns
dry and wet (Table 310.4(1)), the terminal rule (110.14(C)(1)), the 1.25 on
continuous load (210.19(A)(1) and 215.2(A)(1)), the small-wire limits
(240.4(D)), the next size up (240.4(B)), the standard sizes (240.6(A)), the
cable 60°C column (334.80, 340.80), the rooftop adder (310.15(B)(2)) and the
short-raceway rule (310.15(C)(1)(b)). The worksheet names each table and
the date it was checked.

**What it does not cover.** Heat sources other than the air temperature you
give and the rooftop sun, MC, AC and SE cable by name, the 100%-rated
breaker exception, parallel sets and voltage drop. It never says the
installation passes inspection.
