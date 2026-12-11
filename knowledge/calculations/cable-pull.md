# Cable-pull section method and evidence

This first increment estimates outgoing tension for **one cable in one
horizontal straight conduit section**. It does not decide whether a pull can
proceed. Incoming tension, full cable weight per foot, section length and dynamic
friction must be supplied with source notes. It does not choose a friction value,
product limit or pulling arrangement for the electrician.

## Method source

Southwire Company's [Power Cable Installation Guide](https://www.southwire.com/medias/sys_master/installation-manuals/installation-manuals/h29/hb6/8887676141598/PowerCableInstallGuidepdf.pdf),
copyright 2005, was retrieved on 2026-11-08. Printed page 13 (PDF page 16),
E-7, gives horizontal straight conduit tension; printed page 15 (PDF page 18),
E-16, gives the single-cable weight factor. These original pages and printed
page 14 (PDF page 17), which discusses dynamic friction and restart conditions,
were rendered and visually inspected. Revision beyond the printed copyright
was not established. This is a checked historical reference, not a claim that
all current product instructions were verified.

The packaged `cable-pull-v1.json` reference identifies the source PDF checksum,
locations, review state and exclusions. The PDF remains with its publisher;
no tables or protected source pages are shipped. Results retain the packaged
reference checksum, method version, complete input snapshot and input checksum.

## Inputs and arithmetic

The pure implementation is `calculations/cable_pull.py`, method
`P01.cable-pull-horizontal-single.v1`. It applies E-7 with the single-cable
factor established by E-16. Units are force in lbf, length in ft and whole-cable
weight in lbf/ft. Do not supply conductor-only weight or confuse pounds per
thousand feet with pounds per foot. Friction is dimensionless and condition
specific; no friction table is embedded. Incoming tension includes feed/reel
and upstream effects; zero requires explicit support.

An optional sourced tension ceiling is compared to the calculated outgoing
tension. Equality does not exceed that supplied ceiling; this is arithmetic,
not a safety factor or permission to pull. The tool does not verify the ceiling
or determine whether it is the governing cable-and-equipment limit. Without a
ceiling, the result explicitly says no limit check was made.

Inputs use the shared plain-decimal grammar, with at most 12 integer and 12
fractional digits. Length, weight, friction and an optional ceiling must be
positive; incoming tension can be zero. The implementation uses 100-digit
Decimal arithmetic, enough to retain all digits in the supported multiplication
and addition, without rounding. Comparisons precede formatting. More arithmetic
digits do not establish better input accuracy.

## Independent examples and limitations

The authored fictional example uses 100 ft, 2 lbf/ft, dynamic coefficient 0.4
and incoming tension 25 lbf. Independently: the section carries 200 lbf of
cable weight, 40% gives 80 lbf friction, and adding 25 lbf gives 105 lbf outgoing
tension. This is not a manufacturer product example. Tests also use exact rational
arithmetic for decimal cases and scaling/boundary checks.

Unsupported: bends, inclines, verticals, multiple separate cables, tray/rollers,
static/start/restart friction and complete-route approval. Sidewall pressure,
bend radius, jamming, clearance, fill, temperatures, lubrication compatibility,
cable/device limits and field conditions remain separate checks. A missing
input returns a question; an unsupported configuration is rejected.

Implementation tests and source inspection do not constitute qualified technical
review, live-host conversation acceptance or engineering-use approval. No new
product database or normative/code table was established.
