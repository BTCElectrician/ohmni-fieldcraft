---
name: ohmni-grounding
description: Work out with an electrician the equipment grounding conductor for a circuit by breaker or fuse rating, including a full-size ground in every parallel raceway and a proportionally bigger ground when the phase wires were upsized, or the supply-side bonding jumper from a transformer to its first disconnect, by running the Ohmni grounding calculator and showing the worksheet and a picture of the pipes in section. Use when they ask what size ground wire, the ground in parallel feeders, what happens to the ground when they upsize for voltage drop, or what size bond goes with a transformer secondary.
---

# Grounding

## What it answers

The equipment ground wire for a breaker or fuse rating. With parallel sets in separate pipes, a full-size ground in every pipe. When the phase wires were upsized, or sets were added, say for voltage drop, the ground goes up by the same ratio of total circular mils, rounded up to the next standard size.

It also sizes the supply-side bonding jumper on a transformer secondary, the bond wire from the transformer to its first disconnect. That one is sized from the secondary wire, not the breaker, and it comes out bigger than the ground by breaker size. 350 kcmil copper secondary gets a #2 copper bond, where the ground for its 300 amp breaker would be #4.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what they're running. Take it the way they say it: "400 amp feeder, two sets, copper."
2. Ask only for what's missing, one or two things at a time:
   - Is it a ground by breaker size, or the bond on a transformer secondary between the transformer and its first disconnect? For the bond, set `bonding_for` to "transformer secondary" and skip the breaker.
   - Ground: what size breaker or fuse protects it, in amps?
   - Copper or aluminum for the ground or bond wire? "copper" and "aluminum" spelled out are fine.
   - One pipe, or parallel sets in more than one pipe? How many pipes (`raceways`)? Left off, it's one pipe, and the worksheet says so.
   - What size are the phase wires they're pulling (`installed_phase_size`), and how many parallel sets (`installed_sets`)? Always ask. The ground never has to be bigger than the phase wires, so on a motor circuit with #10 phases on a 70 amp breaker, a #10 ground is enough. Without the phase size, a ground smaller than the table comes back MARGINAL asking it.
   - Ask every time (`phases_upsized`, yes or no): "Are the phase wires bigger than the smallest size that would carry the load, for voltage drop or any reason other than heat or bundling?" The smallest size is the size after the corrections for heat and bundling: if 50 C ambient and six current-carrying wires made #4 the smallest that works, #4 is the minimum and pulling #4 is not an upsize. Do not pass the size before derating as the minimum; that makes the ground too big for no reason. Left unanswered, the ground check is MARGINAL and the answer leads with this question.
   - If yes: what size and how many sets would carry the load after heat and bundling (`original_phase_size`, `original_sets`), and what size and how many are they pulling (`installed_phase_size`, `installed_sets`)? All four are needed. The ground goes up by the ratio of total circular mils. Two sets to three sets of the same wire is half again the area, so the ground goes up by 1.5. The minimum is their number and nothing can check it: a bigger minimum makes a smaller ground, so make sure it is the real smallest size. Sets have to split evenly into the raceways: one set can't be split between two pipes, and 3 sets in 2 pipes is refused. Ask them how the sets are really run.
   - If they have the ground already, its size (`ground_size`).
   - Bond on a transformer secondary: what size is the secondary wire (`secondary_conductor_size`), how many parallel sets (`secondary_sets`), copper or aluminum (`secondary_material`), and copper or aluminum for the bond (`material`)? With more than one set, how many raceways are they in? All sets in one raceway, the bond is sized from their total area. Sets in separate raceways, each raceway gets its own bond, sized from the wire in that raceway. The worksheet says which. If the bond and the secondary wires are different metals, the calculator reads the table row as it prints and warns that the 2017 note on mixed metals may ask for a bond of equal ampacity. Say that warning, and have them check their book.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "400 amp breaker, copper, two sets in two pipes, phases bumped from 3/0 to 250 for voltage drop. Right?" Or: "Bond for a 350 kcmil copper secondary, one set, copper bond. Right?"
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate grounding --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools grounding` includes a sample input in `example`. For the bond: `{"bonding_for": "transformer secondary", "secondary_conductor_size": "350", "secondary_sets": 1, "secondary_material": "cu", "material": "cu"}`.
5. Give the answer first, in one line: "Number 1 copper, one in each pipe. Two grounds." If a check came back MARGINAL, say its question before anything else and rerun with their answer. When the phases were upsized, say the "upsize rule" line: the minimum is taken after heat and bundling.
6. Show the picture (`sheet.svg` in the new result folder). Each pipe in section with its ground, and every FAIL or MARGINAL from the worksheet.
7. Walk the worksheet only as far as they want.
8. **Say where the tables come from.** The worksheet names each table it used. The grounding tables are NEC tables checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017), and the worksheet gives the date. If it prints "TABLE VALUES NOT YET CHECKED," name those tables plainly: they are not checked against a printed code, and they should check the size in their own book. Never call a value checked that the worksheet does not list as checked.
9. Say every warning the calculator returned. Always say this one: the grounding electrode conductor is a different wire and a different table, and this does not size it. On a City of Chicago job, pass `"jurisdiction": "chicago"`: the equipment ground table is unchanged there, and the warning adds that Chicago revises the electrode conductor table and wants that conductor in metal conduit.
10. Offer the next move: "Want it in aluminum? Want three sets instead of two?"

## If they want to know why

Explain it the way a journeyman explains it to a first-year. The ground wire's job is to carry fault current back fast enough to trip the breaker. So it's sized by the breaker, not by the load. In parallel pipes, a fault in one pipe only has that pipe's ground to come home on, so every pipe gets a full one. And when you upsize the phases for voltage drop, the run got long enough to matter. The ground is just as long, so it has to grow by the same proportion or the breaker trips slow.

Then show them the code: open `src/ohmni_calc/calc_grounding.py`.

## What it will not do

- It will not do the math in its head.
- It will not guess the breaker size or the material.
- It will not take a size that heat or bundling required as an upsize, and it cannot check the minimum size they give.
- It does not size the grounding electrode conductor, the main bonding jumper, or the system bonding jumper.
- It will not size a transformer secondary bond from the breaker. That bond comes off the secondary wire.
- Past the last row of the bond table, it will not convert a copper phase to an aluminum bond. Run a copper bond or ask the engineer.
- It will not say the installation passes inspection.

## Tables it uses

The equipment grounding conductor table (believed to match Table 250.122), copper and aluminum, in `src/ohmni_calc/tables.py`, and the supply-side bonding jumper table (believed to match 250.30(A)(2) and Table 250.102(C)(1)), added by the calculator. Circular mils come from the wire gauge formula. Both were checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017); the worksheet gives the date. Chicago keeps the equipment ground table; its electrode conductor change comes as the warning in step 9.
