# Sequenced cable route: method, stops and remaining geometry gaps

This bounded route joins the existing section methods while keeping unrounded
intermediate tensions. It evaluates either an entirely horizontal planar
straight/bend route, or collinear straight sections at one constant supported
slope. It is arithmetic for practice/review, not an approved pull plan.

## Original-source basis

Southwire Company's [Power Cable Installation Guide](https://www.southwire.com/medias/sys_master/installation-manuals/installation-manuals/h29/hb6/8887676141598/PowerCableInstallGuidepdf.pdf),
copyright 2005, supplies E-7/E-8/E-9/E-10 at printed page 13 / PDF page 16,
one-cable factor E-16 at printed page 15 / PDF page 18, and sidewall E-20 at
printed page 16 / PDF page 19. Printed page 19 / PDF page 22 gives a procedure
of per-segment tension/sidewall calculation and comparison with established
limits, listing reverse pull as an option. The original manufacturer-hosted
pages were rendered and visually inspected on 2026-11-08. Revision beyond
copyright was not established. The source record `cable-route-v1.json` retains
the source PDF checksum; source pages/product tables are not distributed.

`P05.cable-route-single.v1` composes the existing horizontal-bend, inclined
straight and sidewall kernels. No section equations are reimplemented. Each
section receives the unrounded preceding outgoing tension. This matters when
a reported rounded value equals a ceiling while the unrounded result exceeds
it. Reported substitutions are for inspection; the displayed intermediate
numbers do not replace the actual propagated state.

## Explicit geometry and reversal

All input sections are stored in their forward order. One cable, continuous
motion, a supplied whole-cable weight and dynamic friction applying to every
section in the chosen direction are required. Horizontal planar routes permit
straight sections and horizontal turns only. Collinear routes permit straight
sections only, at one constant 0/30/45/60/90-degree slope from horizontal and
explicit forward up/down direction. Section lengths are cable-path lengths;
turns use cable-path radius, not inferred trade size or diameter.

Forward and reverse starting tensions have separate value/source fields,
including their own reel/feed assumptions. A reverse request cannot silently
reuse the forward starting tension. Reverse propagation also requires explicit
confirmation that the same supported path and conditions remain applicable.
If unknown or false, no reverse section is evaluated. Reverse traverses the
stored sections in reverse order; for a collinear slope it swaps up/down
gravity. Only confirmed horizontal planar bends may be reversed. The tool
never chooses an automatic best direction or assumes the same starting drag.

## Stops and software range

Missing chosen-direction entry tension, cable weight or friction returns a
question. The model permits at most 20 sections, supplied friction greater than
0 and at most 10, and horizontal turn magnitudes greater than 0 and at most
180 degrees. These are software scope choices, not operating recommendations.

The starting tension is checked before propagation if a sourced tension ceiling
is supplied. Thereafter both endpoints of each section are checked against it,
and each bend pressure against an optional sourced pressure ceiling. Any
exceedance stops later sections; final route tension remains withheld. Missing
limits remain explicitly missing, with no fabricated equipment defaults.

A nonpositive outgoing equation result is retained only as diagnostic and
halts propagation. Physical outgoing tension, further calculations and limit
comparison are withheld; zero is not substituted. Slack, gravity-assisted
motion or braking/control require other analysis. A separate numerical ceiling
of 10^60 lbf or lbf/ft stops propagation before oversized calculations exhaust
the declared reporting precision; it is not a product or equipment limit.

## Independent checks and unresolved work

The authored horizontal example is 25 lbf entry, 100 ft straight, 90-degree
horizontal turn at 3 ft radius, then 50 ft straight, using 2 lbf/ft and friction
0.4. Independent mpmath 1.3.0 evaluation at 110 digits gives final tension
236.932735634659006410867802319452... lbf. With separately supplied reverse
entry of 10 lbf and confirmed reverse geometry, the reverse result is
173.963315872048174576831338247947... lbf. These are arithmetic checks, not
product or field acceptance. Tests also cover unrounded limit boundaries,
constant-slope reverse gravity, every stop condition and paired CLI replay.

**Vertical bends and mixed-slope transitions remain unsupported.** E-11–E-14
vertical-bend direction/concavity/notation interpretation was not sufficiently
verified for implementation in this increment. This is an unresolved method
boundary, not a proven publication error. No vertical sign, concavity, transition
or substitute horizontal bend is inferred. A route with these features is
rejected, as are multiple separate cables, varying friction by section,
rollers/tray, static/start/restart motion and control/slack analysis.

Qualified technical review, actual product/system limits, source and installed
geometry applicability, and real-electrician/voice/device acceptance remain
unverified. Completion does not establish radius suitability, fill, jamming,
clearance, lubricant/temperature conditions, pulling-system ratings or permission
to pull.
