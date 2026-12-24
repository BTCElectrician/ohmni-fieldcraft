# Input Contract: pv-string-voltage

This is the whole agreement for the PV string voltage calculator: every input, how it is read, which number sets which answer and why that is the safe side, and the hand cases it has to hit. An input not on this page is refused.

Code values are believed to match the sections named and are **not yet checked against the printed book**. They live in `pv_common.py` as unsigned entries, and every worksheet lists them under "What to confirm on this job".

## What it covers, and what it refuses

It covers one plain series string of identical modules into one inverter input (one MPPT), on a dwelling, another building or the ground. It works the coldest-morning open-circuit voltage against the inverter, the module and the code limit, and the hottest-afternoon working voltage against the MPPT low end.

It refuses, by name:

- DC optimizers (the optimizer sets the string voltage; the maker's rules govern) and microinverters or AC modules (no DC string).
- Thin-film modules on the code's table (the table is for crystalline silicon); with the maker's coefficient they run.
- A design temperature colder than the table's last row (-40 C) when there is no coefficient.
- A coefficient outside what modules print (Voc 0.1 to 0.6 %/C; Vmp and Pmax 0.1 to 0.7 %/C), and a V/C figure that is really millivolts.
- Vmp at or over Voc, or under 60 percent of it (a swapped or string-total figure).
- A module maximum system voltage that is not 600, 1000 or 1500 V.

It holds by name: over 1000 V in NEC 2017 off a building (allowed up to 1500 V, but Part IX applies and is not worked), and NEC 2020 and 2026 the way the pack holds every unkeyed edition.

It says on every worksheet: the cold design temperature is the site's (ASHRAE extreme annual mean minimum), the engineering method at 100 kW or greater is not worked, and current and the tie-in are other calculators.

## The inputs

| Input | What it is | Must-have | How it is read | What it has to agree with |
| --- | --- | --- | --- | --- |
| `voc_volts` | Module open-circuit voltage at standard test conditions | Yes | Number, 5 to 300 V | Over `vmp_volts` |
| `vmp_volts` | Module maximum-power voltage | Yes | Number | Under Voc, at least 60 percent of it |
| `voc_coeff_pct_per_c` | Voc temperature coefficient, %/C, without the minus | One of the three, or `module_type` | Number. A negative is refused by the engine's guard | 0.1 to 0.6 %/C |
| `voc_coeff_mv_per_c` | Same, mV/C | | Converted: mV / 1000 / Voc x 100 | Same window after converting |
| `voc_coeff_v_per_c` | Same, V/C | | Converted: V / Voc x 100 | Over 0.6 %/C is refused as millivolts |
| `module_type` | Crystalline silicon or thin film | Only when no coefficient | mono, poly, PERC, TOPCon, HJT, IBC, half cell read as crystalline; CdTe, CIGS, amorphous, thin film as thin film | Thin film is refused on the table |
| `vmp_coeff_pct_per_c` | Vmp coefficient, %/C | One of this and Pmax | Number | 0.1 to 0.7 |
| `pmax_coeff_pct_per_c` | Power coefficient, %/C | | Number | 0.1 to 0.7 |
| `modules_in_series` | Modules on one string | Yes | Whole number, 1 to 80 | |
| `coldest` | Cold design temperature | Yes | `{"ambient_c": x}` or `{"ambient_f": x}`, -60 to 30 C. Nested so a negative reads through the engine's guard | Under `hottest` |
| `hottest` | Hot design temperature | Yes | Same shape, 5 to 55 C | Over `coldest` |
| `cell_rise_c` | Cell temperature over the air on the hot afternoon | No, default 35 | Number, 10 to 50 | Under 35 is the light end; 35 stays the heavy end |
| `inverter_max_dc_volts` | Inverter maximum DC input | Yes | Number, 50 to 1600 | Over `mppt_min_volts` |
| `mppt_min_volts` | MPPT window low end | Yes | Number | Under the maximum input |
| `mppt_max_volts` | MPPT window high end | No | Number | Between the low end and the maximum input |
| `mounted_on` | Where the array sits | Yes | "one- or two-family dwelling", "house", "residential" read as dwelling; "commercial building", "building", "warehouse" as another building; "ground", "ground mount", "field" as off a building. A bare "roof" is refused (a house or not?), and so is "carport" (on its own, or attached?) | |
| `module_max_system_volts` | Module's own maximum system voltage | No | 600, 1000 or 1500 | Not given: a warning asks for it |
| `string_electronics` | Module-level electronics | No | none, rapid shutdown units; optimizers and microinverters are refused | |

## Which number sets which answer, and the safe side

- **Cold voltage.** The maker's coefficient when given: Voc x (1 + (25 - coldest) x coefficient / 100), and never under the rated Voc. This is the method the code lists first (believed to match 690.7(A)(1)). Without a coefficient, the code's table (690.7(A)(2), Table 690.7(A)); a temperature between two rows takes the colder row, the higher factor. The table runs higher than most coefficients; it is shown beside the coefficient answer for comparison and never replaces it.
- **The limit.** The lowest of the inverter's maximum input, the code limit for the location and edition, and the module's rating. Most modules is that limit over the cold Voc per module, rounded down.
- **Hot voltage.** Vmp x (1 - (hottest + cell rise - 25) x coefficient / 100). With the Vmp coefficient it is one number. With only the Pmax coefficient the light end uses the Pmax coefficient and the heavy end adds 0.06 %/C, the most a mainstream silicon module's current coefficient takes back (a pack figure, `pv_design_figures`). A lower cell rise typed in is the light end and 35 C stays the heavy end. Fewest modules is the MPPT low end over the heavy-end Vmp per module, rounded up. When the light end needs fewer, the step and any answer that names the count give both, the heavy end first.
- **Verdict on the hot end.** Pass clean at the heavy end; fail at the light end; between, MARGINAL, naming what settles it (the Vmp coefficient, or the maker's cell temperature data).
- **MPPT high end.** A warning only, when the cold-morning working voltage (a bound: air temperature, no cell heat, and the heavy-end coefficient) passes the high end. That costs harvest, not safety.

## What the answer and the picture show

The answer leads with the highest string voltage, then what it has to stay under, the string lengths that work, the lowest working voltage, and the method. The answer carries no section number, so a held 2020 job compares the 2017 and 2023 work like for like; the citations are in the steps and warnings. The picture is a volts scale with the limit lines, the MPPT window and the cold and hot string voltages, and the verdict.

## Hand cases the calculator has to hit

Module: Voc 49.5 V, Vmp 41.6 V, Voc coefficient 0.27 %/C, Pmax 0.34 %/C. Coldest -23 C, hottest 35 C, cell rise 35 C, 600 V inverter, MPPT 250 to 550 V, a dwelling, module rated 1000 V, unless said.

| # | Job | Answer |
| --- | --- | --- |
| 1 | 10 in series | 49.5 x (1 + 48 x 0.0027) = 55.9152 V; 559.15 V under 600. Most 600 / 55.9152 = 10.73, so 10. Hot: 70 C cells; light 41.6 x (1 - 45 x 0.0034) = 35.2352, heavy 41.6 x (1 - 45 x 0.0040) = 34.112; string 341.1 to 352.4 V. Fewest 250 / 34.112 = 7.33, so 8. All pass |
| 2 | 11 in series | 615.07 V. Fails the inverter and the 600 V dwelling limit |
| 3 | No coefficient, `module_type` mono | -23 C is in the -21 to -25 row, 1.20. 59.4 V; 594.0 V, passes |
| 4 | No coefficient, `module_type` CdTe | Refused: thin film needs the maker's coefficient |
| 5 | `voc_coeff_v_per_c` 0.134 | 49.5 + 48 x 0.134 = 55.932 V; 559.3 V. With 134: refused as millivolts |
| 6 | Coldest -10 F | -23.333 C; 49.5 x (1 + 48.333 x 0.0027) = 55.9598 V; 559.6 V |
| 7 | Coldest -10 C, 1000 V inverter, another building, 18 in series, MPPT 500 | 54.17775 V; 975.2 V under 1000. Most 18 |
| 8 | Coldest -10 C, 1500 V inverter, ground, module 1500 V, 27 in series, MPPT 700 | 1462.8 V under 1500, passes on 2023. On NEC 2017: also under the 1500 V limit off a building, but over 1000 V takes Part IX, which is not worked: MARGINAL by name, not failed |
| 9 | MPPT low end 345 V | 341.1 to 352.4 V straddles it: MARGINAL, asks for the Vmp coefficient. With `vmp_coeff_pct_per_c` 0.36: 41.6 x (1 - 45 x 0.0036) = 34.8608; 348.6 V passes; 10 to 10 work |
| 10 | MPPT low end 360 V | Light end 352.4 V under it: fails. Fewest 11 is over most 10: no string length works |
| 11 | `string_electronics` optimizers | Refused by name |
| 12 | Pmax coefficient 0.34 only, 8 in series, MPPT low end 275 V | 8 x 34.112 = 272.9 V heavy, 8 x 35.24 = 281.9 V light: the working voltage is MARGINAL, and the string length is MARGINAL for the same reason, asking for the Vmp coefficient |
| 13 | Case 7 on NEC 2017 with a 1500 V inverter, module 1500 V, 21 in series, MPPT 700 | 21 x 54.17775 = 1137.7 V, over the 1000 V limit on a building other than a dwelling: fails. Most 1000 / 54.17775 = 18.46, so 18 |

## Review record

- Built from this contract in the December 2026 new technology swarm. Not yet independently reviewed. The code values are believed to match and are not yet checked against the printed book.
