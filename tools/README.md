<img src="../docs/assets/spellbook/banner.svg" width="100%" alt="Ohmni Fieldcraft — The Spell Book">

# Calculators and checks

[Find a field skill](../skills/README.md) · [Try practice jobs](../examples/calculations/README.md) · [Formulas and source checks](../docs/calculator-sources.md)

Every card works two ways. **Ask your agent** and it runs the checked
calculator and shows its work. Or **learn it yourself**: the method, a
worked example and practice problems, no AI needed. All numbers on the
cards are practice values. Check your own job, and get qualified review
before you order or build.

## Start with these five

### 01 · Transformer sizing

[<img src="../docs/assets/spellbook/transformer-sizing.svg" width="100%" alt="One-line diagram: 480 V feeds a transformer, 208Y/120 V feeds a 175 A load. √3 × 208 × 175 ÷ 1000 = 63.05 kVA, so the 75 kVA transformer is next size up at 84% loaded.">](../knowledge/calculations/transformer-capacity.md)

Turn a load in amps or kW into kVA and find the next size up.

**Ask your agent:** “Size a transformer for a 175 A load at 208 V three-phase, fed from 480.”<br>
[Learn it yourself](../knowledge/calculations/transformer-capacity.md) · [Worked example](../knowledge/calculations/transformer-capacity.md#worked-example) · `transformer-capacity`

### 02 · Conduit fill

[<img src="../docs/assets/spellbook/conduit-fill.svg" width="100%" alt="Cross-section of a 1.00 inch raceway holding five wires. Wire area 0.086 square inches over pipe area 0.785 is 11 percent, under the 40 percent limit for three or more wires.">](../knowledge/calculations/conduit-fill-study.md)

Add up the wire areas, divide by the pipe, compare with the limit for that count.

**Ask your agent:** “Will four 1/0 THHN and a #6 ground fit in 2-inch EMT?”<br>
[Learn it yourself](../knowledge/calculations/conduit-fill-study.md) · [See it drawn](../examples/visuals/building-wire.md) · `conduit-fill`

### 03 · Commercial service load

[<img src="../docs/assets/spellbook/service-load.svg" width="100%" alt="Bar chart: the bid needs 117 A on phase A and passes the 125 A main; the addendum with 30 kW of heat needs 165 A and fails both the 125 A main and the 150 A 1/0 copper.">](../examples/calculations/northline/README.md)

Mechanical changed the heat after bid. Find out if the service you priced still works.

**Ask your agent:** “Mechanical went from 18 to 30 kW of heat. Does our 125 A service still work?”<br>
[Learn it yourself](../knowledge/calculations/commercial-service.md) · [Worked example](../examples/calculations/northline/README.md) · `commercial-service-study`

### 04 · Adding a motor

[<img src="../docs/assets/spellbook/adding-a-motor.svg" width="100%" alt="Three motors on a 400 V feeder, 20 A, 10 A and a new 30 A fan motor. The motor group goes from 35 A to 67.5 A and feeder demand from 60 to 82.5 kVA, over the 80 kVA allowed.">](../knowledge/calculations/commercial-addition.md)

Add a motor to a feeder that already has motors. The biggest one sets the extra 25%.

**Ask your agent:** “We’re adding a 30 A exhaust fan motor to this feeder. Does it still work?”<br>
[Learn it yourself](../knowledge/calculations/commercial-addition.md) · [How the agent runs it](../workflows/commercial-addition.md) · `commercial-addition`

### 05 · Motor start voltage dip

[<img src="../docs/assets/spellbook/motor-start.svg" width="100%" alt="Voltage at the transformer drops 12 percent when the motor starts, then recovers. 600 A starting current over 250 A transformer current times 5 percent impedance is 12 percent.">](../knowledge/calculations/motor-start.md)

Estimate how far the voltage sags at the transformer when a big motor starts.

**Ask your agent:** “The new chiller pulls 600 A starting on a 250 A, 5% transformer. How bad is the dip?”<br>
[Learn it yourself](../knowledge/calculations/motor-start.md) · [How the agent runs it](../workflows/motor-start.md) · `motor-start`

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
<summary>Layout and field quantities</summary>

- [Check marks for an offset, saddle or 90](../src/ohmni_calc/skills/offset-bend/SKILL.md) · `offset-bend`
- [See the geometry of a rolling offset](../workflows/visual-toolkit.md) · `rolling-offset`
- [Compare bends across a rack](../src/ohmni_calc/skills/parallel-rack/SKILL.md) · `parallel-rack`
- [Estimate one tier and the load on each rod](../src/ohmni_calc/skills/trapeze-weight/SKILL.md) · `trapeze-weight`
- [Study a fixture grid and lighting level](../src/ohmni_calc/skills/lighting-layout/SKILL.md) · `lighting-layout`
- [Compare net concrete with the allowance](concrete-volume.md) · `concrete-volume`
- [Convert units without changing the quantity](unit-conversion.md) · `unit-convert`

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
