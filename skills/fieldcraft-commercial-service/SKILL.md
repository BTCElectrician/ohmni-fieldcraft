---
name: fieldcraft-commercial-service
description: Check a commercial electrical service as drawn and compare an equipment addition using project records and Fieldcraft calculators, including phase, neutral and protection limits.
---

# Commercial service and equipment changes

Read SOUL and the agent guide (in the checkout or printed by `fieldcraft agent-guide`); apply the electrician's `my-shop.md` if available. Keep job inputs and results in an authorized job folder outside the toolkit. Use the host to discover and read files; do not ask the electrician to transcribe available records.

Start with the job's drawing log and current one-line, detailed load and panel schedules, electrical and mechanical drawings, specs, utility information, equipment submittals and prior studies as available. Identify the service boundary, topology, voltages, equipment and source revision. Distinguish drawn, installed and proposed conditions; retain conflicts and unknowns. Ask only for facts that materially change the answer after checking the records. Check exact schedule entries with `load-schedule` before using a rounded total; preserve both and their provenance.

For a request to check the service and add equipment, first establish and explain the as-drawn baseline, then run a separate named what-if for the requested addition. Describe the change in connected load and, where the inputs support it, demand and phase requirements, neutral and protection. An explicitly requested duplicate may be studied with the same drawn connection as a conditional assumption, clearly separated from confirmation of the actual new product or installation. Missing demand, neutral, fault or protection evidence should hold the affected conclusion, not prevent independently supported conditional arithmetic.

## When the drawing prints a panel schedule

Most drawings print a phase-assigned panel schedule but not the engineer's phase-by-phase demand calculation. That is enough to finish the study. Do not stop with `load_basis_established` false and an empty `loads` list.

1. If the job folder holds an Ohmni Oracle export, run `oracle-panel-rows` to copy the panel's rows out of it, as [use an Oracle export](../../workflows/use-an-oracle-export.md) says, then check the rows that drive the answer on the printed sheet. Otherwise write each printed row down with the schedule's own fields (`circuit_number`, `load_name`, `poles`, `trip`, `phase_a`, `phase_b`, `phase_c`, `load_classification`) and a `source`.
2. Mark each loaded row from the drawing: `continuous`, `nonlinear` and `demand_category` (`receptacle` or `none`). The tool refuses a row without them and never guesses from the load name.
3. Run `fieldcraft calculate panel-schedule-loads`, then merge its `commercial_service_study_input` into the `commercial-service-study` input. Use the conductor count it computed.
4. Fill the rest from the drawing. Label what the drawing does not say as assumed, for the electrician to confirm: 30°C ambient, 90°C insulation, ordinary installation, ABC phase sequence.
5. Keep the fault check open unless a utility fault record and the device interrupting rating are in hand. Never invent them.

The [panel-schedule-loads skill](../../src/ohmni_calc/skills/panel-schedule-loads/SKILL.md) has the details. The [Bullhead City example](../../examples/calculations/bullhead-city-service/README.md) runs this path on a public drawing.

## Workflows

Use these canonical workflows as applicable, including their input and applicability requirements:

- [Commercial service in the calculator engine](../../workflows/engine-calculations.md) for the phase, neutral, ampacity and protection study of one ordinary commercial wye service. Get the jurisdiction, governing date and schedule edition from the job records when they establish those facts. Keep a local HOLD in the baseline and each what-if that depends on the same unverified references.
- [Commercial addition](../../workflows/commercial-addition.md) for the baseline and incremental equipment comparison, source conflicts and conditional duplicate connection.
- [The calculator engine](../../workflows/engine-calculations.md)'s `hvac-equipment` for one air conditioning or refrigeration unit's branch circuit, and its `motor-feeder` for one feeder to motors, compressors and marked units.
- [Unbalanced commercial study](../../workflows/commercial-unbalanced.md) for supported phase and neutral phasors; do not invent power factors, phase mapping, demand treatment or harmonic bounds.
- [Commercial office service study](../../workflows/commercial-service.md) only for its complete, confirmed ordinary office inventory and supported topology.
- [Service protection](../../workflows/service-protection.md) for a separately sourced service device and conductor comparison, with fault and equipment ratings independently established.

Use a working installed `fieldcraft` entrypoint or the checkout's existing virtual environment when available; otherwise use `uv run fieldcraft` from the checkout. Discover schemas and examples with `fieldcraft tools <calculator>`, write private input JSON, then run `fieldcraft calculate <calculator> --input <path> --output-directory <job folder>` using that entrypoint. A completed calculation saves its validated input, structured result and readable sheet together; an invalid or incomplete call does not create that packet, so preserve the request and response separately. Read the status, questions, disposition, reasons and sheet; a completed call may still hold particular conclusions. Preserve prior runs and source notes. Do not substitute mental arithmetic if a required calculator is unavailable. Explain what was checked, the change, conditional assumptions and unresolved evidence in plain language with source references. Results are practice and review material pending qualified technical review, not engineering or installation approval.

The wheel includes this skill and its linked calculation workflows as resources; it does not install a host discovery adapter. The adapters require the source checkout. Host-native skill discovery remains unverified.

When the electrician asks for practice, offer the fictional [air-handler exercise](practice/exercise.md); use the separate [worked answer](practice/worked-answer.md) only after their attempt or when requested.
