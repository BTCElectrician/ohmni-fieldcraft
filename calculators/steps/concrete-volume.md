# Calculator: rectangular concrete volume

Natural action: “Calculate this supplied rectangular volume and allowance.”
Result: gross cubic feet plus net, allowance, and total cubic yards rounded to
0.01 yd³. It is a quantity check, not electrical, structural, or ordering advice.

```text
uv run fieldcraft calculate concrete-volume --input concrete.json
```

Every dimension, displacement, extra, and allowance must be supplied explicitly.
For the warehouse example, 3 ft × 2 ft × 90 ft is 540 ft³; with 10% allowance,
the result is 20.00 yd³ net, 2.00 yd³ allowance, 22.00 yd³ total. See
[the editable warehouse input](../../examples/warehouse/concrete.json).
