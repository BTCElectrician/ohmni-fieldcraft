"""Read-only adapters for the shared electrical math and calculation sheet."""

import hashlib
import json
from importlib.resources import files

from ohmni_fieldcraft.calculations.electrical_power import power_values
from ohmni_fieldcraft.calculations.transformer import calculate
from ohmni_fieldcraft.contracts.electrical import (
    CalculationRecord,
    PowerInput,
    PowerOutput,
    PowerRequest,
    TransformerInput,
    TransformerOutput,
)
from ohmni_fieldcraft.contracts.results import IncompleteInput
from ohmni_fieldcraft.documents.electrical import render


def require_load(request: PowerInput, prefix: str = "") -> None:
    if request.value is None:
        raise IncompleteInput(prefix + "value", "Supply the load quantity in the stated basis.", "decimal string", request.basis)
    if request.basis == "real_power_kw" and request.power_factor is None:
        raise IncompleteInput(prefix + "power_factor", "What is the supplied total load power factor? Do not assume unity.", "decimal string")


def record(request: PowerRequest | TransformerInput, method: str) -> CalculationRecord:
    raw = files("ohmni_fieldcraft.resources").joinpath("references/electrical-v1.json").read_bytes()
    reference = json.loads(raw)
    snapshot = request.model_dump(mode="json")
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    sources = list(request.source_refs)
    if isinstance(request, TransformerInput) and request.candidates:
        sources.append(request.candidates.source_ref)
    return CalculationRecord(
        method_id=method, reference_version=reference["version"],
        reference_sha256=hashlib.sha256(raw).hexdigest(),
        input_snapshot=snapshot, input_sha256=hashlib.sha256(encoded).hexdigest(),
        source_refs=sources, method_sources=[source["url"] for source in reference["sources"]],
        assumptions=["Supplied RMS voltage and current; supported single-phase or balanced three-phase basis.",
                     "kW is electrical input real power, not motor shaft output.",
                     "No inferred power factor, demand/diversity factor, or continuous-load factor.",
                     "Any reserve fraction is user-requested extra kVA, not a code multiplier."],
        limitations=["Technical review and native-host acceptance are pending; engineering use is not approved.",
                     "Inputs, source labels and candidate rating applicability are supplied, not independently verified by this tool.",
                     "No conductor, protection, grounding, code compliance, inrush, harmonic or thermal design.",
                     "Nameplate currents are nominal full-rating arithmetic, not predicted primary input current including losses.",
                     "Loading percent is a kVA ratio, not proof of thermal suitability or safe available capacity."],
        precision="80-digit Decimal arithmetic; sqrt(3) computed at that precision. Results rounded to 12 decimal places HALF_UP; capacity comparisons use unrounded values.",
    )


def electrical_power(request: PowerRequest) -> PowerOutput:
    require_load(request)
    values = power_values(request)
    evidence = record(request, "E01.electrical-power.v1")
    return PowerOutput(values=values, record=evidence, markdown=render(values, evidence))


def transformer_capacity(request: TransformerInput) -> TransformerOutput:
    if request.mode == "size_from_load":
        if request.load is None:
            raise IncompleteInput("load", "What supported load should the transformer serve?", "PowerInput")
        if request.reserve_fraction is None:
            raise IncompleteInput("reserve_fraction", "What extra capacity fraction do you request? Supply 0 for none.", "decimal string")
    elif request.rated_kva is None:
        raise IncompleteInput("rated_kva", "What kVA rating is shown on the transformer nameplate?", "decimal string", "kVA")
    if request.load:
        require_load(request.load, "load.")
    values = calculate(request)
    evidence = record(request, "T01.transformer-capacity.v1")
    return TransformerOutput(values=values, record=evidence, markdown=render(values, evidence))
