# Input Contract: pv-interconnection

This is the whole agreement for the PV interconnection calculator: every input, how it is read, which number sets which answer and why that is the safe side, and the hand cases it has to hit. An input not on this page is refused.

The interconnection rules are believed to match the sections named and are **not yet checked against the printed book** (unsigned entries in `interconnection_common.py`, shared with ess-interconnection, which works the same busbar arithmetic).

## What it covers, and what it refuses

It covers one board's bus with solar backfed through a breaker: the 100 percent rule, the 120 percent rule with the solar at the opposite end, the sum of the breakers, and the center-fed dwelling case. It gives the most solar current the bus takes, and when the solar does not fit, the ways out, each with what the job must check: a smaller main, a supply-side connection, a power control system, another tie-in point, and the sum of the breakers when the load breakers were not given.

It refuses, by name:

- A power control setting over the inverters' own current.
- `service_conductor_amps` on a board that is not the service.
- The opposite-end rule without `center_fed`, and a center-fed board without `dwelling`.

It holds by name, as MARGINAL and never failed: a fit that needs a power control system on the NEC 2017 tables (705.13 arrived in 2020; a 2020 job is worked on both keyed editions and held only on the edition question), a fit by the sum of the breakers with no solar breaker given, a fit by the 120 percent rule with the breaker's end not said, and unkeyed editions the way the pack holds them.

It says on every worksheet: the utility's own interconnection rules, backfeed-suitable and fastened breakers, and that fault current, interrupting ratings and the load calculation behind a smaller main are separate checks.

## The inputs

| Input | What it is | Must-have | How it is read | What it has to agree with |
| --- | --- | --- | --- | --- |
| `busbar_amps` | Bus rating off the label | Yes | Number, 30 to 6000 A | |
| `main_ocpd_amps` | The device protecting the bus | Yes | Number | Over the bus fails before any solar |
| `inverter_output_amps` | Inverter maximum continuous output current | Yes, or `inverter_kw` | Number | |
| `inverter_kw`, `volts`, `phase` | Inverter rating when the amps are not known | Instead of the amps | kW over volts is the light end; x 1.10 the heavy end | |
| `inverters` | How many | No, default 1 | Whole number | |
| `volts`, `phase` | The system | No | Turns amps into kW | Line-to-line |
| `backfeed_at_opposite_end` | Solar breaker at the far end of the bus from the main | No | yes or no. Not said: worked at the far end too. Where only the far end fits and nothing settled rules it out (a center-fed board outside a dwelling does), MARGINAL: it fits only with the solar breaker at the far end (and, with `center_fed` not given and no dwelling said, on a board that is not center-fed outside a dwelling); never FAIL. "no" is a FAIL, and moving the breaker is the first way out where the far end fits | |
| `center_fed` | Center-fed board | With opposite end yes | yes or no | Center-fed in a dwelling: the 120 percent rule with the solar at either end |
| `dwelling` | The building is a dwelling | On a center-fed board | yes or no | Center-fed and not a dwelling: no 120 percent rule. Center-fed and a dwelling: the 120 percent rule at either end |
| `load_breakers_total_amps` | Every load breaker in the board, not the main | No | Number | |
| `solar_breaker_amps` | The backfed breaker | No | Number. Not given: the next standard rating over 125 percent of the solar | At least 125 percent of the solar |
| `is_service_equipment` | The board is the service | No | yes or no | |
| `service_conductor_amps` | Service conductor ampacity | No | Number | Only on the service |
| `pcs_setting_amps` | Power control system current setting | No | Number | At or under the inverters' current |

## Which number sets which answer, and the safe side

- **Solar current.** Inverters x the continuous output current; from kW, the heavy end 1.10 x kW over volts. A power control setting replaces it in the 100 and 120 percent rules (2020 and later).
- **Solar breaker.** At least the next standard rating over 1.25 x the inverters' own current (705.30 in 2020 and 2023). A power control system does not shrink it. Given (`solar_breaker_amps`), it is checked against that and used.
- **100 percent.** main + 1.25 x solar <= bus.
- **120 percent.** main + 1.25 x solar <= 1.2 x bus, with the breaker at the opposite end; on a center-fed board only in a dwelling, and there with the breaker at either end (2017 adds not both ends; believed 705.12(B)(2)(3)(d) in 2017, (B)(3)(4) in 2020, (B)(4) in 2023; worked the same in every edition). Not said, a fit has to hold on the 100 percent rule (or the sum) to pass; one that needs the far end is MARGINAL, naming it, and at the light end of a kW estimate too, so a FAIL holds wherever the breaker lands. "No": the far end is worked as a way out. The rule is `interconnection_common.allows_120`, shared with ess-interconnection.
- **Sum of the breakers.** load breakers + the solar breaker <= bus. Not given, the smallest legal solar breaker is used and a fit is MARGINAL, asking for the breaker. The worksheet names the multiple-sources label.
- **Fits** if any one holds. With a kW estimate it passes clean only at the heavy end; fits at the light end only is MARGINAL asking for the data sheet.
- **Most solar current.** (1.2 x bus or bus - main) / 1.25, with kW when volts and phase are given. Where the far end is open but not settled (not said, or "no"), the far end's figure is given beside it, and the power control and tie-in ways name it too.
- **Smaller main.** The largest standard rating at or under (1.2 x bus or bus) - 1.25 x solar, the solar being the power control setting when one is given (200 A bus and main, 64 A held to 34 A: 240 - 42.5 = 197.5, so 175 A); ess-interconnection works it the same way. Needs a load calculation. Under half the present main, it is called rarely practical.
- **Power control way out.** A setting of (1.2 x bus or bus - main) / 1.25 or less. Under 1 A it says no setting fits (the main alone fills the bus); at or over the inverters' own current it is left out, since it would limit nothing. The battery tool does the same.
- **Supply side, 2020 and 2023 (705.11).** The continuous current of every source on the service against the service conductors; the worksheet works this solar and says to add any source already there. Not given: at 800 A and under the conductors can be one standard rating under the main (240.4(B)), so that is the bound; between that and the main is "probably fits, read the conductor size". On a single-phase service of 400 A or less, or a dwelling, it adds that a service sized by the 83 percent rule (310.12) can be smaller still.
- **Supply side, 2017 (705.12(A)).** The sum of the source overcurrent devices' ratings against the service rating (the main). Both need the utility's approval and its tap rules. The answer line gives only fits or does not fit; the worksheet step gives the edition's sum.

## What the answer and the picture show

The answer leads with whether the load side fits, with the sum that decides it, then the most solar the bus takes, then each way out. The picture is the bus as a bar: the main, then 125 percent of the solar, against the 100 and 120 percent lines.

## Hand cases the calculator has to hit

| # | Job | Answer |
| --- | --- | --- |
| 1 | 800 A bus, 800 A main, 4 inverters x 69.4 A at 208 V three-phase, opposite end yes, not center-fed, service | 277.6 A; 347.0 A. 1,147 A against 960 A: does not fit. Takes 128 A, 46.11 kW. Smaller main 960 - 347 = 613, so 600 A. Supply side: conductors at least 700 A, fits |
| 2 | Case 1 with a power control system at 128 A | 800 + 160 = 960 A, fits. On the NEC 2017 tables: MARGINAL, not in 2017. NEC 2020: worked on both, held on the edition question, not failed |
| 3 | 200 A bus, 200 A main, 32 A at 240 V | 200 + 40 = 240 A against 240 A: fits |
| 4 | Case 3, not at the opposite end | 240 against 200: does not fit. Way out 1: the solar breaker at the far end, 240 against 240. Smaller main 200 - 40 = 160, so 150 A. Room 0 A; 32 A (7.68 kW) at the far end |
| 4a | Case 3, the end not said (and `center_fed` not given) | 240 against 240 at the far end only: MARGINAL, naming the far end and a board not center-fed outside a dwelling. `center_fed` no, or a dwelling: the same without the center-fed words. Center-fed, not a dwelling: 240 against 200, does not fit. 47.5 A: 259.4 over 240 even at the far end, does not fit. Case 7 with the end not said: 950.35 fits 960 at the light end only, MARGINAL |
| 5 | 225 A bus, 200 A main, 32 A, not at the opposite end, load breakers 160 A, solar breaker 40 A | 100 percent 240 > 225. Sum 160 + 40 = 200 <= 225: fits by the sum of the breakers. Without the solar breaker: MARGINAL, asks for it |
| 6 | 200 A bus, 200 A main, 47.5 A | 200 + 59.375 = 259.4 > 240: does not fit. 240 - 59.375 = 180.6, so a 175 A main |
| 7 | 800 A bus and main, 100 kW at 480 V three-phase from kW | 120.28 A light, 132.31 A heavy. 950.35 fits, 965.39 does not: MARGINAL |
| 8 | Case 1, center-fed, not a dwelling | No 120 percent rule: against the 800 A bus, room 0 A; smaller main 450 A |
| 9 | Case 1 with a 1000 A main | The main over the bus fails on its own |
| 10 | 200 A bus and main, 60 A inverter, power control 30 A, not at the opposite end, load breakers 150 A | Solar breaker 60 x 1.25 = 75, so 80 A. 150 + 80 = 230 > 200: does not fit. The bus has (200 - 200) / 1.25 = 0 A of room, so the power control way out says no setting fits rather than suggesting 0 A |
| 11 | NEC 2017, 200 A bus and main, 170 A inverter, 200 A service conductors | Supply side: 1.25 x 170 = 212.5, so a 225 A device, over the 200 A service: does not fit. On 2023: 170 A against 200 A conductors fits |
| 12 | NEC 2017, case 3 center-fed in a dwelling | 240 against 240: fits by the 120 percent rule at one end of a center-fed dwelling board, in 2017 as in 2023; not held |
| 13 | Case 3, center-fed in a dwelling, not at the opposite end | Either end of a center-fed dwelling board takes the 120 percent rule: 240 against 240, fits. Center-fed with `dwelling` not given is refused, asking |

## Review record

- Built from this contract in the December 2026 new technology swarm. Not yet independently reviewed. The rules are believed to match and are not yet checked against the printed book.
