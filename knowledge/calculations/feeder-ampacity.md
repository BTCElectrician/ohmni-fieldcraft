# Ordinary 2023 feeder ampacity study

This method evaluates two necessary ordinary feeder-conductor comparisons using
externally calculated Article 220 loads and supplied conductor ampacities or
sourced correction/adjustment factors. It does not calculate a service load,
choose demand factors, select a conductor or breaker, or approve an installation.
The edition remains a 2023 study basis when adoption is unknown.

## Original source and public corroboration

The original 2023 NEC 215.1/215.2, printed 70-90 / PDF 93, was visually
inspected on 2026-11-08. Related Article 220.1/.3 at printed 70-92 / PDF 95,
and 220.40 at printed 70-94 / PDF 97, were also read. Source identity and
rights metadata are packaged in `feeder-ampacity-2023-v1.json`; no source text,
page image, table row or private corpus is included.

The [official NFPA Public Input 495 report](https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2025_NEC_P10_FD_PIResponses.pdf#page=51),
PDF page 51 / footer 46 of 533, reproduces existing 215.2(A)(1) and the three
original exceptions while proposing a fourth. It corroborates the original
ordinary rule; its proposed fourth exception and rationale are not implemented
or treated as adopted law. The original source copy carries restrictive Free
Access notices and a third-party watermark. No source prose or pages are
shipped; publishing derived values and citations was decided on 2026-12-01.

## Supported domain and separate ampacity bases

`F01.feeder-ampacity.nec-2023.v1` supports an ordinary ungrounded feeder
conductor within Article 215's 1000 V ac / 1500 V dc scope, one conductor per
phase, with special-load rules and the additional 215.2(C) condition confirmed
absent. The user supplies a source-backed continuous/noncontinuous current
split from the applicable external Article 220 calculation, applicable to this
studied conductor. It must not already include the continuous-duty multiplier.
No branch-breaker sum, diversified load, phase allocation or demand factor is
invented here.

The continuous-load comparison under 215.2(A)(1) uses the ordinary noncontinuous
plus factored continuous-load floor. The second comparison under 215.2(A)(2)
uses total supplied calculated load against the conductor ampacity remaining
after applicable adjustments/corrections. That feeder clause explicitly cites
310.14; it is not silently relabeled with the branch provision's wording.
The two ampacity bases must refer to the same conductor. Do not collapse the
two thresholds into one maximum as if both used the same candidate ampacity.
When continuous current is explicitly zero, the continuous-specific comparison
is not applied; the maximum-load check remains.

The numerical operations are shared with branch studies through
`calculations/ampacity_math.py`; branch and feeder applicability screens remain
independent. The existing branch API and result fields are preserved. A caller
may supply adjusted ampacity directly or a complete sourced base, temperature
factor and conductor-count factor. No factors or ampacity rows are embedded.
Enter a conductor-count adjustment as a decimal no greater than 1 (for example,
0.80 for 80%); this only rejects an impossible increase and does not establish
that a particular factor applies. Temperature correction can be above 1 when
the sourced conditions support it. The original 2023 Table 310.15(C)(1),
printed 70-186 / PDF 189, was visually checked for the count-factor bound;
no table rows are distributed here.
Arithmetic uses 80-digit Decimal precision, HALF_EVEN intermediate rounding and
HALF_UP reporting to 12 places; comparisons use unrounded values.

## Exceptions and application holds

The original 215.2(A)(1) exceptions concern a full 100%-listed assembly including
its protective devices, a qualifying intermediate pressure-connector portion,
and a grounded conductor not connected to an overcurrent device. This first
slice invokes none. A request to rely on one withholds comparisons rather than
changing a factor. Unknown eligibility for an unused optional exception does
not block an explicitly selected ordinary path.

Grounded/neutral and equipment-ground conductors, parallel conductors, special
load rules, already-continuous-factored inputs, unconfirmed Article 220 load
calculation, or an applicable/unknown additional 215.2(C) service-conductor
minimum withhold the supported comparisons. Conditional numeric thresholds
remain labeled arithmetic; they do not become a pass. Terminations under
110.14(C), grounded-conductor minima under 215.2(B), other 215.2(C) cases,
215.3 protection, local amendments, product instructions and final selection
remain separate checks.

## Independent fictional checks

For authored currents of 80 A continuous and 40 A noncontinuous, the ordinary
floor is 140 A and the separate maximum-load threshold is 120 A. Invented
candidate bases of 145 A and 130 A satisfy only these two comparisons. A
pre-adjustment basis of 139 A fails the first; an adjusted basis of 119 A fails
the second. Hypothetical factors 0.95 and 0.8 applied to an invented 175 A
adjustment base give 133 A. Those are explicit synthetic inputs, not actual
wire/table factors or conductor selection.

Tests check exact boundaries, zero continuous load, independent applicability
holds, unused exceptions, both adjustment modes, source/inert-text preservation,
branch-regression equivalence and paired real CLI output. Qualified technical
review, verified source applicability and real-electrician/device acceptance
remain pending.
