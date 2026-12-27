"""The `disposition` command: the chief closes the proof, from the console.

! DRIVEN THROUGH `main()` AND `sys.argv` over the real chain -- `collate`
deals, `turn` holds the place open, `disposition` rules it. `P5` of
`docs/plans/0.2.4-the-turn-as-commands.md`, and T16's other half.

! THE EXIT CODES ARE `collate`'s, read there for the reason
`tests/test_turn_command.py` gives.
"""

import json

import pytest
from helpers import (
    BASE,
    DOS,
    TWO,
    a_clean,
    a_correct_setting,
    a_move,
    a_patch,
    chief_docket_of,
    deal,
    disposition,
    held_open,
    place_on,
    proof_at,
    turn,
)

from comment_review.commands import report
from comment_review.desk.proof.disposition import ORIGINAL
from comment_review.flows.proof_io import load_proof

RECAST = "# one\n# both\n# three\n"


@pytest.mark.parametrize("fault", ["missing", "contradictory", "installed"])
def test_saved_context_refusal_preserves_disposition_artifacts(
    tmp_path, monkeypatch, capsys, fault
):
    from conftest import run_command

    from comment_review.commands import disposition as disposition_command

    held_open(tmp_path, monkeypatch, capsys)
    proof_path = tmp_path / "proof1.json"
    wire = json.loads(proof_path.read_text(encoding="utf-8"))
    if fault == "missing":
        wire.pop("page_readings")
    elif fault == "contradictory":
        wire["edit_copies"][0]["sheets"][0]["reading"]["reader"] = "another-reader"
    else:
        from conftest import install_another_reader

        install_another_reader(monkeypatch)
    proof_path.write_text(json.dumps(wire), encoding="utf-8")
    (tmp_path / "final.json").write_bytes(b"previous output")
    before = {path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()}

    def forbidden(*args, **kwargs):
        pytest.fail("refused metadata reached address work")

    monkeypatch.setattr("comment_review.flows.bus._places_on", forbidden)
    code, out = run_command(
        monkeypatch,
        capsys,
        disposition_command,
        "--proof",
        str(proof_path),
        "--address",
        "m.py@b1",
        "--ruling",
        "taken_in",
        "--side",
        "function-context",
        "--reason",
        "stands",
        "--proof-out",
        str(tmp_path / "final.json"),
    )
    assert code == report.UNREADABLE, out
    assert {
        path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()
    } == before


def _taken_in(address: str, side: str, reason: str) -> dict:
    return {"address": address, "answer": "taken_in", "side": side, "reason": reason}


def _closed(tmp_path):
    proof, why = load_proof(tmp_path / "final.json")
    assert proof is not None, why
    return proof


class TestTheChiefRules:
    def test_a_chief_ruling_and_a_role_settlement_keep_distinct_labels(
        self, tmp_path, monkeypatch, capsys
    ):
        settled = {
            role: {"m.py@b2": a_clean("m.py@b2")}
            for role in ("block-context", "function-context")
        }
        held_open(
            tmp_path,
            monkeypatch,
            capsys,
            settled,
            {"m.py@b1": BASE, "m.py@b2": "# four\n# five\n# six\n"},
        )
        code, out = disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [_taken_in("m.py@b1", "function-context", "theirs reads better")],
        )
        assert code == report.OK, out
        assert "taken_in m.py@b1: function-context -- theirs reads better" in out
        assert "decided m.py@b2: original" in out
        assert "decided m.py@b1" not in out

    def test_a_taken_in_side_stands_on_the_chief_and_the_proof_closes(
        self, tmp_path, monkeypatch, capsys
    ):
        held_open(tmp_path, monkeypatch, capsys)
        code, out = disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [
                {
                    "address": "m.py@b1",
                    "answer": "taken_in",
                    "side": "function-context",
                    "reason": "theirs reads better",
                }
            ],
        )
        assert code == report.OK, out
        assert "taken_in m.py@b1: function-context -- theirs reads better" in out
        assert "decided m.py@b1" not in out
        place = place_on(_closed(tmp_path), "m.py@b1")
        assert place["state"] == "stands"
        assert place["text"] == DOS
        assert place["disposition"]["side"] == "function-context"

    def test_a_taken_in_of_the_original_writes_no_entry(
        self, tmp_path, monkeypatch, capsys
    ):
        held_open(tmp_path, monkeypatch, capsys)
        code, out = disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [
                {
                    "address": "m.py@b1",
                    "answer": "taken_in",
                    "side": ORIGINAL,
                    "reason": "neither improves it",
                }
            ],
        )
        assert code == report.OK, out
        assert "taken_in m.py@b1: original -- neither improves it" in out
        assert "decided m.py@b1" not in out
        place = place_on(_closed(tmp_path), "m.py@b1")
        assert place["disposition"]["side"] == ORIGINAL
        assert place["text"] is None

    def test_a_recast_carries_the_chiefs_own_prose(self, tmp_path, monkeypatch, capsys):
        held_open(tmp_path, monkeypatch, capsys)
        code, out = disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [
                {
                    "address": "m.py@b1",
                    "answer": "recast",
                    "reason": "both half right",
                    "prose": RECAST,
                }
            ],
        )
        assert code == report.OK, out
        assert "recast m.py@b1: copy-chief -- both half right" in out
        assert "decided m.py@b1" not in out
        assert place_on(_closed(tmp_path), "m.py@b1")["text"] == RECAST

    def test_an_empty_recast_drops_the_whole_paragraph(
        self, tmp_path, monkeypatch, capsys
    ):
        """`decision-log.md Process: #299`: the chief's empty prose is the
        paragraph removed, and the chief's copy says so with a `drop`."""
        held_open(tmp_path, monkeypatch, capsys)
        code, out = disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [
                {
                    "address": "m.py@b1",
                    "answer": "recast",
                    "reason": "neither half belongs here",
                    "prose": "",
                }
            ],
        )
        assert code == report.OK, out
        assert place_on(_closed(tmp_path), "m.py@b1")["text"] == ""


class TestTheChiefRecastsADecidedPlace:
    """`decision-log.md Process: #310`: the chief may recast a place the
    roles settled, to bring it into line with the style sheet.

    `m.py@b2` is cleaned by both roles, so it stands on its paragraph; `m.py@b1`
    is held open and ruled as usual.
    """

    TEXTS = {"m.py@b1": BASE, "m.py@b2": "# four\n# five\n# six\n"}
    DECIDED = {
        role: {"m.py@b2": a_clean("m.py@b2")}
        for role in ("block-context", "function-context")
    }
    STYLE = "the style sheet: sentences end with a full stop"
    PROSE = "# Four.\n# Five.\n# Six.\n"

    def _ruled(self, tmp_path, monkeypatch, capsys, ruling):
        held_open(tmp_path, monkeypatch, capsys, self.DECIDED, self.TEXTS)
        return disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [_taken_in("m.py@b1", "function-context", "theirs reads better"), ruling],
        )

    def test_the_recast_sets_the_place_and_the_chief_marks_it(
        self, tmp_path, monkeypatch, capsys
    ):
        code, out = self._ruled(
            tmp_path,
            monkeypatch,
            capsys,
            {
                "address": "m.py@b2",
                "answer": "recast",
                "reason": self.STYLE,
                "prose": self.PROSE,
            },
        )
        assert code == report.OK, out
        assert f"recast m.py@b2: copy-chief -- {self.STYLE}" in out
        after_recast = out.split(f"recast m.py@b2: copy-chief -- {self.STYLE}", 1)[1]
        assert "decided m.py@b2" not in after_recast
        place = place_on(_closed(tmp_path), "m.py@b2")
        assert (place["state"], place["text"]) == ("stands", self.PROSE)

    def test_an_empty_recast_drops_the_settled_paragraph(
        self, tmp_path, monkeypatch, capsys
    ):
        code, out = self._ruled(
            tmp_path,
            monkeypatch,
            capsys,
            {
                "address": "m.py@b2",
                "answer": "recast",
                "reason": self.STYLE,
                "prose": "",
            },
        )
        assert code == report.OK, out
        assert place_on(_closed(tmp_path), "m.py@b2")["text"] == ""

    def test_a_recast_repeating_the_paragraph_is_BROKEN(
        self, tmp_path, monkeypatch, capsys
    ):
        held_open(tmp_path, monkeypatch, capsys, self.DECIDED, self.TEXTS)
        settled = place_on(proof_at(tmp_path, 1), "m.py@b2")
        assert (settled["state"], settled["text"]) == ("stands", None)
        code, out = disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [
                _taken_in("m.py@b1", "function-context", "theirs reads better"),
                {
                    "address": "m.py@b2",
                    "answer": "recast",
                    "reason": self.STYLE,
                    "prose": settled["base"],
                },
            ],
        )
        assert code == report.BROKEN, out
        assert "copy-chief m.py@b2: nothing to recast" in out
        assert not (tmp_path / "final.json").exists()


class TestTheChiefRulesAMoveThenItsEnds:
    """The chief rules an undecided move's placement once, then its ends.

    `decision-log.md Process: #195` item 4 and `#201`: the placement ruling
    names the move by its two addresses and agrees or withdraws it; each end
    is then an ordinary place, and one that needs words is carried back to
    the chief, who rules it with `disposition` on the proof the first ruling
    wrote.
    """

    TEXTS = {"m.py@b1": "# one\n# two\n# three\n", "m.py@b2": "# four\n# five\n# six\n"}
    #: block-context moves b1's middle line to b2; function-context corrects
    #: b2 and is owed the placement.
    PLANT = {
        "block-context": {
            "m.py@b1": a_move(
                "m.py@b1",
                "m.py@b2",
                change="# two\n",
                reads="# four\n# five\n# six\n# two\n",
            ),
            "m.py@b2": a_clean("m.py@b2"),
        },
        "function-context": {
            "m.py@b1": a_clean("m.py@b1"),
            "m.py@b2": a_correct_setting("m.py@b2", "five", "# four\n# 5\n# six\n"),
        },
    }
    PLACEMENT = {
        "address": "m.py@b1",
        "to": "m.py@b2",
        "answer": "taken_in",
        "side": "block-context",
        "reason": "the line belongs with five",
    }
    #: The origin's paragraph with the moved line taken out of it.
    REMAINDER = "# one\n# three"
    CHIEFS_OWN = "# four\n# 5\n# six\n# two, as the chief words it\n"

    def _placed(self, tmp_path, monkeypatch, capsys):
        deal(tmp_path, monkeypatch, capsys, self.PLANT, self.TEXTS)
        return disposition(
            tmp_path, monkeypatch, capsys, [self.PLACEMENT], proof="proof0.json"
        )

    def test_the_placement_ruling_agrees_the_move_and_carries_its_ends(
        self, tmp_path, monkeypatch, capsys
    ):
        code, out = self._placed(tmp_path, monkeypatch, capsys)
        assert code in (report.REREADS, report.ESCALATIONS), out
        # The ends are carried, so the proof it writes is not closed yet.
        assert "the proof closed" not in out, out
        assert "the proof at turn 0 is not closed" in out, out
        placed = _closed(tmp_path)
        assert [m.placement for m in placed.moves] == ["agreed"]
        assert place_on(placed, "m.py@b1")["state"] == "composed"
        assert place_on(placed, "m.py@b2")["state"] in ("composed", "contested")

    def test_then_each_end_closes_on_its_own_ruling(
        self, tmp_path, monkeypatch, capsys
    ):
        self._placed(tmp_path, monkeypatch, capsys)
        code, out = disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [
                _taken_in("m.py@b1", "block-context", "the remainder reads true"),
                {
                    "address": "m.py@b2",
                    "answer": "recast",
                    "reason": "the arrival and the correction together",
                    "prose": self.CHIEFS_OWN,
                },
            ],
            proof="final.json",
        )
        assert code == report.OK, out
        closed = _closed(tmp_path)
        assert place_on(closed, "m.py@b1")["text"] == self.REMAINDER
        assert place_on(closed, "m.py@b2")["text"] == self.CHIEFS_OWN
        docket = chief_docket_of(closed, tmp_path / "repo")
        (schedule,) = docket.schedules
        assert [(one.cue, one.text) for one in schedule.alterations] == [
            ("b1", self.REMAINDER),
            ("b2", self.CHIEFS_OWN),
        ]

    def test_an_undecided_move_with_no_placement_ruling_is_BROKEN_naming_it(
        self, tmp_path, monkeypatch, capsys
    ):
        deal(tmp_path, monkeypatch, capsys, self.PLANT, self.TEXTS)
        code, out = disposition(tmp_path, monkeypatch, capsys, [], proof="proof0.json")
        assert code == report.BROKEN, out
        assert "copy-chief m.py@b1 -> m.py@b2: the placement of this move" in out
        assert not (tmp_path / "final.json").exists()

    def test_a_ruling_at_an_end_of_an_undecided_move_is_BROKEN(
        self, tmp_path, monkeypatch, capsys
    ):
        deal(tmp_path, monkeypatch, capsys, self.PLANT, self.TEXTS)
        code, out = disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [_taken_in("m.py@b2", "block-context", "too soon")],
            proof="proof0.json",
        )
        assert code == report.BROKEN, out
        assert "copy-chief m.py@b2: an end of an undecided move" in out


class TestTheChiefIsTheSecondPartyToALoneChange:
    """`decision-log.md Process: #385` and `#388`: one role read the stage, so
    its move and its changes reach the chief, who rules each once."""

    TEXTS = TestTheChiefRulesAMoveThenItsEnds.TEXTS
    ARRIVAL = "# four\n# five\n# six\n# two\n"
    MOVE = a_move("m.py@b1", "m.py@b2", change="# two\n", reads=ARRIVAL)
    PLACEMENT = TestTheChiefRulesAMoveThenItsEnds.PLACEMENT
    REMAINDER = TestTheChiefRulesAMoveThenItsEnds.REMAINDER

    def _dealt(self, tmp_path, monkeypatch, capsys, marks):
        """`block-context` alone, clean wherever `marks` holds nothing."""
        marks = {address: a_clean(address) for address in self.TEXTS} | marks
        code = deal(tmp_path, monkeypatch, capsys, {"block-context": marks}, self.TEXTS)
        assert code == report.REREADS
        assert not (tmp_path / "batch1.json").exists()

    def test_the_chiefs_original_withdraws_the_move_and_both_ends_keep_the_base(
        self, tmp_path, monkeypatch, capsys
    ):
        self._dealt(tmp_path, monkeypatch, capsys, {"m.py@b1": self.MOVE})
        code, out = disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [{**self.PLACEMENT, "side": ORIGINAL, "reason": "it reads right here"}],
            proof="proof0.json",
        )
        assert code == report.OK, out
        closed = _closed(tmp_path)
        assert [m.placement for m in closed.moves] == ["withdrawn"]
        for address in self.TEXTS:
            assert place_on(closed, address)["text"] is None
        assert not chief_docket_of(closed, tmp_path / "repo").schedules

    def test_taking_the_move_in_decides_both_ends_in_one_ruling(
        self, tmp_path, monkeypatch, capsys
    ):
        self._dealt(tmp_path, monkeypatch, capsys, {"m.py@b1": self.MOVE})
        code, out = disposition(
            tmp_path, monkeypatch, capsys, [self.PLACEMENT], proof="proof0.json"
        )
        assert code == report.OK, out
        closed = _closed(tmp_path)
        assert [m.placement for m in closed.moves] == ["agreed"]
        assert place_on(closed, "m.py@b1")["text"] == self.REMAINDER
        assert place_on(closed, "m.py@b2")["text"].strip() == self.ARRIVAL.strip()

    def test_a_patch_the_mover_added_at_an_end_is_ruled_on_its_own(
        self, tmp_path, monkeypatch, capsys
    ):
        patched = "# 4\n# five\n# six\n# two\n"
        self._dealt(
            tmp_path,
            monkeypatch,
            capsys,
            {
                "m.py@b1": self.MOVE,
                "m.py@b2": a_patch("m.py@b2", "four", "4", "# 4\n# five\n# six"),
            },
        )
        code, out = disposition(
            tmp_path, monkeypatch, capsys, [self.PLACEMENT], proof="proof0.json"
        )
        assert code == report.REREADS, out
        assert "composed m.py@b2: copy-chief (composition)" in out
        placed = _closed(tmp_path)
        assert place_on(placed, "m.py@b1")["text"] == self.REMAINDER
        assert place_on(placed, "m.py@b2")["text"].strip() == patched.strip()

    def test_a_lone_change_left_unruled_is_BROKEN_naming_the_chief(
        self, tmp_path, monkeypatch, capsys
    ):
        self._dealt(
            tmp_path,
            monkeypatch,
            capsys,
            {"m.py@b1": a_correct_setting("m.py@b1", "two", TWO)},
        )
        code, out = disposition(tmp_path, monkeypatch, capsys, [], proof="proof0.json")
        assert code == report.BROKEN, out
        assert "carried forward and not ruled on -- it was put to copy-chief" in out


#: The two paragraphs the add cases stand between: `m.py@b2` is the gap they
#: leave, which holds no prose, so the binder does not carry it and no seeded
#: copy has a slot there.
GAPPED = {"m.py@b1": "# one\n# two\n# three\n", "m.py@b3": "# four\n# five\n# six\n"}
EMPTY_PLACE = "m.py@b2"
ADDED = "# the gap wants a sentence\n"
#: The chief's own paragraph for that place.
RECAST_THERE = "# the chief's own sentence for the gap\n"

_CLEAN_ABOVE = {
    "address": "m.py@b1",
    "instruction": "clean",
    "reason": "reads true",
    "sources": [{"cite": "m.py:1"}],
}
_CLEAN_BELOW = {
    "address": "m.py@b3",
    "instruction": "clean",
    "reason": "reads true",
    "sources": [{"cite": "m.py:1"}],
}
THE_ADD = {
    "address": EMPTY_PLACE,
    "instruction": "add",
    "claim": {"missing": "why the gap is here", "anchor": "`v2`"},
    "reason": "the gap is explained nowhere",
    "sources": [{"cite": "m.py:1"}],
    "change": ADDED,
}


def _answer_every_slot(tmp_path, n: int, **fields) -> list[str]:
    """One answers file per role of batch `n`, every slot given `fields`."""
    batch = json.loads((tmp_path / f"batch{n}.json").read_text(encoding="utf-8"))
    out = []
    for role, slots in batch.items():
        path = tmp_path / f"answers{n}_{role}.json"
        path.write_text(
            json.dumps({role: [{**slot, **fields} for slot in slots]}),
            encoding="utf-8",
        )
        out.append(f"{role}={path}")
    return out


class TestTheChiefRecastsAnAdd:
    """The chief's recast at an add's empty place lands there as an `add`.

    Ported from `tests/test_turn.py::TestTheChiefRecastsAnAdd`,
    `decision-log.md Process: #157`: the recast at an empty place is an `add`
    whatever answer reached it first, so the chief's prose gets to the docket.
    A `correct` or a `patch` there would quote an empty paragraph and write
    nothing.

    block-context adds at the gap and everyone cleans the two real
    paragraphs, so the add is composed and put to function-context; that role
    answers with its own text, which contests the place; both then hold, and
    the chief recasts it.
    """

    @pytest.mark.parametrize(
        "answer",
        [
            pytest.param(
                {
                    "instruction": "correct",
                    "change": ADDED.replace("wants", "needs"),
                    "reason": "the fixture says needs",
                    "sources": [{"cite": "m.py:2", "verbatim": "# one"}],
                },
                id="a-correct-first",
            ),
            pytest.param(
                {
                    "instruction": "patch",
                    "change": ADDED.replace("wants", "needs"),
                    "reason": "the fixture says needs",
                    "sources": [{"cite": "m.py:2", "verbatim": "# one"}],
                },
                id="a-patch-first",
            ),
        ],
    )
    def test_the_recast_is_an_add_whatever_answer_comes_first(
        self, tmp_path, monkeypatch, capsys, answer
    ):
        code = deal(
            tmp_path,
            monkeypatch,
            capsys,
            texts=GAPPED,
            placed={
                "block-context": [_CLEAN_ABOVE, _CLEAN_BELOW, THE_ADD],
                "function-context": [_CLEAN_ABOVE, _CLEAN_BELOW],
            },
        )
        assert code == report.REREADS
        code, out = turn(
            tmp_path, monkeypatch, capsys, 1, *_answer_every_slot(tmp_path, 1, **answer)
        )
        assert code == report.ESCALATIONS, out
        code, out = turn(
            tmp_path,
            monkeypatch,
            capsys,
            2,
            *_answer_every_slot(tmp_path, 2, instruction="hold", reason="mine"),
        )
        assert code == report.ESCALATIONS, out
        code, out = disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [
                {
                    "address": EMPTY_PLACE,
                    "answer": "recast",
                    "reason": "neither wording carries it",
                    "prose": RECAST_THERE,
                }
            ],
            proof="proof2.json",
        )
        assert code == report.OK, out
        assert place_on(_closed(tmp_path), EMPTY_PLACE)["text"] == RECAST_THERE

    @pytest.mark.parametrize("prose", [RECAST_THERE, ""])
    def test_sourceless_recast_on_empty_place_without_cite_is_BROKEN(
        self, tmp_path, monkeypatch, capsys, prose
    ):
        deal(
            tmp_path,
            monkeypatch,
            capsys,
            texts=GAPPED,
            placed={
                "block-context": [_CLEAN_ABOVE, _CLEAN_BELOW, THE_ADD],
                "function-context": [_CLEAN_ABOVE, _CLEAN_BELOW],
            },
        )
        proof_path = tmp_path / "proof0.json"
        wire = json.loads(proof_path.read_text(encoding="utf-8"))
        for group in ("places", "role_places"):
            for place in wire[group]:
                if place["address"] == EMPTY_PLACE:
                    place["filed"] = []
                    place["answers"] = {}
                    place["state"] = "contested"
                    place["owed"] = []
        proof_path.write_text(json.dumps(wire), encoding="utf-8")
        code, out = disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [
                {
                    "address": EMPTY_PLACE,
                    "answer": "recast",
                    "reason": "no sources here",
                    "prose": prose,
                }
            ],
            proof="proof0.json",
        )
        assert code == report.BROKEN, out
        assert "recast needs --cite when this place has no contributing sources" in out


class TestRefusals:
    def test_an_unruled_place_is_BROKEN_naming_it_and_its_roles(
        self, tmp_path, monkeypatch, capsys
    ):
        held_open(tmp_path, monkeypatch, capsys)
        code, out = disposition(tmp_path, monkeypatch, capsys, [])
        assert code == report.BROKEN
        assert "copy-chief m.py@b1: carried forward and not ruled on" in out
        assert "block-context, function-context" in out
        assert not (tmp_path / "final.json").exists()

    def test_a_ruling_at_a_place_nothing_carries_forward_is_BROKEN(
        self, tmp_path, monkeypatch, capsys
    ):
        """A place the roles settled takes no `taken_in`: the chief rules it
        only with a recast (`decision-log.md Process: #310`)."""
        texts = {"m.py@b1": BASE, "m.py@b2": "# four\n# five\n# six\n"}
        settled = {
            "block-context": {"m.py@b2": a_clean("m.py@b2")},
            "function-context": {"m.py@b2": a_clean("m.py@b2")},
        }
        held_open(tmp_path, monkeypatch, capsys, settled, texts)
        code, out = disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [
                {
                    "address": "m.py@b1",
                    "answer": "taken_in",
                    "side": "block-context",
                    "reason": "r",
                },
                {
                    "address": "m.py@b2",
                    "answer": "taken_in",
                    "side": "block-context",
                    "reason": "and this one",
                },
            ],
        )
        assert code == report.BROKEN
        assert (
            "copy-chief m.py@b2: not carried forward -- a place the roles decided"
            " takes only a recast" in out
        )
        assert not (tmp_path / "final.json").exists()

    def test_a_recast_without_prose_is_BROKEN(self, tmp_path, monkeypatch, capsys):
        held_open(tmp_path, monkeypatch, capsys)
        with pytest.raises(SystemExit) as raised:
            disposition(
                tmp_path,
                monkeypatch,
                capsys,
                [{"address": "m.py@b1", "answer": "recast", "reason": "r"}],
            )
        assert raised.value.code == 2
        assert "recast requires --prose" in capsys.readouterr().err
        assert not (tmp_path / "final.json").exists()

    def test_a_recast_with_to_is_refused(self, tmp_path, monkeypatch, capsys):
        held_open(tmp_path, monkeypatch, capsys)
        with pytest.raises(SystemExit) as raised:
            disposition(
                tmp_path,
                monkeypatch,
                capsys,
                [
                    {
                        "address": "m.py@b1",
                        "to": "m.py@b2",
                        "answer": "recast",
                        "prose": "# x",
                        "reason": "r",
                    }
                ],
            )
        assert raised.value.code == 2
        assert "recast takes no --to" in capsys.readouterr().err

    def test_a_roles_answer_is_not_the_chiefs(self, tmp_path, monkeypatch, capsys):
        held_open(tmp_path, monkeypatch, capsys)
        with pytest.raises(SystemExit) as raised:
            disposition(
                tmp_path,
                monkeypatch,
                capsys,
                [{"address": "m.py@b1", "answer": "correct", "reason": "r"}],
            )
        assert raised.value.code == 2
        assert "invalid choice: 'correct'" in capsys.readouterr().err

    def test_a_recast_holding_a_lone_surrogate_is_refused_without_traceback(
        self, tmp_path, monkeypatch, capsys
    ):
        held_open(tmp_path, monkeypatch, capsys)
        code, out = disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [
                {
                    "address": "m.py@b1",
                    "answer": "recast",
                    "prose": "# caf\ud83d",
                    "reason": "r",
                }
            ],
        )
        assert code == report.BROKEN, out
        assert "`prose`" in out and "surrogate" in out
        assert "Traceback" not in out
        assert not (tmp_path / "final.json").exists()

    @pytest.mark.parametrize("field", ["address", "side", "prose", "reason"])
    def test_read_disposition_refuses_lone_surrogate_in_any_recast_field(self, field):
        from comment_review.desk.proof.disposition import read_disposition

        entry = {
            "address": "m.py@b1",
            "answer": "recast",
            "side": "copy-chief",
            "prose": "# ok",
            "reason": "r",
        }
        entry[field] = "x\ud83d"
        got, why = read_disposition("ruling 1", entry)
        assert got is None
        assert any(f"`{field}`" in one and "surrogate" in one for one in why), why

    @pytest.mark.parametrize("field", ["address", "side", "reason", "to"])
    def test_read_disposition_refuses_lone_surrogate_in_any_taken_in_field(self, field):
        from comment_review.desk.proof.disposition import read_disposition

        entry = {
            "address": "m.py@b1",
            "answer": "taken_in",
            "side": "block-context",
            "reason": "r",
            "to": "m.py@b2",
        }
        entry[field] = "x\ud83d"
        got, why = read_disposition("ruling 1", entry)
        assert got is None
        assert any(f"`{field}`" in one and "surrogate" in one for one in why), why

    def test_an_address_holding_a_lone_surrogate_exits_broken_without_traceback(
        self, tmp_path, monkeypatch, capsys
    ):
        from conftest import run_command

        from comment_review.commands import disposition as disposition_command

        # Windows CreateProcessW replaces lone surrogates in subprocess argv.
        held_open(tmp_path, monkeypatch, capsys)
        code, combined = run_command(
            monkeypatch,
            capsys,
            disposition_command,
            "--proof",
            str(tmp_path / "proof1.json"),
            "--address",
            "m.py@b1\ud83d",
            "--ruling",
            "recast",
            "--prose",
            "# ok",
            "--reason",
            "r",
            "--proof-out",
            str(tmp_path / "final.json"),
            with_stderr=True,
        )
        assert code == report.BROKEN, combined
        assert "m.py@b1\\ud83d" in combined, combined
        assert "`address`" in combined and "surrogate" in combined
        assert "Traceback" not in combined
        assert "UnicodeEncodeError" not in combined
        assert not (tmp_path / "final.json").exists()

    def test_report_printers_escape_lone_surrogates_on_utf8_streams(self, monkeypatch):
        import io
        import sys

        from comment_review.desk import report as events

        buf = io.BytesIO()
        stream = io.TextIOWrapper(buf, encoding="utf-8")
        monkeypatch.setattr(sys, "stdout", stream)
        monkeypatch.setattr(sys, "stderr", stream)
        report.print_report([events.Refused("copy-chief", "m.py@b1\ud83d", ("bad",))])
        assert report.refused(["caf\u00e9\ud83d"]) == report.UNREADABLE
        stream.flush()
        printed = buf.getvalue().decode("utf-8")
        assert "\\ud83d" in printed
        assert "caf\u00e9\\ud83d" in printed


class TestTheGateSeesIt:
    def test_cap_is_in_COMMANDS(self):
        from comment_review.__main__ import COMMANDS

        assert "disposition" in COMMANDS

    def test_TWO_is_the_side_a_taken_in_can_name(self, tmp_path, monkeypatch, capsys):
        """The other side too -- so the test above is not passing by taking
        the one text the fold happened to hold."""
        held_open(tmp_path, monkeypatch, capsys)
        code, out = disposition(
            tmp_path,
            monkeypatch,
            capsys,
            [
                {
                    "address": "m.py@b1",
                    "answer": "taken_in",
                    "side": "block-context",
                    "reason": "r",
                }
            ],
        )
        assert code == report.OK, out
        assert place_on(_closed(tmp_path), "m.py@b1")["text"] == TWO


def test_the_help_names_the_answer_the_parse_accepts():
    import comment_review.commands.disposition as disposition

    assert "taken-in" not in (disposition.__doc__ or "")


def test_recast_with_bare_path_at_cue_cite_completes_verbatim_and_succeeds(
    tmp_path, monkeypatch, capsys
):
    from conftest import run_command

    from comment_review.commands import disposition as disposition_command

    held_open(tmp_path, monkeypatch, capsys)
    proof_out = tmp_path / "final.json"
    code, out = run_command(
        monkeypatch,
        capsys,
        disposition_command,
        "--proof",
        str(tmp_path / "proof1.json"),
        "--proof-out",
        str(proof_out),
        "--out",
        str(tmp_path / "final_chief.json"),
        "--address",
        "m.py@b1",
        "--ruling",
        "recast",
        "--prose",
        RECAST,
        "--reason",
        "combining both readings",
        "--cite",
        "m.py@b1",
    )
    assert code == report.OK, out
    closed, why = load_proof(proof_out)
    assert closed is not None and not why
    ruling = place_on(closed, "m.py@b1")["disposition"]
    assert ruling["sources"] == [{"cite": "m.py@b1", "verbatim": BASE.rstrip("\n")}]


def test_recast_with_path_at_cue_cite_and_unadmitted_proof_exits_unreadable(
    tmp_path, monkeypatch, capsys
):
    from conftest import install_another_reader, run_command

    from comment_review.commands import disposition as disposition_command
    from comment_review.flows.on_the_page import proof_cue_lookup

    held_open(tmp_path, monkeypatch, capsys)
    proof_path = tmp_path / "proof1.json"
    install_another_reader(monkeypatch)

    bad_proof, why = load_proof(proof_path)
    assert bad_proof is not None and not why
    lookup, admit_why = proof_cue_lookup(bad_proof, tmp_path / "repo")
    assert lookup is None and any("reading context" in msg for msg in admit_why)

    proof_out = tmp_path / "final.json"
    code, out = run_command(
        monkeypatch,
        capsys,
        disposition_command,
        "--proof",
        str(proof_path),
        "--proof-out",
        str(proof_out),
        "--out",
        str(tmp_path / "final_chief.json"),
        "--address",
        "m.py@b1",
        "--ruling",
        "recast",
        "--prose",
        RECAST,
        "--reason",
        "combining both readings",
        "--cite",
        "m.py@b1",
        with_stderr=True,
    )
    assert code == report.UNREADABLE, out
    assert "reading context" in out
    assert not proof_out.exists()


def test_disposition_with_explicit_repo_from_other_cwd_refreshes_stage_proof(
    tmp_path, monkeypatch, capsys
):
    import shutil
    from pathlib import Path

    from conftest import run_command
    from helpers import _overlaid, a_real_binder_over, git_in

    from comment_review.commands import collate as collate_command
    from comment_review.commands import disposition as disposition_command
    from comment_review.flows.gather import gather
    from comment_review.flows.jacket import JACKET_FILE, load_jacket, put_topology
    from comment_review.flows.stage import open_stage
    from comment_review.flows.topology import compose

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"m.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / "m.py"])
    topology = compose(
        [("4c", [("block-context", 1), ("function-context", 1)])], initial.binder
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("m.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    monkeypatch.chdir(repo)
    lines, reasons = open_stage(jacket_file, "4c", Path("."))
    assert reasons == [] and lines
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    by_role = {
        "block-context": {
            "m.py@b1": a_correct_setting("m.py@b1", "two", "# one\n# UNO\n# three")
        },
        "function-context": {"m.py@b1": a_correct_setting("m.py@b1", "two", DOS)},
    }
    for stored in jacket.stages["4c"].dispatched:
        copy_path = run_dir / stored
        copy = json.loads(copy_path.read_text(encoding="utf-8"))
        _overlaid(copy, by_role[copy["role"]])
        copy_path.write_text(json.dumps(copy), encoding="utf-8")

    proof0 = run_dir / "proof0.json"
    code, out = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4c",
        "--proof-out",
        str(proof0),
        with_stderr=True,
    )
    assert code == report.ESCALATIONS, out
    proof_wire = json.loads(proof0.read_text(encoding="utf-8"))
    assert proof_wire["read_from"]["root"] == "."

    shutil.rmtree(run_dir / "proof_4c")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)

    code, out = run_command(
        monkeypatch,
        capsys,
        disposition_command,
        "--proof",
        str(proof0),
        "--proof-out",
        str(run_dir / "final.json"),
        "--address",
        "m.py@b1",
        "--ruling",
        "taken_in",
        "--side",
        "function-context",
        "--reason",
        "stands",
        "--repo",
        str(repo),
        with_stderr=True,
    )
    assert code == report.OK, out
    drafted = (run_dir / "proof_4c" / "pages" / "m.py").read_text(encoding="utf-8")
    assert DOS.rstrip("\n") in drafted
