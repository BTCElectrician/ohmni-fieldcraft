# Input Contract: ev-fleet-demand

This is the whole agreement for the EV fleet demand calculator: every input it takes, what each one has to agree with, and the hand cases it has to hit. An input that is not on this page is refused.

## What it covers, and what it does not

A feeder and transformer for a site of chargers, several groups of Level 2 and DC fast, with no management and with an energy management system holding the site to its setpoint. It checks an existing transformer if given, and the setpoint against the energy the fleet needs each night if given.

No demand factor is taken without an energy management system. With one, its setpoint is the EV load, and that is the only diversity. Every EV code value is unverified. NEC 2017 and 2023 are keyed; a 2020 or 2026 job is worked on both, the stricter shown, and held.

It does not do: branch circuits (`ev-branch-circuit`), voltage drop, derating, fault current, harmonics, a K-rated transformer, the transformer margin, the utility's rules.

## The inputs

| Input | What it is | Must-have | How it is read | What it has to agree with |
| --- | --- | --- | --- | --- |
| `phase`, `volts` | The feeder or transformer secondary | Yes | `phase_of`, `line_to_line` | 100 to 600 V |
| `charger_groups` | One entry per kind | Yes, at least one | list | Each: `name` (optional), `count` 1 to 2,000, and a charger's plate as in `ev-branch-circuit`, with optional `behind_transformer`. A charger at one of the system's voltages (within 6 percent) is connected straight to it. One a little under (0.80 to 0.94 of the line-to-line or line-to-neutral voltage, such as 208 on 240) is refused until `behind_transformer` says which: a dual 208/240 plate typed at the wrong voltage would undercount. One at another level (208 on 480) is taken as behind a transformer, said in "Where it sits" with a warning that the transformer is not checked |
| `other_load_amps` | Anything else on the feeder, amps on its heaviest line | Yes, zero allowed | number | Never assumed zero |
| `other_load_continuous` | Whether it runs 3 hours or more | Yes when other load is over zero | yes/no | |
| `management` | Energy management setpoint | Optional | one of `setpoint_amps`, `setpoint_kva`, `setpoint_kw` with `setpoint_power_factor` | A setpoint at or over every charger in full limits nothing: a warning, and the managed case equals the unmanaged one |
| `material` | cu or al | Yes | `tables.mat` | |
| `terminals_75c` | Gear marked 75 C | Optional | yes/no | |
| `largest_wire_size` | The largest conductor the tool may pick | Optional | a size, 1/0 to 1000 kcmil | Unsaid, 600 kcmil (`ev_common_wire_sizes`, this pack's choice, not code). Under 1/0 or outside the table is refused, naming what is allowed |
| `transformer_kva` | A transformer already there | Optional | number | |
| `energy_needed_kwh`, `charging_window_hours` | The night's energy into the vehicles and the hours on the chargers | Optional, together | numbers | One without the other is refused |

## How it works the numbers

1. Each group as in `ev-service-capacity`: input VA (7,200 VA floor in 2023, locked setting in 2020 and 2023), single-phase chargers spread over the lines, phasor sum, highest line. Single-phase chargers behind a transformer are worked across two lines and through a delta-wye transformer, and the higher highest line is kept.
2. Managed: the setpoint in amps, from kVA x 1000 / (1.732 x V), or kW / pf the same way.
3. Feeder, each case: least device and wire = 1.25 x (EV + other continuous) + other noncontinuous (215.2(A)(1)(a), 215.3). Next standard device. Smallest wire at the terminal column the device protects, from the common sizes up to `largest_wire_size` (600 kcmil unless the job allows bigger; this pack's choice, not code): one conductor if one at or under that size does it, else the fewest parallel sets of 1/0 and up, then the smallest size in them. When a size over the limit would take fewer sets, one step names it. When nothing under the limit does it in 12 sets, the run is refused, saying the limit is why and how to allow bigger.
4. Transformer, each case: 1.732 x V x (EV + other) / 1000, three-phase, or V x I / 1000; then the first size in `transformer_kva_standard` at or over it.
5. Energy: kWh / hours, against the EV load in kVA. The line kVA per kW into the vehicles is the larger of the pack's 1.10 floor (`ev_fleet_energy`) and the worst input kVA / output kW among the groups that give an output, never under 1.10; a step and the check say which was used and why. A group with no output given rests on the floor, and the charger maker's efficiency and power factor have to confirm it. At or over that figure x the kW passes; between 1.0 and that figure is MARGINAL until the charger maker's efficiency and power factor settle it; under 1.0 fails. The kWh over the hours is average power: a warning says it takes every vehicle as plugged in the whole time with no taper.

## The checks

An existing transformer under the load of the case that runs (managed if there is management) fails. Energy as above.

## What every answer says

Both cases side by side, the feeder device and wire for each, the transformer load and size for each, the chargers counted, the EV load, that no demand factor was taken, and what was not checked. A feeder device of 1000 A or more on 480Y/277 V brings a ground-fault protection warning (believed 215.10), and 1200 A or more an arc energy reduction warning (believed 240.87); both go on the not-checked line (`ev_large_device_rules`).

The energy check is on the safe side both ways. It uses what each charger draws at its own input, never the 7,200 VA floor, which is a counting rule and not power. Without management the chargers can take their VA added in full, not 1.732 x volts x the highest line, which overstates an unbalanced site. With management they get the full VA cut back by (setpoint - other load) / the chargers' highest line in full: the setpoint is taken as watching the whole feeder. The feeder and transformer take it the other way, the other load on top of the setpoint, and a warning says both. When there is no other load, `other_load_continuous` is shown on a step and changes nothing.

## Hand cases the calculator has to hit

| # | Job | Answer |
| --- | --- | --- |
| 1 | 480 V three-phase. 4 DC fast at 165 kVA in, 150 kW out; 24 Level 2 at 40 A, 208 V. 30 A other, continuous. Copper, 75 C. Setpoint 600 A. 3,600 kWh over 10 hours | DC fast 660,000 / (1.732 x 480) = 793.9 A; Level 2 8 on each pair, 240.2 A a line; EV 1,034.0 A. Feeder 1.25 x 1,064.0 = 1,330.0 A: 1600 A, 4 sets of 600 kcmil copper (600 kcmil is 420 A at 75 C; 3 x 420 = 1,260 is short of the 1600 A device, 4 x 420 = 1,680 carries it; 3 sets of 1000 kcmil if bigger is allowed). Transformer 884.6 kVA: 1,000 kVA. Managed 1.25 x 630 = 787.5 A: 800 A, 2 sets of 600 kcmil; 523.8 kVA: 750 kVA. Energy: 859.7 kVA in full x (600 - 30) / 1,034.0 = 473.9 kVA against 360 kW, over 396: passes. GFPE and arc energy reduction warnings on the 1600 A feeder |
| 2 | Case 1, no management, no energy check | 1600 A feeder, 884.6 kVA only |
| 3 | Case 1 with a 500 kVA transformer | FAIL: 523.8 kVA managed is over 500 |
| 4 | Case 1, setpoint 300 kVA | 360.8 A managed: 500 A feeder, 2 sets of 250 kcmil copper (2 x 255 = 510 A; one 800 kcmil if bigger is allowed); 324.9 kVA. Energy FAIL: 859.68 x (360.84 - 30) / 1,034.03 = 275.1 kVA against 360 kW, short by 84.9 kW |
| 5 | Case 1 in aluminum, no other load | 1,292.5 A: 1600 A, 5 sets of 600 kcmil aluminum (5 x 340 = 1,700 A); 859.7 kVA. Managed 750.0 A: 800 A, 3 sets of 350 kcmil aluminum (3 x 250 = 750 A, the 800 A device the next size up); 498.8 kVA, the next size 500 kVA |
| 6 | 240 V single-phase, 10 Level 2 at 32 A, no other load | 320 A; 1.25 x 320 = 400 A: 400 A, 600 kcmil copper; 240 x 320 / 1000 = 76.8 kVA: 100 kVA |
| 7 | 208 V three-phase, 12 Level 2 at 40 A, setpoint 200 A | 277.1 A in full: 346.4 A, 350 A feeder, 99.8 kVA, 112.5 kVA. Managed 250 A, 72.1 kVA, 75 kVA |
| 8 | DC fast with 150 kW out and 140 kVA in | Refused: the output is over the input |
| 9 | `other_load_amps` missing | Refused: asks for it, zero if nothing |
| 10 | kWh without hours | Refused: give them together |
| 11 | 240 V single-phase, 10 Level 2 at 40 A typed at 208 V | Refused: asks dual plate or transformer. At 240 V: 400.0 A in full. At 208 V with `behind_transformer` yes: 346.7 A, 450 A feeder, 83.2 kVA, with the transformer warning |
| 12 | Case 1 with no other load, `other_load_continuous` yes and no | Same answer both ways; an "Other load" step shows 0 A |
| 13 | Case 1, `largest_wire_size` 1000 kcmil | 1600 A, 3 sets of 1000 kcmil copper (3 x 545 = 1,635 A) |
| 14 | Case 1 with 20 DC fast chargers, no management | Refused: no conductor up to 600 kcmil does it in 12 sets; allow bigger with `largest_wire_size`. With 1000 kcmil allowed: 12 sets of 900 kcmil copper |
| 15 | `largest_wire_size` #2, or 1250 | Refused, naming 1/0 to 1000 kcmil |
| 13 | Case 1, no management | Energy: 660,000 + 24 x 8,320 = 859.7 kVA, the VA added, not 1.732 x 480 x the highest line |
| 14 | 208 V three-phase, 12 Level 2 at 16 A, no management, 450 kWh over 10 hours | Each counts 7,200 VA in the feeder but draws 3,328 VA: 39.9 kVA against 45 kW, FAIL. Managed at 100 A for 300 kWh: 39.9 x 100 / 110.9 = 36 kVA |
| 15 | 480 V single-phase, 30 Level 2 at 80 A | 3000 A feeder: arc energy reduction warning; no ground-fault protection warning, which is for a wye system |
| 16 | Case 1 with the DC fast at 180 kVA in, and 4,100 kWh | 180 / 150 = 1.200, over the 1.10 floor, so 1.200 is used. 919.7 x (600 - 30) / 1,106.2 = 473.9 kVA against 410 kW: over 410 but short of 410 x 1.200 = 492.0 kVA, MARGINAL (at the flat 1.10 it was 451 kVA and passed) |
| 17 | Case 1 with the DC fast at 160 kVA in | 160 / 150 = 1.067, under the floor: 1.10 stands. Case 1 itself, 165 / 150 = 1.10, is unchanged |

## Review record

Built December 18, 2026. Cases 1 to 13 were run through the calculator and match; cases 14 and 15 were added in the fresh-eyes review the same day. Cases 16 and 17 were added December 23, 2026, when the energy check stopped using a flat 1.10 where the job's own plates show worse. The EV code values have not been checked against a printed code.
