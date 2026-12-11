# Commercial motor and drive load additions

Keep each source alternative visible. A panel VA entry, a motor output current,
a drive rated input and a packaged unit's minimum circuit ampacity answer
different questions. Resolving a source conflict requires the authorized design
or selected equipment information; the calculator does not choose a winner.
Because recorded conflicts are free text and not scoped to specific boundaries,
any open conflict holds demand and demand-capacity verdicts. The tool retains
conditional arithmetic for each alternative. Separately sourced phase, branch,
neutral and fault comparisons retain their own applicability gates; their
results do not resolve the conflict or approve the installation.

The `commercial-addition` tool preserves separate feeder and service baselines,
adds an independently established demand change, and compares only separately
established demand ceilings. It can recompute a complete ordinary motor/drive
group before and after an addition. It uses the largest current at each boundary;
a new largest motor changes the group's extra allowance. Baselines must already
include the old group, with other loads unchanged. Missing baseline confirmation
leaves a sensitivity result, not a revised demand determination.

For ordinary motors the supplied current must have an independently confirmed
430.6 basis. For drives the group uses applicable rated INPUT current under
430.122(D), not output current, motor FLA or measured operating current. Multiple
drive duty ratings require the selected applicable rating. Bypass, factory
combination equipment, special duties and demand exceptions are excluded from
the group method; an independently established package/group demand delta may
still be studied through the supplied method. Marked package MCA remains a
separate conductor requirement; do not add a second largest-motor allowance to
it without an independently established applicable method.

An unbalanced commercial baseline is not converted to a balanced current.
Optional A/B/C conductor comparisons require separately established baseline
requirements, phase mapping, candidate base/terminal and adjusted ampacities,
and applicable added requirements. A supported balanced motor-group current
change can be used for each confirmed phase boundary; otherwise supply an
independently established phase delta. No phase can pass by averaging the total.
These comparisons check conductor load current only, not protective devices.
The supplied demand-delta method reports a balanced equivalent line current
only when that addition is independently confirmed balanced at that boundary.
An unbalanced or unknown addition is not converted into phase current by
dividing its total VA; independent phase requirements remain usable.

Branch comparisons independently check a supplied MCA against a candidate's
corrected and terminal-limited ampacity, and a supplied MOCP against an OCPD
upper bound. The latter does not establish the required device minimum, type,
listing or starting performance. Available fault, interrupting rating and SCCR
are independent comparisons; the fault value needs its own source and relevant
terminal confirmation, plus a confirmed complete applicable maximum study,
separately from rating sources. An idealized transformer-only estimate is not
that study. The device interrupting
rating and equipment SCCR each need their own source and applicable-voltage or
configuration confirmation; a general rating note alone is insufficient.
Missing fault evidence does not erase known load arithmetic or an independently
established comparison.
A confirmed three-wire addition gives zero direct neutral-connected load delta;
it does not prove existing neutral adequacy or absence of harmonic effects.

## Source record

- NFPA, *NFPA70, National Electrical Code*,2023 edition:220.50(A), printed70-95/
  PDF98;430.24–26,70-345/PDF348;430.122(A)–(D),70-359/PDF362. Relevant original
  pages visually checked2026-11-08. Local source SHA-256:
  `9273516532adc31474eae7710988422d400e8ff6cdf82df4f38850190bcfd221`.
- Publisher access: [NFPA2023 edition](https://link.nfpa.org/free-access/publications/70/2023).
  The inspected local copy carries Free Access restrictions and a third-party
  watermark. No protected text, table rows or PDF are distributed here;
  publishing derived values and citations was decided on 2026-12-01.
- [Schneider Electric0100DB2301, Load Planning](https://productinfo.se.com/0100db2301_elecdistfunddesignguide/viewer?docidentity=LoadPlanning-A48A0BDD&extension=xml&lang=en&manualidentity=DocumentTypeProductCategoryRangeNam-A482E1D1),
  motor feeder discussion under NEC Basic Feeder Circuit Sizing Requirements,
  read2026-11-08: corroborates the ordinary group method. This manufacturer
  guide is not governing adoption, a selected product submittal or a substitute
  for the original edition. Development proposals were not treated as law.
- Independent hand derivation: existing20A+10A motors give35A; adding30A changes
  the group to67.5A, a32.5A increase. At400V balanced this is
  22,516.6604983954VA. Adding a second10A instead changes35A to45A, a10A increase.
  These are authored numerical exercises, not published job examples.

Calculations use80-digit Decimal arithmetic and unrounded comparisons. Display
rounding is not source accuracy. Qualified technical review, governing adoption
and real-electrician acceptance remain open. Practice/review use
only; no installation approval or universal accuracy claim.
