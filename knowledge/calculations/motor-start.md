# Motor start voltage dip

<img src="../../docs/assets/spellbook/motor-start.svg" width="100%" alt="Voltage at the transformer drops 12 percent when the motor starts, then recovers. 600 A starting current over 250 A transformer current times 5 percent impedance is 12 percent.">

[Back to the spell book](../../tools/README.md) · [Method record](#method-record)

## Learn it yourself

A motor pulls several times its running amps for a moment when it starts.
That rush has to come through the transformer, and the transformer loses
some voltage inside itself when it carries current. Big rush, big loss. The
lights blink, and contactors and drives on the same transformer can drop out.

The **impedance** on the nameplate, like 5%, tells you how much voltage the
transformer loses inside itself at its full rated current. A starting motor
draws current at a low power factor, so nearly all of that loss shows up as
a voltage dip: about 5% at rated current, about 10% at twice rated current.
So the dip is roughly how many times rated current the motor pulls, times
the impedance.

### The math

| Step | How |
| --- | --- |
| Transformer rated secondary amps | from the nameplate, or kVA × 1000 ÷ (1.732 × volts) |
| Times rated current | motor starting amps ÷ transformer rated amps |
| Dip | times rated current × impedance % |

The starting amps are the motor's **locked-rotor** current: what it pulls
with the shaft not yet turning. Get it from the motor data or the
manufacturer. Don't guess with "six times running amps." A soft starter or
drive changes it, so use the number for how this motor will actually start.

### Worked example

A new chiller motor pulls **600 A** locked-rotor. The transformer feeding it
is rated **250 A** on its 208 V secondary, with **5%** impedance.

1. Times rated current: 600 ÷ 250 = 2.4
2. Dip: 2.4 × 5% = **12%**
3. At 208 V, that's about 208 × 0.88 = **183 V** at the transformer while
   the motor starts.

Is 12% OK? That depends on the project. The spec or the engineer sets the
limit. This page and the calculator never assume one.

### Try these

1. A 75 kVA, 208 V three-phase transformer has 5.5% impedance. A motor on it
   pulls 400 A locked-rotor. About how big is the dip?
2. Same transformer. The motor data shows a soft starter holds starting
   current to 250 A. Now what?

<details>
<summary>Answers</summary>

1. Rated amps: 75,000 ÷ (1.732 × 208) = 208 A. Times rated: 400 ÷ 208 =
   1.92. Dip: 1.92 × 5.5% = 10.6%.
2. 250 ÷ 208 = 1.20. Dip: 1.20 × 5.5% = 6.6%. The starter cut the dip
   by more than a third.

</details>

### When to stop and ask

This is a transformer-only estimate. The real dip is usually bigger, because:

- **The utility** drops some voltage before the transformer.
- **The wire** from the transformer to the motor drops more.
- **Other loads** already on the transformer are using some of it.

Stop and ask when:

- **The estimate is anywhere near the project's limit.** The engineer may
  need a full starting study.
- **No limit is given.** Ask what it is. Don't pick one yourself.
- **The motor starts often, or with others.** Two motors starting together
  add up.
- **Sensitive equipment shares the transformer,** such as drives, controls
  or IT gear.
- **The motor can start on a standby generator,** like a fire pump or a
  chiller on emergency power. A generator dips far more than a utility
  transformer. That's a generator sizing question for the engineer.

Starting torque, the starter and the motor's protection are separate
questions.

### Have your agent check you

> Run motor-start for 600 A locked-rotor current on a transformer rated
> 250 A on the secondary with 5% impedance. Show me the worksheet.

## Method record

The record below is what the calculator follows and what a reviewer checks.

[Schneider Electric FAQ FA102209](https://www.se.com/ca/en/faqs/FA102209/),
last modified 2025-12-15 and read 2026-11-08, gives a preliminary estimate of
transformer voltage drop as locked-rotor current divided by transformer rated
secondary current, multiplied by transformer impedance percentage. The source
addresses Schneider low-voltage transformers; verify its applicability to the
actual equipment. It discusses a typical voltage-drop target, but this tool
never adopts a default target. It takes an explicitly sourced project limit
only when supplied.

This transformer-only approximation does not model supply or conductor
impedance, other connected loads, starting sequence, motor torque or starter
behavior. It is not a complete starting study or equipment approval. Confirm
locked-rotor current rather than assuming a multiplier. Results use 80-digit
decimal arithmetic, round to 12 decimal places half up for reporting, and
compare against any limit before display rounding. Qualified technical review
and native-host acceptance are pending.
