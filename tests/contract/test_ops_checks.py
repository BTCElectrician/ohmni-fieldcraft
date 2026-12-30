from pathlib import Path

import pytest

from ops.check import (
    in_git_checkout,
    validate_architecture,
    validate_skill_discovery,
    validate_workflow_routes,
)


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


def test_both_hosts_discover_the_canonical_skills() -> None:
    validate_skill_discovery()


@pytest.mark.parametrize(
    ("fault", "error"),
    [
        ("missing", ".agents skills differ"),
        ("orphan", ".claude skills differ"),
        ("description", "discovery header differs"),
        ("misroute", "wrong canonical skill link"),
        ("guide", "skill not linked"),
    ],
)
def test_misconfigured_skill_discovery_fails(tmp_path: Path, fault: str, error: str) -> None:
    route = Path("skills/fieldcraft-example/SKILL.md")
    header = "---\nname: fieldcraft-example\ndescription: Read an example.\n---\n"
    path = tmp_path / route
    path.parent.mkdir(parents=True)
    path.write_text(header + "Shared procedure.\n", encoding="utf-8")
    codex, claude = tmp_path / ".agents" / route, tmp_path / ".claude" / route
    link = f"[Read](../../../{route.as_posix()})\n"
    for wrapper in (codex, claude):
        wrapper.parent.mkdir(parents=True)
        wrapper.write_text(header + link, encoding="utf-8")
    guide = tmp_path / "AGENT_GUIDE.md"
    guide.write_text(f"[Example]({route.as_posix()})\n", encoding="utf-8")
    validate_skill_discovery(tmp_path)
    validate_workflow_routes(tmp_path)

    if fault == "missing":
        codex.unlink()
    elif fault == "orphan":
        claude.parent.rename(claude.parent.with_name("fieldcraft-orphan"))
    elif fault == "description":
        claude.write_text(header.replace("Read an", "Edit an") + link, encoding="utf-8")
    elif fault == "misroute":
        claude.write_text(header + "[Read](../../../skills/other/SKILL.md)\n", encoding="utf-8")
    else:
        guide.write_text("No links.\n", encoding="utf-8")
    with pytest.raises(SystemExit, match=error):
        validate_skill_discovery(tmp_path)
        validate_workflow_routes(tmp_path)


def test_an_orphan_workflow_fails_the_route_check(tmp_path: Path) -> None:
    (tmp_path / "workflows").mkdir()
    (tmp_path / "workflows" / "routed.md").write_text("# Routed\n", encoding="utf-8")
    (tmp_path / "workflows" / "orphan.md").write_text("# Orphan\n", encoding="utf-8")
    (tmp_path / "AGENT_GUIDE.md").write_text("| \"Do it.\" | [routed](workflows/routed.md) |\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="workflows/orphan.md"):
        validate_workflow_routes(tmp_path)
    (tmp_path / "workflows" / "orphan.md").unlink()
    validate_workflow_routes(tmp_path)


def test_an_orphan_calculator_page_fails_the_route_check(tmp_path: Path) -> None:
    steps = tmp_path / "calculators" / "steps"
    steps.mkdir(parents=True)
    for name in ("guided", "listed", "orphan"):
        (steps / f"{name}.md").write_text(f"# {name}\n", encoding="utf-8")
    (tmp_path / "calculators" / "README.md").write_text("- [listed](steps/listed.md)\n", encoding="utf-8")
    (tmp_path / "AGENT_GUIDE.md").write_text("[guided](calculators/steps/guided.md)\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="calculators/steps/orphan.md"):
        validate_workflow_routes(tmp_path)
    (steps / "orphan.md").unlink()
    validate_workflow_routes(tmp_path)


def test_whitespace_check_is_skipped_outside_git(tmp_path: Path) -> None:
    """A downloaded ZIP has no .git; ops/check.py must not crash on its last step there."""
    assert in_git_checkout(tmp_path) is False
