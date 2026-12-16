# Raceway area

**Work the example, then ask your agent to change the numbers.**

**44.34% occupied area.** Check the applicable limit separately.

## What are we finding?

The percentage of the raceway's inside cross-sectional area occupied by the stated round cables. This is an area calculation, not a permitted fill percentage or a pulling plan.

## Numbers to use

- Raceway inside diameter: **0\.824 in** (fictional raceway A).
- 6 × Belden 2412 0061000 · Cat 6\+, outside diameter **0\.224 in** each.

## Work the math

1. A round cross-section has area **π × diameter² ÷ 4**. Add the area of every cable. The checked cable total is **0.236449 in²**.
2. For the raceway, **π × 0\.824² ÷ 4 = 0.533267 in²**.
3. Using the unrounded areas, **cable area ÷ raceway area × 100 ≈ 44.34%** of the inside area. The areas printed above are rounded, so dividing their last displayed digits may differ slightly.

Check it another way: **6 × (0\.224 ÷ 0\.824)² × 100 ≈ 44.34%**. The π and ÷ 4 cancel in the ratio.

## What does that answer mean?

It describes occupied *area*, not how the cables lie in the raceway or whether they can be pulled.
No applicable fill limit was established for this practice raceway and wiring method. Do not call the result code-compliant.

## Try the next one

Keep the exact cable and raceway; change only the cable count. Predict whether the occupied percentage rises in the same proportion. Ask your agent to run it and show the new steps.

## Ask for ten practice problems

> “Give me 10 new fictional problems like this. Ask me one at a time, give me a hint if I ask, and check each answer with Fieldcraft before you show the worked math.”

## Where the numbers came from

- fictional training measurement; not a published raceway size
- [Reference document](https://catalog.belden.com/techdata/EN/2412_techdata.pdf) — page 1, Construction Details / Overall Cable Diameter; page 3, Variants

## Complete calculation record

The worked steps above may round values. The fields below preserve the supplied inputs and returned values; null means not supplied or not determined.
- Method: V01\.conduit\-area; version: 1\.1\.0.
- 40\-digit Decimal HALF\_EVEN; numeric results rounded to six decimal places; decisions use unrounded arithmetic\.
- Input SHA-256: 2b7c4ccf23602bf6842ba8e992a79bbdcff2e3579b2cf68d79b3008ea248c414.
- Engineering use is not approved; qualified technical review is pending.

### Inputs

- scenario\_id: &quot;fictional\-data\-01&quot;
- raceway\_label: &quot;fictional raceway A&quot;
- raceway\_inner\_diameter\_in: &quot;0\.824&quot;
- raceway\_source\_ref: &quot;fictional training measurement; not a published raceway size&quot;
- groups: \[\{&quot;label&quot;: &quot;Belden 2412 0061000 \\u00b7 Cat 6\+&quot;, &quot;count&quot;: 6, &quot;diameter\_in&quot;: null, &quot;product\_id&quot;: &quot;belden\-2412\-0061000\-rev\-0\.790&quot;, &quot;source\_ref&quot;: null\}\]
- allowed\_fill\_percent: null
- rule\_source\_ref: null

### Returned values

- occupied\_area\_in2: &quot;0\.236449&quot;
- raceway\_area\_in2: &quot;0\.533267&quot;
- fill\_percent: &quot;44\.339712&quot;
- individual\_fits\_inner\_diameter: true
- allowed\_fill\_percent: null
- within\_supplied\_limit: null

### Reference versions

- belden\-2412\-0061000\-rev\-0\.790: visual\-cables\.v1/0\.790/54edb4dc340fd7b4e22605fd6dbf68bd06c41ac7dbca8f10a9b3e46689a2a828

### Limits

- Area ratio uses supplied raceway inner diameter and supplied or exact\-product nominal outer diameters\.
- A manufacturer nominal diameter is not a measured maximum; verify product and raceway data\.
- Circles are schematic; no packing, pull tension, bend count, raceway material, or installation approval\.
- Governing edition, amendments, fill allowance and communications\-cable rules require job\-specific review\.
- No allowed fill percent was supplied; compliance comparison withheld\.
