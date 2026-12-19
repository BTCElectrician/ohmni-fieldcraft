# Matching bends

<img src="../../docs/assets/spellbook/matching-bends.svg" width="100%" alt="Plan view: a new 1-1/4 inch EMT runs inside an existing 3 inch EMT through a 90 on a 15 inch radius, 1 inch apart. Spacing 3.505, new radius 11.495, ten shots of 9 degrees, 1.809 or 1-13/16 apart, marks from the start listed beside it.">

[Back to the spell book](../../tools/README.md) · [Method record](#method-record)

## Learn it yourself

You're running a new pipe beside one that's already in, and the old one
turns. You want the new pipe to turn with it and keep the same gap all the
way around. The trick: **both bends share one center.** The pipe on the
inside bends on a smaller radius, the pipe on the outside on a bigger one,
and the difference is the distance between the two centerlines.

That radius is almost never on your bender, so you **segment bend** it:
small, even shots, spaced so they add up to the radius you need.

### The math

| What | How |
| --- | --- |
| Centerline spacing | half the old pipe's OD + the gap + half the new pipe's OD |
| New radius, inside | old radius − spacing |
| New radius, outside | old radius + spacing |
| Shots | 90 in ten shots of 9. 45 in five. Use the old bend's count if it was shot |
| Shot spacing | 2 × new radius × tan(half a shot) |
| Shot marks | from the start mark: ½ a spacing, 1½, 2½, and so on |

The start of the new bend is square across from where the old bend starts.
Find that with a straightedge on the old pipe's straight run: the bend
starts where the pipe leaves the straightedge.

The shot spacing is the arc length divided by the shots, corrected a hair
so the legs land where a smooth bend would put them. On ordinary jobs the
two are the same to the sixteenth.

Each shot mark is the **middle** of that shot. Put the same point of the
bender on every one: its center-of-bend mark (on most hand benders the rim
notch or teardrop; your bender's instructions say which). Not the arrow:
the arrow marks where a stub's bend starts.

### Worked example

The old pipe is **3" EMT**, bent on a **15" centerline radius**. The new pipe
is **1-1/4" EMT**, on the **inside**, with **1"** of air between them.
The old bend starts **36"** from the end of your new pipe.

1. Outside diameters: 3" EMT is 3.500, 1-1/4" EMT is 1.510.
2. Centerline spacing = 3.500 ÷ 2 + 1 + 1.510 ÷ 2 = **3.505"**.
3. New radius = 15 − 3.505 = **11.495"**. Call it 11-1/2.
4. Arc length = 11.495 × 1.5708 = **18.06"**. Ten shots of 9 degrees.
5. Shot spacing = 2 × 11.495 × tan 4.5° = **1.809"**, which is
   **1-13/16"** on the tape. (18.06 ÷ 10 = 1.806, the same sixteenth.)
6. Marks from the start mark: shot 1 at **7/8**, shot 2 at 2-11/16,
   shot 3 at 4-1/2, up to shot 10 at **17-3/16**. The bend ends at
   **18-1/16**.
7. From the end of your pipe, add 36: first shot at **36-7/8**, last at
   **53-3/16**.

The shots are sharp corners, and on the inside they reach toward the old
pipe by a hair: 11.495 × (1 ÷ cos 4.5° − 1) = 0.036. So the gap closes to
**15/16** at the corners and is 1" everywhere else.

Same job on the **outside**: radius 15 + 3.505 = **18.505"**, arc 29.07,
ten shots **2-15/16"** apart. On the outside the corners move away, so the
gap holds at 1".

### Try these

1. Same 3" EMT on a 15" radius. The new pipe is 1" EMT (OD 1.163) on the
   inside with 1-1/2" of gap. What radius, and how far apart are ten shots?
2. The old pipe is 2" EMT (OD 2.197) on a 9-1/2" radius. The new pipe is
   3/4" EMT (OD 0.922), outside, 1" gap. What radius and spacing?
3. The old 3" EMT has a 12" deep offset at 30 degrees. The new 1-1/4" EMT
   runs on the inside of the first bend, 1" apart. How far do the new
   pipe's marks move, and which way?
4. The old pipe is 2" EMT on 9-1/2". You want 1-1/4" EMT inside it with
   1" of gap. Why won't it work, and what would?

<details>
<summary>Answers</summary>

1. Spacing = 1.750 + 1.5 + 0.5815 = 3.832. Radius = 15 − 3.832 = **11.168**,
   about 11-3/16. Spacing = 2 × 11.168 × tan 4.5° = 1.758, **1-3/4"**.
2. Spacing = 1.0985 + 1 + 0.461 = 2.559. Radius = 9.5 + 2.559 = **12.059**,
   about 12-1/16. Shots = 2 × 12.059 × tan 4.5° = 1.898, **1-7/8"**.
3. Both pipes keep the same distance between marks, 12 ÷ sin 30° = 24".
   The new pipe's marks move by 3.505 × tan 15° = 0.939, **15/16"**. The
   pipe on the inside of the first bend marks **first**, so the new marks
   come 15/16 sooner. At the second bend the sides swap, so the same move
   holds on the second mark.
4. Spacing = 1.0985 + 1 + 0.755 = 2.8535, so the radius would be
   9.5 − 2.8535 = **6.6465**, about 6-5/8. That's under 7-1/4, the tightest
   the code table lets 1-1/4" bend. Closing the gap to 3/8 or less brings
   it up to about 7-1/4, but only a one-shot shoe of that radius makes it:
   segment shots need at least 8" for 1-1/4". The sure way is the outside,
   at 9.5 + 2.8535 = about 12-3/8.

</details>

### When to stop and ask

- **The pipes turn together side by side.** If both pipes lie on a wall and
  both turn up off it, they aren't inside and outside of each other. Bend
  the new one to the same radius with the same start mark.
- **You don't know the old radius.** Measure it: on a 90, a straightedge
  on the back of each leg crosses at the corner, and from there to where
  the pipe leaves the straightedge is the back radius. Take half the pipe's
  OD off for the centerline. Don't guess it.
- **The old bend was shot coarse.** On the outside, each corner of a
  coarse segment bend reaches toward the new pipe. Count its shots and
  match them. And a straightedge leaves a shot bend where its first shot
  begins, which depends on the shoe that made it. Find out that shoe, or
  on a 90 measure to the face of the old leg instead.
- **The radius is under the minimum.** The new pipe can't follow. Open the
  spacing by moving outside, or close the gap.
- **Couplings or straps land in the bend.** They're fatter than the pipe.
  Keep couplings out of the bend.

Pipe diameters here are practice values from makers' tables. Read the
sheet for the pipe on your job.

### Have your agent check you

> Run matching-bend: existing 3 inch EMT on a 15 inch centerline radius,
> a 90. New 1-1/4 EMT on the inside, 1 inch gap. The existing bend starts
> 36 inches from the end of my pipe. Show me the worksheet.

## Method record

The record below is what the calculator follows and what a reviewer checks.

The calculator is `matching-bend` in the calc engine. Its contract,
`contracts/matching-bend.md` in the engine, lists every input it takes, the checks, and thirteen hand-worked jobs it has to
hit. Its sources are in
[installation sources](../../docs/installation-sources.md#matching-bend).

### Equations and applicability

Let OD₁ be the existing pipe's outside diameter, OD₂ the new pipe's, g the
wall to wall gap, R the existing centerline radius, A the bend angle and n
the shots.

| Quantity | Formula |
| --- | --- |
| Centerline spacing | s = OD₁ ÷ 2 + g + OD₂ ÷ 2 |
| Concentric radius | r = R − s inside, R + s outside |
| Shot spacing | d = 2 r tan(A ÷ 2n) |
| Shot k from the start | (k − ½) d |
| End of bend | n d |
| Gain | 2 r tan(A ÷ 2) − n d |
| Back of a 90 from its start of bend (not the bender's take-up) | r + OD₂ ÷ 2 |
| Offset mark shift | s tan(A ÷ 2) |
| Offset distance between marks | depth ÷ sin A |

The shots are the corners of a polygon whose sides touch the circle of
radius r. The calculator checks the clearance along the whole bend with
sharp corners, which is the safe side. It works in one plane, one bend or
one offset. It does not check couplings, straps, springback, or whether
the existing bend really is the radius given.

### Sources and inspection

- Minimum bend radii: NEC Chapter 9 Table 2, the pack's signed tables.
- EMT and rigid outside diameters: Wheatland submittal sheets, in the
  pack's `conduit_od_in` table.
- IMC and PVC outside diameters: believed to match ANSI C80.6 and NEMA
  TC 2, product data in `conduit_od_imc_pvc_in`. Unverified. Read the
  maker's sheet.
- The shot count default (no more than 9 degrees a shot) and the 1.5 shoe
  multiplier are the pack's own choices.

### Verification and unresolved work

The owner's example was worked by hand and checked against the calculator.
No qualified human technical review has been done. On December 18, 2026
the IMC diameters were compared with the Wheatland and Allied tables and
the PVC diameters with the Atkore and JM Eagle tables, and every value
matched. The ANSI and NEMA standards themselves were not read, so the
pack still treats these as unverified product data.
