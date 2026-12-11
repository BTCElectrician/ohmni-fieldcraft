from pathlib import Path

import pytest

from ohmni_fieldcraft.starter.punchlist import (
    ObservedItem,
    PunchItem,
    PunchListError,
    merge_items,
    parse_punch_list,
    render_markdown,
    render_punch_list,
    write_new_punch_list,
)


def test_merge_items_adds_new_items_with_stable_ids_and_defaults():
    result = merge_items(
        [],
        [
            ObservedItem(location="Loading dock", observation="Missing conduit strap at column B4", source_ref="voice-note-1"),
            ObservedItem(location="Electrical room", observation="Panel LP-2 cover missing", source_ref="voice-note-1"),
        ],
    )
    assert len(result.added) == 2
    assert len({item.item_id for item in result.items}) == 2
    for item in result.items:
        assert item.owner == ""  # unassigned trade stays unassigned
        assert item.status == "open"  # uncertain completion stays unverified


def test_merge_items_detects_repeat_without_duplicating_row():
    first = merge_items(
        [], [ObservedItem(location="Loading dock", observation="Missing conduit strap at column B4", source_ref="voice-note-1")]
    )
    second = merge_items(
        first.items,
        [ObservedItem(location="Loading dock", observation="Missing conduit strap at column B4", source_ref="voice-note-2")],
    )
    assert len(second.items) == 1
    assert second.added == []
    assert second.duplicates == [{"observation": "Missing conduit strap at column B4", "duplicate_of": first.added[0]}]
    assert "voice-note-1" in second.items[0].source_ref
    assert "voice-note-2" in second.items[0].source_ref


def test_merge_items_preserves_correction_and_identity():
    first = merge_items(
        [], [ObservedItem(location="Loading dock", observation="Missing conduit strap at column B4", source_ref="voice-note-1")]
    )
    item_id = first.added[0]
    corrected = merge_items(
        first.items,
        [ObservedItem(location="Loading dock", observation="", status="complete", source_ref="voice-note-2", corrects=item_id)],
    )
    assert len(corrected.items) == 1  # no duplicate row created
    assert corrected.items[0].item_id == item_id  # identity preserved
    assert corrected.items[0].status == "complete"
    assert corrected.corrected == [item_id]


def test_merge_items_reindexes_after_correction_so_a_later_repeat_still_dedups():
    first = merge_items(
        [], [ObservedItem(location="Loading dock", observation="Missing conduit strap at column B4", source_ref="voice-note-1")]
    )
    item_id = first.added[0]
    # one batch: correct the wording, then a later entry repeats the *corrected* wording
    batch = merge_items(
        first.items,
        [
            ObservedItem(location="Loading dock", observation="Missing conduit strap at column B6", source_ref="voice-note-2", corrects=item_id),
            ObservedItem(location="Loading dock", observation="Missing conduit strap at column B6", source_ref="voice-note-3"),
        ],
    )
    assert len(batch.items) == 1  # still one item, not a second row for the "new" repeat
    assert batch.added == []
    assert batch.duplicates == [{"observation": "Missing conduit strap at column B6", "duplicate_of": item_id}]
    assert batch.items[0].observation == "Missing conduit strap at column B6"
    assert "voice-note-3" in batch.items[0].source_ref


def test_merge_items_correcting_one_of_two_pre_duplicated_items_does_not_evict_the_others_key():
    """A hand-edited export can already contain two rows sharing a (location, observation) key —
    merge_items never creates that itself, but doesn't control what a human pastes back in.
    Correcting one of them must not evict the other's index entry (a real regression found by
    independent review of the first reindexing fix)."""
    existing = [
        PunchItem(item_id="aaa", location="Loading dock", observation="Missing conduit strap at column B4"),
        PunchItem(item_id="bbb", location="Loading dock", observation="Missing conduit strap at column B4"),
    ]
    result = merge_items(
        existing,
        [
            ObservedItem(location="Loading dock", observation="Missing conduit strap at column B9", corrects="aaa"),
            ObservedItem(location="Loading dock", observation="Missing conduit strap at column B4", source_ref="voice-note-9"),
        ],
    )
    assert result.added == []
    assert result.duplicates == [{"observation": "Missing conduit strap at column B4", "duplicate_of": "bbb"}]
    assert len(result.items) == 2


def test_merge_items_correction_that_collides_with_another_item_is_reported_not_silently_merged():
    existing = [
        PunchItem(item_id="aaa", location="Loading dock", observation="Missing conduit strap at column B4"),
        PunchItem(item_id="bbb", location="Loading dock", observation="Missing conduit strap at column B6"),
    ]
    result = merge_items(
        existing,
        [ObservedItem(location="Loading dock", observation="Missing conduit strap at column B6", corrects="aaa")],
    )
    assert result.corrected == ["aaa"]
    assert result.duplicates == [{"observation": "Missing conduit strap at column B6", "duplicate_of": "bbb"}]
    assert len(result.items) == 2
    assert result.items[0].observation == "Missing conduit strap at column B6"


def test_append_source_ref_accepts_a_semicolon_joined_new_ref():
    from ohmni_fieldcraft.starter.punchlist import _append_source_ref

    assert _append_source_ref("voice-note-1", "voice-note-2; voice-note-3") == "voice-note-1; voice-note-2; voice-note-3"
    assert _append_source_ref("voice-note-1", "voice-note-1") == "voice-note-1"
    assert _append_source_ref("voice-note-1", "") == "voice-note-1"


def test_merge_items_compares_source_refs_as_whole_tokens():
    first = merge_items(
        [], [ObservedItem(location="Loading dock", observation="Missing conduit strap", source_ref="voice-note-10")]
    )
    # "voice-note-1" is a substring of the already-recorded "voice-note-10" but is a different reference
    second = merge_items(
        first.items,
        [ObservedItem(location="Loading dock", observation="Missing conduit strap", source_ref="voice-note-1")],
    )
    refs = second.items[0].source_ref.split(";")
    assert [ref.strip() for ref in refs] == ["voice-note-10", "voice-note-1"]


def test_merge_items_correction_of_unknown_id_raises():
    with pytest.raises(PunchListError, match="unknown item_id"):
        merge_items([], [ObservedItem(location="Loading dock", observation="", status="complete", corrects="does-not-exist")])


def test_parse_and_render_round_trip():
    result = merge_items(
        [],
        [ObservedItem(location="Loading dock", observation="Missing conduit strap", owner="", status="open", open_question="Confirm strap size")],
    )
    csv_text = render_punch_list(result.items)
    reparsed = parse_punch_list(csv_text)
    assert len(reparsed) == 1
    assert reparsed[0].observation == "Missing conduit strap"
    assert reparsed[0].open_question == "Confirm strap size"


def test_write_new_punch_list_refuses_to_overwrite_an_edited_export(tmp_path: Path):
    target = tmp_path / "punch-list.csv"
    target.write_text("a previously edited export", encoding="utf-8")
    result = merge_items([], [ObservedItem(location="Loading dock", observation="Missing conduit strap")])
    with pytest.raises(PunchListError, match="refusing to overwrite"):
        write_new_punch_list(target, result.items)
    assert target.read_text(encoding="utf-8") == "a previously edited export"


def test_render_punch_list_escapes_formula_like_text_and_uses_lf():
    item = PunchItem(item_id="abc123", location="Loading dock", observation="=cmd|' /C calc'!A0", owner="+1+1")
    rendered = render_punch_list([item])
    assert "'=cmd|' /C calc'!A0" in rendered
    assert "'+1+1" in rendered
    assert "\r" not in rendered
    reparsed = parse_punch_list(rendered)
    assert reparsed[0].observation == "'=cmd|' /C calc'!A0"


def test_parse_punch_list_rejects_unrecognized_header_instead_of_silently_emptying():
    edited = "ID,Where,What\n1,Loading dock,Missing strap\n"
    with pytest.raises(PunchListError, match="unrecognized punch-list header"):
        parse_punch_list(edited)


def test_render_markdown_escapes_pipes_and_shows_unassigned_owner():
    item = PunchItem(item_id="abc123", location="Loading dock", observation="Feeder | 200A | UNVERIFIED")
    markdown = render_markdown([item])
    assert r"Feeder \| 200A \| UNVERIFIED" in markdown
    assert "unassigned" in markdown
    # exactly one row's worth of extra pipes beyond the two header/separator lines' fixed columns
    assert markdown.count("\n") == 3


def test_items_carry_the_observed_date_and_corrections_record_their_own():
    first = merge_items([], [ObservedItem(location="Loading dock", observation="Missing strap at B4",
                                          source_ref="walk-1", date="2026-09-08")])
    item_id = first.added[0]
    assert first.items[0].date_found == "2026-09-08" and first.items[0].last_updated == ""
    later = merge_items(first.items, [ObservedItem(location="Loading dock", observation="", status="complete",
                                                   source_ref="walk-2", date="2026-09-10", corrects=item_id)])
    assert later.items[0].date_found == "2026-09-08"  # the original date is never rewritten
    assert later.items[0].last_updated == "2026-09-10"
    assert "2026-09-08" in render_markdown(later.items)


def test_a_list_saved_before_date_columns_still_loads():
    legacy = "item_id,location,observation,proposed_action,owner,status,source_ref,open_question\n" \
             "abc123,Loading dock,Missing strap at B4,,,open,walk-1,\n"
    items = parse_punch_list(legacy)
    assert items[0].date_found == "" and items[0].observation == "Missing strap at B4"
    assert render_punch_list(items).splitlines()[0].startswith("item_id,date_found,")
