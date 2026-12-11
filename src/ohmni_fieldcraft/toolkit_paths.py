"""Where the toolkit's own files live, and the one guard that keeps job records out of them."""

import tomllib
from importlib.resources import files
from importlib.resources.abc import Traversable
from pathlib import Path

CHECKOUT_ROOT = Path(__file__).resolve().parents[2]


class InsideCheckout(ValueError):
    """A destination that would put job records inside the toolkit itself."""


def is_toolkit_checkout(folder: Path) -> bool:
    manifest = folder / "pyproject.toml"
    if not manifest.is_file():
        return False
    try:
        name = tomllib.loads(manifest.read_text(encoding="utf-8")).get("project", {}).get("name")
    except (ValueError, OSError):
        return False
    return name == "ohmni-fieldcraft"


def reject_inside_checkout(destination: Path) -> None:
    """Refuse a destination in or below a Fieldcraft checkout; job records live elsewhere."""
    for parent in (destination, *destination.parents):
        if is_toolkit_checkout(parent):
            raise InsideCheckout("destination must be outside the toolkit checkout")


def toolkit_file(checkout_relative: str, packaged_relative: str) -> Traversable:
    """A source checkout's copy wins when present; otherwise the copy packaged into the wheel."""
    local = CHECKOUT_ROOT / checkout_relative
    if is_toolkit_checkout(CHECKOUT_ROOT) and local.exists():
        return local
    return files("ohmni_fieldcraft.resources").joinpath(packaged_relative)
