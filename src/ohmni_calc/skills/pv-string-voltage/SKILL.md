---
name: ohmni-pv-string-voltage
description: Work out with an electrician the highest voltage a PV string reaches on the coldest morning and the lowest it works at on the hottest afternoon, against the inverter's maximum input, its MPPT window, the module's rating and the code's voltage limit, and how many modules per string work, by running the Ohmni pv-string-voltage calculator. Use when they ask how many modules fit on a string, whether a string goes over 600 V, 1000 V or 1500 V, cold-weather Voc, the temperature coefficient, Table 690.7(A), or why an inverter drops off line on hot afternoons.
---

# PV string voltage

## What it answers

A module's voltage goes up when it is cold and down when it is hot. On the coldest morning of the year, before the sun warms the cells, a string sits at its highest open-circuit voltage. That number has to stay under the inverter's maximum DC input, the module's own maximum system voltage, and the code limit for where the array sits. On the hottest afternoon the cells run 25 to 35 C over the air and the working voltage drops. That number has to stay over the bottom of the inverter's MPPT window or the inverter loses harvest or drops off.

It works both ends and gives the string lengths that work: the most modules the cold end allows, the fewest the hot end needs.

The cold end uses the module maker's Voc coefficient (believed to match 690.7(A)(1)). With no coefficient on the sheet it uses the code's table for crystalline silicon (Table 690.7(A), believed to match), and refuses thin film there. The code limit is 600 V on a one- or two-family dwelling, 1000 V on other buildings and 1500 V off buildings, the same in 2017, 2020 and 2023. In 2017 a ground system over 1000 V also takes Part IX, which it holds by name (MARGINAL, not failed). NEC 2023 adds 690.31(G), which lets dc circuits over 1000 V sit on the outside of a building other than a dwelling under conditions (no habitable rooms, under 10 ft above grade); the calculator does not work it and keeps 1000 V for every building, so a string over 1000 V on a building fails with a note pointing there.

The hot end is a design check, not a code limit. With the Vmp coefficient it is one number. With only the power (Pmax) coefficient it works a light end and a heavy end (the pack adds 0.06 %/C for the current's share) and passes clean only at the heavy end; in between it is MARGINAL and asks for the Vmp coefficient.

## Work it out with them

Talk first. It should feel like working the string out with another electrician.

1. Ask what they're stringing: "ten 400-watt modules into a 600-volt inverter on a house." Take it the way they say it.
2. Ask only for what's missing, one or two at a time:
   - Voc and Vmp off the module data sheet (`voc_volts`, `vmp_volts`). Read them back. Vmp is always lower.
   - The Voc temperature coefficient, without the minus sign, and its unit: `voc_coeff_pct_per_c` for %/C, `voc_coeff_mv_per_c` for mV/C, `voc_coeff_v_per_c` for V/C. A V/C of 134 is millivolts; the calculator stops and says so. No coefficient on the sheet: send `module_type` (mono, poly, PERC, TOPCon, HJT) and it uses the code's table.
   - The Vmp coefficient (`vmp_coeff_pct_per_c`), or the Pmax coefficient (`pmax_coeff_pct_per_c`). One is a must-have. Without the minus sign.
   - Modules in series on one string (`modules_in_series`).
   - The coldest design temperature for the site, as `coldest` with `{"ambient_c": -23}` or `{"ambient_f": -10}`. The code's note points at the ASHRAE extreme annual mean minimum design dry bulb for the nearest weather station. Never assume one; have them look it up for the job's location.
   - The hot design temperature, as `hottest` the same way. The ASHRAE 2 percent design dry bulb is the usual pick.
   - Cell rise over the air (`cell_rise_c`), only if they have a better number for an open ground rack. Default 35 C, the heavy end for flush roof mounts. A lower figure is worked as the light end, with 35 C kept as the heavy end.
   - The inverter's maximum DC input (`inverter_max_dc_volts`) and the MPPT window low end (`mppt_min_volts`, a must-have) and high end (`mppt_max_volts`).
   - Where the array sits (`mounted_on`): `one- or two-family dwelling`, `other building`, or `ground`. Send one of those words (or `house`, `commercial building`, `ground mount`); "another building" and a bare "roof" are refused.
   - The module's maximum system voltage off its label (`module_max_system_volts`: 600, 1000 or 1500).
   - Optimizers or microinverters (`string_electronics`)? This calculator refuses them by name: the maker's string rules govern. Rapid shutdown units that pass module voltage through are fine.
3. **Read the inputs back and get a yes.** "Voc 49.5, Vmp 41.6, minus 0.27 percent per degree on Voc, minus 0.34 on power, ten in series, minus 23 C coldest, 35 C hottest, 600 V inverter with a 250 V MPPT floor, on a house. Right?"
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate pv-string-voltage --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools pv-string-voltage` includes a sample input in `example`.
5. Give the answer first, in one line: "559 volts on a minus 23 morning, under the 600. Eight to ten modules work; you have ten." Read the verdict word on each check. A MARGINAL is never a pass: lead with what settles it.
6. Show the picture (`sheet.svg`): the volts scale, the limit lines, the MPPT window, and where the cold and hot strings land.
7. Walk the worksheet only as far as they want. The step "For comparison, the code's table method" shows what the table would give; the coefficient governs when the sheet has one.
8. **Say where the values come from.** The table and the voltage limits are believed to match the code and are not yet checked against the printed book; the worksheet lists them under "What to confirm on this job". Say so. Never call them checked.
9. Say every warning. The "Which code applies" warning gives the 2017, 2020 and 2023 differences; read it out on a job that is not on 2023.
10. Offer the next move: "Want to see eleven? A colder site? A 1000-volt inverter?"

## Which code applies

Pass `nec_edition` or `jurisdiction` when the job's edition is known. A 2020 job is worked on both keyed editions and held with the differences named. A city or state may amend Article 690, and Chicago's amendments are not keyed; the worksheet says so. For how to check the local rules and the utility, use the new technology local rules workflow in the Fieldcraft workflows folder (`check-local-rules-new-tech.md`).

## If they want to know why

"Silicon cells make more voltage when they're cold. On a still winter morning before sunrise the modules sit at the air temperature, and when the sun hits them they jump to open-circuit voltage before the inverter starts pulling current. That's your highest voltage of the year. The coefficient on the sheet tells you how much: a quarter percent or so per degree under 25 C. Ten modules at 49.5 volts becomes ten at almost 56 volts at minus 23. On a hot afternoon it runs the other way: the cells are 35 degrees over the air and the working voltage sags. Too short a string and the inverter can't track."

The code is in `src/ohmni_calc/calc_pv_string_voltage.py` and its contract in `src/ohmni_calc/contracts/pv-string-voltage.md`.

## What it will not do

- Optimizers, microinverters or AC modules. The maker's tool governs.
- Thin film on the code's table. It needs the maker's coefficient.
- The stamped engineering method at 100 kW or greater (690.7(A)(3)).
- Over 1000 V off a building in NEC 2017 (Part IX); it holds that by name as MARGINAL.
- Current, wire, fuses or the tie-in: those are pv-circuit and pv-interconnection.
- Pick a design temperature. The site's ASHRAE data is the job's.

## Tables it uses

- `pv_voltage_temperature_factors`: Table 690.7(A), believed to match, not yet signed.
- `pv_max_system_voltage`: 690.7, believed to match, not yet signed.
- `pv_design_figures`: the pack's 35 C cell rise and 0.06 %/C allowance. Not code values.
