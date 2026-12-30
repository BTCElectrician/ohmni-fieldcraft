# Work through a transformer

Tell your agent the exact model number, or show it the manufacturer's sheet or
the actual unit nameplate. You can ask, “What should the full-load line current
be on each side?” or “Does this printed amperage make sense?” Your agent should
show you where it got the kVA and voltage, calculate the currents, and talk
through anything that does not match. Correct it out loud if it misreads a
number.

Try: “Look up Schneider EXN75T3H. Show me the published 75 kVA, 480 V primary
and 208Y/120 V secondary, calculate line current on both sides, and tell me
why the data sheet calls 208.18 A primary current.” See the
[worked example](EXN75T3H.md) and [printable study sheet](EXN75T3H.svg).

To practice the math, say: “Make 10 fictional transformer-current problems
like this, one at a time. Let me try each one, then check it and show me the
steps.” The [worked example](EXN75T3H.md) shows the formula and substitution;
new practice ratings are fictional and do not change Schneider's data.

The Schneider data sheet lists 208.18 A as *primary operational current*. Calculating
from 75 kVA and 480 V gives about 90.21 A on the primary; calculating at 208 V
gives about 208.18 A on the secondary. Those numbers do not explain the data sheet's
primary-current figure. Check the actual nameplate and ask Schneider to clarify it before using
the printed amperage for field decisions.

The checked data sheet values, page excerpts and the unresolved current row are
kept in the [reference record](EXN75T3H-reference.json).

This example covers only model EXN75T3H. Another transformer needs its own
manufacturer information. The study sheet does not size conductors or
protection, set taps, establish grounding, or show terminal connections.
