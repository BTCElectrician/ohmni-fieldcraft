# Battery backup runtime

<img src="../../docs/assets/spellbook/ess-backup.svg" width="100%" alt="A 120 kWh usable battery, full, at 90 percent efficiency gives 108 kWh of AC. Loads use 218 kWh a day, 9.08 kW on average, so it runs about 11.9 hours, or 6.4 hours with everything on and 7.2 if the outage starts as everything comes on, and it lasts the 6 hours it has to. Running load 18.27 of 30 kVA; the walk-in cooler starting with the others on is 46 of a 50 kVA surge.">

[Back to the spell book](../../tools/README.md) · [Method record](#method-record)

## Learn it yourself

A battery backup has two separate limits, and you check both.

- **Energy** decides how long it runs. That is the battery, in kWh.
- **Power** decides what it can carry at once and what it can start. That
  is the inverter, in kVA: a continuous rating for running, and a short
  surge rating for starting motors.

A big battery on a small inverter runs a long time but cannot start the
walk-in. A small battery on a big inverter starts everything and goes flat
by midnight.

### The math

**Energy you really get:**

| Step | Math |
| --- | --- |
| Usable kWh | the data sheet's usable figure, or total kWh × usable share |
| At the outage | usable × how full it is when the power goes out, in percent of the usable energy |
| As AC | that × the battery to AC efficiency (about 90 percent) |

**Runtime:** AC kWh ÷ average kW. With every load on all the time, the
average is the sum of the running kW. With real hours, add up kW × hours a
day for each load and divide by 24.

**The average day is not the worst hour.** If the power goes out just as
everything comes on, every load runs together first and the battery goes
flat sooner. Start each load's hours at the outage: all of them run, then
each drops off when its hours a day are used. The battery is empty when
those kWh add up to its AC kWh. A runtime you have to hit only passes clean
if it holds this way too.

**Running:** add every load's running kVA. It has to fit the inverter's
continuous rating.

**Starting:** for each motor, its locked-rotor kVA plus every other load's
running kVA. It has to fit the inverter's surge rating, and the surge has
to last as long as the start (a couple of seconds).

| Motor data | Locked-rotor kVA |
| --- | --- |
| LRA, three phase | 1.732 × volts × LRA ÷ 1000 |
| LRA, single phase | volts × LRA ÷ 1000 |
| Horsepower and code letter | hp × the top of the letter's kVA per hp range |

### Worked example

A small grocery wants the cooler, some lights, the network and a sump pump
on battery. The battery is **120 kWh usable**, full when the power goes
out. The inverter is **30 kVA** continuous with a **50 kVA surge for 10
seconds**, at 208 V three-phase.

| Load | Running | Hours a day |
| --- | --- | --- |
| Lights and receptacles | 8 kW at 0.95 power factor | 12 |
| Walk-in cooler | 14 A, 0.85 power factor, LRA 91 | 16 |
| IT rack and security | 2 kW at 0.95 power factor | 24 |
| Sump pump | 7.5 A, 2 hp, code letter K | 2 |

1. AC energy: 120 × 90 percent = **108 kWh**. The 90 is the tool's default,
   said on the worksheet.
2. Running kVA: 8 ÷ 0.95 = 8.42; 1.732 × 208 × 14 ÷ 1000 = 5.04;
   2 ÷ 0.95 = 2.11; 1.732 × 208 × 7.5 ÷ 1000 = 2.70. Total **18.27 kVA** of 30.
3. Cooler start: 1.732 × 208 × 91 ÷ 1000 = 32.8 kVA, plus the others'
   13.23 kVA = **46 kVA**, against the 50 kVA surge. It starts.
4. Pump start: 2 × 8.99 = 18.0 kVA plus 15.57 kVA = 33.6 kVA. It starts.
5. Energy in a day: 8 × 12 + 4.29 × 16 + 2 × 24 + 2.7 × 2 = **218 kWh**,
   or 9.08 kW on average.
6. Runtime: 108 ÷ 9.08 = **about 11.9 hours**. With everything on at once,
   108 ÷ 16.99 = 6.4 hours.
7. If the outage starts as everything comes on: 16.99 kW for the pump's
   2 hours is 34.0 kWh. Then 14.29 kW until the other 74.0 kWh are gone:
   74.0 ÷ 14.29 = 5.2 hours more, **about 7.2 hours**. It has to last
   6 hours: 16.99 × 2 + 14.29 × 4 = 91.1 kWh, under 108. It makes it
   whatever hour the power goes out. Ask for 8 hours and it is only
   MARGINAL: the average day makes it, the worst start does not.

No solar is counted. If the solar is on the backup side and keeps running
off grid, it stretches the runtime, but the first night still comes out of
the battery.

### Which code applies to you

| Edition | What to know (believed; check your book) |
| --- | --- |
| NEC 2017 | Article 706 for the energy storage system is new; its disconnect is believed 706.7. Optional standby is Article 702. |
| NEC 2020 | Article 706 reorganized; the disconnect is believed 706.15. A backup panel fed by a hybrid inverter is a stand-alone output, believed 710.15: it may carry less than the calculated load but must start and run the largest single load. Some inspectors treat a grid-tied battery's backup as optional standby (702) instead: an automatic transfer then has to carry the whole load it picks up unless load management limits it. Ask which they apply. |
| NEC 2023 | Believed numbered like 2020. The motor code letter table, 430.7(B), is believed unchanged. |
| Emergency or legally required | Articles 700 and 701 set a minimum runtime at full load (believed 1.5 hours) and much more. This lesson does not cover them. |

Your city or state, the fire marshal and the utility may add rules, and the
fire code caps how much battery can sit in one place. Here is how to
check: [check your local rules for new technology](../../workflows/check-local-rules-new-tech.md).
For where the battery can go, use the
[battery installation checklist](../../workflows/ess-installation-checklist.md).

### Try these

1. A lithium battery with 48 kWh usable, at 50 percent of its usable energy
   when the outage hits, with 90 percent round-trip efficiency. One 3 kW
   load on all day. How long?
2. The worked example, but the inverter's surge is only 40 kVA. Does the
   cooler start?
3. The worked example with 120 kWh of solar a day reaching the battery.
   About how long?
4. A 208 V three-phase inverter, 30 kVA continuous, 45 kVA surge. A
   single-phase 208 V compressor with 150 LRA, and 60 A of 120 V
   receptacles. Added in kVA the start is 31.2 + 7.2 = 38.4 of 45. Does it
   start?

<details>
<summary>Answers</summary>

1. 48 × 50 percent = 24 kWh. One way efficiency is the square root of the round trip, about 94.9
   percent: 22.8 kWh. 22.8 ÷ 3 = **about 7.6 hours**.
2. 46 kVA against 40 kVA. **No.** Start it with fewer loads on, put it on a
   soft starter, or get more inverter.
3. 218 − 120 = 98 kWh a day, 4.0833 kW average. 108 ÷ 4.0833 = **about
   26.4 hours**.
4. **No.** A single-phase load uses one or two lines, so check a line. Each
   line can give 45,000 ÷ (1.732 × 208) = 124.9 A of surge. The compressor
   pulls 150 A on two lines while it starts, over that even with the
   receptacles on the third line. The kVA total hid it.

</details>

### When to stop and ask

- **The battery size is in kW.** That is power. Get the kWh off the label.
- **You don't know if the kWh is usable or total.** The data sheet says.
  The tool takes it as total unless told.
- **The battery also shaves peaks or runs the building daily.** It may be
  at its reserve, not full, when the outage hits. Ask what the reserve is,
  and whether that percent is of the usable energy or of the total. Read
  off the total, 50 percent of a lead-acid battery that only uses half its
  total can be nothing usable at all. Given the total kWh, the tool works
  both readings and uses the smaller.
- **Single-phase loads on a three-phase or 120/240 inverter.** Each line
  has its own limit. Give each load's phase and voltage, and its line if
  you know it.
- **No surge rating, or no seconds on it.** Starts come back MARGINAL.
  Get the data sheet, or the inverter maker's "motor starting" figure.
- **A motor on a drive with a bypass.** The bypass starts it across the
  line. Run it that way too.
- **It is an emergency or life safety load.** Articles 700 and 701 apply.
  Stop and ask the engineer.
- **Cold rooms.** Cold cuts runtime, and lithium may not charge below
  freezing.

### Have your agent check you

> Run ess-backup for a 120 kWh usable battery, full, a 30 kVA inverter with
> a 50 kVA surge for 10 seconds at 208 V three-phase, and these four loads.
> Show me the worksheet.

## Method record

The calculator is `ess-backup` in the calc engine,
`src/ohmni_calc/calc_ess_backup.py`. Its contract, with every input,
refusal and twelve hand-worked cases, is
`src/ohmni_calc/contracts/ess-backup.md` in the development copy,
and its agent page is
[skills/ess-backup](../../src/ohmni_calc/skills/ess-backup/SKILL.md).
Sources and status are on the [storage sources page](../../docs/storage-sources.md#ess-backup).

The code letter table is **believed to match** Table 430.7(B) and has
**not** been checked against the printed book. The usable shares, 90
percent efficiency, 0.8 power factor, 2-second start and 1.5 times drive
start are the pack's own heavy-end figures, not code values; the worksheet
names each one it used. Starting kVA is added straight to running kVA, the
upper bound.
