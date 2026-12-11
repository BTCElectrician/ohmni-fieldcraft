# Cable bend sidewall pressure: method and evidence

This method calculates bearing pressure for one cable at a bend from **supplied
outgoing bend tension and bend radius**. It does not calculate the bend's tension
increase, approve its radius, or decide whether to pull. The result is in lbf/ft,
force per bend length; it is not pressure per area in psi.

## Checked source

Southwire Company's [Power Cable Installation Guide](https://www.southwire.com/medias/sys_master/installation-manuals/installation-manuals/h29/hb6/8887676141598/PowerCableInstallGuidepdf.pdf),
copyright 2005, printed page 16 / PDF page 19, E-20 and Figure F-15. The original
manufacturer PDF was downloaded and this page rendered and visually inspected
on 2026-11-08. It explicitly applies E-20 to one single-conductor cable or a
multiple-conductor cable under a common jacket. It identifies tension at the
bend exit and radius in feet. Revision beyond the copyright was not established.

The packaged `cable-sidewall-v1.json` records the source PDF checksum, location,
inspection and source gaps. No pressure-limit table or protected source page is
redistributed. Runtime records retain the method/reference identity, complete
validated input, source labels and checksums.

## Supported arithmetic and independent check

The pure implementation is `calculations/cable_sidewall.py`, method
`P02.cable-sidewall-single.v1`, applying E-20. The input must explicitly confirm
the one-cable/common-jacket configuration and outgoing-bend-tension basis.
Tension is nonnegative; radius and any supplied pressure ceiling are positive.
The optional ceiling must have a source and applicability note. With no ceiling,
the result says no limit comparison was made. No cable or system rating is
assumed or selected.

The authored fictional example uses 600 lbf leaving the bend and a 3 ft bend
radius. Independently, distributing 600 lbf over 3 ft gives 200 lbf/ft. The
example establishes no actual product limit. Tests also use exact rational
arithmetic, a repeating quotient, ceiling boundaries and radius scaling.

Inputs use plain decimal strings with at most 12 integer and 12 fractional
digits. Division uses 80-digit Decimal precision with HALF_EVEN intermediate rounding; returned quantities round
HALF_UP to 12 decimal places and comparisons use the unrounded quotient. A
rounded pressure may equal a displayed ceiling while the comparison detects
that the unrounded pressure is greater. More arithmetic digits do not improve
the underlying measurements.

## Unresolved source and application boundaries

No particular cable's pressure limit, valid loaded-bend radius, or actual
outgoing bend tension has been independently verified. Those are explicit
runtime source requirements; missing outgoing tension or radius returns a
question. The manufacturer guide's historical general limits were inspected
but were not adopted as defaults for an unidentified product.

The preceding straight-section tension is the tension **entering** a downstream
bend; it cannot replace the outgoing tension E-20 requires. Bend-tension
propagation, the E-15 exponential approximation, multiple separate cable bundle
factors and full-route planning remain unimplemented. Do not infer a radius
from conduit trade size, overall elbow size or a training radius. Confirm the
radius and its applicability from the source for the actual cable path.

Qualified technical review, installation approval, actual-host conversation
acceptance and product-specific review remain pending. Clearance, fill, jamming,
minimum bend radius, pulling-system ratings, lubrication and field conditions
are separate checks.
