from decimal import Decimal, Inexact, Rounded, localcontext

import pytest

from ohmni_fieldcraft.calculations.concrete_volume import calculate
from ohmni_fieldcraft.calculations.units import convert
from ohmni_fieldcraft.services.tools import run


def test_warehouse_concrete_fixture():
    result = calculate("3", "2", "90", "0", "0", "0.10")
    assert result["net_yd3"] == "20.00"
    assert result["allowance_yd3"] == "2.00"
    assert result["total_yd3"] == "22.00"


def test_units_and_invalid_concrete_inputs():
    assert convert("27", "ft3", "yd3") == 1
    with pytest.raises(ValueError, match="incomplete"):
        calculate(None, "2", "90", "0", "0", "0.10")
    with pytest.raises(ValueError, match="displacement"):
        calculate("3", "2", "90", "541", "0", "0.10")


def test_units_reject_nonfinite_unknown_and_ignore_ambient_precision():
    for value in ("NaN", "Infinity", "", "oops"):
        with pytest.raises(ValueError):
            convert(value, "ft", "m")
    with pytest.raises(ValueError):
        convert("1", "bananas", "bananas")
    with localcontext() as context:
        context.prec = 3
        assert convert("12345.6789", "ft", "m") == Decimal("3762.96292872")


def test_unit_conversion_uses_its_own_context_for_repeating_values():
    expected = convert('1', 'ft3', 'yd3')
    with localcontext() as context:
        context.prec = 3
        context.Emin, context.Emax = -4, 4
        context.traps[Inexact] = context.traps[Rounded] = True
        assert convert('1', 'ft3', 'yd3') == expected
        assert convert('65', 'kA', 'A') == Decimal(65000)
        assert convert('65000', 'A', 'kA') == Decimal(65)


def test_real_power_is_not_silently_converted_to_apparent_power():
    result = run('unit-convert', {'value': '40', 'source_unit': 'kW', 'target_unit': 'kVA'})
    assert result.status == 'invalid_input'
    assert not result.data


def test_calculation_receipts_retain_original_inputs_and_hashes():
    first = run("concrete-volume", {"width_ft": "3", "height_ft": "2", "length_ft": "90", "displacement_ft3": "0", "extra_ft3": "0", "allowance_fraction": "0.10", "source_refs": ["field-note"]})
    second = run("concrete-volume", {"width_ft": "4", "height_ft": "2", "length_ft": "90", "displacement_ft3": "0", "extra_ft3": "0", "allowance_fraction": "0.10"})
    assert first.status == second.status == "completed"
    receipt = first.data["receipt"]
    assert receipt["input_snapshot"]["width_ft"] == "3"
    assert receipt["source_refs"] == ["field-note"]
    assert receipt["input_hash"] != second.data["receipt"]["input_hash"]


@pytest.mark.parametrize(("allowance", "status", "total"), [
    ("10", "invalid_input", None),  # someone meaning 10 percent
    ("1.01", "invalid_input", None),
    ("0.10", "completed", "22.00"),
    ("1", "completed", "40.00"),  # 100 percent allowance doubles the net volume
    ("0", "completed", "20.00"),
])
def test_concrete_allowance_is_a_fraction_between_zero_and_one(allowance, status, total):
    result = run("concrete-volume", {"width_ft": "3", "height_ft": "2", "length_ft": "90", "displacement_ft3": "0", "extra_ft3": "0", "allowance_fraction": allowance})
    assert result.status == status
    if total is None:
        assert result.errors[0].field == "allowance_fraction" and result.errors[0].next_action
    else:
        assert result.data["total_yd3"] == total


def test_inch_conversion_uses_exact_twelve_and_reports_method():
    forward = run("unit-convert", {"value": "12", "source_unit": "in", "target_unit": "ft"})
    reverse = run("unit-convert", {"value": "1", "source_unit": "ft", "target_unit": "in"})
    assert forward.data["value"] == "1"
    assert reverse.data["value"] == "12"
    assert forward.data["method_id"] == "U01.unit-conversion.v2"
    assert "28 significant" in forward.data["markdown"]


def test_conversion_does_not_inherit_callers_rounding_mode():
    from decimal import ROUND_DOWN, localcontext

    request = {"value": "1", "source_unit": "in", "target_unit": "ft"}
    normal = run("unit-convert", request).data["value"]
    with localcontext() as context:
        context.rounding = ROUND_DOWN
        changed = run("unit-convert", request).data["value"]
    assert changed == normal
