---
name: ohmni-power-factor-harmonics
description: Work out with an electrician the capacitor kVAR to raise power factor and the current it saves, or the THD, K-factor, and wye neutral current from a list of measured harmonics, by running the Ohmni power-factor-harmonics calculator and showing the worksheet and a picture (power triangles or a harmonic bar chart). Use when they ask about power factor correction, capacitor banks, kVAR, harmonics, THD, K-rated transformers, or hot neutrals.
---

# Power factor and harmonics

## What it answers

Two tools in one.

- **Correction.** kW, the power factor now, and the one they want give the capacitor kVAR the target needs, kVA and amps before and at the target, and the least ampacity for the capacitor's wire. Give it a bank size and its rated voltage and it works out what that bank really delivers at their voltage, where the power factor and the amps land with it, and sizes the wire to that bank. The headline is what their bank does; the target is labeled as the target. Power factor is taken as lagging.
- **Harmonics.** The 3rd through 15th harmonic percents give THD, K-factor, the smallest common K rating that covers it, and the neutral current on a wye from the triplens. Give it phase amps and the neutral's ampacity and it checks the neutral against its own ampacity.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask which one: fixing power factor, or looking at harmonics.
2. Ask only for what's missing, one or two things at a time:
   - Correction: kW of real load, power factor now and power factor wanted (written like 0.85; 85 is refused and asked again; "0.8 lagging" reads, and a leading power factor is refused because a capacitor only makes it worse), volts line to line (277 or 120 on three-phase is refused as line to neutral), single or three-phase.
   - Correction, always: "Are drives, rectifiers, UPS units or LED drivers a large part of this load?" (`nonlinear_share`, yes or no). A yes holds the answer at MARGINAL until they get a power quality reading of displacement power factor and current THD and the bank maker's word on a detuned bank, because a capacitor fixes displacement power factor only.
   - Correction, always: "Where does the capacitor tie in, at the bus or on a motor's circuit?" (`bank_connects_at`, in their words). Motor words mean a motor circuit: "motor", "starter", "MCC bucket", "load side of the overloads", "at the motor", "motor terminals", "motor disconnect". Bus words mean the bus: "bus", "switchboard", "panel bus", "MCC bus", "main", "feeder". A bare "MCC" or anything else is asked again: the bus or that motor's bucket? At a motor: "What is the ampacity of that motor's circuit wires?" (`motor_wire_ampacity_amps`). The capacitor wire is then at least one third of it. If they give that ampacity on a bus job, the floor is applied anyway; it only raises the wire.
   - If they have a bank picked: its kVAR (`bank_kvar`) and "What voltage is the bank rated, off its nameplate?" (`bank_rated_volts`, must-have with a bank). A 600 V bank on 480 V gives only 64 percent of its kVAR. A bank rated more than 10 percent under the system voltage fails; a little under is MARGINAL until the maker says it runs there.
   - Harmonics: the percent of the fundamental for the 3rd, 5th, 7th, 9th, 11th, 13th and 15th off the power quality meter. A zero is a reading; say it. Any of those missing holds the K and neutral checks at MARGINAL and names the orders to read. Percent like 30. "0.4%" with the sign reads as 0.4 percent; a bare 0.4 when every reading is under 1 is refused with both readings offered, so ask which the meter shows. The fundamental is 100 or left out; anything else is refused. "3rd" and "5th" are read as 3 and 5.
   - Harmonics, always ask: "What total current THD does the meter display?" (`thd_measured_percent`) and "What is the highest harmonic order the meter reads?" (`meter_highest_order`; the 50th is used when they do not know, and a step says so). The orders above the 15th were not read one by one, and a drive's 17th and 19th can push the K-factor over a rating. The meter's total bounds them: the calculator puts the unread remainder at the highest order for the K-factor and at the triplens for the neutral. Without the total THD, the K and neutral checks stay MARGINAL. A total smaller than the listed orders add up to is refused; read both off the same screen again. If a check comes back MARGINAL with the total given, the fix is reading the orders above the 15th off the meter's spectrum screen, or the meter's real highest order.
   - Harmonics, always: the same nonlinear question (`nonlinear_share`). It decides whether the neutral counts as a current-carrying conductor when they derate.
   - Harmonics: phase amps (`phase_amps`) for the neutral in amps, and "What is the neutral's usable ampacity after derating?" (`neutral_ampacity_amps`) to check it. Without the ampacity the neutral is MARGINAL. Transformer K rating if they want it checked.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "100 kW at 0.75 lagging, want 0.95, 480 three-phase, no drives to speak of, bank on the switchboard bus. Right?"
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself. Set `"tool"` to `"correction"` or `"harmonics"`.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate power-factor-harmonics --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools power-factor-harmonics` includes a correction input in `example`. With a bank add `"bank_kvar": 60, "bank_rated_volts": 480`. For harmonics: `{"tool": "harmonics", "nonlinear_share": "yes", "phase_amps": 100, "neutral_ampacity_amps": 115, "thd_measured_percent": 37.7, "meter_highest_order": 50, "harmonics": [{"order": 3, "percent": 30}, {"order": 5, "percent": 20}, {"order": 7, "percent": 10}, {"order": 9, "percent": 5}, {"order": 11, "percent": 0}, {"order": 13, "percent": 0}, {"order": 15, "percent": 0}]}`. No notes or comments go in the file; the calculator refuses them.
5. Give the answer first, in one line. Any FAILED or MARGINAL line goes first, and a MARGINAL leads with the reading that clears it. Then: "55.3 kVAR to reach 0.95. Feeder drops from 160 amps to 127 at the target." With a bank, say what their bank does: "Your 20 kVAR bank gets you to 0.826 and 146 amps. The target needs 55.3." Or: "THD 37.7 percent, K of 3.07, neutral 85 amps on a 100 amp phase." Say what the capacitor wire was sized to, and the "not checked" line.
6. Show the picture (`sheet.svg` in the new result folder).
7. Walk the worksheet only as far as they want.
8. **Say where the tables come from.** The capacitor wire percent is an NEC value checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017), and the worksheet gives the date. The K ratings (makers' catalogs) and the capacitor voltage limit (IEEE 18) are not checked against a printed code. The worksheet lists those under "TABLE VALUES NOT YET CHECKED." Name them plainly, and tell them to check them in their own book or catalog. Never call a value checked that the worksheet does not list as checked.
9. Say every warning the calculator returned. Do not drop one. Capacitors and harmonics together can resonate; say so.
10. Offer the next move: "Want to see a 50 kVAR bank? Want the harmonics on that same bus first?"

## If they want to know why

Explain it the way a journeyman explains it to a first-year. Motors need current to build their magnetic field, and that current does no work. It still rides the wires and the transformer. Power factor is how much of the current does real work. A capacitor supplies that magnetizing current right at the load, so the feeder doesn't have to. Same kW, fewer amps.

Harmonics are current at multiples of 60 hertz, from drives, computers, and LED drivers. On a wye, the 3rd, 9th, and 15th do not cancel in the neutral. They add. Three phases of 3rd harmonic stack up, so the neutral can carry more than a phase wire. K-factor tells the transformer how much extra heat those harmonics make.

Then show them the code: open `src/ohmni_calc/calc_power_factor_harmonics.py`.

## What it will not do

- It will not do the math in its head.
- It will not guess a power factor or a harmonic spectrum. They come off a meter.
- It will not read a percent as a decimal, or a decimal as a percent. It asks.
- It gives the capacitor wire's ampacity floor only. It does not size the bank's breaker or fuse, set a motor's overload with a capacitor on it, design a filter, or study resonance.
- It does not correct a leading power factor, and it does not split true power factor from displacement power factor. With drives on the bus it says so and holds at MARGINAL.
- It does not derate the neutral. It tells them when the neutral counts, and checks the neutral against the ampacity they give.
- It will not say anything about the utility bill.

## Tables it uses

The capacitor wire percent and the one-third motor floor (believed to match 460.8(A)), the 110 percent capacitor voltage limit (believed to match IEEE 18), and the common K ratings from makers' catalogs, added by the calculator to `src/ohmni_calc/tables.py` at import. Everything else is trigonometry and the sums above. The capacitor wire percent was checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017); the K ratings and the IEEE 18 limit were not checked against a printed source. Say which is which out loud. Chicago's amendments are not applied.
