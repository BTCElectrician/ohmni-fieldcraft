"""Unit conversion and concrete quantity services with calculation receipts."""

import hashlib
import json
from decimal import Decimal
from uuid import uuid4

from pydantic import ConfigDict, Field, StrictStr, field_validator

from ohmni_fieldcraft.calculations.concrete_volume import calculate as calculate_concrete
from ohmni_fieldcraft.calculations.units import UNITS, convert
from ohmni_fieldcraft.contracts.base import StrictModel
from ohmni_fieldcraft.contracts.electrical import Number
from ohmni_fieldcraft.contracts.results import IncompleteInput
from ohmni_fieldcraft.documents.electrical import literal, source_reference


class InputModel(StrictModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class UnitConvertInput(InputModel):
    value: Number | None = None
    source_unit: StrictStr = Field(description=f"Supported units: {', '.join(sorted(UNITS))}. Choose a compatible pair.")
    target_unit: StrictStr = Field(description=f"Supported units: {', '.join(sorted(UNITS))}. Choose a compatible pair.")
    scenario_id: StrictStr | None = None
    source_refs: list[StrictStr] = Field(default_factory=list)


class UnitConvertOutput(StrictModel):
    value: StrictStr
    source_unit: StrictStr
    target_unit: StrictStr
    method_id: StrictStr = "U01.unit-conversion.v2"
    limitations: list[StrictStr] = Field(default_factory=lambda: ["Only explicitly listed compatible conversions are supported."])
    receipt: dict
    markdown: StrictStr


def unit_convert(request: UnitConvertInput) -> UnitConvertOutput:
    if request.value is None:
        raise IncompleteInput("value", "What quantity should be converted?", "decimal string", request.source_unit)
    value = f"{convert(request.value, request.source_unit, request.target_unit):f}"
    snapshot = {"value": request.value, "source_unit": request.source_unit, "target_unit": request.target_unit}
    receipt = _receipt("U01.unit-conversion.v2", snapshot, {"value": value, "unit": request.target_unit}, request.scenario_id, request.source_refs, ["Only explicitly listed compatible conversions are supported."])
    receipt["precision"] = "28 significant decimal digits, ROUND_HALF_EVEN; exact 12 inches per foot and 0.3048 meters per international foot."
    receipt["method_source"] = "https://www.nist.gov/document/nist-hb-44-2024-appendix-c-general-tables-units-measurement"
    markdown = _sheet("Unit conversion", receipt)
    return UnitConvertOutput(value=value, source_unit=request.source_unit, target_unit=request.target_unit, receipt=receipt, markdown=markdown)


class ConcreteVolumeInput(InputModel):
    width_ft: Number | None = None
    height_ft: Number | None = None
    length_ft: Number | None = None
    displacement_ft3: Number | None = None
    extra_ft3: Number | None = None
    allowance_fraction: Number | None = None
    scenario_id: StrictStr | None = None
    source_refs: list[StrictStr] = Field(default_factory=list)

    @field_validator("allowance_fraction")
    @classmethod
    def allowance_range(cls, value: str | None) -> str | None:
        if value is not None and Decimal(value) > 1:
            raise ValueError("allowance_fraction is a fraction between 0 and 1; write 10% as 0.10")
        return value


class ConcreteVolumeOutput(StrictModel):
    gross_ft3: StrictStr
    net_yd3: StrictStr
    allowance_yd3: StrictStr
    total_yd3: StrictStr
    method_id: StrictStr
    limitations: list[StrictStr]
    tolerance: StrictStr
    receipt: dict
    markdown: StrictStr


def concrete_volume(request: ConcreteVolumeInput) -> ConcreteVolumeOutput:
    required = (("width_ft", "What is the supplied rectangular width?", "ft"), ("height_ft", "What is the supplied rectangular height?", "ft"), ("length_ft", "What is the supplied rectangular length?", "ft"), ("displacement_ft3", "What supplied displacement volume should be subtracted? Use 0 if none.", "ft3"), ("extra_ft3", "What supplied extra volume should be added? Use 0 if none.", "ft3"), ("allowance_fraction", "What explicit allowance fraction applies? Use 0 if none.", None))
    for field, prompt, unit in required:
        if getattr(request, field) is None:
            raise IncompleteInput(field, prompt, "decimal string", unit)
    inputs = {key: value for key, value in request.model_dump().items() if key not in {"scenario_id", "source_refs"}}
    result = calculate_concrete(**inputs)
    result["receipt"] = _receipt(result["method_id"], inputs, {"gross": {"value": result["gross_ft3"], "unit": "ft3"}, "net": {"value": result["net_yd3"], "unit": "yd3"}, "allowance": {"value": result["allowance_yd3"], "unit": "yd3"}, "total": {"value": result["total_yd3"], "unit": "yd3"}}, request.scenario_id, request.source_refs, result["limitations"])
    result["receipt"]["precision"] = "100 significant decimal digits; cubic-yard outputs rounded to 0.01 yd3 HALF_UP."
    result["receipt"]["method_description"] = "Rectangular gross volume = width × height × length; net = gross − displacement + extra; allowance = net × supplied fraction; total = net + allowance; 27 ft3 per yd3."
    result["receipt"]["method_source"] = "https://www.nist.gov/document/nist-hb-44-2024-appendix-c-general-tables-units-measurement"
    result["markdown"] = _sheet("Rectangular concrete quantity", result["receipt"])
    return ConcreteVolumeOutput.model_validate(result)


def _receipt(method_id: str, input_snapshot: dict, result_quantities: dict, scenario_id: str | None, source_refs: list[str], limitations: list[str]) -> dict:
    encoded = json.dumps(input_snapshot, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return {"schema_version": "calculation-result.v1", "calculation_id": str(uuid4()), "method_id": method_id, "input_snapshot": input_snapshot, "input_hash": hashlib.sha256(encoded).hexdigest(), "scenario_id": scenario_id, "disposition": "calculated", "result_quantities": result_quantities, "assumptions": [], "missing_inputs": [], "limitations": limitations, "source_refs": source_refs, "verification_state": "unverified"}


def _sheet(title: str, receipt: dict) -> str:
    lines = [f"# {title}", "", "**Study result. Confirm supplied values; technical review is pending.**",
             "", "## Results", ""]
    quantities = receipt["result_quantities"]
    if "unit" in quantities:
        lines.append(f"**{quantities['value']} {quantities['unit']}**")
    else:
        for key in ("total", "net", "allowance", "gross"):
            quantity = quantities[key]
            lines.append(f"- {key.capitalize()} **{quantity['value']} {quantity['unit']}**")
    lines += ["", "## Inputs", ""]
    lines += [f"- {literal(key)}: {literal(str(value))}" for key, value in receipt["input_snapshot"].items()]
    lines += [f"- Scenario: {literal(receipt['scenario_id']) if receipt['scenario_id'] is not None else 'not supplied'}"]
    lines += [f"- Source: {source_reference(source)}" for source in receipt["source_refs"]]
    lines += ["", "## Method and limits", "", f"- Method: {literal(receipt['method_id'])}",
              f"- {receipt['precision']}", f"- Input SHA-256: {receipt['input_hash']}"]
    if receipt.get("method_description"):
        lines.append(f"- {receipt['method_description']}")
    if receipt.get("method_source"):
        lines.append(f"- Method source: {source_reference(receipt['method_source'])}")
    lines += [f"- {literal(limit)}" for limit in receipt["limitations"]]
    return "\n".join(lines) + "\n"
