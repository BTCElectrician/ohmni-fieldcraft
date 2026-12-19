# PV circuit current, wire and fuse

<img src="../../docs/assets/spellbook/pv-circuit.svg" width="100%" alt="One string, Isc 10.4 A. Maximum current 13.0 A, 16.25 A at the terminals. #10 copper PV wire carries 30 A at the 60 C lugs and 19.38 A after heat and bundling. 20 A fuse if the string needs one.">

[Back to the new technology chapter](../../tools/new-technology.md#solar) · [Method record](#method-record)

## Learn it yourself

Solar wire gets two 125 percents, and old hands call it the 156 percent
rule: 1.25 × 1.25 = 1.5625. They are two different reasons.

- **The first 125 percent is the sun.** A module's short-circuit current
  (Isc) is measured under the test standard's sunlight. A clear cold day,
  with light bouncing off snow or a white roof, runs brighter. So the most
  current a string can push is Isc × 1.25. That's the **maximum circuit
  current** (believed to match 690.8(A)(1)).
- **The second 125 percent is the heat in the wire.** That current flows for
  hours, so it's continuous. The wire and the fuse are sized at 125 percent
  of the maximum current so they run cool (690.8(B), 690.9(B)).

Then the wire has to pass two checks, the same way every continuous load
does:

1. **At the terminals:** 125 percent of the maximum current, against the
   ampacity in the terminal's column (60 C on 100 A and under unless the
   lugs are marked 75 C). No heat or bundling here.
2. **Where it runs:** the maximum current, against the ampacity after the
   heat correction and the bundling factor.

On a roof, the pipe in the sun gets a temperature adder. If the bottom of
the pipe sits under 3/4 inch above the roof (7/8 inch on a 2017 or 2020 job), add
33 C to the air. Lift it off the roof and the adder goes away. XHHW-2 is
exempt.

The inverter output circuit is the AC side. Its maximum current is the
inverter's continuous output current off the data sheet. Then the same
125 percent for the wire and the breaker.

### The math

| Step | Formula |
| --- | --- |
| Maximum current, DC | strings × Isc × 1.25 |
| Maximum current, inverter output | inverters × continuous output amps |
| Wire at the terminals | maximum × 1.25, in the terminal column |
| Wire where it runs | maximum ≤ ampacity × heat correction × bundling |
| Heat correction | √((insulation C − air C) ÷ (insulation C − 30)) |
| Smallest device | maximum × 1.25, next standard size up |
| Largest device | what the wire allows |

The heat correction formula is the one the correction table is built from.
For 90 C wire at 68 C it gives √(22 ÷ 60) = 0.6055.

### Worked example

One string of modules with Isc 10.4 A. #10 copper PV wire in a pipe lying
on the roof (1/2 inch up), 35 C design air, four current-carrying wires in
the pipe, lugs not marked 75 C.

1. Maximum current: 10.4 × 1.25 = **13.0 A**.
2. At the terminals: 13.0 × 1.25 = **16.25 A**. #10 copper in the 60 C
   column carries 30 A. Good.
3. Heat: 1/2 inch is under 3/4 inch, so 35 + 33 = 68 C. PV wire is 90 C:
   √((90 − 68) ÷ 60) = 0.6055.
4. Bundling: four wires, 0.80.
5. Where it runs: 40 A (90 C column) × 0.6055 × 0.80 = **19.38 A**, over the
   13.0 A it has to carry. Good.
6. Device: 16.25 A, next standard size **20 A**. #10 copper allows up to
   20 A after the derating and the small-wire limit. Good.

**#10 copper PV wire, and a 20 A fuse if the string needs one.** The
next section says when it does. Try #12 with eight wires in the
pipe and it fails: 30 × 0.6055 × 0.70 = 12.72 A, under 13.0.

### Does the string need a fuse at all?

Not always. A string only needs its own fuse when the other strings on the
same combiner or inverter input can push more current back into it than
the module or the wire can take. Back-feed = (every other string on the
input) × Isc × 1.25. Count the strings joined to this one at the modules
too: they feed a faulted string before any fuse does. If that is no more
than the module's maximum series fuse rating, and the back-feed from the
strings off this wire is no more than the wire's ampacity, no fuse is
needed (690.9(A)).

Two strings on an input, Isc 10.4: one other string, 13.0 A back-feed,
under a 20 A module rating. No fuse. Three strings: 26.0 A, over 20 A. Fuse
it, at least 20 A and no more than the module's 20 A. A 20 A fuse fits.

Two strings joined at the modules on one #8 wire, four strings on the
combiner, module rating 30 A: 3 × 13.0 = 39 A back into a faulted
string, over 30 A, so a fuse is needed. The wire's fuse has to be at least
26 × 1.25 = 32.5 A, so 35 A, and that is over the module's 30 A. One fuse
can't do both. Change the layout: give each string its own fused input.

### Which code applies to you

| | NEC 2017 | NEC 2020 | NEC 2023 |
| --- | --- | --- | --- |
| DC maximum current | 690.8(A)(1) | 690.8(A)(1), first of two methods | Same as 2020 |
| Inverter output maximum current | 690.8(A)(3) | 690.8(A)(1)(e) and 705.28(A) | 705.28(A) |
| Wire and device at 125 percent | 690.8(B), 690.9(B) | 690.8(B), 690.9(B); 705.28(B) and 705.30 for the inverter output | Same as 2020 |
| String fuse not needed | 690.9(A) Exception | 690.9(A), a list item | Same as 2020 |
| Roof sun adder | 33 C under 7/8 in | 33 C under 7/8 in, now 310.15(B)(2) (a 2020 job is worked on both keyed editions; the 2017 run matches) | 33 C under 3/4 in |

The solar section numbers are believed to match and not yet checked against
the printed book. The roof adder is the pack's checked entry for 2017 and
2023; public sources put 2020 at 7/8 in, with 3/4 in new in 2023. Check
your book.

Your city or state may amend Articles 690 and 310, and your utility has its
own rules. Here's how to check both: the
[new technology local rules workflow](../../workflows/check-local-rules-new-tech.md).

### Try these

1. A PV output circuit: four strings, Isc 11.2 A, copper PV wire, 40 C, two
   wires in the pipe, not on a roof, lugs not marked. What wire and device?
2. An inverter output circuit: one inverter, 32 A continuous, copper THWN-2,
   30 C, three wires, lugs marked 75 C. What wire and breaker?

<details>
<summary>Answers</summary>

1. 4 × 11.2 × 1.25 = 56.0 A. × 1.25 = 70 A at the terminals, a 70 A
   device. 60 C column: #4 copper carries 70 A. Where it runs, at 40 C:
   √(50 ÷ 60) = 0.91287, and 95 × 0.91287 = 86.72 A, over 56.
   **#4 copper, 70 A.**
2. 32 × 1.25 = 40 A, a 40 A breaker. 75 C column: #8 copper carries 50 A.
   Where it runs: 55 A at 30 C. **#8 copper, 40 A breaker.**

</details>

### When to stop and ask

- **You don't know how many strings share the combiner input, or the
  module's maximum series fuse.** Size it as if fused and get both numbers.
- **No fuse fits** between 156 percent of Isc and the module's maximum.
  Ask the module maker, or change the string layout.
- **Wire in free air under the modules.** The free-air table runs higher;
  the calculator uses the raceway table, the safe side.
- **100 kW or greater** where the engineer may use the engineering method for the
  maximum current.
- **The inverter current is only known from kW.** Get the data sheet's
  maximum continuous output current.

The ground wire, voltage drop and conduit fill are separate checks.

### Have your agent check you

> Run pv-circuit for one string, Isc 10.4 A, #10 copper PV wire, wet, 35 C,
> in sun half an inch above the roof, four current-carrying wires. Show me
> the worksheet.

## Method record

The calculator is `pv-circuit` in the calc engine. Its contract,
`src/ohmni_calc/contracts/pv-circuit.md`, lists every input, the safe side
of each default and the hand cases it has to hit. The ampacity, bundling,
roof adder, terminal rule and standard device sizes are the pack's checked
tables, shared with the wire calculators.

### Equations

- DC: Imax = strings × Isc × 1.25. AC: Imax = inverters × continuous
  output current; from kW, kW × 1000 ÷ (volts × 1.732 on three-phase), and
  1.10 times that as the heavy end.
- Condition 1: ampacity in the lower of the terminal and insulation columns
  ≥ 1.25 × Imax.
- Condition 2: insulation-column ampacity × √((Tins − Tair) ÷
  (Tins − 30)) × bundling ≥ Imax.
- Device: next standard size ≥ 1.25 × Imax, and no larger than the wire
  allows.
- String fuse needed when (strings on the input − 1) × Isc × 1.25 is more
  than the module's maximum series fuse, or (strings on the input − strings
  on this wire) × Isc × 1.25 is more than the wire's ampacity after
  conditions of use.

### Values and sources

| Value | Where it lives | Status |
| --- | --- | --- |
| 1.25 maximum current, 1.25 wire and device | `pv_circuit_current_rules` | Believed to match 690.8, 690.9, 705.28, 705.30; not yet checked |
| String fuse rule | `pv_source_fuse_rule` | Believed to match 690.9(A); not yet checked |
| PV wire 90 C wet and dry | the calculator | Believed to match its listing (UL 4703) |
| 1.10 inverter current from kW | `pv_design_figures` | Fieldcraft's own figure, not a code value |
| Ampacity, bundling, roof adder, terminals, standard sizes | the pack's shared tables | Checked against the printed 2017 and 2023 NEC |

See the [solar sources](../../docs/solar-sources.md) for what has and has
not been compared.
