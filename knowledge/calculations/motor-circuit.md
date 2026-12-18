# Motor branch circuit

<img src="../../docs/assets/spellbook/motor-circuit.svg" width="100%" alt="One-line of a breaker, #8 copper wire, an overload and a 10 hp motor at 208 V. The table current, 30.8 A, sets the wire and the breaker: 30.8 × 1.25 = 38.5 A, so #8 Cu, and the breaker is 80 A at most. The nameplate, 28 A, sets only the overload, at or under 35.0 A. Sizing the wire from the nameplate gives #10, one size small.">

[Back to the spell book](../../tools/README.md) · [Method record](#method-record)

## Learn it yourself

A motor branch has three parts that protect three different things, and
each one is sized from a different current.

- **The wire** has to carry the motor all day. It's sized at 125% of the
  motor's current.
- **The breaker or fuse** is there for a short or a ground fault, not for
  overload. A motor pulls six or eight times its running current for a
  second when it starts, so this device is allowed to be big: up to 250%
  for an ordinary breaker.
- **The overload** in the starter is what keeps the motor from cooking. It
  watches the real motor, so it's set from the real motor's nameplate.

Here's the part that trips people up. The wire and the breaker come from
the **motor table** in the code book for that horsepower and voltage, not
from the nameplate. The circuit belongs to the building. The motor on the
end of it gets swapped out someday, and the next 10 hp motor can read higher
than this one. You often rough in before the motor shows up anyway. So the
wire is sized for any motor of that horsepower and voltage. Only the
overload uses the nameplate.

### The math

| Part | How |
| --- | --- |
| Table current | the motor table, for the horsepower and voltage |
| Wire must carry | table current × 1.25 |
| Breaker, at most | table current × 2.5, then the next standard size up is allowed |
| Overload trips at or under | nameplate amps × 1.25 when the service factor is 1.15 or more or the temperature rise is 40°C or less; otherwise × 1.15 |
| Disconnect, at least | table current × 1.15, and horsepower rated |

Pick the wire from the ampacity table in the column the lugs allow. On an
ordinary motor the code uses the table, whatever the nameplate says. The
calculator also checks the nameplate and uses it when it reads higher, to be
safe.

### Worked example

A new 10 hp exhaust fan motor on a **208Y/120 V** job, three phase. The
nameplate reads **28 A**, service factor 1.15, design B. Every lug on the
run is marked 75°C. Copper.

1. Table current for 10 hp at 208 V: **30.8 A**. The nameplate is 28 A.
   Write both down; they do different jobs.
2. Wire: 30.8 × 1.25 = **38.5 A**. In the 75°C copper column, #10 carries 35
   and #8 carries 50. That's **#8 Cu**.
3. Breaker: 30.8 × 2.5 = 77 A. The next standard size up is **80 A**. That's
   the most you can put on it, not the size you have to use. A 60 A
   dual-element fuse is the most on the fuse side (30.8 × 1.75 = 53.9 A, next
   size up 60).
4. Overload: 28 × 1.25 = **35.0 A**. It must trip at or under that. Pick the
   heaters or set the relay from the nameplate amps and the maker's
   instructions; dialing a relay to 35 sets it too high.
5. Disconnect: 30.8 × 1.15 = 35.42 A, so **at least 35.5 A** as the tool
   rounds it, and rated for 10 hp.

The common mistake is sizing the wire from the nameplate:
28 × 1.25 = 35 A, and #10 carries 35, so it looks fine. It isn't. The wire
has to carry 38.5 A. Ask the calculator to check #10 on this motor and it
fails it: 35 A against 38.5 A needed. One size small.

### Try these

1. A 25 hp motor at 460 V, nameplate 30.5 A, service factor 1.15, design B,
   75°C lugs, copper. What wire, what's the biggest breaker, and where does
   the overload have to trip?
2. Five years later the 10 hp fan motor in the example burns up. The
   replacement's nameplate reads 31 A. Does the #8 on its 80 A breaker still
   work?

<details>
<summary>Answers</summary>

1. Table current for 25 hp at 460 V is 34 A. Wire: 34 × 1.25 = 42.5 A, so
   #8 Cu (50 A at 75°C). Breaker: 34 × 2.5 = 85 A, next size up 90 A at
   most. Overload: 30.5 × 1.25 = 38.1 A, trips at or under that.
2. Yes. By code the wire still comes from the table: 30.8 × 1.25 = 38.5 A.
   The new nameplate reads higher than the table, so the calculator's
   cautious check uses it too: 31 × 1.25 = 38.75 A. Either way #8 carries 50.
   The breaker stays 80 A at most, from the table. Only the overload changes:
   31 × 1.25 = 38.75 A, rounded down to 38.7 A, and it trips at or under
   that. Sizing from the table is what made the swap easy.

</details>

### When to stop and ask

This is one ordinary motor on its own branch. Stop and ask when:

- **It's on a drive (VFD).** The wire to a drive is sized from the drive's
  input current, not the motor's. This method doesn't apply.
- **It's a compressor,** like a rooftop unit, a condensing unit or a
  chiller. Use the nameplate MCA and MOCP instead. The calculator for that
  is hvac-equipment.
- **It's a hoist, a crane, or anything not running continuous duty.**
  Those take different percentages.
- **It has two speeds, or a wye-delta or part-winding starter.** Each
  winding has its own current, and the overloads go in different places.
- **It's slow (under 1,200 rpm) or high torque.** The breaker and the wire
  are figured from the nameplate there, not the table.
- **The motor won't start on the maximum breaker.** The code allows going
  higher, to a ceiling. That's the engineer's call, with the motor data.
- **The lugs aren't marked 75°C and the motor has no design letter.** Then
  the wire is held to the 60°C column, and it may come out a size bigger.

Heat and a full pipe are a separate check: see
[wire derating](wire-derating.md). So is voltage drop on a long run.

### Have your agent check you

> Run motor-circuit for a 10 hp, 208 V three-phase squirrel cage motor,
> nameplate 28 A, service factor 1.15, design B, not slow or high torque,
> lugs marked 75°C, copper. Show me the worksheet.

## Method record

The record below is what the calculator follows and what a reviewer checks.

**Tool.** `motor-circuit`, in the Fieldcraft calc engine. The agent follows
[its instructions](../../src/ohmni_calc/skills/motor-circuit/SKILL.md). Its
rules and hand cases are in the engine's contract,
`src/ohmni_calc/contracts/motor-circuit.md`. The worked example's input is
[exhaust-fan-motor-circuit.json](../../examples/calculations/exhaust-fan-motor-circuit.json);
every number above, and in the practice answers, was produced by running it.
A test reruns them so the card and this page can't drift from the tool.

**What it does.** For one three-phase, single-speed, continuous-duty motor
on its own branch, 600 V and under, squirrel cage or wound rotor, started
across the line: the table full-load current, the smallest branch wire at
30°C with three or fewer current-carrying wires, the largest inverse-time
breaker, dual-element fuse and non-time-delay fuse, the instantaneous-trip
setting, the most the overload may trip at (line-lead overloads on a
full-voltage starter), and the smallest disconnect rating. It checks a
breaker, fuse or wire you already have and calls it PASS, MARGINAL or FAIL.
The wire and disconnect use the larger of the table and the nameplate. The
breaker and fuses use the table on an ordinary motor and the nameplate on a
slow or high-torque one. The overload uses the nameplate alone.

**Code values it uses.** All believed to match the 2023 NEC numbering;
check your book. The engine checked these tables against the printed 2023
NEC on 2026-12-10 and against the printed 2017 NEC for a city still on
2017: the motor full-load current table (Table 430.250), the wire at 125%
(430.22), the overload percentages (430.32(A)(1)) and the nameplate basis
for overloads (430.6(A)(2)), the table basis for the wire and the breaker
(430.6(A)(1)), the short-circuit device percentages (Table 430.52(C)(1)) and
the next size up (430.52(C)(1)(a)), the disconnect at 115% (430.110), the
terminal temperature rule (110.14(C)(1)), the copper ampacity table (Table
310.16), and the standard breaker and fuse sizes (240.6(A)). The worksheet
names each table it used and the date it was checked.

**What it does not cover.** Drives, hermetic compressors, multispeed
motors, wye-delta and part-winding starters, non-continuous duty,
single-phase, DC and synchronous motors, more than one motor on a feeder
(motor-feeder), the control circuit, derating for heat or bundling
(wire-derating), voltage drop and parallel-set raceways. It never says the
installation passes inspection.
