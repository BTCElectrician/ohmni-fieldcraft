"""Private five-folder job starter and index-first file organization."""

import hashlib
import importlib.resources
import os
import shutil
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from ohmni_fieldcraft.toolkit_paths import InsideCheckout, reject_inside_checkout, toolkit_file

_PHOTO_EXT = {".jpg", ".jpeg", ".png", ".heic", ".gif", ".tif", ".tiff"}
_DOCUMENT_EXT = {".pdf", ".dwg", ".dxf"}
_NOTE_EXT = {".md", ".txt"}
_TABLE_EXT = {".csv", ".xlsx"}
_DESTINATION_BY_TYPE = {"photo": "02-Project", "drawing_or_spec": "02-Project", "note": "02-Project", "table": "02-Project", "unknown": None}


class OrganizeError(Exception):
    """A refused or unsafe starter/organize operation.

    On a mid-batch filing failure, `completed`/`remaining` name exactly what
    was and was not done, so the caller can report a truthful partial result
    instead of losing track of already-moved/copied files.
    """

    def __init__(self, message: str, completed: list[str] | None = None, remaining: list[str] | None = None) -> None:
        super().__init__(message)
        self.completed = completed or []
        self.remaining = remaining or []


@dataclass(frozen=True)
class IndexEntry:
    original_path: str
    display_name: str
    document_type: str
    proposed_destination: str | None
    sha256: str
    uncertainty: str | None
    conflict_group: str | None = None
    file_id: tuple[int, int] | None = None


@dataclass(frozen=True)
class SourceIndex:
    entries: tuple[IndexEntry, ...]
    conflicts: tuple[str, ...]


@dataclass(frozen=True)
class FilingItem:
    original_path: str
    destination_path: str
    mode: str
    sha256: str = ""
    file_id: tuple[int, int] | None = None
    folder_id: tuple[int, int] | None = None


@dataclass(frozen=True)
class FilingPlan:
    items: tuple[FilingItem, ...]
    destination_root: str
    create_folders: bool = False


def _reject_inside_checkout(destination: Path) -> None:
    try:
        reject_inside_checkout(destination)
    except InsideCheckout as exc:
        raise OrganizeError(f"project {exc}") from exc


def _has_link(path: Path) -> bool:
    return any(p.is_symlink() or p.is_junction() for p in (path, *path.parents))


def _contained_path(root: Path, relative: str) -> Path:
    """Resolve a relative path inside root without absolute paths, `..`, or symlinks."""
    if Path(relative).is_absolute() or PureWindowsPath(relative).drive or ".." in relative.replace("\\", "/").split("/"):
        raise ValueError("path must be relative and contained")
    path = root / relative
    if _has_link(path):
        raise ValueError("path must not traverse symlinks or junctions")
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("path escapes the root")
    return path


def _safe_member(root: Path, relative: str) -> Path:
    try:
        return _contained_path(root, relative)
    except ValueError as exc:
        raise OrganizeError(f"destination escapes the approved root: {relative} ({exc})") from exc


def _default_template_root(stack: ExitStack) -> Path:
    """A source checkout wins when present (dev/tests, zero overhead); otherwise fall back to
    the copy packaged into the wheel (pyproject.toml's `templates/project-starter` force-include),
    materialized via `as_file` so this works whether the install unpacked it to plain disk (the
    common case, e.g. `uv tool install .`) or is serving it from a zip."""
    template = toolkit_file("templates/project-starter", "templates/project-starter")
    return stack.enter_context(importlib.resources.as_file(template))


def create_project_starter(
    destination: str | Path, project_name: str, *, started: str | None = None, template_root: Path | None = None
) -> dict:
    """Copy the blank five-folder starter; refuses an unsafe or non-empty destination.

    Works both from a source checkout and from an installed wheel with none present (e.g.
    after `uv tool install .`) — see `_default_template_root`. Pass `template_root` explicitly
    to override either.
    """
    destination = Path(destination).expanduser().resolve()
    _reject_inside_checkout(destination)
    with ExitStack() as stack:
        resolved_template = template_root if template_root is not None else _default_template_root(stack)
        if not resolved_template.is_dir():
            raise OrganizeError(f"project starter template is unavailable: {resolved_template}")
        if destination.is_dir() and any(path.is_file() for path in destination.rglob("*")):
            raise OrganizeError("destination already has files; refusing to overwrite an existing project starter")
        created = []
        for source in sorted(resolved_template.rglob("*")):
            if source.is_dir():
                continue
            relative = source.relative_to(resolved_template)
            target = destination / relative
            if target.exists():
                raise OrganizeError(f"refusing to overwrite existing file: {target}")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            created.append(relative.as_posix())
    project_md = destination / "PROJECT.md"
    text = project_md.read_text(encoding="utf-8").replace("- Project name:\n", f"- Project name: {project_name}\n", 1)
    if started:
        text = text.replace("- Started:\n", f"- Started: {started}\n", 1)
    project_md.write_text(text, encoding="utf-8")
    return {"destination": str(destination), "created": created}


def _guess_type(path: Path) -> tuple[str, str | None]:
    suffix = path.suffix.lower()
    if suffix in _PHOTO_EXT:
        return "photo", None
    if suffix in _DOCUMENT_EXT:
        return "drawing_or_spec", None
    if suffix in _NOTE_EXT:
        return "note", None
    if suffix in _TABLE_EXT:
        return "table", None
    return "unknown", f"unrecognized file type {suffix or '(no extension)'}; confirm type and destination"


def _file_id(info: os.stat_result) -> tuple[int, int]:
    return info.st_dev, info.st_ino


def _hash_or_none(path: Path) -> tuple[str | None, tuple[int, int] | None, str | None]:
    """A file the process cannot read stays visible in the index as unreadable, not silently dropped or invented."""
    try:
        identity = _file_id(path.stat())
        return hashlib.sha256(path.read_bytes()).hexdigest(), identity, None
    except OSError as exc:
        return None, None, f"could not be read ({exc.strerror or exc}); type and destination need human confirmation"


def _resolves_inside(link: Path, inbox: Path) -> bool:
    try:
        return link.resolve().is_relative_to(inbox)
    except (OSError, RuntimeError):  # a link loop is never followed
        return False


def build_source_index(inbox: str | Path) -> SourceIndex:
    """Inspect an inbox folder; never moves or renames anything. Ambiguous and conflicting files stay visible.

    A link (symlink or Windows junction) that leads outside the inbox is listed for a person to confirm, never
    followed or hashed; anything reached through it is skipped."""
    inbox = Path(inbox).expanduser().resolve()
    if not inbox.is_dir():
        raise OrganizeError(f"inbox is not a directory: {inbox}")
    by_name: dict[str, list[Path]] = {}
    links_out: list[Path] = []
    for path in sorted(inbox.rglob("*")):
        if any(path.is_relative_to(link) for link in links_out):
            continue
        if not _resolves_inside(path, inbox):
            links_out.append(path)
        elif path.is_file():
            by_name.setdefault(path.name, []).append(path)
    entries: list[IndexEntry] = []
    conflicts: list[str] = []
    for name, paths in sorted(by_name.items()):
        hashes = {path: _hash_or_none(path) for path in paths}
        distinct = {digest for digest, _, _ in hashes.values() if digest is not None}
        conflict_group = name if len(distinct) > 1 else None
        if conflict_group:
            conflicts.append(name)
        for path in paths:
            digest, identity, read_error = hashes[path]
            document_type, note = (("unknown", read_error) if read_error else _guess_type(path))
            uncertainty = note
            if conflict_group:
                revision_note = "same filename as another file with different content; both preserved pending human confirmation"
                uncertainty = f"{uncertainty}; {revision_note}" if uncertainty else revision_note
            entries.append(
                IndexEntry(
                    original_path=str(path),
                    display_name=name,
                    document_type=document_type,
                    proposed_destination=None if read_error else _DESTINATION_BY_TYPE[document_type],
                    sha256=digest or "",
                    uncertainty=uncertainty,
                    conflict_group=conflict_group,
                    file_id=identity,
                )
            )
    for path in links_out:
        entries.append(
            IndexEntry(
                original_path=str(path),
                display_name=path.name,
                document_type="unknown",
                proposed_destination=None,
                sha256="",
                uncertainty="link to a location outside the inbox; not followed or read — confirm with a person before using it",
            )
        )
    return SourceIndex(entries=tuple(entries), conflicts=tuple(conflicts))


def _markdown_cell(value: str) -> str:
    return value.replace("|", r"\|")


def render_index_markdown(index: SourceIndex) -> str:
    lines = ["| Original file | Type | Proposed destination | Uncertainty |", "| --- | --- | --- | --- |"]
    for entry in index.entries:
        destination = entry.proposed_destination or "unresolved — needs human confirmation"
        lines.append(
            f"| {_markdown_cell(entry.original_path)} | {entry.document_type} | {_markdown_cell(destination)} | "
            f"{_markdown_cell(entry.uncertainty or '')} |"
        )
    return "\n".join(lines) + "\n"


def plan_filing(
    index: SourceIndex,
    approved_paths: list[str],
    destination_root: str | Path,
    mode: str = "copy",
    *,
    existing_folder: str | None = None,
) -> FilingPlan:
    """Use the chosen job-relative folder. Only an empty job gets starter folders."""
    if mode not in {"copy", "move"}:
        raise OrganizeError(f"unsupported filing mode: {mode}")
    destination_root = Path(destination_root).expanduser().resolve()
    _reject_inside_checkout(destination_root)
    if destination_root.exists() and not destination_root.is_dir():
        raise OrganizeError("choose a job folder as the destination")
    create_folders = existing_folder is None and (
        not destination_root.exists() or not any(destination_root.iterdir())
    )
    if existing_folder is not None and not existing_folder.strip():
        raise OrganizeError("name the existing folder, or use '.' for the job folder itself")
    by_path = {entry.original_path: entry for entry in index.entries}
    items = []
    for original in approved_paths:
        entry = by_path.get(original)
        if entry is None:
            raise OrganizeError(f"approved path is not in the supplied index: {original}")
        if entry.proposed_destination is None:
            raise OrganizeError(f"file has no resolved destination; confirm its type before filing: {original}")
        folder = existing_folder if existing_folder is not None else entry.proposed_destination
        directory = _safe_member(destination_root, folder)
        _reject_inside_checkout(directory)
        if not create_folders and not directory.is_dir():
            raise OrganizeError("choose the existing folder for these files before filing")
        relative = (Path(folder) / entry.display_name).as_posix()
        selected = destination_root if create_folders else directory
        folder_id = _file_id(selected.stat()) if selected.is_dir() else None
        items.append(FilingItem(entry.original_path, relative, mode, entry.sha256, entry.file_id, folder_id))
    return FilingPlan(tuple(items), str(destination_root), create_folders)


def _check_identity(path: Path, identity: tuple[int, int] | None) -> None:
    if _has_link(path) or not path.is_file() or _file_id(path.stat()) != identity:
        raise OrganizeError(f"File changed or redirected. Review it again: {path}")


def _verify_file(path: Path, identity: tuple[int, int] | None, digest: str) -> None:
    _check_identity(path, identity)
    with path.open("rb") as stream:
        if (_file_id(os.fstat(stream.fileno())) != identity
                or hashlib.file_digest(stream, "sha256").hexdigest() != digest):
            raise OrganizeError(f"File changed. Review it again: {path}")


def _file_item(item: FilingItem, target: Path, plan: FilingPlan) -> None:
    """Use an exclusive destination even for moves, including across volumes."""
    if item.mode not in {"copy", "move"}:
        raise OrganizeError(f"unsupported filing mode: {item.mode}")
    source = Path(item.original_path)
    _verify_file(source, item.file_id, item.sha256)
    selected = Path(plan.destination_root) if plan.create_folders else target.parent
    if item.folder_id is not None and (not selected.is_dir() or _file_id(selected.stat()) != item.folder_id):
        raise OrganizeError("the selected folder changed; confirm its current location")
    if plan.create_folders:
        target.parent.mkdir(parents=True, exist_ok=True)
    elif not target.parent.is_dir():
        raise OrganizeError("the selected folder changed; confirm its current location")
    created = False
    try:
        if _has_link(source) or _has_link(target):
            raise OrganizeError("A path changed. Review the filing plan again.")
        with source.open("rb") as src:
            if _file_id(os.fstat(src.fileno())) != item.file_id:
                raise OrganizeError(f"Source changed: {source}")
            try:
                destination = target.open("xb")
            except FileExistsError as exc:
                raise OrganizeError(f"refusing to overwrite an existing destination file: {target}") from exc
            with destination:
                created = True
                copied_id = _file_id(os.fstat(destination.fileno()))
                shutil.copyfileobj(src, destination, length=1024 * 1024)
        _check_identity(target, copied_id)
        _check_identity(source, item.file_id)
        shutil.copystat(source, target, follow_symlinks=False)
        _verify_file(target, copied_id, item.sha256)
        _verify_file(source, item.file_id, item.sha256)
        if item.mode == "move":
            _check_identity(target, copied_id)
            _check_identity(source, item.file_id)
            source.unlink()
    except (OSError, OrganizeError) as exc:
        if created:
            raise OrganizeError(f"Filing incomplete. Inspect {target} and {source} before retrying. {exc}") from exc
        raise


def apply_filing(plan: FilingPlan, stop_after: int | None = None) -> dict:
    """Copy/move a batch; never overwrites a destination and truthfully reports what was and was not done.

    A genuine mid-batch failure (an unexpected overwrite conflict, a missing
    source, a permission error) is re-raised as `OrganizeError` carrying
    `.completed`/`.remaining`, rather than losing track of already-moved or
    already-copied files. `stop_after` exists only to test that reporting; it
    is not itself a failure mode.
    """
    destination_root = Path(plan.destination_root)
    completed: list[str] = []
    for index, item in enumerate(plan.items):
        if stop_after is not None and index >= stop_after:
            break
        try:
            target = _safe_member(destination_root, item.destination_path)
            if target.exists():
                raise OrganizeError(f"refusing to overwrite an existing destination file: {target}")
            _reject_inside_checkout(target.parent)
            _file_item(item, target, plan)
        except OrganizeError as exc:
            exc.completed, exc.remaining = list(completed), [i.original_path for i in plan.items[index:]]
            raise
        except OSError as exc:
            remaining = [i.original_path for i in plan.items[index:]]
            raise OrganizeError(f"filing failed for {item.original_path}: {exc}", completed=list(completed), remaining=remaining) from exc
        completed.append(item.destination_path)
    remaining = [i.original_path for i in plan.items[len(completed):]]
    return {"status": "completed" if not remaining else "partial", "completed": completed, "remaining": remaining}
