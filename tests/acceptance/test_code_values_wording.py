"""What a 2023 code-based study sheet says about using the code values (owner decision, 2026-12-01).

The values and citations are facts used for education, so no sheet may still warn that distribution clearance is
unverified. The reference records those values come from are hashed into every saved result, so they stay
byte-for-byte unchanged: a result saved before the wording change still names a reference Fieldcraft ships."""

import hashlib
from importlib.resources import files

import pytest

from ohmni_fieldcraft.documents.electrical import CODE_VALUES_USE
from ohmni_fieldcraft.services import tools

CODE_STUDIES = ["service-protection-2023", "commercial-unbalanced-2023", "feeder-protection-2023",
                "commercial-service-2023", "commercial-feeder-2023", "receptacle-demand-2023", "lighting-load-2023",
                "conduit-fill-2023", "feeder-ampacity"]

# sha256 of each shipped reference record, as on main before the wording change. A saved result records one of
# these; changing a record's bytes would leave older saved results naming a reference that no longer ships.
REFERENCE_SHA256 = {
    "commercial-feeder-2023-v1.json": "2010981372eaa6265ddbb6706c7856887c7a5a39a3225443aaec5257f6b842ad",
    "commercial-service-2023-v1.json": "d9b66e3bf728b2114cf058fb9556d7c0f2abe75864cb049e826e8df22d2f75ab",
    "commercial-unbalanced-2023-v1.json": "438200ec191238254751cc9c391888107a0ebaf168428012d3e833b9da7dffa7",
    "conduit-fill-study-2023-v1.json": "24287e601bb8e16466da3024af5c7206577761ba52144d461d99c8ce306d4f09",
    "feeder-ampacity-2023-v1.json": "b83fa8c38d7c5bb90c20f433d52b1e2f19aa80aba0ab1861b775480f4607ec0a",
    "feeder-protection-2023-v1.json": "583573a703449add49f19499e1ca6e3e569d385b886ee5b61168094f143d68bb",
    "lighting-load-2023-v1.json": "b148af097921a7bd590e9d615cd0f6f9a5531817fa37c9fb7a095966821468b8",
    "receptacle-demand-2023-v1.json": "a1def0aff098b3a932116a1fe470aa879060abf6c15bb8ed3423b741757c8795",
    "service-protection-2023-v1.json": "15ac8e436c189d33356bcca008a9bdad02c55ab840bc16dbae4e11abb19c91b6",
}


@pytest.mark.parametrize("name", CODE_STUDIES)
def test_study_sheet_drops_the_clearance_warning(name):
    tool = tools.TOOLS[name]
    result = tools.run(name, tool.example)
    shown = result.model_dump_json()
    assert result.status == "completed", shown[:500]
    for stale in ("distribution clearance", "derived-rule", "Free Access notice", "Free Access restriction",
                  "distribution permission", "source rights"):
        assert stale not in shown, (name, stale)


@pytest.mark.parametrize("name", [n for n in CODE_STUDIES if n != "commercial-unbalanced-2023"])
def test_study_sheet_says_how_the_code_values_are_used(name):
    result = tools.run(name, tools.TOOLS[name].example)
    assert CODE_VALUES_USE in result.model_dump_json()


@pytest.mark.parametrize("file_name", sorted(REFERENCE_SHA256))
def test_reference_records_are_unchanged_for_saved_results(file_name):
    raw = files("ohmni_fieldcraft.resources").joinpath(f"references/{file_name}").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == REFERENCE_SHA256[file_name]
