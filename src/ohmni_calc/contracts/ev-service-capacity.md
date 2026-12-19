# Input Contract: ev-service-capacity

This is the whole agreement for the EV service capacity calculator: every input it takes, what each one has to agree with, and the hand cases it has to hit. An input that is not on this page, or on the load-study contract for the `existing` block, is refused.

## What it covers, and what it does not

How many chargers of one kind fit on a service or feeder that is already there, from measured demand. With no management, with an energy management system at a chosen minimum per charger, and the service the full count would need with no management.

The existing side is `load-study`, run unchanged through `core._run`: its readers, its refusals, its hole and scale rules, its 220.87 method and its limit (the service rating, or the conductor ampacity when lower). This calculator reads back the existing load as load-study counts it (highest phase plus what the meter did not see, x 1.25), the limit, and every check except load-study's own total, which counted the chargers its way. Nothing of load-study is copied. See `contracts/load-study.md`.

Every EV code value is unverified. NEC 2017 and 2023 are keyed; 2020 and 2026 are worked on both, the stricter shown, and held.

It does not do:

- More than one kind of charger. Run `ev-fleet-demand` for a mix on a new feeder.
- Branch circuits, feeders to charger panels, the utility transformer, the neutral, fault current, and any transformer it assumes ahead of the chargers.
- Ground-fault protection of equipment (a 1000 A or larger service disconnect on 480Y/277 V, believed 230.95) and arc energy reduction (1200 A and up, believed 240.87): warned and listed as not checked when the service the full count needs is that large (`ev_large_device_rules`).
- A demand factor without an energy management system.

## The inputs

| Input | What it is | Must-have | How it is read | What it has to agree with |
| --- | --- | --- | --- | --- |
| `existing` | The meter data, in load-study's own names | Yes | passed to load-study as it is | Every load-study rule. `new_load_*` inside it is refused: the chargers are the new load. `phase` and `volts` are read here too, for the chargers |
| `charger` | One charger's plate | Yes | `ev_common.read_charger`, as in `ev-branch-circuit` | Charger volts no more than 1.06 x the service volts. Optional charger `behind_transformer`, yes or no. A charger at one of the system's voltages (within 6 percent) is connected straight to it. One a little under (0.80 to 0.94 of the line-to-line or line-to-neutral voltage, such as 208 on 240) is refused until `behind_transformer` says which: a dual 208/240 plate typed at the wrong voltage would undercount. One at another level (208 on 480) is taken as behind a transformer, said in "Where it sits" with a warning that the transformer is not checked. Through a transformer, a single-phase charger is worked across two service lines and through a delta-wye transformer (1:2:1 on the primary lines), and the higher highest line is kept |
| `chargers_wanted` | How many the owner wants | Yes | whole number, 1 to 2,000 | |
| `min_amps_per_charger` | The least each charger keeps under management | Optional | number, 6 or more | Not over the charger's own input. Left out, the managed count is not worked and the answer says what to give |

## How it works the numbers

1. Each charger: its input in amps (or the locked setting, 2020 and 2023), as VA. In NEC 2023 the larger of 7,200 VA and that (`ev_evse_load_minimum_va`).
2. Spread: three-phase chargers balanced; single-phase ones placed one at a time on the pair of lines (or the phase) carrying least. The line currents are added as phasors at one power factor, and the highest line is taken. A single-phase charger behind a transformer is worked both ways the transformer could be connected: across two lines (a single-phase transformer), and through a delta-wye transformer, where a load on one secondary pair puts VA / (1.732 x V) on two primary lines and twice that on the third. The higher highest line is kept; the two agree when the pairs are balanced.
3. The existing load and the limit from load-study. Room = limit - existing.
4. No management: the most n with existing + 1.25 x highest line of n at or under the limit. The total with the count wanted, and the next standard rating at or over it.
5. Management: setpoint = room / 1.25 (`ev_load_management`). Each charger's share with all charging = setpoint / the highest line current per amp of charging. With a minimum: the total with every charger at the minimum, and the most that fit at it.

## The checks

The count wanted against the limit, no management and managed. Over is a FAIL. A fit on meter data load-study left open is MARGINAL, with load-study's way out: clamps near the peak, 15 minute data, a power factor. Load-study's own checks come back prefixed "Meter data:". A failure stays a failure.

Whether a total still fits when the recorder reads a little under the clamps (inside load-study's 15 percent) turns on that total, so load-study is run once for each verdict, on the EV amps unrounded: with the unmanaged total, with the managed total, and with the setpoint for the counts and the setpoint. Each verdict carries the doubts of its own run. Both figures of a verdict print at the decimals that keep them in the right order.

## What every answer says

The count that fits without management, the count that fits managed, the setpoint and each charger's share, the service the full count needs, how each charger was counted, the existing load, the limit and which limit, load-study's peak, phase, scale, recording and holes, and what was not checked.

## Hand cases the calculator has to hit

Cases 1 to 7 use load-study's own example for `existing`: 30 days of 15 minute kW at 480 V three-phase, power factor 0.85, an 800 A service on 760 A conductors, clamps 430, 445 and 460 A at the peak. Load-study counts 460.04 x 1.25 = 575.05 A existing, shown as 575.1 A; this calculator carries the unrounded figure (575.053) and shows each result to the tenth, so 184.95 A of room. A setpoint is a ceiling: it is cut down to the tenth, never rounded up.

| # | Job | Answer |
| --- | --- | --- |
| 1 | 30 Level 2, 40 A at 208 V, minimum 16 A, NEC 2023 tables | Each 8,320 VA, 17.33 A across two 480 V lines. 30 put 300.22 A on each line: 575.05 + 1.25 x 300.22 = 950.3 A, over 760: FAIL. 13 fit with no management. Managed at 16 A: 120.09 A a line, 575.05 + 150.11 = 725.2 A, all 30 fit (36 would). Setpoint 184.95 / 1.25 = 147.96, 147.9 A at most, about 19.7 A each. Next standard service 1000 A |
| 2 | Case 1, 10 wanted | All 10 fit with no management (13 would): 4, 3, 3 on the pairs, worst line 110.08 A through a delta-wye transformer, 575.05 + 1.25 x 110.08 = 712.7 A |
| 3 | 20 chargers at 32 A, NEC 2023 | 6,656 VA raised to 7,200 VA. 16 fit with no management; 20 total 802.4 A, FAIL; all 20 managed at 16 A, 680.1 A |
| 4 | Case 3 under NEC 2017 | 6,656 VA stands. 18 fit; 20 total 785.2 A, FAIL. Held |
| 5 | 4 DC fast, 62.5 kVA input, 50 kW out, 480 V three-phase, minimum 30 A | 75.2 A each. 1 fits with no management; 4 total 950.9 A, FAIL; all 4 managed at 30 A, 725.1 A |
| 6 | Case 1 on a 600 A service, no conductor limit given | Room 24.95 A. None fit: one charger puts 20.01 A on a line through a delta-wye transformer, 1.25 x 20.01 = 25.0 A, over 24.95. 3 managed at 16 A. Setpoint 19.9 A, about 2.6 A each, under the 6 A a charger needs: not all 30 can charge at once |
| 7 | Case 1 on a 500 A service | No chargers fit: 575.1 A already uses the 500 A rating. Both checks FAIL |
| 8 | Twelve monthly bills on a 60 minute demand, highest 314.5 kW, no clamps, 2 wanted | Load-study raises for the coarse interval and the unmeasured phase split: existing 703.7 A, room 56.28 A. 3 fit, 10 managed. 2 fit, MARGINAL: clamp the three phases at a busy hour, get 15 minute data |
| 9 | Case 1, minimum 50 A | Refused: over the charger's own 40 A |
| 10 | `existing.new_load_amps` given | Refused by name |
| 11 | A 7.2 kW plate, no power factor | Refused: asks for the input power factor or the amps |
| 12 | Case 1 | "Where it sits" names the 208 V chargers as through a transformer on the 480 V system, not checked, with a warning. The 1000 A service the full count needs warns ground-fault protection of equipment (believed 230.95) and lists it as not checked; under 1200 A, no arc energy reduction warning |
| 13 | Case 1 on a 240 V single-phase service, charger at 208 V | Refused: asks whether it is a dual 208/240 plate (give 240 V) or behind a transformer (`behind_transformer` yes) |
| 14 | Case 2 on 712.67 A of conductor | 712.655 A total: "712.65 A against the 712.67 A", PASS by 0.02 A, never "712.7 A against the 712.67 A" |
| 15 | Case 1 with clamps 470, 485 and 500 A (the recorder 9 percent under) | No management FAIL. Managed 723.6 A fits as recorded, 775.1 A at the clamps' scale: MARGINAL. The counts and setpoint MARGINAL. With 5 wanted both verdicts pass and only the counts are MARGINAL |
| 16 | Case 1, 1 wanted | "The 1 charger fits with no management (13 would); it fits managed at 16 A" |
| 17 | Case 15 with 10 wanted on 711.12 A of conductor | 711.108 A fits by 0.012 A as recorded, over at the clamps' scale: MARGINAL (load-study run on 110.1 A, rounded, would have said over and raised no doubt) |

## Review record

Built December 18, 2026. Cases 1 to 13 were run through the calculator and match; cases 14 to 17 were added in the fresh-eyes reviews the same day. The EV code values have not been checked against a printed code.
