# Rolling offset geometry

**Work the example, then ask your agent to change the numbers.**

**5 in true offset · 10 in ideal travel.** This is geometry only.

## What are we finding?

First combine the perpendicular rise and sideways offset into one true offset. Then find the ideal sloped centerline distance between two equal-angle bends.

## Numbers to use

- Rise: **3 in**; sideways offset: **4 in**. These are perpendicular centerline changes.
- Bend angle used for the ideal geometry: **30°**.

## Work the math

1. True offset: **√(3² + 4²) = 5 in**. This is the diagonal across the rise and sideways offset, not either one alone.
2. Centerline travel: **5 ÷ sin(30°) = 10 in** along the ideal diagonal between bends.

## What does that answer mean?

The three views show direction only; they are not to scale. Travel is not a conduit cut length, a first mark, or the spacing for a particular bender. Check radius, take-up, springback, straight length, and obstructions before laying out a field bend.

## Try the next one

Keep the rise and sideways offset, change only the bend angle to another supported angle, and predict whether travel gets longer or shorter. Ask your agent to run it and explain why.

## Ask for ten practice problems

> “Give me 10 new fictional problems like this. Ask me one at a time, give me a hint if I ask, and check each answer with Fieldcraft before you show the worked math.”

## Where the numbers came from

- fictional training dimensions

## Complete calculation record

The worked steps above may round values. The fields below preserve the supplied inputs and returned values; null means not supplied or not determined.
- Method: V03\.rolling\-offset\-geometry; version: 1\.1\.0.
- 40\-digit Decimal HALF\_EVEN; numeric results rounded to six decimal places; decisions use unrounded arithmetic\.
- Input SHA-256: 20bf2b36556d042c73439ef9798d74edd9b4ae25aee73fe9dac3e2b0ab4258fa.
- Engineering use is not approved; qualified technical review is pending.

### Inputs

- scenario\_id: &quot;fictional\-offset\-01&quot;
- rise\_in: &quot;3&quot;
- lateral\_in: &quot;4&quot;
- bend\_angle\_deg: 30
- dimension\_source\_ref: &quot;fictional training dimensions&quot;

### Returned values

- true\_offset\_in: &quot;5\.000000&quot;
- centerline\_travel\_in: &quot;10\.000000&quot;
- rise\_in: &quot;3\.000000&quot;
- lateral\_in: &quot;4\.000000&quot;
- bend\_angle\_deg: &quot;30&quot;

### Reference versions

- No catalog reference version used.

### Limits

- Orthogonal rise and lateral are supplied centerline offsets; bend angles are ideal\.
- Ideal diagonal centerline travel is true offset divided by sin\(bend angle\); it is not a device\-specific bend mark\.
- Views are schematic and not dimensioned bend marks or proof of a field route\.
- Bender radius, take\-up, springback, available straight length and obstruction clearance are not calculated\.
