---
name: ohmni-power
description: Work out amps, kVA, kW, kVAR, volts, or power factor with an electrician from whatever they already know, single-phase or three-phase, by running the Ohmni power calculator and showing the worksheet and a power triangle drawn to scale. Use when they ask "how many amps is this," "what's the kVA," converts kW to amps, reads a nameplate, or checks whether three numbers on a submittal agree.
---

# Power

## What it answers

How many amps a load pulls, how big it is in kVA and kW, and how much of it is kVAR. Give it any workable set (kVA and volts, kW and power factor and volts, amps and volts) and it fills in the rest. If they give more than it needs, it checks that their numbers agree with each other.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what they're looking at. Take it the way they say it: "75 kVA at 208, three-phase, what's that in amps."
2. Ask only for what's missing, one or two things at a time:
   - Single-phase or three-phase? Say it any way they do: 3, "three-phase", "3ph", "single".
   - What voltage, in volts? On three-phase that's line to line. A 120, 127, 277, or 347 on three-phase is the line-to-neutral voltage, and the calculator refuses it. Ask again.
   - What do they know: kVA, kW, amps? Say the unit of each. kVA and MVA, kW and kWh off a bill are easy to mix up. If they have MVA, pass it with the unit, like "1.5 MVA", and the calculator reads it as kVA. kWh off a bill is energy, not power: ask for kW. Do not convert anything yourself.
   - If they give kW, ask what it is: "Is that what it draws, like a heater, a meter reading, or an input rating, or is it a motor's nameplate kW?" A motor's nameplate kW (and its horsepower) is what the shaft puts out, not what it draws. Pass `kw_is` as "input" or "motor output". A bare "nameplate" is refused, because a heater's nameplate is input and a motor's is output.
   - For motor output, ask the efficiency off the nameplate (NEMA NOM EFF), as a decimal like 0.91, and pass it as `efficiency`. Without it the calculator refuses the amps and says why. Then ask for the nameplate amps in place of the kW, or run `motor-circuit` if they are sizing the wire or breaker. A motor in horsepower goes to `motor-circuit`.
   - Power factor as a decimal like 0.85, if they want kW. The nameplate or the submittal has it. "85%" or 85 is refused and asks for 0.85. No power factor, no kW. Amps and kVA don't need it. Anything over 0 and up to 1 is taken; under 0.5 comes back with a warning to read it again.
   - On three-phase, ask whether it is one balanced load (a motor, a three-phase heater, a transformer) or a panel or a mix of one-pole loads. For a panel, ask for the load on each phase off the schedule or a clamp reading: "What's on A, B, and C?" Pass it as `kva_per_phase` like [4, 4, 12], or `kw_per_phase` with the power factor. A phase with nothing on it is 0. Then ask: "Are any two-pole or three-pole loads in those numbers?" and pass `multipole_loads` yes or no. A schedule puts half of a two-pole load on each of its phases, and that load draws 1.155 times its half on its lines. Yes or unknown gives allocation references and upper estimates for equal two-pole splits. Mixed loads can combine below the allocation reference. An unanswered question also reads MARGINAL. No, and each phase is one figure. The amps from a total are the amps on each phase only when the load is balanced, and all of it on one phase is up to 3 times that.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "Three-phase, 208 volts, 75 kVA, power factor 0.85. Right?" 208 and 280 sound alike on a jobsite.
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate power --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   No notes or comments in the JSON. They are refused. Anything that changes the answer goes in as one of the inputs above.

   `uv run fieldcraft tools power` includes a sample input in `example`.
5. Give the answer first, in one line, with its words: "208 amps on each phase if it's balanced. 64 kW, 40 kVAR." On three-phase without the load on each phase, say the "if balanced" every time, and say that all of it on one phase would be up to 3 times that. For one-pole loads to neutral, lead with the highest phase. For a possible multipole split, label the upper estimate and allocation reference separately. Actual line currents and the most heavily loaded line remain unresolved until the connections and load details or measured currents settle them. For driver counts, pass source inputs directly to continuous-load to preserve precision. Say that the kVAR and the angle are a sine-wave triangle: with drives, rectifiers, or LED drivers part of the power factor comes from harmonics, and then the kVAR is not what a capacitor would correct. That is `power-factor-harmonics`.
6. Show the picture (`sheet.svg` in the new result folder). The triangle is to scale: kW along the bottom, kVAR up the side, kVA on the slant.
7. Walk the worksheet only as far as they want. Each step has the formula and their numbers in it.
8. Say every warning and every check that is not a clean pass. Readings within 2 percent of each other are rounding: the calculator carries forward the one that gives more amps, never the lower one they typed, and the worksheet says so. Readings more than 2 percent apart come back MARGINAL: the answer leads with which two fight and builds nothing from them, no amps, kW, kVAR, or triangle they didn't give. If the kW and the power factor they gave would draw two different triangles (98 kW on 100 kVA at a power factor of 1), the amps stand and the kW and kVAR are not worked out, MARGINAL. Help them find which one is off, then run it again with only the numbers they trust.
9. Offer the next move: "Want it at 480? Want to see what correcting to 0.95 does? Want the wire size for it?"

## If they want to know why

Explain it the way a journeyman explains it to a first-year. Volts times amps is what the wire and the transformer have to carry. That's kVA. Not all of it does work. The part that turns a shaft or makes heat is kW. The rest, kVAR, sloshes back and forth to keep motor and ballast magnetics going. Power factor is the share that does work. Three-phase moves the same power on less current per wire, which is where the 1.732 comes from.

Then show them the code: open `src/ohmni_calc/calc_power.py`. It is short. Their numbers go in at the top.

## What it will not do

- It will not do the math in its head. If the calculator can't run, it says so and stops.
- It will not guess a voltage, a phase, or a power factor they didn't give.
- It will not size the wire or the breaker. That's `continuous-load` and `wire-derating`. A continuous load on ordinary gear takes 125 percent; an assembly listed for 100 percent of its rating is the exception, and `continuous-load` handles it. A motor goes to `motor-circuit`, which sizes from the code's motor table, not from these amps.
- It will not tell a sine-wave kVAR from harmonic distortion. With drives, rectifiers, or LED drivers, run `power-factor-harmonics` before sizing a capacitor.
- It will not read a motor's nameplate kW as what it draws without the efficiency.
- It will not take a power factor over 1. If they say "85," they mean 0.85. Ask.

## Tables it uses

None. This one is pure arithmetic, so there's nothing to check against the book.
