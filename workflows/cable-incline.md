# Work through an inclined or vertical cable section

**For the electrician:** say “What tension does this uphill or downhill section
add?” and show the route and cable information. The agent confirms the slope
and direction, runs the arithmetic and keeps unsupported conditions visible.

**Practice and review only.** Qualified technical review is pending. This does
not approve a pull or braking/control arrangement.

**Agent instructions:** read the [method and evidence](../knowledge/calculations/cable-incline.md).
Prepare and run the private input yourself from supplied evidence; do not hand
the electrician a form or commands. Ask short questions for missing facts.

## Confirm the supported section

Confirm one cable in straight conduit, continuous motion, an exact supported
slope of 0/30/45/60/90 degrees from horizontal and pulling up or down the slope.
These are this slice's supported angles; never round a different angle or
substitute a vertical/horizontal path. Bends, multiple separate cables,
rollers/tray and starting/restarting motion require other methods.

Obtain actual straight cable-path length in ft (not horizontal projection),
whole-cable weight in lbf/ft, supplied dynamic friction and incoming tension in
lbf including feed/reel/upstream effects. Preserve source locations, revisions,
geometry/direction and applicability. Do not assume zero incoming tension or
choose friction/product limits from memory.

An optional tension ceiling needs its source/applicability. The tool compares
both incoming and outgoing endpoints to that supplied ceiling, without deciding
it is the governing cable/equipment rating. Omit ceiling and source together
if unknown.

## Run and explain

The agent can run the authored fictional example:

```sh
uv run fieldcraft calculate cable-incline --input examples/calculations/cable-incline.json --format markdown
uv run fieldcraft calculate cable-incline --input examples/calculations/cable-incline.json --json
uv run fieldcraft tools cable-incline
```

Use a quoted input path in the authorized private job folder for a calculation.
If execution is unavailable, explain the capability gap and do not substitute
model arithmetic. Correct from evidence and rerun when the user changes a value.

Explain the returned friction and signed gravity contributions and show the
substituted calculation. Uphill adds gravity; downhill subtracts it. Vertical
has no friction contribution in this model. A `completed` status only says the
arithmetic ran. Inspect disposition and reasons before presenting an outgoing
tension as supported arithmetic.

If the equation is zero or negative, say the taut-cable model did not establish
a physical pulling tension. Keep its number labeled **diagnostic equation
result only**; do not describe a negative number as pulling tension, clamp it
to zero, propagate it downstream or suggest a braking/control solution. The
tool withholds physical outgoing tension and ceiling comparison for that case.

Save readable and structured output together with sources, snapshots,
method/reference identity, precision and limits in a new authorized location
outside the toolkit. Preserve previous calculations and user edits. Host tools
handle Word/PDF; sending/sharing still requires explicit authorization.

Actual product/system ratings, transient behavior, control/slack, whole-route
feasibility, bends/sidewall/radius, clearance/fill/jamming and environmental or
lubricant conditions remain separate source-based checks.
