"""Make the engine's plain sheet reflow in a Markdown viewer without redoing the math."""

import html
import re

from ohmni_calc.core import worksheet_line

_HEADINGS = {
    "Checks that need attention", "The answer", "What to confirm on this job",
    "Checks", "Watch for", "What you gave me", "The work",
    "Still open, and what each needs:", "Failed (stands even while other checks are open):",
    "Established, each on the evidence stated with it:",
}


def _text(value: str) -> str:
    """Keep job text literal, including markup and links. Retain the engine's status tags."""
    value = html.escape(value, quote=False)
    value = re.sub(r"([\\`*_\[\]|~])", r"\\\1", value)
    value = re.sub(r"^\\\[(PASS|FAIL|HOLD|MET|MARGINAL|CHECK)\\\] ", r"[\1] ", value)
    value = re.sub(r"^(\d+)([.)]) ", r"\1\\\2 ", value)
    return re.sub(r"^([#=]|[-+] )", r"\\\1", value)


def _label(key: str) -> str:
    # Humanize only machine fields. Dynamic labels include exact job names.
    if not re.fullmatch(r"[a-z]+(?:_[a-z]+)+", key):
        return key
    label = key.replace("_", " ").replace(" va ", " VA ")
    if label.endswith(" a"):
        return label[:-2] + " (A)"
    if label.endswith(" va"):
        return label[:-3] + " (VA)"
    return label


def render(worksheet: str, answer: dict) -> str:
    """Retain the engine's order and evidence. The plain original stays in result.json."""
    title, _, *lines = worksheet.splitlines()
    # A key can contain colons, underscores, or punctuation from a board tag.
    answers = {worksheet_line(f"  {k}: {v}"): (worksheet_line(k), worksheet_line(str(v)))
               for k, v in answer.items()}
    out = [f"# {_text(title)}", ""]
    section = ""
    for line in lines:
        if not line:
            section = ""
            if out[-1]:
                out.append("")
        elif line in _HEADINGS:
            section = line
            out.extend([f"## {line}", ""])
        elif line.startswith("     "):
            # Continuation of a calculation step. An indented code block would scroll.
            out.append(f"  {_text(line.strip())}")
        elif line.startswith("  "):
            content = line.strip().removeprefix("- ")
            if section == "What to confirm on this job":
                # Technical table identifiers remain in the plain worksheet and JSON receipt.
                body = re.sub(r" \([a-z0-9_]+(?:, [a-z0-9_]+)*\)$", "", content)
                title, separator, guidance = body.partition(". ")
                out.append(f"- **{_text(title)}.** {_text(guidance)}" if separator else f"- {_text(body)}")
            elif section == "The answer" and line in answers:
                key, value = answers[line]
                out.append(f"- **{_text(_label(key))}** {_text(value)}")
            else:
                out.append(f"- {_text(content)}")
        elif line.startswith(("CODE CHECK ON HOLD", "OVERALL CONCLUSION OPEN", "FAILED COMPARISONS")):
            out.append(f"**{_text(line)}**")
        else:
            out.append(_text(line))
    return "\n".join(out) + "\n"
