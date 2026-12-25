---
name: ohmni-pv-interconnection
description: Work out with an electrician whether solar can tie in on the load side of a board (the 100 percent rule, the 120 percent rule with the breaker at the opposite end, the sum of the breakers, center-fed panels), how much solar the board takes, and the ways out when it does not fit (a smaller main, a supply-side tap, a power control system, another tie-in point) with what each needs, by running the Ohmni pv-interconnection calculator. Use when they ask whether a backfed breaker fits, the 120 percent rule, 705.12, a line-side tap, derating the main, or "the 100 kW won't fit on this 800 amp board."
---

# PV interconnection

## What it answers

When solar backfeeds a board through a breaker, the bus can see current from the main and from the solar at once. The load-side rules keep that sum under what the bus is built for:

- **100 percent:** the main plus 125 percent of the inverter current is no more than the bus rating.
- **120 percent:** the same sum is no more than 1.2 times the bus, when the solar breaker sits at the opposite end of the bus from the main, labeled so nobody moves it. Not on a center-fed board outside a dwelling; on a center-fed board in a dwelling the solar may sit at either end, not both.
- **Sum of the breakers:** every load breaker plus the solar breaker, not the main, is no more than the bus. The panel gets a multiple-sources label.

The solar breaker is at least 125 percent of the inverters' own continuous current, next standard size up. A power control system holds the bus current lower but does not shrink that breaker.

(Believed to match 705.12(B) in 2017 and 705.12 in 2020 and 2023.)

It gives the most solar current the board takes, in amps and kW. When it does not fit, it lays out the ways out, each with what the job must check: a smaller main with a load calculation behind it; a supply-side connection with the utility's approval (230.82(6); in 2020 and 2023, 705.11, every source's continuous current against the service conductors; in 2017, 705.12(A), the source devices' ratings against the service rating); a power control system holding the solar to what fits (705.13, from 2020); or another tie-in point.

## Work it out with them

1. Ask what they're tying in and where: "four 25 kW inverters into the 800 amp switchboard."
2. Ask only for what's missing:
   - The bus rating off the label (`busbar_amps`) and the device protecting that bus (`main_ocpd_amps`): the main, or the feeder breaker upstream for a main-lug board.
   - The inverters' maximum continuous output current off the data sheet (`inverter_output_amps`) and how many (`inverters`). With only kW: `inverter_kw`, `volts`, `phase`, and it works both ends.
   - `volts` and `phase` also turn the answer into kW.
   - Solar breaker at the opposite end of the bus from the main (`backfeed_at_opposite_end`)? Not answered, a board that fits only by the 120 percent rule comes back MARGINAL: it fits only with the breaker at the far end. Ask where it lands. "No" is a fail, with moving the breaker as a way out when that would fit. Center-fed (`center_fed`)? A must-have when the solar is at the opposite end. A dwelling (`dwelling`)? A must-have on a center-fed board. Either one missing stops the run and asks.
   - For the sum of the breakers: the total of every load breaker in the board, not the main (`load_breakers_total_amps`), and the solar breaker they will use (`solar_breaker_amps`). Without the breaker, a fit by this rule is MARGINAL until they name it.
   - Is the board the service equipment (`is_service_equipment`), and what are the service conductors good for (`service_conductor_amps`)?
   - A power control system setting (`pcs_setting_amps`)?
3. **Read the inputs back and get a yes.**
4. Write the inputs to a JSON file and run the calculator. Never do the arithmetic yourself.

   From the unzipped Fieldcraft folder, replace `<job folder>` with the private job path outside Fieldcraft. With the installed package, omit `uv run`.

   ```bash
   uv run fieldcraft calculate pv-interconnection --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
   ```

   `uv run fieldcraft tools pv-interconnection` includes a sample input in `example`.
5. Answer first, like a foreman: "The 100 kW doesn't fit load-side on this 800 amp board. 800 plus 347 is 1,147 against 960. The board takes 128 amps, about 46 kW. Here are your options." Then read the ways out.
6. Show the picture: the main and the solar on the bus, the 100 and 120 percent lines.
7. Walk the worksheet as far as they want.
8. **Say where the values come from.** The interconnection rules are believed to match and not yet checked against the printed book; the worksheet says so.
9. Say every warning, especially the utility's own rules: they can stop a job the code allows.
10. Offer the next move: "Want to try a 600 amp main? Split the inverters across two boards? A power control system at 128 amps?"

## Which code applies

Pass `nec_edition` or `jurisdiction`. The section numbers moved from 2017 to 2020 and again in 2023, the supply-side rule changed in 2020, and power control systems are not in 2017; the worksheet names each. On 2017 it holds, as MARGINAL, a fit that needs a power control system. The center-fed dwelling 120 percent case is worked the same on every edition and is not held. Your city may amend Article 705, and the utility has its own interconnection application, size limits and disconnect rules. For how to check both, use the new technology local rules workflow in the Fieldcraft workflows folder (`check-local-rules-new-tech.md`).

## If they want to know why

"A bus bar is rated for so many amps at any point. With the main at the top and the solar at the bottom, the current from each comes in from opposite ends, and no single spot on the bus can see both at full. That's why the code gives you 120 percent with the breaker at the far end. Put the solar breaker right under the main and the bus below it can see both, so you're back to 100 percent."

The code is in `src/ohmni_calc/calc_pv_interconnection.py` and its contract in `src/ohmni_calc/contracts/pv-interconnection.md`.

## What it will not do

- Fault current, the backfed breaker's interrupting rating or series ratings.
- The load calculation that a smaller main needs: run the load calculators.
- Feeder and tap sizing past the tie-in: it names the rule, it does not size them.
- The utility's approval. That is the job's.

## Tables it uses

- `interconnection_busbar_factors`: the 1.25 and 1.2 of the load-side bus rules, shared with ess-interconnection. Believed to match, not yet signed.
- `interconnection_code_sections`: the Article 705 section numbers by edition, shared with ess-interconnection. Believed to match, not yet signed.
- `pv_design_figures`: the pack's 1.10 for inverter current from kW. Not a code value.
- `standard_ocpd`: the pack's checked standard device sizes.
