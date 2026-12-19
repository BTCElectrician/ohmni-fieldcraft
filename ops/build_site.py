"""Build the spell book website's Python bundle and calculator list from the repository's own code.

The website (docs/site/) runs the real calculators in the browser through Pyodide. This script
packs the engine source files the browser needs into docs/site/py/fieldcraft.zip and writes
docs/site/py/manifest.json: one entry per spell card whose tool is registered, with that tool's
own registered example and questions, the card's lesson input when it names one, and the menus
from docs/site/choices.json. It also stamps index.html and card.html with a hash of the page's
own script and style. Everything is committed so GitHub Pages can serve the folder as is.

  uv run python ops/build_site.py           rebuild both files
  uv run python ops/build_site.py --check   fail if either file no longer matches the code
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs" / "site"
BUNDLE = SITE / "py" / "fieldcraft.zip"
MANIFEST = SITE / "py" / "manifest.json"
CARDS = SITE / "cards.json"
CHOICES = SITE / "choices.json"
ASSETS = ("site.css", "site.js", "worker.mjs")
PAGES = ("index.html", "card.html")
STAMP = re.compile(r'((?:href|src)=")(site\.(?:css|js))(?:\?v=[0-9a-f]*)?"')
IMAGES = ROOT / "docs" / "assets" / "spellbook"
REBUILD = "uv run python ops/build_site.py"
# Python files and the data files read at run time. Skill pages, contracts and notes stay out.
PACKAGES = {"ohmni_calc": ("*.py", "*.json"), "ohmni_fieldcraft": ("*.py", "resources/references/*.json")}
ZIP_TIME = (1980, 1, 1, 0, 0, 0)
sys.path[:0] = [str(ROOT / "src")]


def bundle_files() -> dict[str, bytes]:
    """Every file the browser needs, by its path inside the zip, with line endings made LF."""
    files = {}
    for package, patterns in PACKAGES.items():
        base = ROOT / "src" / package
        for pattern in patterns:
            for path in base.rglob(pattern):
                if "__pycache__" in path.parts:
                    continue
                name = path.relative_to(ROOT / "src").as_posix()
                files[name] = path.read_bytes().replace(b"\r\n", b"\n")
    return dict(sorted(files.items()))


def bundle_id(files: dict[str, bytes]) -> str:
    digest = hashlib.sha256()
    for name, data in files.items():
        digest.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
    return digest.hexdigest()[:16]


def zip_bytes(files: dict[str, bytes]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in files.items():
            info = zipfile.ZipInfo(name, ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, data)
    return out.getvalue()


def _choices(prop: dict) -> list:
    # A field that takes one fixed word (a Literal of one value, such as the 2023 edition) is a "const".
    options = [prop, *prop.get("anyOf", [])]
    return [value for option in options for value in [*option.get("enum", []), *(
        [option["const"]] if "const" in option else [])]]


def _scalar(prop: dict) -> bool:
    options = prop.get("anyOf") or [prop]
    return all(option.get("type") in {"string", "number", "integer", "boolean", "null"} for option in options)


def _yes_no(prop: dict) -> bool:
    types = {option.get("type") for option in (prop.get("anyOf") or [prop])}
    return "boolean" in types and types <= {"boolean", "null"}


def _toolkit_fields(schema: dict, example: dict) -> dict:
    """Plain hints from a toolkit tool's own input schema: choices and optional top-level fields."""
    required = set(schema.get("required", []))
    fields = {}
    for key, prop in schema.get("properties", {}).items():
        hint = {}
        if _choices(prop):
            hint["choices"] = _choices(prop)
        if _yes_no(prop):
            hint["yes_no"] = True
        if key not in required:
            hint["optional"] = True
        if key not in example and key not in required and _scalar(prop):
            hint["extra"] = True
        if hint:
            fields[key] = hint
    return fields


def tool_entry(name: str) -> dict | None:
    """What the page needs to know about one tool, read from its own registration."""
    from ohmni_calc import REGISTRY

    if name in REGISTRY:
        reg = REGISTRY[name]
        return {"kind": "engine", "summary": reg["summary"], "example": reg["example"],
                "talk": reg["talk"], "editions": list(reg["supported_editions"])}
    from ohmni_fieldcraft.services.tools import TOOLS

    if name in TOOLS:
        tool = TOOLS[name]
        return {"kind": "toolkit", "summary": tool.summary, "example": tool.example,
                "fields": _toolkit_fields(tool.input_model.model_json_schema(), tool.example)}
    return None


def manifest(files: dict[str, bytes]) -> dict:
    cards = json.loads(CARDS.read_text(encoding="utf-8"))
    choices = json.loads(CHOICES.read_text(encoding="utf-8"))
    tools, inputs, hidden = {}, {}, {}
    for card in cards:
        name = card["tool"]
        paths = [("card image", IMAGES / card["image"]), ("lesson", ROOT / card["lesson"])]
        if card.get("input"):
            paths.append(("input file", ROOT / card["input"]))
        missing = [label for label, path in paths if not path.is_file()]
        entry = tool_entry(name)
        if entry is None:
            missing.append("registered tool")
        if missing:
            hidden[card["number"]] = f"{name}: waiting for its " + " and ".join(missing)
            continue
        if entry["kind"] == "engine":
            for key in ("menus", "alternatives"):
                if name in choices[key]:
                    entry[key] = choices[key][name]
        tools[name] = entry
        if card.get("input"):
            inputs[card["number"]] = json.loads((ROOT / card["input"]).read_text(encoding="utf-8"))
    # The bridge is fetched beside the zip; its bytes join the hash so a changed bridge is never served stale.
    bridge = (SITE / "py" / "bridge.py").read_bytes().replace(b"\r\n", b"\n")
    return {"bundle": bundle_id({**files, "site/py/bridge.py": bridge}), "assets": assets_id(),
            "tools": tools, "inputs": inputs, "hidden": hidden}


def assets_id() -> str:
    """One stamp for the page's own script, style and worker, so a new deploy is never served from an old cache."""
    return bundle_id({name: (SITE / name).read_bytes().replace(b"\r\n", b"\n") for name in ASSETS})


def stamped(html: str, stamp: str) -> str:
    return STAMP.sub(lambda m: f'{m.group(1)}{m.group(2)}?v={stamp}"', html)


def manifest_text(data: dict) -> str:
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def stale(root_bundle: Path = BUNDLE, root_manifest: Path = MANIFEST) -> list[str]:
    """What no longer matches the code. Compares contents, so a different zlib cannot trip it."""
    files = bundle_files()
    problems = []
    try:
        with zipfile.ZipFile(root_bundle) as archive:
            built = {name: archive.read(name) for name in archive.namelist()}
    except (OSError, zipfile.BadZipFile):
        built = {}
    if built != files:
        changed = sorted(name for name in files.keys() | built.keys() if files.get(name) != built.get(name))
        problems.append(f"{root_bundle.name} differs from the code in: {', '.join(changed[:8])}"
                        + (f" and {len(changed) - 8} more" if len(changed) > 8 else ""))
    try:
        current = json.loads(root_manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        current = None
    if current != manifest(files):
        problems.append(f"{root_manifest.name} differs from the registered tools and docs/site/cards.json")
    stamp = assets_id()
    for page in PAGES:
        html = (SITE / page).read_text(encoding="utf-8")
        if stamped(html, stamp) != html:
            problems.append(f"{page} links an old site.css or site.js")
    return problems


def build() -> None:
    files = bundle_files()
    BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    BUNDLE.write_bytes(zip_bytes(files))
    data = manifest(files)
    MANIFEST.write_text(manifest_text(data), encoding="utf-8", newline="\n")
    for page in PAGES:
        path = SITE / page
        path.write_text(stamped(path.read_text(encoding="utf-8"), data["assets"]), encoding="utf-8", newline="\n")
    print(f"Wrote {BUNDLE.relative_to(ROOT).as_posix()} ({len(files)} files, {BUNDLE.stat().st_size // 1024} KB) "
          f"and {MANIFEST.relative_to(ROOT).as_posix()} ({len(data['tools'])} cards live)")
    for number, why in data["hidden"].items():
        print(f"Hidden until ready: card {number} ({why})")


def main(argv: list[str]) -> int:
    if "--check" in argv:
        problems = stale()
        for problem in problems:
            print(f"site bundle is stale: {problem}. Rebuild with: {REBUILD}")
        return 1 if problems else 0
    build()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
