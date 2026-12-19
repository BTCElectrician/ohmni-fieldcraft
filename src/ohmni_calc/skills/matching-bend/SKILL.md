---
name: ohmni-matching-bend
description: Work out with an electrician how to bend a new conduit to follow an existing conduit of a different size through its bend at a steady gap, by running the Ohmni matching-bend calculator and showing the worksheet and a to-scale plan of both pipes. Use when they ask about matching an existing 90 or offset, running a smaller pipe beside a bigger one, hugging a sweep, concentric bends of mixed sizes, or segment bending to a big radius.
---

# Matching bend

## What it answers

How to bend a new pipe so it follows an existing pipe of another size through its bend and keeps the same gap all the way around. For a 90 or any single bend: the new radius, how many shots, how far apart, every shot mark to the sixteenth, the end of the bend, where the back of a 90 lands, and the gain. For an offset: the two marks, the shift between the pipes, the distance between marks and the shrink. Whether the new bend can be made at the minimum radius for its size, whether their bender can make it, and whether the pipes clear through the bend.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what they are matching. Take it the way they say it: "new inch and a quarter EMT beside the existing three inch, it turns up the wall, I want an inch between them, on the inside."
2. Ask only for what's missing, one or two things at a time:
   - The existing pipe: trade size and kind (EMT, IMC, rigid, PVC schedule 40 or 80). Name a coated pipe in its kind, like `PVC-coated rigid`; coated pipe needs its outside diameter off the maker's sheet (`existing_od_in`).
   - The existing bend: a 90, another angle, or an offset (`angle`, in degrees). For an offset, how deep (`offset_depth_in`); giving it makes the job an offset.
   - The existing bend's radius. Off the bender's chart it is the centerline radius (`existing_centerline_radius_in`). Measured in the field, ask where they measured: to the inside of the bend (`existing_inside_radius_in`) or the back of it (`existing_outside_radius_in`). For a 90, a straightedge on the back of each leg crosses at the corner; from there to where the pipe leaves the straightedge is the back radius. Never convert it yourself.
   - Was it bent in shots? How many (`existing_shots`)? Not given means one smooth bend. If it was shot and they measured where it leaves a straightedge, ask what shoe made it (`existing_shoe_radius_in`): on a shot bend the pipe leaves the straightedge where the first shot begins, which depends on that shoe. On a 90 the near face of the leg is exact without it.
   - The new pipe: trade size and kind. Coated, its outside diameter too (`new_od_in`).
   - The gap, wall to wall, in inches (`gap_in`).
   - Inside or outside of the turn (`side`). For an offset, at the first bend. If both pipes turn together side by side, like two pipes on a wall both turning up off it, this is not the tool: tell them to bend the new pipe to the same radius with the same start mark.
   - Where the existing bend starts. They lay a straightedge on its straight run and mark where the pipe leaves it, then measure from the end of their new pipe to that line (`to_existing_start_in`). For a 90 they can instead give the distance to the near face of the existing leg (`to_existing_leg_in`). Without either, the marks come back measured from the start line.
   - For metal pipe: "What centerline radius is on your bender's shoe, or its chart?" (`new_bend_radius_in`). Without it, a radius that only some shoes can segment comes back MARGINAL asking for it.
   - Only if they want one shot on their own shoe instead of matching the radius, `new_bend: shoe`. Warn them first: on the inside, a tight shoe cuts into a big sweep.
   - Only if they want a set number of shots on a concentric steel bend, `shots`. Not given, the calculator picks them.
   - Inches go in as they say them: "12-1/2", "1 ft 3". Do not convert them yourself.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "Existing 3 inch EMT, 15 inch centerline radius, 90. New inch and a quarter EMT on the inside, 1 inch gap, existing bend starts 36 inches from your end. Right?" Inside or outside matters most. Make them say it.
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate matching-bend --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools matching-bend` includes a sample input in `example`.
5. Give the answer first, in one line: "Segment it: ten shots of 9 degrees, 1-13/16 apart, on an 11-1/2 inch radius. First shot at 36-7/8 from your end."
6. Show the picture (`sheet.svg` in the new result folder). Both pipes in plan, to scale, with the numbered shots and the mark table on the right.
7. Walk the worksheet only as far as they want.
8. Say every warning the calculator returned. Do not drop one.
   - A FAIL on the radius names the gap that works, and whether at that gap only a one-shot shoe makes it. Say that first.
   - A MARGINAL on the bender asks for the shoe radius. Segment bends cannot come out tighter than the shoe.
   - Measure every shot mark from the start mark, not mark to mark.
   - Tell them which point of the bender goes on each mark. A shot mark is the middle of that shot: the bender's center-of-bend mark (on most hand benders the rim notch or teardrop) goes on it, the same point every shot, not the arrow. For a one-shot 90, the back-of-90 mark (usually the star) goes on the "back of the 90 lands at" line, or they take their own bender's take-up off that figure and use the arrow. For an offset, both marks go on the arrow on both pipes.
   - "Back of the 90 lands at" is where the far face of the new 90 lands, measured from their end. It is not their bender's take-up. Their bender's chart gives that.
   - The shots fan out. Do not square them across from the existing pipe's shots.
9. Offer the next move: "Want it on the outside instead? Want it with a half inch gap? Want the drawing for CAD?" Rerunning costs a second.

### A drawing for CAD

If they want the plan as a DXF for AutoCAD or another CAD program, the Fieldcraft package can write one with real dimensions on layers, in inches. It needs the optional drawings add-on, installed once:

```bash
uv sync --extra drawings
uv run python -m ohmni_fieldcraft.documents.matching_bend_dxf --input "<job folder>/input.json" --output "<job folder>/matching-bend.dxf"
```

With the installed package, install it with `pip install "ohmni-fieldcraft[drawings]"` and run the second line without `uv run`. Without the add-on the calculator and its SVG work the same; say the DXF is not available.

## If they want to know why

Explain it the way a journeyman explains it to a first-year. Two bends that keep a steady gap share one center. The pipe on the inside bends on a smaller radius by the centerline spacing, and the one on the outside on a bigger one. The centerline spacing is half of each pipe plus the gap. Both bends start on the same line square across from the start of the existing bend.

That radius is usually bigger than any shoe for the small pipe, so it gets segment bent: small shots, evenly spaced. Each shot is a corner of a polygon wrapped around the circle. The spacing is twice the radius times the tangent of half a shot. On a 90 in ten shots that is about the arc length divided by ten, the same to the sixteenth.

For an offset, each pipe bends on its own shoe and both keep the same distance between marks. The pipe on the inside of the first bend marks first, by the centerline spacing times the tangent of half the angle. At the second bend the sides swap, so the same shift holds on the second mark.

Then show them the code: open `src/ohmni_calc/calc_matching_bend.py`. Their numbers go in at the top.

## What it will not do

- It will not do the math in its head. If the calculator can't run, it says so and stops.
- It will not guess the radius, the gap, the side, or where the existing bend starts.
- It does not do kicks, saddles, rolling offsets, or concentric offsets. One bend or one offset.
- It does not handle pipes that turn together side by side. It says so in every answer.
- It does not check couplings, straps, or supports against the gap, or springback on each shot.
- It does not check that the existing bend really is the radius given.
- It will not tell them an inspector will accept the work.

## In the City of Chicago

When the job is in the city, pass `"jurisdiction": "chicago"`. For this calculator only PVC changes: Chicago limits PVC to underground, cinder fill, corrosive and wet locations, and supporting conduit bodies (352.10 as amended). PVC gets that limit as a warning and an answer line, and the marks stay the same. Ask where the pipe runs if it is PVC.

## In a DuPage County town

Ask which town the job is in, and pass it as `jurisdiction`. The town's amendments do not change the arithmetic. The town's keyed rules are checked against the new pipe: a method the town does not allow fails "Wiring method in <Town>", and a rule nobody has read comes back MARGINAL on "Local code in <Town>" with the question to ask the building department.

## Tables it uses

`conduit_od_in` from `src/ohmni_calc/tables.py` (EMT and rigid, Wheatland) and `conduit_od_imc_pvc_in`, keyed in `calc_matching_bend.py` (IMC believed to match ANSI C80.6, PVC believed to match NEMA TC 2; product data, unverified), for the centerline spacing and the picture. `bend_radius_one_shot_in` and `bend_radius_other_in` (believed to match Chapter 9 Table 2; check your book) for the minimum radius. `bend_shoe_heavy_end_factor` (1.5, the pack's own heavy end for a shoe it was not told). The geometry is trig, figured on the spot. If the worksheet prints "What to confirm on this job," explain which assumptions or references still need job evidence.
