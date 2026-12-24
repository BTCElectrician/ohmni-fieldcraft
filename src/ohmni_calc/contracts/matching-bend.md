# Input Contract: matching-bend

This is the whole agreement for the matching bend calculator: every input it takes, what each one has to agree with, and the hand cases it has to hit. The calculator does what is written here and nothing else. An input that is not on this page is refused, and so is a note, a comment, or a key that starts with an underscore.

## What it covers, and what it does not

A new pipe runs beside an existing pipe of another size and has to follow it through its bend at a steady gap. Picture a new 1-1/4 inch EMT beside an existing 3 inch EMT that turns up a wall on a 15 inch radius.

It works in one plane: looking down on the bend so both pipes turn in the picture, the new pipe is on the inside of the turn or the outside. For one bend (a 90 or any angle) it bends the new pipe concentric with the existing one: same center, radius less or more by the centerline spacing. Then the gap holds all the way around. It gives the radius, the shots, the spacing, every mark, where the back of a 90 lands, and the gain. For an offset it matches the depth and the angle, bends each pipe on its own shoe, and shifts the new pipe's marks.

The answer leads with the bend the crew makes. A check that covers one part of the job never shows PASS by itself: the answer says what was not checked.

It does not do:

- Pipes that turn together side by side, like two pipes on a wall both turning up off it. There the new pipe takes the same radius and the same start mark, and the tool says so in every answer.
- Kicks, saddles, and rolling offsets. One bend or one offset only.
- A concentric offset. Offsets are bent on each pipe's own shoe.
- An existing offset made in shots. Its bends are taken as one-shot bends.
- Couplings, straps and supports. Every answer says they were not checked against the gap.

## The inputs

| Input | What it is | Must-have | How it is read | What it has to agree with |
| --- | --- | --- | --- | --- |
| `existing_trade_size` | The existing pipe's trade size | Yes | Normalized by `core.run` | A row of the bend radius tables, 1/2 through 6 |
| `existing_conduit_type` | EMT, IMC, rigid, PVC schedule 40 or 80, coated or not | Yes | `methods.resolve` | PVC with no schedule is refused by the method reader |
| `existing_od_in` | The existing pipe's outside diameter | Only for coated pipe. Otherwise optional | 0.3 to 8 in | Within 1/4 in of the pack's table, or it is a different size and refused. Coated: at least the bare pipe and no more than an inch over it |
| `existing_centerline_radius_in`, `existing_inside_radius_in`, `existing_outside_radius_in` | The existing bend's radius, one way only | Yes, exactly one | 1 to 600. Inside adds half the existing OD; outside (the back) takes half off | The centerline radius has to be at least the one-shot minimum for that size, or it is likely misread and refused. If it was given as centerline, the refusal asks whether it was measured to the inside |
| `existing_shots` | Shots in the existing bend | No. Not given means one smooth bend, said as a step | Whole number, 1 to 90 | Refused for offsets. Under half a degree a shot is refused |
| `angle` | The bend's angle, degrees | Yes | 1 to 90 for a bend, 1 to 89 for an offset | |
| `offset_depth_in` | The offset's depth | Its presence makes the job an offset | 0.25 to 240 | Two existing bends of that radius have to fit in it, or the input is refused as misread |
| `new_trade_size`, `new_conduit_type`, `new_od_in` | The new pipe | Size and type yes; OD as for the existing pipe | As for the existing pipe | |
| `gap_in` | Wall to wall gap wanted | Yes | 0 to 24. Zero is allowed: pipes touching | |
| `side` | Inside or outside of the existing bend (for an offset, of the first bend) | Yes | inside, inner, in, outside, outer, out | |
| `new_bend` | concentric or shoe | No. Not given means concentric for a bend and shoe for an offset, said as a step | concentric (also match, segment) or shoe (also one shot) | Concentric is refused for an offset |
| `new_bend_radius_in` | Centerline radius of the new pipe's shoe, or the PVC form | Required with `new_bend: shoe`. Otherwise optional | 1 to 120 | Steel under the one-shot minimum is refused as misread. PVC concentric refuses it: the form is cut to the radius worked |
| `shots` | How many shots for a concentric steel bend | No | Whole number, 1 to 90 | Refused for PVC, for offsets, and with `new_bend: shoe` |
| `to_existing_start_in` | From the end of the new pipe to where the existing bend leaves a straightedge, squared across | No | 0 to 1200 | On a smooth bend that is the start of bend. On a bend in shots the pipe leaves the straightedge where the first shot's own small bend begins, the shoe radius x tan(half a shot) before that shot's corner, while the whole bend starts the bend radius x tan(half a shot) before the same corner. So the start of bend is the reading - (bend radius - shoe radius) x tan(half a shot) |
| `existing_shoe_radius_in` | Centerline radius of the shoe the existing bend in shots was made on | No. Only with `existing_shots` over 1 | 1 to 600 | At least the one-shot minimum for the existing size (else misread) and no more than the bend radius (a bend in shots cannot come out tighter than its shoe). Not given with a start reading on a bend in shots: the start is worked for a shoe from the one-shot minimum up to the bend radius, the marks use the middle, clearance is worked at both ends, and the answer is MARGINAL asking for the shoe, or on a 90 for `to_existing_leg_in`, which is exact |
| `to_existing_leg_in` | From the end of the new pipe to the near face of the existing leg | No, 90s only | 0 to 1200 | Start of bend = reading - existing radius + existing OD / 2. Refused with the start reading, and for any other angle |

Without either reference, marks are given past the line squared across from the existing start.

## How it works the numbers

- Centerline spacing s = existing OD / 2 + gap + new OD / 2. The ODs come from the pack's tables: EMT and rigid from `conduit_od_in` (Wheatland), IMC and PVC from `conduit_od_imc_pvc_in` (product data, unverified).
- Concentric radius: existing radius - s on the inside, + s on the outside.
- Shots: as given; else the existing bend's count, so each shot sits on the same line from the center and the gap holds; else the fewest shots of no more than 9 degrees, each a whole or half degree (90 takes 10, 45 takes 5, 30 takes 4, 22-1/2 takes 3).
- Shot spacing, center to center: 2 x R x tan(shot / 2). This is the side of the polygon whose sides touch the circle, so the legs land where a smooth bend of that radius puts them. Developed length / shots is shown beside it; they agree to the sixteenth on every ordinary job.
- Shot k sits at start + (k - 1/2) x spacing. The end of bend is start + shots x spacing.
- A concentric bend starts square across from the existing start. A one-shot bend on a different radius starts at existing start + (concentric radius - your radius) x tan(angle / 2).
- Gain = 2 x R x tan(angle / 2) - developed length (shots x spacing for a segment bend). On a 90 the back of the new 90 lands at start + R + new OD / 2 from the pipe's end. That is where the far face lands, not the bender's take-up: the crew applies its own bender's deduct to it.
- Which point of the bender goes on each mark: a shot mark is the middle of that shot, under the bender's center-of-bend mark on every shot. A one-shot 90 goes on the back-of-90 line with the bender's back-of-90 mark (usually the star), or on the bender's own take-up from it with the arrow; any one-shot can put the center-of-bend mark on the middle of the bend (start + developed length / 2). Offset marks are corners and go on the arrow on both pipes, as offset-bend marks them.
- Offset: existing corner = existing start + R x tan(angle / 2). Shift = s x tan(angle / 2). The pipe on the inside of the first bend marks first by the shift. Both pipes keep the same distance between marks, depth / sin(angle), and the same shrink, depth x tan(angle / 2). At the second bend the sides swap, so the shift is the same on both marks.
- With no shoe given for an offset, the new radius runs from the code minimum (one-shot for steel, other bends for PVC) to 1.5 times it, the pack's heavy end of a shoe.
- Clearance is worked along the whole bend: the new centerline is sampled every 1/4 inch on a straight and every half degree on an arc, and the exact distance to the existing centerline is taken at each point. Tightest gap = closest centerlines - both half ODs. Shot corners are sharp in the model, which is the safe side.

## The checks

- New bend at least the minimum radius. One-shot on a shoe at least the one-shot minimum passes. Segment bends are held to the other bends column. Heat bends are held to the other bends column. Under the minimum the job fails. On the inside the answer gives the largest gap that works (at that gap only a one-shot shoe of that radius makes it, and it says so, with the gap that segments it when there is one) and the outside radius when that one can be bent. On the outside it gives the smallest gap that works, and the gap that segments it, or to bend it on its own shoe and rerun.
- A segment bend under the other bends minimum with no shoe given is MARGINAL, and the headline says only a one-shot shoe of that radius makes it, with no shot marks. It is worked as that one-shot bend: the end of bend and the gain come off the smooth arc, and the answer gives the middle of the bend. With a shoe given that does not match, it fails.
- Offsets: clearance is worked only at radii whose two bends fit the depth, up to depth / (2 x (1 - cos angle)).
- Your bender can make it. Segment bends cannot come out tighter than the shoe. With the shoe given: at least the shoe passes, under it fails. Without it: at least 1.5 x the one-shot minimum passes, under that is MARGINAL and asks for the shoe.
- Pipes clear through the bend. A tightest gap under zero fails. Within 1e-9 in of zero is zero: the walls touch, it passes, and the answer says touching with a 0" gap. Under the gap on the straights it passes and says how tight it gets. Any passing tightest gap under 1/4 in, held or closed, carries the under 1/4 inch of air warning. A gap that is not zero is never shown as 0": under 1/32 in it reads "under 1/32"".
- Offsets: depth room for two bends on the new pipe, 2 x R x (1 - cos angle). Under it at the smallest radius fails; between the two ends of the shoe range it is MARGINAL. Clearance at each end of the shoe range: hit at the best fails, hit at the worst is MARGINAL.

## What every answer says

- The headline: how the new pipe is bent, with the shots, spacing and radius, or the marks for an offset.
- The start mark, the shot marks, the end of bend, the new radius, the centerline spacing, where the back of a 90 lands, the middle of a one-shot bend, the gain, and whether the pipes clear.
- What was not checked: couplings, straps and supports against the gap; springback; anything else near the bend; whether the existing bend is really the radius given.
- Warnings: find the existing start with a straightedge; which point of the bender goes on each mark; measure every shot from the start mark; the shots fan out, do not square them across from the existing pipe's; springback; one plane only.

## Hand cases the calculator has to hit

Worked by hand with the formulas above and the pack's tables. Tape marks round to the nearest sixteenth.

1. **Owner's example, inside.** Existing 3 in EMT (OD 3.500), centerline radius 15, 90. New 1-1/4 EMT (OD 1.510), gap 1, inside, existing start 36 in from the new pipe's end. s = 1.750 + 1 + 0.755 = 3.505. R = 11.495. Arc = 11.495 x 1.5708 = 18.056; ten shots of 9 degrees; spacing 2 x 11.495 x tan 4.5 = 1.8094 (arc / 10 = 1.806), 1-13/16. Shot 1 at 36.905 (36-7/8), shot 10 at 53.189 (53-3/16), end 54.094 (54-1/16). Gain 2 x 11.495 - 18.094 = 4.896 (4-7/8). Back of the 90 at 36 + 11.495 + 0.755 = 48.250. Shot corners bulge 11.495 x (sec 4.5 - 1) = 0.036 toward the existing pipe: tightest 0.964. 11.495 is over 1.5 x 7.25 = 10.875, so any 1-1/4 shoe segments it. Verdict: segment-bend it, pipes clear.
2. **Owner's example, outside.** Same, outside. R = 18.505. Arc 29.068; spacing 2 x 18.505 x tan 4.5 = 2.9128 (2-15/16). End 36 + 29.128 = 65.128 (65-1/8). Back of the 90 at 36 + 19.260 = 55.260 (55-1/4). Gain 7.882 (7-7/8). Outside, the corners move away: the gap holds at 1.
3. **Rigid measured on the back, outside.** Existing 2 in rigid (OD 2.375), back of the bend measured 12-1/2, 90. New 3/4 EMT (OD 0.922), gap 1/2, outside, near face of the existing leg 40 in. Centerline R = 12.5 - 1.1875 = 11.3125 (at least 9.5). Start = 40 - 11.3125 + 1.1875 = 29.875. s = 1.1875 + 0.5 + 0.461 = 2.1485. R = 13.461. Spacing 2.1188 (2-1/8). Back of the 90 at 29.875 + 13.461 + 0.461 = 43.797 (43-13/16). Gap holds at 1/2.
4. **IMC 45, inside.** Existing 4 in IMC (OD 4.466), R 24, 45. New 2 in IMC (OD 2.360), gap 2, inside, start 30. s = 5.413. R = 18.587. Five shots of 9; spacing 2.9257 (2-15/16). End 44.628 (44-5/8). Gain 2 x 7.699 - 14.628 = 0.770 (3/4). Corner bulge 18.587 x 0.0031 = 0.057: tightest 1.943. Pass.
5. **Offset, inside, no shoe given.** Existing 3 in EMT R 15, 30 degree offset 12 deep, start 36. New 1-1/4 EMT, gap 1, inside. Existing corner 36 + 15 x 0.2679 = 40.019. Shift 3.505 x 0.2679 = 0.939 (15/16), new marks first: 39.080 and 63.080 (between 12 x 2 = 24). Shrink 12 x 0.2679 = 3.215 (3-3/16). Shoe range 7.25 to 10.875; the pinch is at the first bend, c = s - (11.495 - r)(sec 15 - 1): at 7.25 the gap is 0.850, at 10.875 it is 0.978. Room: 2 x 10.875 x 0.134 = 2.914, under 12. Pass, 7/8 at the tightest.
6. **Offset, outside, on a 1 in shoe.** Existing 2 in EMT (OD 2.197) R 9.5, 45 degree offset 8 deep, start 24. New 1 in EMT (OD 1.163), gap 1, outside, shoe 5-3/4. s = 2.680. Existing corner 24 + 9.5 x 0.4142 = 27.935. Shift 1.110, new marks after: 29.045 and 40.359 (between 11.314). Shrink 3.314. The pinch is at the second bend, where the new pipe is inside: c = 2.680 - (6.820 - 5.75) x 0.0824 = 2.592, tightest 0.912. Pass.
7. **PVC, inside.** Existing 3 in PVC schedule 40 (OD 3.500) R 24, 90. New 2 in PVC schedule 40 (OD 2.375), gap 1, inside, start 36. s = 3.938. R = 20.062, at least the 12 in other bends minimum. Heat-bend it on a form cut to 20-1/16. Back of the 90 at 36 + 21.250 = 57.250. Gain 2 x 20.062 - 31.514 = 8.611 (8-5/8). Gap holds.
8. **Refuses for radius.** Existing 2 in EMT R 9.5, 90. New 1-1/4 EMT, gap 1, inside. s = 1.0985 + 1 + 0.755 = 2.8535, R = 6.6465, under the 7.25 one-shot minimum. FAIL: it cannot follow. Largest gap that works: 9.5 - 7.25 - 1.0985 - 0.755 = 0.3965, so close the gap to 3/8 or less, and at that gap only a one-shot shoe of that radius makes it (segment bends need 8, which this bend cannot give on the inside); or run it outside at 9.5 + 2.8535 = 12.3535, shown 12.354 (12-3/8).
9. **Marginal for the shoe.** Existing 2 in EMT R 9.5, 90. New 1 in EMT, gap 1, inside. s = 2.680, R = 6.820: at least the 6 in other bends minimum, but under 1.5 x 5.75 = 8.625, so it depends on the shoe. MARGINAL: give the shoe radius.
10. **A tight shoe on the inside hits.** Case 1 bent on a 7-1/4 one-shot shoe. Start 36 + (11.495 - 7.25) x 1 = 40.245 (40-1/4). At mid-bend the centerlines close to 3.505 - 4.245 x (sec 45 - 1) = 1.747, under the 2.505 the two half ODs take: the pipes hit by 0.758 (3/4). FAIL: bend it concentric.
11. **Refuses on the outside.** Existing 2 in EMT (OD 2.197) R 9.5, 90. New 4 in EMT (OD 4.500), gap 1, outside. s = 1.0985 + 1 + 2.25 = 4.3485, R = 13.849, under the 16 one-shot minimum. FAIL. Smallest gap that works: 16 - 9.5 - 1.0985 - 2.25 = 3.152, so open it to 3-3/16 or more; to segment it (24 in other bends), 24 - 9.5 - 3.3485 = 11.152, 11-3/16 or more.
12. **Existing bend in shots.** Case 2 with the existing 90 made in 5 shots of 18 on a 13 in shoe, the straightedge reading 36. tan 9 = 0.15838. The first shot's corner is 36 + 13 x 0.15838 = 38.059; the whole bend starts 15 x 0.15838 = 2.376 before it, at 35.683 (35-11/16). Five shots on R 18.505, spacing 2 x 18.505 x tan 9 = 5.862. The gap holds at 1. Without the shoe: start 35.683 to 36.000 (shoe 13 to 15), marks from the middle, 35.842 (35-13/16); the far leg closes by half the range, 1 - 0.158 = 0.842. MARGINAL: give the shoe, or measure to the leg.
13. **Under the segment minimum.** Existing 4 in PVC schedule 40 (OD 4.500) R 16, 90. New 2 in EMT (OD 2.197), gap 1, inside, start 36. s = 4.3485, R = 11.6515: at least the 9.5 one-shot minimum, under the 12 other bends minimum. MARGINAL: only a one-shot shoe of 11-5/8 makes it. Worked as that one-shot bend, a smooth arc with no shots: developed 11.6515 x 1.5708 = 18.302, end 36 + 18.302 = 54.302 (54-5/16), middle of the bend 36 + 9.151 = 45.151 (45-1/8), back of the 90 at 36 + 11.6515 + 1.0985 = 48.750 (48-3/4). Gain 2 x 11.6515 - 18.302 = 5.001 (5), not the 4.963 that ten shots of spacing give. The gap holds at 1.

## Review record

Contract written 2026-12-18 with the calculator. An independent review the same day found the start on a bend in shots taken at the first corner (now worked from the shoe), outside refusals that told the crew to run it outside, a segment headline under the segment minimum, offset clearance tried at a radius that cannot make the depth, and take-up wording that could be read as the bender's take-up; all fixed, with cases 11 to 13 added. The owner's numbers for case 1 and 2 (spacing 3.505, radii 11.495 and 18.505, arcs 18.06 and 29.07, shots about 1.81 and 2.91 apart) were reworked by hand and stand. The calculator gives the exact polygon spacing, 1.809 and 2.913, the same marks to the sixteenth.

On 2026-12-23 a zero gap worked out to -6e-15 in: the step said the pipes ran 0.000 in into each other while the answer said they clear. A gap within 1e-9 in of zero is now zero on the one-bend and the offset path, the walls touch, and the under 1/4 inch warning fires; a real overlap, such as the 0.010 in at R 330, still fails. A fresh review the same day found the warning only where the gap closed in the bend, and a held 0.01 in gap shown as 0". Every passing tightest gap under 1/4 in now warns, and a gap under 1/32 in reads "under 1/32"".
