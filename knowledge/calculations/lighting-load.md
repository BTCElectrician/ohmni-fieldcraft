# 2023 ordinary office minimum-lighting component

This bounded method calculates only the minimum general-lighting component for
one source-confirmed office-type occupancy. It uses privately supplied unit-load
and whole-component demand values, with no embedded table rows. It does not
aggregate actual fixtures/LED drivers, determine branch-circuit number, or
complete a lighting, feeder or service calculation.

## Original source and numbering

The original 2023 NEC was visually inspected at printed 70-93–70-95 / PDF
96–98: 220.5(C), 220.11(B), 220.14(D), 220.40, 220.42(A)/(B), Table 220.42(A)
with its general note and office footnote, 220.45/Table 220.45 with its footnote,
and 220.46. The private source identity/rights status is packaged in
`lighting-load-2023-v1.json`; no source prose, table rows, PDF or page image is
included.

The inspected 2023 source uses **220.42(A)** for this non-dwelling minimum;
there is no exact 220.12 heading in the inspected Article 220. Do not substitute
older-edition numbering. The office table footnote includes banks in the
source's office-type classification. The demand table has separate dwelling,
hotel/motel and warehouse cases; a source-confirmed ordinary office type falls
in its whole-load all-other-occupancies category. Both the occupancy and exact
applicable demand category require confirmation, with tiered or exceptional
requests withheld.

## Critical continuous-load provenance

**Table 220.42(A)'s general note says its unit values already include the
continuous-load multiplier.** The tool never adds another multiplier. The
220.42(B) energy-code alternative also has its own conditions and continuous
requirement, and is excluded here rather than mixed with the ordinary table path.

The output is explicitly marked already continuous-factored, with no additional
multiplier applied, and **not ready as an unfactored branch/feeder ampacity
input**. Before those methods, an independently established unfactored
continuous/noncontinuous split is required. Do not divide this result by 1.25,
relabel it as noncontinuous, or set a consumer's “not already factored” answer
true merely to make it run. Tests exercise the real branch/feeder consumers and
confirm their comparisons are held for false/unknown unfactored-source assertions.

## Supported arithmetic and exclusions

`L01.office-lighting-minimum.nec-2023.v1` multiplies a supplied 220.5(C) floor
area in ft² by the private unit rate in VA/ft², then applies the private single
whole-component demand percentage. Output is VA/kVA; no default power factor,
watts conversion or current calculation is added. The source's informational
power-factor context is not an instruction to multiply or divide by an assumed
PF. Demand treatment is not used to determine branch-circuit number.

The source 220.5(C) floor-area basis uses the outside dimensions of the relevant
floor/building/area; dwelling-specific exclusions are not imported into this
office study. The supplied minimum does not replace actual luminaire or
ballast/LED-driver load rules when those calculations are needed.

Mixed/other occupancies, hotel/warehouse/tiered demand exceptions, the energy-code
alternative, show-window/track/special components, actual connected-load
aggregation and extra continuous multiplication are unsupported. Unknown or
requested unsupported scope withholds all VA results. Adoption remains a
separate assertion; unknown adoption can retain a clearly labeled 2023 study.

The shipped example uses invented rate 2.7 VA/ft² and invented demand 87%,
explicitly **not actual table values**, for arithmetic plumbing only. With
1000 ft² it gives 2700 VA before demand and 2349 VA afterward, with no extra
continuous multiplier. These examples do not validate a real occupancy lookup.
Tests also check exact decimal math, source gates, every unsupported condition,
context isolation, inert source labels, paired CLI output and the actual
ampacity-consumer boundary.

## Review limits

Source/value applicability, actual calculated/connected loads, other Article 220
components, jurisdiction/adoption/amendments, equipment, protection and final
selection remain outside this result. Qualified technical review and real-user/
voice/device acceptance are pending. The inspected source copy bears restrictive
NFPA Free Access notices and a third-party watermark. Only selected values are
used at runtime; no source prose, page or dataset is shipped. Publishing values
and citations like these was decided on 2026-12-01; the
repository's NOTICE file carries the NFPA trademark notice.
