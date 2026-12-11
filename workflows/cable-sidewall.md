# Check cable bend sidewall pressure

> Start with [the engine](engine-calculations.md)'s `pulling-tension`. Use this one for a single sidewall-pressure figure from a known tension and radius, for any cable. It names no code edition.

**For the electrician:** say “Check the pressure at this cable bend” and show
the cable and bend information. The agent gathers the missing facts, runs the
calculation and explains what the result does and does not establish.

**Practice and review only.** Qualified technical review is pending. This
method does not approve a bend or pulling operation.

**Agent instructions:** read the [method and evidence](../knowledge/calculations/cable-sidewall.md).
Use supplied source files, confirm ambiguous readings and prepare the private
input yourself. Do not require the electrician to transcribe a form or run
commands. Use short questions for facts the source does not establish.

## Confirm the inputs

This method supports one single-conductor cable or one multiple-conductor
cable under a common jacket. Multiple separately jacketed cables require a
different method; do not treat a bundle as one common-jacket cable.

Obtain the **tension leaving this bend** in lbf, the bend radius in ft, and
source locations/revisions and applicability for each. The tension entering a
bend, including a result from the preceding horizontal straight section, is
not its outgoing tension. This tool does not calculate the bend tension
increase. Keep that gap open if the source does not establish it.

Confirm radius rather than diameter, and confirm it applies to the actual
cable path. Do not infer radius from conduit trade size or substitute a training
radius for a loaded bend. Retain the cable identity and source notes.

If an applicable manufacturer sidewall-pressure ceiling is supplied, retain its
value in lbf/ft and its source/applicability. Never choose a generic ceiling from
memory or silently transfer one from another cable. If unknown, omit both
ceiling and ceiling source; the tool returns arithmetic without a limit check.

## Run and explain

The agent can run the fictional example from the checkout:

```sh
uv run fieldcraft calculate cable-sidewall --input examples/calculations/cable-sidewall.json --format markdown
uv run fieldcraft calculate cable-sidewall --input examples/calculations/cable-sidewall.json --json
uv run fieldcraft tools cable-sidewall
```

For an authorized calculation, put its input in the job's private folder and
quote the path. If execution is unavailable, explain the missing capability;
do not substitute model arithmetic.

Use the returned pressure and substituted calculation. Explain lbf/ft as force
per bend length, not area pressure in psi. Preserve the input snapshot, source
labels, method/reference versions, precision and limitations with the sheet.
Read the ceiling comparison separately from execution status. `completed`
means arithmetic ran; `bend_sidewall_arithmetic_only` never approves the bend
or pull. Equality to a supplied ceiling does not exceed it, and no safety factor
or product suitability is established. A near-boundary rounded display can
look equal while the unrounded comparison says exceeded; preserve that result.

Ask the returned question for missing tension/radius and rerun after corrections.
Keep the original inputs/results and user edits. Offer the readable sheet and
structured record together in a new authorized location outside the toolkit;
use the host's document tools for requested Word/PDF copies. Sharing still
requires explicit authorization.

Pressure limits, minimum bend radius, pulling-system tension ratings, clearance,
fill/jamming, lubrication, temperature and the whole route need their own
source-based review. Do not infer their acceptance from this calculation.
