"""Keep pre-gate regression tests focused on the underlying arithmetic and town rules."""

import pytest

from ohmni_calc import edition_policy


_COMPARISON_FILES = {
    "test_box_fill.py",
    "test_conduit_fill.py",
    "test_continuous_load.py",
    "test_fault_current.py",
    "test_load_study.py",
    "test_local_codes.py",
    "test_offset_bend.py",
    "test_one_line_study.py",
    "test_parallel_rack.py",
    "test_pulling_tension.py",
    "test_round_five.py",
    "test_round_seven.py",
    "test_round_six.py",
    "test_trapeze_weight.py",
    "test_voltage_drop.py",
    "test_wire_derating.py",
}


@pytest.fixture(autouse=True)
def underlying_comparisons(request, monkeypatch):
    # The separate edition policy tests call the unpatched public engine.
    if request.path.name in _COMPARISON_FILES:
        monkeypatch.setattr(edition_policy, "_hold", lambda result: None)
