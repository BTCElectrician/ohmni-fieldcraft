from pathlib import Path

import pytest

from ops.check import validate_architecture


def source(root: Path, relative: str, text: str) -> None:
    path = root / "src" / "ohmni_fieldcraft" / relative; path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text, encoding="utf-8")


def test_architecture_rejects_outward_dependency(tmp_path: Path) -> None:
    source(tmp_path, "contracts/model.py", "import ohmni_fieldcraft.services.tools\n")
    with pytest.raises(SystemExit, match="outward dependency"):
        validate_architecture(tmp_path)


def test_architecture_rejects_cycle(tmp_path: Path) -> None:
    source(tmp_path, "services/a.py", "import ohmni_fieldcraft.services.b\n")
    source(tmp_path, "services/b.py", "import ohmni_fieldcraft.services.a\n")
    with pytest.raises(SystemExit, match="dependency cycle"):
        validate_architecture(tmp_path)


def test_architecture_rejects_relative_import_cycle(tmp_path: Path) -> None:
    source(tmp_path, "services/a.py", "from . import b\n")
    source(tmp_path, "services/b.py", "from . import a\n")
    with pytest.raises(SystemExit, match="dependency cycle"):
        validate_architecture(tmp_path)


def test_architecture_accepts_acyclic_relative_import(tmp_path: Path) -> None:
    source(tmp_path, "services/a.py", "from . import b\n")
    source(tmp_path, "services/b.py", "x = 1\n")
    validate_architecture(tmp_path)


def test_architecture_rejects_package_init_export_cycle(tmp_path: Path) -> None:
    source(tmp_path, "services/__init__.py", "from . import a\n")
    source(tmp_path, "services/a.py", "from . import __init__\n")
    with pytest.raises(SystemExit, match="dependency cycle"):
        validate_architecture(tmp_path)


def test_architecture_rejects_absolute_from_import_cycle(tmp_path: Path) -> None:
    source(tmp_path, "services/a.py", "from ohmni_fieldcraft.services import b\n")
    source(tmp_path, "services/b.py", "from ohmni_fieldcraft.services import a\n")
    with pytest.raises(SystemExit, match="dependency cycle"):
        validate_architecture(tmp_path)


def test_architecture_accepts_absolute_from_import_acyclic(tmp_path: Path) -> None:
    source(tmp_path, "services/a.py", "from ohmni_fieldcraft.services import b\n")
    source(tmp_path, "services/b.py", "x = 1\n")
    validate_architecture(tmp_path)


def test_architecture_accepts_inward_acyclic_import(tmp_path: Path) -> None:
    source(tmp_path, "contracts/model.py", "x = 1\n")
    source(tmp_path, "services/runner.py", "from ohmni_fieldcraft.contracts import model\n")
    validate_architecture(tmp_path)
