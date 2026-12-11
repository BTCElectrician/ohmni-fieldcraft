# Learning note

- Date: 2026-09-09
- Job (if applicable): Warehouse Phase 1 — Receiving and Cold Storage
- Source(s): [inbox/nameplate-mock.txt](inbox/nameplate-mock.txt) — an
  **invented mock transcript**, not a real photo. No real accessible image
  was supplied for this worked example, so nothing here is presented as
  photo-verified.

## What is visibly legible

- Manufacturer: "Fictional Gear Co." (as stated in the mock transcript)
- Model: "FG-208-42"
- Voltage: "208Y/120V 3PH 4W"
- A listing mark is present but its text is illegible in the mock

## Interpretation

- This appears to be a panel or gear nameplate stating a 208Y/120V,
  three-phase, four-wire system — consistent with
  [panel-schedule-input.csv](panel-schedule-input.csv)'s stated
  `voltage_system`.

## Unresolved / unknown

- The main amperage rating: the mock states it is unreadable due to
  corrosion. It is recorded as `unreadable` in the panel schedule, not
  guessed from the model number or a similar unit.
- Which standard the illegible listing mark actually references.

## Practice variation

If the corroded digits had instead read "225" clearly, would that change
which breaker positions could safely be treated as spare capacity? (Answer
this from the panel schedule's stated bus rating, not from the amperage
alone — the bus rating in this example is also `unknown`, so the honest
answer is: not yet, more information is needed either way.)

## Method status

`proposed` — this worked example itself is a demonstration, not a
field-reviewed reading method. Saving this note did not change or train any
underlying AI model.
