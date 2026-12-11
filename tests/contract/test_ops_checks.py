from pathlib import Path

import pytest

from ops.check import validate_architecture, validate_workflow_routes


def test_source_checks_read_utf8_on_legacy_locale(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "src" / "ohmni_fieldcraft" / "example.py"
    source.parent.mkdir(parents=True)
    source.write_text('# Manufacturer calls it “primary current”.\n', encoding="utf-8")
    original_read = Path.read_text

    def legacy_read(path, encoding=None, errors=None):
        return original_read(path, encoding=encoding or "cp1252", errors=errors)

    monkeypatch.setattr(Path, "read_text", legacy_read)
    validate_architecture(tmp_path)


def test_every_workflow_is_routed_from_the_agent_guide() -> None:
    validate_workflow_routes()


def test_an_orphan_workflow_fails_the_route_check(tmp_path: Path) -> None:
    (tmp_path / "workflows").mkdir()
    (tmp_path / "workflows" / "routed.md").write_text("# Routed\n", encoding="utf-8")
    (tmp_path / "workflows" / "orphan.md").write_text("# Orphan\n", encoding="utf-8")
    (tmp_path / "AGENT_GUIDE.md").write_text("| \"Do it.\" | [routed](workflows/routed.md) |\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="workflows/orphan.md"):
        validate_workflow_routes(tmp_path)
    (tmp_path / "workflows" / "orphan.md").unlink()
    validate_workflow_routes(tmp_path)
