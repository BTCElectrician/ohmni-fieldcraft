# Input Contract: ess-backup

This is the whole agreement for the battery backup calculator: every input it takes, what each has to agree with, how the runtime, the running load and each motor start are worked, which number sets which answer and why that is the safe side, and the hand cases it has to hit. The calculator does what is written here and nothing else. An input that is not on this page is refused.

It is mostly arithmetic on the job's own battery, inverter and load data. The one code table it reads is the locked-rotor code letters (Table 430.7(B), believed unchanged from NEC 2017 to 2023, **not yet checked against the printed book**). Its own defaults are the pack's figures, each the heavy end of what is common, said on the worksheet whenever one is used. It studies optional standby backup (Article 702); an emergency or legally required source has its own runtime rules (Articles 700 and 701), named in a warning, not worked.

## What it covers, and what it refuses

One battery system (one or more inverters, given as their total ratings) carrying a list of critical loads off grid. It answers how long the battery runs them, whether the inverter carries them running, and whether it can start each motor with all the others running.

It refuses, by name and with a plain reason:

- A battery size given as power ("10 kW") in `battery_kwh` (rule 17), and a battery so small for its inverter that it runs under 15 minutes at the inverter's rating: that is a kW figure typed as kWh, or the wrong inverter. A UPS ride-through battery is not what it studies.
- Both `battery_kwh` and amp-hours; both `inverter_kva` and `inverter_kw`; both `surge_kva` and `surge_amps`; both efficiencies.
- `depth_of_discharge_percent` with `kwh_basis` usable (the usable figure already has it).
- A percent given as a decimal (0.9 for 90).
- A surge rating under the continuous rating; `surge_seconds` with no surge.
- Amps (on a load, an LRA, or the surge) with no voltage and phase to turn them into kVA.
- A load row with kW over its kVA, or kW, kVA and power factor that disagree by more than 5 percent of the kVA.
- Starting data on a row not marked a motor; a code letter without horsepower or the reverse; letter V (no top to its range: give the LRA); a letter not on the table.
- An across-the-line motor with no LRA, locked-rotor kVA, or letter and horsepower.
- An LRA under 1.5 times the row's running kVA (it was the running amps).
- A soft-started motor without its current limit setting.
- A three-phase load on a single-phase backup side, a load whose volts are neither line to line nor line to neutral on the backup side, and a `line` that does not fit the load (one line for line to neutral, two for line to line, none for a three-phase load).

Notes and comments in the input, and any name that starts with an underscore, are refused, as for every contract calculator.

## The inputs

| Input | What it is | Must-have | How it is read | Safe side and why |
| --- | --- | --- | --- | --- |
| `battery_kwh` | Battery energy | Yes, unless amp-hours | kWh, 0.1 to 1,000,000. "13.5 kWh" reads; "10 kW" is refused | |
| `battery_amp_hours`, `battery_volts` | A battery bank in amp-hours at its nominal voltage | In place of kWh | kWh = Ah x V / 1,000 | Taken as the total, never usable |
| `kwh_basis` | usable (data sheet's usable energy) or total (the label) | No | usable, available; total, nameplate, rated, nominal, label | Not given: total, said. Total takes the usable share off, the smaller energy |
| `chemistry` | lithium or lead acid (nickel, flow, other) | No | Words, including LFP, Li-ion, AGM, flooded, gel, VRLA | Sets the default usable share |
| `depth_of_discharge_percent` | Usable share of the total | No | 10 to 100 percent | Not given on a total: lithium 80, lead acid 50, other or not said 50. Each is the heavy end of common practice |
| `charge_at_outage_percent` | How full the battery is when the power goes out, **in percent of its usable energy** | Yes | 5 to 100 percent | A must-have: a battery that also shaves peaks or runs the building daily may sit at its reserve when the outage hits. Full is "backup only". With the battery given as its total, the percent may have been read off the total: both readings are worked (see "How it is worked") |
| `discharge_efficiency_percent` or `round_trip_efficiency_percent` | Battery to AC, one way; or the round trip | No | 50 to 100 percent. One way = square root of the round trip | Not given: 90 percent, the heavy end |
| `inverter_kva` or `inverter_kw` | The inverters' total continuous rating | Yes | 0.5 to 100,000. kW is taken as kVA | An inverter rated more kVA than kW only carries more |
| `surge_kva` or `surge_amps` | The inverters' total short-time peak | No | Amps need `backup_volts` and `backup_phase` | Not given: starts are held to the continuous rating, and a start over it is MARGINAL, never FAIL (the surge is unknown) |
| `surge_seconds` | How long the surge lasts | No | 0.01 to 3,600 | Not given: a start that needs the surge is MARGINAL. Under 2 s: MARGINAL, a start can take 2 s or more |
| `backup_volts`, `backup_phase` | The backup side's voltage (line to line on three-phase) and phase | Together; needed for any amps | `core.line_to_line`, `core.phase_of` | |
| `loads` | The critical loads | Yes | A list; see "Load rows" | |
| `solar_kwh_per_day` | Solar recharge on a day like the outage day | No | kWh a day | Not given: none counted, said. The runtime without solar is the one to plan on |
| `target_hours` | A runtime to meet | No | Hours, 0.1 and up; over 24 is worked day by day | Checked with no solar, against the most the loads can draw in that many hours if the outage starts as they come on together: a pass has to hold whatever hour the power goes out |

### Load rows

- `name` labels the row. `running_kw`, `running_kva`, `amps` (with the row's own `volts` and `phase`, else the backup side's): at least one. Amps and kVA both given: the larger kVA.
- `volts` and `phase` say which lines a load uses. Not given: the backup side's, so on a three-phase side the load is taken as spread evenly on the three lines, with a warning to give the phase of a single-phase load. A row with its own volts off the backup side's line-to-line voltage and no phase is single-phase, line to neutral (120 V on 208Y/120). So is a row at a voltage that is only ever line to neutral (120, 127, 277, 347 V, which `core.line_to_line` refuses as three-phase), with or without the backup side. A row in amps at any other voltage with no phase on it or the backup side is refused: 480 V could be either, and single-phase understates a three-phase load. Volts that are neither line to line nor line to neutral on the backup side are refused.
- `line`, optional, for a single-phase load on a three-phase or 120/240 backup side: A, B or C (L1, L2, L3) for a line-to-neutral load, AB, BC or CA for a line-to-line one. Not given: the load may be on any line.
- `power_factor`, 0.1 to 1, optional.
- `hours_per_day`, 0 to 24. Not given: 24, said. All day is the heavy end.
- `motor` yes or no, default no. A motor row reads `locked_rotor_kva`, `lra`, or `code_letter` with `hp`, and `starts`: across the line (default, the hardest start), drive (VFD), or soft starter with `soft_start_percent` (the current limit, percent of full-load current, 100 to 800).

### Both ends of a load (rule 33)

- Running kVA, for the inverter: given kVA or amps, exact. From kW with the power factor given, exact. From kW alone: heavy kW / 0.8, light kW.
- Running kW, for the battery: given kW, exact. From kVA with the power factor, exact. From kVA or amps alone: heavy kVA (power factor 1), light kVA x 0.8.
- Starting kVA: across the line, the largest locked-rotor figure given (more information never lowers the start); from a code letter, heavy hp x the top of the letter's range, light hp x the bottom. Drive: heavy 1.5 x running kVA (the pack's figure), light running kVA. Soft starter: setting x running kVA, never more than the locked-rotor kVA where one is given.

## How it is worked

1. **Energy.** Usable = kWh (usable) or kWh x usable share (total). At the outage = usable x charge percent (the charge as percent of the usable energy). With the battery given as its total and the charge under 100, the charge may instead be percent of the total, and then only total x (charge - (100 - usable share)) percent is there to use, never under 0. The runtime uses the smaller of the two readings, and when they differ "Charge at the outage" is MARGINAL, giving both. As AC = that x efficiency.
2. **Running load.** Sum of running kVA, added straight (the upper bound). "Inverter carries the running load": PASS when the heavy sum is at or under the continuous rating; FAIL when even the light sum is over; else MARGINAL, naming the rows whose power factor was not given.
   **Single-phase loads on a three-phase or 120/240 side.** A single-phase load uses one or two lines, so a kVA sum against the whole inverter can pass a line that is over. When the backup side is given and any load sits on fewer than all its lines, each line is worked in amps: a load's amps on each line it uses are its kVA x 1000 / its volts (a balanced three-phase load: / (1.732 x the backup volts)). The most-loaded line is turned back into kVA (amps x 1.732 x volts / 1000 on three-phase, amps x volts / 1000 on 120/240) and compared with the inverter's rating. Heavy end: the loads whose line is not given placed so one line is loaded most. Light end: placed to spread best. The MARGINAL between names the loads whose line to give. Starts are worked the same way, the starting motor's amps on its own lines.
3. **Each motor starting with every other load running.** Its starting kVA + every other row's running kVA, added straight (the upper bound: a start is at low power factor), or line by line as in step 2. Against the surge for an across-the-line start; against the continuous rating for a drive or soft-starter ramp, which can outlast a surge. PASS at the heavy end, FAIL at the light end, MARGINAL between, and MARGINAL when the surge's seconds are unknown or under 2 s, when no surge is given and the start is over continuous, or when a ramp needs the surge. The hardest start (least room) leads the answer.
4. **Runtime.** With every load running: AC kWh / sum of kW. At the hours given: AC kWh / (sum of kW x hours / 24), the average day. If the outage starts as the loads come on together: each load's hours a day counted from the moment the power goes out, so every load runs at first and each drops off when its hours are used, day after day; the runtime is the hour the loads' kWh reaches the AC kWh, the soonest the battery can run out at the hours given (between every load running and the average day). With solar: AC kWh / ((kWh a day - solar) / 24), or "does not run down over a full day" when the solar covers the day, with the first night still on the battery.
5. **"Runtime meets the target"** when given. The most the loads can draw in the target's T hours, whatever hour the outage starts, is the sum of kW x (full days in T x hours a day + the smaller of the hours a day and what is left of T). PASS when the heavy end's AC kWh covers that at the heavy end's kW (equal is a pass). FAIL when even the light end's average day is short of the target. Else MARGINAL: when the average day meets the target at the heavy end, it gives the average-day runtime and the worst-start runtime; else both ends of the average day and the worst start. Each MARGINAL says what settles it: which loads run together and when, or shedding some from the backup panel, and the defaulted figures (the usable kWh or charge reading, the power factors) where settling them can clear it.

The answer leads with the runtime at the hours given, with every load running and if the outage starts as the loads come on together, then the AC energy, the running load against the inverter, and the hardest start.

## Hand cases the calculator has to hit

√3 x 208 = 360.27. A crew would agree with each verdict.

1. **The example.** 120 kWh usable, full, efficiency not given (90): 108 kWh of AC. 30 kVA inverter, 50 kVA surge for 10 s, 208 V three-phase. Lights 8 kW at 0.95, 12 h: 8.421 kVA. Walk-in cooler 14 A at 0.85, 16 h, LRA 91: 360.27 x 14 / 1,000 = 5.044 kVA, 4.287 kW; locked rotor 360.27 x 91 / 1,000 = 32.785 kVA. IT rack 2 kW at 0.95, 24 h: 2.105 kVA. Sump pump 7.5 A, 2 h, 2 hp letter K: 2.702 kVA and, with no power factor, 2.702 kW (heavy); start 2 x 8.99 = 17.98 kVA. Running 8.421 + 5.044 + 2.105 + 2.702 = 18.27 kVA of 30: PASS. Cooler start 32.785 + 13.228 = 46.01 against 50: PASS (the hardest). Pump start 17.98 + 15.570 = 33.55: PASS. Every load running 16.989 kW: 108 / 16.989 = 6.4 h. A day: 96 + 68.595 + 48 + 5.404 = 217.999 kWh, 9.083 kW average: 11.9 h. Started as the loads come on together: 16.989 kW for 2 h (33.98 kWh), then the pump off, 14.287 kW: (108 - 33.98) / 14.287 = 5.18 h more, 7.2 h.
2. **Surge too small.** The example with a 40 kVA surge: the cooler's 46.01 is over at both ends (its LRA and the others' kVA are exact). FAIL.
3. **Lithium total, half charged, round trip given.** 60 kWh total, lithium, no depth of discharge (80): 48 kWh usable. 50 percent of the usable: 24 kWh. 50 percent of the total: 60 x (50 - 20) percent = 18 kWh, the smaller, and "Charge at the outage" is MARGINAL. Round trip 90: one way 94.87 percent, 18 x 0.9487 = 17.08 kWh. One load, 3 kW all day, on a 7.6 kW inverter: 5.7 h (7.6 h if the 50 percent is of the usable).
4. **Lead acid in amp-hours.** 400 Ah at 48 V = 19.2 kWh total, lead acid (50): 9.6 usable, full, 90 percent: 8.64 kWh. 1.2 kW all day on 6 kVA: 7.2 h.
5. **Power typed as energy.** `battery_kwh` "10 kW": refused. 5 kWh on a 30 kVA inverter: 5 / 30 = 0.17 h, under 15 minutes: refused.
6. **Power factor not given.** 40 kWh usable, full, 10 kVA inverter, one load of 9 kW with no power factor: heavy 9 / 0.8 = 11.25 kVA over 10, light 9 under. MARGINAL: give the power factor.
7. **No surge rating.** 10 kVA inverter, no surge, 240 V single-phase. A 10 A motor (2.4 kVA) with 60 LRA (14.4 kVA) and 3 kVA of other load: 17.4 over 10 continuous. MARGINAL: give the surge.
8. **Soft starter.** 480 V three-phase, 100 kVA inverter, 150 kVA surge for 10 s, 20 kVA of other load at power factor 1. A pump at 40 A (√3 x 480 x 40 = 33.26 kVA), LRA 240 (199.5 kVA). Across the line: 199.5 + 20 = 219.5 over 150: FAIL. On a soft starter at 300 percent: 99.77 + 20 = 119.8, over the 100 continuous and within the surge: MARGINAL, read the ramp time.
9. **Target.** The example with a 12 h target: 11.9 at the heavy end; at the light end the pump runs at 2.702 x 0.8 = 2.162 kW, 216.9 kWh a day, 11.95 h, still short: FAIL. An 8 h target: the average day clears it, but started as the loads come on, 16.989 x 2 + 14.287 x 6 = 119.70 kWh over 108: MARGINAL, giving 11.9 h and 7.2 h and asking which loads run together when. A 6 h target: 16.989 x 2 + 14.287 x 4 = 91.13 kWh under 108: PASS (6.4 h even with everything on).
10. **Solar.** The example with 120 kWh of solar a day: 217.999 - 120 = 97.999 kWh, 4.0833 kW: 108 / 4.0833 = 26.4 h.
11. **Single-phase loads on a three-phase inverter.** 60 kWh usable, full; a 30 kVA inverter with a 45 kVA surge for 10 s, 208 V three-phase. A single-phase 208 V compressor at 25 A, LRA 150, power factor 0.85; single-phase 120 V receptacles at 60 A, power factor 1. A line carries 30,000 / 360.27 = 83.3 A running and 45,000 / 360.27 = 124.9 A of surge. The kVA sum would pass the start: 208 x 150 / 1000 + 120 x 60 / 1000 = 31.2 + 7.2 = 38.4 against 45. Line by line: running, heavy the receptacles on a compressor line, 25 + 60 = 85 A (30.62 kVA) over 30; light on the third line, 60 A (21.62 kVA): MARGINAL, give each load's line. Start, heavy 150 + 60 = 210 A (75.7 kVA); light 150 A (54.0 kVA) even with the receptacles on the third line, over 45: FAIL. With the lines given (compressor AB, receptacles C): running 60 A, PASS; start 150 A, FAIL.
12. **Charge read two ways.** 100 kWh total, lithium (80 percent usable), 60 percent charged, 90 percent efficiency, one 2 kW load all day on a 10 kVA inverter. Percent of usable: 80 x 60 percent = 48 kWh, 43.2 AC. Percent of total: 100 x (60 - 20) percent = 40 kWh, 36 AC. "Charge at the outage" MARGINAL; runtime 36 / 2 = 18 h. Lead acid at 50 percent usable and 50 percent charged reads 25 kWh one way and 0 the other: MARGINAL, runtime 0 h until it is settled.
13. **The edge, and past a day.** One 2 kW load, 12 h a day, 20 kWh of AC (usable, full, 100 percent efficient): 1 kW average, 20 h; started as it comes on, 10 h. Target 10 h: 2 x 10 = 20 against 20: PASS. 10.01 h: 20.02 over 20: MARGINAL. 21 h: past the 20 h average at the light end: FAIL. On 50 kWh: 50 h on average; started as it comes on, two days of 24 kWh and 1 h at 2 kW: 49 h. Target 49 h: 2 x (2 x 12 + 1) = 50 against 50: PASS; 49.5 h: 51 over 50: MARGINAL. On exactly 48 kWh it is empty at 36 h, not 48.
