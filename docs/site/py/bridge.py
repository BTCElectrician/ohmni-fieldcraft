"""Glue between the spell book web page and the repository's own calculators. No math lives here.

The page sends a tool name and the inputs as JSON; this runs the tool through the same call path
the agent uses and hands back plain JSON for the page to show. Engine tools go through
ohmni_calc.run, so every guard in the engine applies. The older toolkit tools go through
ohmni_fieldcraft.services.tools.run, which validates against each tool's own input contract.
"""

import io
import json
import os
import zipfile

SOURCE_TIME = 315532800  # 1980-01-01, the time stamped on every file in fieldcraft.zip


def run_tool(kind: str, name: str, inputs_json: str) -> str:
    """Run one tool. Returns JSON: ok with the result, or not ok with what the calculator needs."""
    try:
        inputs = json.loads(inputs_json)
    except ValueError as exc:
        return json.dumps({"ok": False, "needs": [f"The inputs could not be read ({exc})."]})
    outcome = _engine(name, inputs) if kind == "engine" else _toolkit(name, inputs)
    return json.dumps(outcome, ensure_ascii=False)


def _engine(name: str, inputs: dict) -> dict:
    import ohmni_calc
    from ohmni_calc.core import to_json

    try:
        result = ohmni_calc.run(name, inputs)
    except ValueError as exc:
        return {"ok": False, "needs": [str(exc)]}
    except KeyError as exc:
        return {"ok": False, "needs": [str(exc.args[0]) if exc.args else str(exc)]}
    data = json.loads(to_json(result))
    return {"ok": True, "kind": "engine", "title": data.get("title", ""), "answer": data.get("answer", {}),
            "figure_svg": data.get("figure_svg", ""), "checks": data.get("checks", []),
            "warnings": data.get("warnings", []), "steps": data.get("steps", []),
            "worksheet": result.worksheet()}


def _toolkit(name: str, inputs: dict) -> dict:
    from ohmni_fieldcraft.services.tools import run

    envelope = run(name, inputs).model_dump(mode="json")
    if envelope["status"] != "completed":
        needs = [f"{error['field']}: {error['message']}" if error.get("field") not in (None, "", "request")
                 else error["message"] for error in envelope["errors"]]
        needs += [f"{question['field_path']}: {question['prompt']}" for question in envelope["questions"]
                  if envelope["status"] == "incomplete"]
        return {"ok": False, "needs": needs or [envelope["explanation"] or envelope["status"]]}
    data = envelope["data"]
    return {"ok": True, "kind": "toolkit", "title": envelope["explanation"], "answer": data.get("values", {}),
            "figure_svg": "", "checks": [], "warnings": envelope["warnings"], "steps": [],
            "worksheet": data.get("markdown", "")}


# ---------- compiled-code cache: lets a return visit skip compiling the calculators ----------

def settle_sources(home: str) -> None:
    """Give every unpacked source the same fixed time, so compiled files saved on one visit still match."""
    for folder, _, names in os.walk(home):
        if folder.endswith("__pycache__"):
            continue
        for name in names:
            os.utime(os.path.join(folder, name), (SOURCE_TIME, SOURCE_TIME))


def bytecode_count(home: str) -> int:
    return sum(len(names) for folder, _, names in os.walk(home) if folder.endswith("__pycache__"))


def bytecode_zip(home: str) -> bytes:
    """Python's own compiled files for the calculators, to keep in the browser's cache storage."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
        for folder, _, names in os.walk(home):
            if folder.endswith("__pycache__"):
                for name in sorted(names):
                    path = os.path.join(folder, name)
                    entry = zipfile.ZipInfo(os.path.relpath(path, home).replace(os.sep, "/"), (1980, 1, 1, 0, 0, 0))
                    with open(path, "rb") as handle:
                        archive.writestr(entry, handle.read(), zipfile.ZIP_DEFLATED)
    return out.getvalue()
