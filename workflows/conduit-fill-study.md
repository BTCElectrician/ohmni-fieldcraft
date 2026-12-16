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

Confirm a complete round raceway and a full count of individual round
insulated conductors. Count ordinary conductors (including neutrals and
spares), equipment grounds and bonding conductors separately. Include each
physical entry once, even if it does not carry current in normal operation.

Confirm the actual raceway inside diameter and conductor outside diameters
in inches from applicable sources. Never infer them from trade sizes or AWG.
Use one geometry basis for the whole study.

- [One diameter](../examples/calculations/conduit-fill-study.json) (`common_diameter`).
  Confirm that every conductor, including grounds and bonds, has the same
  insulated outside diameter.
- [Mixed diameters](../examples/calculations/conduit-fill-mixed-study.json)
  (`grouped_diameters`). Give each group a unique ID, positive physical
  count, diameter, source and confirmation. Reconcile ordinary, grounding
  and bonding counts separately against the inventory. Omit the common
  diameter. A group is a way to record individual wires, never an assembly.

Verify dimensions privately and get the electrician's confirmation. The
tool accepts up to six integer and six fractional digits and 1–200 entries.
Do not round a more precise source silently.

Hold the geometry and percentage if any dimension or count is unresolved,
roles disagree, or a special case is present or unknown. Check for cables,
bundles, nipples, nonround shapes, bare conductors, protective sleeves,
maximum-count rounding and other special rules.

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

Both fictional examples run without a source percentage. The mixed example
returns **11% occupied area**. Neither run establishes an allowable fill.

```sh
uv run fieldcraft calculate conduit-fill-2023 --input examples/calculations/conduit-fill-study.json --format markdown
uv run fieldcraft calculate conduit-fill-2023 --input examples/calculations/conduit-fill-mixed-study.json --format markdown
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
