# Solar calculator sources

These three calculators work the solar part of the new technology chapter: string voltage, the PV circuit's
current and wire, and where the solar ties in. Their code values are believed to match the National Electrical
Code (NEC) and have **not yet been compared with the printed book**. Every worksheet says so in "What to
confirm on this job", and every value below is marked the same way. The wire values they borrow (ampacity,
terminal columns, bundling, the roof adder and standard device sizes) are the pack's signed entries, described in
the [circuit sources](circuit-sources.md).

The [2017 NEC reader](https://link.nfpa.org/free-access/publications/70/2017) and
[2023 NEC reader](https://link.nfpa.org/free-access/publications/70/2023) contain the complete requirements.
Your city or state may amend them, and the utility has its own interconnection rules. The worked checks are in
`tests/calc_pack/test_pv_string_voltage.py`, `test_pv_circuit.py` and `test_pv_interconnection.py`; each
calculator's contract lists its hand-worked jobs.

## Entries added for solar

| Entry | What it holds | Believed to match |
|---|---|---|
| `pv_voltage_temperature_factors` | The voltage correction factors for crystalline silicon by the coldest temperature, 1.02 at 24 to 20 C up to 1.25 at -36 to -40 C | Table 690.7(A), 2017 to 2023 (Table 690.7 in 2014) |
| `pv_max_system_voltage` | In 2017, 2020 and 2023: 600 V on one- and two-family dwellings, 1000 V on other buildings, 1500 V off buildings (listed equipment). 2017: over 1000 V also takes Part IX. 2023: 690.31(G) lets dc circuits over 1000 V on the outside of a building other than a dwelling under conditions; not worked, so 1000 V is kept for every building | 690.7; 690.31(G) in 2023 |
| `pv_circuit_current_rules` | 125 percent of short-circuit current for the maximum circuit current, 125 percent again for the wire and the device, and the inverter's continuous output for the inverter output circuit | 690.8(A)(1), 690.8(B), 690.9(B); inverter output 690.8(A)(3) in 2017, 705.28 and 705.30 in 2020 and 2023 |
| `pv_source_fuse_rule` | No string fuse where the current from every other string on the input, strings paralleled at the modules included, is no more than the module's maximum series fuse, and the current from the strings off the wire is no more than the wire's ampacity | 690.9(A), the exception in 2017 and a list item in 2020 and 2023 |
| `interconnection_busbar_factors` | The 1.25 multiplier on each source's continuous output current and the 1.2 bus multiplier of the 120 percent rule. Shared with the battery connection check, so both work one busbar rule | 705.12 load-side busbar rules |
| `interconnection_code_sections` | The section numbers by edition: the 100 percent, 120 percent, sum-of-breakers and center-fed rules, feeders and taps, the supply-side rules (2017: the source devices against the service rating; 2020 and 2023: every source's continuous current against the service conductors), the solar breaker and power control systems. Shared with the battery connection check | 705.12 (2017: (A) supply side, (B) load side); 705.11, 705.12 and 705.13 in 2020 and 2023; 230.82(6) |
| `pv_design_figures` | Not a code value: 35 C of cell rise, 0.06 %/C for the current's part of the power coefficient, 1.10 for an inverter's current over kW / volts | Module and inverter data sheets |

## What each calculator rests on

### `pv-string-voltage`

The coldest-morning open-circuit voltage uses the module maker's coefficient (believed to match 690.7(A)(1)), with
the code's table for crystalline silicon when the data sheet has none (690.7(A)(2)). The code's informational note
points at the ASHRAE Handbook, Fundamentals, Climatic Design Conditions: the extreme annual mean minimum design
dry bulb temperature for the cold end. The hot-afternoon working voltage is a design check with the 2 percent
design dry bulb plus cell rise. The cell rise is the pack's figure, not a code value. At 100 kW or greater, 690.7(A)(3)
allows a stamped engineering method this calculator does not work.

### `pv-circuit`

The maximum circuit current is 125 percent of the short-circuit current (690.8(A)(1)); the wire carries 125
percent of that before conditions of use and 100 percent after (690.8(B)); the device is at least 125 percent
(690.9(B)) and no larger than the wire allows (240.4). The wire's temperature correction uses the formula the
correction table is built from (2017 310.15(B)(2), 2023 310.15(B)(1)). The roof sun adder is the pack's signed
entry: 33 C under 7/8 in in 2017 and under 3/4 in in 2023. PV wire is read as 90 C wet and dry, believed to match
its listing (UL 4703). Public sources put 2020 at 7/8 in (310.15(B)(2)); a 2020 job is worked on both keyed
editions and the stricter, the 7/8 in result, is shown. The string fuse check counts every other string on the combiner or inverter input against
the module's maximum series fuse, including a string paralleled with the faulted one on the same wire (690.9(A)).
Where strings are paralleled ahead of one fuse and that fuse has to be larger than the module allows, the
worksheet says the layout has to change.

### `pv-interconnection`

The bus checks are the load-side rules: 100 percent, 120 percent with the solar breaker at the opposite end, sum
of the breakers, and the center-fed dwelling case. Believed numbering: 2017 705.12(B)(2)(3)(a) to (e); 2020
705.12(B)(1) feeders, (B)(2) taps, (B)(3)(1) to (6) busbars with the 120 percent rule at (B)(3)(2); 2023
705.12(A) feeders and taps, (B)(1) to (6) busbars with the 120 percent rule at (B)(2). The center-fed dwelling
case, the 120 percent rule with the solar at either end, is believed to be (B)(2)(3)(d) in 2017 (which adds
not both ends), (B)(3)(4) in 2020 and (B)(4) in 2023, and is worked the same in every edition. The solar breaker
is sized from 125 percent of the inverters' own continuous output current (705.30 in 2020 and 2023), even where a
power control system holds the bus current lower. The sum-of-breakers method takes a label naming the multiple
sources. Where no solar breaker is given and the sum of the breakers is the only rule that fits, the fit is
MARGINAL until the breaker is named. Where the solar breaker's end is not said and only the 120 percent rule fits, the fit is MARGINAL until it is.

The supply side changed. In 2017 (705.12(A)) the sum of the ratings of the overcurrent devices on the power
sources may not exceed the rating of the service. In 2020 and 2023 (705.11) the sum of the power sources'
continuous output current may not exceed the service conductors' ampacity, and every source already on the service
counts. With no service conductor size given, the bound uses 240.4(B): at 800 A and under, service conductors can
be one standard size under the main. A dwelling service sized by the 83 percent rule (310.12) can be smaller
still, so read the conductors. In 2020 a source held by a power control system is left out of that sum; in 2023
the sum uses each source's 705.28(A) current, which for a controlled source is its set limit. The calculator
counts the setting on both, the safe side. Power control systems are 705.13, new in 2020; 2023 titles 705.13
energy management systems, a power control system being one kind. The utility's own rules can stop a
job the code allows, so every worksheet says to check them.

## What is not settled

- The 2020 and 2023 list numbering inside 690.8(A)(1), 690.9(A) and 705.12 matches the public sources opened on
  December 18, 2026 (see reference-checks), but has not been read in the printed book.
- The center-fed dwelling 120 percent provision is at 705.12(B)(2)(3)(d) in 2017 by public sources, with "not
  both ends" in 2017 only. The calculator works it the same on every edition; a reader should confirm it.
- The 2020 roof sun adder threshold: public sources say 7/8 in (310.15(B)(2) in 2020), with 3/4 in arriving in
  2023. A 2020 job is worked on both keyed editions, so the 2017 run's 7/8 in is the one that matches.
- Whether a jurisdiction on 2017 accepts a power control system is the inspector's call; the worksheet holds it.
- Chicago's amendments to Articles 690 and 705 are not keyed. The worksheet says so on every Chicago run.
- NEC 2026 is not keyed. A 2026 job is held by name.
