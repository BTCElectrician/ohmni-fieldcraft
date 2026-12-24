# Practice calculations

[Browse all calculators and checks](../../tools/README.md). For learning
on your own, start with the lessons in the
[spell book](../../tools/README.md#the-spell-book). Most other
notes below are method notes written for a reviewer, so they read denser.
The small *input* links open the file the calculator reads. Hand one to your agent if you'd rather it run the
numbers and show you the saved worksheet. Use these for practice only.

- **Size a commercial service.** [Northline Studio](northline/README.md) follows a heater change from the mechanical schedule to the electrical estimate.
- **Check a known answer.** [40 kW at 240 V single phase](../../START-HERE.md#check-the-math)
  with 0.8 power factor gives **208.33 A**. ([input](electrical-power.json))
- **See a limit stay open.** Read the [conduit fill study](../../knowledge/calculations/conduit-fill-study.md),
  then compare [one diameter](conduit-fill-study.json) with
  [mixed diameters](conduit-fill-mixed-study.json) (inputs). The second gives
  **11% occupied area** with no allowable percentage supplied.
- **Compare pull directions.** Read about the [whole route](../../knowledge/calculations/cable-route.md)
  or one [straight](../../knowledge/calculations/cable-pull.md),
  [incline](../../knowledge/calculations/cable-incline.md),
  [bend](../../knowledge/calculations/cable-bend.md) or
  [sidewall check](../../knowledge/calculations/cable-sidewall.md).
  Inputs: [route](cable-route.json), [straight](cable-pull.json),
  [incline](cable-incline.json), [bend](cable-bend.json),
  [sidewall](cable-sidewall.json).
- **Follow a service.** Start with the [Bullhead City drawings and saved worksheets](bullhead-city-service/README.md)
  or read the office [service](../../knowledge/calculations/commercial-service.md)
  and [feeder](../../knowledge/calculations/commercial-feeder.md) notes.
  Inputs: [service](commercial-service.json), [feeder](commercial-feeder.json),
  [unbalanced neutral](commercial-unbalanced.json).
- **More spell book lessons.** [Motor branch circuit](../../knowledge/calculations/motor-circuit.md),
  [wire derating](../../knowledge/calculations/wire-derating.md),
  [available fault current](../../knowledge/calculations/fault-current.md),
  [load study from meter data](../../knowledge/calculations/load-study.md) and
  [motor start voltage dip](../../knowledge/calculations/motor-start.md).
  Inputs: [motor](exhaust-fan-motor-circuit.json), [derating](mechanical-room-derating.json),
  [fault current](panel-la-fault-current.json), [monthly bills](office-load-study-bills.json),
  [chiller start](chiller-motor-start.json).
- **Check a load.** Read the [lighting](../../knowledge/calculations/lighting-load.md) and
  [receptacle demand](../../knowledge/calculations/receptacle-demand.md) notes.
  Inputs: [lighting](lighting-load.json),
  [office receptacles](office-receptacle-demand.json).

## Try a transformer calculation

These are practice jobs. Read the lesson yourself, or tell your agent which
one you want to work through; it can open the example, ask you what you
think, run the calculation, and then show the answer. You do not need to
fill anything out.

For more reps, say: “Give me 10 fictional transformer-current problems, one
at a time. Let me answer first, then check each one with Fieldcraft and show
the substituted math.” You can also ask for a printable set with the answer
key after the questions. Use [the EXN75T3H walkthrough](../../modules/transformers/EXN75T3H.md)
to learn the current formula, but keep fictional practice numbers separate
from that real manufacturer's data.

| Read it yourself | Or ask your agent | What you can learn |
| --- | --- | --- |
| [Power to current](../../knowledge/calculations/transformer-capacity.md#the-math) | “Show me the power example.” ([input](electrical-power.json)) | Convert 40 kW at 0.8 power factor to 50 kVA, then find line current at 240 V single phase. |
| [Size from a load](../../knowledge/calculations/transformer-capacity.md#worked-example) | “Walk me through the transformer load.” ([input](transformer-capacity.json)) | A 175 A load at 208 V three phase works out to about 63.05 kVA. Compare it with a supplied 75 kVA rating. |
| [Rated currents](../../modules/transformers/EXN75T3H.md) | “Help me check the rated currents.” ([input](transformer-nameplate.json)) | At 75 kVA, calculate about 90.21 A at 480 V and 208.18 A at 208 V. |
| [When to stop and ask](../../knowledge/calculations/transformer-capacity.md#when-to-stop-and-ask) | “Why won't it choose a size in the motor-starting example?” ([input](transformer-withheld.json)) | See why load kVA alone does not settle a transformer choice when motor starting matters. |

The load and project conditions in these examples are fictional. The
[Schneider Electric transformer FAQ](https://www.se.com/us/en/faqs/FA101694/)
provides a published capacity example, but it does not confirm that a
particular transformer is suitable for your job. Check the actual equipment,
load, starting duty and project design before making a field decision.
