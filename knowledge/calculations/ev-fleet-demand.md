# A fleet depot's feeder and transformer

<img src="../../docs/assets/spellbook/ev-fleet-demand.svg" width="100%" alt="Two bars: with no management the feeder minimum is 1,330.0 A on a 1600 A device and 884.6 kVA on a 1,000 kVA transformer; with an energy management system at 600 A it is 787.5 A on an 800 A device and 523.8 kVA on a 750 kVA transformer.">

[Back to the spell book](../../tools/README.md) · [Method record](#method-record)

## Learn it yourself

A fleet comes home at the end of the shift and every truck plugs in. That is
the worst case for a feeder, and the code treats it that way: with no energy
management system, every charger counts in full. No demand factor. The
energy management system is what earns you a smaller feeder and a smaller
transformer, because it will not let the site pull more than its setpoint.

### The math

| Step | How |
| --- | --- |
| Each charger | Input off the plate. A DC fast charger's input is more than its output |
| EV load, no management | Every charger in full, spread over the lines, the highest line |
| EV load, managed | The energy management setpoint |
| Feeder minimum | 1.25 × (EV + other continuous load) + other noncontinuous load |
| Feeder device | The next standard size at or above the minimum |
| Feeder wire | Carries the minimum and the device protects it. Common sizes up to 600 kcmil unless you allow bigger, in parallel sets where one wire will not do |
| Transformer | 1.732 × volts × the highest line current ÷ 1000, then the next size up |
| Energy check | kWh the fleet needs ÷ hours on the chargers, against the setpoint |

### Worked example

A depot at 480 V three-phase. Four DC fast chargers, 150 kW out, 165 kVA in.
Twenty-four Level 2 chargers at 40 A, 208 V, for the vans. 30 A of other load
on the feeder, continuous. Copper, 75 C gear. The owner will run an energy
management system at 600 A. The fleet needs 3,600 kWh a night, and the trucks
sit 10 hours. The tool ran this.

1. DC fast: 4 × 165 kVA = 660 kVA. 660,000 ÷ (1.732 × 480) = **793.9 A**.
2. Level 2: 8 on each pair of lines, **240.2 A** a line. They run at 208 V
   on a 480 V feeder, so a transformer sits ahead of them. The tool says so
   and does not check that transformer.
3. EV load in full: **1,034.0 A**. With the other load: 1,064.0 A.
4. No management: 1.25 × 1,064.0 = **1,330.0 A**. A **1600 A** feeder,
   4 sets of 600 kcmil copper: over 800 A the wire has to carry the device,
   and 4 × 420 A = 1,680 A does. Three sets of 1000 kcmil would do it if the
   job allows wire that big; the tool sticks to the common sizes unless you
   say so. Transformer: 1.732 × 480 × 1,064.0 ÷ 1000 =
   **884.6 kVA**, so **1,000 kVA**. A 1600 A device at 480Y/277 V also
   brings ground-fault protection and arc energy reduction. The tool warns
   about both and leaves them for you to check.
5. Managed at 600 A: 1.25 × (600 + 30) = **787.5 A**. An **800 A** feeder,
   2 sets of 600 kcmil copper. Transformer: 1.732 × 480 × 630 ÷ 1000 =
   **523.8 kVA**, so **750 kVA**.
6. Energy: 3,600 kWh ÷ 10 hours = 360 kW. Every charger at full input adds
   up to 859.7 kVA. If the 600 A setpoint watches the whole feeder, the
   chargers get what the 30 A of other load leaves: 859.7 × (600 − 30) ÷
   1,034.0 = **473.9 kVA**. That covers 360 kW with room for the charger
   losses (396 kVA). The tool takes 1.10 kVA from the line for each kW
   into the trucks, or more when the chargers' own plates show worse:
   these say 165 kVA in for 150 kW out, exactly 1.10. That is average
   power, as if every truck is plugged in all night and charges evenly
   to the end. Late arrivals and the slow last part of a charge need
   more.

### Try these

1. Only the four DC fast chargers, nothing else on the feeder, no management.
2. Case above, but the setpoint is 300 kVA. Does the fleet still charge?

<details>
<summary>Answers</summary>

1. 793.9 A in full. 1.25 × 793.86 = 992.3 A, a 1000 A feeder. Transformer
   660 kVA, so 750 kVA.
2. No. 300 kVA is 360.84 A. With nothing else on the feeder, the four
   chargers get all of it: 300 kVA against 360 kW needed, short by 60 kW
   before any losses. Raise the setpoint, add hours, or add capacity.

</details>

### When to stop and ask

- **Somebody hands you a demand factor.** Without an energy management system
  there is none. Ask for the setpoint, or count every charger.
- **The transformer.** Hours of charging at full output keep it hot, and
  chargers make harmonics. Ask the engineer what margin to carry and whether it
  needs a K rating. Ask the utility what they will set.
- **150 kW on the brochure.** That is usually the output. Get the input line off
  the plate or the spec sheet.
- **Fault current and voltage drop.** Separate checks, not in this tool.
- **1000 A and up at 480 V.** The feeder needs ground-fault protection of
  equipment, and at 1200 A and up arc energy reduction. Believed to be 215.10
  and 240.87; check your book. The tool warns and stops there.
- **What the setpoint watches.** If it watches the chargers only, the other
  load sits on top of it. If it watches the whole feeder, the chargers get
  less. The tool sizes the feeder one way and checks the energy the other,
  so both come out on the safe side. Ask which it is.

### Which code applies to you

EV charging rules moved a lot between code editions. Find out which edition
your job is on before you trust a number. Every section number on this page
was written from memory and has not been checked against the printed code.
Check each one in your own book.

| Edition | What changes for EV charging |
| --- | --- |
| NEC 2017 | Each charger counts at its nameplate, as a continuous load. Load management can set the EV load on a service or feeder (believed 625.42). |
| NEC 2020 | Same as 2017, plus an amp setting that only qualified people can change can set the load (believed 625.42). The tools work a 2020 job both ways and hold it. |
| NEC 2023 | Each charger counts at least 7,200 VA in a feeder or service (believed 220.57). Energy management systems get their own rules (believed 625.42(A), 750.30 and 220.70). Chargers may share a circuit under energy management (believed 625.40); the tools still size one charger per circuit. |
| NEC 2026 | Not keyed yet. Like 2020, the tools work it both ways and hold it. |

The edition is only the start. Your city or state can amend it, and the
utility has its own rules for added load, new services and transformers. Some
cities also require a share of parking spaces to be EV ready. Work through
[checking local rules for new technology](../../workflows/check-local-rules-new-tech.md)
before you price or promise anything.


### Have your agent check you

> Run ev-fleet-demand for a 480 V depot with 4 DC fast at 165 kVA in and 150 kW
> out, 24 Level 2 at 40 A on 208 V, 30 A other load, copper, a 600 A setpoint,
> 3,600 kWh over 10 hours. Show me the worksheet.

## Method record

The calculator follows its contract,
`ev-fleet-demand` (in the calc engine's contracts folder). The
transformer sizes come from the transformer calculator's list. The EV code
values are listed in the [EV sources](../../docs/ev-sources.md), all unverified.
The practice values on this page were run through the tool.
