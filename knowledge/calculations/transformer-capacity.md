# Transformer sizing

<img src="../../docs/assets/spellbook/transformer-sizing.svg" width="100%" alt="One-line diagram: 480 V feeds a transformer, 208Y/120 V feeds a 175 A load. 63.05 kVA, so 75 kVA is the next size up.">

[Back to the spell book](../../tools/README.md) · [Method record](#method-record)

## Learn it yourself

A transformer is rated in **kVA**: volts times amps, in thousands. To size
one, turn the load into kVA, then pick the first standard size at or above
it. That's the whole idea. The rest is knowing which voltage to use and when
to stop and ask.

### The math

| Load is | kVA |
| --- | --- |
| Single phase | volts × amps ÷ 1000 |
| Three phase | 1.732 × volts × amps ÷ 1000 |
| Given in kW | kW ÷ power factor |

On three phase, use the line-to-line voltage (208, 480), and 1.732 is the
square root of 3. Running it backwards gives the full-load current:
amps = kVA × 1000 ÷ (1.732 × volts).

### Worked example

A panel on the secondary carries **175 A** at **208Y/120 V, three phase**.
It's fed from 480 V.

1. kVA = √3 × 208 × 175 ÷ 1000 = **63.05 kVA**. With 1.732 on a
   calculator you get 63.04; the last digit doesn't change the size.
2. Common three-phase sizes run 45, 75, 112.5 and 150 kVA. The first one at
   or above 63.05 is **75 kVA**.
3. Loading: 63.05 ÷ 75 = **84%**.
4. Check the nameplate current of what you picked. Secondary:
   75,000 ÷ (1.732 × 208) ≈ **208 A**. Primary: 75,000 ÷ (1.732 × 480) ≈ **90 A**.

The secondary current is more than the 175 A load, so the 75 kVA covers it.

### Try these

1. A 120/240 V single-phase panel carries 150 A. What size?
2. A 480 V three-phase load is 90 kW at 0.9 power factor. What size?

<details>
<summary>Answers</summary>

1. 240 × 150 ÷ 1000 = 36 kVA. Common single-phase sizes are 25, 37.5 and
   50 kVA, so 37.5 kVA, loaded to 96%. That's tight. Ask whether load will be
   added before you settle on it.
2. 90 ÷ 0.9 = 100 kVA. Next size up is 112.5 kVA, loaded to 89%.

</details>

### When to stop and ask

The next size up is the starting point, not the answer, when:

- **A big motor starts on it.** The voltage dip may set the size. See
  [motor start voltage dip](motor-start.md).
- **The load is mostly electronics,** such as drives, LED drivers or servers. Heat from
  harmonics may call for a K-rated or larger unit.
- **The phases are lopsided.** Size for the heaviest phase, not the average.
- **Load will be added.** Ask the engineer what spare capacity to carry.

Protection and the secondary conductors are separate checks. Sizes and
ratings come from the job's drawings and the supplier's list, not from
this page.

### Have your agent check you

> Run transformer-capacity for a 175 A load at 208 V three-phase, fed from
> 480 V, with 75 kVA as the candidate. Show me the worksheet.

## Method record

The record below is what the calculator follows and what a reviewer checks.

Version `electrical-reference.v1`, checked 2026-09-22. This is an original method
summary. Its machine-readable source record is packaged as
`ohmni_fieldcraft/resources/references/electrical-v1.json`. Every result includes
that file's SHA-256 and version, the method ID, and the supplied-input hash.
No licensed tables or manufacturer documents are redistributed.

### Equations and applicability

Let S be total apparent power in kVA, P electrical input real power in kW,
V the RMS voltage in volts, I RMS line current in amperes, and PF the supplied
total power factor magnitude. For single phase, V is across the served load or
winding. For balanced three phase, V is line-to-line and S is all three phases.

| Quantity | Single phase | Balanced three phase |
| --- | --- | --- |
| Apparent power | S = V × I / 1000 | S = √3 × V × I / 1000 |
| Line current | I = 1000 × S / V | I = 1000 × S / (√3 × V) |
| Real power, when PF supplied | P = S × PF | P = S × PF |
| Apparent power from kW | S = P / PF | S = P / PF |

The method permits 0 < PF ≤ 1. A missing PF remains missing; kVA/current can be
calculated without inventing kW. Zero PF conversion is unsupported. Negative
power/export, unbalanced, harmonic and special-load design are outside scope.
Input quantities use nonnegative decimal strings (up to 12 integer and 12
fractional digits); voltages are >0 and ≤1000 V. These are software domain
limits, not assertions that every input within them is a suitable installation.

For sizing, multiply load kVA by (1 + explicitly requested reserve fraction).
Reserve is extra capacity relative to load, not a target loading percentage,
continuous-load multiplier, or code rule. Compare unrounded required kVA with
supplied candidate ratings. For a nameplate, loading percent is 100 × load kVA /
rated kVA. No losses or excitation current are included in rated-current math.

### Sources and inspection

- **SE-FA101694:** [Schneider capacity FAQ](https://www.se.com/us/en/faqs/FA101694/),
  last modified 2026-09-17, Resolution equations/examples and special-load note.
  Supports the transformer equations and published 42 kVA / 50 kVA and
  approximately 63.05 kVA / 75 kVA examples. It excludes possible special-load
  requirements. Its examples do not supply a universal rating catalog.
- **SE-FA101600:** [Schneider kVA FAQ](https://www.se.com/us/en/faqs/FA101600/),
  last modified 2025-12-15, Resolution. Supports kW/PF conversion. Its wording
  that PF is always less than one is overbroad; do not encode that as a rule.
- **DOE-AC-POWER:** [DOE Electrical Science Vol. 3](https://www.energy.gov/sites/default/files/2026-04/DOE-HDBK-1011-92_VOL3.pdf),
  June 1992 Rev. 0, Module 9 AC Power, printed page 4 (PDF page 70),
  Power Factor, equation (9-4). Independently supports
  PF=P/S and unity PF. The sinusoidal cos(theta) relationship is not a method
  for calculating harmonic distortion or selecting harmonic-rated equipment.

The implementation uses 80-digit Decimal arithmetic and computes √3 internally.
Displayed results round HALF_UP to 12 decimal places. Decisions use unrounded
values. Digits represent arithmetic precision, not measurement accuracy.
The FAQ uses rounded 1.732; its printed 63.05 kVA is consistent with exact √3
rounded to two decimals, whereas multiplying literally by 1.732 gives 63.0448.
Tests compare published precision appropriately and separately check tighter
independently derived values.

### Verification and unresolved work

Primary sources were inspected and a separate agent independently checked
benchmark arithmetic and boundaries. These are not qualified human technical
review. No NEC table, conductor/protection rule, local adoption, or installation
approval has been verified by this method. Candidate sources and application
answers supplied at runtime remain user assertions.

Before engineering-use promotion, obtain the technical and real-host evidence
specified in the maintainers' calculation skills plan.
Changes to these formulas, references or limits require new tests/review and a
new version; preserve the old version for existing saved results.
