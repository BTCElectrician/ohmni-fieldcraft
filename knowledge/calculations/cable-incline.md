# Inclined and vertical straight cable sections

This bounded method calculates tension through one straight conduit section for
one cable, pulling up or down an explicitly identified slope. A nonpositive
outgoing equation result is retained only as a diagnostic; physical outgoing
tension, endpoint maximum and ceiling comparison are withheld. It does not
solve slack, gravity-assisted motion or braking/control design.

## Method source and software scope

Southwire Company's [Power Cable Installation Guide](https://www.southwire.com/medias/sys_master/installation-manuals/installation-manuals/h29/hb6/8887676141598/PowerCableInstallGuidepdf.pdf),
copyright 2005, printed page 13 / PDF page 16, E-8/E-9 and definitions, supports
inclined/vertical straight sections in both directions. Printed page 15 / PDF
page 18, E-16, gives the one-cable weight factor. The original manufacturer
pages were rendered and visually checked on 2026-11-08; no newer revision was
established. The packaged `cable-incline-v1.json` retains the source checksum,
locations and stop condition; source pages/product tables are not distributed.

`P04.cable-incline-single.v1` in `calculations/cable_incline.py` supports exact
slope magnitudes of 0, 30, 45, 60 and 90 degrees from horizontal, continuous
motion and one cable. These are software scope choices, not a manufacturer
restriction on allowable slope. Other slopes are rejected rather than rounded.
The 90-degree case is vertical; the zero-degree case agrees with the existing
horizontal straight calculation. Angle components use exact elementary
relationships and Decimal square roots, avoiding a new trigonometry library.

Required quantities are supplied incoming tension in lbf, positive whole-cable
weight in lbf/ft, positive dynamic friction and positive **actual cable-path**
section length in ft. Horizontal projection is not section length. Pull direction
is explicit. No zero-tension, friction or product-limit default is supplied.

Gravity adds tension pulling uphill and subtracts downhill; friction opposes
motion in both directions. At vertical, the friction contribution is zero in
this model and gravity contributes the cable weight in the section with its
appropriate sign. A source-backed ceiling is optional; if supplied, both the
incoming and calculated outgoing endpoints are checked, so a descending segment
cannot hide a larger incoming tension. This is a stated endpoint comparison,
not proof that transient tension or a complete pulling system is acceptable.

The implementation uses 80-digit Decimal arithmetic with HALF_EVEN intermediate
rounding and HALF_UP reporting to 12 decimal places. Decisions use unrounded
values. These digits describe arithmetic, not measurement accuracy.

## Independent checks and unresolved work

The fictional 100 ft, 2 lbf/ft, 0.4 friction, 25 lbf incoming, 30-degree uphill
example gives 194.282032302755... lbf outgoing. At vertical up, it gives
225 lbf. At vertical down with 300 lbf incoming it gives 100 lbf; with 25 lbf
incoming the equation is −175 lbf and no physical outgoing tension is returned.
Tests independently check the elementary-angle arithmetic, both-direction signs,
zero-degree agreement, vertical limit, nonpositive stops, both endpoint ceiling
cases, context isolation and CLI preservation.

Actual product ratings, source applicability, field conditions and qualified
technical review remain unresolved. Bends, multiple separate cables, tray,
start/restart conditions, slack/control and whole-route planning are unsupported.
No installation, cable, equipment, radius, sidewall, fill/jamming/clearance or
lubrication/temperature acceptance is implied.
