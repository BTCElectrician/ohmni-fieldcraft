"""Dictated notes merged into an editable, dated punch list; stable identity, no silent duplicates."""

import csv
import io
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from ohmni_fieldcraft.starter._csv_safety import escape_formula_cell

COLUMNS = ["item_id", "date_found", "location", "observation", "proposed_action", "owner", "status",
           "last_updated", "source_ref", "open_question"]


class PunchListError(Exception):
    """A punch-list parse, merge, or write that cannot proceed safely."""


@dataclass
class PunchItem:
    item_id: str
    location: str
    observation: str
    proposed_action: str = ""
    owner: str = ""
    status: str = "open"
    source_ref: str = ""
    open_question: str = ""
    date_found: str = ""
    last_updated: str = ""

    def to_row(self) -> dict:
        return {column: getattr(self, column) for column in COLUMNS}


@dataclass
class ObservedItem:
    """One dictated observation, before it is matched or added to the list."""

    location: str
    observation: str
    proposed_action: str = ""
    owner: str = ""
    status: str = ""
    source_ref: str = ""
    open_question: str = ""
    date: str = ""
    """The day the observation was made (YYYY-MM-DD); blank when unknown."""
    corrects: str | None = None


@dataclass
class MergeResult:
    items: list[PunchItem]
    added: list[str]
    duplicates: list[dict]
    corrected: list[str]


def parse_punch_list(csv_text: str) -> list[PunchItem]:
    """Parse a punch-list CSV; raises rather than silently dropping every row if the header is not this list's own."""
    reader = csv.DictReader(io.StringIO(csv_text))
    if reader.fieldnames is not None and "item_id" not in reader.fieldnames:
        raise PunchListError(
            f"unrecognized punch-list header {reader.fieldnames!r}; expected the item_id-led columns {COLUMNS} — "
            "an edited export with different/renamed columns must be reconciled by hand, not silently emptied"
        )
    items = []
    for row in reader:
        if not any((row.get(column) or "").strip() for column in COLUMNS):
            continue
        items.append(PunchItem(**{column: (row.get(column) or "") for column in COLUMNS}))
    return items


def render_punch_list(items: list[PunchItem]) -> str:
    """Render the CSV export; formula-triggering cell text is escaped for spreadsheet safety."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    for item in items:
        writer.writerow({column: escape_formula_cell(value) for column, value in item.to_row().items()})
    return buffer.getvalue()


def _markdown_cell(value: str) -> str:
    return value.replace("|", r"\|")


def render_markdown(items: list[PunchItem]) -> str:
    """A concise, read-with-the-crew view; not the edit surface — punch-list.csv is."""
    lines = ["| Item | Found | Location | Observation | Owner | Status | Open question |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for item in items:
        lines.append(
            f"| {item.item_id} | {_markdown_cell(item.date_found) or 'unknown'} | "
            f"{_markdown_cell(item.location)} | {_markdown_cell(item.observation)} | "
            f"{_markdown_cell(item.owner) or 'unassigned'} | {item.status} | {_markdown_cell(item.open_question)} |"
        )
    return "\n".join(lines) + "\n"


def write_new_punch_list(path: Path, items: list[PunchItem]) -> None:
    """Create a punch-list export; refuses to silently overwrite an existing (possibly user-edited) file."""
    if path.exists():
        raise PunchListError(f"refusing to overwrite an existing punch list: {path}")
    path.write_text(render_punch_list(items), encoding="utf-8")


def _key(location: str, observation: str) -> tuple[str, str]:
    return (location.strip().lower(), observation.strip().lower())


def _split_refs(value: str) -> list[str]:
    return [ref for ref in (part.strip() for part in value.split(";")) if ref]


def _append_source_ref(existing: str, new_ref: str) -> str:
    """Append source references as whole tokens; a plain substring check would wrongly treat
    'voice-note-1' as already present in 'voice-note-10'. `new_ref` may itself be a
    semicolon-joined list, not just a single reference."""
    refs = _split_refs(existing)
    new_tokens = [token for token in _split_refs(new_ref) if token not in refs]
    if not new_tokens:
        return existing
    return "; ".join([*refs, *new_tokens])


def _apply_correction(target: PunchItem, observation: ObservedItem) -> None:
    if observation.observation.strip():
        target.observation = observation.observation
    if observation.status.strip():
        target.status = observation.status
    if observation.proposed_action.strip():
        target.proposed_action = observation.proposed_action
    if observation.owner.strip():
        target.owner = observation.owner
    if observation.open_question.strip():
        target.open_question = observation.open_question
    target.source_ref = _append_source_ref(target.source_ref, observation.source_ref)
    if observation.date.strip():
        target.last_updated = observation.date


def merge_items(existing: list[PunchItem], observed: list[ObservedItem]) -> MergeResult:
    """Add new dictated items, fold in explicit corrections, and flag repeats without duplicating rows."""
    items = list(existing)
    by_id = {item.item_id: item for item in items}
    by_key = {_key(item.location, item.observation): item for item in items}
    added, duplicates, corrected = [], [], []
    for observation in observed:
        if observation.corrects:
            target = by_id.get(observation.corrects)
            if target is None:
                raise PunchListError(f"correction references unknown item_id: {observation.corrects}")
            old_key = _key(target.location, target.observation)
            _apply_correction(target, observation)
            new_key = _key(target.location, target.observation)
            if new_key != old_key:
                # by_key is "last row wins" over `existing`, so a hand-edited export that already
                # had two rows sharing old_key may have it pointing at a *different* item — only
                # drop it if it was actually indexing this one.
                if by_key.get(old_key) is target:
                    by_key.pop(old_key)
                colliding = by_key.get(new_key)
                if colliding is not None and colliding is not target:
                    # the correction made this item read the same as an existing one; report it
                    # rather than silently letting one of them win the index (no silent duplicates)
                    duplicates.append({"observation": target.observation, "duplicate_of": colliding.item_id})
                else:
                    by_key[new_key] = target
            corrected.append(target.item_id)
            continue
        key = _key(observation.location, observation.observation)
        existing_item = by_key.get(key)
        if existing_item is not None:
            existing_item.source_ref = _append_source_ref(existing_item.source_ref, observation.source_ref)
            if observation.date.strip():
                existing_item.last_updated = observation.date
            duplicates.append({"observation": observation.observation, "duplicate_of": existing_item.item_id})
            continue
        new_item = PunchItem(
            item_id=uuid4().hex[:8],
            location=observation.location,
            observation=observation.observation,
            proposed_action=observation.proposed_action,
            owner=observation.owner,
            status=observation.status or "open",
            source_ref=observation.source_ref,
            open_question=observation.open_question,
            date_found=observation.date,
        )
        items.append(new_item)
        by_id[new_item.item_id] = new_item
        by_key[key] = new_item
        added.append(new_item.item_id)
    return MergeResult(items=items, added=added, duplicates=duplicates, corrected=corrected)
