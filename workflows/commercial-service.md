# Carry a complete ordinary office inventory into a service study

Use [the bounded method](../knowledge/calculations/commercial-service.md). A feeder study does not establish the complete service load or its equipment ratings.

Start with the job's current one-line, service and load schedules, and equipment
records. Name each source and revision before asking for facts that remain
missing. If sources disagree about a load or rating, keep the alternatives;
this service tool has no source-conflict field. Leave confirmations for
disputed facts unconfirmed so the affected study holds. If separate exploratory
runs use assumed confirmations, label the assumptions on each saved scenario;
their numerical outcomes do not resolve the disagreement or establish a
capacity verdict until the controlling facts are established.

1. Establish the whole service boundary from drawings, circuits and source equipment evidence. Independently confirm every service-inventory category, not merely the previous feeder's not-served labels. Confirm the same office load basis covers ALL served loads. Missing, special or uncertain loads stop this ordinary path. Do not assume HVAC or other equipment is absent from the service because it was absent from one feeder.
2. Preserve existing canonical lighting/receptacle and actual-load classifications with their source/continuous/demand history. No lighting minimum division or relabeling is permitted. The executable conservative load/minimum/inventory gates and exact confirmed current split must pass.
3. Confirm non-dwelling all-others230.79(D), more than two circuits, one single-phase AC service/disconnect and the same supplied voltage. Use the host to privately inspect the authorized2023 source for the selected minimum and exact provision; obtain electrician confirmation. Other service categories, multiple disconnects or special systems are held.
4. Independently source the SERVICE conductor's base ampacity, adjustment base and actual applicable factors, with same-conductor/terminal confirmation. Do not reuse feeder physical conditions blindly: service and feeder raceways, counts, temperatures and conductors can differ. Provide separate disconnect and bus ampere/voltage ratings from actual equipment documentation, not interrupting kA or an inferred utility transformer capacity. Confirm ordinary use/application. Never copy tables into Fieldcraft.
5. Execute `commercial-service-2023` using the [invented field-shape example](../examples/calculations/commercial-service.json). Review service-specific pre/post/minimum comparisons and the separate equipment-rating comparisons. The prior feeder conductor is not a prerequisite and is not a service bottleneck. Save readable/result/input receipts with hashes.
6. Preserve the original before a changed service conductor, equipment rating, load inventory or classification. Rerun the canonical tool, keeping every source/confirmation explicit. A sufficient numerical comparison is not protection/grounding/listing/utility acceptance or installation approval. Do not interpret equipment rating-minus-load as spare capacity to add loads.

Protection under230.90 is deliberately outside this method because the original local source sequence has an identified gap. Development records are corroboration, not automatically adopted2023 law. Source authorization, qualified review and actual field/utility acceptance remain open; authored confirmations are software rehearsal only.


For a separately confirmed balanced three-phase service, use the [invented balanced field shape](../examples/calculations/commercial-service-three-phase.json). Independently confirm the WHOLE service inventory and L-L/per-line equipment scope, clear the single-phase assertion, and preserve the balanced parent's raw-current/source confirmation. Canonical code uses the SAME raw C/N as feeder/protection for per-line ampacity thresholds and converts capacities to whole-system kVA using sqrt(3). Do not pass upward displays as raw currents, use L-N as L-L, assume a balanced allocation or claim neutral/special-system analysis.
