# 2023 ordinary conduit count-category and area study

This slice selects the numeric count category and evaluates the supplied actual
conductor area using the existing conduit geometry. It does not determine
maximum permitted count, code compliance, physical packing or pull feasibility.
No NFPA percentage or dimension table is embedded. A private host lookup and
confirmation supply the applicable selected percentage when a comparison is
requested; category/geometry mode needs no percentage at all.

## Original source and boundaries

The original 2023 NEC Chapter 9 Table 1 and Notes (1)–(10), printed 70-715 /
PDF 718, were visually inspected. The source identity, checksum, notes and rights
limits are packaged in `conduit-fill-study-2023-v1.json`. The publisher's
[2023 access route](https://link.nfpa.org/free-access/publications/70/2023) is a
reading route, not evidence of a license or redistribution grant. The inspected
local copy carries restrictive Free Access notices and a third-party watermark.
No source pages, protected prose, source percentages or table rows are shipped.
Qualified technical review and real-user/device acceptance remain pending.

The actual-count domain is deliberately narrower than the table's full reach:

- A complete round conduit/tubing system with 1–200 physical entries, all
  round individual insulated conductors, with either common or grouped ODs. Supplied inner and insulated
  outer diameters are in inches and have their own source/application evidence.
- All physical ordinary entries, including applicable neutrals and spares,
  equipment-grounding conductors and bonding conductors are included without
  duplication. These are physical fill counts, not a thermal current-carrying
  conductor count. Grounds/bonding use their applicable supported insulated
  outer diameter. Bare entries remain excluded.
- Code selects one, two or over-two category from the summed physical count.
  The selected private reference category must match. Changing count into a
  different category invalidates the prior category's percentage until a new
  applicable row is looked up and confirmed.
- Cable or bundled/tied assemblies, nipples, elliptical/nonround geometry,
  protective sleeves, bare/special conductor bases and
  other special fill rules are unsupported. Unknown cases withhold geometry
  and percentage output. A tied assembly is never silently treated as one cable.

Notes (2)–(4) establish the complete-system, grounding/bonding and nipple
boundaries. Notes (5), (6) and (10) distinguish actual/applicable conductor and
raceway dimension bases. Note (8) has a different bare-conductor basis; Note (9)
has cable/elliptical treatment and distinguishes a cable from tied individual
conductors. Those alternate cases are not implemented by pretending their
inputs fit the ordinary individual-round-conductor method.

**Note (7) matters:** maximum-count rounding can differ from a strict numerical
area comparison. This method never computes a maximum count or applies a
round-up. Requested reliance on that rule withholds results. A numerical
comparison outside a supplied percentage does not establish a code violation;
maximum permitted count and compliance remain undetermined. Unknown eligibility
for an unused rounding rule does not silently invoke it.

## Shared calculation and input precision

`C01.conduit-fill-study.nec-2023.v2` calls
`calculations.visual.conduit_values` unchanged; no geometry equation or numeric
limit lookup is duplicated. It passes the complete summed count as one common-OD group,
or reconciled physical counts for each separately sourced OD group. The percentage/category is supplied
and separately confirmed, never inferred from model memory or hardcoded.

This slice bounds each positive diameter to six integer and six fractional
digits and the total count to 200, so it stays inside the existing canonical
40-digit Decimal comparison precision. Percentages retain the shared strict
plain-decimal grammar. Areas/percentages report six decimal places HALF_EVEN;
comparisons use the unrounded canonical values. A rounded display can look
equal near a boundary; preserve the returned comparison and complete inputs.
Arithmetic precision is not measurement accuracy.

The shipped fictional example has three ordinary insulated conductors and one
equipment ground, a hypothetical common outer diameter of 0.1 in and inner
diameter of 1 in. Independent rational arithmetic gives 4% occupied area; no
actual NFPA percentage is supplied. Tests use an explicitly invented 4% boundary,
not a real table value. They check independent geometry, one/two/over-two count
selection, all ground/bonding entries, source-category changes, every unsupported
or unknown screen, Note 7 exclusion, numeric boundaries, canonical geometry
reuse, context isolation, source safety and paired CLI replay.

## What remains separate

Source/value applicability, adopted edition/amendments,
physical packing, jamming, cable pulling, bend radius, ampacity/adjustments,
grounding, listing and installation acceptance remain unresolved by this area
study. One-conductor diameter fit is not proof that the complete bundle can be
installed. No conductor/raceway choice or maximum capacity is recommended.


## Mixed-diameter extension

Existing inputs retain `common_diameter` geometry by default. Optional `grouped_diameters` requires a nonempty sourced group list and no common OD. Each group has disjoint ordinary/neutral/spare, equipment-grounding and bonding counts, a known applicable round insulated OD, its own source and positive dimension-applicability confirmation. Confirm all groups are individual round insulated conductors; a group is a data grouping, never a cable or tied assembly. Group IDs are unique and each group has physical entries. Aggregate ordinary, ground and bonding counts must each reconcile independently; a same-total swap between roles does not bypass this check. Every mismatch or unknown group/source confirmation withholds all geometry and percentage output.

Original Table1 Notes3/6/10 were visually rechecked at printed70-715/PDF718 specifically for this extension. The supported calculation uses applicable known round ODs; it does not accept area-only data, infer an equivalent diameter, ship table dimensions or approximate cable assemblies. The unchanged canonical geometry evaluates all groups directly. Code still selects count category from total physical entries, and supplied percentage/category mismatch, Note7 reliance and every existing exception hold remain active. A count-category change requires a newly confirmed applicable percentage.

The [mixed example](../../examples/calculations/conduit-fill-mixed-study.json) uses invented non-table dimensions: two entries at0.2in and three at0.1in inside1in. Independent rational arithmetic gives11%, including the separate ground and bonding entries. No source percentage is embedded. Tests cover mixed geometry, independent count-role reconciliation, equal/unrounded invented limits, source/exception/category/Note7 holds, safe rendering, common-OD compatibility and actual CLI original/what-if paired replay. No compliance, packing, maximum-count or installation approval is added.

Privately selected approximate table ODs must be labeled approximate, with exact type/gauge/column and applicable notes. They are not measured product diameters. This tool evaluates supplied-OD circle geometry; it does not silently substitute calculated areas for separately tabulated areas or infer an equivalent diameter from an area-only source. Preserve source precision and limitations in the study.
