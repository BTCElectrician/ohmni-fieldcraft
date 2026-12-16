---
name: ohmni-trapeze-weight
description: Work out with an electrician what one tier of pipe on a trapeze weighs, what the worst hanger carries, and what each rod carries, by running the Ohmni trapeze-weight calculator and showing the worksheet and a section of the rack with the load on each rod. Use when they ask about trapeze or strut rack weight, rod size, hanger spacing, the load to take to an anchor table, or "will half inch rod hold this rack."
---

# Trapeze weight

When the worksheet gives separate worst cases for the two rods, treat them as independent upper bounds. Do not add them as simultaneous reactions.

## What it answers

The load on each rod. That is the number for the rod and its anchor: they take it to the anchor maker's table. For the strut they get each pipe's load and where it sits, and the strut maker's beam table is read for that pattern: a load at the middle of the strut bends it twice as hard as the same load spread along it. On the way there: what each pipe weighs per foot with its wire, couplings, and straps, and what the worst hanger on the run carries. Each rod is compared with the threaded rod table, and the hanger spacing with the code's support spacing for each pipe.

Every weight has a heavy end and a light end. Weight that loads a rod is taken heavy, and weight that holds a rod down is taken light. A rod is clean only at the heavy end, a FAIL is a failure even at the light end, and between them it is MARGINAL and says what settles it.

It checks the rod and nothing else. The rod table carries a big margin, so the rod is rarely what gives out. The anchor, the strut span, and the deck usually go first, and none of them is checked here. Say that every time.

The calculator is built to `contracts/trapeze-weight.md`. That page is the whole list of what it takes.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what's on the tier, left to right. Take it the way they say it: "two 4 inch EMT with four 500s and a #2, a 2 inch with four 1/0 and a #6, and a 1 inch with six 10s."
2. Ask only for what's missing, one or two things at a time:
   - Each pipe: EMT, rigid, IMC, or PVC, and the trade size in inches, 1/2 through 4. For PVC, always ask: schedule 40 or schedule 80? Never write PVC without the schedule; it is refused. PVC is weighed as PVC. IMC is weighed as rigid where it loads a rod and as EMT where it holds one down. The worksheet says so.
   - The wire in each pipe, row by row: how many, what size, copper or aluminum. Size, count, and material go on every row. Every pipe needs its wire list. An empty pipe is an empty list, `"conductors": []`, and the worksheet says it was weighed empty.
   - Insulation: THHN, THWN-2, XHHW-2, or bare. RHW-2, USE-2, THW, and other jackets are refused: there is no weight for them. The electrician can say it once at the top (`insulation`) and on any row that's different: "all THHN, bare ground" is THHN at the top and `bare` on the ground row. If they didn't say, leave it off. Never write "none". It uses the heavier of THHN and XHHW-2 and says so.
   - The longest gap between hangers anywhere on the run, in feet (`hanger_spacing_ft`). The longest one, not the usual one. Down to 0.25 ft (3 in) runs. It is checked against the code's support spacing for each pipe: EMT, rigid, and IMC 10 ft, PVC 3 to 7 ft by size. Rigid or IMC over 10 ft is MARGINAL until they confirm a straight run with threaded couplings.
   - One rod or two on each hanger (`rods_per_hanger`)? What size rod: 1/4, 3/8, 1/2, 5/8, or 3/4 inch (`rod_size`)? One rod carries one pipe here. If each pipe hangs from its own rod, run them one at a time. If several pipes share one rod, this calculator does not cover it.
   - For two rods: rods center to center, in inches (`rod_spacing_in`).
   - For two rods, where the pipes sit: "Hook your tape on the left rod and read me the distance to the middle of each pipe, in inches." That goes in `position_in` on every pipe. Read each one back to them in inches: "4 inches, 9 and a half, 14, 18. Right?" A position they gave in feet and you wrote as a bare number runs wrong with one pipe, and nothing catches it. Don't add up diameters and gaps for them. If they don't have the numbers, ask before you run without them: "Is every pipe between the two rods, or does any pipe hang outside a rod on the strut's tail? If any is outside, I need each pipe's position." If every pipe is between the rods, leave positions off every pipe. Then the calculator packs the pipes against one rod, heaviest per inch first, and gives each rod "up to" that figure. It also packs them against the other rod to see the least a rod can carry; under 10 percent there is MARGINAL until they give positions. Tell them positions give the real split. Positions on some pipes and not others is refused.
   - If a pipe sits past a rod, ask which pipes end here and how far apart the supports are on each pipe at this hanger. For confirmed equal spans, give that raceway's `equal_span_ft` in feet along with its position. Leave it out for unequal or unknown spans. The longest gap still sets the heavy load. The local span sets how much weight that pipe can contribute to balancing the rack.
   - For two rods: single strut or back to back (`strut`)? If they don't say, back to back is weighed for the rod loads, the heavier one, and the single strut, the lighter one, is used to check for a rod lifting or carrying under 10 percent. If a rod lifts with one strut and holds with the other, it is MARGINAL: ask them which strut is on the rack and run it again. The strut's length comes from the rods and the pipes. The electrician doesn't give it.
   - Does anything else hang on these rods: another trade's pipe, a pull box, cable tray, a second tier? There is no input for it. If there is, tell them it is not counted and the rod loads are low by that much.
   - Feet and inches can go in as they say them on the `_ft` and `_in` inputs: "8 ft", "1 ft 6", "4'-6\"". Do not convert them yourself.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "Four pipes, left to right, at 4, 9 and a half, 14, and 18 inches off the left rod, copper THHN, 8 foot longest spacing, half inch rod, two rods 24 inches apart, single strut. Right?"
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself. Put nothing in a note or comment. The calculator refuses notes, comments, and keys that start with an underscore.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate trapeze-weight --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools trapeze-weight` includes a sample input in `example`.
5. Give the load on each rod first, then the rod table line, in the same breath: "Left rod 187 pounds, right rod 95. Those are your numbers for the rod and its anchor. The rod table lists 1,130 for half inch rod, so the rod is within it. The anchor, the strut span, and the deck are not checked." Then the strut: read them each pipe's load and where it sits, and tell them to read the strut maker's beam table for that pattern, because a load at the middle bends the strut twice as hard as the same load spread out. If a check failed, lead with the failure. If a rod is MARGINAL because it carries under 10 percent, say it carries almost nothing and can lift, and tell them what clears it: move the heavy pipe toward the middle, or bring the rods in toward it. If a rod is MARGINAL because it lifts only when a pipe holding it down ends at this hanger, say that in their words: "That rod holds only if the pipes on the other side run through this hanger. A pipe that ends here weighs far less on it." Then what clears it: move the outboard pipe in, or add a third rod (or back to back strut, when the worksheet says so). If a rod is MARGINAL because it is over the table only at the heavy end of the weights, say what tips it (the couplings and straps, or PVC, whose weight varies by maker), and the makers' weights settle it. If a rod is over the table only when an outboard pipe ends at this hanger, say it holds only if that pipe runs through, and a larger rod clears it, or moving the heavy pipes toward the middle and running it again. Do not tell them to move the outboard pipe in there: that puts more load on this rod. If a support spacing is MARGINAL for rigid or IMC, ask whether the run is straight with threaded couplings. With no positions, say "each rod up to" the figure, that it is worked with every pipe between the rods, and that a MARGINAL there clears when they give each pipe's position.
   - If the rod depends on a balancing pipe, give the equal-span result and the risk without that weight together. A short span or a pipe ending here can change the outcome. Report which case governs. Keep an unequal arrangement open for a support-specific review.
6. Show the picture (`sheet.svg` in the new result folder). Read them the line across the top of it.
7. Walk the worksheet only as far as they want. The hardware allowance, the 1.25 for the worst hanger, the strut, and the lever split are each their own step.
8. Say every warning the calculator returned. Do not drop one. Never let the rod number stand alone.
9. Offer the next move: "Want it at 10 foot spacing? The heavy pipes moved toward the middle? 3/8 rod?" Rerunning costs a second.

## In the City of Chicago

If the job is in the City of Chicago, put `"jurisdiction": "chicago"` in the inputs. A DuPage County town is keyed separately (below), and suburbs in other counties are not keyed. In Chicago the weights, the rod table, and the support spacing are unchanged. PVC is limited there: underground, in cinder fill, where corrosive, in wet locations, and to support conduit bodies (352.10 as amended). A PVC rack gets those limits as a line in the answer and a warning; read them to them and ask whether this run is one of those uses. The verdict does not change.

## In a DuPage County town

Ask which town the job is in, and pass it as `jurisdiction`: "naperville", "lisle", "unincorporated dupage", any case, with or without "village of". A name the pack does not know is refused with the list. The town's amendments do not change the arithmetic. The town's keyed rules are checked against each raceway and its wire's material and size: a method the town does not allow fails "Wiring method in <Town>", aluminum where the town wants copper fails "Aluminum in <Town>", and a limited raceway gets its limits as an answer line; the weights do not change. A rule nobody has read, or one where the town's own code conflicts (Clarendon Hills' amendments, Carol Stream's PVC row, Lisle SE, Bensenville MC in a dwelling), comes back MARGINAL on "Local code in <Town>" with the question to ask the building department; read it to them. The arithmetic runs the 2017 tables for a town on 2017 (Glen Ellyn, Itasca, Naperville before April 1, 2026) and the 2023 tables otherwise; for a town on another edition (2020), or one whose edition is not settled for the job, every item is worked on both the 2017 and the 2023 tables, and where they differ the stricter result is shown and the difference is named on a MARGINAL check, "NEC 2017 and 2023 differ on this job". For unincorporated DuPage, give `permit_date` (the code moves to the 2023 NEC on January 1, 2027).

## If they want to know why

Explain it the way a journeyman explains it to a first-year. Each hanger holds the pipe halfway to the next hanger on each side. But pipe runs on over the hangers like a beam, and the hanger next to the end of a run picks up more than its share, up to a quarter more. So the worst hanger gets one spacing times 1.25. Couplings, straps, and hardware add a little to the pipe. The calculator puts 5 percent on it. Wire is heavy. Four 500s weigh more than the 4 inch EMT they're in. The strut is a lever: a heavy pipe near one rod puts most of its weight on that rod, and a pipe out past a rod can lift the other one. Then the chain: rod, nut, strut, anchor, deck. The rod is usually the strongest link. The anchor in old concrete or a thin deck is usually the weakest. And the day you pull wire, the rope pulls on the rack too.

Then show them the code: open `src/ohmni_calc/calc_trapeze_weight.py`. Their rack goes in at the top.

## What it will not do

- It will not do the math in its head. If the calculator can't run, it says so and stops.
- It will not guess a pipe, a wire size, a count, a material, a spacing, a rod size, or how many rods.
- It will not take a pipe weight, an outside diameter, a strut length, or "spread even". Those inputs are gone.
- It will not take PVC without its schedule.
- It will not take hangers closer than 0.25 ft. The pipe is resting on its supports there, not spanning between them.
- It will not take a pipe over 4 inch, or a type the pack doesn't have, like flex.
- It will not take wire that adds up to over 60 percent of the pipe. No pipe holds that, so the size or the wire is wrong. Over the fill limit and up to 60 percent, it warns and points to conduit-fill.
- It will not take "None" or "uninsulated" for insulation. Bare is bare. Unknown is left off. When it is left off, a fill warning says which insulation the wire was sized as and why.
- It will not weigh RHW-2, USE-2, THW, or any jacket other than THHN, THWN-2, XHHW-2, or bare. It has no weight for them.
- It will not take a note, a comment, or an underscore key. If it changes the answer, there has to be an input for it.
- It will not put more than one pipe on a single rod, or take a rod spacing, a strut, or a position on one.
- It will not take positions on some pipes and not others.
- It will not take a pipe sitting on a rod, two pipes that overlap, or pipes wider than the space between the rods when no positions are given. With no positions it does not cover a pipe hung outside a rod. It does not do a second tier.
- It will not show the rod as within the table while any check failed. A rod that lifts even with the holding pipes at their heavy end, with either strut, fails, and it says the rack rocks and to move the pipes or the rods. A rod that lifts only at the light end of the holding weights, or only if a holding pipe ends at this hanger, is MARGINAL. A rod under 10 percent of the hanger is MARGINAL. A rod over the table only at the heavy end of the weights is MARGINAL. With no positions, the bound over the rod table is MARGINAL and half the hanger at the light end over it is a FAIL.
- It will not count anything else hung on the rods, the rod's own weight, or a strut longer than the pipes need.
- It will not check the anchor, the deck, the strut span, seismic bracing, or the load during a pull. It says so on every run and on the picture. It does check the hanger spacing against the code's support spacing for each pipe.
- It will not say the rack is safe. It says the load on each rod and what the rod table lists.

## Tables it uses

Empty conduit weight, conduit outside and inside diameters, the fill limit, threaded rod safe working load, strut weight, PVC weight, coupling and strap weights, and the code's support spacing, from `src/ohmni_calc/tables.py` and the calculator. Three factors are keyed tables too, so they print with their status: the 1.05 hardware allowance (the light end, this pack's own figure, from no book), the 1.25 worst-hanger factor, the 0.929 least share for a pipe that runs through this hanger, and the 0.375 for a pipe that ends at this hanger (beam rules). Wire weight is computed: the metal plus the insulation's own volume times its density, from the THHN, XHHW-2, or bare diameter. If the worksheet prints "TABLE VALUES NOT YET CHECKED," name those tables out loud: they are not checked against a printed code. Chicago's amendments are not applied.
