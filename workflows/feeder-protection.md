# Check a source-confirmed ordinary feeder breaker candidate

Use [the strict method](../knowledge/calculations/feeder-protection.md), not an automatic breaker selector.

1. Establish the actual Article220 feeder continuous/noncontinuous current basis, with no prior continuous multiplier, and same-conductor base/adjusted ampacity and source conditions. Unknown load, exception, thermal, material or termination facts hold the comparison. This tool does not reconstruct an unfactored lighting minimum.
2. Confirm ordinary ungrounded AC feeder/copper8AWG-or-larger scope and every special-case exclusion. This path applies no240.4(B) next-size rule. Do not label its numerical failure a universal violation; other methods need their own complete source/applicability review.
3. Have the host inspect the authorized private2023 240.6(A) source for the independently selected standard candidate rating. Obtain actual fixed-trip inverse-time device rating evidence, voltage/poles/listing applicability and a separate fault/interrupting assessment. Record exact sources and electrician confirmation. Do not infer a protective rating from bus/disconnect capacity or invent a standard rating.
4. Run registered `feeder-protection-2023`. Canonical shared kernels calculate the ordinary load minimum and direct conductor upper, then compare the supplied candidate without intermediate display rounding. No next-rating search or setting adjustment occurs. Use the [fictional field-shape example](../examples/calculations/feeder-protection.json) only for software practice; its53A value is not an actual source standard rating.
5. Preserve original input/result/readable receipt with hashes. For a changed conductor or device, reconfirm its source and applicability and rerun. Compare both lower and upper failures; an ampacity-only feeder study is not the same comparison. Keep grounding/bonding, interrupting/coordination performance, all remaining protection requirements and installation approval separate.

Service230.90 remains outside this method because the local original source has a documented gap; public development proposals are not adopted law. Practice confirmations are authored simulation, not actual electrician, voice/device acceptance or qualified/independent technical review.


When the supplied feeder basis comes from a balanced parent, retain its complete canonical raw handoff/source/parent SHA and both upward confirmation fields. The protection consumer verifies and uses those same raw operands; dropping the handoff changes the calculation. Unknown/malformed handoff, phase/basis or prior load classification must remain held rather than silently reusing displayed currents.
