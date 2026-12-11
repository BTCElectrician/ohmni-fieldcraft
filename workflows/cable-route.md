# Work through a supported cable route

**For the electrician:** say “Compare this pull direction with the other end”
or “Work through this route” and show the cable and complete path. The agent
checks supported geometry, gathers missing sources and runs the sequence.

**Practice and review only.** Qualified technical review is pending. A route
that finishes its arithmetic is not an approved pull plan.

**Agent instructions:** read the [method and evidence](../knowledge/calculations/cable-route.md).
Collect inputs conversationally from available sources, prepare the private
file and run the tool yourself. Ask short questions for unresolved facts; do
not hand the electrician a form or terminal assignment.

## Establish the route before calculating

This slice supports one cable and continuous dynamic motion, either entirely
horizontal planar straight/bend sections, or collinear straight sections at
one constant 0/30/45/60/90-degree slope with explicit forward up/down direction.
It accepts at most 20 sections. Never flatten a vertical bend or slope transition
into a horizontal bend or pretend different slopes are collinear. Vertical and
out-of-plane bend methods remain unverified for implementation; concavity and
gravity signs must not be guessed.

Read the route in its supplied forward order. Confirm every cable-path straight
length, turn angle, cable-path radius, continuity and source/revision. Obtain
whole-cable weight in lbf/ft and a supplied dynamic friction coefficient that
applies to all sections in the chosen direction. This slice rejects variable
friction by section, bundles, rollers/tray and start/restart motion. Supported
turns are greater than 0 and at most 180 degrees; friction greater than 0 and
at most 10 is a software numerical bound, not a manufacturer recommendation.

Forward and reverse need **separately supplied starting tensions and source
notes**, including entry reel/feed assumptions. Never copy forward starting
tension into reverse. Reverse also requires explicit confirmation that the
same supported geometry and conditions apply in reverse; if uncertain, keep
that option withheld. Reversal changes section order and, for a constant slope,
up/down gravity. It does not erase unsupported transitions or vertical bends.

Optional tension and sidewall-pressure ceilings need their own applicable
sources; never choose generic product or pulling-system limits. Unknown limits
remain unset. The tool compares both section endpoints and pressure at bends;
it does not establish governing cable/grip/eye/rope/puller/anchor ratings.

## Run and inspect the stopped or complete sequence

The agent can run the authored fictional example:

```sh
uv run fieldcraft calculate cable-route --input examples/calculations/cable-route.json --format markdown
uv run fieldcraft calculate cable-route --input examples/calculations/cable-route.json --json
uv run fieldcraft tools cable-route
```

For an authorized job calculation, put its input outside the toolkit and quote
the private path. If execution is unavailable, report the capability gap and
do not substitute model arithmetic. Correct from evidence and rerun.

Use the returned section order, inputs, formulas, exit tensions and bend
pressures. The tool passes full unrounded intermediate tensions internally;
do not recreate the sequence from displayed rounded values. Preserve near-boundary
ceiling results even when reported digits look equal. Pressure is lbf/ft, not psi.

Read disposition, reasons and evaluated-section count, not merely `completed`.
Missing reverse geometry confirmation withholds reversal. A supplied ceiling
exceedance, nonpositive tension or software numerical ceiling stops subsequent
sections and withholds final route tension. Keep nonpositive equation results
labeled diagnostic only; do not clamp them, propagate them, or propose a braking
solution. Later unevaluated sections must remain explicitly unevaluated.

Offer the readable and structured record together with snapshots, source
notes, method/reference identity, chosen direction, independent entry assumptions,
precision and stops. Save a new authorized result outside the toolkit; preserve
previous calculations and user edits. Host tools handle Word/PDF copies;
sending/sharing still needs explicit authorization.

Keep product limits, radius suitability, whole-system/transient behavior,
control/slack, fill/jamming/clearance, lubrication, temperature, qualified review
and field acceptance open until separately established.
