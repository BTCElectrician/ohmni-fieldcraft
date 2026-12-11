# Fieldcraft calculators

Your agent runs these for you. You describe the job; it prepares the numbers,
runs the calculator, and explains the answer. The calculators exist so the
math comes from checked code every time, not from the model's memory.

| Calculator | What it answers |
| --- | --- |
| [Unit conversion](unit-conversion.md) | Feet to meters, cubic feet to cubic yards, and other listed conversions |
| [Concrete volume](concrete-volume.md) | Rectangular pours such as a duct bank, with displacement and allowance kept separate |
| [Transformer and power](../workflows/transformer-capacity.md) | Single-phase or three-phase current, kVA, nameplate currents and capacity comparisons |
| [Conduit fill, box fill, rolling offsets](../workflows/visual-toolkit.md) | Area and volume math with a printable picture |

The calculators use only the numbers supplied to them. They do not authorize
work, purchase material, approve equipment, or design electrical systems.

## For the agent

From this repository root, with Python 3.12+ and [uv](https://docs.astral.sh/uv/):

```text
uv run fieldcraft tools                      # list the calculators
uv run fieldcraft tools concrete-volume      # input schema and an example request
uv run fieldcraft calculate concrete-volume --input request.json
```

Keep request files and results in the job's private folder, not in this
repository. If the calculators cannot run, say so; never substitute model
arithmetic for a calculator result.
