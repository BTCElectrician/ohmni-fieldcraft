# Input Contract: ess-interconnection

This is the whole agreement for the solar-and-battery interconnection calculator: every input it takes, what each has to agree with, how the bus is worked, which number sets which answer and why that is the safe side, and the hand cases it has to hit. The calculator does what is written here and nothing else. An input that is not on this page is refused.

It works the load-side bus rules of Article 705 (705.12(B)(2)(3) in NEC 2017; 705.12(B)(3) in NEC 2020; 705.12(B) in NEC 2023), the supply-side limit (705.12(A) in 2017; 705.11 in 2020 and 2023), the power control system rule (705.13, NEC 2020 and later), the output-circuit 125 percent (705.60(B) in 2017; 705.28 in 2020 and 2023), and the backup panel a multimode inverter feeds (710.15 for its stand-alone output). **Every section pointer and value on this page is believed to match the printed code and has not been checked against it.** The tables carry that status on every worksheet, and the run holds its code conclusions whenever an edition is named, as the pack does for every unchecked table.

## What it covers, and what it refuses

It covers one panelboard or switchboard bus with one or more inverters backfed onto it: solar, battery (energy storage), or hybrid (multimode, doing both). Each is counted by its rated maximum continuous output current, the figure on its nameplate. It covers a supply-side tap ahead of the service disconnect in place of the bus, and the backup (critical loads) panel a hybrid inverter feeds from its backup output.

It refuses, by name and with a plain reason:

- A connection on a feeder or a tap (705.12(B)(2)(1) and (2) in 2017; 705.12(B)(1) and (2) in 2020; 705.12(A) in 2023). The feeder rules are not the bus rules. Work the bus the feeder lands in.
- An output current given as power ("40 kW"). The rule counts the inverter's rated output current; kW divided by volts runs a little low.
- A `pcs_amps` with no source row controlled by it, a source row marked controlled with no `pcs_amps`, and a `pcs_amps` over the output of the inverters it controls (a setting over their output limits nothing).
- A load-side run with no `center_fed` (rule 16: a center-fed board outside a dwelling does not get the 120 percent option, so it is never assumed).
- `service_amps`, `service_conductor_ampacity_amps` or `supply_side_ocpd_amps` on a load-side run (they are read only on the supply side).
- A `sum_of_breakers_amps` smaller than the source breakers it has to include.
- A backup-panel `solar_at_opposite_end` with no `solar_output_amps`.

Notes and comments in the input, and any name that starts with an underscore, are refused, as for every contract calculator.

## The inputs

| Input | What it is | Must-have | How it is read | What it has to agree with |
| --- | --- | --- | --- | --- |
| `busbar_amps` | The bus rating of the board the sources land in | Yes | Number, 30 to 6,000 | |
| `main_amps` | The breaker or fuse that protects the bus: the main, or for a main-lug board the device upstream | Yes | Number, 15 to 6,000 | Over the bus is a FAIL on "Bus protected at its rating", worked on |
| `connection` | load side or supply side | No | Words: load side, load, bus, panel, backfed breaker; supply side, supply, line side, service tap. Feeder words are refused | Not given: load side, said as a step. The load side is the check that can stop a job |
| `sources` | One row per group of identical inverters | Yes | A list. Each row: `kind`, `output_amps`, `count`, optional `name`, `breaker_amps`, `pcs_controlled` | See "Source rows" |
| `sources_at_opposite_end` | The source breakers sit at the far end of the bus from the main | No | `core.yes_no` | Not given: the 120 percent option is not counted, said as a step, and a job that fits only by it is MARGINAL |
| `center_fed` | A center-fed board (the main in the middle of the bus) | Yes, on the load side | `core.yes_no` | A center-fed board counts 120 percent only in a dwelling (705.12(B)(2)(3)(d) in 2017; (B)(3)(4) in 2020; (B)(4) in 2023), so it is asked, never assumed |
| `dwelling_unit` | Whether a center-fed board is in a dwelling unit | No | `core.yes_no` | Not given on a center-fed board: no, said as a step. No is the side that does not count 120 percent |
| `pcs_amps` | The power control system's current setting at this bus | No | Number, 1 to 6,000 | Needs at least one row with `pcs_controlled` yes, and every row answered. Over the controlled inverters' output: refused |
| `sum_of_breakers_amps` | Every breaker in the board except the main, source breakers included | No | Number | At least the source breakers given |
| `service_amps`, `service_conductor_ampacity_amps`, `supply_side_ocpd_amps` | The service rating, the service conductors' ampacity, and the source disconnect's fuse or breaker at the tap | Yes, on the supply side only | Numbers | Refused on the load side |
| `backup_panel` | The critical loads panel a hybrid inverter feeds | No | A set: `busbar_amps`, `main_amps`, `inverter_backup_amps` (must-have), optional `pass_through_amps`, `solar_output_amps`, `solar_at_opposite_end` | See "Backup panel" |

### Source rows

- `kind`: solar (pv, photovoltaic), battery (storage, ess, energy storage), or hybrid (multimode). The kind labels the row and the picture and decides whether the battery-disconnect warning prints. It never changes the arithmetic (rule 18): every kind counts the same.
- `output_amps`: the inverter's rated maximum continuous output current, 1 to 2,000 A. A figure with kW in it is refused.
- `count`: how many identical inverters, a whole number 1 to 200. A must-have: a missing count leans low.
- `breaker_amps`: the breaker or fuse each inverter lands on. Checked to be at least 125 percent of its output (705.60(B) in 2017; the overcurrent device rule, 705.30, in 2020 and 2023). Over three times 125 percent of the output (and 30 A or more) is MARGINAL, asking whether the output was given in kW.
- `pcs_controlled`: yes or no, a must-have on every row when `pcs_amps` is given.

## How the bus is worked

1. **Counted current.** Every row: output x count. All together at 125 percent: `full = 1.25 x total output`. This is the figure that counts in every edition when there is no power control system.
2. **Power control system (PCS).** NEC 2020 and later let the setting count in place of the inverters it controls. In the bus options this pack counts the setting at 125 percent, the same as an inverter's output current: `counted = 1.25 x uncontrolled + 1.25 x pcs_amps`. That is the safe side and matches the solar busbar check; it is believed to match 705.13 and 705.12(B), check your book. The power control section's own method, which works from the bus's monitored current, can allow more; the worksheet says so in a warning and leaves it to the engineer's design. NEC 2017 has no PCS rule: the code figure is `full`, and a job that fits only with the PCS credited (at 125 percent) is MARGINAL, asking for the inspector's acceptance in writing.
3. **The options, each against the counted figure (heavy end in 2020 and later, `full` in 2017):**
   - 100 percent: main + counted <= bus.
   - 120 percent: main + counted <= 1.2 x bus, only with the source breakers at the far end, or on a center-fed board in a dwelling with the sources at either end (2017 adds not both ends), whatever `sources_at_opposite_end` says. A center-fed board outside a dwelling does not get it at all, and the options line says so. The arithmetic is the solar busbar check's, from one shared helper (`interconnection_common.py`): bus x 1.2 against main + 1.25 x inverter current.
   - Sum: `sum_of_breakers_amps` <= bus, when given. The sum uses breaker ratings, so a PCS does not change it.
4. **"Sources on the bus".** PASS when any counted option fits. MARGINAL when it fits only with an NEC 2017 PCS credit, or only by the 120 percent option with the breakers' position not said. FAIL otherwise, naming the amps over and, if the sum option was not worked, asking for the sum.
5. **"Bus protected at its rating".** Main <= bus, every run.

Equal to a line is a fit (the code's "shall not exceed").

### Ways out

When the bus does not fit cleanly, the answer lists ways out, each worked on `full` so it reads the same in every edition (except the smaller main when a PCS setting is given, below), and each worked only on the options the board allows: against 1.2 x bus where the 120 percent option is open (breakers moved to the far end, or a center-fed dwelling board), against the bus alone on a center-fed board outside a dwelling.

- Move the source breakers to the far end, when that alone makes the 120 percent option fit (never on a center-fed board).
- Lower the main: the largest standard rating at or under limit - full, when it is under the present main, "if a load calculation shows the building fits under it." With a PCS setting given, limit - (1.25 x uncontrolled + 1.25 x pcs_amps) in every edition, "with the power control system at its setting", the same reading as pv-interconnection (200 A bus and main, 64 A held to 34 A: 240 - 42.5 = 197.5, so 175 A).
- A PCS setting of (limit - main) / 1.25 or less (NEC 2020 and later; on 2017 only with the inspector's acceptance). When that is under 1 A: "the main alone fills 120 percent (or 100 percent) of the bus." When it is at or over the inverters' full output it is left out: a setting that high limits nothing (the same reason a setting over the controlled output is refused), so on a solar-only board with the breakers in the wrong place the way out is moving them, not a PCS.
- A bigger bus: the next common bus rating at or over (main + full) / 1.2, or (main + full) on the 100 percent option (and at least the main).
- A supply-side tap, with its own checks and the utility's approval.
- The sum option, when no sum was given.

## Supply side

The bus does not carry the sources. The worksheet says so and skips the bus options.

- NEC 2017 (705.12(A)): the source disconnect's rating <= the service rating.
- NEC 2020 and 2023 (705.11): the sources' continuous output current (the PCS setting where it controls them) <= the service conductors' ampacity.
- Every edition: the source disconnect >= 1.25 x the source output counted.

The tap conductors, the disconnect's distance from the tap, the connection method the gear maker allows, and the utility's approval are warnings, not checks.

## Backup panel

A multimode (hybrid) inverter feeds a critical loads panel from its backup output. With the grid up, the loads draw through the inverter's pass-through; with the grid down, from the inverter's own output.

- "Backup panel bus protected at its rating": its breaker <= its bus.
- "Backup breaker carries the inverter's backup output": breaker >= 1.25 x `inverter_backup_amps`.
- "Backup breaker within the inverter's pass-through", when `pass_through_amps` is given: breaker <= pass-through. Not given: a warning to read the largest breaker the manual allows.
- "Solar in the backup panel", when `solar_output_amps` is given: breaker + 1.25 x solar <= bus, or <= 1.2 x bus with the solar breaker at the far end. Position not said and fits only at 120 percent: MARGINAL.
- A warning that the panel may carry less than its calculated load but must start and run its largest single load (710.15, which 706.16(F) in NEC 2023 points a stand-alone-capable ESS output to); that some inspectors read a grid-tied battery's backup as optional standby under Article 702 instead, where an automatic transfer has to carry the whole load it picks up unless an energy management system limits it (North Carolina's fire marshal office wrote this reading in 2024); and that a 120 V-only output cannot carry multiwire branch circuits. Point to ess-backup for the loads.

## Warnings every run gives

The battery disconnect and its edition's section (706.7 in 2017; 706.15 in 2020 and 2023) and the installation checklist; backfed breakers suitable for backfeed, and fastened in place unless backfed from a listed interactive inverter (705.12(B)(5) in 2017, 705.12(D) and (E) in 2020, 705.30(D) and (E) in 2023, 408.36(D)); the 120 percent and sum labels; every bus between the inverters and the utility gets the same check; a hybrid inverter's breaker carries backup load with the grid up; grid charging is a load; local, fire marshal and utility rules. On a City of Chicago run, Chicago's added-load rule (110.12(D), added by Chicago), which names energy storage.

## Hand cases the calculator has to hit

Unless said: an 800 A bus, an 800 A main, not center fed, source breakers at the far end, two solar inverters at 48 A on 60 A breakers, one battery inverter at 60 A on an 80 A breaker. A crew would agree with each verdict.

1. **The example.** Output 48 x 2 + 60 = 156 A. 1.25 x 156 = 195 A. 100 percent: 800 + 195 = 995 A against 800, over by 195. 120 percent: 995 against 1.2 x 800 = 960, over by 35. FAIL. Ways out: main down to the largest standard size at or under 960 - 195 = 765, so 700 A; PCS at (960 - 800) / 1.25 = 128 A; a bus at least 995 / 1.2 = 829.2 A, so 1,000 A; a supply-side tap; give the sum. The breakers: 1.25 x 48 = 60 on 60 A, PASS; 1.25 x 60 = 75 on 80 A, PASS. The battery is what pushed it over: case 2.
2. **Solar only.** 96 A, 1.25 x 96 = 120 A. 800 + 120 = 920 against 960. PASS by 120 percent.
3. **PCS 128 A on all three (2023).** 1.25 x 128 = 160; 800 + 160 = 960 against 960, at the line: PASS. On an NEC 2017 job: full 995 does not fit; with the PCS credited, 960, it would: MARGINAL, inspector's acceptance.
4. **PCS 140 A on all three (2023).** 1.25 x 140 = 175: 975 against 960, over by 15. FAIL. The ways out still name 128 A, and a 700 A main worked on the setting (960 - 175 = 785). A PCS at 200 A (over the 156 A of output it controls) is refused.
5. **PCS 20 A on the battery only (2023).** 1.25 x 96 + 1.25 x 20 = 120 + 25 = 145. 945 against 960. PASS.
6. **Solar only, breaker position not said.** 920 fits 960 only at the far end; 920 against 800 does not. MARGINAL: look where the breakers are. Ways out lead with moving them.
7. **Solar only, breakers not at the far end.** FAIL, 920 against 800, over by 120. First way out: move them to the far end. No PCS way out: (960 - 800) / 1.25 = 128 A is over the 96 A of output, so a setting would limit nothing (cases 6 and 7).
8. **The sum option.** A 400 A bus, 400 A main, battery 40 A on 50 A, solar 40 A on 50 A, every breaker but the main adds to 350 A. 1.25 x 80 = 100; 500 against 480 at 120 percent, over by 20. Sum: 350 against 400. PASS by the sum option.
9. **Supply side.** 800 A service, 800 A of service conductor, 200 A source disconnect, the three inverters. 2023: 156 A of output against 800 A of conductor, PASS; 200 against 1.25 x 156 = 195, PASS. 2017: 200 A disconnect against the 800 A service, PASS.
10. **Hybrid with a backup panel.** A 225 A bus, 200 A main, one hybrid at 48 A on a 60 A breaker, far end: 1.25 x 48 = 60; 260 against 270, PASS. Backup panel: 200 A bus, 200 A breaker, 48 A backup output, 200 A pass-through, 32 A of solar in it at the far end. 200 <= 200 PASS; 200 >= 1.25 x 48 = 60 PASS; 200 <= 200 pass-through PASS; 200 + 1.25 x 32 = 240 against 1.2 x 200 = 240, PASS at the line.
11. **Battery breaker too small.** The example with the battery on a 60 A breaker: 60 < 75. FAIL on the battery breaker, and the bus still FAILs.
12. **Bus not protected.** The example with a 1,000 A main on the 800 A bus: FAIL on "Bus protected at its rating", and the bus fails by every option (1,195 against 960).
13. **Center fed not said.** A 200 A bus, 200 A main, one 32 A battery inverter at the far end, `center_fed` not given: refused, asking whether the board is center fed. Given no: 1.25 x 32 = 40; 240 against 240, PASS by 120 percent.
14. **Center fed, not a dwelling.** A 400 A bus, 400 A main, center fed, not a dwelling, one 40 A inverter: 1.25 x 40 = 50; 450 against 400 (the 120 percent option is not allowed). FAIL. Ways out on the 100 percent option only: a main of 400 - 50 = 350 A or less, so 350 A; no PCS setting fits (the main alone fills 100 percent of the bus); a bus of at least 450 A, so 600 A; never "move the breakers to the far end."
