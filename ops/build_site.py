"""Build the spell book website's Python bundle and calculator list from the repository's own code.

The website (docs/site/) runs the real calculators in the browser through Pyodide. This script
packs the engine source files the browser needs into docs/site/py/fieldcraft.zip and writes
docs/site/py/manifest.json: one entry per spell card whose tool is registered, with that tool's
own registered example and questions, the card's lesson input when it names one, and the menus
from docs/site/choices.json. For each live card it writes docs/site/py/first/<tool>.json, the
card's starting inputs and the bridge's own result for them, so the page can draw the card's job
before Python has loaded. It also stamps the pages with one hash of the page's own files (site.css,
site.js, worker.mjs, kit/, scenes/, guides/, path/, fonts/): the site.css and site.js links get ?v=<hash>, and
the page's import map sends home.js and every module under kit/, scenes/, guides/ and path/ to the same ?v=<hash>, so a
module and the modules it imports always come from one deploy. Everything is committed so
GitHub Pages can serve the folder as is.

  uv run python ops/build_site.py           rebuild both files
  uv run python ops/build_site.py --check   fail if either file no longer matches the code
"""

from __future__ import annotations

import hashlib
import importlib.util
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
FIRST = SITE / "py" / "first"
ASSETS = ("site.css", "site.js", "worker.mjs", "home.css", "home.js")
# Folders whose files join the asset stamp: the live picture's modules and the self-hosted fonts.
ASSET_GLOBS = ("kit/*.js", "kit/*.css", "scenes/*.js", "guides/*.js", "path/*.js", "path/*.css", "path/*.json", "fonts/*.woff2")
MODULE_GLOBS = ("kit/*.js", "scenes/*.js", "guides/*.js", "path/*.js", "home.js")
PAGES = ("index.html", "card.html")
STAMP = re.compile(r'((?:href|src)=")((?:site|home|path/path|path/app)\.(?:css|js))(?:\?v=[0-9a-f]*)?"')
IMPORT_MAP = re.compile(r'(<script type="importmap">)(.*?)(</script>)', re.DOTALL)
IMAGES = ROOT / "docs" / "assets" / "spellbook"
SW = SITE / "sw.js"
SW_BLOCK = re.compile(r"(// ---- BUILD: written by ops/build_site\.py, do not edit by hand ----\n)(.*?)"
                      r"(\n// ---- END BUILD ----)", re.DOTALL)
# Files the offline worker may keep, and which of them are text (hashed with LF line endings, as served).
OFFLINE_TYPES = {".html", ".css", ".js", ".mjs", ".json", ".py", ".zip", ".woff2", ".svg", ".png", ".jpg", ".webp",
                 ".webmanifest"}
TEXT_TYPES = {".html", ".css", ".js", ".mjs", ".json", ".py", ".svg", ".webmanifest"}
PYODIDE_BASE = re.compile(r"https://cdn\.jsdelivr\.net/pyodide/v[0-9][^/\"']*/full/")
# Files the pages ask for with ?v=<stamp>, and which stamp.
STAMPED = {"site.css": "assets", "site.js": "assets", "worker.mjs": "assets", "home.css": "assets", "home.js": "assets",
           "py/fieldcraft.zip": "bundle", "py/bridge.py": "bundle"}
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
    first = {name: first_id(text) for name, text in first_texts(tools, inputs, cards).items()}
    return {"bundle": bundle_id({**files, "site/py/bridge.py": bridge}), "assets": assets_id(),
            "tools": tools, "inputs": inputs, "first": first, "hidden": hidden, "scenes": scene_names(),
            "pyodide": pyodide_base()}


def _bridge():
    spec = importlib.util.spec_from_file_location("spellbook_bridge", SITE / "py" / "bridge.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def first_texts(tools: dict, inputs: dict, cards: list) -> dict[str, str]:
    """py/first/<tool>.json for each live card: {"inputs", "result"}, the inputs the form starts on and the
    bridge's own result for them, so a page can draw the card's job, or a thumbnail of it, before Python loads."""
    bridge = _bridge()
    out = {}
    for card in cards:
        name = card["tool"]
        if name not in tools:
            continue
        if name in out:
            raise SystemExit(f"Two live cards name the tool {name}; py/first/ keeps one result per tool.")
        start = inputs.get(card["number"], tools[name]["example"])
        result = json.loads(bridge.run_tool(tools[name]["kind"], name, json.dumps(start)))
        out[name] = json.dumps({"inputs": start, "result": result}, indent=1, ensure_ascii=False) + "\n"
    return out


def first_id(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def asset_files() -> dict[str, bytes]:
    """The page's own files that one stamp covers, by path under docs/site/, line endings made LF."""
    names = list(ASSETS) + sorted({p.relative_to(SITE).as_posix() for g in ASSET_GLOBS for p in SITE.glob(g)})
    out = {}
    for name in names:
        data = (SITE / name).read_bytes()
        out[name] = data if name.endswith(".woff2") else data.replace(b"\r\n", b"\n")
    return out


def scene_names() -> list[str]:
    """Tools that have a live scene module, so the home page asks only for scenes that exist."""
    return sorted(path.stem for path in (SITE / "scenes").glob("*.js"))


def assets_id() -> str:
    """One stamp for the page's own files, so a new deploy is never served from an old cache or mixed with one."""
    return bundle_id(asset_files())


def import_map(stamp: str) -> str:
    """home.js and every module under kit/, scenes/, guides/ and path/, sent to its stamped address. The page reads it to know which exist."""
    modules = sorted({p.relative_to(SITE).as_posix() for g in MODULE_GLOBS for p in SITE.glob(g)})
    lines = ",\n".join(f'  "./{name}": "./{name}?v={stamp}"' for name in modules)
    return '{"imports": {\n' + lines + "\n}}"


def stamped(html: str, stamp: str) -> str:
    html = STAMP.sub(lambda m: f'{m.group(1)}{m.group(2)}?v={stamp}"', html)
    return IMPORT_MAP.sub(lambda m: f"{m.group(1)}\n{import_map(stamp)}\n{m.group(3)}", html)


def offline_files() -> dict[str, list]:
    """Every file the offline worker may keep: [hash, bytes, group]. Groups: "shell" is saved when the worker
    installs, "engine" (the calculators' zip) and "image" (card pictures) when used or when asked."""
    found = {}
    for path in sorted(SITE.rglob("*")):
        rel = path.relative_to(SITE).as_posix()
        if (path.is_file() and path != SW and path.suffix in OFFLINE_TYPES
                and not any(part.startswith(".") for part in rel.split("/"))):
            found[rel] = (path, "engine" if rel == "py/fieldcraft.zip" else "shell")
    for card in json.loads(CARDS.read_text(encoding="utf-8")):
        image = IMAGES / card["image"]
        if image.is_file():
            found[f"../assets/spellbook/{card['image']}"] = (image, "image")
    files = {}
    for rel, (path, group) in sorted(found.items()):
        data = path.read_bytes()
        if path.suffix in TEXT_TYPES:
            data = data.replace(b"\r\n", b"\n")
        files[rel] = [hashlib.sha256(data).hexdigest()[:16], len(data), group]
    return files


def pyodide_base() -> str:
    """The pinned Pyodide folder on jsDelivr, as worker.mjs imports it (the one place it is written)."""
    found = PYODIDE_BASE.search((SITE / "worker.mjs").read_text(encoding="utf-8"))
    return found.group(0) if found else ""


def sw_block(data: dict) -> str:
    """The BUILD constant in sw.js: this deploy's version, its files and stamps, and the pinned Pyodide folder."""
    files = offline_files()
    # Everything a page asks for with ?v=<stamp>: the classic files, every module and style the import map
    # and the sheet stamp with the assets stamp, and each card's first result with its own id.
    stamped = dict(STAMPED)
    for rel in files:
        if rel.startswith(("kit/", "scenes/", "guides/", "path/")):
            stamped[rel] = "assets"
    stamp = {"assets": data["assets"], "bundle": data["bundle"]}
    for tool, first in sorted(data.get("first", {}).items()):
        stamped[f"py/first/{tool}.json"] = f"first:{tool}"
        stamp[f"first:{tool}"] = first
    build = {"version": bundle_id({name: entry[0].encode() for name, entry in files.items()}),
             "pyodide": pyodide_base(),
             "stamp": stamp, "stamped": stamped, "files": files}
    head = ",\n".join(f" {json.dumps(key)}: {json.dumps(value)}" for key, value in build.items() if key != "files")
    rows = ",\n".join(f"  {json.dumps(name)}: {json.dumps(entry)}" for name, entry in files.items())
    return f"const BUILD = {{\n{head},\n \"files\": {{\n{rows}\n }}\n}};"


def stamped_sw(text: str, block: str) -> str:
    return SW_BLOCK.sub(lambda m: m.group(1) + block + m.group(3), text, count=1)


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
    expected = manifest(files)
    if current != expected:
        problems.append(f"{root_manifest.name} differs from the registered tools and docs/site/cards.json")
    cards = json.loads(CARDS.read_text(encoding="utf-8"))
    texts = first_texts(expected["tools"], expected["inputs"], cards)
    for name, text in texts.items():
        try:
            built_first = json.loads((root_manifest.parent / "first" / f"{name}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            built_first = None
        if built_first != json.loads(text):
            problems.append(f"first/{name}.json differs from what the calculator returns for the card's inputs")
    extra = sorted(p.name for p in (root_manifest.parent / "first").glob("*.json") if p.stem not in texts)
    if extra:
        problems.append(f"first/ holds results for no live card: {', '.join(extra)}")
    stamp = assets_id()
    for page in PAGES:
        html = (SITE / page).read_text(encoding="utf-8")
        if stamped(html, stamp) != html:
            problems.append(f"{page} links an old site.css or site.js, or its import map is out of date")
    if SW.is_file():
        text = SW.read_text(encoding="utf-8")
        if stamped_sw(text, sw_block(expected)) != text:
            problems.append("sw.js lists an old set of site files")
    return problems


def build() -> None:
    files = bundle_files()
    BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    BUNDLE.write_bytes(zip_bytes(files))
    data = manifest(files)
    MANIFEST.write_text(manifest_text(data), encoding="utf-8", newline="\n")
    cards = json.loads(CARDS.read_text(encoding="utf-8"))
    texts = first_texts(data["tools"], data["inputs"], cards)
    FIRST.mkdir(parents=True, exist_ok=True)
    for old in FIRST.glob("*.json"):
        if old.stem not in texts:
            old.unlink()
    for name, text in texts.items():
        (FIRST / f"{name}.json").write_text(text, encoding="utf-8", newline="\n")
    for page in PAGES:
        path = SITE / page
        path.write_text(stamped(path.read_text(encoding="utf-8"), data["assets"]), encoding="utf-8", newline="\n")
    if SW.is_file():
        SW.write_text(stamped_sw(SW.read_text(encoding="utf-8"), sw_block(data)), encoding="utf-8", newline="\n")
    print(f"Wrote {BUNDLE.relative_to(ROOT).as_posix()} ({len(files)} files, {BUNDLE.stat().st_size // 1024} KB) "
          f"and {MANIFEST.relative_to(ROOT).as_posix()} ({len(data['tools'])} cards live, {len(texts)} first results)")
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
