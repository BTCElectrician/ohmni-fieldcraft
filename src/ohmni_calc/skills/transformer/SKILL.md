---
name: ohmni-transformer
description: Work out with an electrician the full-load amps, primary and secondary protection, and secondary wire for a dry-type or liquid transformer by running the Ohmni transformer calculator and showing the worksheet and a one-line picture. Use when they ask about transformer breakers, transformer FLA, secondary conductors, "what size breaker for a 75 kVA," or the next standard transformer size for a load.
---

# Transformer

## What it answers

Full-load amps on both sides. The primary device two ways: primary only, or primary with a secondary device. The most the secondary device may be. That is a ceiling, not the device they have to use. The secondary wire, which has to carry the full secondary device rating with no rounding up, and the load at 125 percent when it runs three hours or more. The primary wire each way. Big currents come back as parallel sets, like "2 sets of 600 kcmil." Wire on a breaker of 100 amps or under is sized in the 60 C column unless the breaker and the gear are marked 75 C. And, given a load in kVA, the loading on each winding and the next standard transformer size.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what they're looking at. Take it the way they say it: "75 kVA, 480 to 208, three-phase."
2. Ask only for what's missing, one or two things at a time:
   - kVA, off the nameplate? kVA, not VA. Over 5000 stops the run and asks.
   - Primary volts and secondary volts, line to line? On three-phase that's 480 and 208. If they say 277 or 120 on a three-phase transformer, that's the line-to-neutral voltage, and the calculator stops and asks for the line-to-line number. This covers 1000 volts and under.
   - Three-phase or single-phase?
   - Copper or aluminum? They have to say it. The calculator will not pick copper for them, because aluminum runs bigger.
   - Are the breakers and the gear marked 75 C? Over 100 amps the calculator uses 75 C on 1/0 and up. At 100 amps and under, and on #1 and smaller wire on any device, it uses 60 C unless they say yes (110.14(C)(1)(a)). Say that out loud. If they read a lug that says 60 C only, pass `terminals_marked_60c_only`, and every wire, primary and secondary, is sized at 60 C, over 100 amps too. The electrician can also give `terminals_marked_75c` as the number on the lug: 60 (or "60C") means marked 60 C only, 75 means marked 75 C. Any other number stops the run and asks.
   - Do they know the load in kVA? Then you can give them the next standard size. Pass `load_kva`.
   - On three-phase, check what each number represents. A panel split across poles does not give an actual winding current. For such schedules set `multipole_loads` to yes with the printed `phase_loads_kva`. The winding and load comparisons stay open. When the split is unknown, get the connections first or run the nameplate with no load. For established winding kVA or actual line readings, pass `phase_loads_kva` as three numbers, like [40, 10, 10], or `phase_loads_amps` as three secondary amp readings. Each phase carries a third of the transformer. With only a total, the loading comes back MARGINAL whenever the total is more than one phase's third, because one heavy phase can cook its winding while the total reads fine. If the phase loads and `load_kva` do not add up, it stops and asks which is right.
   - With a load: does it run three hours or more at a time? Pass `load_continuous` yes or no. Continuous load needs wire at 125 percent of its current. Not said, the calculator names the bigger wire and comes back MARGINAL with that question.
   - Did they already pick a secondary breaker or fuse? Pass `secondary_device_amps`. The calculator checks it against the most the table allows and checks the wire against their device. Without it, a wire they give that carries a small enough device but not the biggest one allowed comes back MARGINAL, asking for the device.
   - When the phase loads are not balanced, ask how the transformer is connected, off the nameplate: delta-wye (the usual one) or wye-wye. Pass `connection`. The primary line current depends on it. Not said, the primary wire and breaker are worked at both ends, and a result between them is MARGINAL asking for the connection or a clamp reading on the primary.
   - When they give phase loads, ask: "Is the power factor about the same on all three phases, and what is it?" Equal kVA does not mean equal power factor. Pass one `power_factor` for all three, or `phase_power_factors` as three figures. A figure is lagging unless they say leading; write a leading one as "0.9 leading". Not given, on delta-wye or with the connection not said, the primary line is worked from the least it can be (the two winding currents' difference) up to the most (the two added straight), with the like-power-factor figure shown as the working number, and a result between is MARGINAL asking for the power factors or a primary clamp reading. With no phase loads nothing is asked.
   - With a continuous load and a device they gave: are the breaker and its enclosure listed for 100 percent? Pass `rated_100_percent` yes or no. A device has to carry 125 percent of a continuous load unless it is. No: a short device fails and names the next size. Not said: MARGINAL with that question, at any size. Yes: judged at 100 percent.
   - Is each device a breaker or a fuse? Pass `primary_device_kind` and `secondary_device_kind`: "breaker" or "fuse" ("fused switch", "fusible", "circuit breaker" and the like are read). Fuses have extra small sizes, 1, 3, 6 and 10 amps, and 601. If the kind changes the answer and they did not say, it comes back MARGINAL asking which.
   - Did they already pick a secondary wire, and how many parallel sets? A primary breaker or fuse, in amps? The calculator will check them. Parallel sets have to be 1/0 or bigger, and a smaller wire in parallel fails the check.
   - Do not put facts in a note. Notes are refused. Heat, a roof, or more than three current-carrying wires in a pipe are not counted here; say so and offer wire-derating.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "75 kVA, 480 primary, 208 secondary, three-phase, copper. Right?"
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate transformer --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools transformer` includes a sample input in `example`.
5. Give the answer first, in one line: "90.2 amps primary, 208.2 secondary. Up to a 300 amp secondary breaker, and on a 300 that means 350 kcmil copper, not 300." If the answer has a FAIL or MARGINAL line, say it right after, and ask the question the MARGINAL names. Read the "not checked" line out loud too.
6. Show the picture (`sheet.svg` in the new result folder). Primary on the left, secondary on the right, both schemes written out, and every FAIL and MARGINAL along the bottom.
7. Walk the worksheet only as far as they want. Each step has the formula and their numbers in it.
8. **Say where the tables come from.** The worksheet names each table it used. The NEC tables (protection percents, breaker ratings, ampacity, grounding) were checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017), and the worksheet gives the date. The standard kVA sizes are makers' data and are not checked against a printed code. Whatever the worksheet lists under "TABLE VALUES NOT YET CHECKED," name plainly every time, and tell them to check those against their own book or the nameplate. Never call a value checked that the worksheet does not list as checked.
9. Say every warning the calculator returned. Do not drop one. The big one: the secondary is a new source and needs its own bond and grounding electrode connection. The bond wire from the transformer to its first disconnect is the supply-side bonding jumper. It is sized from the secondary wire, not from the breaker, and it comes out bigger than the ground by breaker size. On parallel sets, say that each set is its own raceway and every conductor has to match in size, length, and termination. And say the 10 foot and 25 foot secondary length rules are not checked.
10. Offer the next move: "Want it with aluminum? Want to see 112.5? Want me to size the bond off that 350 kcmil secondary?" For the bond, run grounding with `bonding_for` set to "transformer secondary", plus `secondary_conductor_size`, `secondary_sets`, `secondary_material`, and `material` for the bond wire. The warning on the worksheet hands you those numbers. If the sets are in more than one raceway, ask how many and give `raceways`. Never size this bond with the ground by breaker size. Rerunning costs a second.

## If they want to know why

Explain it the way a journeyman explains it to a first-year. A transformer pulls a big slug of current the instant you close on it. A primary breaker set tight at 125 percent can trip on that inrush. So the rule gives you a choice. Protect the primary only, at 125 percent, and you're done with the transformer. Or put a device on the secondary too, and then the primary can go as high as 250 percent, which rides through inrush.

The secondary wire is the trap. On a normal feeder you can round the breaker up to the next size above the wire. Not here. The secondary wire has to carry the whole secondary breaker rating. That's why 260 amps of load on a 300 amp breaker needs 350 kcmil and not 300. Small wire gets one more limit: #14 copper on no more than 15 amps, #12 on 20, #10 on 30. The calculator holds the secondary to that too, leaning safe.

Then show them the code: open `src/ohmni_calc/calc_transformer.py`. Their numbers go in at the top.

## What it will not do

- It will not do the math in its head. If the calculator can't run, it says so and stops.
- It will not guess the kVA, a voltage, or the phase they didn't give.
- It will not size the neutral, the system bonding jumper, or the grounding electrode conductor. The supply-side bonding jumper is sized by grounding, from the secondary wire.
- It will not take line-to-neutral volts on a three-phase transformer, or pick copper when they didn't say.
- It does not check the secondary length rules, the 10 foot and 25 foot conditions. It sizes the wire to the device.
- It does not count heat or bundling. Every wire is in the table at 30 C with three current-carrying wires in the pipe. Run wire-derating for a hot room, a roof, or a full pipe.
- It does not split a 120/240 single-phase secondary into its two halves.
- It reads no notes. A fact that changes the answer goes in as an input, or it is not counted.
- It will not assume 75 C lugs on 100 amps and under. The electrician has to say they are marked.
- It does not size the raceways or the grounds for parallel sets. Run conduit-fill and grounding.
- It will not say the installation passes inspection or is ready to energize.

## In the City of Chicago

When the job is in the City of Chicago, pass `jurisdiction` "chicago". The breaker and wire numbers do not change: Chicago adopts the transformer protection rules as written. What changes is one requirement Chicago adds, and the answer says it: the primary needs a lockable disconnect in sight of the transformer, visible and not more than 50 feet away (450.14 as amended). The calculator cannot see the disconnect, so ask them where it is and say it out loud. It also says Chicago revises the grounding electrode conductor table (Table 250.66, with conduit sizes) and puts every grounding electrode conductor in rigid, IMC or EMT (250.64(B) as amended). This calculator does not size that conductor. A DuPage County town is keyed separately (below), and suburbs in other counties are not keyed.

## In a DuPage County town

Ask which town the job is in, and pass it as `jurisdiction`: "naperville", "lisle", "unincorporated dupage", any case, with or without "village of". A name the pack does not know is refused with the list. The town's amendments do not change the arithmetic. The town's keyed rules are checked against the secondary conductors' material and size: a method the town does not allow fails "Wiring method in <Town>", aluminum where the town wants copper fails "Aluminum in <Town>", and a wire under the town's smallest size fails "Wire size in <Town>". A rule nobody has read, or one where the town's own code conflicts (Clarendon Hills' amendments, Carol Stream's PVC row, Lisle SE, Bensenville MC in a dwelling), comes back MARGINAL on "Local code in <Town>" with the question to ask the building department; read it to them. The arithmetic runs the 2017 tables for a town on 2017 (Glen Ellyn, Itasca, Naperville before April 1, 2026) and the 2023 tables otherwise; for a town on another edition (2020), or one whose edition is not settled for the job, every item is worked on both the 2017 and the 2023 tables, and where they differ the stricter result is shown and the difference is named on a MARGINAL check, "NEC 2017 and 2023 differ on this job". For unincorporated DuPage, give `permit_date` (the code moves to the 2023 NEC on January 1, 2027).

## Tables it uses

The transformer protection percents (believed to match Table 450.3(B)), standard breaker ratings and the extra fuse-only ratings (believed to match 240.6(A)), the 125 percent continuous-load rule (believed to match 215.2(A)(1) and 215.3), the ampacity table (believed to match Table 310.16 in 2023, Table 310.15(B)(16) in 2017), the copper and aluminum small-wire limits (believed to match 240.4(D)), held on both primary and secondary wire, the 60 C terminal rule (believed to match 110.14(C)(1)), the smallest wire allowed in parallel (believed to match 310.10(H)), and common transformer kVA sizes from makers' catalogs, all in `src/ohmni_calc/tables.py` or added by the calculator. The NEC tables were checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017); the makers' figures were not checked against a printed code. The worksheet says which; say so out loud. Chicago's amendments apply only on a run with jurisdiction "chicago".
