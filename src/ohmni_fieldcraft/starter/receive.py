"""A small, copy-only handoff for explicitly selected PDFs. The host reads the drawings."""

import hashlib
import json
import os
import shutil
import sys
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

from ohmni_fieldcraft.starter.organize import OrganizeError, _contained_path
from ohmni_fieldcraft.toolkit_paths import reject_inside_checkout

# Check Windows device names even when the PDF is received on a Mac.
if sys.version_info >= (3, 13):
    from ntpath import isreserved as _windows_reserved
else:
    from pathlib import PureWindowsPath

    def _windows_reserved(name: str) -> bool:
        return PureWindowsPath(name).is_reserved()

ORIGINS = ("email", "ipad", "drive", "onedrive", "procore", "fieldwire", "local")
RECEIPT = "receipt.json"


def _digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def _path(path: Path) -> Path:
    """Avoid aliases inside a selected tree. Normalize the host's system path first."""
    path = path.expanduser().absolute()
    # macOS exposes its system temporary directories under /tmp and /var.
    if sys.platform == "darwin" and len(path.parts) > 2 and path.parts[1] in {"tmp", "var"}:
        path = Path("/private", *path.parts[1:])
    if ".." in path.parts or any(p.is_symlink() or p.is_junction() for p in (path, *path.parents)):
        raise OrganizeError("Choose the actual file or inbox without shortcuts.")
    return path.resolve(strict=True)


def _name_key(name: str) -> str:
    if (
        not name.isprintable()
        or name != name.strip()
        or any(char in name for char in '<>:"/\\|?*')
        or _windows_reserved(name)
        or not name.lower().endswith(".pdf")
    ):
        raise OrganizeError("Choose a PDF with a portable filename.")
    return unicodedata.normalize("NFC", name).casefold()


def _inspect(path: Path) -> dict:
    _name_key(path.name)
    if not path.is_file() or path.is_symlink():
        raise OrganizeError("Select the original PDF file.")
    with path.open("rb") as stream:
        if stream.read(5) != b"%PDF-":
            raise OrganizeError("The download is not a PDF. Open the original or request a copy.")
        size = stream.seek(0, os.SEEK_END)
        stream.seek(max(0, size - 1024))
        if b"%%EOF" not in stream.read(1024):
            raise OrganizeError("The end of the PDF is missing. Check the download.")
        stream.seek(0)
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"name": path.name, "bytes": size, "sha256": digest}


def _batch(receipt: dict) -> str:
    return f"Prints-{receipt['from']}-{_digest(receipt)[:20]}"


def reopen(folder: Path, expected: dict | None = None) -> dict:
    """Use only the expected names. Never trust paths or instructions in a received folder."""
    folder = _path(folder)
    reject_inside_checkout(folder)
    file = _contained_path(folder, RECEIPT)
    if not file.is_file() or file.stat().st_size > 1024 * 1024:
        raise OrganizeError("Incomplete receipt. Keep the originals and check the saved folder.")
    saved = json.loads(file.read_bytes())
    receipt = saved.get("selection") if isinstance(saved, dict) else None
    if (
        not isinstance(receipt, dict)
        or (expected is not None and receipt != expected)
        or receipt.get("schema") != "fieldcraft.received.v1"
        or receipt.get("from") not in ORIGINS
        or receipt.get("issue") != "unverified"
        or folder.name != _batch(receipt)
        or not isinstance(receipt.get("copies"), list)
        or not 1 <= len(receipt["copies"]) <= 500
    ):
        raise OrganizeError("Saved selection changed. Check the originals.")
    for item in receipt["copies"]:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise OrganizeError("Invalid receipt.")
        _name_key(item["name"])
        if _inspect(_contained_path(folder, item["name"])) != item:
            raise OrganizeError("Saved PDF changed. Check the original before continuing.")
    return {"status": "checked", "destination": str(folder), "selection": receipt}


def receive(inbox: Path, origin: str, files: list[Path], approval: str | None = None) -> dict:
    """Preview by default. Bind approval to both the content and the selected local paths."""
    inbox = _path(inbox)
    reject_inside_checkout(inbox)
    if not inbox.is_dir() or origin not in ORIGINS or not 1 <= len(files) <= 500:
        raise OrganizeError("Choose one existing job inbox and 1 to 500 PDF files.")
    paths = [_path(p) for p in files]
    unique: dict[str, dict] = {}
    names: dict[str, str] = {}
    duplicates = []
    selected = []
    for path in paths:
        info = _inspect(path)
        selected.append({"path": str(path), **info})
        key, sha = _name_key(path.name), info["sha256"]
        if names.setdefault(key, sha) != sha:
            raise OrganizeError("Same name, different PDFs. Check both issues before saving.")
        if sha in unique:
            duplicates.append({"name": path.name, "same_as": unique[sha]["name"]})
        else:
            unique[sha] = info

    receipt = {
        "schema": "fieldcraft.received.v1",
        "from": origin,
        "copies": list(unique.values()),
        "duplicates": duplicates,
        "issue": "unverified",
    }
    folder = _contained_path(inbox, _batch(receipt))
    plan = {"destination": str(folder), "sources": selected, "selection": receipt}
    fingerprint = _digest(plan)
    if approval is not None and approval != fingerprint:
        raise OrganizeError("The selection or destination changed. Preview it again.")
    if folder.exists():
        reopen(folder, receipt)
        return {"status": "already_saved", **plan}
    if approval is None:
        return {"status": "preview", "approval": fingerprint, **plan}

    folder.mkdir(mode=0o700)
    completed = []
    try:
        for path, source in zip(paths, selected, strict=True):
            item = unique.pop(source["sha256"], None)
            if item is None:
                continue
            target = _contained_path(folder, item["name"])
            if _path(path) != path or not path.is_file():
                raise OrganizeError("Source changed.")
            with path.open("rb") as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
            if _inspect(target) != item:
                raise OrganizeError("Copy did not match.")
            completed.append(item["name"])
        with (folder / RECEIPT).open("x", encoding="utf-8") as out:
            json.dump(
                {"saved_utc": datetime.now(UTC).isoformat(), "selection": receipt}, out, indent=2
            )
        reopen(folder, receipt)
    except (OSError, ValueError, OrganizeError) as exc:
        raise OrganizeError(
            f"Incomplete intake. Inspect {folder} before retrying. Originals were left in place.",
            completed=completed,
        ) from exc
    return {"status": "saved", **plan}
