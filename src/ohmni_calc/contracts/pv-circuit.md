# Input Contract: pv-circuit

This is the whole agreement for the PV circuit calculator: every input, how it is read, which number sets which answer and why that is the safe side, and the hand cases it has to hit. An input not on this page is refused.

The solar rules are believed to match the sections named and are **not yet checked against the printed book** (unsigned entries in `pv_common.py`). The wire values it borrows (ampacity, wet and dry columns, bundling, the roof adder, the terminal rule and standard device sizes) are the pack's signed entries.

## What it covers, and what it refuses

It covers one set of conductors for a PV source circuit (one string, or two joined at the array), a PV output circuit (strings combined), or an inverter output circuit (AC, from one or more inverters to the tie-in). It works the maximum circuit current, the wire against two conditions, the overcurrent device, and for a source circuit whether a string fuse is needed.

It refuses, by name:

- DC inputs on the inverter output circuit, and AC inputs on a DC circuit.
- A source circuit carrying more than two strings (that is an output circuit).
- Fewer current-carrying wires than the strings in the pipe need (two per string).
- Bare wire and cables (NM, UF, MC). A wire not rated for a wet location when `wet_location` is yes.
- `strings_on_combiner` without `module_max_fuse_amps`, or fewer than the strings on this wire.
- A wire bigger than one set in the table carries; parallel sets are not worked.

It says on every worksheet: free air under the modules is worked as raceway (the lower figure), the grounding conductor is a separate calculator, and the engineering method at 100 kW or greater is not worked.

## The inputs

| Input | What it is | Must-have | How it is read | What it has to agree with |
| --- | --- | --- | --- | --- |
| `circuit` | Which circuit | Yes | source, output, inverter output (and plain spellings) | |
| `isc_amps` | Module short-circuit current | Yes, DC | Number, 1 to 30 A | Refused on the inverter output |
| `strings` | Strings on this wire | Yes, DC | Whole number | Source circuit: 1 or 2 |
| `inverter_output_amps` | Inverter maximum continuous output current | AC, or `inverter_kw` | Number | Refused on DC |
| `inverter_kw`, `volts`, `phase` | Inverter rating when the amps are not known | AC, instead of the amps | kW over volts (x 1.732 on three-phase) is the light end; x 1.10 is the heavy end | |
| `inverters` | Inverters on this wire | No, default 1 | Whole number | |
| `material` | Copper or aluminum | Yes | The pack's reader | |
| `size` | Wire size | No | A row of the ampacity table | Not given: the smallest that works |
| `insulation` | What is printed on the wire | Yes | PV wire is 90 C wet and dry (believed to match its listing); every other name through the pack's insulation reader | Wet: has to have a wet rating |
| `wet_location` | Any of it wet | Yes | yes or no | |
| `ambient_c` or `ambient_f` | Design air temperature | Yes, exactly one | Number | |
| `rooftop_in_sun` | Any of it in sun on or above a roof | Yes | yes or no | |
| `height_above_roof_in` | Bottom of the pipe above the roof | Yes on a roof | Number, inches | Under the signed distance adds the signed adder; XHHW-2 exempt |
| `ccc` | Current-carrying wires in the pipe | Yes | Whole number | DC: at least two per string |
| `terminals_marked_75c`, `terminals_marked_60c_only` | Lug marking | No | The pack's terminal reader | 100 A and under: 60 C unless marked |
| `strings_on_combiner` | Strings landing on the same combiner or inverter input | No (source only) | Whole number | At least `strings` |
| `module_max_fuse_amps` | Module maximum series fuse rating | With `strings_on_combiner` | Number | |
| `ocpd_amps` | A device already picked | No | Number | At least 125 percent of the maximum current and no more than the wire allows |

## Which number sets which answer, and the safe side

- **Maximum circuit current.** DC: strings x Isc x 1.25 (believed to match 690.8(A)(1)). AC: inverters x the continuous output current (690.8(A)(3) in 2017; 690.8(A)(1)(e) and 705.28(A) in 2020; 705.28(A) in 2023). From kW the heavy end is 1.10 times kW over volts, because inverters often hold their power at low line voltage and publish a higher current. Pass clean only at the heavy end; a wire that carries the light end and not the heavy one is MARGINAL asking for the data sheet.
- **Condition one, at the terminals.** 1.25 x the maximum current against the ampacity in the cooler of the terminal column and the insulation column, with no heat or bundling (690.8(B)(1); 705.28(B) for the inverter output in 2020 and 2023).
- **Condition two, after conditions of use.** The maximum current against the insulation column x the heat correction x the bundling factor. Heat: the air plus the signed roof adder when the pipe is in sun under the signed distance and the wire is not XHHW-2. The correction uses the square-root formula the correction table is built from.
- **Device.** At least 1.25 x the maximum current, the next standard rating up (fuses' list on DC, breakers' on AC). No larger than the wire allows: the pack's shared device-for-wire rule (next size up where the usable ampacity is not a standard rating, held to the small-wire limits).
- **String fuse.** Needed when (strings on the combiner - 1) x Isc x 1.25, the current every other string can push into a faulted module string, partners joined at the modules included, is over the module's maximum series fuse, or when (strings on the combiner - strings on this wire) x Isc x 1.25 is over the wire's ampacity after conditions of use (690.9(A)). A fuse used is at least 1.25 x the maximum current and no more than the module's rating; where strings are paralleled ahead of one fuse and none fits, the worksheet says the layout has to change. Not given: the wire is sized as if a fuse protects it, the heavy end, and a warning asks for both figures. When needed, a standard fuse has to fit between 1.25 x the maximum current and the module's maximum.

## What the answer and the picture show

The answer leads with the maximum circuit current, then what the wire has to carry, the wire and whether it works, the device, and the smallest wire that works when the given one does not. No section numbers in the answer. The picture is five bars: the maximum current, 125 percent at the terminals, the smallest device, the wire at the terminal column and after heat and bundling.

## Hand cases the calculator has to hit

Copper PV wire, wet, 35 C, unmarked lugs, unless said. Copper ampacity: #12 20/25/30, #10 30/35/40, #8 40/50/55, #3 85/100/115, #1 110/130/145 at 60/75/90 C.

| # | Job | Answer |
| --- | --- | --- |
| 1 | Source, Isc 10.4, 1 string, #10, roof 1/2 in, 4 wires | 13.0 A; 16.25 A at the 60 C terminals, #10 30 A. 35 + 33 = 68 C; sqrt(22 / 60) = 0.60553; 40 x 0.60553 x 0.80 = 19.38 A. Device 16.25 to 20 A; #10 allows 20 A. Passes |
| 2 | Case 1 with #12 and 8 wires | 30 x 0.60553 x 0.70 = 12.72 A, under 13.0: fails. #12 allows 15 A, under 20: fails. Smallest that works #10 |
| 3 | Output, 6 strings, 2 wires, not on a roof | 78.0 A; 97.5 A to 100 A. 60 C: #1 (110 A). sqrt(55 / 60) = 0.957427; 145 x 0.957427 = 138.83 A |
| 4 | Case 3, lugs marked 75 C | #3 (100 A at 75 C); 115 x 0.957427 = 110.1 A. Device 100 A |
| 5 | Inverter output 48 A, THWN-2, 3 wires, not on a roof | 60 A at the terminals; 60 A breaker. 60 C: #4 (70 A). Lugs 75 C: #6 (65 A, 70 A next size up) |
| 6 | Case 1 with #12 and the pipe 0.8 in above the roof | 2023: no adder; 30 x 0.957427 x 0.80 = 22.98 A, usable 20, 20 A device, passes. 2017 (under 7/8 in): 68 C; 30 x 0.60553 x 0.80 = 14.53 A, #12 allows 15 A, fails the device |
| 7 | Case 1, 2 strings on the combiner, module fuse 20 A | Back-feed 13.0 A, under 20 A and the wire: no fuse needed |
| 8 | Case 1, 3 strings on the combiner, module fuse 20 A | 26.0 A over 20 A: fuse needed; 20 A fits |
| 9 | Case 8 with Isc 13.9 | 17.375 A; 21.72 A to 25 A, over the module's 20 A: fails the fuse. #10 allows 20 A: fails the device. Smallest wire #8 |
| 10 | Case 1, aluminum, Darien | The town's aluminum rule fails it, as in the wire calculators |
| 11 | Case 1 with THHN | Refused: not rated for a wet location |
| 12 | Source, Isc 10.4, 2 strings on #8, 4 on the combiner, module fuse 30 A | Maximum 26.0 A. Back into a faulted module string (4 - 1) x 13.0 = 39 A, over 30 A: fuse needed. Fuse 32.5 A to 35 A, over the module's 30 A: fails, change the layout |

## Review record

- Built from this contract in the December 2026 new technology swarm. Not yet independently reviewed. The solar rules are believed to match and are not yet checked against the printed book.
