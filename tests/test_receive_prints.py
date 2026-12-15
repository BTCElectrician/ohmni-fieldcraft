"""Reconstructed handoffs. Synthetic PDF envelopes test copying, never PDF interpretation."""

import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from ohmni_fieldcraft.cli.main import dispatch, parser
from ohmni_fieldcraft.starter.organize import OrganizeError
from ohmni_fieldcraft.starter.receive import ORIGINS, _name_key, receive
from ohmni_fieldcraft.toolkit_paths import InsideCheckout


@pytest.mark.parametrize("name", ["CON.pdf", "PrN.first.pdf", "COM¹.pdf", "LPT4 .pdf", "ConOut$.pdf"])
def test_reject_windows_device_names_on_every_host(name):
    # Check in memory because Windows cannot create these test files.
    with pytest.raises(OrganizeError, match="portable filename"):
        _name_key(name)


def test_device_prefix_is_not_a_device_name():
    assert _name_key("Contractor’s Prints.PDF") == "contractor’s prints.pdf"


def make(root, name="Sent by PM.pdf", text=b"rev1"):
    root.mkdir(parents=True, exist_ok=True)
    path = root / name
    path.write_bytes(b"%PDF-1.7\n" + text + b"\n%%EOF\n")
    return path


def cli(capsys, inbox, *args, code=0):
    parsed = parser().parse_args(["receive-prints", "--inbox", str(inbox), *map(str, args)])
    assert dispatch(parsed) == code
    return json.loads(capsys.readouterr().out)


@pytest.mark.parametrize("origin", ORIGINS)
def test_from_pm_to_saved_set(capsys, tmp_path, origin):
    source = make(tmp_path / "incoming")
    original = source.read_bytes()
    second = make(source.parent, "Specs.PDF", b"specs")
    same = make(source.parent, "Forwarded copy.pdf")
    make(source.parent, "other.pdf", b"other project")
    inbox = tmp_path / "Job 1" / "01-Inbox"
    inbox.mkdir(parents=True)
    args = ["--from", origin, "--file", source, "--file", second, "--file", same]
    plan = cli(capsys, inbox, *args)
    assert plan["status"] == "preview" and not list(inbox.iterdir())
    assert len(plan["sources"]) == 3 and "other.pdf" not in str(plan)
    target = Path(plan["destination"])
    assert target.parent == inbox
    assert plan["selection"]["duplicates"] == [{"name": same.name, "same_as": source.name}]
    approved = [*args, "--approve", plan["approval"]]
    saved = cli(capsys, inbox, *approved)
    assert saved["status"] == "saved" and source.read_bytes() == original and same.exists()
    assert sorted(p.name for p in target.iterdir()) == [source.name, second.name, "receipt.json"]
    assert (target / source.name).read_bytes() == original
    receipt = (target / "receipt.json").read_text()
    assert str(tmp_path) not in receipt and "other.pdf" not in receipt
    selection = json.loads(receipt)["selection"]
    assert selection["from"] == origin and selection["issue"] == "unverified"
    assert selection["copies"][0]["sha256"] == hashlib.sha256(original).hexdigest()
    assert cli(capsys, inbox, *approved)["status"] == "already_saved"
    (target / source.name).write_bytes(b"modified")
    assert cli(capsys, inbox, *approved, code=3)["status"] == "hold"
    assert (target / source.name).read_bytes() == b"modified" and source.read_bytes() == original


@pytest.mark.parametrize("change", ["source", "file", "job", "origin", "selection", "approval"])
def test_consent_is_for_the_exact_selection(tmp_path, change):
    file = make(tmp_path / "email")
    other = make(tmp_path / "elsewhere")
    inbox = tmp_path / "Job"
    inbox.mkdir()
    new = tmp_path / "Other job"
    new.mkdir()
    preview = receive(inbox, "email", [file])
    if change == "file":
        make(file.parent, text=b"rev2")
    with pytest.raises(OrganizeError, match="changed"):
        receive(
            new if change == "job" else inbox,
            "local" if change == "origin" else "email",
            {"source": [other], "selection": [file, other]}.get(change, [file]),
            "" if change == "approval" else preview["approval"],
        )
    assert not list(inbox.iterdir()) and not list(new.iterdir())


def test_conflicting_names_preserved(tmp_path):
    a = make(tmp_path / "a", "E1.pdf")
    b = make(tmp_path / "b", "e1.PDF", b"rev2")
    with pytest.raises(OrganizeError, match="different PDFs"):
        receive(tmp_path, "ipad", [a, b])
    assert a.read_bytes() != b.read_bytes() and len(list(tmp_path.iterdir())) == 2


@pytest.mark.parametrize("data", [b"", b"login", b"%PDF-1.5\npartial"])
def test_no_password_page_or_incomplete_download(tmp_path, data):
    file = make(tmp_path)
    file.write_bytes(data)
    with pytest.raises(OrganizeError):
        receive(tmp_path, "fieldwire", [file])


def test_no_repo_destination(tmp_path):
    with pytest.raises(InsideCheckout):
        receive(Path(__file__).resolve().parents[1], "local", [make(tmp_path)])


def test_no_shortcut_or_unselected_path(tmp_path):
    source = make(tmp_path)
    preview = receive(tmp_path, "local", [source])
    other = tmp_path / "other"
    other.mkdir()
    link = tmp_path / "not mine.pdf"
    try:
        link.symlink_to(source)
        Path(preview["destination"]).symlink_to(other, target_is_directory=True)
    except OSError:
        pytest.skip("No symlink privileges")
    alias = tmp_path / "shortcut"
    alias.symlink_to(other, target_is_directory=True)
    with pytest.raises(OrganizeError):
        receive(tmp_path, "local", [link])
    with pytest.raises(OrganizeError):
        receive(tmp_path, "local", [alias / make(other).name])
    with pytest.raises(OrganizeError):
        receive(alias / "child", "local", [source])
    with pytest.raises(ValueError):
        receive(tmp_path, "local", [source], preview["approval"])
    assert [f.name for f in other.iterdir()] == ["Sent by PM.pdf"]


def test_interrupted_copy_is_not_accepted_or_overwritten(tmp_path):
    files = [make(tmp_path)]
    plan = receive(tmp_path, "local", files)
    with (
        patch("shutil.copyfileobj", return_value=None),
        pytest.raises(OrganizeError, match="Incomplete intake"),
    ):
        receive(tmp_path, "local", files, plan["approval"])
    assert not (Path(plan["destination"]) / "receipt.json").exists()
    with pytest.raises(OrganizeError, match="Incomplete receipt"):
        receive(tmp_path, "local", files, plan["approval"])


def test_body_replaced_or_receipt_removed(tmp_path):
    pdf = make(tmp_path)
    plan = receive(tmp_path, "local", [pdf])
    receive(tmp_path, "local", [pdf], plan["approval"])
    receipt = Path(plan["destination"]) / "receipt.json"
    receipt.write_text('{"selection":{"from":"look elsewhere"}}')
    with pytest.raises(OrganizeError, match="changed"):
        receive(tmp_path, "local", [pdf])


def test_second_session_can_check_without_original(tmp_path, capsys):
    source = make(tmp_path)
    selection = receive(tmp_path, "local", [source])
    target = Path(selection["destination"])
    receive(tmp_path, "local", [source], selection["approval"])
    source.rename(tmp_path / "moved elsewhere.pdf")
    check = parser().parse_args(["receive-prints", "--check", str(target)])
    assert dispatch(check) == 0
    assert json.loads(capsys.readouterr().out)["selection"] == selection["selection"]
    make(target, text=b"different issue")
    assert dispatch(check) == 3
    assert json.loads(capsys.readouterr().out)["status"] == "hold"
