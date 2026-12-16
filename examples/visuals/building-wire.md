# Raceway area

**Work the example, then ask your agent to change the numbers.**

**10.26% occupied area.** Check the applicable limit separately.

## What are we finding?

The percentage of the raceway's inside cross-sectional area occupied by the stated round cables. This is an area calculation, not a permitted fill percentage or a pulling plan.

## Numbers to use

- Raceway inside diameter: **0\.824 in** (fictional raceway A).
- 4 × Southwire 22968278 · 12 AWG, outside diameter **0\.132 in** each.

## Work the math

1. A round cross-section has area **π × diameter² ÷ 4**. Add the area of every cable. The checked cable total is **0.054739 in²**.
2. For the raceway, **π × 0\.824² ÷ 4 = 0.533267 in²**.
3. Using the unrounded areas, **cable area ÷ raceway area × 100 ≈ 10.26%** of the inside area. The areas printed above are rounded, so dividing their last displayed digits may differ slightly.

Check it another way: **4 × (0\.132 ÷ 0\.824)² × 100 ≈ 10.26%**. The π and ÷ 4 cancel in the ratio.

## What does that answer mean?

It describes occupied *area*, not how the cables lie in the raceway or whether they can be pulled.
No applicable fill limit was established for this practice raceway and wiring method. Do not call the result code-compliant.

## Try the next one

Keep the exact cable and raceway; change only the cable count. Predict whether the occupied percentage rises in the same proportion. Ask your agent to run it and show the new steps.

## Ask for ten practice problems

> “Give me 10 new fictional problems like this. Ask me one at a time, give me a hint if I ask, and check each answer with Fieldcraft before you show the worked math.”

## Where the numbers came from

- fictional training measurement; not a published raceway size
- [Reference document](https://cabletechsupport.southwire.com/en/cablespec/download_cable/?cable=50024&country=US) — PDF page 2 Table 1, 12 AWG 19 strands, Approx\. OD; page 3 Stock Code Colors, 12 \(19\) green 229682; exact sales part 22968278 on product page

## Complete calculation record

The worked steps above may round values. The fields below preserve the supplied inputs and returned values; null means not supplied or not determined.
- Method: V01\.conduit\-area; version: 1\.1\.0.
- 40\-digit Decimal HALF\_EVEN; numeric results rounded to six decimal places; decisions use unrounded arithmetic\.
- Input SHA-256: b23e8e01f63395fd3335931cc124c4a38fdc93b0d554c98975fa6265d08aedc2.
- Engineering use is not approved; qualified technical review is pending.

### Inputs

- scenario\_id: &quot;fictional\-wire\-01&quot;
- raceway\_label: &quot;fictional raceway A&quot;
- raceway\_inner\_diameter\_in: &quot;0\.824&quot;
- raceway\_source\_ref: &quot;fictional training measurement; not a published raceway size&quot;
- groups: \[\{&quot;label&quot;: &quot;Southwire 22968278 \\u00b7 12 AWG&quot;, &quot;count&quot;: 4, &quot;diameter\_in&quot;: null, &quot;product\_id&quot;: &quot;southwire\-22968278\-spec10003&quot;, &quot;source\_ref&quot;: null\}\]
- allowed\_fill\_percent: null
- rule\_source\_ref: null

### Returned values

- occupied\_area\_in2: &quot;0\.054739&quot;
- raceway\_area\_in2: &quot;0\.533267&quot;
- fill\_percent: &quot;10\.264869&quot;
- individual\_fits\_inner\_diameter: true
- allowed\_fill\_percent: null
- within\_supplied\_limit: null

### Reference versions

- southwire\-22968278\-spec10003: visual\-cables\.v1/1\.000\.041/54edb4dc340fd7b4e22605fd6dbf68bd06c41ac7dbca8f10a9b3e46689a2a828

### Limits

- Area ratio uses supplied raceway inner diameter and supplied or exact\-product nominal outer diameters\.
- A manufacturer nominal diameter is not a measured maximum; verify product and raceway data\.
- Circles are schematic; no packing, pull tension, bend count, raceway material, or installation approval\.
- Governing edition, amendments, fill allowance and communications\-cable rules require job\-specific review\.
- No allowed fill percent was supplied; compliance comparison withheld\.
