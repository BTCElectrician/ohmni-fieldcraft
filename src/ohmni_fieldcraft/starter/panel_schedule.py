"""WF-PANEL portable slice: fidelity-preserving panel-schedule CSV/Markdown, no design inference.

Never computes a bus arrangement, phase assignment, or multipole load split —
those are explicit-basis engineering decisions outside this formatting slice.
"""

import csv
import io
from dataclasses import dataclass
from pathlib import Path

from ohmni_fieldcraft.starter._csv_safety import escape_formula_cell

VALID_STATES = {"value", "blank", "spare", "space", "unreadable"}
_CIRCUIT_COLUMNS = ["circuit_number", "description", "state", "poles", "multipole_group", "breaker_amps", "va", "phase", "source_ref", "notes"]


class PanelScheduleError(Exception):
    """A panel-schedule row that cannot be preserved safely as supplied."""


@dataclass(frozen=True)
class PanelCircuit:
    circuit_number: str
    description: str = ""
    state: str = "value"
    poles: str = ""
    multipole_group: str = ""
    breaker_amps: str = ""
    va: str = ""
    phase: str = ""
    source_ref: str = ""
    notes: str = ""

    def to_row(self) -> dict:
        return {column: getattr(self, column) for column in _CIRCUIT_COLUMNS}


@dataclass(frozen=True)
class PanelSchedule:
    meta: dict
    circuits: tuple[PanelCircuit, ...]
    conflicts: tuple[str, ...] = ()


def parse_panel_schedule(text: str) -> PanelSchedule:
    """Parse `# key: value` metadata lines followed by the circuit CSV table; preserves every supplied state exactly."""
    lines = text.splitlines()
    meta: dict[str, str] = {}
    body_start = len(lines)
    for index, line in enumerate(lines):
        if line.startswith("#"):
            content = line[1:].strip()
            if ":" in content:
                key, _, value = content.partition(":")
                meta[key.strip()] = value.strip()
            continue
        body_start = index
        break
    circuits: list[PanelCircuit] = []
    seen: dict[str, PanelCircuit] = {}
    conflicts: list[str] = []
    for row in csv.DictReader(io.StringIO("\n".join(lines[body_start:]))):
        number = (row.get("circuit_number") or "").strip()
        if not number:
            raise PanelScheduleError("every circuit row must state a circuit_number, including a spare/space placeholder")
        state = (row.get("state") or "value").strip().lower()
        if state not in VALID_STATES:
            raise PanelScheduleError(f"circuit {number}: unrecognized state {state!r}; use one of {sorted(VALID_STATES)}")
        circuit = PanelCircuit(
            circuit_number=number,
            description=(row.get("description") or "").strip(),
            state=state,
            poles=(row.get("poles") or "").strip(),
            multipole_group=(row.get("multipole_group") or "").strip(),
            breaker_amps=(row.get("breaker_amps") or "").strip(),
            va=(row.get("va") or "").strip(),
            phase=(row.get("phase") or "").strip(),
            source_ref=(row.get("source_ref") or "").strip(),
            notes=(row.get("notes") or "").strip(),
        )
        circuits.append(circuit)
        prior = seen.get(number)
        if prior is not None and prior != circuit:
            if number not in conflicts:
                conflicts.append(number)
        else:
            seen[number] = circuit
    return PanelSchedule(meta=meta, circuits=tuple(circuits), conflicts=tuple(conflicts))


def _escape_meta_value(value: str) -> str:
    """Escape each comma-delimited segment, since a spreadsheet app splits an unquoted CSV line on commas into
    separate cells — a meta value containing a comma followed by a formula-triggering segment is otherwise
    still exploitable even though the full `# key: value` line itself always starts with a safe '#'."""
    return ",".join(escape_formula_cell(segment) for segment in value.split(","))


def render_csv(schedule: PanelSchedule) -> str:
    """Render meta lines plus the circuit table; formula-triggering cell text is escaped for spreadsheet safety."""
    lines = [f"# {key}: {_escape_meta_value(value)}" for key, value in schedule.meta.items()]
    lines.append("#")
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=_CIRCUIT_COLUMNS, lineterminator="\n")
    writer.writeheader()
    for circuit in schedule.circuits:
        writer.writerow({column: escape_formula_cell(value) for column, value in circuit.to_row().items()})
    return "\n".join(lines) + "\n" + buffer.getvalue()


def write_new_schedule(path: Path, schedule: PanelSchedule) -> None:
    """Create a panel-schedule export; refuses to silently overwrite an existing (possibly user-edited) file."""
    if path.exists():
        raise PanelScheduleError(f"refusing to overwrite an existing panel schedule: {path}")
    path.write_text(render_csv(schedule), encoding="utf-8")


_STATE_LABEL = {"blank": "**blank**", "spare": "**spare**", "space": "**space**", "unreadable": "**unreadable**"}


def _markdown_cell(value: str) -> str:
    return value.replace("|", r"\|")


def render_markdown_preview(schedule: PanelSchedule) -> str:
    lines = [f"- {key}: {_markdown_cell(value)}" for key, value in schedule.meta.items()]
    lines += ["", "| Circuit | Description | State | Poles | Multipole group | Breaker (A) | VA | Phase | Source |", "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for circuit in schedule.circuits:
        state_cell = _STATE_LABEL.get(circuit.state, circuit.state)
        lines.append(
            f"| {_markdown_cell(circuit.circuit_number)} | {_markdown_cell(circuit.description)} | {state_cell} | {_markdown_cell(circuit.poles)} | "
            f"{_markdown_cell(circuit.multipole_group)} | {_markdown_cell(circuit.breaker_amps)} | {_markdown_cell(circuit.va)} | "
            f"{_markdown_cell(circuit.phase) or 'unknown'} | {_markdown_cell(circuit.source_ref)} |"
        )
    if schedule.conflicts:
        lines += ["", "**Conflicting readings — needs human confirmation:** " + ", ".join(schedule.conflicts)]
    return "\n".join(lines) + "\n"
