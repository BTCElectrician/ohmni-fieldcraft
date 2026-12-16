---
name: ohmni-pull-box
description: Work out with an electrician how big a pull box or junction box has to be for a straight, angle, U, or splice pull of 4 AWG and larger, by running the Ohmni pull-box calculator and showing the worksheet and a to-scale plan of the box with the pipes and the spacing between entries. Use when they ask about pull box size, junction box size for big wire, "6 times" or "8 times," or whether a box they have is big enough.
---

# Pull box

## What it answers

The smallest box the rule allows for this pull, and the smallest box that also lays out with every same-conductor spacing kept. Whether a box they already have is big enough both ways. How far apart the two ends of the same conductor have to come in, and where each pipe has to sit for the box to work.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what the pull is. Take it the way they say it: "two 3 inch coming in the west side, turning, two 3 inch out the top."
2. Ask only for what's missing, one or two things at a time:
   - Straight, angle, U, or splice? Pass it the way they say it: "straight", "straight pull", "angle pull", "U", "u-pull", "splice", "splice box" all read. The calculator checks their word against the walls: one wall is a U pull, two opposite walls a straight pull, two walls side by side an angle pull, three or four walls an angle pull with the straight rule across any two opposite walls. If they disagree it stops and says what the walls say. Ask them again; don't pick for them. "Splice" means the wires are spliced in the box, and the walls decide the rest.
   - Which walls, looking down with north at the top? "W", "west wall", "West" all read. Name each wall once.
   - The pipe trade sizes on each wall, in inches, and how many of each, in order along the wall. On the north and south walls go west to east. On the west and east walls go north to south. The pipes are numbered in that order: west 1 is the pipe nearest the north wall. A count of 0 is refused: a wall with no pipe is left out.
   - One row on each wall, or stacked rows? Left off, all pipes on a wall are one row, the bigger answer. Rows are kept as given; depth for the second row is not checked. On the 6 times rule every pipe in the row counts, straight ones too.
   - For stacked openings on the same wall, ask how far apart the rows are, center to center (`row_spacing_in`). Check clearance even if the openings serve different wires. Keep knockout layout open until the spacing is known.
   - On a straight pull: are any of the wires spliced in the box? This is a must-have (`splices`): yes, no, some (some spliced, some pulled through), or not sure. Spliced wires put the box on the 6 times rule (6 x largest + the others in the row). "Some" works both rules. "Not sure" passes only if both pass and is MARGINAL between them.
   - Which pipes carry the same wires (`pairs`)? Like `[["west 1", "north 2"], ["west 2", "north 1"]]`, or "west 1 to north 2". One pipe can feed more than one other pipe: give every pair, and put that pipe in a pair with each pipe it feeds. Every pipe has to be in at least one pair. With pairs given, only those pairs are held to the spacing. If they don't know yet, leave it off: then every two pipes in the box (same wall or not) could share wires, so it passes only if one layout gives every two pipes their spacing. Short of that it is MARGINAL, names a pair that falls short, and asks for the pairs; it fails only when no routing at all could work. Unpaired boxes come out big; the pairs bring them down. On three or four walls, the pairs also settle whether a pipe runs straight across, which decides the 8 times rule.
   - Do they already have a box? Its inside length (west to east) and width (north to south), in inches? If they say it in feet, pass it with the unit, like "3 ft" or "2 ft 6". Do not convert it yourself. If they only know one side, the answer is MARGINAL and says the least the other side needs.
   - If the knockouts are already punched, the measured center of each pipe (`positions_in` on its row, one number per pipe): on the west and east walls from the north wall, on the north and south walls from the west wall. Needs both box sides.
   - Only if they have the fitting maker's number: the clear space between pipes for locknuts and bushings (`clear_between_in`). The pack uses 1-1/2 inches. A smaller number they type can never make a pass on its own: a box that fits only at their smaller figure is MARGINAL until they have the maker's dimension.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "Angle pull. West wall, two 3 inch, north to south. North wall, two 3 inch, west to east. West 1 goes to north 1, west 2 to north 2. Checking a 24 by 24. Right?"
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself. Never put a fact in a note: the calculator refuses notes, and a fact with no input is a fact it does not count.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate pull-box --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools pull-box` includes a sample input in `example`.
5. Give the answer first, in one line: "Code says 21 by 21. Your 24 by 24 works with those pairs. Set the west pipes 15-1/8 and 20-1/8 down from the north wall."
6. Show the picture (`sheet.svg` in the new result folder). It is to scale in plan. It draws conductor paths only when the pairs are known, and it lists every FAIL and MARGINAL. A side they did not give is drawn dashed.
7. Walk the worksheet only as far as they want. Each step has the rule and their numbers in it.
8. Say every check and every warning the calculator returned. Do not drop one. A MARGINAL leads with the one question that settles it: the pairs, the splices, the missing side, or the fitting maker's dimension. Ask it.
9. Say the "not checked" line out loud: depth and cover room, the real fittings, the removable-cover exception with the bending-space table, listed boxes smaller than the rule, and local amendments. On a City of Chicago job, pass `"jurisdiction": "chicago"`: Chicago adopts the pull box rule without change, and the answer says so.
10. Offer the next move: "Want to see it with the pairs? Want it with the 2 inch added? Want it as a U pull?" Rerunning costs a second.

## If they want to know why

Explain it the way a journeyman explains it to a first-year. Big wire can't be bent tight. On a straight pull the box has to be long enough to get the wire in and out without kinking it, so it's 8 times the biggest pipe. On a turn, or where the wire is spliced, it needs room to swing around, so the distance to the far wall is 6 times the biggest pipe plus the other pipes in that row. And the two ends of the same conductor can't come in right next to each other, or the wire has to fold back on itself; they have to be 6 times the pipe size apart. Which pipe goes to which matters: two U pairs side by side need a lot more wall than the same pipes nested. The code numbers are the floor. Real locknuts and bushings take room too.

Then show them the code: open `src/ohmni_calc/calc_pull_box.py`. Their numbers go in at the top.

## What it will not do

- It will not do the math in its head. If the calculator can't run, it says so and stops.
- It will not guess pipe sizes, which wall they're on, their order, or which pipes pair. Without the pairs it works every pairing.
- It will not check depth, cover room, a second row's locknuts, or the bending space at the terminals of gear.
- It will not apply the removable-cover exception (believed 314.28(A)(2) with Table 312.6(A)) or size a listed box smaller than the rule (believed 314.28(A)(3)). Those take the maker's paper.
- It will not size a box for wire smaller than 4 AWG. That is `box-fill`.
- It will not say the box passes inspection. It says the distances and the box.

## Tables it uses

Rigid conduit outside diameters for the knockout layout, and the pull box multipliers (8 and 6) kept as a rule table, from `src/ohmni_calc/tables.py` and the calculator. The 1-1/2 inch clear space is the pack's own figure, not a code value. The math reads the multipliers from the table, so a corrected table corrects every answer. If the worksheet prints "TABLE VALUES NOT YET CHECKED," name those tables out loud: they are not checked against a printed code. Chicago's amendments are not applied.
