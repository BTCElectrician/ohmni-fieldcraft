# Horizontal cable bend tension: method and evidence

The bounded method predicts exit tension through one horizontal planar conduit
bend for one cable, then evaluates sidewall pressure using the **unrounded**
exit tension. All cable, friction, geometry and incoming-tension facts are
supplied; no product limit or installation approval is inferred.

## Original source

Southwire Company's [Power Cable Installation Guide](https://www.southwire.com/medias/sys_master/installation-manuals/installation-manuals/h29/hb6/8887676141598/PowerCableInstallGuidepdf.pdf),
copyright 2005, printed page 13 / PDF page 16, E-10 and variable definitions,
provides the horizontal bend equation including cable weight and radius.
Printed page 15 / PDF page 18, E-16, establishes the one-cable factor. Printed
page 16 / PDF page 19, E-20, uses the exit tension for sidewall pressure.
These original manufacturer-hosted pages were rendered and visually inspected
on 2026-11-08. The source record is `cable-bend-v1.json`; the PDF checksum and
reference/input checksums are retained. No source pages or product tables are
redistributed. Revision beyond copyright was not established.

## Implementation and numerical scope

`calculations/cable_bend.py` implements `P03.cable-bend-horizontal-single.v1`.
It uses the full E-10 equation, not the E-15 exponential approximation, and
retains the weight/radius term even when incoming tension is zero. The existing
E-20 sidewall kernel receives the unrounded result, so rounding a displayed
exit tension cannot silently change a near-boundary pressure decision.

Required inputs: nonnegative incoming tension in lbf, positive whole-cable
weight in lbf/ft, supplied positive dynamic friction, positive turn angle in
degrees and positive bend radius in ft. This software slice supports turns up
to 180 degrees and friction up to 10. Those bounds define software scope and
numerical range, not manufacturer operating advice. Geometry must explicitly
be horizontal and planar, motion continuous, and configuration one cable.

Arithmetic uses 100-digit Decimal precision, HALF_EVEN intermediate rounding,
a 100-digit pi constant, and Decimal exponential/square-root operations.
Subtraction in the hyperbolic sine retains substantially more than the returned
12 decimal places within the supported domain. Returned values round HALF_UP
to 12 decimal places; pressure and optional ceiling checks use unrounded
results. More arithmetic digits do not improve measured-input accuracy.

The authored example uses 105 lbf incoming, 2 lbf/ft, friction 0.4, a 90-degree
horizontal turn and a 3 ft radius. Independent evaluation with mpmath 1.3.0 at
110 digits gives 196.932735634659006410867802319452... lbf exit tension and
65.644245211553002136955934106484... lbf/ft pressure. These are independently
computed arithmetic expectations, not a technical review or product example.
Tests also compare different geometries with the standard math library, retain
the zero-incoming weight term, check numerical extremes/context isolation and
exercise the unrounded bend-to-pressure decision boundary.

## Remaining gaps

Actual product limits, cable-path bend applicability, qualified technical
review and real-electrician/voice acceptance remain unverified. Vertical or
out-of-plane bends, multiple separate cables, rollers/sheaves, start/restart
friction and whole-route propagation are outside this method. Bend-radius,
fill, clearance/jamming, lubrication/temperature and pulling-system rating
checks remain separate. Supplied tension/pressure ceilings only produce
comparisons; they are not governing ratings or permission to pull.
