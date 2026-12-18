---
name: ohmni-conduit-fill
description: Work out with an electrician whether a set of wires fits in a pipe, or the smallest pipe that takes them, by running the Ohmni conduit-fill calculator and showing the worksheet and a to-scale picture. Use when they ask about conduit fill, pipe size, "will these fit," or how many wires a conduit holds.
---

# Conduit fill

## What it answers

Do these wires fit in this pipe. If not, the smallest pipe that takes them. And whether three wires of one size are going to jam in a bend.

## Work it out with them

Talk first. It should feel like working the problem with another electrician, not filling in a form.

1. Ask what they're pulling and into what. Take it the way they say it: "four 500s and a number 3 ground in 3 inch EMT."
2. Ask only for what's missing, one or two things at a time:
   - EMT, rigid, IMC, or PVC? If PVC, schedule 40 or 80. Bare "PVC" is refused.
   - What size pipe, in inches trade size, or do they want the smallest that works?
   - Every wire: size, count, and insulation (THHN, THWN-2, XHHW-2, or bare). Insulation is a must-have on every row. XHHW-2 is fatter in the small sizes. If they don't know the insulation, ask. The calculator refuses a row without it, and you never pick one for them. If they say "THHN or XHHW-2", put both in; it works both and says MARGINAL when they disagree.
   - The ground, every time: "What's the ground, size and bare or insulated?" It goes in as its own row. Every wire in the pipe counts, the grounds too. There is no notes field: anything they tell you that changes the answer goes in as a row or an input, or you tell them the calculator does not count it.
   - Number 8 and larger: "Is any of it compact? It says COMPACT on the jacket or the reel tag." Put `"compact": "no"` or `"compact": "yes"` on the row. Compact is smaller than the table, so a compact row needs `"od_in"`, its outside diameter in inches off the cable sheet. Left unsaid, a run that fails only at the standard size comes back MARGINAL asking this question.
   - A type the pack has no table for (RHW, USE, THW): ask for `"od_in"` off the cable sheet. With it the row runs.
   - Is it a nipple, 24 inches or shorter? A plain yes or no.
3. **For live inputs, read the inputs back and get a yes. For prints, use [drawing studies](../ohmni-field-engineer/SKILL.md#drawing-studies).** "EMT, 3 inch, four 500 THHN and one number 3 THHN. Right?" A misheard size makes a wrong answer look exact.
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate conduit-fill --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools conduit-fill` includes a sample input in `example`.
5. Give the answer first, in one line: "33 percent in 3 inch EMT. It fits. Limit is 40." If it says MARGINAL, lead with the question it asks (read the jacket, is it compact) and offer the smallest pipe that works every way.
6. Show the picture (`sheet.svg` in the new result folder). It is drawn to scale, and each row is listed with its own insulation and area.
7. Walk the worksheet only as far as they want. Each step has the formula and their numbers in it.
8. Say every warning the calculator returned. Do not drop one.
9. Offer the next move: "Want to see it in 2-1/2? Want the derating for five wires? Want aluminum?" Rerunning costs a second.

## If they want to know why

Explain it the way a journeyman explains it to a first-year. A pipe can't be packed solid, because the wire has to be pulled through bends and it has to shed heat. So the rule lets you fill only part of the inside area: a bit over half for one wire, under a third for two, and four tenths for three or more. Two wires get the least because two round wires sit side by side and wedge.

A percent is not the whole test. Two wires side by side need the two diameters added together under the bore, and three need room as a triangle. Two number 1s in a 3/4 nipple come in under 60 percent and still cannot go in. The calculator checks that too.

All wires the same size get one break (believed to match Chapter 9 Table 1 Note 7): when the count that fits comes out 6.8 or 6.9, it rounds up to 7.

Then show them the code: open `src/ohmni_calc/calc_conduit_fill.py`. Their numbers go in at `conduit_fill`, and the fill limit comes from the table in `_limit_percent`.

## What it will not do

- It will not do the math in its head. If the calculator can't run, it says so and stops.
- It will not guess a wire size, a count, or a pipe size they didn't give. More than 1,000 wires is refused as a typo.
- It has diameters for THHN, THWN, THWN-2, XHHW, XHHW-2, and bare stranded wire only. RHW, THW, and other types run fatter and are refused by name unless they give `od_in` off the cable sheet. Compact and solid wire need `od_in` too.
- A typed `od_in` on ordinary wire only counts if it is bigger than the table's. Smaller only counts on compact or solid wire.
- It does not check pulling tension or sidewall pressure. The jam ratio is a warning here; run `pulling-tension` for the pull.
- It will not say the installation passes inspection. It says what the percentage is and what the limit is.
- It does not derate ampacity. That is `wire-derating`.

## In the City of Chicago

When the job is in the city, put `"jurisdiction": "chicago"` in the inputs. A DuPage County town is keyed separately (below), and suburbs in other counties are not keyed. The fill percents and the arithmetic are the same. PVC is limited in Chicago to underground, cinder fill, corrosive and wet locations, and supporting conduit bodies, so a PVC run gets a warning and an answer line with those limits; ask where the pipe runs. ENT and LFNC are not adopted and are refused.

More than nine wires in one pipe on a Chicago run: Chicago allows no more than nine current-carrying wires in a raceway other than a nipple. Ask "How many of these wires carry current? Do not count the grounds, or a neutral that carries only the unbalance." Send `current_carrying`. Not answered is MARGINAL; over nine fails and the wires are split into more pipes.

## In a DuPage County town

Ask which town the job is in, and pass it as `jurisdiction`: "naperville", "lisle", "unincorporated dupage", any case, with or without "village of". A name the pack does not know is refused with the list. The town's amendments do not change the arithmetic. The town's keyed rules are checked against the pipe: a method the town does not allow fails "Wiring method in <Town>", aluminum where the town wants copper fails "Aluminum in <Town>", and a limited pipe gets its limits as an answer line. A rule nobody has read, or one where the town's own code conflicts (Clarendon Hills' amendments, Carol Stream's PVC row, Lisle SE, Bensenville MC in a dwelling), comes back MARGINAL on "Local code in <Town>" with the question to ask the building department; read it to them. The arithmetic runs the 2017 tables for a town on 2017 (Glen Ellyn, Itasca, Naperville before April 1, 2026) and the 2023 tables otherwise; for a town on another edition (2020), or one whose edition is not settled for the job, every item is worked on both the 2017 and the 2023 tables, and where they differ the stricter result is shown and the difference is named on a MARGINAL check, "NEC 2017 and 2023 differ on this job". For unincorporated DuPage, give `permit_date` (the code moves to the 2023 NEC on January 1, 2027).

## Tables it uses

Wire diameters, pipe inside diameters, and the fill limits, all from `src/ohmni_calc/tables.py`. If the worksheet prints "What to confirm on this job," explain which assumptions or references still need job evidence. Chicago's amendments apply only on a Chicago run.
