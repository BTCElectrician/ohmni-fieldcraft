# Calculator: unit conversion

Use the calculator only for a stated number and compatible unit pair. Natural
action: “Convert this supplied quantity; do not change its meaning.” Result: a
JSON calculation receipt with the converted number and supplied source refs.

```text
uv run fieldcraft calculate unit-convert --input conversion.json
```

`conversion.json` example:

```json
{"value":"54","source_unit":"ft3","target_unit":"yd3","source_refs":["field-note-2026-09-08"]}
```

Supported pairs are in↔ft, ft↔m, ft³↔yd³, W↔kW, VA↔kVA, A↔kA, and Wh↔kWh. Missing,
invalid, incompatible, or unknown units fail instead of guessing. This tool does
not determine what quantity should be used or whether it is approved.
