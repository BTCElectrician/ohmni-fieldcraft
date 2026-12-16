---
name: ohmni-lighting-layout
description: Work out with an electrician how many light fixtures a room needs, how to lay them out in rows, the spacing and wall gaps, and the foot-candles the layout delivers, by running the Ohmni lighting-layout calculator and showing the worksheet and a to-scale plan of the room. Use when they ask how many fixtures, how far apart, how many foot-candles they'll get, or the lumen method.
---

# Lighting layout

## What it answers

How many fixtures the room needs for the light they're after. How to lay them out in rows, with the spacing each way and the gap to the walls. The average foot-candles that layout delivers. Whether the fixtures are spread too far apart for their mounting height, against the spacing criterion off the fixture's photometric sheet.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask about the room and the fixture. Take it the way they say it: "30 by 20 office, 2 by 4 LED troffers, 4,000 lumens, 40 foot-candles."
2. Ask only for what's missing, one or two things at a time:
   - Length and width of the room, in feet.
   - How high the fixtures sit above the work surface, in feet. From the desk top up, not from the floor. Ask them for that number. If they only have the ceiling, have them take the desk height off it and read you the result. Do not subtract it yourself.
   - How many foot-candles, or what kind of room it is. If they give both, their foot-candles are used.
   - Lumens per fixture.
   - **The coefficient of utilization (CU)**, as a decimal from 0.1 to 1.2, like 0.62. If the sheet prints it as a whole number like 62, pass it as "62%" and the calculator reads it. Some sheets print a CU over 1.0 at a low room cavity ratio; that runs, with a line telling them to check it was read at the right ratio and reflectances. Anything outside 0.1 to 1.2 is refused. If they don't have it yet, run the room without it first. The calculator gives back the room cavity ratio to look the CU up at, and no fixture count. Then run it again with the CU.
   - **The light loss factor (llf).** They have to give it, like the CU. Ask: "What light loss factor goes with this fixture? That is the maker's lumen maintenance figure times the dirt and cleaning allowance for this room." The designer's fixture schedule or the fixture sheet gives it. As guidance only, a clean office on LED is often near 0.8 and a dirty shop runs far lower; do not pick one for them. Without it the calculator refuses and asks. A typed figure over 0.9 runs with a warning that it is high for a maintained figure. Over 1.0 is refused. If they give a room type and their own foot-candles, their number is used.
   - **The spacing criterion off the photometric sheet.** Ask: "What spacing criterion is on the sheet? If it gives two, one along the fixture and one across it, give me both." One figure goes in as `spacing_criterion` and is used both ways. Two go in as `spacing_criterion_along` (spacing measured the way the fixture's long side runs) and `spacing_criterion_across`. Never both kinds at once. If the sheet prints 0 and 90 degrees and they cannot tell which is which, give the smaller one as `spacing_criterion`. With no figure the grid is still laid out, but the spacing check is MARGINAL and names the criterion the sheet has to show to clear it.
   - Give fixture dimensions in feet. Confirm which way the long side runs. Use `fixture_orientation` set to `along` for the room length or `across` for its width. Resolve competing directions before comparing the grid. Keep the calculated fixture count separate from what the drawings or field inventory show.
   - Feet and inches can go in as they say them: "8 ft 6", "8'-6\"", or "102 in" on a feet input. Do not convert them yourself.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "30 by 20, 8-1/2 feet above the desks, 40 foot-candles, 4,000 lumens, CU 0.65. Right?" A misheard lumen rating moves the count by whole fixtures.
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate lighting-layout --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools lighting-layout` includes a sample input in `example`.
5. Give the answer first, in one line. If the answer has a FAILED or MARGINAL line, that goes first, in its own words, with the question it asks: "Four fixtures, 2 rows of 2, but I need the spacing criterion off the sheet. This layout needs 1.3 each way to clear." Say "spacing's fine" only when the spacing check passed against the sheet's figure. A clean run sounds like: "12 fixtures, 3 rows of 4. You get about 42 foot-candles. Spacing is inside the sheet's limit." If the run had no CU, the answer is the room cavity ratio and what to look up, and nothing else. Do not give a count.
6. Show the picture (`sheet.svg` in the new result folder). It is the room in plan, to scale, with every fixture and the spacing and wall gaps dimensioned.
7. Walk the worksheet only as far as they want. Each step has the formula and their numbers in it.
8. Say every warning the calculator returned. Do not drop one.
9. Offer the next move: "Want to try a 5,000 lumen fixture? Want the fixtures turned the other way? Want it at 50 foot-candles?" Rerunning costs a second.

### The CU, in two sentences

The coefficient of utilization is the share of a fixture's lumens that actually land on the work surface after the walls, the ceiling, and the shape of the room take their cut. It comes off the fixture's photometric sheet, in the CU table, read at the room cavity ratio and the ceiling and wall reflectances. Run the room without the CU and the calculator gives them the ratio to read it at.

If they don't have the sheet, stop and get it. Do not guess a CU and do not leave it out. The quick formula without it comes out short by about the share the room eats, and the worksheet shows them by how much on their own numbers.

### How it picks the grid

First, a grid the fixtures fit on without overlapping. Then one inside the sheet's spacing limits. Then the fewest fixtures, at or over what the light needs, in even rows, with the most even spacing. Eight-foot strips go 4 rows of 3 in a 30 by 20 room, where 3 rows of 4 would overlap them end to end. If the light needs 13 of them, it hangs 5 rows of 3, not 2 rows of 7 that overlap. It fails the fit only when no grid in the room fits. Sometimes spacing, not light, sets the count. Then the calculator says so, and a lower-lumen fixture on the same grid may do the job.

## If they want to know why

Explain it the way a journeyman explains it to a first-year. Foot-candles are lumens per square foot. So the light you need is the floor area times the foot-candles. Each fixture puts out its rated lumens, but only the CU share reaches the desks, and the light loss factor takes off for the lamps aging and the lens getting dirty. Divide the light you need by what one fixture really delivers and you have the count. Round up, then lay them out so the gap to the wall is half the spacing between fixtures. That keeps the edges from going dark.

Spacing has its own limit. Hang them too far apart for how high they are and you get bright spots under each fixture and dark bands between rows, even when the average is right.

Then show them the code: open `src/ohmni_calc/calc_lighting_layout.py`. Their numbers go in at the top.

## What it will not do

- It will not do the math in its head. If the calculator can't run, it says so and stops.
- It will not guess a CU, a lumen rating, or a room size. Without the CU it gives the room cavity ratio and no count.
- It will not pass spacing on a made-up criterion. Without the sheet's figure, spacing is MARGINAL.
- It will not guess a light loss factor. Without one it refuses and asks.
- More than 2,000 fixtures in one room is refused as a slip in the inputs. A room that really is that big runs in sections.
- It gives a room average. It does not do a point-by-point, emergency lighting, or egress levels. A designer's photometric layout governs over this.
- It does not check the energy code's watts per square foot.
- It will not say the layout passes inspection.

## Tables it uses

`lighting_target_fc` from `src/ohmni_calc/tables.py`, only when they name the kind of room instead of giving the foot-candles. Those are this pack's guidance figures, typical of IES practice, not checked against a printed standard, and not code. The NEC sets no foot-candle figure: 110.26(D) asks for illumination at the working space around electrical equipment, with no number. The designer, the owner's standard, and the energy code govern.

`lighting_llf_bounds`, kept in `src/ohmni_calc/calc_lighting_layout.py`, only when they give a light loss factor over 0.9. It is the pack's own warning line, not from a code or a standard.
