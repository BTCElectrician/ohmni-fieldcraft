"""The optional matching-bend DXF. Skips cleanly when the drawings add-on (ezdxf) is not installed."""
import copy

import pytest

import ohmni_calc

ezdxf = pytest.importorskip("ezdxf")

from ohmni_fieldcraft.documents.matching_bend_dxf import (
    TITLE,
    export_matching_bend_dxf,
    main,
)


def _example():
    return copy.deepcopy(ohmni_calc.REGISTRY["matching-bend"]["example"])


def test_plan_has_layers_real_dimensions_and_a_title_block(tmp_path):
    path = export_matching_bend_dxf(_example(), tmp_path / "plan.dxf")
    doc = ezdxf.readfile(path)
    assert doc.header["$INSUNITS"] == 1          # inches
    assert len(doc.audit().errors) == 0
    msp = doc.modelspace()
    layers = {e.dxf.layer for e in msp}
    assert {"EXISTING", "EXISTING-CL", "NEW", "NEW-CL", "MARKS", "DIMS", "TITLE"} <= layers
    measured = sorted(round(d.get_measurement(), 3) for d in msp.query("DIMENSION"))
    # shot spacing, gap, centerline spacing, start mark, both radii: the worksheet's own numbers
    assert measured == [1.0, 1.809, 3.505, 11.495, 15.0, 36.0]
    texts = [e.dxf.text for e in msp.query("TEXT")]
    assert TITLE in texts
    assert TITLE.startswith("Ohmni Fieldcraft ") and TITLE.endswith(" matching bends")
    assert [t for t in texts if t in {str(n) for n in range(1, 11)}] == [str(n) for n in range(1, 11)]


def test_offset_and_command_line(tmp_path):
    import json
    inp = tmp_path / "input.json"
    inp.write_text(json.dumps(dict(_example(), angle=30, offset_depth_in=12)), encoding="utf-8")
    out = tmp_path / "offset.dxf"
    assert main(["--input", str(inp), "--output", str(out)]) == 0
    texts = [e.dxf.text for e in ezdxf.readfile(out).modelspace().query("TEXT")]
    assert "mark 1" in texts and "mark 2" in texts


def test_bad_input_is_refused_in_words(tmp_path, capsys):
    import json
    inp = tmp_path / "input.json"
    inp.write_text(json.dumps(dict(_example(), gap_in=None)), encoding="utf-8")
    assert main(["--input", str(inp), "--output", str(tmp_path / "x.dxf")]) == 2
    assert "gap_in" in capsys.readouterr().err
