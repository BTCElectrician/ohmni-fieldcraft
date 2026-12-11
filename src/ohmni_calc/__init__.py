"""Ohmni calc: field and system electrical math an electrician can run and read."""
from . import core, tables, svg, chicago  # noqa: F401
from .core import REGISTRY, run  # noqa: F401

# Calculator modules register themselves on import.
import importlib, pkgutil

for _m in pkgutil.iter_modules(__path__):
    if _m.name.startswith("calc_"):
        importlib.import_module(f"{__name__}.{_m.name}")

# Every NEC table is registered with its 2017 values; reads see NEC 2023 by default (tables.DEFAULT_EDITION),
# and a run that needs 2017 switches its own context only (tables.use_edition).
