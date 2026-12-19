---
name: ohmni-box-fill
description: Work out with an electrician whether a box is big enough for the wires, grounds, clamps, studs, and devices in it, by running the Ohmni box-fill calculator and showing the worksheet and a to-scale bar of cubic inches. Use when they ask about box fill, "how many wires can I put in this box," whether a 4 square is deep enough, or what box to order.
---

# Box fill

## What it answers

Is this box big enough for what is going in it, counted the way the box fill rule counts. How much room is left. For box selection, it can show the smallest box in the table that holds it.

When the electrician asks only about the fill or spare room in a box already in place, send `"existing_box_only": true`. Give the used and remaining cubic inches, or the amount over. This scope skips replacement suggestions and extra wire counts. Box volume alone cannot establish whether the box material, cable or fittings are permitted for the installation.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what box and what's in it. Take it the way they say it: "4 square inch and a half, six 12s, two grounds, a duplex."
2. Ask only for what's missing, one or two things at a time. Check whether the box has a terminal block assembly. If it does, stop before giving a fill verdict and refer to the applicable code (2023 NEC 314.16(B)(6)).
   - What box, and how deep in inches (`box`)? Or the cubic inches stamped in it (`box_volume_cuin`), up to 2,000. "4 square inch and a half", "4 sq x 1-1/2" and "4 SQ BY 1-1/2" all read. Over 100 cubic inches it warns that a box that size holding number 4 and larger is sized as a pull box. If they give both and the table volume for that box does not match their number, the calculator stops and you ask which is right. Put only the box in `box`, never a ring or extension.
   - Is there a divider in it? A divided box is refused: each side is its own box, with its own volume and its own wires. Run each side by itself.
   - A mud ring or extension ring with its cubic inches marked on it? Give that in `extra_volume_cuin`. An extension ring or a second box that is not marked: what size is it? Give it by name in `extension`, like "4 sq x 1-1/2". A standard size takes its volume from the box table. Not marked and not a standard size, it counts 0 and the answer says so.
   - Every insulated wire that lands or splices in the box, size and count. Number 18 through number 6, said their way: "#18", "12 AWG", and "14" all read. A wire passing through without a splice is listed here once.
   - Does any wire pass through uncut and leave a loop of 12 inches or more? How many, and what size? Always ask; give them in `long_loops` (0 for none). Those wires are still listed in conductors, and each counts once more. Left off, the calculator stops and asks.
   - Any number 16 or 18 fixture wires? Ask how many come in from a domed fixture canopy and end in this box, and whether the fixture's ground comes with them. Split the rows and give `from_fixture_canopy` yes or no on each, the ground row too. From a canopy, up to four fixture wires and the ground are left out. Not said, it works every number of them from the canopy. The exception covers four fixture wires in all: more than four from the canopy and none are let off. When the answer turns on it, it comes back MARGINAL asking how many. A ground whose origin is not said is asked about only where a fixture is plausible (fixture-size wires, a fixture stud, or a hickey) and the box fails by that ground alone.
   - How many grounds, and the biggest one? Always ask. Left off, the calculator stops and asks. Every row on every list needs its count: a row with no count is asked, never taken as one. Zero is a real answer when the pipe is the ground: give 0 and the worksheet says so. A row with a count of 0 runs and adds nothing. Counts are whole numbers.
   - An isolated ground receptacle with its own second set of grounds? How many, and the biggest? Always ask; 0 is an answer, left off is not.
   - Cable clamps inside the box? Fixture studs? Hickeys? Always ask all three; 0 is an answer, left off is not. A fixture stud in an octagon box is the one people forget. Count each kind separately.
   - How many devices, and the biggest wire landing on each? Always ask; 0 is an answer, left off is not. Each device row needs its count. For a range or dryer receptacle or any device wider than one gang, ask how many gangs it fills and give `gangs`. Each gang counts twice. A device whose name says it is wide, range, dryer, or two-gang is refused until you give its gangs.
   - What code edition is the job under? Give `nec_edition`: 2017, 2020, 2023, or 2026 (in the City of Chicago, skip this: see below). The ground count changed in 2020: every ground that enters, isolated ones included, counts as one group, one allowance for up to four and a quarter more for each past four. Under 2017 the isolated set counts on its own. Not known, leave it off: both are worked, and if they give different answers it comes back MARGINAL asking which.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "4 square by 1-1/2, six number 12, no long loops, two 12 grounds, no isolated grounds, one duplex on 12s, no clamps. Right?" A missed device is four and a half cubic inches.
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate box-fill --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools box-fill` includes a sample input in `example`.
5. Give the answer first, in one line: "20 and a quarter of 21 cubic inches. It fits, barely." On a MARGINAL, lead with the question it asks; their answer clears it on the rerun. On a code HOLD, say the numbers are provisional and explain what evidence is missing.
6. Show the picture (`sheet.svg` in the new result folder). The bar is the box; each colored piece is something the rule counts.
7. Walk the worksheet only as far as they want. Each step has the rule and their numbers in it.
8. Say every warning the calculator returned. Do not drop one.
9. When the electrician asks to compare options, offer the next move: "Want it in a 2-1/8 deep? Want to add a ring? Want to see it with a second device?" Rerunning costs a second.

The smallest box it suggests has to take their devices: a single-gang device box takes one, a 4 inch or 4-11/16 square with a two-gang ring takes two, an octagon takes none. Three or more gangs of devices get no suggestion, because gang boxes are not in the table. Say that, and ask for the cubic inches stamped in the gang box.

## In the City of Chicago

When the job is in the city, pass `"jurisdiction": "chicago"`. Chicago adopts the 2017 NEC (14E-1-010) and leaves box fill, 314.16, as it is, so do not ask the code edition: the 2017 ground count is used and a step says so. An edition other than 2017 given with Chicago is refused as a conflict; ask which is right. Nothing else changes. A DuPage County town is keyed separately (below), and suburbs in other counties are not keyed.

## In a DuPage County town

Ask which town the job is in, and pass it as `jurisdiction`: "naperville", "lisle", "unincorporated dupage", any case, with or without "village of". A name the pack does not know is refused with the list. The town's amendments do not change the arithmetic. The town's keyed rules are checked against the conductor sizes in the box: a method the town does not allow fails "Wiring method in <Town>", aluminum where the town wants copper fails "Aluminum in <Town>", and a wire under the town's smallest size fails "Wire size in <Town>" (Lisle, Glen Ellyn, Westmont and Villa Park want #12 on nonresidential work; give `occupancy` as residential or nonresidential, or it is MARGINAL with that question). A rule nobody has read, or one where the town's own code conflicts (Clarendon Hills' amendments, Carol Stream's PVC row, Lisle SE, Bensenville MC in a dwelling), comes back MARGINAL on "Local code in <Town>" with the question to ask the building department; read it to them. The arithmetic runs the 2017 tables for a town on 2017 (Glen Ellyn, Itasca, Naperville before April 1, 2026) and the 2023 tables otherwise; for a town on another edition (2020), or one whose edition is not settled for the job, every item is worked on both the 2017 and the 2023 tables, and where they differ the stricter result is shown and the difference is named on a MARGINAL check, "NEC 2017 and 2023 differ on this job". For unincorporated DuPage, give `permit_date` (the code moves to the 2023 NEC on January 1, 2027).

## If they want to know why

Explain it the way a journeyman explains it to a first-year. The rule doesn't measure wire. It gives every item a fixed number of cubic inches by wire size. Each wire that lands in the box gets one. A wire looped through uncut with 12 inches or more of slack gets two. The grounds all share one, at the biggest ground. Under 2017 a second set of grounds for isolated ground receptacles gets its own, at its biggest; from the 2020 code on, all the grounds are one group and every one past four adds a quarter more. Up to four little fixture wires and the fixture's ground that come down from a domed canopy and end in the box get none. Clamps get one, at the biggest wire in the box, the wires on the devices included. Fixture studs get one for the lot, and hickeys get one for the lot, at the biggest wire. A device gets two for each gang it fills, because a device takes up the room of two wires and the wires fold behind it. A range receptacle that fills two gangs gets four. Add them up, and the box has to hold that many cubic inches. The box's own number is in the table or stamped inside it.

Then show them the code: open `src/ohmni_calc/calc_box_fill.py`. It is short. Their numbers go in at the top.

## What it will not do

- It will not do the math in its head. If the calculator can't run, it says so and stops.
- It will not guess a box, a wire count, or the biggest wire on a device they didn't give.
- It will not charge a fixture stud or a hickey per piece. Each kind present counts once.
- It will not guess the code edition past the job. Not said, it uses the edition the job's town enforces, or the pack's 2023 default when no town is given, and the worksheet says which edition and why. Ask the town; ask the edition when the job is under a code other than its town's.
- It will not run a divided box as one space. Run each side.
- It will not count wire 4 AWG and larger. That is a pull box. Run `pull-box`.
- It will not say the box passes inspection. It says the count and the volume.

## Tables it uses

The cubic inch allowance per wire size and, when used to check the existing box or an extension or to suggest a replacement, the standard metal box volumes from `src/ohmni_calc/tables.py`. Replacement suggestions also reference the device yoke catalog. If the worksheet prints "What to confirm on this job," explain which assumptions or references still need job evidence.
