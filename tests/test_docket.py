"""In-memory docket and fold checks.

`Docket` is built in memory by `flows.transcribe` and consumed by
`flows.revise.pull` and `flows.proof_setter.run`; it has no JSON wire format.
"""

import pytest
from helpers import (
    a_correct,
    a_drop,
    a_master_proof,
    a_move,
    returned_copies,
)

from comment_review.desk import report as events
from comment_review.desk.proof.master_proof import MasterProof
from comment_review.desk.work.fold import Fold
from comment_review.docket.docket import (
    Alteration,
    Docket,
    Schedule,
    canonical_schedule_path,
)
from comment_review.flows.places import places_of
from comment_review.flows.revise import _set_by
from comment_review.reading.context import ReadingContext

#: One ordinary alteration, for the cases whose subject is a schedule's own
#: fields rather than what any particular mark transcribes to.
A_ROW = Alteration(cue="b1", text="# new")
READING = ReadingContext(language="python", reader="lexical")

#: The two paragraphs the move cases below stand on -- the sentence that
#: travels, and what is already at the place it travels to.
SNIPPET = "# the sentence that moves\n"
AT_THE_DESTINATION = "# a different sentence\n"


def _refused_reasons(copies) -> list[str]:
    """Every reason the parse gave for an entry it would not read as a mark."""
    return [
        reason
        for copy in copies
        for sheet in copy.sheets
        for one in sheet.refused
        for reason in one.reasons
    ]


def _fold(copies, bases: dict | None = None):
    """The fold over the copies: which places it comes out of decided."""
    anchors = {
        mark.address: mark.anchor
        for copy in copies
        for sheet in copy.sheets
        for mark in sheet.marks
    }
    return Fold(places_of(list(copies), bases or {}, anchors), turn=0).run()


def _settled(copies, bases: dict | None = None) -> list[str]:
    """Every address the fold settles."""
    return sorted(
        one.address
        for one in _fold(copies, bases).events
        if isinstance(one, events.Decided)
    )


@pytest.mark.parametrize(
    "first,second",
    [
        ("pkg/a.py", "./pkg/a.py"),
        ("pkg/a.py", "pkg\\a.py"),
        ("pkg/a.py", "PKG/A.py"),
        ("pkg/a.py", "pkg/../pkg/a.py"),
        ("pkg/a.py", "pkg//a.py"),
    ],
)
def test_two_schedules_for_one_page_via_variant_spelling_share_canonical_key(
    first, second
):
    assert canonical_schedule_path(first) == canonical_schedule_path(second)


def test_strasse_and_sharp_s_keep_distinct_canonical_keys():
    assert canonical_schedule_path("Strasse.py") != canonical_schedule_path(
        "Stra\u00dfe.py"
    )


def test_schedule_path_keeps_dotdot_for_escape_guard():
    """Normalization is for the duplicate key only; `Schedule.path` keeps `..`
    so `flows.proof_setter` still refuses it through `can_escape`."""
    schedule = Schedule(
        path="pkg/../pkg/a.py",
        sha="a",
        alterations=(A_ROW,),
        reading=READING,
    )
    assert schedule.path == "pkg/../pkg/a.py"


class TestTheDocketsOwnPages:
    def test_edits_is_the_cue_to_text_map_the_setter_consumes(self):
        schedule = Schedule(
            path="m.py",
            sha="sha",
            alterations=(
                Alteration(cue="b1", text="# new"),
                Alteration(cue="c0", text=None),
            ),
            reading=READING,
        )
        assert schedule.edits == {"b1": "# new", "c0": None}

    def test_an_alteration_carries_the_anchor_it_was_given(self):
        schedule = Schedule(
            path="m.py",
            sha="sha",
            alterations=(
                Alteration(cue="b1", text="# new", anchor="x = 1"),
                Alteration(cue="b3", text="# moved"),
            ),
            reading=READING,
        )
        assert [one.anchor for one in schedule.alterations] == ["x = 1", None]
        assert schedule.anchors == {"b1": "x = 1"}


def test_a_null_sha_reads_as_ABSENT_not_the_word_None(tmp_path):
    """A sheet carrying `"sha": null` folds to `""` at `Sheet.deserialize`."""
    wire = a_master_proof(
        tmp_path / "repo", {"block-context": {"m.py@b1": a_correct("m.py@b1")}}
    ).serialize()
    wire["edit_copies"][0]["sheets"][0]["sha"] = None
    proof, why = MasterProof.deserialize("4c", wire)
    assert proof is not None, why
    assert proof.edit_copies[0].sheets[0].sha == ""


def test_an_empty_role_maps_set_by_to_empty():
    page = Schedule(
        path="m.py", sha="0" * 40, alterations=(A_ROW,), reading=READING, role=""
    )
    docket = Docket(schedules=(page,))
    assert set(_set_by(docket).values()) == {""}


def test_a_settled_move_DELETES_its_origin_and_writes_its_destination():
    """A `move` deletes its origin and writes its destination."""
    move = a_move(
        "m.py@a0", "m.py@a8", change=SNIPPET, reads=AT_THE_DESTINATION + SNIPPET
    )
    copies = returned_copies(
        {"block-context": {"m.py@a0": move}, "function-context": {"m.py@a0": move}}
    )
    fold = _fold(copies, {"m.py@a0": SNIPPET, "m.py@a8": AT_THE_DESTINATION})
    assert sorted(fold.decided) == ["m.py@a0", "m.py@a8"]
    assert fold.decided["m.py@a0"].text == ""
    assert fold.decided["m.py@a8"].text == AT_THE_DESTINATION + SNIPPET


def test_a_change_in_the_RETIRED_ARRAY_FORM_never_reaches_the_docket():
    """A list-shaped `change` is refused by `Sheet.deserialize` before fold."""
    mark = a_correct("m.py@b1")
    mark["change"] = [mark["change"]]
    copies = returned_copies({"block-context": {"m.py@b1": mark}})
    assert _refused_reasons(copies), "the array form must not read as a mark"
    assert _settled(copies) == []


def test_an_EMPTY_change_refuses_where_the_instruction_may_not_empty():
    mark = a_correct("m.py@b1")
    mark["change"] = ""
    copies = returned_copies({"block-context": {"m.py@b1": mark}})
    assert _refused_reasons(copies)
    assert _settled(copies) == []


def test_an_EMPTY_change_IS_the_delete_where_the_row_may_empty():
    mark = a_drop("m.py@b1")
    mark["change"] = ""
    copies = returned_copies({"block-context": {"m.py@b1": mark}})
    assert not _refused_reasons(copies)
    assert _settled(copies) == ["m.py@b1"]


def test_NO_DOCKET_CARRIES_ONE_END_OF_A_MOVE():
    """A move settles or escalates whole, never one end."""
    copies = returned_copies(
        {
            "block-context": {
                "m.py@a0": a_move(
                    "m.py@a0",
                    "m.py@a8",
                    change=SNIPPET,
                    reads=AT_THE_DESTINATION + SNIPPET,
                )
            },
            "module-context": {"m.py@a8": a_correct("m.py@a8", "a different sentence")},
        }
    )
    bases = {"m.py@a0": SNIPPET, "m.py@a8": AT_THE_DESTINATION}
    assert _settled(copies, bases) == []
    refused = [
        one for one in _fold(copies, bases).events if isinstance(one, events.Refused)
    ]
    assert refused == [], "the pair must be carried forward, not refused"
