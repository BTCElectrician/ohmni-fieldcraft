# 2023 ordinary branch-circuit ampacity comparison

This bounded study compares two independently supplied ampacity bases against
2023 NEC 210.19(A)(1) and (2). It does not select a conductor or determine
code compliance. [NFPA's public input record, PI 1823](https://docinfofiles.nfpa.org/files/AboutTheCodes/70/70_A2025_NEC_P02_PISubmittals.pdf)
(PDF page 388, printed page 289) reproduces the existing 2023 section as
context for a proposed change; that proposal is not treated as adopted law.
The original 2023 section and exceptions were visually checked on printed pages
70-83–70-84. No protected code text or tables are distributed here.
The public record corroborates the method but does not itself establish a
project-specific distribution grant; the distribution posture of derived
numerical rules remains unverified.

The ordinary continuous-load calculation uses the supplied noncontinuous load
plus 125% of the supplied continuous load, checked against the separately
supplied ampacity on the 310.14 basis. The second comparison checks the
supplied corrected/adjusted ampacity against the confirmed sum of those load
components. Alternatively it multiplies a separately supplied adjustment-base
ampacity by explicitly supplied temperature and conductor-count factors before
that comparison, without intermediate rounding. These are separate bases; do
not collapse them into one generic ampacity. It does not look up the supplied
values, determine whether other adjustments apply, or verify their sources.
The comparisons are withheld unless the electrician confirms the adjusted
basis accounts for applicable corrections and both bases are for the same
candidate conductor.
The continuous component must be independently confirmed not to include that
multiplier already; some 2023 lighting unit-load provisions include it. Unknown
or already-factored inputs withhold both comparisons rather than applying it
again or automatically backing it out.
Where no continuous load is supplied, the first comparison is not applied.

This is a 2023-edition study, not a claim that 2023 is adopted at a particular
job. The ordinary path must be explicitly selected and the user must confirm
that the supplied components make up the maximum load and that no special-load
rule is needed. Optional exceptions for certain listed assemblies and certain
pressure-connector segments are not implemented. Never infer either exception;
if the user wants to rely on one, withhold these comparisons and obtain a
separate evaluation. If exceptions are merely unknown, the explicitly selected
ordinary path does not rely on them. Termination rules, adjustments, local
amendments, conductor sizing, overcurrent protection and final approval remain
separate checks. Qualified technical review and actual user/host acceptance are
pending. Results use 80-digit decimal arithmetic; reported values round to 12
decimal places, half up, and comparisons use unrounded values.
