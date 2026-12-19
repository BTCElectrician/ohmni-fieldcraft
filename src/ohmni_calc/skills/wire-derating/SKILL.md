---
name: ohmni-wire-derating
description: Work out with an electrician what a wire really carries after ambient temperature and bundling corrections, capped at the terminal rating, the largest breaker it supports, and whether it carries a continuous or non-continuous load on its breaker, or the smallest wire that does, by running the Ohmni wire-derating calculator and showing the worksheet and a bar picture of each step. Use when they ask about derating, more than three current-carrying conductors, hot rooms, rooftop runs, Romex or UF ampacity, the 90 C column, 60 C or 75 C lugs, or "can I put a 20 on this."
---

# Wire derating

## What it answers

Start from the insulation column, correct for the room's heat, adjust for how many current-carrying wires share the pipe, then cap at the terminal rating. That is the usable ampacity. Then the largest standard breaker it supports, held to the small-wire limits for copper and aluminum.

The terminal column follows the circuit rating and the marking on the gear, never the wire size. At 100 amps and under it is 60 C unless the breaker and the gear are marked 75 C. Over 100 amps it is 75 C. A lug marked 60 C only is 60 C on any circuit. The wire is then held to the cooler of its insulation column and the terminal column, so 60 C wire on 75 C lugs is still a 60 C wire.

Given a load, it checks two conditions and the breaker. One: 1.25 times the continuous part plus the non-continuous part fits the wire at the terminal column, before derating. Two: the actual load fits the wire after derating. Then the breaker has to be big enough for the load and small enough to protect the wire. If any of it fails, it finds the smallest wire that passes all of it. Given a breaker and no load, it still checks the breaker against the wire.

The next breaker size up is allowed when the wire's number falls between standard sizes, but not on a multi-outlet receptacle branch circuit. If they don't say, and the next size up is what makes it pass, the answer is MARGINAL and asks.

It works every open question both ways. When the lug marking, the receptacle question, or the B on an NM jacket was not answered, it works the hard answer and the good answer. It passes clean only when the hard answer passes. It fails only when the good answer fails too. In between it is MARGINAL, and the answer leads with the question that settles it.

It reads cable. NM-B and Romex are derated from the 90 C wire inside and then held to the 60 C column (believed to match 334.80). UF and UF-B are 60 C start to finish, dry or wet: 340.80 (2017 and 2023) gives UF the 60 C ampacity and no 90 C start, whatever the wire inside is rated. Plain NM with no B could be old cable with 60 C wire, so it is worked both ways: same answer, it gives it and says so; different answers, MARGINAL asking them to read the jacket. It adds the rooftop sun heat when the pipe or cable sits in the sun under 3/4 inch above the roof (7/8 inch in a city still on 2017), and it drops the bundling factor when the wires share only a nipple 24 inches or shorter.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what they're pulling and where. Take it the way they say it: "six number 12s, THHN, through a mechanical room that hits 104."
2. Ask only for what's missing, one or two things at a time:
   - Copper or aluminum, what size? Both are must-haves.
   - Insulation: the name printed on the wire or the cable jacket, or the column, 60C, 75C, or 90C. A must-have; never pick one for them. Ask: "Is it wire in a pipe, or cable like Romex or UF?" Cable goes in by name (NM-B, NM, Romex, UF-B, UF), never as 90C, because the cable's own 60 C limit only applies when it knows it is cable. THHN is 90 C in dry and damp locations and is not for wet ones. THWN is 75 C wet or dry. THWN-2, XHHW-2, RHW-2, USE-2 are 90 C wet or dry. XHHW and THHW are 90 C dry and 75 C wet. THW, RHW, USE are 75 C. TW and UF are 60 C. NM-B is not for wet locations. A dual-rated name reads every part: THHN/THWN is the THHN 90 C rating dry and the THWN 75 C rating wet; THHN/THWN-2 is read by its THWN-2 rating when wet, 90 C. A name not in its list stops the run and lists the names it has.
   - Wet location: ask on every run, "Is any foot of the run wet: outdoors in a pipe, underground, or in a slab on grade?" Dry and damp are no. Send `wet_location` yes or no; it is a must-have, whatever the insulation. It decides the column of XHHW, THHW, and dual-rated wire, and whether plain THHN may be there at all. THHN alone or NM-B with `wet_location` yes stops the run; ask them to read the whole jacket.
   - Damp location, only for THHW and NM: "Is any foot of it in a damp spot, like a basement wall against the earth, under a canopy, or a barn?" Send `damp_location` yes or no. THHW is 90 C dry only and 75 C damp (Table 310.4(1) in 2023, Table 310.104(A) in 2017); not said, it is worked at 75 C and a job that passes only at 90 C is MARGINAL asking dry or damp. NM is not permitted damp (334.12(B)(4)): `damp_location` is a must-have on an NM run, and yes FAILS the wiring method. Never ask it for any other insulation.
   - Roof: ask every time, "Is any of the run in direct sun on or above a roof?" Send `rooftop_in_sun` yes or no; it is a must-have. On yes, ask how high the bottom of the pipe or cable sits above the roof, in inches, `height_above_roof_in` (lying on the roof is 0). Under 3/4 inch adds 33 C to the outdoor temperature (believed to match 310.15(B)(2), NEC 2023; 7/8 inch and 310.15(B)(3)(c) in a city still on 2017), XHHW-2 exempt. For a roof run, the temperature to ask is the hottest outdoor air.
   - How hot does it get, at the hottest spot on the run, all year? C or F both work (`ambient_c` or `ambient_f`), one or the other, never both. Read it back both ways. Colder than 30 C raises the ampacity, and the calculator warns that this only holds if every foot of the run stays that cold. Colder than 10 C is worked at 10 C, the correction table's coldest row: the square root is not run past it. A 30 F typed as 30 C is the mistake to catch.
   - How many current-carrying wires, a whole count? Grounds don't count. A neutral that carries only unbalance doesn't either. A neutral does count on two hots and a neutral off a three-phase wye, and when the load is mostly computers or LED drivers.
   - More than three: ask "Is the only place they run together a nipple 24 inches or shorter?" Send `nipple` yes or no, or `raceway_length_in` with how long they run together, in inches. A must-have over three wires. 24 inches or shorter takes no bundling factor (believed to match 310.15(C)(1)(b) in 2023, 310.15(B)(3)(a)(2) in 2017).
   - Are the breaker and the gear marked 75 C? On 100 amps and under, and on #1 and smaller wire on any circuit (a terminal made for #14 through #1 is 60 C, 110.14(C)(1)(a)), the calculator works 60 C unless they say yes, and also works 75 C: if the job passes only at 75 C, the answer is MARGINAL and asks them to read the temperature on the lugs at both ends. Say that out loud. Over 100 amps on 1/0 and up it uses 75 C. If they read a lug that says 60 C only, pass `terminals_marked_60c_only` and it runs at 60 C. The electrician can also give `terminals_marked_75c` as the number on the lug: 60 (or "60C") means marked 60 C only, 75 means marked 75 C. Any other number stops the run and asks. If they read the lug as a column, `terminal` takes 60C or 75C. No terminal is 90 C: a 90 there is the wire's insulation, and it stops the run and asks.
   - The load in amps, and whether it runs three hours or more. Mixed load? Get the continuous amps and the rest separately. Never guess which it is; the calculator stops and asks. Give one of `continuous_amps` and `noncontinuous_amps` and the other is a must-have too. Zero is an answer they give; left off is not.
   - A breaker already picked, in amps (`device_amps`)? It checks the wire against it, load or no load. Otherwise it uses the smallest standard breaker for the load.
   - Is it a multi-outlet receptacle circuit for cord-and-plug loads? Those don't get the next breaker size up. Send it as `multi_outlet_receptacle_circuit` yes or no. Not answered, and the next size up is what passes it: MARGINAL. A multi-outlet receptacle circuit is also rated 15, 20, 30, 40 or 50 A: a 10 A device on one fails (NEC 2023 210.18 Exception No. 2; NEC 2017 has no 10 A rating), and not answered with a device under 15 A it is MARGINAL. The largest device it offers for one is never under 15 A.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "Number 12 copper THHN in EMT, 40 C, not on a roof, six current-carrying the whole run, dry, lugs not marked 75, 16 amps of lighting that runs all night. Right?"
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate wire-derating --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools wire-derating` includes a sample input in `example`.
5. Give the answer first, in one line. Read the verdict word on each check: PASS, MARGINAL, or FAIL. Say "it carries it" only when the answer says "carries it" and every check reads PASS: "21.9 amps after derating, 20 at the 60 degree lug, carries it on a 20 amp breaker." A MARGINAL is never a pass. Lead with the question it asks: "Not yet. Read me the temperature on the lugs at both ends. At 75 it carries it; at 60 it does not." If a check failed, lead with the failure, named for what failed: the load, the terminals, or the protection. "A 25 amp breaker is over the 20 this wire allows" is a protection failure. Say it that way.
6. Show the picture (`sheet.svg` in the new result folder). Each bar is one more step down. The shortest one governs. Their breaker is drawn as theirs, and the largest device the wire allows is drawn on its own line. The verdict names the failure.
7. Walk the worksheet only as far as they want.
8. **Say where the tables come from.** The worksheet names each table it used. The ampacity table and the bundling factors are NEC tables checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017), and the worksheet gives the date. If it prints "What to confirm on this job," explain which assumptions or references still need job evidence. Never call a value checked that the worksheet does not list as checked.
9. Say every warning the calculator returned. Do not drop one.
10. Offer the next move: "Want nine wires instead of six? Want number 10? Want to see it with 75 degree lugs?"

## In the City of Chicago

When the job is inside the City of Chicago, pass `"jurisdiction": "chicago"`. A DuPage County town is keyed separately (below), and suburbs in other counties are not keyed. Chicago adopts the 2017 NEC with its own amendments (Title 14E). For this calculator:

- No more than nine current-carrying wires in a raceway other than a nipple (310.15(B)(3)(a) as amended). Ten or more in a longer pipe fails the check "No more than nine current-carrying wires in a raceway in Chicago"; tell them to split them into more pipes. Four to nine use the same 80 and 70 percent.
- NM, NM-B, NMC, and Romex fail "Wiring method in Chicago" unless the use is one of the two Chicago permits. Ask: "Is this temporary wiring, or a limited extension of knob-and-tube in an existing home of three stories or less?" Send `chicago_nm_use` "temporary" or "knob and tube extension". NMS is refused.
- UF and UF-B: Chicago permits four uses only. Ask "Which is this UF: underground or direct burial, single-conductor cable, solar (PV) wiring, or the leads of a heating cable?" Send `chicago_uf_use`: "underground", "single conductor", "pv", "heating cable leads", or "other". "other" fails the check; not answered is MARGINAL. Underground is a wet location, so `wet_location` is yes.

## In a DuPage County town

Ask which town the job is in, and pass it as `jurisdiction`: "naperville", "lisle", "unincorporated dupage", any case, with or without "village of". A name the pack does not know is refused with the list. The town's amendments do not change the arithmetic. The town's keyed rules are checked against the material, the size, and NM or UF named in the insulation: a method the town does not allow fails "Wiring method in <Town>", aluminum where the town wants copper fails "Aluminum in <Town>", and a wire under the town's smallest size fails "Wire size in <Town>" (give `occupancy` as residential or nonresidential where the town splits them, or it is MARGINAL with that question). A rule nobody has read, or one where the town's own code conflicts (Clarendon Hills' amendments, Carol Stream's PVC row, Lisle SE, Bensenville MC in a dwelling), comes back MARGINAL on "Local code in <Town>" with the question to ask the building department; read it to them. The arithmetic runs the 2017 tables for a town on 2017 (Glen Ellyn, Itasca, Naperville before April 1, 2026) and the 2023 tables otherwise; for a town on another edition (2020), or one whose edition is not settled for the job, every item is worked on both the 2017 and the 2023 tables, and where they differ the stricter result is shown and the difference is named on a MARGINAL check, "NEC 2017 and 2023 differ on this job". For unincorporated DuPage, give `permit_date` (the code moves to the 2023 NEC on January 1, 2027).

## If they want to know why

Explain it the way a journeyman explains it to a first-year. Ampacity is how much current a wire carries before its insulation gets too hot. The book number assumes a 30 C room and no more than three wires in the pipe. A hotter room means less room to heat up. More wires in a pipe means they heat each other. So you knock the number down for both. Then the lug: a 75 C lug can't take a wire running at 90 C, so you never use more than the 75 C number at the terminal, even with 90 C wire. You get to use the 90 C column to start the derating, which is why THHN is worth it. Small breakers and the panels they sit in are often only rated 60 C, so on 100 amps and under you use the 60 C number unless the label says 75.

Continuous load gets two looks. At the lug, the wire has to handle 125 percent of the continuous part, because that is where the heat builds up all night. Out in the pipe, the derated wire only has to carry the real load. Whichever is tighter wins.

Then show them the code: open `src/ohmni_calc/calc_wire_derating.py`.

## What it will not do

- It will not do the math in its head.
- It will not guess the wire count, the temperature, or whether the load is continuous.
- It will not let a 15 amp breaker protect a wire good for less than 15. Under 15 amps the next size up is a 10 amp fuse (believed to match 240.6(A)), and no standard breaker is that small, so it says so and fails the protection check.
- It will not assume 75 C lugs on 100 amps and under. The electrician has to say they are marked. Over 100 amps it uses 75 C, and when the wire is number 1 or smaller it reminds them to read the lug, since a small lug can be marked 60 C only.
- It applies the cable 60 C limit only for NM-B, NM, Romex, UF-B, and UF given by name. MC, AC, SE, and other cable types are not in its list. Given a bare column, it cannot know the wire is cable, and it says so.
- It adds no heat but the air temperature they give and the rooftop sun adder: 33 C under 3/4 inch above the roof in 2023, under 7/8 inch in 2017. A pipe past a boiler or a steam line: give the hottest temperature on the run. Chicago's amendments do not change the roof adder.
- It does not apply the 100 percent rated breaker exception, check voltage drop, or size parallel sets.
- It will not say the installation passes inspection.

## Tables it uses

The ampacity table (believed to match Table 310.16 in 2023, Table 310.15(B)(16) in 2017), the bundling factors (believed to match Table 310.15(C)(1) in 2023, Table 310.15(B)(3)(a) in 2017), standard breaker ratings and the fuse-only ratings, 1, 3, 6, 10, and 601 amps in 2017 and 1, 3, 6, and 601 in 2023, where 10 A is a standard breaker rating too (believed to match 240.6(A)), the copper and aluminum small-wire limits (believed to match 240.4(D)), the 60 C terminal rule (believed to match 110.14(C)(1)), and the 800 amp next-size-up limit (believed to match 240.4(B)), in `src/ohmni_calc/tables.py`, plus the number 14 through number 1 60 C terminal sizes (believed to match 110.14(C)(1)(a)) and the 1.25 continuous-load factor (believed to match 210.19(A)(1) and 215.2(A)(1)) both added by the continuous-load calculator, and, added by this calculator: the insulation names by column dry and wet (believed to match Table 310.4(1) in 2023, Table 310.104(A) in 2017), the cable 60 C column (believed to match 334.80 and 340.80), the rooftop sun adder (believed to match 310.15(B)(2) in 2023, 310.15(B)(3)(c) in 2017), and the 24 inch short-raceway rule (believed to match 310.15(C)(1)(b) in 2023, 310.15(B)(3)(a)(2) in 2017). The heat correction is the square-root formula. The tables were checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017); the worksheet gives the date. Chicago's amendments run as the separate checks above; they do not change these tables.
