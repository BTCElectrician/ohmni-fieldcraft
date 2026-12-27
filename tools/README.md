<img src="../docs/assets/spellbook/banner.svg" width="100%" alt="Ohmni Fieldcraft — The Spell Book">

# Calculators and checks

[Find a field skill](../skills/README.md) · [Try practice jobs](../examples/calculations/README.md) · [Formulas and source checks](../docs/calculator-sources.md)

Every card works two ways. **Ask your agent** and it runs the checked
calculator and shows its work. Or **learn it yourself**: the method, a
worked example and practice problems, no AI needed. All numbers on the
cards are practice values. Check your own job, and get qualified review
before you order or build.

## The spell book

On a computer, iPad or phone, [open the spell book in your browser](https://btcelectrician.github.io/ohmni-fieldcraft/site/). Every card here and in the new technology chapter runs there, on the same calculators. Nothing to install.

### 01 · Transformer sizing

[<img src="../docs/assets/spellbook/transformer-sizing.svg" width="100%" alt="One-line diagram: 480 V feeds a transformer, 208Y/120 V feeds a 175 A load. √3 × 208 × 175 ÷ 1000 = 63.05 kVA, so the 75 kVA transformer is next size up at 84% loaded.">](../knowledge/calculations/transformer-capacity.md)

Turn a load in amps or kW into kVA and find the next size up.

**Ask your agent:** “Size a transformer for a 175 A load at 208 V three-phase, fed from 480.”<br>
[Learn it yourself](../knowledge/calculations/transformer-capacity.md) · [Worked example](../knowledge/calculations/transformer-capacity.md#worked-example) · `transformer-capacity`

### 02 · Conduit fill

[<img src="../docs/assets/spellbook/conduit-fill.svg" width="100%" alt="Looking into a 1-1/2 inch EMT holding four 1/0 THHN and a #6 THHN ground. 0.7927 square inches of wire in 2.036 square inches of pipe is 38.9 percent, just under the 40 percent limit.">](../knowledge/calculations/conduit-fill-study.md)

Count every wire, ground too. Add up their areas from the table, divide by the pipe's, compare with the limit for that count.

**Ask your agent:** “Will four 1/0 THHN and a #6 ground fit in 1-1/2 inch EMT?”<br>
[Learn it yourself](../knowledge/calculations/conduit-fill-study.md) · [Worked example](../knowledge/calculations/conduit-fill-study.md#worked-example) · [See it drawn](../examples/visuals/building-wire.md) · `conduit-fill`

### 03 · Commercial service load

[<img src="../docs/assets/spellbook/service-load.svg" width="100%" alt="Bar chart of phase A worked two ways. The bid needs 107 A with the phase angles and 117 A added straight, under the 125 A main. The addendum with 30 kW of heat needs 149 A with the angles and 165 A added straight: over the 125 A main either way, and inside the 150 A 1/0 copper only with the angles.">](../examples/calculations/northline/README.md)

Mechanical changed the heat after bid. Find out if the service you priced still works.

**Ask your agent:** “Mechanical went from 18 to 30 kW of heat. Does our 125 A service still work?”<br>
[Learn it yourself](../knowledge/calculations/commercial-service.md) · [Worked example](../examples/calculations/northline/README.md) · `commercial-service-study`

### 04 · Adding a motor

[<img src="../docs/assets/spellbook/adding-a-motor.svg" width="100%" alt="Three motors on a 480 V feeder: 15 hp at 21 A, 10 hp at 14 A and a new 25 hp fan at 34 A. The new fan takes the extra 25%, so the motor group goes from 40.25 A to 77.5 A and feeder demand from 120 to 151 kVA, over the 150 kVA allowed.">](../knowledge/calculations/commercial-addition.md)

Add a motor to a feeder that already has motors. The biggest one sets the extra 25%.

**Ask your agent:** “We’re adding a 30 A exhaust fan motor to this feeder. Does it still work?”<br>
[Learn it yourself](../knowledge/calculations/commercial-addition.md) · [How the agent runs it](../workflows/commercial-addition.md) · `commercial-addition`

### 05 · Motor start voltage dip

[<img src="../docs/assets/spellbook/motor-start.svg" width="100%" alt="At the transformer, 600 A starting current on a 250 A transformer at 5 percent impedance. The maker's quick figure is a 12 percent dip; with the motor's current falling as the voltage falls it is at most 10.71 percent. Both are over the job's own 10 percent limit, so it does not pass this estimate. Transformer only.">](../knowledge/calculations/motor-start.md)

Estimate how far the voltage sags at the transformer when a big motor starts.

**Ask your agent:** “The new chiller pulls 600 A starting on a 250 A, 5% transformer. How bad is the dip?”<br>
[Learn it yourself](../knowledge/calculations/motor-start.md) · [How the agent runs it](../workflows/motor-start.md) · `motor-start`

### 06 · Matching bends

[<img src="../docs/assets/spellbook/matching-bends.svg" width="100%" alt="Plan view: a new 1-1/4 inch EMT runs inside an existing 3 inch EMT through a 90 on a 15 inch radius, 1 inch apart. Spacing 3.505, new radius 11.495, ten shots of 9 degrees 1-13/16 apart.">](../knowledge/calculations/matching-bends.md)

Run a smaller pipe beside a bigger one and keep the gap through the bend: same center, smaller or bigger radius, segment shots.

**Ask your agent:** “New 1-1/4 EMT on the inside of the existing 3-inch 90, 15-inch radius, an inch apart. Where are my shots?”<br>
[Learn it yourself](../knowledge/calculations/matching-bends.md) · [Worked example](../knowledge/calculations/matching-bends.md#worked-example) · `matching-bend`

### 07 · Motor branch circuit

[<img src="../docs/assets/spellbook/motor-circuit.svg" width="100%" alt="One-line of a breaker, #8 copper wire, an overload and a 10 hp motor at 208 V. The table current, 30.8 A, sets the wire and the breaker: #8 Cu and 80 A at most. The 28 A nameplate sets only the overload, at or under 35.0 A. Sizing the wire from the nameplate gives #10, one size small.">](../knowledge/calculations/motor-circuit.md)

Size the wire and breaker from the motor table, and only the overload from the nameplate.

**Ask your agent:** “What wire, breaker and overload for a 10 hp motor at 208 V, nameplate 28 A?”<br>
[Learn it yourself](../knowledge/calculations/motor-circuit.md) · [Worked example](../knowledge/calculations/motor-circuit.md#worked-example) · `motor-circuit`

### 08 · Wire derating

[<img src="../docs/assets/spellbook/wire-derating.svg" width="100%" alt="#3 copper THHN: 115 A in the 90°C column, 105.0 A in a 40°C room, 84.0 A with six current-carrying wires. The 75°C lugs allow 100 A, so 84.0 A is usable and carries the 80 A load.">](../knowledge/calculations/wire-derating.md)

Derate from the 90°C column for heat and a full pipe, then hold it to the lugs.

**Ask your agent:** “Six #3 THHN in one pipe through a 40°C room, 75°C lugs. What do they carry?”<br>
[Learn it yourself](../knowledge/calculations/wire-derating.md) · [Worked example](../knowledge/calculations/wire-derating.md#worked-example) · `wire-derating`

### 09 · Available fault current

[<img src="../docs/assets/spellbook/fault-current.svg" width="100%" alt="A 300 kVA, 3.5 percent transformer feeds MSB, then 40 feet of 3/0 copper to Panel LA. The high figure at LA is 16,726 A, 167 percent of its 10,000 A rating. MSB checks at 28,047 A, 67 percent of 42 kA.">](../knowledge/calculations/fault-current.md)

Work out how much fault current reaches a board and check it against the rating on the label.

**Ask your agent:** “Panel LA is rated 10 kA, 40 feet of 3/0 from a 300 kVA, 3.5% transformer. Is that enough?”<br>
[Learn it yourself](../knowledge/calculations/fault-current.md) · [Worked example](../knowledge/calculations/fault-current.md#worked-example) · `fault-current`

### 10 · Load study from meter data

[<img src="../docs/assets/spellbook/load-study.svg" width="100%" alt="Twelve monthly bills peak at 380 kW. That is 513.2 A on the heaviest phase, 641.5 A at 1.25, plus 125 A of new continuous load: 766.5 A of an 800 A service. It fits at 96 percent.">](../knowledge/calculations/load-study.md)

Use a year of real demand, times 1.25, plus the new load, to see if the service has room.

**Ask your agent:** “Here are twelve months of bills. Can our 800 A service take a 100 A continuous load?”<br>
[Learn it yourself](../knowledge/calculations/load-study.md) · [Worked example](../knowledge/calculations/load-study.md#worked-example) · `load-study`

## New technology: EV charging, solar and batteries

[<img src="../docs/assets/spellbook/pv-interconnection.svg" width="100%" alt="An 800 A board with an 800 A main at the top and four 69.4 A inverters at the far end. 800 + 1.25 × 277.6 = 1,147 A, over 960 A. It does not fit; this bus takes 128 A, about 46 kW.">](new-technology.md)

Eight more cards for the work the code changed most: how many EV chargers fit on the service you have, one charger's circuit, a fleet depot's feeder, solar string voltage on the coldest morning, solar wire and fuses, whether the solar fits on the bus, and batteries on the same bus and how long they run. Each one says which code edition it follows and how to check the rules where you work.

[Open the new technology chapter](new-technology.md) · [Check the rules where you work](../workflows/check-local-rules-new-tech.md)

## All calculators and checks

Your agent needs Python 3.12 or newer and uv to run the tools. [Get help with the first run](../START-HERE.md#running-a-calculator-for-the-first-time).
A calculation can finish and still tell you to hold the work. Open a group to
pick a task. Each link opens the instructions your agent follows, written
for the agent, not a lesson. To learn one yourself, start with the cards
above. The short name beside it identifies the exact tool on your receipt.

<details>
<summary>Drawings, panels and takeoffs</summary>

- [Did both readings refer to the same thing?](../workflows/print-checks.md#check-the-reading) · `reading-check`
- [Do the equipment tags and circuits agree?](../workflows/print-checks.md#check-circuit-labels) · `circuit-crosscheck`
- [Which panel positions are missing or repeated?](../workflows/print-checks.md#check-room-labels) · `panel-directory`
- [Do the printed panel totals add up?](../workflows/print-checks.md#check-a-panel) · `panel-reconciliation`
- [Did we count the same fixture on two sheets?](../workflows/print-checks.md#count-across-a-match-line) · `match-line-count`
- [Did the takeoff quantity make it into the estimate?](../START-HERE.md#check-a-count) · `count-gap`
- [Bring in a panel from an existing Oracle export](../workflows/use-an-oracle-export.md) · `oracle-panel-rows`

</details>

<details>
<summary>Service, feeders and loads</summary>

- [Check a commercial wye service against a sourced schedule](../src/ohmni_calc/skills/commercial-service-study/SKILL.md) · `commercial-service-study`
- [Build study loads from the printed phase rows](../src/ohmni_calc/skills/panel-schedule-loads/SKILL.md) · `panel-schedule-loads`
- [Start with raw meter readings](../src/ohmni_calc/skills/load-study/SKILL.md) · `load-study`
- [Start with an existing demand figure](../src/ohmni_calc/skills/existing-plus-new-load/SKILL.md) · `existing-plus-new-load`
- [Total the loads and demand factors I supply](../workflows/load-schedule.md) · `load-schedule`
- [Compare a motor or drive addition with the baseline](../workflows/commercial-addition.md) · `commercial-addition`
- [Compare phase currents and a proposed neutral](../workflows/commercial-unbalanced.md) · `commercial-unbalanced-2023`
- [Compare office service loads with supplied limits](../workflows/commercial-service.md) · `commercial-service-2023`
- [Compare an office load inventory with a feeder](../workflows/commercial-feeder.md) · `commercial-feeder-2023`
- [Compare a proposed feeder breaker with the supplied limits](../workflows/feeder-protection.md) · `feeder-protection-2023`
- [Compare service protection and equipment ratings](../workflows/service-protection.md) · `service-protection-2023`
- [Check the office lighting load using supplied values](../workflows/lighting-load.md) · `lighting-load-2023`
- [Study nonresidential receptacle demand](../workflows/receptacle-demand.md) · `receptacle-demand-2023`

</details>

<details>
<summary>EV charging</summary>

- [How many chargers fit on the service we already have?](../src/ohmni_calc/skills/ev-service-capacity/SKILL.md) · `ev-service-capacity`
- [Size the circuit for one charger](../src/ohmni_calc/skills/ev-branch-circuit/SKILL.md) · `ev-branch-circuit`
- [Size the feeder and transformer for a fleet or fast charging site](../src/ohmni_calc/skills/ev-fleet-demand/SKILL.md) · `ev-fleet-demand`

</details>

<details>
<summary>Conductors and voltage drop</summary>

- [Check the run using the built-in impedance tables](../src/ohmni_calc/skills/voltage-drop/SKILL.md) · `voltage-drop`
- [Use resistance and reactance from the project or manufacturer](../workflows/voltage-drop.md) · `voltage-drop-given-impedance`
- [Check the effect of continuous load](../src/ohmni_calc/skills/continuous-load/SKILL.md) · `continuous-load`
- [Check heat, bundling and terminal limits](../src/ohmni_calc/skills/wire-derating/SKILL.md) · `wire-derating`
- [Compare supplied ampacity and voltage-drop constraints](../workflows/conductor-options.md) · `conductor-options`
- [Compare a feeder with supplied ampacity data](../workflows/feeder-ampacity.md) · `feeder-ampacity`
- [Check a branch against separately supplied ratings](../workflows/branch-ampacity-2023.md) · `branch-ampacity-2023`
- [Check equipment grounding or bonding](../src/ohmni_calc/skills/grounding/SKILL.md) · `grounding`

</details>

<details>
<summary>Raceways, boxes and pulls</summary>

- [Check listed wire and raceway combinations](../src/ohmni_calc/skills/conduit-fill/SKILL.md) · `conduit-fill`
- [Study round conductors using supplied diameters](../workflows/conduit-fill-study.md) · `conduit-fill-2023`
- [Draw the fill using supplied cable and raceway dimensions](../workflows/visual-toolkit.md) · `conduit-fill-picture`
- [Check a box against its actual contents](../src/ohmni_calc/skills/box-fill/SKILL.md) · `box-fill`
- [Check a pull box layout](../src/ohmni_calc/skills/pull-box/SKILL.md) · `pull-box`
- [Compare the two ends of a building-wire pull](../src/ohmni_calc/skills/pulling-tension/SKILL.md) · `pulling-tension`
- [Compare directions on a single cable route](../workflows/cable-route.md) · `cable-route`
- [Study one horizontal straight section](../workflows/cable-pull.md) · `cable-pull`
- [Study an incline or vertical section](../workflows/cable-incline.md) · `cable-incline`
- [Check a horizontal bend](../workflows/cable-bend.md) · `cable-bend`
- [Compare sidewall pressure at a bend](../workflows/cable-sidewall.md) · `cable-sidewall`

</details>

<details>
<summary>Transformers, power and equipment</summary>

- [Check transformer protection and secondary conductors](../src/ohmni_calc/skills/transformer/SKILL.md) · `transformer`
- [Compare a load with a supplied list of transformer sizes](../workflows/transformer-capacity.md) · `transformer-capacity`
- [Work between volts, current, real and apparent power](../src/ohmni_calc/skills/power/SKILL.md) · `power`
- [Use supplied power and current in a balanced or single-phase study](../workflows/transformer-capacity.md) · `electrical-power`
- [Estimate motor-start voltage dip at the transformer](../workflows/motor-start.md) · `motor-start`
- [Study one three-phase motor branch](../src/ohmni_calc/skills/motor-circuit/SKILL.md) · `motor-circuit`
- [Study a feeder serving several motors](../src/ohmni_calc/skills/motor-feeder/SKILL.md) · `motor-feeder`
- [Check one air-conditioning or refrigeration unit](../src/ohmni_calc/skills/hvac-equipment/SKILL.md) · `hvac-equipment`
- [Review power factor and harmonics](../src/ohmni_calc/skills/power-factor-harmonics/SKILL.md) · `power-factor-harmonics`

</details>

<details>
<summary>Distribution and fault studies</summary>

- [Review several boards on one distribution system](../src/ohmni_calc/skills/one-line-study/SKILL.md) · `one-line-study`
- [Compare calculated fault current with equipment ratings](../src/ohmni_calc/skills/fault-current/SKILL.md) · `fault-current`
- [Gather study inputs for the engineer. No incident energy or PPE selection](../src/ohmni_calc/skills/arc-flash-prep/SKILL.md) · `arc-flash-prep`

</details>

<details>
<summary>New technology: battery storage</summary>

- [Fit solar and battery inverters on one panel or switchboard](../src/ohmni_calc/skills/ess-interconnection/SKILL.md) · `ess-interconnection`
- [How long a battery runs the critical loads, and whether it starts the motors](../src/ohmni_calc/skills/ess-backup/SKILL.md) · `ess-backup`

</details>

<details>
<summary>Layout and field quantities</summary>

- [Check marks for an offset, saddle or 90](../src/ohmni_calc/skills/offset-bend/SKILL.md) · `offset-bend`
- [See the geometry of a rolling offset](../workflows/visual-toolkit.md) · `rolling-offset`
- [Compare bends across a rack](../src/ohmni_calc/skills/parallel-rack/SKILL.md) · `parallel-rack`
- [Match a new pipe to an existing bend of another size](../src/ohmni_calc/skills/matching-bend/SKILL.md) · `matching-bend`
- [Estimate one tier and the load on each rod](../src/ohmni_calc/skills/trapeze-weight/SKILL.md) · `trapeze-weight`
- [Study a fixture grid and lighting level](../src/ohmni_calc/skills/lighting-layout/SKILL.md) · `lighting-layout`
- [Compare net concrete with the allowance](concrete-volume.md) · `concrete-volume`
- [Convert units without changing the quantity](unit-conversion.md) · `unit-convert`

</details>

<details>
<summary>Solar</summary>

- [Find the string voltage on the coldest and hottest days](../src/ohmni_calc/skills/pv-string-voltage/SKILL.md) · `pv-string-voltage`
- [Size the wire and fuse for a string, a combiner run or the inverter output](../src/ohmni_calc/skills/pv-circuit/SKILL.md) · `pv-circuit`
- [See whether the solar fits on this board, and the ways out](../src/ohmni_calc/skills/pv-interconnection/SKILL.md) · `pv-interconnection`

For the cards, lessons and the rapid shutdown inspection checklist, open the [new technology chapter](new-technology.md#solar).

</details>

## For the agent

From the checkout with Python 3.12+ and [uv](https://docs.astral.sh/uv/),
run these separately. For practice, copy only the `example` value into
`input.json`. Replace `<job folder>` with an authorized private path outside
Fieldcraft. With an installed package, omit `uv run`.

```text
uv run fieldcraft tools
uv run fieldcraft tools voltage-drop
uv run fieldcraft calculate voltage-drop --input "<job folder>/input.json" --format markdown --output-directory "<job folder>"
```

For a real job, use confirmed inputs. Follow the [calculation workflow](../workflows/engine-calculations.md).
Read the disposition and open checks. A completed run does not authorize work,
ordering or equipment selection. If execution fails, say so and preserve
the question. Never supply a mental estimate as a tool result.
