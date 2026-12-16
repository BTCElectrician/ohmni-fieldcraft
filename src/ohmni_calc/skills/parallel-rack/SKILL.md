---
name: ohmni-parallel-rack
description: Work out with an electrician the bend mark for every pipe in a rack of parallel conduits so the bends nest, by running the Ohmni parallel-rack calculator and showing the worksheet and a to-scale plan of the rack. Use when they ask about parallel offsets, rack bending, how much to move each mark, nesting bends, or concentric 90s.
---

# Parallel rack

## What it answers

The mark for every pipe in the rack, to the sixteenth, so the bends nest and the rack stays on its spacing through the bend. How far each mark moves from the pipe before it. The second marks if it's an offset. The radii and developed lengths if they bend them concentric. Whether the pipes clear each other on the marks as the tape reads them, and whether the bends can be made at the minimum radius for the size.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what the rack is doing. Take it the way they say it: "six half inch pipes on two inch centers, kicking over at 30, first mark at 20."
2. Ask only for what's missing, one or two things at a time:
   - How many pipes.
   - Center to center spacing, in inches.
   - The bend angle, in degrees. "30", "30 degrees", "22-1/2 deg" all read.
   - Measure `first_mark` on the inside pipe from the squared ends. For an offset, this is the **near** mark, mark 2 from `offset-bend`. Transfer its full numeric value from `parallel_rack_first_mark_in`. The bend made first is the far one.
   - If it's an offset, how deep, in inches, so they get the second marks too.
   - Pipe size and EMT, rigid, or IMC, so it can check the pipes clear and the bends fit. Give both or neither. A size it can't read is refused. With no size the marks still come, but the answer says the clearance was not checked, and you tell them that.
   - Is it coated pipe (PVC-coated, Ocal, Plasti-Bond, Robroy)? Say it in the pipe kind, like "PVC-coated rigid". A brand name alone is refused until they say what is under the coating.
   - For coated pipe or IMC: "What's the outside diameter off the maker's sheet, in inches?" That goes in `pipe_od_in`. Without it, a tight rack comes back MARGINAL, because coated pipe is fatter than bare and IMC is a little under rigid by an amount only the sheet gives. A roomy rack still clears.
   - Every pipe in the rack is taken as the same size and kind. If their rack mixes sizes, tell them this calculator does not handle that rack.
   - For concentric bends, the radius of the inside pipe, in inches.
   - For an offset or concentric bends on metal pipe: "What centerline radius is on your bender's shoe, or on its chart?" That goes in `shoe_radius_in`. Without it, an offset that fits at the code minimum but not at a shoe 1.5 times bigger comes back MARGINAL asking for it. A shoe under the code minimum is refused as a misreading. Never ask it for PVC: PVC is bent with heat, and the heat-bend minimum governs.
   - Inches can go in as they say them: "1-1/2", "1 ft 8", "20-3/8". Do not convert them yourself.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "Six pipes, 2 inches on center, 30 degrees, first mark 20 on the inside pipe. Right?" Which pipe is the inside one matters. Make them say it.
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate parallel-rack --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools parallel-rack` includes a sample input in `example`.
5. Give the answer first, in one line: "Each pipe moves 9/16. Marks are 20, 20-9/16, 21-1/16, 21-5/8, 22-1/8, 22-11/16."
6. Show the picture (`sheet.svg` in the new result folder). It is the rack in plan, to scale, with each pipe's mark at its bend and the full list on the right.
7. Walk the worksheet only as far as they want. Each pipe has its own line with their numbers in it.
8. Say every warning the calculator returned. Do not drop one. The rounding warning is the one that saves the rack.
   - A MARGINAL leads with what clears it: the diameter off the sheet, a wider spacing it names, the pipe size, or the bender to use. Say that first.
   - The clearance is judged on the marks as rounded to the sixteenth. A rack that only clears on the exact figures comes back MARGINAL with the spacing that clears. Rerun at that spacing for new marks.
   - A concentric radius under the one shot minimum for the size fails. One between the one shot minimum and the segment bend minimum is MARGINAL: only a one shot or full shoe of that radius makes it.
   - An offset shallower than two bends take at the code minimum radius fails, and it names a shallower angle that works on any shoe when one does. With their shoe radius, their shoe decides. On PVC every radius test uses the heat-bend (other bends) minimum.
9. Offer the next move: "Want the second marks for the offset? Want it at 45? Want concentric radii instead?" Rerunning costs a second.

## If they want to know why

Explain it the way a journeyman explains it to a first-year. When a rack turns, the pipes on the outside of the turn have farther to go before they bend. If every pipe bent on the same mark, the outside pipes would turn too soon and the spacing would pinch. The corners of a nested rack all fall on one line that cuts across the rack at half the bend angle. Each pipe out from the inside moves its mark along by the spacing times the tangent of half the angle. At 30 degrees that's a little over a quarter of the spacing. At 90 it's the whole spacing.

Do not round that move and step it off with the tape. A small rounding on every pipe adds up by the last one. Measure every mark from the pipe ends, from the list.

Concentric bends are the other way to do it. Every pipe starts its bend on the same line square across the rack, and each radius grows by the spacing. That needs a bender that can set each radius.

Then show them the code: open `src/ohmni_calc/calc_parallel_rack.py`. Their numbers go in at the top.

## What it will not do

- It will not do the math in its head. If the calculator can't run, it says so and stops.
- It will not guess the spacing, the angle, or the first mark.
- For an offset, first check the inside pipe in `offset-bend`. Resolve any fit issues. Copy `parallel_rack_first_mark_in` into `first_mark` without rounding, keeping the same depth and angle. The tape fraction is for layout only. Check that both inside-pipe readings match before laying out the rack. The rack checks spacing and has no obstruction location to catch a shifted pair.
- It does not check couplings, straps, or strut against the spacing. It checks the pipe only, and warns when it's tight.
- It does not handle a rack of mixed sizes or kinds. Every pipe is taken as the one size and kind given.
- It does not check the field tolerance on a bend. Without their shoe radius, the offset room is judged between the code minimum and 1.5 times it.
- It will not check clearance on a pipe size it can't read, or call the rack clear when no size was given.
- It will not say the work passes inspection.

## In the City of Chicago

When the job is in the city, pass `"jurisdiction": "chicago"`. A DuPage County town is keyed separately (below), and suburbs in other counties are not keyed. For this calculator only PVC changes: Chicago limits PVC to underground, cinder fill, corrosive and wet locations, and supporting conduit bodies (352.10 as amended). A PVC rack gets that limit as a warning and an answer line, and the marks and verdict stay the same. Ask where the rack runs if it is PVC. Metal pipe and the bend radius table are unchanged.

## In a DuPage County town

Ask which town the job is in, and pass it as `jurisdiction`: "naperville", "lisle", "unincorporated dupage", any case, with or without "village of". A name the pack does not know is refused with the list. The town's amendments do not change the arithmetic. The town's keyed rules are checked against the pipe: a method the town does not allow fails "Wiring method in <Town>", aluminum where the town wants copper fails "Aluminum in <Town>", and a limited pipe gets its limits as an answer line; the marks do not change. A rule nobody has read, or one where the town's own code conflicts (Clarendon Hills' amendments, Carol Stream's PVC row, Lisle SE, Bensenville MC in a dwelling), comes back MARGINAL on "Local code in <Town>" with the question to ask the building department; read it to them. The arithmetic runs the 2017 tables for a town on 2017 (Glen Ellyn, Itasca, Naperville before April 1, 2026) and the 2023 tables otherwise; for a town on another edition (2020), or one whose edition is not settled for the job, every item is worked on both the 2017 and the 2023 tables, and where they differ the stricter result is shown and the difference is named on a MARGINAL check, "NEC 2017 and 2023 differ on this job". For unincorporated DuPage, give `permit_date` (the code moves to the 2023 NEC on January 1, 2027).

## Tables it uses

`conduit_od_in` from `src/ohmni_calc/tables.py`, to check the pipes clear and to draw them to scale. IMC has no column there: rigid's diameter is the heavy end and 4 percent under it the light end (the pack's own figure). Coated pipe with no figure from the maker is worked from bare up to bare plus 1/4 inch on the diameter (the pack's own figure). `bend_radius_one_shot_in` and `bend_radius_other_in`, keyed in `calc_parallel_rack.py` (believed to match Chapter 9 Table 2; check your book), for the minimum radius. `bend_shoe_heavy_end_factor` (1.5, the pack's own heavy end for a shoe it was not told). The shift itself is trig, figured on the spot. If the worksheet prints "TABLE VALUES NOT YET CHECKED," name those tables out loud: they are not checked against a printed code.
