---
name: ohmni-offset-bend
description: Work out bending marks with an electrician for an offset, a stub 90, back-to-back 90s, a three-point or four-point saddle, or a rolling offset, by running the Ohmni offset-bend calculator and showing the worksheet and a to-scale picture of the marked stick and the bent pipe. Use when they ask where their marks go, what the multiplier or shrink is, take-up or gain on a 90, how to saddle over something, or how to figure a rolling offset.
---

# Offset bend

## What it answers

Where every mark goes on the pipe, measured from the end, in the order they make them. How much the pipe shrinks or gains, so they know where the far end lands. Whether the bend fits on the pipe they have: every mark on the stick, pipe left on every leg, and the bends no tighter than the smallest radius the pipe can take.

Six kinds: offset, stub 90, back-to-back 90s, three-point saddle, four-point saddle, rolling offset.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what they're bending and what they're getting around. Take it the way they say it: "six inch offset to clear a beam, beam's two foot off the coupling."
2. Ask only for what's missing, one or two things at a time:
   - Which kind of bend.
   - How deep the offset is, in inches, or how tall the thing they're saddling. For a stub, how tall the stub.
   - From the end of the pipe to the obstruction, in inches. The face of it for an offset or a four-point. The center of it for a three-point.
   - What angle, in degrees, for an offset, a four-point, or a rolling offset. A must-have. Every mark moves with it. "22-1/2", "22-1/2 degrees", "30 deg" and "30°" all read.
   - Pipe size, a must-have for every kind: "What size pipe? The size sets the tightest bend it can take." A shallow offset or a low saddle can be too small for the pipe to make at that angle, and every leg of a 90 has to hold the bend. A size it can't read is refused. Pipe kind too, EMT, rigid, or PVC. PVC is bent with heat, so it is held to the code's "other bends" radius, which is bigger.
   - Their shoe's radius: "What centerline radius is on your bender, or on its chart?" (`shoe_radius_in`). Every radius test uses it. One under the code's smallest for the size is refused as a misread. Not given, a job that fails at the code's smallest radius is a FAIL, one that works on a shoe half again bigger is a pass, and between is MARGINAL asking this question.
   - For a 90, the take-up and the gain cast on their bender's shoe: "What take-up and what gain are on your bender?" The table only has typical numbers for EMT, so with no take-up it needs to know the pipe is EMT. With no gain from them it uses the table's typical gain where it has one, says so on the line that uses it, and calls the leg "about." A gain as big as the take-up is two numbers swapped and is refused.
   - Back to back distance for back-to-backs. Width of the obstruction for a four-point. Rise and roll for a rolling offset. All in inches. Back to backs closer than two take-ups need the pipe size, because the smallest radius decides it.
   - Length of the piece they are bending, a must-have (`stick_length`): "How long is the piece, a 10 foot stick, a 20, or a cut piece?" Not given, it is refused. Every fit depends on it.
   - Inches can go in as they say them: "1-1/2", "4 ft 6", "4'-6\"". Do not convert them yourself. A number outside a plausible range is refused, and the message says if it looks like feet typed as inches.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "Offset, 6 inches deep, 30 degrees, 24 inches from the end to the face, half inch EMT. Right?" A misheard depth makes a wrong mark look exact.
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate offset-bend --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   Never write a note or a comment into the input file. The calculator refuses them. A fact that changes the answer goes in as one of its inputs, or you tell them it does not count it.

   `uv run fieldcraft tools offset-bend` includes a sample input in `example`. `kind` picks the bend: `offset`, `stub`, `back-to-back`, `three-point-saddle`, `four-point-saddle`, `rolling-offset`.
5. Give the answer first, in one line: "First mark 25-5/8, second mark 13-5/8, both from the end. It shrinks 1-5/8." If the answer starts with a `verdict`, say that first. FAIL means it cannot be done this way, and the words say why and what works. MARGINAL means one thing they have not told you decides it, and the words lead with the question that settles it: ask it.
   - For a rack, clear any fit question first. Copy the full numeric value of `parallel_rack_first_mark_in` into `first_mark` in `parallel-rack`. Keep the same depth and angle. Rounding that number to the tape can move the other marks. Check both readings on pipe 1 from the squared end. In this example, mark 2 reads 13-5/8 and the far mark reads 25-5/8. Bend the far mark first.
6. Show the picture (`sheet.svg` in the new result folder). The straight stick shows each tape reading. Offsets below it use sharp corners to show the marks. Read the separate checks for the length of pipe and room before the obstruction. These allow for the two curves and the straight between them. They give minimums with no allowance for the bender to grip the ends.
7. Walk the worksheet only as far as they want. Each step has the formula and their numbers in it.
8. Say every warning the calculator returned. Do not drop one. That includes which way the hook faces: on a stub the hook faces the end they measured from, the end that comes up; on the second 90 of a back to back the bender turns around and the hook faces the long end.
9. Offer the next move: "Want it at 22-1/2 to spread the marks out? Want it with your bender's take-up? Want the rack version for six pipes?" Rerunning costs a second.

## If they want to know why

Explain it the way a journeyman explains it to a first-year. In an offset the pipe that runs across on the angle is the long side of a triangle and the depth is the short side. The long side is the depth divided by the sine of the angle. That's the multiplier: 2 at 30 degrees, 1.41 at 45, 5.76 at 10. The slanted piece is longer than the ground it covers, so the pipe comes up short. That's shrink, and it works out to the depth times the tangent of half the angle. You add the shrink to your measurement to the obstruction so the second bend lands right at the face.

Pipe can only bend so tight. The code table gives a smallest radius for each size, 4 inches to the centerline on 1/2. Two bends at that radius with nothing straight between them already move the pipe over 2 x radius x (1 - cos of the angle). Ask for less offset than that at that angle and the bends run out of room, so drop the angle.

On a 90 the shoe eats pipe. Put the mark on the arrow and the back of the 90 lands one take-up past it, so the mark goes at stub height minus take-up. A 90 with a radius is shorter than two square legs, so the two legs measured to the back add up to more than the stick. That's gain.

A rolling offset moves two ways at once. The true offset is the long side of the triangle made by the rise and the roll. Bend that as a plain offset and roll it over.

Each leg of a 90, measured to the back of the bend, has to be at least the bend's radius plus half the pipe's outside diameter. Shorter than that and there is no straight pipe left for the curve to come out of.

Then show them the code: open `src/ohmni_calc/calc_offset_bend.py`. Their numbers go in at the top.

## In the City of Chicago

When the job is in the city, pass `"jurisdiction": "chicago"`. Bend radii and the marks do not change. On PVC, Chicago limits where it can go: underground, cinder fill, corrosive and wet locations, and supporting conduit bodies (352.10 as amended). The answer and a warning say so, and the verdict stays the same, so ask them whether this run is one of those uses. A DuPage County town is keyed separately (below), and suburbs in other counties are not keyed.

## In a DuPage County town

Ask which town the job is in, and pass it as `jurisdiction`: "naperville", "lisle", "unincorporated dupage", any case, with or without "village of". A name the pack does not know is refused with the list. The town's amendments do not change the arithmetic. The town's keyed rules are checked against the pipe: a method the town does not allow fails "Wiring method in <Town>", aluminum where the town wants copper fails "Aluminum in <Town>", and a limited pipe gets its limits as an answer line; the marks do not change. A rule nobody has read, or one where the town's own code conflicts (Clarendon Hills' amendments, Carol Stream's PVC row, Lisle SE, Bensenville MC in a dwelling), comes back MARGINAL on "Local code in <Town>" with the question to ask the building department; read it to them. The arithmetic runs the 2017 tables for a town on 2017 (Glen Ellyn, Itasca, Naperville before April 1, 2026) and the 2023 tables otherwise; for a town on another edition (2020), or one whose edition is not settled for the job, every item is worked on both the 2017 and the 2023 tables, and where they differ the stricter result is shown and the difference is named on a MARGINAL check, "NEC 2017 and 2023 differ on this job". For unincorporated DuPage, give `permit_date` (the code moves to the 2023 NEC on January 1, 2027).

## What it will not do

- It will not do the math in its head. If the calculator can't run, it says so and stops.
- It will not guess a depth, a distance, an angle, a kind of bend, or a take-up they didn't give.
- It will not treat the bender table as their bender. Those take-ups are typical. Their shoe governs, and they can give their own.
- It does not lay out a whole rack. That is `parallel-rack`.
- It does not do kicks with a 90 or segment bends on a big radius.
- It does not check shoe clearance on a tight back to back: that one comes back MARGINAL and they set it up in the bender and looks.
- It will not say the work passes inspection.

## Tables it uses

`emt_bender_takeup_in` (typical take-up and gain for EMT hand benders, read only for stubs and back-to-backs when they don't give their own) and `conduit_od_in` (to draw the pipe to scale and size a tight back to back), both from `src/ohmni_calc/tables.py`. `bend_radius_one_shot_in` and `bend_radius_other_in` (smallest bend radius to the centerline by trade size, believed to match Chapter 9 Table 2 for one shot and full shoe benders and for other bends; check your book) and `bend_shoe_heavy_end_factor` (the pack's own 1.5 times the code minimum for a shoe they did not give), keyed in `src/ohmni_calc/calc_offset_bend.py`. The multiplier and the shrink are trig, figured on the spot. If the worksheet prints "TABLE VALUES NOT YET CHECKED," name those tables out loud: they are not checked against a printed code.
