# Work through a horizontal cable bend

> Start with [the engine](engine-calculations.md)'s `pulling-tension`. Use this one only for a cable the engine does not list, with the weight, friction and radius from the maker. It names no code edition.

**For the electrician:** say “What happens to tension through this horizontal
bend?” and show the route and cable information. The agent gathers missing
facts, runs the calculation and shows both exit tension and sidewall pressure.

**Practice and review only.** Qualified technical review is pending. This
calculation does not approve a pull, radius, cable or pulling equipment.

**Agent instructions:** read the [method and evidence](../knowledge/calculations/cable-bend.md).
Prepare the private input and run the tool yourself. Use documents before
asking questions, and keep unknowns explicit. Do not require a form or terminal
work from the electrician.

## Confirm this method applies

Confirm one cable, continuous dynamic motion and a bend in a horizontal plane.
This slice supports turn angles greater than 0 and at most 180 degrees and a
positive supplied friction coefficient at most 10; these are software scope
bounds, not manufacturer recommendations. Vertical/out-of-plane bends, multiple
separate cables, rollers/sheaves and starting/restarting pulls are unsupported.
Do not select a different geometry just to obtain a result.

Obtain incoming bend tension in lbf (including previous sections and feed/reel
influences), whole-cable weight in lbf/ft, dynamic friction for the actual
conditions, turn angle in degrees and bend radius in ft, with source locations,
revisions and applicability. Confirm radius rather than diameter, and the actual
cable-path radius rather than an inference from trade size. Do not invent
friction, assume zero incoming tension or use conductor-only weight.

A preceding straight-section exit may establish this bend's **incoming**
tension if the connection and assumptions are confirmed. The tool calculates
bend exit tension with the full horizontal-bend method, then calls the shared
sidewall calculation internally with the unrounded result. Do not feed the
rounded displayed exit tension back as an exact value for a boundary decision.

Optional tension and pressure ceilings each require a sourced applicable value;
otherwise leave them and their sources unset. Never insert generic cable,
grip/eye, rope, swivel, puller or anchor ratings. No ceiling supplied means no
limit check; a supplied comparison remains arithmetic only.

## Run and review

The agent can run this authored fictional example from the checkout:

```sh
uv run fieldcraft calculate cable-bend --input examples/calculations/cable-bend.json --format markdown
uv run fieldcraft calculate cable-bend --input examples/calculations/cable-bend.json --json
uv run fieldcraft tools cable-bend
```

For an authorized calculation, save input in the job's own folder and quote its
path. If the tool cannot run, explain the capability gap; do not substitute
model arithmetic. Ask returned questions, correct from evidence and rerun.

Use the returned exit tension, added tension and sidewall pressure. Show the
returned substituted calculation. Pressure is lbf/ft, not psi. Explain that
changing radius can change both predicted exit tension and pressure; it is not
merely dividing the same exit tension by a new radius. Preserve the inputs,
method/reference identity, source notes, precision and limits with both the
readable and structured result. Save a new authorized result without replacing
an earlier calculation or user edits. Host document tools handle Word/PDF.

`completed` means arithmetic ran; `horizontal_bend_arithmetic_only` never means
the pull is approved. Compare supplied ceilings separately and preserve any
exceedance. Keep actual product limits, minimum bend radius, pulling equipment,
clearance/jamming/fill, lubrication, temperature and whole-route acceptance open
until separately established. Sending/sharing needs explicit authorization.
