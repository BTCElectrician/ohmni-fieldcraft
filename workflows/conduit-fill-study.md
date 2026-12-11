# Work through a 2023 ordinary conduit area study

> Start with [the engine](engine-calculations.md)'s `conduit-fill`. Use this one only for a raceway the engine does not list (it covers EMT, rigid, IMC and PVC 40 and 80), or when the dimensions come from the maker. This study names NEC 2023 and takes the fill percent from the user.

**For the electrician:** say “Check this conduit against what's actually in it”
and show the raceway and conductor information. The agent gathers missing
facts, looks up the correct private reference category and runs the shared tool.

**Study only.** The numerical comparison does not establish code compliance,
maximum permitted count, physical fit or installation approval. Qualified
technical review and real-user/device acceptance remain pending.

**Agent instructions:** read the [method and source boundaries](../knowledge/calculations/conduit-fill-study.md).
Use available documents before asking short questions. Prepare and execute
inputs yourself; do not require a form, terminal commands or table transcription
from the electrician. Never substitute model arithmetic for an unavailable tool.

## Confirm the actual physical inventory

This slice supports only a complete round conduit/tubing system with identical
round individual insulated conductors. Separately count ordinary conductors
(including applicable neutrals/spares), equipment grounds and bonding conductors.
Include every installed entry without duplication. Do not substitute the thermal
current-carrying count or leave grounds out. Confirm that all entries, including
grounds/bonding, share the same supported actual insulated outer diameter.

Confirm sourced common insulated outer diameter and actual raceway inner diameter
in inches. Do not infer them from AWG/category/trade-size labels. The input
precision limit is six integer and six fractional digits; do not round a more
precise source silently. Counts are limited to 1–200 by this software slice.

Ask whether the case involves cable, tied/bundled assemblies, nipples,
elliptical/nonround shapes, bare or differently sized conductors, protective
sleeves or other special fill rules. Unknown/present cases withhold complete
geometry and percentage results; do not relabel them as ordinary individual
round conductors. A tied conductor assembly must not be counted as one cable.

## Look up the applicable category using the host

The code sums the physical counts and selects one, two or over-two category.
Category/geometry-only mode can identify the needed category without any table
percentage. To compare, use an authorized private 2023 reference to locate only
that category's applicable Table 1 percentage, identifying the edition, row,
printed/PDF page and source identity. Show the electrician that one value and
citation, obtain confirmation, then run confirmed-limit mode with the selected
value and matching category. Never reuse a percentage from a different category.
If the count changes categories, look up and confirm the new row.

Never copy the source's text, notes, page or images into Fieldcraft; the value
and its citation are enough. A simulation's confirmation is authored evidence,
not a real person's confirmation. Unknown adoption can remain a
2023 study; it cannot become established governing law.

## Execute and keep the comparison narrow

The agent can run this fictional example without a source percentage:

```sh
uv run fieldcraft calculate conduit-fill-2023 --input examples/calculations/conduit-fill-study.json --format markdown
uv run fieldcraft calculate conduit-fill-2023 --input examples/calculations/conduit-fill-study.json --json
uv run fieldcraft tools conduit-fill-2023
```

For an authorized task, put the input outside the toolkit and quote its private
path. If execution is unavailable, explain the capability gap and do not guess
the answer. Correct from evidence and rerun affected calculations.

Read disposition and reasons, not just `completed`. Use the returned values and
substituted math. A supplied-percentage comparison is only numerical; do not call
it code compliance, an overfilled-code verdict, a maximum conductor count or
pulling approval. Note 7 maximum-count rounding is excluded; requested reliance
on it withholds the result. No round-up or maximum-count capacity is calculated.

Offer paired readable and structured output with inventory, selected source
category/value, dimension sources, study/adoption distinction, snapshots,
method/reference identity, hashes, precision and limitations. Save a new
authorized result outside the toolkit, preserving prior calculations and user
edits. Host tools handle Word/PDF copies; sending/sharing needs authorization.
Keep physical packing, jamming, pulling, bend radius, ampacity, other code
requirements open until separately established.


For mixed known round insulated ODs, choose `grouped_diameters` and use the [mixed practice example](../examples/calculations/conduit-fill-mixed-study.json). Inventory each OD group separately with ordinary, equipment-grounding and bonding counts, applicable known OD/source and confirmation. Have the host privately verify each selected dimension and obtain electrician confirmation. Supply aggregate totals that reconcile each count role independently. Do not also supply a common OD or call a physical bundle/cable a group of independent wires. Unknown dimensions, assemblies, bare/nonround or exception cases hold every result. Canonical code passes all groups into the same geometry; the host need not invent group-area arithmetic. For a changed count category, look up and confirm the new applicable percentage before comparison. Source authorization, review and all physical installation requirements remain separate.
