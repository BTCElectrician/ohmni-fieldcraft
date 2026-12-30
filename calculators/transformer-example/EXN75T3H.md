# EXN75T3H — 75 kVA transformer current

**Study sheet based on Schneider Electric’s published data. Check the actual unit nameplate before field use.**

## Calculated current at full rating

- **480 V delta primary:** 90.21 A line current.
- **208Y/120 V secondary:** 208.18 A line current, using 208 V line to line.

Both calculations use 75 kVA and the three-phase line-current equation: VA ÷ (√3 × line-to-line volts). With the same kVA on both sides, the lower-voltage side has the higher calculated current. **These are rated-current calculations, not measured load.**

## Work the math

1. Convert the rating to volt-amperes: **75 kVA × 1,000 = 75,000 VA**.
2. Primary line current: **75 × 1,000 ÷ (√3 × 480) ≈ 90.21 A**.
3. Secondary line current: **75 × 1,000 ÷ (√3 × 208) ≈ 208.18 A**.

A quick check: the secondary voltage is lower, so its line current should be higher for the same kVA. This checks the direction of the result; it does not replace the calculation.

## Check Schneider’s printed primary current

The product data sheet says **“Primary operational current 208\.18 A”**. For 75 kVA at 480 V, the calculated primary line current is **90.21 A**. The printed 208.18 A matches the calculated line current at 208 V on the secondary. That does **not** prove the data sheet means the secondary. Compare the actual nameplate and ask Schneider to clarify the published figure before relying on it.

## Practice the calculation

Try the same three-phase formula with a **fictional** transformer rating or voltage. Keep the real EXN75T3H data separate; changing its numbers makes a new exercise, not a new Schneider specification.

> “Give me 10 fictional transformer-current problems like this. Ask me one at a time, give me a hint if I ask, and check each answer with Fieldcraft before showing the worked math.”

## Manufacturer values used

[Schneider Electric product data sheet, page 1](https://iportal.se.com/Contents/docs/SQD-EXN75T3H_DATASHEET.PDF#page=1) (dated Feb 4, 2020). [Product page](https://www.se.com/us/en/product/EXN75T3H/transformer-dry-type-doe-2016-75kva-3-phase-480v-delta-primary-208y-120v-secondary-20m-150c-rise/).

| Item | Printed on page 1 |
| --- | --- |
| Exact model | EXN75T3H |
| Phase | Phase Three phase |
| Rating | Rated operational power in VA 75 kVA |
| Primary voltage | Primary voltage 480 V delta |
| Secondary voltage | Secondary voltage 208Y/120 V |
| Frequency | Network frequency 60 Hz |

## Before using this on a job

Confirm the actual transformer nameplate, the latest manufacturer information and the project electrical design. This current calculation does not select conductors or overcurrent protection, set taps, establish grounding or show terminal connections.
