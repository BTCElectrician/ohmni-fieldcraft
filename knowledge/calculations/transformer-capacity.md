# Electrical power and transformer method basis

Version `electrical-reference.v1`, checked 2026-09-22. This is an original method
summary. Its machine-readable source record is packaged as
`ohmni_fieldcraft/resources/references/electrical-v1.json`. Every result includes
that file's SHA-256 and version, the method ID, and the supplied-input hash.
No licensed tables or manufacturer documents are redistributed.

## Equations and applicability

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

## Sources and inspection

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

## Verification and unresolved work

Primary sources were inspected and a separate agent independently checked
benchmark arithmetic and boundaries. These are not qualified human technical
review. No NEC table, conductor/protection rule, local adoption, or installation
approval has been verified by this method. Candidate sources and application
answers supplied at runtime remain user assertions.

Before engineering-use promotion, obtain the technical and real-host evidence
specified in the maintainers' calculation skills plan.
Changes to these formulas, references or limits require new tests/review and a
new version; preserve the old version for existing saved results.
