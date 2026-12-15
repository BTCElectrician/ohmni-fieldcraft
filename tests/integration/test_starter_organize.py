import hashlib
import sys
from pathlib import Path

import pytest

from ohmni_fieldcraft.starter.organize import (
    OrganizeError,
    apply_filing,
    build_source_index,
    create_project_starter,
    plan_filing,
    render_index_markdown,
)


def test_create_project_starter_copies_template_and_fills_name(tmp_path: Path):
    destination = tmp_path / "My-Jobs" / "Example-Project"
    result = create_project_starter(destination, "Warehouse Phase 1", started="2026-09-15")
    assert (destination / "PROJECT.md").is_file()
    for folder in ["01-Inbox", "02-Project", "03-Work", "04-Learning", "05-Exports"]:
        assert (destination / folder / ".gitkeep").is_file()
    text = (destination / "PROJECT.md").read_text(encoding="utf-8")
    assert "- Project name: Warehouse Phase 1" in text
    assert "- Started: 2026-09-15" in text
    assert sorted(result["created"]) == sorted(
        [
            "PROJECT.md",
            "01-Inbox/.gitkeep",
            "02-Project/.gitkeep",
            "03-Work/.gitkeep",
            "04-Learning/.gitkeep",
            "05-Exports/.gitkeep",
        ]
    )


def test_create_project_starter_refuses_inside_checkout():
    from ohmni_fieldcraft.toolkit_paths import CHECKOUT_ROOT as _REPO_ROOT

    with pytest.raises(OrganizeError, match="outside the toolkit checkout"):
        create_project_starter(_REPO_ROOT / "some-job", "Example")


def test_create_project_starter_produces_no_dead_relative_links(tmp_path: Path):
    import re

    destination = tmp_path / "My-Jobs" / "Example-Project"
    create_project_starter(destination, "Warehouse Phase 1")
    text = (destination / "PROJECT.md").read_text(encoding="utf-8")
    for target in re.findall(r"\[[^]]+\]\(([^)]+)\)", text):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        assert (destination / target).exists(), f"PROJECT.md link does not resolve once copied out of the repo: {target}"


def test_create_project_starter_refuses_non_empty_destination(tmp_path: Path):
    destination = tmp_path / "existing"
    destination.mkdir()
    (destination / "notes.txt").write_text("already here", encoding="utf-8")
    with pytest.raises(OrganizeError, match="refusing to overwrite"):
        create_project_starter(destination, "Example")


def test_build_source_index_flags_conflicting_revision_and_unreadable_type(tmp_path: Path):
    inbox = tmp_path / "01-Inbox"
    inbox.mkdir()
    (inbox / "drawing-A1.0.pdf").write_bytes(b"revision one bytes")
    conflict_dir = inbox / "subfolder"
    conflict_dir.mkdir()
    (conflict_dir / "drawing-A1.0.pdf").write_bytes(b"revision two bytes, different content")
    (inbox / "field-photo.jpg").write_bytes(b"photo bytes")
    (inbox / "unknown-file.xyz").write_bytes(b"mystery bytes")

    index = build_source_index(inbox)

    assert index.conflicts == ("drawing-A1.0.pdf",)
    by_type = {entry.document_type for entry in index.entries}
    assert {"drawing_or_spec", "photo", "unknown"} <= by_type

    conflicting = [entry for entry in index.entries if entry.display_name == "drawing-A1.0.pdf"]
    assert len(conflicting) == 2
    assert conflicting[0].sha256 != conflicting[1].sha256
    assert all("both preserved pending human confirmation" in entry.uncertainty for entry in conflicting)

    unknown = next(entry for entry in index.entries if entry.display_name == "unknown-file.xyz")
    assert unknown.proposed_destination is None
    assert "unrecognized file type" in unknown.uncertainty

    markdown = render_index_markdown(index)
    assert "unknown-file.xyz" in markdown
    assert "unresolved — needs human confirmation" in markdown


def test_render_index_markdown_escapes_pipe_in_uncertainty_note():
    import re

    from ohmni_fieldcraft.starter.organize import IndexEntry, SourceIndex

    # `|` is illegal in a Windows filename, so this exercises the renderer directly on a
    # synthetic entry rather than trying to create such a file (uncertainty text can still
    # legitimately contain a pipe, e.g. a filename quoted from an error message).
    entry = IndexEntry(
        original_path="note.txt",
        display_name="note.txt",
        document_type="note",
        proposed_destination="02-Project",
        sha256="abc",
        uncertainty="ambiguous | needs confirmation",
    )
    markdown = render_index_markdown(SourceIndex(entries=(entry,), conflicts=()))
    data_line = next(line for line in markdown.splitlines() if "note.txt" in line)
    logical_cells = [cell for cell in re.split(r"(?<!\\)\|", data_line) if cell != ""]
    assert len(logical_cells) == 4
    assert logical_cells[3].strip() == r"ambiguous \| needs confirmation"


def test_plan_and_apply_filing_copy_preserves_original(tmp_path: Path):
    inbox = tmp_path / "01-Inbox"
    inbox.mkdir()
    original = inbox / "spec-E0.01.pdf"
    original.write_bytes(b"spec bytes")
    index = build_source_index(inbox)

    destination_root = tmp_path / "job"
    destination_root.mkdir()
    plan = plan_filing(index, [str(original)], destination_root, mode="copy")
    result = apply_filing(plan)

    assert result == {"status": "completed", "completed": ["02-Project/spec-E0.01.pdf"], "remaining": []}
    assert original.is_file()  # unchanged original
    assert (destination_root / "02-Project" / "spec-E0.01.pdf").read_bytes() == b"spec bytes"


def test_apply_filing_refuses_overwrite(tmp_path: Path):
    inbox = tmp_path / "01-Inbox"
    inbox.mkdir()
    original = inbox / "spec-E0.01.pdf"
    original.write_bytes(b"spec bytes")
    index = build_source_index(inbox)

    destination_root = tmp_path / "job"
    (destination_root / "02-Project").mkdir(parents=True)
    (destination_root / "02-Project" / "spec-E0.01.pdf").write_bytes(b"already here")

    plan = plan_filing(index, [str(original)], destination_root, mode="copy")
    with pytest.raises(OrganizeError, match="refusing to overwrite"):
        apply_filing(plan)


def test_apply_filing_reports_partial_completion_on_interruption(tmp_path: Path):
    inbox = tmp_path / "01-Inbox"
    inbox.mkdir()
    first = inbox / "a-note.md"
    second = inbox / "b-note.md"
    first.write_text("first", encoding="utf-8")
    second.write_text("second", encoding="utf-8")
    index = build_source_index(inbox)

    destination_root = tmp_path / "job"
    destination_root.mkdir()
    plan = plan_filing(index, [str(first), str(second)], destination_root, mode="copy")
    result = apply_filing(plan, stop_after=1)

    assert result["status"] == "partial"
    assert result["completed"] == ["02-Project/a-note.md"]
    assert result["remaining"] == [str(second)]
    assert not (destination_root / "02-Project" / "b-note.md").exists()


def test_plan_filing_refuses_destination_inside_checkout():
    from ohmni_fieldcraft.toolkit_paths import CHECKOUT_ROOT as _REPO_ROOT

    inbox = _REPO_ROOT / "tests" / "integration"  # any real dir; only used to build a throwaway index
    index = build_source_index(inbox)
    approved = [index.entries[0].original_path] if index.entries else []
    with pytest.raises(OrganizeError, match="outside the toolkit checkout"):
        plan_filing(index, approved, _REPO_ROOT / "__would_be_job_data__")


def test_apply_filing_reports_truthful_partial_completion_on_a_real_failure(tmp_path: Path):
    inbox = tmp_path / "01-Inbox"
    inbox.mkdir()
    first, second, third = inbox / "a-note.md", inbox / "b-note.md", inbox / "c-note.md"
    for path, text in ((first, "first"), (second, "second"), (third, "third")):
        path.write_text(text, encoding="utf-8")
    index = build_source_index(inbox)

    destination_root = tmp_path / "job"
    (destination_root / "02-Project").mkdir(parents=True)
    (destination_root / "02-Project" / "b-note.md").write_bytes(b"pre-existing, unrelated to this batch")

    plan = plan_filing(index, [str(first), str(second), str(third)], destination_root, mode="move")
    with pytest.raises(OrganizeError, match="refusing to overwrite") as excinfo:
        apply_filing(plan)

    error = excinfo.value
    assert error.completed == ["02-Project/a-note.md"]
    assert error.remaining == [str(second), str(third)]
    assert not first.exists()  # actually moved
    assert (destination_root / "02-Project" / "a-note.md").read_text(encoding="utf-8") == "first"
    assert second.is_file()  # move never started for the item that hit the conflict
    assert third.is_file()  # never attempted


def test_apply_filing_refuses_to_collide_two_approved_conflicting_revisions(tmp_path: Path):
    """Two same-named conflicting-revision files both map to the same destination path;
    filing both must refuse the second (never silently overwrite) and truthfully report which
    one actually landed — not silently corrupt the destination or lose track of either file."""
    inbox = tmp_path / "01-Inbox"
    inbox.mkdir()
    (inbox / "spec-E0.01.pdf").write_bytes(b"revision one")
    nested = inbox / "resent"
    nested.mkdir()
    (nested / "spec-E0.01.pdf").write_bytes(b"revision two, different content")
    index = build_source_index(inbox)
    assert index.conflicts == ("spec-E0.01.pdf",)
    conflicting_paths = [e.original_path for e in index.entries if e.display_name == "spec-E0.01.pdf"]
    assert len(conflicting_paths) == 2

    destination_root = tmp_path / "job"
    destination_root.mkdir()
    plan = plan_filing(index, conflicting_paths, destination_root, mode="copy")
    with pytest.raises(OrganizeError, match="refusing to overwrite") as excinfo:
        apply_filing(plan)

    assert len(excinfo.value.completed) == 1
    assert excinfo.value.remaining == [conflicting_paths[1]]
    # exactly one revision's bytes landed; the destination was never silently overwritten with the other
    landed = (destination_root / "02-Project" / "spec-E0.01.pdf").read_bytes()
    assert landed in (b"revision one", b"revision two, different content")


def test_safe_member_rejects_absolute_path_via_the_shared_canonical_helper(tmp_path: Path):
    inbox = tmp_path / "01-Inbox"
    inbox.mkdir()
    original = inbox / "note.md"
    original.write_text("hi", encoding="utf-8")
    index = build_source_index(inbox)
    destination_root = tmp_path / "job"
    destination_root.mkdir()
    plan = plan_filing(index, [str(original)], destination_root, mode="copy")
    from dataclasses import replace

    absolute_item = replace(plan.items[0], destination_path=str(tmp_path / "elsewhere" / "note.md"))
    with pytest.raises(OrganizeError, match="escapes the approved root"):
        apply_filing(replace(plan, items=(absolute_item,)))


def test_build_source_index_reports_unreadable_file_instead_of_crashing(tmp_path: Path, monkeypatch):
    inbox = tmp_path / "01-Inbox"
    inbox.mkdir()
    readable = inbox / "readable.txt"
    readable.write_text("fine", encoding="utf-8")
    locked = inbox / "locked.txt"
    locked.write_text("cannot actually read this in the test", encoding="utf-8")

    real_read_bytes = Path.read_bytes

    def flaky_read_bytes(self):
        if self.name == "locked.txt":
            raise OSError("permission denied")
        return real_read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", flaky_read_bytes)
    index = build_source_index(inbox)

    readable_entry = next(e for e in index.entries if e.display_name == "readable.txt")
    assert readable_entry.sha256  # still hashed normally
    locked_entry = next(e for e in index.entries if e.display_name == "locked.txt")
    assert locked_entry.sha256 == ""
    assert locked_entry.proposed_destination is None
    assert "could not be read" in locked_entry.uncertainty


def test_plan_filing_refuses_path_traversal_destination(tmp_path: Path):
    inbox = tmp_path / "01-Inbox"
    inbox.mkdir()
    original = inbox / "note.md"
    original.write_text("hi", encoding="utf-8")
    index = build_source_index(inbox)
    destination_root = tmp_path / "job"
    destination_root.mkdir()
    plan = plan_filing(index, [str(original)], destination_root, mode="copy")
    escaping_item = plan.items[0].__class__(original_path=plan.items[0].original_path, destination_path="../escape.md", mode="copy")
    from dataclasses import replace

    escaping_plan = replace(plan, items=(escaping_item,))
    with pytest.raises(OrganizeError, match="escapes the approved root"):
        apply_filing(escaping_plan)


def test_links_out_of_the_inbox_are_listed_for_confirmation_not_followed(tmp_path: Path):
    inbox, outside = tmp_path / "Inbox", tmp_path / "elsewhere"
    inbox.mkdir()
    outside.mkdir()
    (inbox / "a-note.md").write_text("inside the inbox", encoding="utf-8")
    (outside / "private.txt").write_text("not part of this job", encoding="utf-8")
    try:
        (inbox / "linked-file.txt").symlink_to(outside / "private.txt")
        (inbox / "linked-folder").symlink_to(outside, target_is_directory=True)
        (inbox / "alias.md").symlink_to(inbox / "a-note.md")
    except (OSError, NotImplementedError):
        pytest.skip("this system will not create symlinks")
    index = build_source_index(inbox)
    by_name = {entry.display_name: entry for entry in index.entries}
    private_hash = hashlib.sha256(b"not part of this job").hexdigest()
    assert all(entry.sha256 != private_hash for entry in index.entries)
    for name in ("linked-file.txt", "linked-folder"):
        entry = by_name[name]
        assert entry.proposed_destination is None and entry.sha256 == ""
        assert "outside the inbox" in entry.uncertainty
        with pytest.raises(OrganizeError, match="no resolved destination"):
            plan_filing(index, [entry.original_path], tmp_path / "Job")
    assert "private.txt" not in by_name
    assert by_name["alias.md"].proposed_destination == "02-Project"  # a link within the inbox is ordinary
    assert by_name["a-note.md"].sha256 == hashlib.sha256(b"inside the inbox").hexdigest()


@pytest.mark.skipif(sys.platform != "win32", reason="directory junctions exist only on Windows")
def test_index_does_not_read_through_a_junction_out_of_the_inbox(tmp_path):
    import _winapi

    inbox, outside = tmp_path / "Inbox", tmp_path / "Elsewhere"
    inbox.mkdir()
    outside.mkdir()
    (outside / "private.txt").write_bytes(b"not part of this job")
    _winapi.CreateJunction(str(outside), str(inbox / "junction"))
    index = build_source_index(inbox)
    by_name = {entry.display_name: entry for entry in index.entries}
    assert "private.txt" not in by_name
    assert by_name["junction"].proposed_destination is None and by_name["junction"].sha256 == ""
    assert "outside the inbox" in by_name["junction"].uncertainty


@pytest.mark.parametrize("relative", ["Issued/Electrical", "Prints for crew", "."])
def test_use_actual_job_folders_without_creating_a_second_layout(tmp_path, relative):
    inbox = tmp_path / "PM"
    inbox.mkdir()
    original = inbox / "E01.pdf"
    original.write_bytes(b"issued drawing")
    job = tmp_path / "Job"
    (job / "Office").mkdir(parents=True)
    destination = job / relative
    destination.mkdir(parents=True, exist_ok=True)
    before = set(job.rglob("*"))
    index = build_source_index(inbox)
    args = index, [str(original)], job
    with pytest.raises(OrganizeError, match="choose the existing folder"):
        plan_filing(*args)
    plan = plan_filing(*args, existing_folder=relative)
    assert set(job.rglob("*")) == before
    result = apply_filing(plan)
    received = destination / original.name
    assert result["completed"] == [received.relative_to(job).as_posix()]
    assert set(job.rglob("*")) == before | {received}
    assert original.read_bytes() == received.read_bytes()


def test_approved_folder_disappearing_never_recreates_it_or_files_elsewhere(tmp_path):
    inbox = tmp_path / "Mail"
    inbox.mkdir()
    source = inbox / "E01.pdf"
    source.write_bytes(b"original")
    job = tmp_path / "Client"
    actual = job / "Latest drawings"
    actual.mkdir(parents=True)
    args = build_source_index(inbox), [str(source)], job
    for wrong in ["", "unknown", "../Mail", str(inbox)]:
        with pytest.raises(OrganizeError):
            plan_filing(*args, existing_folder=wrong)
    plan = plan_filing(*args, mode="move", existing_folder=actual.name)
    actual.rename(job / "Renamed")
    with pytest.raises(OrganizeError, match="selected folder changed"):
        apply_filing(plan)
    assert source.read_bytes() == b"original"
    assert list(job.rglob("*")) == [job / "Renamed"]


@pytest.mark.parametrize("mode", ["copy", "move"])
@pytest.mark.parametrize("change", ["bytes", "replacement", "file_link", "folder_link", "job_link"])
def test_preview_does_not_authorize_a_different_source_or_redirected_job(tmp_path, mode, change):
    inbox = tmp_path / "Mail"
    inbox.mkdir()
    source = inbox / "E01.pdf"
    source.write_bytes(b"original")
    job = tmp_path / "Job"
    job.mkdir()
    other = tmp_path / "Other"
    other.mkdir()
    redirected = other / source.name
    redirected.write_bytes(b"original")
    plan = plan_filing(build_source_index(inbox), [str(source)], job, mode=mode)
    if change == "bytes":
        source.write_bytes(b"revision")
    elif change == "replacement":
        source.rename(inbox / "old.pdf")
        source.write_bytes(b"original")
    else:
        path = {"file_link": source, "folder_link": inbox, "job_link": job}[change]
        path.rename(tmp_path / "before")
        try:
            path.symlink_to(redirected if path == source else other, target_is_directory=path != source)
        except (OSError, NotImplementedError):
            pytest.skip("this system will not create symlinks")

    with pytest.raises(OrganizeError) as error:
        apply_filing(plan)
    assert error.value.completed == [] and error.value.remaining == [str(source)]
    assert source.read_bytes() == (b"revision" if change == "bytes" else b"original")
    assert redirected.read_bytes() == b"original"
    assert not (job / "02-Project").exists()


def test_changed_since_index_stops_only_the_unverified_part_of_the_batch(tmp_path):
    inbox = tmp_path / "Mail"
    inbox.mkdir()
    sources = [inbox / name for name in ("A.txt", "B.txt", "C.txt")]
    for source in sources:
        source.write_bytes(b"original")
    index = build_source_index(inbox)
    sources[1].write_bytes(b"new version")
    job = tmp_path / "Job"
    plan = plan_filing(index, list(map(str, sources)), job)
    with pytest.raises(OrganizeError, match="changed") as error:
        apply_filing(plan)
    assert error.value.completed == ["02-Project/A.txt"]
    assert error.value.remaining == list(map(str, sources[1:]))
    assert list((job / "02-Project").iterdir()) == [job / "02-Project/A.txt"]
    assert all(source.exists() for source in sources)


@pytest.mark.parametrize("mode", ["copy", "move"])
def test_destination_appears_after_preview_and_initial_check(tmp_path, monkeypatch, mode):
    inbox = tmp_path / "Mail"
    inbox.mkdir()
    source = inbox / "E01.pdf"
    source.write_bytes(b"original")
    job = tmp_path / "Job"
    target = job / "02-Project" / source.name
    plan = plan_filing(build_source_index(inbox), [str(source)], job, mode=mode)
    real_open = Path.open

    def other_writer(path, mode="r", *args, **kwargs):
        if path == target and mode == "xb":
            target.write_bytes(b"saved by someone else")
        return real_open(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", other_writer)
    with pytest.raises(OrganizeError, match="refusing to overwrite"):
        apply_filing(plan)
    assert target.read_bytes() == b"saved by someone else"
    assert source.read_bytes() == b"original"


@pytest.mark.parametrize("mode", ["copy", "move"])
def test_verify_the_saved_bytes_before_reporting_success_or_removing_original(tmp_path, monkeypatch, mode):
    import shutil

    inbox = tmp_path / "Mail"
    inbox.mkdir()
    source = inbox / "E01.pdf"
    source.write_bytes(b"original")
    job = tmp_path / "Job"
    plan = plan_filing(build_source_index(inbox), [str(source)], job, mode=mode)
    monkeypatch.setattr(shutil, "copyfileobj", lambda src, dst, **kw: dst.write(b"truncated"))
    with pytest.raises(OrganizeError, match="Inspect") as error:
        apply_filing(plan)
    assert error.value.completed == [] and error.value.remaining == [str(source)]
    assert source.read_bytes() == b"original"
    assert str(job / "02-Project" / source.name) in str(error.value)


def test_do_not_move_into_a_different_folder_at_the_same_location(tmp_path):
    inbox = tmp_path / "Mail"
    inbox.mkdir()
    source = inbox / "E01.pdf"
    source.write_bytes(b"original")
    job = tmp_path / "Job"
    folder = job / "Issued"
    folder.mkdir(parents=True)
    plan = plan_filing(build_source_index(inbox), [str(source)], job, mode="move", existing_folder="Issued")
    folder.rename(job / "Former")
    folder.mkdir()
    with pytest.raises(OrganizeError, match="folder changed"):
        apply_filing(plan)
    assert source.read_bytes() == b"original" and not list(folder.iterdir())


@pytest.mark.parametrize("changed", ["source", "target"])
def test_move_checks_both_files_after_copying_metadata(tmp_path, monkeypatch, changed):
    import shutil

    inbox = tmp_path / "Mail"
    inbox.mkdir()
    source = inbox / "E01.pdf"
    source.write_bytes(b"original")
    job = tmp_path / "Job"
    target = job / "02-Project" / source.name
    plan = plan_filing(build_source_index(inbox), [str(source)], job, mode="move")

    def edited(src, dst, **kwargs):
        (src if changed == "source" else dst).write_bytes(b"updated")

    monkeypatch.setattr(shutil, "copystat", edited)
    with pytest.raises(OrganizeError, match="Inspect") as error:
        apply_filing(plan)
    assert error.value.completed == [] and error.value.remaining == [str(source)]
    assert source.read_bytes() == (b"updated" if changed == "source" else b"original")
    assert target.read_bytes() == (b"updated" if changed == "target" else b"original")
