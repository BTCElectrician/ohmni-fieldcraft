---
name: ohmni-voltage-drop
description: Work out voltage drop on a feeder or branch circuit with an electrician, the volts left at the load, whether their wire carries the amps, and the smallest copper and aluminum that hold their target, by running the Ohmni voltage-drop calculator and showing the worksheet and a picture of the run. Use when they ask about voltage drop, a long run, whether to upsize for distance, or what the volts will be at the far end.
---

# Voltage drop

## What it answers

How many volts the run eats, what percent that is, what's left at the load, whether their wire carries the amps, and the smallest copper and the smallest aluminum that keep the drop under their target and carry the amps on this run.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what the run is. Take it the way they say it: "200 amps, 250 feet, 3/0 copper in EMT, 480 three-phase."
2. Ask only for what's missing, one or two things at a time:
   - Single-phase or three-phase, and what voltage in volts? On three-phase that is line to line: 208 or 480. A 120 or 277 on three-phase is refused, because it is the line-to-neutral voltage.
   - On a single-phase 240 V run, ask: "Is that load 240 volts only, or are there 120 volt loads on a neutral?" Pass the answer as `neutral_loads` (no or yes). The calculator will not run a 240 V single-phase job without it.
   - If there are 120 V loads, it is a 120/240 three-wire run. Pass `system` as "120/240 3-wire" (split phase and 120/240 read too), `volts` 240, the amps on each leg as `leg_a_amps` and `leg_b_amps`, and the neutral size as `neutral_size`. Do not pass `amps`. Ask: "How many amps on each leg, is the neutral full size, and what power factor is on each leg?" Pass one `power_factor` if both legs are the same, or `leg_a_power_factor` and `leg_b_power_factor`. Each leg is worked from 120 V out on its wire and back on the neutral, and the neutral carries the phasor sum of the leg currents. With the legs at different power factors that is more than the difference of the amps. The worse leg sets the drop, counted against 120 V. A leg with no power factor is worked over 0.20 to 1 on its own, and the neutral's own carries check reads the lugs the same way the phases do.
   - The load in amps. The real load, not the breaker size.
   - One-way length in feet, off the routed path. Rises and drops count. If all they have is the out-and-back total, pass it as `length_round_trip_ft` and the calculator takes half. Never halve it yourself. A length in inches goes in with its unit, like "102 in". Any length over zero runs.
   - Copper or aluminum, size, and how many parallel sets? Parallel sets are 1/0 and larger.
   - Steel pipe, PVC, or aluminum conduit? MC, AC, NM-B (Romex), UF, cable tray, direct burial, and free air are fine too. The cable methods have no column of their own, so they run in the steel column, the worse of the two this pack has, and the worksheet says so. NM and UF are checked in the 60 C column whatever the lugs say. "Cable" alone is a question: ask which kind.
   - Aluminum conduit has its own resistance column in Chapter 9 Table 9, and on big wire it runs over steel. This pack does not carry it. Ask: "Got the book? Read me R for your wire in the aluminum conduit column." Pass it as `aluminum_conduit_r` (and `aluminum_conduit_r_neutral` for a different-size neutral on a 120/240 run). Without it the drop has no top end and the answer is MARGINAL unless it fails at the PVC figure.
   - Power factor as a decimal like 0.85, if they know it. If not, leave it off. Ask it up front. A heater or incandescent load is 1. The calculator works the whole range it accepts, from 0.20 to 1, and says so. It passes clean only when the worst power factor passes, fails only when the best one fails, and is MARGINAL between, asking for it. Never pick one for them. A heater or other resistive load is 1. A motor or a driver has it on the nameplate or the spec sheet.
   - What drop they're holding to, in percent. If they don't say, it uses 3 percent and says so.
   - On a load of 100 amps or under, or on #1 and smaller wire at any load: are the breaker and the gear marked 75 C? If they don't know, leave it off. A wire that carries the load at 75 C and not at 60 C comes back MARGINAL, read the lugs. The calculator has no breaker input, so the load amps decide the 100 A line.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "480 three-phase, 200 amps, 250 feet one way, one set of 3/0 copper, steel pipe. Right?" Watch 3 and 3/0.
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate voltage-drop --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools voltage-drop` includes a sample input in `example`.
5. Give the answer first, in one line: "8.2 volts, 1.7 percent. You've got 472 at the load. Under 3. The 3/0 carries the 200 amps."
6. Show the picture (`sheet.svg` in the new result folder). Source on the left, load on the right, the volts at each end, and the drop as a bar against their target line.
7. Walk the worksheet only as far as they want. Each step has the formula and their numbers in it.
8. Say every check and every warning, and every MARGINAL with the question that clears it. Their own wire is checked against the amps in the terminal column, and a wire that cannot carry them fails even when the drop is fine. Say it that way. A load over the small-conductor limit (15 A on #14, 20 A on #12, 30 A on #10 copper; 15 and 25 A on #12 and #10 aluminum) is MARGINAL: ask whether it is one of the circuits 240.4(G) lists, like a motor, an HVAC unit, or a welder. The "smallest for the drop and the amps" line is plain table ampacity for the amps they gave. It is before the 125 percent for a continuous load and before derating. Send them to `wire-derating` for the size they pick.
9. Offer the next move: "Want it in aluminum? Two sets? What if the run is 400 feet?"

## If they want to know why

Explain it the way a journeyman explains it to a first-year. Wire has resistance. Push current through it and you lose some volts along the way, more the longer the run and the smaller the wire. In a steel pipe there's also reactance from the magnetic field, which matters more on big wire. Power factor decides how much each one counts. When you don't know it, the calculator works every power factor from 0.20 to 1, so the drop never comes out low on a guess and never fails on one either. It works the drop exactly, as phasors, the way the volts really add up. The book's short method in the Table 9 notes is an approximation that can run a little low on a big feeder at low voltage, so it is on the worksheet for checking by hand, and the answer uses the exact figure. Three-phase uses 1.732 because the drop is between two phases. Single-phase uses 2 because the current goes out and comes back.

Then show them the code: open `src/ohmni_calc/calc_voltage_drop.py`. Their numbers go in at the top.

## What it will not do

- It will not do the math in its head. If the calculator can't run, it says so and stops.
- It will not guess a length, a load, or a wire size they didn't give.
- It does not work a 208 V two-leg run off a wye with a neutral. The neutral there does not carry the difference of the legs.
- It does not carry the aluminum conduit resistance column. The electrician reads it from the book.
- It checks plain ampacity in the terminal column and the small-conductor limit, nothing more. The 125 percent for a continuous load, heat, and bundling are `wire-derating`.
- It looks at this one run. The total from the service is what counts at the end, and `one-line-study` adds it up across a whole job.
- It will not say the run passes inspection. The 3 and 5 percent numbers are a recommendation in the book's notes, not a rule, unless their spec makes them one or the job is in the City of Chicago, where they are code.

## In the City of Chicago

When the job is inside the City of Chicago, pass `"jurisdiction": "chicago"`. A DuPage County town is keyed separately (below), and suburbs in other counties are not keyed. What changes:

- Voltage drop is code in Chicago, not advice: 3 percent on a branch circuit or a feeder, 5 percent on the two together (210.19(A) and 215.2(A)(1)(b) as amended). A check named "Chicago voltage drop limit" holds the run to 3 percent whatever target they gave. Their own tighter target still stands, and the smallest sizes are picked at the tighter of the two.
- Ask: "What drop is already on the feeder ahead of this circuit, in percent?" (or on the branch circuit after this feeder). Confirm both percentages refer to the same voltage basis and the path to the farthest applicable outlet. Pass the other run as `upstream_drop_percent`. Check its 3 percent limit and the combined 5 percent limit. With the other run missing, the total stays on hold.
- NM, NM-B, NMC and Romex fail "Wiring method in Chicago" unless they say it is temporary wiring or a knob-and-tube extension. Ask which and pass `chicago_nm_use` as temporary or knob and tube extension. NMS is refused.
- UF and UF-B: Chicago permits four uses only. Ask "Which is this UF: underground or direct burial, single-conductor cable, solar (PV) wiring, or the leads of a heating cable?" Send `chicago_uf_use`: "underground", "single conductor", "pv", "heating cable leads", or "other". "other" fails the check; not answered is MARGINAL.
- PVC, MC, AC and other methods Chicago limits get a warning and an answer line with Chicago's limits. The verdict does not change, because the calculator cannot see where the run goes. ENT is not adopted in Chicago and fails.

## In a DuPage County town

Ask which town the job is in, and pass it as `jurisdiction`: "naperville", "lisle", "unincorporated dupage", any case, with or without "village of". A name the pack does not know is refused with the list. The town's amendments do not change the arithmetic. The town's keyed rules are checked against the raceway or cable, the one-way length, the material and the size: a method the town does not allow fails "Wiring method in <Town>", aluminum where the town wants copper fails "Aluminum in <Town>", and a length over the town's limit fails (Lisle MC 6 ft, Darien flex 6 ft), a limited method gets its limits as an answer line, and a wire under the town's smallest size fails "Wire size in <Town>". A rule nobody has read, or one where the town's own code conflicts (Clarendon Hills' amendments, Carol Stream's PVC row, Lisle SE, Bensenville MC in a dwelling), comes back MARGINAL on "Local code in <Town>" with the question to ask the building department; read it to them. The arithmetic runs the 2017 tables for a town on 2017 (Glen Ellyn, Itasca, Naperville before April 1, 2026) and the 2023 tables otherwise; for a town on another edition (2020), or one whose edition is not settled for the job, every item is worked on both the 2017 and the 2023 tables, and where they differ the stricter result is shown and the difference is named on a MARGINAL check, "NEC 2017 and 2023 differ on this job". In Woodridge the voltage drop is code: 5 percent, feeder and branch circuit together (8-1E-6). The check is "Voltage drop in Woodridge"; ask for the drop on the run ahead of this one and pass `upstream_drop_percent` so the total is checked. For unincorporated DuPage, give `permit_date` (the code moves to the 2023 NEC on January 1, 2027).

## Tables it uses

Resistance and reactance per 1000 feet for copper and aluminum in steel and PVC, with every cable method in the steel column and aluminum conduit on the PVC reactance with its resistance read from their book (believed to match Chapter 9, Table 9; check your book), the small-conductor limits (believed to match 240.4(D)), and the ampacity table in the terminal column (60 C on 100 amps and under unless marked 75 C, 75 C over 100 amps), all from `src/ohmni_calc/tables.py`. If the worksheet prints "What to confirm on this job," explain which assumptions or references still need job evidence. Chicago's amendments apply only on a run marked for the city.
