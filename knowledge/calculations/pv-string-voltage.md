# PV string voltage

<img src="../../docs/assets/spellbook/pv-string-voltage.svg" width="100%" alt="Ten modules in series. At -23 C each module makes 55.92 V, so the string makes 559.2 V, under the 600 V limit. On a hot afternoon it drops to 341.1 V, over the 250 V MPPT low end. 8 to 10 modules work.">

[Back to the new technology chapter](../../tools/new-technology.md#solar) · [Method record](#method-record)

## Learn it yourself

A solar module is a voltage source that changes with temperature. Cold makes
more voltage. Heat makes less. The number printed on the label, Voc, is at
25 C. Your job is to find the voltage on the two worst days of the year.

- **The coldest morning** sets the highest voltage. Before sunrise the cells
  sit at the air temperature. When the first light hits them, the string
  jumps to open-circuit voltage before the inverter starts pulling current.
  That number has to stay under the inverter's maximum input, the module's
  own rating, and the code limit.
- **The hottest afternoon** sets the lowest working voltage. The cells run
  25 to 35 C hotter than the air, and the working voltage (Vmp) sags. That
  number has to stay over the bottom of the inverter's MPPT window, or the
  inverter loses harvest or drops off line. That one is a design check, not
  a code rule.

Get those two right and you know how many modules a string can have.

### The math

| Step | Formula |
| --- | --- |
| Cold Voc per module | Voc × (1 + (25 − coldest C) × coefficient ÷ 100) |
| Highest string voltage | cold Voc × modules in series |
| Most modules | the limit ÷ cold Voc, rounded down |
| Hot Vmp per module | Vmp × (1 − (hottest air + cell rise − 25) × coefficient ÷ 100) |
| Lowest working voltage | hot Vmp × modules in series |
| Fewest modules | MPPT low end ÷ hot Vmp, rounded up |

Read the coefficients off the data sheet without the minus sign. A Voc
coefficient of −0.27 %/C goes in as 0.27. If the sheet gives mV/C, divide by
the module's Voc: 134 mV/C on a 49.5 V module is 0.134 ÷ 49.5 × 100 = 0.27 %/C.

No coefficient on the sheet? For crystalline silicon the code gives a table
of factors by the coldest temperature (Table 690.7(A), believed to match).
Multiply Voc by the factor for your row. The table runs a little high, which
is the safe side. Thin film has no table: you need the maker's coefficient.

The limit is the lowest of three: the inverter's maximum DC input, the
module's maximum system voltage (600, 1000 or 1500 V on its label), and the
code limit for where the array sits.

### Worked example

Ten modules on a house. Voc 49.5 V, Vmp 41.6 V, Voc coefficient −0.27 %/C,
power coefficient −0.34 %/C. The site's coldest design temperature is
−23 C and its hot design temperature is 35 C. The inverter takes 600 V
at most and tracks from 250 V up.

1. Cold Voc: 49.5 × (1 + (25 − (−23)) × 0.27 ÷ 100) = 49.5 × 1.1296 =
   **55.92 V** per module.
2. String: 55.92 × 10 = **559.2 V**. Under 600 V (the inverter, and the code
   limit on a one- or two-family dwelling). Under the module's 1000 V.
3. Most modules: 600 ÷ 55.92 = 10.73, so **10**.
4. Hot Vmp: cells at 35 + 35 = 70 C, 45 C over 25. The sheet only gives the
   power coefficient, so work two ends. Light: 41.6 × (1 − 45 × 0.34 ÷ 100) =
   35.24 V. Heavy, adding 0.06 %/C for the part the current takes:
   41.6 × (1 − 45 × 0.40 ÷ 100) = 34.11 V.
5. String hot: **341.1 to 352.4 V**. Both over the 250 V MPPT low end.
6. Fewest modules: 250 ÷ 34.11 = 7.33, so **8**.

**8 to 10 modules work. Ten fits.** For comparison, the code's table for
−23 C gives 1.20: 49.5 × 1.20 = 59.4 V, 594.0 V for ten. Still under 600,
with less room. The maker's coefficient governs when the sheet has one.

### Which code applies to you

The method and the three voltage limits read the same in 2017, 2020 and 2023.
NEC 2023 adds 690.31(G): dc circuits over 1000 V may sit on the outside of a
building other than a home, only where the building has no habitable rooms
and the equipment is under 10 ft above grade. The calculator doesn't work
that case; it keeps 1000 V on every building.

| | NEC 2017 | NEC 2020 | NEC 2023 |
| --- | --- | --- | --- |
| Voltage correction | 690.7(A)(1) maker's coefficient; 690.7(A)(2) Table 690.7(A) for crystalline silicon; 690.7(A)(3) engineering method at 100 kW or greater | Same | Same |
| One- and two-family dwelling | 600 V | 600 V | 600 V |
| Other buildings | 1000 V | 1000 V | 1000 V |
| Not on or in a building | 1500 V, listed equipment; over 1000 V also takes Part IX of 690 | 1500 V | 1500 V |

Every value in this table is believed to match the code and is not yet
checked against the printed book. Check your book.

Your city or state may amend Article 690, and your utility has its own
interconnection rules. Here's how to check both: the
[new technology local rules workflow](../../workflows/check-local-rules-new-tech.md).
Fieldcraft's calculator holds a 2020 job and works it both ways, and holds
2026 by name.

### Try these

1. Same module and inverter, ten in series, but the site's coldest design
   temperature is −30 C. Does it fit?
2. Same module, no coefficient on the sheet (it's mono PERC), −32 C, ten in
   series. Does it fit? How many do?

<details>
<summary>Answers</summary>

1. 49.5 × (1 + 55 × 0.0027) = 56.85 V. Ten is 568.5 V, under 600. It fits,
   8 to 10 work.
2. −32 C is in the −31 to −35 row, 1.23. 49.5 × 1.23 = 60.885 V. Ten is
   608.85 V, about 608.9, over 600. It does not fit. 600 ÷ 60.885 = 9.85, so
   **9** at most.
   The coefficient would likely give a lower number: ask for it.

</details>

### When to stop and ask

- **You don't have the site's cold temperature.** Look it up. The code's
  note points at the ASHRAE extreme annual mean minimum design dry bulb
  temperature for the nearest weather station. Never use a guess or a
  number from another job.
- **Optimizers or microinverters.** The maker's string rules govern. Use
  their design tool and data sheets.
- **Thin film, or a sheet with no coefficient and no clear module type.**
- **The answer is MARGINAL.** The hot end straddles the MPPT low end. Get
  the Vmp coefficient, or the maker's cell temperature data for this mount.
- **Over 1000 V off a building on a 2017 job** (Part IX), **or 100 kW or greater** where
  the engineer may use the engineering method.

### Have your agent check you

> Run pv-string-voltage for ten modules, Voc 49.5, Vmp 41.6, Voc coefficient
> 0.27 %/C, Pmax 0.34 %/C, coldest −23 C, hottest 35 C, a 600 V inverter with
> MPPT 250 to 550 V, on a house, module rated 1000 V. Show me the worksheet.

## Method record

The calculator is `pv-string-voltage` in the calc engine. Its contract,
`src/ohmni_calc/contracts/pv-string-voltage.md`, lists every input, the safe
side of each default and the hand cases it has to hit.

### Equations

Let Tmin be the cold design temperature in C, Tmax the hot design
temperature, rise the cell rise over the air, α the Voc coefficient in
%/C, γ the Vmp coefficient in %/C, n the modules in series.

- Cold Voc per module = Voc × max(1, 1 + (25 − Tmin) × α / 100). With β in
  V/C: Voc + (25 − Tmin) × β.
- Table method: Voc × the factor for the row holding Tmin; between rows the
  colder row; 25 C and warmer, 1.00. Crystalline silicon only.
- Highest string voltage = n × cold Voc. Most modules = floor(limit / cold Voc).
- Hot Vmp per module = Vmp × (1 − (Tmax + rise − 25) × γ / 100).
- Fewest modules = ceiling(MPPT low end / hot Vmp, heavy end).

### Safe side

- The maker's coefficient is used when given (the code's first method). The
  table is shown beside it for comparison.
- Cell rise defaults to 35 C, the heavy end for modules mounted close to a
  roof. A lower figure is worked as the light end with 35 C kept as the
  heavy end.
- With only the power coefficient, the heavy end adds 0.06 %/C, the most a
  mainstream silicon module's current coefficient takes back. A hot-end
  answer passes clean only at the heavy end, fails only at the light end,
  and is MARGINAL in between.

### Values and sources

| Value | Where it lives | Status |
| --- | --- | --- |
| Table 690.7(A) factors, 1.02 to 1.25 | `pv_voltage_temperature_factors` | Believed to match 2017 to 2023; not yet checked |
| 600 / 1000 / 1500 V limits | `pv_max_system_voltage` | Believed to match 690.7; not yet checked |
| 35 C cell rise, 0.06 %/C | `pv_design_figures` | Fieldcraft's own figures, not code values |

The cold design temperature is the job's. The ASHRAE Handbook, Fundamentals,
Climatic Design Conditions tables give the extreme annual mean minimum and
the 2 percent design dry bulb by weather station.
See the [solar sources](../../docs/solar-sources.md) for what has and has
not been compared.
