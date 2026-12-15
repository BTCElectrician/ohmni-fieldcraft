"""A short index of job checks, with each original calculator sheet alongside."""

import json

from ohmni_fieldcraft.documents.electrical import literal


def _json_bytes(data: dict) -> bytes:
    return (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def review_files(original: bytes, result: dict) -> dict[str, bytes]:
    files = {"checks.json": original, "result.json": _json_bytes(result)}
    lines = [
        "# Print review · calculation record", "",
        ("Review the findings with the drawings. A completed calculation covers only its inputs. "
        "This record does not authorize ordering, installation or energization."), "",
        "[Calculation inputs](checks.json) · [Full results and warnings](result.json)", "",
    ]
    unresolved = [row for row in result["checks"] if row["status"] != "completed"]
    if unresolved:
        lines.extend(["## Decisions still open", ""])
        for row in unresolved:
            lines.append(f"- **{literal(row['label'])}** · {row['status']}")
            if row.get("reason"):
                lines.extend(f"  - {literal(part)}" for part in row["reason"].splitlines() if part)
        lines.append("")
    for key, heading, fields in (
        ("sheets", "Drawing issues used for this study", ("sheet", "revision", "document")),
        ("records", "Record issues supplied for this study", ("document", "revision")),
    ):
        if not result.get(key):
            continue
        lines += [f"## {heading}", ""]
        for entry in result[key]:
            issue = " · ".join(literal(entry[field]) for field in fields)
            state = "selected for this study" if entry["state"] == "current" else literal(entry["state"])
            lines.append(f"- {issue} · {state}")
        lines.append("")
    if any(row.get("next_action") for row in result["checks"]):
        lines += ["## What to check next", ""]
        for number, row in enumerate(result["checks"], 1):
            if row.get("next_action"):
                lines.append(f"- {number} · {literal(row['label'])} — {literal(row['next_action'])}")
        lines.append("")
    for number, check in enumerate(result["checks"], 1):
        lines += [f"## {number}. {literal(check['label'])} — {check['status']}", ""]
        basis = []
        if check["basis"] == "printed":
            basis = ["**Drawing study only. Field conditions are unconfirmed.**", ""]
            if check.get("recheck"):
                basis += [f"Second check — {literal(check['recheck'])}", ""]
        elif check["basis"] != "confirmed":
            lines += ["Held during drawing review.", ""]
        if "second_readings" in check and check.get("result") is not None:
            basis += [
                ("The two sets of numeric entries agree. Check their source on the original print. "
                 "The calculator cannot verify what the drawing says."), "",
            ]
        if check.get("depends_on"):
            names = ", ".join(literal(label) for label in check["depends_on"])
            basis += [f"Requires a completed check — {names}. Inputs were supplied separately.", ""]
        if any(source["kind"] == "record" for source in check["sources"]):
            basis += ["Record citations identify the inputs. They do not establish approval.", ""]
        lines.extend(basis)
        record_lines = []
        for source in check["sources"]:
            revision = f"Rev {source['revision']}" if source.get("revision") else None
            parts = [source["document"], source.get("sheet"), revision, source["locator"]]
            citation = "- " + " · ".join(literal(part) for part in parts if part)
            lines.append(citation)
            if source["kind"] == "record":
                record_lines.append(citation)
        lines.append("")
        if check["reason"]:
            lines.extend("- " + literal(line) for line in check["reason"].splitlines() if line.strip())
            lines.append("")
        envelope = check["result"]
        if envelope is None:
            lines += ["No calculation run.", ""]
            continue
        messages = [*envelope["warnings"], *envelope["data"].get("warnings", []),
                    *(q["prompt"] for q in envelope["questions"]),
                    *(e["next_action"] for e in envelope["errors"])]
        lines.extend(f"- {literal(message)}" for message in dict.fromkeys(messages))
        if sheet := envelope["data"].get("markdown"):
            name = f"check-{number:02d}.md"
            # A comparison sheet may be separated from the index and its revision context.
            title = [f"**{literal(check['label'])}**", ""] if check["basis"] == "printed" else []
            if record_lines:
                basis += [*record_lines, ""]
            files[name] = ("\n".join([*title, *basis, sheet])).encode()
            lines += ["", f"[Open worksheet]({name})"]
        else:
            lines += ["", f"See check {number} in the full results."]
        lines.append("")
    files["review.md"] = "\n".join(lines).encode()
    return files
