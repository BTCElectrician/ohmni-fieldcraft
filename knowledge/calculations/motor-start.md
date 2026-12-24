# Motor start voltage dip

<img src="../../docs/assets/spellbook/motor-start.svg" width="100%" alt="At the transformer, 600 A starting current on a 250 A transformer at 5 percent impedance. The maker's quick figure is a 12 percent dip; with the motor's current falling as the voltage falls it is at most 10.71 percent. Both are over the job's own 10 percent limit, so it does not pass this estimate. Transformer only.">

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
the impedance. That's the maker's quick figure.

The quick figure holds the motor's starting current fixed. A real motor's
current falls a little as the voltage falls, so the dip comes out less. Let
the current fall the way a fixed impedance would, and the dip is the quick
figure ÷ (1 + the quick figure). That's the most it can be when the motor
and the transformer have the same X/R (ratio of reactance to resistance); a
different X/R makes it lower still. Neither is a low end: both are high for
the transformer alone.

### The math

| Step | How |
| --- | --- |
| Transformer rated secondary amps | from the nameplate, or kVA × 1000 ÷ (1.732 × volts) |
| Times rated current | motor starting amps ÷ transformer rated amps |
| Quick figure | times rated current × impedance % |
| With the current falling | quick ÷ (1 + quick), with quick as a fraction |

The starting amps are the motor's **locked-rotor** current: what it pulls
with the shaft not yet turning. Get it from the motor data or the
manufacturer. Don't guess with "six times running amps." A soft starter or
drive changes it, so use the number for how this motor will actually start.

### Worked example

This is a practice job. A new chiller motor pulls **600 A** locked-rotor.
The transformer feeding it is rated **250 A** on its 208 V secondary, with
**5%** impedance. The engineer allows a **10%** dip at the transformer for
this job. That's the job's own number, not a code limit.

1. Times rated current: 600 ÷ 250 = 2.4
2. Quick figure: 2.4 × 5% = **12%**
3. With the current falling: 0.12 ÷ 1.12 = **10.71%**
4. Against the 10% limit: both are over, so it **does not pass this
   estimate**. A study with the real X/R can come out lower, so ask the
   engineer for one before changing the motor or the transformer.

If the limit were 12%, the quick figure would be within it and it passes:
the transformer's share only. At 11% the quick figure is over and the other
is within: marginal, and a study decides.

### Try these

1. A 75 kVA, 208 V three-phase transformer has 5.5% impedance. A motor on it
   pulls 400 A locked-rotor. About how big is the dip?
2. Same transformer. The motor data shows a soft starter holds starting
   current to 250 A. Now what?

<details>
<summary>Answers</summary>

1. Rated amps: 75,000 ÷ (1.732 × 208) = 208 A. Times rated: 400 ÷ 208 =
   1.92. Quick figure: 1.92 × 5.5% = 10.6%. With the current falling:
   0.106 ÷ 1.106 = 9.6%.
2. 250 ÷ 208 = 1.20. Quick figure: 1.20 × 5.5% = 6.6%. The starter cut the
   dip by more than a third.

</details>

### When to stop and ask

Both figures are for the transformer alone. Not in either:

- **The utility**, which drops some voltage before the transformer.
- **The wire** from the transformer to the motor.
- **Other motors running** on the same transformer.

A pass is the transformer's share only.

Stop and ask when:

- **The quick figure reaches 100% or more.** It has broken down: the motor
  is far too big for this transformer. Recheck the numbers, then ask for a
  starting study.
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
> 250 A on the secondary with 5% impedance, against the job's 10% limit.
> Show me the worksheet.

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

The second figure treats the motor as a fixed impedance Zm (its locked-rotor
current at rated voltage) behind the transformer impedance Zt, both per unit on
the transformer: |Zt| = Z%, |Zm| = rated ÷ locked-rotor current, so the quick
figure d = |Zt| ÷ |Zm|. The dip is 1 − |Zm| ÷ |Zt + Zm|. Because
|Zt + Zm| ≤ |Zt| + |Zm|, it is at most d ÷ (1 + d), with equality only at
equal X/R; for example 600 A on 250 A at 5% gives 10.71% at equal angles,
9.55% with the motor 30° off the transformer and 7.50% at 50°. A motor whose
current stays fixed dips at most d. So d is always the higher figure, and
d ÷ (1 + d) is the highest a fixed-impedance motor gives; neither is a lower
bound. With a supplied limit the tool passes when d is within it, is marginal
when d is over and d ÷ (1 + d) within, and fails when both are over or d has
reached 100%. Against the quick figure alone, nothing that passed now fails
and no new pass appears; only a quick figure of exactly 100% against a 100%
limit, which passed before, now fails as broken down. Method id
`motor-start.transformer-dip.v2`.

This transformer-only approximation does not model supply or conductor
impedance, other connected loads, starting sequence, motor torque or starter
behavior. It is not a complete starting study or equipment approval. Confirm
locked-rotor current rather than assuming a multiplier. Results use 80-digit
decimal arithmetic, round to 12 decimal places half up for reporting, and
compare against any limit before display rounding. Qualified technical review
and native-host acceptance are pending.
