---
name: ohmni-pv-circuit
description: Work out with an electrician the maximum current, wire size and fuse or breaker for a PV source circuit, PV output circuit or inverter output circuit, with the double 125 percent, heat, roof sun, bundling and the terminal limit, and whether a string needs a fuse, by running the Ohmni pv-circuit calculator. Use when they ask what wire a string or a combiner home run needs, why solar gets 156 percent, Isc times 1.25, 690.8, string fuse sizing, the module's maximum series fuse, or the inverter output breaker.
---

# PV circuit current, wire and device

## What it answers

A PV circuit's maximum current is the module short-circuit current (Isc) times the strings, times 1.25 for sun brighter than the test standard (believed to match 690.8(A)(1)). The wire and the device take another 125 percent on top of that (690.8(B), 690.9(B)). That is the 156 percent people talk about: 1.25 x 1.25.

The wire has to meet two conditions. One: 125 percent of the maximum current at the terminal column, no heat or bundling. Two: the maximum current after the heat correction, the roof sun adder and bundling. Then the device has to be at least 125 percent of the maximum current and no bigger than the wire allows. It gives the smallest wire that does all of it, or checks the size they have.

The inverter output circuit starts from the inverter's maximum continuous output current off the data sheet (690.8(A)(3) in 2017, 690.8(A)(1)(e) and 705.28 in 2020, 705.28 in 2023), then the same 125 percent for the wire and breaker. Given kW only, it works both ends: kW over volts, and 10 percent more for inverters that hold power at low line voltage.

A string's fuse is not always needed. With the number of strings on the combiner and the module's maximum series fuse rating, it works the current that can flow back into a faulted string from every other string on the input, a partner joined to it at the modules included, and says whether a fuse is needed, and whether a standard fuse fits between 156 percent of Isc and the module's maximum (690.9(A)).

## Work it out with them

1. Ask which circuit: a source circuit (one string), an output circuit (strings combined), or the inverter output (AC). Send `circuit`.
2. Ask only for what's missing:
   - DC: the module's Isc (`isc_amps`) and the strings on this wire (`strings`). A source circuit is one string, or two joined at the array.
   - AC: the inverter's maximum continuous output current (`inverter_output_amps`) and how many inverters (`inverters`), or `inverter_kw` with `volts` and `phase`.
   - Copper or aluminum (`material`), the size if they have one (`size`), and what's printed on the wire (`insulation`): PV wire, USE-2, THWN-2, XHHW-2. PV wire is read as 90 C wet and dry.
   - Wet location (`wet_location`): on a roof or outdoors in a pipe it is wet. A dry-only wire there stops the run.
   - How hot it gets where the wire runs (`ambient_c` or `ambient_f`): the ASHRAE 2 percent design dry bulb for the site.
   - In sun on or above a roof (`rooftop_in_sun`), and if yes how high the bottom of the pipe sits (`height_above_roof_in`). Under 3/4 inch adds 33 C in 2023 (7/8 inch in 2017 and 2020). XHHW-2 is exempt.
   - Current-carrying wires in the pipe (`ccc`): each string is two.
   - Lugs marked 75 C (`terminals_marked_75c`)? On 100 A and under it uses 60 C unless they are.
   - For a source circuit: strings on the same combiner or inverter input (`strings_on_combiner`) and the module's maximum series fuse (`module_max_fuse_amps`). Without them it sizes the wire as if fused, the safe side, and says so.
   - A device already picked (`ocpd_amps`)? It checks it.
3. **Read the inputs back and get a yes.**
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate pv-circuit --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools pv-circuit` includes a sample input in `example`.
5. Answer first: "13 amps max, number 10 PV wire carries it, 20 amp fuse if the string needs one." Lead with any failure, named for what failed.
6. Show the picture: the current, the 125 percent, the device and the two wire bars.
7. Walk the worksheet as far as they want.
8. **Say where the values come from.** The ampacity, bundling, roof adder, terminal rule and standard sizes are the pack's checked tables; the solar rules are believed to match and not yet checked. The worksheet says which is which.
9. Say every warning, including the grounding conductor and the "Which code applies" line.
10. Offer the next move: "Want it with 75 degree lugs? Eight wires in the pipe? Number 8?"

## Which code applies

Pass `nec_edition` or `jurisdiction`. The roof sun distance and the section numbers moved between editions; the worksheet names both. A city or state may amend it; for how to check, use the new technology local rules workflow in the Fieldcraft workflows folder (`check-local-rules-new-tech.md`). Darien and other keyed towns are checked for aluminum and wiring methods the same way as the wire calculators.

## If they want to know why

"The module's short-circuit current is measured under standard test sun. Real sun on a cold clear day with reflection off snow runs brighter, so the code takes 125 percent of Isc as the most the string can push. Then that current flows all day, so it's continuous: another 125 percent so the wire and the fuse don't cook. On the roof the pipe in the sun sees the air plus 33 degrees if it sits right on the roof. Lift it an inch and that adder goes away."

The code is in `src/ohmni_calc/calc_pv_circuit.py` and its contract in `src/ohmni_calc/contracts/pv-circuit.md`.

## What it will not do

- Voltage drop, the equipment grounding conductor or conduit fill: run those calculators.
- The engineering method for the maximum current at 100 kW or greater.
- Free-air ampacity under the modules: it works the raceway table, which runs lower, the safe side.
- Parallel sets: it works one set.
- Battery circuits: those are the storage calculators.

## Tables it uses

- `pv_circuit_current_rules` and `pv_source_fuse_rule`: Articles 690 and 705, believed to match, not yet signed.
- `pv_design_figures`: the pack's 1.10 for inverter current from kW. Not a code value.
- The pack's checked wire tables: `ampacity_cu` or `ampacity_al`, `insulation_wet_column` or `insulation_temperature_column`, `bundling_adjustment`, `rooftop_sun_adder`, `terminal_temperature_rule`, `standard_ocpd`.
