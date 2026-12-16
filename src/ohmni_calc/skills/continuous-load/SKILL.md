---
name: ohmni-continuous-load
description: Work out with an electrician the smallest breaker for a continuous load, whether a circuit is overloaded under the 125 percent rule, and how many fixtures or loads fit on one circuit, by running the Ohmni continuous-load calculator and showing the worksheet and a picture of the breaker with the 80 percent line. Use when they ask how many lights go on a 20 amp circuit, the 80 percent rule, or sizing a breaker for lighting or other loads that run three hours or more.
---

# Continuous load

## What it answers

The smallest standard breaker for a load that runs three hours or more: 1.25 times the continuous part plus the non-continuous part, rounded up. Whether a given circuit carries it. For identical loads, how many fit on one circuit and how many circuits it takes. And the smallest wire for their breaker when they give one, or for the minimum breaker when they don't, in the 60 C column at 100 amps and under unless the breaker and the gear are marked 75 C, and the 75 C column over 100 amps unless the lug is marked 60 C only, held to the small-wire limits for copper and aluminum. When their breaker is bigger than the minimum, it reports both wires.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what's on the circuit. Take it the way they say it: "42 troffers at 0.35 amps on a 20."
2. Ask only for what's missing, one or two things at a time:
   - How many, and the amps of each, in amps? Or the total continuous amps? The count is a whole number, 1 to 1,000. A count like 45.9 stops the run; ask how many there really are. For fixtures set `lighting` to yes. Prefer `amps_each` at the actual voltage. For identical single-phase drivers, you can instead give `driver_volts` and either `driver_va_each` or `driver_input_watts_each` with `driver_power_factor`. Use the total power factor at that input voltage. Never multiply a rounded current from another worksheet. If they are not sure of the amps ("about 16, could be 18"), use the higher figure. Nothing goes in a note: the calculator refuses notes.
   - Anything on it that does not run three hours at a time? How many amps? `noncontinuous_amps` is a must-have. If they say none, pass 0. Left blank, the calculator stops and asks, because 1 amp more can turn a fit into an overload.
   - What size breaker is the circuit, in amps? The wire is sized for their breaker, not the minimum.
   - What does the circuit feed: one load, more than one outlet, or a feeder to a panel? (`feeds`: "one load", "more than one outlet", or "feeder"; "individual", "multi-outlet", and "panel" also read.) Ask it every time they give a total in amps or a count of one; left off, the calculator stops and asks. A count of two or more is more than one outlet already. One load or a feeder takes any standard rating. A circuit to more than one outlet comes in 15, 20, 30, 40, or 50 amps only: a 25, 35, or 45 there fails, and 30 to 50 amps is MARGINAL because the code limits what it may feed. Above 50 amps a multi-outlet rating is conditional on nonlighting industrial use with qualified maintenance. For known lighting, rule it out. Check every proposed alternative and any next-size-up wire warning. Under the 2023 NEC a 10 amp multi-outlet circuit is allowed but may not feed a receptacle, so a given 10 amp one is MARGINAL with that question, and the calculator never picks 10 amps for more than one outlet; one load can take a 10 amp breaker in 2023.
   - When it has to split and there is a non-continuous load: is that load on every circuit, or does it sit on one of them? (`noncontinuous_on`: "each" or "one"). Not said, the calculator gives both circuit counts and says which is which.
   - Copper or aluminum? Always ask. Left off, the calculator stops and asks: aluminum takes a bigger wire, so it never guesses copper.
   - What does the wire run in? (`wiring_method`): raceway, conduit, EMT, or MC cable; NM, NM-B, Romex, or UF cable; or AC (BX), with "AC in insulation" or "AC out of insulation" if they know. NM and UF are held to the 60 C column whatever the lugs say. Not said, it names the wire both ways when they differ. SE and SER cable are refused; send that to wire-derating.
   - Are the breaker and its enclosure both listed for 100 percent continuous duty? (`rated_100_percent` yes or no). Only yes when the label says so; most are not. Yes counts the continuous load at 100 percent. No keeps the 125 percent. Not said, on one load or a feeder that fits at 100 percent and not at 125 percent, it is MARGINAL until they read the label, at any size. On more than one outlet at 50 amps and under it stays a FAIL, with a line on what a listing would change: a multi-outlet branch circuit out of a panelboard is not a 100 percent assembly. Over 50 amps on more than one outlet it is MARGINAL like a feeder. Ask it on one load, a feeder, or a circuit over 50 amps loaded past 80 percent.
   - Are the breaker and the panel marked 75 C? On 100 amps and under the calculator uses the 60 C column unless they say yes. Say that out loud, and say what wire 75 C lugs would allow. Over 100 amps it uses 75 C on 1/0 and up, but #1 and smaller stays at 60 C unless they say yes, because a terminal made for #14 through #1 is a 60 C terminal on any circuit (110.14(C)(1)(a)). If they read a lug that says 60 C only, pass `terminals_marked_60c_only` and it runs at 60 C on any circuit. The electrician can also give `terminals_marked_75c` as the number on the lug: 60 (or "60C") means marked 60 C only, 75 means marked 75 C. Any other number stops the run and asks.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "42 fixtures, 0.35 amps each, nothing non-continuous, on a 20 amp circuit, copper in EMT, more than one outlet. Right?"
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate continuous-load --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools continuous-load` includes a sample input in `example`.
5. Give the answer first, in one line: "18.4 amps sized. Fits a 20. You can hang 45 on it."
6. Show the picture (`sheet.svg` in the new result folder). The breaker is the bar, the dashed line is 80 percent.
7. Walk the worksheet only as far as they want.
8. **Say where the tables come from.** The worksheet names each table it used. The breaker ratings and wire tables are NEC tables checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017), and the worksheet gives the date. If it prints "TABLE VALUES NOT YET CHECKED," name those tables plainly: they are not checked against a printed code. Never call a value checked that the worksheet does not list as checked.
9. Say every warning the calculator returned. Do not drop one.
10. Offer the next move: "Want to see 48? Want to split it in two? Want the derating for the homerun?"

## In the City of Chicago

When the job is in the city, pass `jurisdiction: "chicago"`. A DuPage County town is keyed separately (below), and suburbs in other counties are not keyed. The breaker, the 125 percent, and the multi-outlet ratings are the same in Chicago. What changes is the wiring method, and it is judged on a check named "Wiring method in Chicago":
- NM, NM-B, Romex: a FAIL unless it is temporary wiring or an extension to knob and tube. Ask which, and pass `chicago_nm_use`: "temporary" or "knob and tube extension". NMS is refused.
- UF and UF-B: Chicago permits four uses only. Ask "Which is this UF: underground or direct burial, single-conductor cable, solar (PV) wiring, or the leads of a heating cable?" Send `chicago_uf_use`: "underground", "single conductor", "pv", "heating cable leads", or "other". "other" fails the check; not answered is MARGINAL.
- MC and AC (BX): allowed only in limited uses (fished into existing finished walls, 25 feet or less between boxes, or short exposed lengths). Say the limits out loud; the verdict does not change.
- ENT and LFNC are not adopted and fail. PVC is limited to underground, wet, and corrosive uses; say so.

## In a DuPage County town

Ask which town the job is in, and pass it as `jurisdiction`: "naperville", "lisle", "unincorporated dupage", any case, with or without "village of". A name the pack does not know is refused with the list. The town's amendments do not change the arithmetic. The town's keyed rules are checked against the wiring method and the material: a method the town does not allow fails "Wiring method in <Town>", aluminum where the town wants copper fails "Aluminum in <Town>", and a limited method gets its limits as an answer line. A rule nobody has read, or one where the town's own code conflicts (Clarendon Hills' amendments, Carol Stream's PVC row, Lisle SE, Bensenville MC in a dwelling), comes back MARGINAL on "Local code in <Town>" with the question to ask the building department; read it to them. The arithmetic runs the 2017 tables for a town on 2017 (Glen Ellyn, Itasca, Naperville before April 1, 2026) and the 2023 tables otherwise; for a town on another edition (2020), or one whose edition is not settled for the job, every item is worked on both the 2017 and the 2023 tables, and where they differ the stricter result is shown and the difference is named on a MARGINAL check, "NEC 2017 and 2023 differ on this job". For unincorporated DuPage, give `permit_date` (the code moves to the 2023 NEC on January 1, 2027).

## If they want to know why

Explain it the way a journeyman explains it to a first-year. A breaker is built to hold its rating for a while, not all day. Load it near the top for hours and it heats up and trips, or it cooks the lugs. So for loads that run three hours or more you size the breaker 25 percent bigger than the load. Same thing said the other way: keep a continuous load at or under 80 percent of the breaker. A 20 amp circuit carries 16 amps of lights all night.

Then show them the code: open `src/ohmni_calc/calc_continuous_load.py`.

## What it will not do

- It will not do the math in its head.
- It will not guess fixture amps. Get input amps, VA, or electrical input watts with a supplied total power factor. Lamp watts alone are insufficient.
- It will not tell them to split when splitting cannot help. If the non-continuous load alone is over the circuit, it says the circuit is too small for that load, and moving continuous loads off will not fix it.
- It will not assume 75 C lugs on 100 amps and under. The electrician has to say they are marked. Over 100 amps it uses 75 C on 1/0 and up, and holds number 1 and smaller to 60 C until they say the lugs are marked 75 C, naming the smaller wire 75 C lugs would allow.
- It does not ask about receptacle circuits. When the wire it picks leans on the next breaker size up, it says so, because a multi-outlet receptacle circuit does not get that.
- It does not derate the wire for heat or bundling. That is `wire-derating`.
- It applies the 100 percent exception only when they say the breaker and its enclosure are both listed for it. It does not size parallel sets.
- It does not check that NM or UF is made in the size it names.
- It will not say the circuit passes inspection.

## Tables it uses

The 1.25 continuous-load factor (believed to match 210.20(A) and 215.3, added by the calculator), standard breaker ratings (believed to match 240.6(A)), the ampacity table (believed to match Table 310.16 in 2023, Table 310.15(B)(16) in 2017), the copper and aluminum small-wire limits (believed to match 240.4(D)), the 60 C terminal rule (believed to match 110.14(C)(1)), and the 800 amp next-size-up limit (believed to match 240.4(B)), in `src/ohmni_calc/tables.py`, plus the number 14 through number 1 60 C terminal sizes (believed to match 110.14(C)(1)(a)) and the multi-outlet branch ratings 15, 20, 30, 40, 50 A, and in 2023 10 A, which never feeds receptacle outlets (believed to match 210.18 and, in 2023, 210.18 Exception No. 2; 210.3 in 2014 and earlier; the limits in 210.23), added by the calculator. The NM and UF 60 C rule is believed to match 334.80 and 340.80, and AC in thermal insulation 320.80(A). All were checked against the printed 2023 NEC (and the printed 2017 NEC, used in a city still on 2017); the worksheet gives the date. Chicago's amendments run as the separate checks above; they do not change these tables.
