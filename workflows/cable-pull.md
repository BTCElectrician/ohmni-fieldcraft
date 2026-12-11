# Work through a cable-pull section

> Start with [the engine](engine-calculations.md)'s `pulling-tension`. Use this one only for a cable the engine does not list, with the cable weight and friction from the maker (for example medium-voltage, shielded or multiconductor cable, or a raceway outside the engine's five). It names no code edition.

**For the electrician:** say “Help me plan this cable pull” and show the route
and cable information. Your agent checks what this tool can cover, asks for
missing facts, runs the calculation and explains what still needs review.

**Practice and review only.** Qualified technical review is pending. This tool
covers one cable moving through one straight horizontal conduit section; it
does not approve a pull or choose equipment.

**Agent instructions:** use the supplied drawing, cable data and pulling setup
before asking questions. Prepare the private input file and execute the tool;
do not hand the electrician a form or command assignment. Read the
[method and evidence](../knowledge/calculations/cable-pull.md).

## Establish the supported section

Confirm one cable, a horizontal straight conduit section and a continuously
moving pull. Multiple separate conductors/cables, bends, verticals, inclines,
rollers and tray are outside this first increment. Do not replace a bent route
with an equivalent straight length or use this result as a full-route estimate.
For an unsupported route, explain the boundary and retain the information for
qualified planning; do not silently apply another equation.

Collect the cable identity, section length in ft, whole-cable weight in lbf/ft,
applicable dynamic friction coefficient and incoming section tension in lbf.
Keep source locations/revisions and how each value applies. Incoming tension
must include reel/feed drag and upstream tension; never assume zero. Do not
use a generic friction value from memory, a training value as a product value,
or conductor-only weight in place of the whole cable.

An optional tension ceiling needs its source and applicability. Never invent
cable, eye/grip, rope, swivel, puller or anchor ratings. A user-supplied ceiling
is not established as the governing system limit by this tool. If unavailable,
leave both ceiling and its source unset; the result remains arithmetic only.

## Execute and review

The agent runs this fictional example from the toolkit checkout:

```sh
uv run fieldcraft calculate cable-pull --input examples/calculations/cable-pull.json --format markdown
uv run fieldcraft calculate cable-pull --input examples/calculations/cable-pull.json --json
uv run fieldcraft tools cable-pull
```

For an authorized calculation, create the input in the job's private folder,
quote its path and run the same tool. If execution is unavailable, explain the
missing capability; do not substitute model arithmetic.

Explain outgoing tension as supplied incoming tension plus the friction added
in this section. Use the returned values, preserve the complete record and
unknowns, and state whether the optional supplied ceiling was exceeded. A
`completed` result means arithmetic ran; `section_arithmetic_only` never means
permission to pull. Ask returned questions for missing inputs, correct from
evidence and rerun. Preserve prior inputs/results and user edits.

Review the actual cable and pulling system limits, bends/sidewall pressure,
clearance/jamming/fill, temperature, lubricant compatibility, starting/restarting
conditions and whole route separately. No checklist completion or successful
calculation establishes those facts. Keep unresolved conditions visible.

Offer the returned sheet and structured record together in a new authorized
job location outside this repository. Use the host's document tools for any
requested Word/PDF output. Sending or sharing still needs explicit authorization.
