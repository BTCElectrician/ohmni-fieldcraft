# Input Contract: ev-branch-circuit

This is the whole agreement for the EV branch circuit calculator: every input it takes, what each one has to agree with, and the hand cases it has to hit. The calculator does what is written here and nothing else. An input that is not on this page is refused.

## What it covers, and what it does not

One charger on its own branch circuit: the breaker, the wire at the terminal column, the equipment ground, GFCI for a receptacle, and whether a disconnect is needed. A breaker or wire already there is checked against the same numbers.

Every EV code value is from memory and unverified, and each step says the section it is believed to match. With `nec_edition` or `jurisdiction` given, the code check holds until those values are checked. NEC 2017 and 2023 are keyed. A 2020 or 2026 job is worked on both, the stricter is shown, and the check holds.

It does not do:

- Two chargers on one circuit, power sharing or not. Refused by name, citing 625.40. NEC 2023 is believed to allow it under an energy management system or locked settings (the 625.40 exception, with 625.42(A) or (B)); that is still outside this calculator.
- The 7,200 VA floor. That is a feeder and service rule (`ev-service-capacity`, `ev-fleet-demand`).
- Derating, voltage drop, fault current.
- The charger maker's breaker. The warning says the installation manual can ask for more.

## The inputs

| Input | What it is | Must-have | How it is read | What it has to agree with |
| --- | --- | --- | --- | --- |
| `charger` | The charger's plate, a set of named values | Yes | `ev_common.read_charger` | `behind_transformer` is read but changes nothing on a branch circuit: the charger's volts are the circuit's |
| charger `kind` | Level 1, Level 2 or DC fast | Yes | aliases L1, L2, DCFC, level 3 | Level 1 is 100 to 130 V, single-phase, 16 A at most. Level 2 is 200 to 480 V, 80 A at most. DC fast needs `output_kw` |
| charger `phase`, `volts` | How it is connected | Yes | `phase_of`, a number | Volts inside the kind's range |
| charger input | `nameplate_input_amps`, or `nameplate_input_kva`, or `nameplate_input_kw` with `input_power_factor` | Exactly one | numbers | kW without its power factor is refused: kW and kWh and the charging output are easy to mix up, so the plate's input line is asked for |
| charger `output_kw` | DC fast output | DC fast only | number | The input kVA has to be over the output kW. Under it is refused as an output read for an input. Within 3 percent is a warning |
| charger `adjusted_setting_amps`, `setting_restricted_access` | A setting turned down | Optional, together | number, yes/no | Counts instead of the nameplate only with restricted access and only under NEC 2020 and 2023 (`ev_adjustable_setting`). Never over the nameplate, never under 6 A |
| `connection` | hardwired or receptacle | Yes | words | |
| `material` | cu or al | Yes | `tables.mat` | Never assumed |
| `only_outlet_on_circuit` | Nothing else on this circuit | Yes | yes/no | No is refused (625.40) |
| `terminals_75c` | Breaker and charger both marked 75 C | Optional | yes/no | Unsaid, 60 C at 100 A and under (rule 15) |
| `largest_wire_size` | The largest conductor the tool may pick | Optional | a size, 1/0 to 1000 kcmil | Unsaid, 600 kcmil (`ev_common_wire_sizes`, this pack's choice, not code). Under 1/0 or outside the table is refused, naming what is allowed |
| `breaker_amps`, `wire_size`, `wire_sets` | What is there now | Optional | numbers, size | Checked, never used to set the answer |
| `gfci_provided` | GFCI on the receptacle | Optional, receptacle only | yes/no | Unsaid on a receptacle: the answer says it is required |

## How it works the numbers

1. The load: the nameplate input in amps, or kVA x 1000 / (V x 1.732 for three-phase), or kW / pf the same way. A locked setting replaces it where the edition keys one.
2. Continuous: load x 1.25 (`ev_continuous_load`).
3. Breaker: the next standard rating at or over that (240.6(A)).
4. Wire: the smallest at the terminal column that carries the 1.25 figure and that the breaker protects (240.4(B), the small conductor limits). From the common sizes up to `largest_wire_size` (600 kcmil unless the job allows bigger; this pack's choice, not code, the same picker as `ev-fleet-demand`): one conductor if one at or under that size does it, else the fewest parallel sets of 1/0 and larger. A step names a bigger size that would take fewer sets. Two sets or more bring a warning to check that the charger's and the breaker's lugs take that many wires.
5. Equipment ground: Table 250.122 at the breaker.
6. GFCI: a receptacle gets it (625.54; NEC 2017 asked it only of single-phase receptacles up to 150 V to ground and 50 A, and this calculator asks it of every EV receptacle). Hardwired listed equipment carries its own (625.22).
7. Disconnect: over 60 A or over 150 V to ground (625.43).

## The checks

A given breaker under the 1.25 figure fails. A given wire under it fails, and a breaker over the next size up from the wire fails. A receptacle without GFCI fails. A receptacle on a breaker over 50 A, or on a charger over 250 V or three-phase, is MARGINAL, believed 625.44, with the way out: hardwire it or check the receptacle rules in your book.

## What every answer says

The breaker and wire first, then the ground, the load counted, GFCI, disconnect, and what was not checked. A failed check leads the answer. The town's wire rules come back on their own lines.

## Hand cases the calculator has to hit

| # | Job | Answer |
| --- | --- | --- |
| 1 | Level 2, 48 A, 208 V single-phase, hardwired, copper, 75 C | 48 x 1.25 = 60 A. 60 A breaker, #6 copper (65 A at 75 C), #10 copper ground, no disconnect |
| 2 | Level 2, 32 A, 240 V, receptacle with GFCI, copper, terminals unmarked | 32 x 1.25 = 40 A. 40 A breaker, #8 copper at 60 C (40 A). GFCI required and provided |
| 3 | Level 2, 40 A, 240 V, receptacle, GFCI not provided | 50 A breaker, #8 copper at 75 C. FAIL: GFCI for personnel on the EV receptacle |
| 4 | Level 2, 80 A, 208 V, hardwired, copper, 75 C | 80 x 1.25 = 100 A. 100 A breaker, #3 copper, #8 copper ground, disconnect needed (over 60 A) |
| 5 | DC fast, 62.5 kVA input, 50 kW output, 480 V three-phase, copper, 75 C | 62,500 / (1.732 x 480) = 75.2 A; x 1.25 = 94.0 A. 100 A breaker, #3 copper, disconnect needed |
| 6 | Case 1 in aluminum | 60 A breaker, #4 aluminum (65 A at 75 C), #8 aluminum ground |
| 7 | Case 1 with #8 copper already pulled | FAIL: #8 carries 50 A at 75 C, under 60 A; and 50 A is itself a standard size, so the next-size-up rule gives no step to a 60 A breaker |
| 8 | Case 1 with a 50 A breaker already there | FAIL: 50 A is under the 60 A the continuous load needs |
| 9 | Level 1, 16 A, 120 V, receptacle, copper, unmarked | 20 A breaker, #12 copper at 60 C, GFCI required |
| 10 | Case 1, setting locked at 32 A, NEC 2023 | 32 x 1.25 = 40 A: 40 A breaker, #8 copper. Held for the unverified values |
| 11 | Case 10 under NEC 2017 | The setting does not count: 60 A breaker, #6 copper. Held |
| 12 | Case 1 sharing the circuit | Refused, citing 625.40 |
| 13 | 11.5 kW input, no power factor | Refused: asks for the input power factor or the amps |
| 14 | DC fast, 30 kVA in, 25 kW out, 480 V three-phase, on a receptacle with GFCI | 30,000 / (1.732 x 480) = 36.1 A; x 1.25 = 45.1 A: 50 A breaker, #8 copper. MARGINAL: a 480 V three-phase receptacle, believed 625.44 |
| 15 | Case 1 with a 100 A breaker already there | The answer stays 60 A breaker, #6 copper, #10 copper ground. A warning says the 100 A breaker needs at least #3 copper and a #8 copper ground |
| 16 | 40.03 A at 240 V with a 50 A breaker and #8 copper | 40.03 x 1.25 = 50.04 A. FAIL both: "50 A is under 50.04 A", never "under 50.0 A" |

## Review record

Built December 18, 2026. Cases 1 to 14 were run through the calculator and match; cases 15 and 16 were added in the fresh-eyes review the same day. The EV code values have not been checked against a printed code.
