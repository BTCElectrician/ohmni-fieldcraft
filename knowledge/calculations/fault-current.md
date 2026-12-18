# Available fault current

<img src="../../docs/assets/spellbook/fault-current.svg" width="100%" alt="One-line: a 300 kVA, 208Y/120 V, 3.5 percent transformer feeds switchboard MSB, then 40 feet of 3/0 copper to Panel LA. At nameplate impedance the transformer can push 23,792 A; at Panel LA it is 14,574 A, and the high figure the check uses is 16,726 A, 167 percent of the panel's 10,000 A rating. MSB checks at 28,047 A, 67 percent of its 42 kA rating.">

[Back to the spell book](../../tools/README.md) · [Method record](#method-record)

## Learn it yourself

When something shorts, the current is limited only by what's between the
short and the source: the transformer and the wire. Near a big transformer
that can be tens of thousands of amps. Every breaker and panel has a label
saying how much fault current it can safely interrupt or withstand, like
10 kA or 22 kA. If the fault where it sits is bigger than that, the breaker
may not clear it. It can blow apart instead.

So the question is simple: **how much fault current can reach this board,
and is the rating on the label bigger?**

Here's how a foreman earns his keep with it. A panel shows up rated
10,000 A because that's what the supplier had. It's going in 40 feet from a
switchboard that can see well over 20,000 A. Nobody upstream caught it. You
did, before it was energized.

### The math

| Step | How |
| --- | --- |
| Transformer full-load amps | kVA × 1000 ÷ (1.732 × volts), three phase |
| Most at nameplate impedance (infinite bus) | full-load amps ÷ (impedance % ÷ 100) |
| Transformer ohms | (volts ÷ 1.732) ÷ that current |
| Wire ohms | resistance and reactance per 1,000 ft × length ÷ 1,000 ÷ sets |
| Fault at the board | (volts ÷ 1.732) ÷ total ohms |

The **impedance** on the nameplate, like 3.5%, is what holds the fault back.
A lower impedance means more fault current.

**Infinite bus** means you assume the utility behind the transformer is
perfectly stiff, with nothing holding the current back before the
transformer. That's the most the transformer can push at its nameplate
impedance, so it's the safe number when you don't have a letter from the
utility. Real units can come in a little under the nameplate impedance, so
the calculator's checked figure goes higher still (see below).

Wire has two kinds of ohms: plain resistance (R) and reactance (X), the
push-back from AC. They don't add straight. Add all the Rs, add all the Xs,
then combine once at the end: total ohms = √(R² + X²). The calculator splits
the transformer's ohms into R and X with a typical ratio for its size, and
takes wire values from the code's AC resistance and reactance table.

### Worked example

A **300 kVA, 208Y/120 V** pad-mount transformer, nameplate impedance
**3.5%**, with a 1,000 A main. No utility letter. It feeds switchboard
**MSB**, rated **42 kA**. From MSB, **40 feet** of **3/0 copper** in EMT runs
to **Panel LA**, rated **10 kA**. A 10 hp and a 7.5 hp motor run on this
transformer.

1. Full-load amps: 300 × 1000 ÷ (1.732 × 208) = **832.7 A**.
2. Most at nameplate impedance: 832.7 ÷ 0.035 = **23,792 A** at the
   transformer terminals and MSB. The checked figure at MSB is higher,
   28,047 A, for the safe-side reasons below.
3. Transformer ohms: 120.1 ÷ 23,792 = 0.00505 Ω. Split at the typical ratio
   for this size, that's R 0.00122 Ω and X 0.00490 Ω.
4. Wire: 3/0 copper in steel pipe is 0.079 Ω of R and 0.052 Ω of X per
   1,000 ft. For 40 ft: R 0.00316 Ω and X 0.00208 Ω.
5. Add them: R 0.00438, X 0.00698. Total √(0.00438² + 0.00698²) = 0.00824 Ω.
6. Fault at Panel LA: 120.1 ÷ 0.00824 = **14,574 A**.

That's already over the 10,000 A panel. The calculator then works the
**high figure**, the one it checks against the label, and it leans high on
purpose:

- the impedance taken 10% under the nameplate, since real units vary;
- the wire cold, at 25°C, so it has less resistance;
- the motors feeding current back into the fault, four times their
  full-load amps: 4 × 55 = 220 A;
- a fault from one phase to ground, which near a wye transformer can run a
  little higher than all three phases together.

Its high figure at Panel LA is **16,726 A**: **167%** of the 10,000 A rating.
That fails. MSB checks at 28,047 A, 67% of its 42 kA rating, and passes.

What a foreman does with that: don't energize LA. Tell the engineer. The fix
is theirs to pick, like a higher-rated panel, a listed series combination
with the breaker upstream, or a current-limiting device.

### Try these

1. A 500 kVA, 480Y/277 V transformer has 5.75% impedance. With no utility
   letter, what's the most it can push at its terminals?
2. In the example, Panel LA moves to the far end of the building, 120 feet
   from MSB on the same 3/0 copper. Is the 10 kA panel OK now?

<details>
<summary>Answers</summary>

1. Full-load: 500 × 1000 ÷ (1.732 × 480) = 601.4 A. Most at nameplate
   impedance: 601.4 ÷ 0.0575 = 10,459 A. The calculator's high figure is higher still.
2. The extra wire pulls it down a lot. The calculator's high figure at LA is
   8,941 A, 89% of 10,000 A. That's under the rating but over the 85% line,
   so it comes back MARGINAL: the engineer has to confirm it. Close isn't a
   pass.

</details>

### When to stop and ask

- **The figure is over the rating, or within 85% of it.** The engineer
  decides the fix. Never swap in a different breaker on your own.
- **The label shows a series rating,** or more than one interrupting
  number, or a number at a lower voltage than the system (65 kA at 240 V
  says nothing about 480 V). Ask for the device's own rating at this
  voltage, or the maker's listed combination.
- **There's more than one source.** A tie breaker that can close, a second
  transformer in parallel, or a generator that can run in parallel can
  roughly double the figure.
- **The transformer is a bank of three, a delta, or has a high leg,** or the
  system is 240 V three-phase. Those need their own study.
- **Equipment has its own short-circuit current rating (SCCR),** like a
  control panel, a rooftop unit or a fire pump controller. It has to be at
  least the fault where it's connected too.
- **You're at the service.** Outside of homes, the service gear gets the
  available fault current and the date it was figured marked on it in the
  field (believed to match 110.24; check your book). If the utility changes
  the transformer, the number gets checked again.

This is not an arc flash study. A lower fault current can mean a slower trip
and more arc energy. Your engineer needs both of the calculator's figures
for that.

### Have your agent check you

> Run fault-current. One 300 kVA transformer, grounded wye secondary, 208 V
> three-phase, 3.5%, 1,000 A main, no utility letter, motors 10 and 7.5 hp.
> Terminals are MSB, molded case rated 42,000. Panel LA: 40 ft one way, one
> set of 3/0 copper in EMT, molded case rated 10,000. Show me the worksheet.

## Method record

The record below is what the calculator follows and what a reviewer checks.

**Tool.** `fault-current`, in the Fieldcraft calc engine. The agent follows
[its instructions](../../src/ohmni_calc/skills/fault-current/SKILL.md). Its
rules and 42 hand cases are in the engine's contract,
`src/ohmni_calc/contracts/fault-current.md`. The worked example's input is
[panel-la-fault-current.json](../../examples/calculations/panel-la-fault-current.json);
every number above, and in the practice answers, was produced by running it
or a one-line change of it. The hand steps 3 to 6 reproduce the tool's
lower figure from its own printed ohms. A test reruns them so the card and
this page can't drift from the tool.

**What it does.** One transformer feeding alone, and one chain of feeders
below it, 600 V and under. At the terminals and at the end of each feeder
it gives two figures for every fault worked: a lower figure (nameplate
impedance, wire at 75°C, no motors) and a high figure (impedance 10% low,
wire at 25°C, motors at four times their full-load amps, six for 50 hp and
up), three-phase and line to ground. It applies the multiplying factor for
the device's test X/R, checks the high figure against each interrupting
rating, and calls 85% or under a pass, over 85% to 100% MARGINAL, and over
the rating a FAIL. With no utility figure it works an infinite bus. It holds
a three-phase check until the source is confirmed as one transformer with a
grounded-wye secondary.

**Code values and assumptions.** The conductor resistance and reactance per
1,000 ft (believed to match Chapter 9, Table 9) and the 75°C ampacity column
were checked against the printed 2023 NEC on 2026-12-10. The interrupting
rating requirement is believed to match 110.9, equipment short-circuit
ratings 110.10, and the service marking 110.24; check your book. The 10%
impedance allowance, the typical X/R by transformer size, the motor
multipliers, the 0.85 zero-sequence ratio, the device test X/R values and
the 85% line are industry figures or this pack's own lines, not code
values, and the worksheet says which is which.

**What it does not cover.** A second source, a tree of feeders (use
one-line-study), transformer banks and delta secondaries, medium-voltage
gear, current-limiting fuses upstream, the primary feeder's own impedance,
voltage above nominal, breaker coordination, and arc flash energy or PPE
(arc-flash-prep gathers what the engineer needs). It never says the gear
passes inspection.
