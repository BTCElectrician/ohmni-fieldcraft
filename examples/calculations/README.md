# Practice calculations

[Browse all calculators and checks](../../tools/README.md). Tell your agent which
example to open and ask it to show the saved worksheet. Use these files for
practice only. They are inputs, so the calculator still needs to run.

- **Size a commercial service.** [Northline Studio](northline/README.md) follows a heater change from the mechanical schedule to the electrical estimate.
- **Check a known answer.** [40 kW at 240 V single phase](electrical-power.json)
  with 0.8 power factor gives **208.33 A**.
- **See a limit stay open.** Compare [one diameter](conduit-fill-study.json)
  with [mixed diameters](conduit-fill-mixed-study.json). The second gives
  **11% occupied area** with no allowable percentage supplied.
- **Compare pull directions.** Try the [whole route](cable-route.json)
  or one [straight](cable-pull.json), [incline](cable-incline.json),
  [bend](cable-bend.json) or [sidewall check](cable-sidewall.json).
- **Follow a service.** Start with the [Bullhead City drawings](bullhead-city-service/README.md)
  or work through the [office service](commercial-service.json),
  [feeder](commercial-feeder.json) and [neutral](commercial-unbalanced.json).
- **Check a load.** Try the [lighting](lighting-load.json) and
  [receptacle demand](office-receptacle-demand.json) examples.

## Try a transformer calculation

These are practice jobs. Tell your agent which one you want to work through;
it can open the example, ask you what you think, run the calculation, and then
show the answer. You do not need to fill anything out.

For more reps, say: “Give me 10 fictional transformer-current problems, one
at a time. Let me answer first, then check each one with Fieldcraft and show
the substituted math.” You can also ask for a printable set with the answer
key after the questions. Use [the EXN75T3H walkthrough](../../modules/transformers/EXN75T3H.md)
to learn the current formula, but keep fictional practice numbers separate
from that real manufacturer's data.

| Say this | What you can learn |
| --- | --- |
| “Show me the [power example](electrical-power.json).” | Convert 40 kW at 0.8 power factor to 50 kVA, then find line current at 240 V single phase. |
| “Walk me through the [transformer load](transformer-capacity.json).” | A 175 A load at 208 V three phase works out to about 63.05 kVA. Compare it with a supplied 75 kVA rating. |
| “Help me check the [rated currents](transformer-nameplate.json).” | At 75 kVA, calculate about 90.21 A at 480 V and 208.18 A at 208 V. |
| “Why won't it choose a size in the [motor-starting example](transformer-withheld.json)?” | See why load kVA alone does not settle a transformer choice when motor starting matters. |

The load and project conditions in these examples are fictional. The
[Schneider Electric transformer FAQ](https://www.se.com/us/en/faqs/FA101694/)
provides a published capacity example, but it does not confirm that a
particular transformer is suitable for your job. Check the actual equipment,
load, starting duty and project design before making a field decision.
