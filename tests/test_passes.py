"""The marks pass: from the marks filed at a place to its state and text."""

from dataclasses import replace

import pytest
from helpers import a_typed_answer, a_typed_mark, a_typed_ruling

from comment_review.desk import report as events
from comment_review.desk.answers.table import ANSWERS
from comment_review.desk.evaluate.move import moves_in
from comment_review.desk.evaluate.passes import (
    _from_sides,
    answers_pass,
    composed_side,
    decide,
    dispositions_pass,
    marks_pass,
    owed_a_say,
    sides_of,
)
from comment_review.desk.marks.rules import derived_change
from comment_review.desk.proof.answer import AgreeAnswer, Question
from comment_review.desk.proof.disposition import ORIGINAL
from comment_review.desk.proof.mark import Instruction, Mark, Shape, Touch
from comment_review.desk.proof.move import Placement
from comment_review.desk.proof.place import Filed, Place
from comment_review.desk.proof.state import State
from comment_review.desk.work.fold import Fold

BASE = "# one\n# two\n# three\n"


def _mark(instruction, change="", raw_text=BASE, claim=None, address="m.py@b1"):
    return a_typed_mark(
        instruction,
        address=address,
        anchor="x = 1",
        raw_text=raw_text,
        claim=claim or {},
        reason="r",
        sources=(),
        change=change,
    )


def _place(*filed: Filed, base=BASE, address="m.py@b1") -> Place:
    return Place(address=address, anchor="x = 1", base=base, filed=list(filed))


def test_an_all_clean_place_stands_on_its_base():
    place = _place(
        Filed("a", _mark(Instruction.CLEAN), Touch.OWN),
        Filed("b", _mark(Instruction.CLEAN), Touch.OWN),
    )
    got = marks_pass(place)
    assert got.state is State.STANDS and got.text is None


def test_sides_holds_only_the_roles_that_propose():
    """A `clean` proposes no text, so its role has no side -- which is what
    keeps it from reading as a proposal of the base."""
    corr = _mark(
        Instruction.CORRECT,
        change="# one\n# 2\n# three\n",
        claim={"false": "two", "true": "2"},
    )
    place = _place(
        Filed("a", corr, Touch.OWN),
        Filed("b", _mark(Instruction.CLEAN), Touch.OWN),
    )
    assert sides_of(place) == ({"a": "# one\n# 2\n# three\n"}, ())


def test_a_move_sets_its_origins_remainder_and_its_destinations_text():
    move = _mark(
        Instruction.MOVE,
        change="# two\n",
        raw_text="# four\n# two\n# five\n",
        claim={"from": "m.py@b1", "to": "m.py@b5"},
    )
    origin = _place(Filed("a", move, Touch.ORIGIN))
    assert sides_of(origin) == ({"a": "# one\n# three\n"}, ())
    landing = _place(Filed("a", move, Touch.DESTINATION), base="# four\n# five\n")
    assert sides_of(landing) == ({"a": "# four\n# two\n# five\n"}, ())


class TestSeveralOfOneRolesMarksAtOnePlace:
    """`decision-log.md Process: #179`: a role's own marks at one place
    compose the way two roles' do. Before it the second overwrote the first in
    a sides map keyed by role, and a role's own correction vanished under its
    own move at exit 0."""

    def _a_correct(self) -> Mark:
        return _mark(
            Instruction.CORRECT,
            change="# one\n# 2\n# three\n",
            claim={"false": "two", "true": "2"},
        )

    def test_equal_filings_make_one_side_without_discarding_a_filing(self):
        first = self._a_correct()
        second = self._a_correct()
        place = _place(Filed("a", first, Touch.OWN), Filed("a", second, Touch.OWN))
        assert sides_of(place) == ({"a": "# one\n# 2\n# three\n"}, ())
        assert [one.mark for one in place.filed] == [first, second]

    def test_incompatible_arrivals_request_raw_text_on_each_original_move(self):
        first = self._a_move_landing("# five\n" + BASE)
        second = _mark(
            Instruction.MOVE,
            address="m.py@b7",
            change="# seven\n",
            raw_text="# seven\n" + BASE,
            claim={"from": "m.py@b7", "to": "m.py@b1"},
        )
        place = _place(
            Filed("a", first, Touch.DESTINATION),
            Filed("a", second, Touch.DESTINATION),
        )
        _sides, why = sides_of(place)
        assert len(why) == 1
        assert "as one mark" not in why[0]
        assert "each original mark" in why[0] and "raw_text" in why[0]
        assert "change" in why[0] and "from" in why[0] and "to" in why[0]
        assert [one.mark for one in place.filed] == [first, second]

    def _a_move_landing(self, reads: str) -> Mark:
        return _mark(
            Instruction.MOVE,
            address="m.py@b5",
            change="# five\n",
            raw_text=reads,
            claim={"from": "m.py@b5", "to": "m.py@b1"},
        )

    def _place_with(self, role: str, other: str, reads: str) -> Place:
        return _place(
            Filed(role, self._a_correct(), Touch.OWN),
            Filed(other, self._a_move_landing(reads), Touch.DESTINATION),
        )

    #: The move lands its text above the paragraph, so it edits no line the
    #: correct edits -- the correct replaces the second.
    ABOVE = "# five\n" + BASE
    #: And here it lands on the second line, keeping every word already there
    #: as its row demands -- after the word the correct changes, inside no
    #: edit of the correct's.
    ON_THE_SENTENCE = "# one\n# two five\n# three\n"

    def test_marks_on_different_sentences_compose_into_one_side(self):
        got = sides_of(self._place_with("a", "a", self.ABOVE))
        assert got == ({"a": "# five\n# one\n# 2\n# three\n"}, ())

    def test_the_composed_side_carries_the_place_as_one_side_would(self):
        got = marks_pass(self._place_with("a", "a", self.ABOVE))
        assert got.state is State.COMPOSED and got.owed == ()
        assert got.text == "# five\n# one\n# 2\n# three\n"

    def test_an_arrival_beside_the_corrected_word_composes(self):
        got = sides_of(self._place_with("a", "a", self.ON_THE_SENTENCE))
        assert got == ({"a": "# one\n# 2 five\n# three\n"}, ())

    def test_marks_on_the_same_words_are_refused_naming_both(self):
        patch = _mark(
            Instruction.PATCH,
            change="# one\n# II\n# three\n",
            claim={"from": "two", "to": "II"},
        )
        place = _place(
            Filed("a", self._a_correct(), Touch.OWN), Filed("a", patch, Touch.OWN)
        )
        got = marks_pass(place)
        assert got.state is State.REFUSED
        (why,) = got.reasons
        assert why.startswith("a: ")
        assert "its correct at m.py@b1" in why and "its patch at m.py@b1" in why
        assert "withdraw one" in why

    def test_two_roles_filing_one_mark_each_still_compose(self):
        got = marks_pass(self._place_with("a", "b", self.ABOVE))
        assert got.state is State.COMPOSED
        assert got.text == "# five\n# one\n# 2\n# three\n"
        assert sorted(got.sides) == ["a", "b"]

    def test_a_composed_side_contests_another_roles(self):
        """The composed text is one role's side and meets the others as any
        side does -- here on the sentence the other role also rewrote."""
        place = self._place_with("a", "a", self.ABOVE)
        place.filed.append(
            Filed(
                "b",
                _mark(
                    Instruction.CORRECT,
                    change="# one\n# TWO\n# three\n",
                    claim={"false": "two", "true": "TWO"},
                ),
                Touch.OWN,
            )
        )
        got = marks_pass(place)
        assert got.state is State.CONTESTED
        assert got.sides["a"] == "# five\n# one\n# 2\n# three\n"
        assert got.sides["b"] == "# one\n# TWO\n# three\n"

    def test_a_human_query_beside_a_proposal_refuses_the_place(self):
        place = self._place_with("a", "a", self.ABOVE)
        place.filed.append(
            Filed(
                "a",
                _mark(
                    Instruction.QUERY,
                    claim={
                        "shape": str(Shape.HUMAN_REVIEW_NECESSARY),
                        "attempted": "read it",
                        "settles": "human",
                    },
                ),
                Touch.OWN,
            )
        )
        got = marks_pass(place)
        assert got.state is State.REFUSED and got.text is None
        assert any("a: " in why and "human" in why for why in got.reasons)

    def test_two_adds_on_one_line_are_sent_back_to_be_restated_together(self):
        base = "# four\n# five\n"
        first = _mark(
            Instruction.ADD,
            change="# two\n",
            raw_text="# four\n# two\n# five\n",
            address="m.py@b5",
        )
        second = _mark(
            Instruction.ADD,
            change="# six\n",
            raw_text="# four\n# six\n# five\n",
            address="m.py@b5",
        )
        place = _place(
            Filed("a", first, Touch.OWN),
            Filed("a", second, Touch.OWN),
            base=base,
            address="m.py@b5",
        )
        _sides, why = sides_of(place)
        assert len(why) == 1
        assert "restate the paragraph with both" in why[0]
        assert "withdraw one" not in why[0]

    def test_two_moves_out_of_one_origin_on_one_line_still_say_withdraw_one(self):
        """At an origin each text is a remainder, not an arrival: there is no
        paragraph holding both to restate."""
        first = _mark(
            Instruction.MOVE,
            change="# two\n",
            raw_text="# four\n# two\n# five\n",
            claim={"from": "m.py@b1", "to": "m.py@b5"},
        )
        second = _mark(
            Instruction.MOVE,
            change="# one\n# two\n",
            raw_text="# seven\n# one\n# two\n",
            claim={"from": "m.py@b1", "to": "m.py@b7"},
        )
        place = _place(
            Filed("a", first, Touch.ORIGIN), Filed("a", second, Touch.ORIGIN)
        )
        _sides, why = sides_of(place)
        assert len(why) == 1 and "withdraw one" in why[0]

    def test_a_correct_and_a_patch_on_one_sentence_still_say_withdraw_one(self):
        corr = _mark(
            Instruction.CORRECT,
            change="# one\n# 2\n# three\n",
            claim={"false": "two", "true": "2"},
        )
        patch = _mark(
            Instruction.PATCH,
            change="# one\n# II\n# three\n",
            claim={"from": "two", "to": "II"},
        )
        _sides, why = sides_of(
            _place(Filed("a", corr, Touch.OWN), Filed("a", patch, Touch.OWN))
        )
        assert len(why) == 1 and "withdraw one" in why[0]

    def _a_clause_mark(self, instruction, claim, base):
        change, why = derived_change(instruction, claim, base, address="m.py@b1")
        assert why == [] and change is not None
        return _mark(instruction, change=change, raw_text=base, claim=claim)

    def _side(self, base, *marks):
        filed = [Filed("a", mark, Touch.OWN) for mark in marks]
        return sides_of(_place(*filed, base=base))

    def test_two_drops_of_different_sentences_on_one_line_compose(self):
        base = "# One stays. Two goes. Three goes too.\n"
        got = self._side(
            base,
            self._a_clause_mark(Instruction.DROP, {"drop": " Two goes."}, base),
            self._a_clause_mark(Instruction.DROP, {"drop": " Three goes too."}, base),
        )
        assert got == ({"a": "# One stays.\n"}, ())

    def test_a_drop_and_a_correct_on_adjacent_lines_compose(self):
        base = "# One stays here.\n# Two is wrong. Three goes.\n# Four stays.\n"
        got = self._side(
            base,
            self._a_clause_mark(
                Instruction.CORRECT, {"false": "One", "true": "1"}, base
            ),
            self._a_clause_mark(Instruction.DROP, {"drop": " Three goes."}, base),
        )
        assert got == (
            {"a": "# 1 stays here.\n# Two is wrong.\n# Four stays.\n"},
            (),
        )

    def test_two_clause_marks_quoting_overlapping_text_are_refused(self):
        base = "# One stays. Two goes.\n"
        _sides, why = self._side(
            base,
            self._a_clause_mark(Instruction.DROP, {"drop": " Two goes."}, base),
            self._a_clause_mark(
                Instruction.CORRECT, {"false": "Two", "true": "2"}, base
            ),
        )
        assert len(why) == 1 and "same words" in why[0]


def _a_correct(change="# one\n# 2\n# three\n", false="two", true="2"):
    return _mark(
        Instruction.CORRECT, change=change, claim={"false": false, "true": true}
    )


def _compatible_proposals():
    place = _place(
        Filed("a", _a_correct("# ONE\n# two\n# three\n", "one", "ONE"), Touch.OWN),
        Filed("b", _a_correct("# one\n# two\n# THREE\n", "three", "THREE"), Touch.OWN),
        Filed("c", _mark(Instruction.CLEAN), Touch.OWN),
    )
    place.readers = ("a", "b", "c")
    return place


def test_shared_edit_plus_extra_still_requires_acceptance_of_unseen_text():
    place = _compatible_proposals()
    place.filed[1] = Filed(
        "b", _a_correct("# ONE\n# two\n# THREE\n", "one", "ONE"), Touch.OWN
    )
    got = marks_pass(place)
    assert got.state is State.COMPOSED
    assert got.text == "# ONE\n# two\n# THREE\n"
    assert got.owed == ("a", "c")


@pytest.mark.parametrize("shape", (Shape.OUTSIDE_MY_ROLE, Shape.UNABLE_TO_DETERMINE))
def test_composition_deferral_removes_only_its_side_and_keeps_other_readers_owed(shape):
    place = marks_pass(_compatible_proposals())
    other_side = place.sides["b"]
    answer = _answer(
        "query", claim={"shape": str(shape)}, question=Question.COMPOSITION
    )
    place.answers[1] = {"a": answer}
    got = answers_pass(place, 1)
    assert got.sides == {"b": other_side}
    assert got.answers[1]["a"] is answer
    assert got.state is State.COMPOSED and got.owed == ("c",)


def test_future_deferral_cannot_change_an_earlier_fold():
    place = _compatible_proposals()
    place.answers[2] = {
        "a": _answer(
            "query",
            claim={"shape": str(Shape.OUTSIDE_MY_ROLE)},
            question=Question.COMPOSITION,
        )
    }
    got = decide({place.address: place}, turn=1)[place.address]
    assert set(got.sides) == {"a", "b"}
    assert got.owed == ("a", "b", "c")


class TestAChangeOnlyItsProposerReadGoesToTheChief:
    """`decision-log.md Process: #385`: no role but the proposer read the
    place, so the change is carried to the copy chief, owed to no role."""

    @pytest.mark.parametrize(
        "mark",
        (
            _mark(Instruction.DROP, change="# one\n# three\n", claim={"drop": "two"}),
            _mark(
                Instruction.PATCH,
                change="# one\n# 2\n# three\n",
                claim={"was": "two", "now": "2"},
            ),
        ),
        ids=("drop", "patch"),
    )
    def test_a_lone_change_is_composed_and_owed_to_no_role(self, mark):
        place = _place(Filed("a", mark, Touch.OWN))
        place.readers = ("a",)
        got = marks_pass(place)
        assert got.state is State.COMPOSED and got.text == mark.change
        assert got.question is Question.COMPOSITION and got.owed == ()
        assert got.sides == {"a": mark.change}

    def test_the_chiefs_original_returns_it_to_the_base(self):
        place = _place(Filed("a", _a_correct(), Touch.OWN))
        place.readers = ("a",)
        place.disposition = a_typed_ruling(
            address="m.py@b1", name="taken_in", side=ORIGINAL, prose="", reason="r"
        )
        got = decide({place.address: place})[place.address]
        assert got.state is State.STANDS and got.text is None

    def test_a_lone_proposal_of_the_base_changes_nothing_and_stands(self):
        place = _place(Filed("a", _a_correct(change=BASE), Touch.OWN))
        place.readers = ("a",)
        assert marks_pass(place).state is State.STANDS

    def test_a_change_a_second_role_read_is_not_the_chiefs(self):
        """The rule reads who read the place, not what stage it is."""
        place = _place(Filed("a", _a_correct(), Touch.OWN))
        place.readers = ("a", "b")
        got = marks_pass(place)
        assert got.state is State.COMPOSED and got.owed == ("b",)


class TestATextEveryReaderMustHaveSeen:
    """`decision-log.md Process: #180`, the one invariant: a place settles on a
    text only when every role that read it, a role that filed only a query
    excluded, has proposed that text or accepted it."""

    def _three_cleans(self) -> Place:
        place = _place(
            Filed("a", _a_correct(), Touch.OWN),
            Filed("b", _mark(Instruction.CLEAN), Touch.OWN),
            Filed("c", _mark(Instruction.CLEAN), Touch.OWN),
            Filed("d", _mark(Instruction.CLEAN), Touch.OWN),
        )
        place.readers = ("a", "b", "c", "d")
        return place

    def test_a_lone_correct_against_three_cleans_is_composed_and_asked_of_them(self):
        got = marks_pass(self._three_cleans())
        assert got.state is State.COMPOSED and got.text == "# one\n# 2\n# three\n"
        assert got.question is Question.COMPOSITION
        assert got.owed == ("b", "c", "d")

    def test_their_cleans_settle_it(self):
        place = marks_pass(self._three_cleans())
        place.answers[1] = {
            role: _answer("clean", question=Question.COMPOSITION) for role in "bcd"
        }
        got = answers_pass(place, 1)
        assert got.state is State.AGREED and got.text == "# one\n# 2\n# three\n"
        assert got.owed == ()

    def test_composition_acceptance_joins_escalation_but_deferral_does_not(self):
        place = marks_pass(self._three_cleans())
        assert set(place.sides) == {"a"}
        assert place.owed == ("b", "c", "d")
        accepted = place.text
        rewrite = "# one\n# dos\n# three\n"
        place.answers[1] = {
            "b": _answer("clean", question=Question.COMPOSITION),
            "c": _answer("correct", change=rewrite, question=Question.COMPOSITION),
            "d": _answer(
                "query",
                claim={"shape": str(Shape.OUTSIDE_MY_ROLE)},
                question=Question.COMPOSITION,
            ),
        }

        got = answers_pass(place, 1)

        assert got.state is State.CONTESTED
        assert got.question is Question.ESCALATION
        assert got.sides == {"a": accepted, "b": accepted, "c": rewrite}
        assert got.owed == ("a", "b", "c")

    def test_a_role_that_filed_only_a_query_is_not_waited_on(self):
        place = _place(
            Filed("a", _a_correct(), Touch.OWN),
            Filed(
                "b",
                _mark(Instruction.QUERY, claim={"shape": str(Shape.OUTSIDE_MY_ROLE)}),
                Touch.OWN,
            ),
        )
        place.readers = ("a", "b")
        got = marks_pass(place)
        assert got.state is State.COMPOSED and got.owed == ()

    def test_one_hold_and_a_withdrawal_go_to_the_roles_that_were_never_asked(self):
        """The role that withdrew has had its say and holds no position; the
        roles that were clean at the first fold have seen no text yet."""
        place = _place(
            Filed("a", _a_correct(), Touch.OWN),
            Filed("b", _a_correct("# one\n# II\n# three\n", true="II"), Touch.OWN),
            Filed("c", _mark(Instruction.CLEAN), Touch.OWN),
            Filed("d", _mark(Instruction.CLEAN), Touch.OWN),
        )
        place.readers = ("a", "b", "c", "d")
        contested = marks_pass(place)
        assert contested.state is State.CONTESTED and contested.owed == ("a", "b")
        place.answers[1] = {"a": _answer("hold"), "b": _answer("withdraw")}
        got = answers_pass(place, 1)
        assert got.state is State.COMPOSED and got.text == "# one\n# 2\n# three\n"
        assert got.owed == ("c", "d")

    def test_an_add_is_carried_to_the_roles_that_read_its_page(self):
        """What `Row.rereads` carried until `#180` -- the same case, decided by
        the one invariant: the roles that read the page have not seen the
        text, so the add is put to them."""
        add = _mark(
            Instruction.ADD,
            raw_text="# new paragraph\n",
            claim={"missing": "a paragraph", "anchor": "`x`"},
        )
        place = _place(Filed("a", add, Touch.OWN), base="")
        place.readers = ("a", "b")
        got = marks_pass(place)
        assert got.state is State.COMPOSED and got.text == "# new paragraph\n"
        assert got.question is Question.COMPOSITION and got.owed == ("b",)

    def test_a_deferring_query_beside_an_add_puts_it_to_the_chief(self):
        """`decision-log.md Process: #386`: the one other role abstains, so no
        role but the proposer read the add, and it goes to the chief."""
        add = _mark(
            Instruction.ADD,
            raw_text="# new paragraph\n",
            claim={"missing": "a paragraph", "anchor": "`x`"},
        )
        place = _place(
            Filed("a", add, Touch.OWN),
            Filed(
                "b",
                _mark(Instruction.QUERY, claim={"shape": str(Shape.OUTSIDE_MY_ROLE)}),
                Touch.OWN,
            ),
            base="",
        )
        place.readers = ("a", "b")
        got = marks_pass(place)
        assert got.state is State.COMPOSED and got.text == "# new paragraph\n"
        assert got.owed == ()


def test_two_proposals_of_one_text_agree():
    corr = _mark(
        Instruction.CORRECT,
        change="# one\n# 2\n# three\n",
        claim={"false": "two", "true": "2"},
    )
    patch = _mark(
        Instruction.PATCH,
        change="# one\n# 2\n# three\n",
        claim={"from": "two", "to": "2"},
    )
    got = marks_pass(_place(Filed("a", corr, Touch.OWN), Filed("b", patch, Touch.OWN)))
    assert got.state is State.AGREED and got.text == "# one\n# 2\n# three\n"


def test_two_proposals_on_one_sentence_contest():
    a = _mark(
        Instruction.CORRECT,
        change="# one\n# 2\n# three\n",
        claim={"false": "two", "true": "2"},
    )
    b = _mark(
        Instruction.CORRECT,
        change="# one\n# II\n# three\n",
        claim={"false": "two", "true": "II"},
    )
    got = marks_pass(_place(Filed("a", a, Touch.OWN), Filed("b", b, Touch.OWN)))
    assert got.state is State.CONTESTED and got.text is None
    assert got.sides == {"a": "# one\n# 2\n# three\n", "b": "# one\n# II\n# three\n"}


def test_two_proposals_on_different_sentences_compose():
    a = _mark(
        Instruction.CORRECT,
        change="# 1\n# two\n# three\n",
        claim={"false": "one", "true": "1"},
    )
    b = _mark(
        Instruction.CORRECT,
        change="# one\n# two\n# 3\n",
        claim={"false": "three", "true": "3"},
    )
    got = marks_pass(_place(Filed("a", a, Touch.OWN), Filed("b", b, Touch.OWN)))
    assert got.state is State.COMPOSED and got.text == "# 1\n# two\n# 3\n"


@pytest.mark.parametrize("state", [State.COMPOSED, State.STANDS])
def test_a_human_side_answer_refuses_direct_evaluation(state):
    place = _place()
    place.state = state
    place.text = "# proposed"
    place.sides = {"a": "# proposed"}
    place.answers[1] = {
        "a": a_typed_answer(
            address=place.address,
            anchor=place.anchor,
            question=Question.COMPOSITION,
            name="query",
            reason="Who owns this?",
            claim={
                "shape": "human-review-necessary",
                "attempted": "read",
                "settles": "author",
            },
        )
    }
    got = answers_pass(place, 1)
    assert got.state is State.REFUSED and got.text is None
    assert any("a: " in why and "Who owns this?" in why for why in got.reasons)


def test_a_human_answer_keeps_an_earlier_mark_refusal():
    place = _place()
    place.state = State.REFUSED
    place.reasons = ("b: the snippet is not in the origin's paragraph",)
    place.answers[1] = {
        "a": a_typed_answer(
            address=place.address,
            anchor=place.anchor,
            question=Question.COMPOSITION,
            name="query",
            reason="Who owns this?",
            claim={"shape": "human-review-necessary"},
        )
    }
    got = answers_pass(place, 1)
    assert got.state is State.REFUSED
    assert "b: the snippet is not in the origin's paragraph" in got.reasons
    assert any("a: " in why and "Who owns this?" in why for why in got.reasons)
    first = got.reasons
    assert answers_pass(place, 1).reasons == first


def test_a_human_review_query_refuses_the_place_whatever_else_is_there():
    q = _mark(Instruction.QUERY, claim={"shape": str(Shape.HUMAN_REVIEW_NECESSARY)})
    c = _mark(
        Instruction.CORRECT,
        change="# one\n# 2\n# three\n",
        claim={"false": "two", "true": "2"},
    )
    got = marks_pass(_place(Filed("a", q, Touch.OWN), Filed("b", c, Touch.OWN)))
    assert got.state is State.REFUSED and got.text is None
    assert any("a: " in why and "human" in why for why in got.reasons)


def test_a_mark_its_row_cannot_read_refuses_the_place_and_names_the_role():
    move = _mark(
        Instruction.MOVE, change="# six\n", claim={"from": "m.py@b1", "to": "m.py@b5"}
    )
    got = marks_pass(_place(Filed("a", move, Touch.ORIGIN)))
    assert got.state is State.REFUSED
    assert got.reasons == (
        "a: the snippet is not in the origin's paragraph: '# six\\n'",
    )


def _contested() -> Place:
    a = _mark(
        Instruction.CORRECT,
        change="# one\n# 2\n# three\n",
        claim={"false": "two", "true": "2"},
    )
    b = _mark(
        Instruction.CORRECT,
        change="# one\n# II\n# three\n",
        claim={"false": "two", "true": "II"},
    )
    return marks_pass(_place(Filed("a", a, Touch.OWN), Filed("b", b, Touch.OWN)))


def _answer(name, change="", claim=None, question=Question.ESCALATION):
    return a_typed_answer(
        address="m.py@b1",
        anchor="x = 1",
        question=question,
        name=name,
        reason="r",
        change=change,
        claim=claim or {},
    )


def test_side_reducer_refuses_a_placement_row_injected_at_a_side_key(monkeypatch):
    key = (Question.ESCALATION, "hold")
    monkeypatch.setitem(ANSWERS, key, ANSWERS[(Question.PLACEMENT, "agree")])
    place = _contested()
    place.answers[1] = {"a": _answer("hold")}
    got = answers_pass(place, 1)
    assert got.state is State.REFUSED and "side row" in got.reasons[0]


def test_side_reducer_refuses_an_unknown_effect(monkeypatch):
    key = (Question.ESCALATION, "hold")
    monkeypatch.setitem(
        ANSWERS, key, replace(ANSWERS[key], effect=lambda answer: object())
    )
    place = _contested()
    place.answers[1] = {"a": _answer("hold")}
    got = answers_pass(place, 1)
    assert got.state is State.REFUSED and "side effect" in got.reasons[0]


def test_side_reducer_refuses_replacement_without_a_rewrite(monkeypatch):
    monkeypatch.setitem(
        ANSWERS,
        (Question.ESCALATION, "hold"),
        ANSWERS[(Question.ESCALATION, "correct")],
    )
    place = _contested()
    place.answers[1] = {"a": _answer("hold")}
    got = answers_pass(place, 1)
    assert (
        got.state is State.REFUSED
        and "replacement requires a rewrite" in got.reasons[0]
    )


@pytest.mark.parametrize(
    "question,name,state,owed",
    (
        (Question.ESCALATION, "hold", State.CONTESTED, ("a", "b")),
        (Question.ESCALATION, "withdraw", State.COMPOSED, ()),
        (Question.ESCALATION, "correct", State.AGREED, ()),
        (Question.ESCALATION, "patch", State.AGREED, ()),
        (Question.COMPOSITION, "clean", State.COMPOSED, ("b", "c")),
        (Question.COMPOSITION, "withdraw", State.COMPOSED, ("c",)),
        (Question.COMPOSITION, "query", State.COMPOSED, ("c",)),
        (Question.COMPOSITION, "correct", State.COMPOSED, ("c",)),
        (Question.COMPOSITION, "patch", State.COMPOSED, ("c",)),
    ),
)
def test_every_side_answer_row_changes_the_place_as_its_contract_requires(
    question, name, state, owed
):
    place = (
        _contested()
        if question is Question.ESCALATION
        else marks_pass(_compatible_proposals())
    )
    original_a, other_side, composed = place.sides["a"], place.sides["b"], place.text
    place.answers[1] = {
        "a": _answer(
            name,
            change=other_side,
            claim={"shape": str(Shape.OUTSIDE_MY_ROLE)},
            question=question,
        )
    }
    got = answers_pass(place, 1)
    expected_a = {
        "hold": original_a,
        "clean": composed,
        "correct": other_side,
        "patch": other_side,
    }.get(name)
    expected_sides = {"b": other_side}
    if expected_a is not None:
        expected_sides["a"] = expected_a
    assert got.sides == expected_sides
    assert got.state is state and got.owed == owed


def test_two_role_hold_and_withdraw_routes_sole_survivor_to_copy_chief():
    place = _contested()
    a_text = place.sides["a"]
    place.answers[1] = {"a": _answer("hold"), "b": _answer("withdraw")}
    got = answers_pass(place, 1)
    assert got.state is State.COMPOSED
    assert got.question is Question.COMPOSITION
    assert got.owed == ()
    assert got.text == a_text
    assert got.sides == {"a": a_text}


def test_two_holds_keep_the_place_contested():
    place = _contested()
    place.answers[1] = {"a": _answer("hold"), "b": _answer("hold")}
    assert answers_pass(place, 1).state is State.CONTESTED


def test_both_replacing_with_one_text_agree():
    place = _contested()
    place.answers[1] = {
        "a": _answer("correct", "# one\n# 2\n# three\n"),
        "b": _answer("patch", "# one\n# 2\n# three\n"),
    }
    got = answers_pass(place, 1)
    assert got.state is State.AGREED and got.text == "# one\n# 2\n# three\n"


def test_an_unanswered_role_leaves_its_side_and_the_place_open():
    place = _contested()
    place.answers[1] = {"a": _answer("hold")}
    got = answers_pass(place, 1)
    assert got.state is State.CONTESTED
    assert "b" in got.sides


def _agree(side: str) -> AgreeAnswer:
    return AgreeAnswer(
        address="m.py@b1",
        anchor="x = 1",
        question=Question.ESCALATION,
        reason="adopts side",
        sources=(),
        side=side,
    )


def test_escalation_agree_adopts_named_side_and_settles_agreed():
    place = _contested()
    b_text = place.sides["b"]
    adoption = _agree("b")
    place.answers[1] = {"a": adoption, "b": _answer("hold")}
    got = answers_pass(place, 1)
    assert got.state is State.AGREED
    assert got.text == b_text
    assert got.sides == {"a": b_text, "b": b_text}
    assert got.answers[1]["a"] == adoption


def test_hold_and_agree_beside_clean_bystanders_closes_agreed():
    place = _place(
        Filed("a", _a_correct(), Touch.OWN),
        Filed("b", _a_correct("# one\n# II\n# three\n", true="II"), Touch.OWN),
        Filed("c", _mark(Instruction.CLEAN), Touch.OWN),
        Filed("d", _mark(Instruction.CLEAN), Touch.OWN),
    )
    place.readers = ("a", "b", "c", "d")
    contested = marks_pass(place)
    b_text = contested.sides["b"]
    contested.answers[1] = {"a": _agree("b"), "b": _answer("hold")}
    got = answers_pass(contested, 1)
    assert got.state is State.AGREED
    assert got.text == b_text
    assert got.sides == {"a": b_text, "b": b_text}
    assert got.owed == ()


def test_escalation_wrap_equivalent_rewrites_beside_clean_bystander_close_agreed():
    base = "# Keep the retry queue ordered across worker restarts and failures.\n"
    a_mark = _a_correct(
        "# Keep the retry queue ordered across worker restarts and errors.\n",
        false="failures",
        true="errors",
    )
    b_mark = _a_correct(
        "# Keep the retry queue ordered across worker restarts and timeouts.\n",
        false="failures",
        true="timeouts",
    )
    place = _place(
        Filed("a", a_mark, Touch.OWN),
        Filed("b", b_mark, Touch.OWN),
        Filed("c", _mark(Instruction.CLEAN), Touch.OWN),
        base=base,
    )
    place.readers = ("a", "b", "c")
    contested = marks_pass(place)
    assert contested.state is State.CONTESTED
    one_line = "# Hold the retry queue ordered across worker restarts and timeouts.\n"
    wrapped = "# Hold the retry queue ordered across\n# worker restarts and timeouts.\n"
    contested.answers[1] = {
        "a": _answer("correct", one_line),
        "b": _answer("patch", wrapped),
    }
    got = answers_pass(contested, 1, wrap_width=72)
    assert got.state is State.AGREED
    assert got.owed == ()


@pytest.mark.parametrize("order", [("a", "b"), ("b", "a")])
def test_escalation_agree_and_named_withdraw_routes_to_copy_chief_without_bystanders(
    order,
):
    place = _contested()
    b_text = place.sides["b"]
    pair = {"a": _agree("b"), "b": _answer("withdraw")}
    place.answers[1] = {role: pair[role] for role in order}
    got = answers_pass(place, 1)
    assert got.state is State.COMPOSED
    assert got.question is Question.COMPOSITION
    assert got.owed == ()
    assert got.text == b_text
    assert got.sides == {"a": b_text}


def test_escalation_agree_and_named_withdraw_asks_clean_bystander():
    place = _place(
        Filed("a", _a_correct(), Touch.OWN),
        Filed("b", _a_correct("# one\n# II\n# three\n", true="II"), Touch.OWN),
        Filed("c", _mark(Instruction.CLEAN), Touch.OWN),
    )
    place.readers = ("a", "b", "c")
    contested = marks_pass(place)
    b_text = contested.sides["b"]
    contested.answers[1] = {"a": _agree("b"), "b": _answer("withdraw")}
    got = answers_pass(contested, 1)
    assert got.state is State.COMPOSED
    assert got.question is Question.COMPOSITION
    assert got.text == b_text
    assert got.sides == {"a": b_text}
    assert got.owed == ("c",)


def test_turn_deferral_excludes_role_from_second_party_approval():
    place = _place(
        Filed("a", _a_correct(), Touch.OWN),
        Filed("b", _mark(Instruction.CLEAN), Touch.OWN),
    )
    place.readers = ("a", "b")
    composed = marks_pass(place)
    composed.answers[1] = {
        "b": _answer(
            "query",
            claim={"shape": str(Shape.OUTSIDE_MY_ROLE)},
            question=Question.COMPOSITION,
        )
    }
    got = answers_pass(composed, 1)
    assert got.state is State.COMPOSED
    assert got.question is Question.COMPOSITION
    assert got.owed == ()
    assert got.text == "# one\n# 2\n# three\n"


def test_turn_withdrawal_excludes_role_from_second_party_approval():
    place = _place(
        Filed("a", _a_correct(), Touch.OWN),
        Filed("b", _a_correct("# one\n# II\n# three\n", true="II"), Touch.OWN),
    )
    place.readers = ("a", "b")
    contested = marks_pass(place)
    contested.answers[1] = {"a": _answer("hold"), "b": _answer("withdraw")}
    got = answers_pass(contested, 1)
    assert got.state is State.COMPOSED
    assert got.question is Question.COMPOSITION
    assert got.owed == ()
    assert got.text == "# one\n# 2\n# three\n"


def test_composition_bystander_withdraw_is_refused():
    place = _place(
        Filed("a", _a_correct(), Touch.OWN),
        Filed("b", _mark(Instruction.CLEAN), Touch.OWN),
    )
    place.readers = ("a", "b")
    composed = marks_pass(place)
    composed.answers[1] = {"b": _answer("withdraw", question=Question.COMPOSITION)}
    got = answers_pass(composed, 1)
    assert got.state is State.REFUSED
    assert got.reasons == ("b: only a role holding a side here can withdraw it",)


@pytest.mark.parametrize("drop_kind", ("withdraw", "defer"))
@pytest.mark.parametrize("order", [("a", "b", "c"), ("b", "c", "a")])
def test_composition_proposer_drop_invalidates_precomposed_text_and_reasks_bystander(
    drop_kind, order
):
    place = marks_pass(_compatible_proposals())
    b_text = place.sides["b"]
    drop_answer = (
        _answer("withdraw", question=Question.COMPOSITION)
        if drop_kind == "withdraw"
        else _answer(
            "query",
            claim={"shape": str(Shape.OUTSIDE_MY_ROLE)},
            question=Question.COMPOSITION,
        )
    )
    answers = {
        "a": drop_answer,
        "b": _answer("clean", question=Question.COMPOSITION),
        "c": _answer("clean", question=Question.COMPOSITION),
    }
    place.answers[1] = {role: answers[role] for role in order}
    got = answers_pass(place, 1)
    assert got.state is State.COMPOSED
    assert got.text == b_text
    assert got.sides == {"b": b_text}
    assert got.owed == ("c",)


def test_composition_all_proposers_withdraw_stands_on_base():
    place = marks_pass(_compatible_proposals())
    place.answers[1] = {
        "a": _answer("withdraw", question=Question.COMPOSITION),
        "b": _answer("withdraw", question=Question.COMPOSITION),
        "c": _answer("clean", question=Question.COMPOSITION),
    }
    got = answers_pass(place, 1)
    assert got.state is State.STANDS
    assert got.text is None
    assert got.sides == {}
    assert got.owed == ()


def test_composition_drop_with_unchanged_recomposed_text_keeps_bystander_clean():
    a_mark = _a_correct("# one\n# 2\n# three\n", false="two", true="2")
    b_mark = _a_correct("# one\n# 2\n# three\n", false="two", true="2")
    place = _place(
        Filed("a", a_mark, Touch.OWN),
        Filed("b", b_mark, Touch.OWN),
        Filed("c", _mark(Instruction.CLEAN), Touch.OWN),
    )
    place.readers = ("a", "b", "c")
    composed = marks_pass(place)
    composed.answers[1] = {
        "a": _answer("withdraw", question=Question.COMPOSITION),
        "b": _answer("clean", question=Question.COMPOSITION),
        "c": _answer("clean", question=Question.COMPOSITION),
    }
    got = answers_pass(composed, 1)
    assert got.state is State.AGREED
    assert got.text == "# one\n# 2\n# three\n"
    assert got.sides == {"b": "# one\n# 2\n# three\n", "c": "# one\n# 2\n# three\n"}
    assert got.owed == ()


def test_multiturn_composition_withdrawal_strips_prior_bystander_clean():
    a_mark = _a_correct("# 1\n# two\n# three\n", false="one", true="1")
    place = _place(
        Filed("a", a_mark, Touch.OWN),
        Filed("b", _mark(Instruction.CLEAN), Touch.OWN),
        Filed("c", _mark(Instruction.CLEAN), Touch.OWN),
    )
    place.readers = ("a", "b", "c")
    turn0 = marks_pass(place)
    assert turn0.state is State.COMPOSED and turn0.owed == ("b", "c")

    turn0.answers[1] = {
        "b": _answer("clean", question=Question.COMPOSITION),
        "c": _answer("patch", "# one\n# two\n# 3\n", question=Question.COMPOSITION),
    }
    turn1 = answers_pass(turn0, 1)
    assert turn1.state is State.COMPOSED
    assert turn1.text == "# 1\n# two\n# 3\n"
    assert "b" in turn1.sides

    turn1.answers[2] = {
        "a": _answer("withdraw", question=Question.COMPOSITION),
        "b": _answer("clean", question=Question.COMPOSITION),
        "c": _answer("clean", question=Question.COMPOSITION),
    }
    turn2 = answers_pass(turn1, 2)
    assert turn2.state is State.COMPOSED
    assert turn2.text == "# one\n# two\n# 3\n"
    assert turn2.sides == {"c": "# one\n# two\n# 3\n"}
    assert turn2.owed == ("b",)

    turn1_copy = marks_pass(
        _place(
            Filed("a", a_mark, Touch.OWN),
            Filed("b", _mark(Instruction.CLEAN), Touch.OWN),
            Filed("c", _mark(Instruction.CLEAN), Touch.OWN),
        )
    )
    turn1_copy.readers = ("a", "b", "c")
    turn1_copy = marks_pass(turn1_copy)
    turn1_copy.answers[1] = dict(turn0.answers[1])
    turn1_copy = answers_pass(turn1_copy, 1)
    turn1_copy.answers[2] = {"b": _answer("withdraw", question=Question.COMPOSITION)}
    refused = answers_pass(turn1_copy, 2)
    assert refused.state is State.REFUSED
    assert refused.reasons == ("b: only a role holding a side here can withdraw it",)


def test_invalidated_bystander_stays_owed_across_later_empty_turn():
    place = marks_pass(_compatible_proposals())
    b_text = place.sides["b"]
    place.answers[1] = {
        "a": _answer("withdraw", question=Question.COMPOSITION),
        "b": _answer("clean", question=Question.COMPOSITION),
        "c": _answer("clean", question=Question.COMPOSITION),
    }
    turn1 = answers_pass(place, 1)
    assert turn1.state is State.COMPOSED
    assert turn1.text == b_text
    assert turn1.owed == ("c",)

    turn1.answers[2] = {}
    turn2 = answers_pass(turn1, 2)
    assert turn2.state is State.COMPOSED
    assert turn2.text == b_text
    assert turn2.owed == ("c",)


def test_crossed_mutual_agree_stays_contested():
    place = _contested()
    a_text, b_text = place.sides["a"], place.sides["b"]
    place.answers[1] = {"a": _agree("b"), "b": _agree("a")}
    got = answers_pass(place, 1)
    assert got.state is State.CONTESTED
    assert got.question is Question.ESCALATION
    assert got.sides == {"a": b_text, "b": a_text}
    assert got.owed == ("a", "b")


def test_escalation_agree_naming_unknown_side_refuses():
    place = _contested()
    place.answers[1] = {"a": _agree("missing")}
    got = answers_pass(place, 1)
    assert got.state is State.REFUSED
    assert got.reasons == ("a: 'missing' proposed no side here",)


def test_escalation_agree_adopts_prior_side_not_simultaneous_rewrite():
    place = _contested()
    b_text = place.sides["b"]
    rewritten = "# one\n# DOS\n# three\n"
    place.answers[1] = {"a": _agree("b"), "b": _answer("correct", rewritten)}
    got = answers_pass(place, 1)
    assert got.state is State.CONTESTED
    assert got.sides == {"a": b_text, "b": rewritten}


def test_side_reducer_refuses_adopt_without_agree_answer_or_side(monkeypatch):
    monkeypatch.setitem(
        ANSWERS,
        (Question.ESCALATION, "hold"),
        ANSWERS[(Question.ESCALATION, "agree")],
    )
    place = _contested()
    place.answers[1] = {"a": _answer("hold")}
    got = answers_pass(place, 1)
    assert got.state is State.REFUSED
    assert "adoption requires a side to adopt" in got.reasons[0]


@pytest.mark.parametrize("side", ["a", "b", ORIGINAL])
def test_mutual_withdrawal_carries_changed_place_to_copy_chief(side):
    place = _contested()
    prior = dict(place.sides)
    place.answers[1] = {"a": _answer("withdraw"), "b": _answer("withdraw")}
    got = answers_pass(place, 1)
    assert got.state is State.CONTESTED
    assert got.question is Question.ESCALATION
    assert got.owed == ()
    assert got.sides == prior
    # Later turns with no answers for this place keep it routed to copy-chief.
    replayed = decide({place.address: place}, turn=2)[place.address]
    assert replayed.state is State.CONTESTED
    assert replayed.question is Question.ESCALATION
    assert replayed.owed == ()
    assert replayed.sides == prior
    replayed.disposition = a_typed_ruling(
        address="m.py@b1", name="taken_in", side=side, prose="", reason="chief picks"
    )
    closed = dispositions_pass(replayed)
    assert closed.state is State.STANDS
    expected = None if side == ORIGINAL else prior[side]
    assert closed.text == expected


def test_answers_pass_leaves_a_place_that_is_not_carried_forward_alone():
    stands = marks_pass(
        _place(
            Filed("a", _mark(Instruction.CLEAN), Touch.OWN),
            Filed("b", _mark(Instruction.CLEAN), Touch.OWN),
        )
    )
    state, text, reasons = stands.state, stands.text, stands.reasons
    got = answers_pass(stands, 1)
    assert (got.state, got.text, got.reasons) == (state, text, reasons)

    move = _mark(
        Instruction.MOVE, change="# six\n", claim={"from": "m.py@b1", "to": "m.py@b5"}
    )
    refused = marks_pass(_place(Filed("a", move, Touch.ORIGIN)))
    state, text, reasons = refused.state, refused.text, refused.reasons
    got = answers_pass(refused, 1)
    assert (got.state, got.text, got.reasons) == (state, text, reasons)


def test_answers_pass_refuses_an_answer_its_question_does_not_take():
    """A name no answer has cannot be built as one; an answer built for a
    question its type does not take reaches the table as no row."""
    place = _contested()
    place.answers[1] = {"a": _answer("clean")}
    got = answers_pass(place, 1)
    assert got.state is State.REFUSED
    assert got.reasons == ("a: clean is not an answer to escalation",)


def test_a_taken_in_on_the_original_side_stands_on_the_base():
    place = _contested()
    place.disposition = a_typed_ruling(
        address="m.py@b1", name="taken_in", side=ORIGINAL, prose="", reason="r"
    )
    got = dispositions_pass(place)
    assert got.state is State.STANDS and got.text is None
    assert got.base == BASE


def test_a_taken_in_closes_a_contested_place_on_one_side():
    place = _contested()
    place.disposition = a_typed_ruling(
        address="m.py@b1", name="taken_in", side="b", prose="", reason="r"
    )
    got = dispositions_pass(place)
    assert got.state is State.STANDS and got.text == "# one\n# II\n# three\n"


def test_a_recast_closes_it_on_the_chiefs_prose():
    place = _contested()
    place.disposition = a_typed_ruling(
        address="m.py@b1",
        name="recast",
        side="copy-chief",
        prose="# mine\n",
        reason="r",
    )
    got = dispositions_pass(place)
    assert got.state is State.STANDS and got.text == "# mine\n"


def test_a_disposition_cannot_override_a_human_query_refusal():
    q = _mark(Instruction.QUERY, claim={"shape": str(Shape.HUMAN_REVIEW_NECESSARY)})
    place = marks_pass(_place(Filed("a", q, Touch.OWN)))
    place.disposition = a_typed_ruling(
        address="m.py@b1",
        name="recast",
        side="copy-chief",
        prose="# mine\n",
        reason="r",
    )
    got = dispositions_pass(place)
    assert got.state is State.REFUSED and got.text is None


def test_a_taken_in_naming_the_chief_is_refused_by_name():
    place = _contested()
    place.disposition = a_typed_ruling(
        address="m.py@b1", name="taken_in", side="copy-chief", prose="", reason="r"
    )
    got = dispositions_pass(place)
    assert got.state is State.REFUSED
    assert "the chief's own prose is a recast" in got.reasons[0]


def test_decide_runs_the_passes_in_order():
    place = _contested()
    place.answers[1] = {"a": _answer("hold"), "b": _answer("hold")}
    place.disposition = a_typed_ruling(
        address="m.py@b1", name="taken_in", side="a", prose="", reason="r"
    )
    got = decide({"m.py@b1": place}, turn=1)["m.py@b1"]
    assert got.state is State.STANDS and got.text == "# one\n# 2\n# three\n"


class TestAMoveIsDecidedBeforeItsEnds:
    """`decision-log.md Process: #195`: the placement is decided once for the
    pair, and the ends are decided as ordinary places after it."""

    MOVED = "# two\n"
    LANDING = "# four\n# five\n"
    LANDED = "# four\n# two\n# five\n"
    REMAINDER = "# one\n# three\n"

    KEY = "m.py@b1 -> m.py@b5"

    def _places(self, readers=("a", "b"), change=None, landed=None, extra=()):
        """The move, with `extra` filed beside it at the destination."""
        move = _mark(
            Instruction.MOVE,
            change=change or self.MOVED,
            raw_text=landed or self.LANDED,
            claim={"from": "m.py@b1", "to": "m.py@b5"},
        )
        origin = _place(Filed("a", move, Touch.ORIGIN))
        destination = _place(
            Filed("a", move, Touch.DESTINATION),
            *extra,
            base=self.LANDING,
            address="m.py@b5",
        )
        destination.anchor = "y = 5"
        origin.readers = destination.readers = readers
        places = {"m.py@b1": origin, "m.py@b5": destination}
        return places, moves_in(places)

    def _placement(self, name, claim=None):
        return _answer(name, claim=claim, question=Question.PLACEMENT)

    def _chief_takes(self, places, moves, side):
        """The chief's placement ruling on the lone move, folded."""
        decide(places, moves)
        moves[self.KEY].disposition = a_typed_ruling(
            address="m.py@b1",
            to="m.py@b5",
            name="taken_in",
            side=side,
            prose="",
            reason="r",
        )
        moves = moves_in(places, moves)
        decide(places, moves)
        return moves

    def test_a_move_only_its_mover_read_is_open_and_put_to_the_chief(self):
        """`Process: #385`: no role but the mover read either page, so the
        placement is open, owed to no role, and both ends wait on it."""
        places, moves = self._places(readers=("a",))
        decide(places, moves)
        move = moves[self.KEY]
        assert (move.placement, move.owed) == (Placement.OPEN, ())
        for end in places.values():
            assert (end.state, end.text, end.owed) == (State.TO_COME, None, ())

    def test_the_chiefs_original_withdraws_a_lone_move_and_both_ends_keep_the_base(
        self,
    ):
        places, moves = self._places(readers=("a",))
        moves = self._chief_takes(places, moves, ORIGINAL)
        assert moves[self.KEY].placement is Placement.WITHDRAWN
        for end in places.values():
            assert end.filed == []
            assert (end.state, end.text) == (State.STANDS, None)

    def test_taking_a_lone_move_in_decides_both_ends_it_sets(self):
        """`Process: #388`: the placement ruling is the chief's say at each
        end whose text is exactly what the move sets there, and the move
        stays filed at both (`Process: #205`)."""
        places, moves = self._places(readers=("a",))
        moves = self._chief_takes(places, moves, "a")
        assert moves[self.KEY].placement is Placement.AGREED
        origin, destination = places["m.py@b1"], places["m.py@b5"]
        assert [(one.mark.instruction, one.touch) for one in origin.filed] == [
            (Instruction.MOVE, Touch.ORIGIN)
        ]
        assert [(one.mark.instruction, one.touch) for one in destination.filed] == [
            (Instruction.MOVE, Touch.DESTINATION)
        ]
        assert (origin.state, origin.text, origin.owed) == (
            State.STANDS,
            self.REMAINDER,
            (),
        )
        assert (destination.state, destination.text) == (State.STANDS, self.LANDED)

    def test_taking_in_a_move_the_others_deferred_on_decides_both_ends(self):
        """`Process: #385`, `#388`: `b` read the page and deferred at the
        origin and filed nothing at the destination, so the move is its
        mover's alone. The placement ruling is the second party at the
        destination too, which `b` never saw and is not owed."""
        defer = _mark(Instruction.QUERY, claim={"shape": str(Shape.OUTSIDE_MY_ROLE)})
        places, moves = self._places()
        places["m.py@b1"].filed.append(Filed("b", defer, Touch.OWN))
        moves = self._chief_takes(places, moves, "a")
        assert moves[self.KEY].placement is Placement.AGREED
        origin, destination = places["m.py@b1"], places["m.py@b5"]
        assert (origin.state, origin.text) == (State.STANDS, self.REMAINDER)
        assert (destination.state, destination.text, destination.owed) == (
            State.STANDS,
            self.LANDED,
            (),
        )

    def test_an_end_the_placement_ruling_decided_takes_no_ruling_of_its_own(self):
        """`Process: #283`: a move is not split by a ruling at one end."""
        places, moves = self._places(readers=("a",))
        moves = self._chief_takes(places, moves, "a")
        places["m.py@b1"].disposition = a_typed_ruling(
            address="m.py@b1", name="taken_in", side=ORIGINAL, prose="", reason="r"
        )
        decide(places, moves_in(places, moves))
        assert places["m.py@b1"].state is State.REFUSED

    def test_a_patch_the_mover_added_at_an_end_still_goes_to_the_chief(self):
        patch = _mark(
            Instruction.PATCH,
            change="# 4\n# five\n",
            raw_text=self.LANDING,
            claim={"from": "four", "to": "4"},
            address="m.py@b5",
        )
        places, moves = self._places(
            readers=("a",),
            landed="# four\n# five\n# two\n",
            extra=(Filed("a", patch, Touch.OWN),),
        )
        moves = self._chief_takes(places, moves, "a")
        origin, destination = places["m.py@b1"], places["m.py@b5"]
        assert (origin.state, origin.text) == (State.STANDS, self.REMAINDER)
        assert (destination.state, destination.text, destination.owed) == (
            State.COMPOSED,
            "# 4\n# five\n# two\n",
            (),
        )

    def test_an_open_moves_ends_are_to_come_and_ask_nothing(self):
        """`Process: #200`: an end's words wait on its move's placement."""
        places, moves = self._places()
        decide(places, moves)
        assert moves["m.py@b1 -> m.py@b5"].placement is Placement.OPEN
        for end in places.values():
            assert (end.state, end.text, end.owed) == (State.TO_COME, None, ())

    def test_agree_then_clean_settle_it(self):
        """The placement is agreed in one turn; each end's text is then put
        to the reader that has not seen it, and its `clean` settles."""
        places, moves = self._places()
        decide(places, moves)
        moves["m.py@b1 -> m.py@b5"].answers[1] = {"b": self._placement("agree")}
        decide(places, moves, turn=1)
        assert all(end.owed == ("b",) for end in places.values())
        for end in places.values():
            end.answers[2] = {"b": _answer("clean", question=Question.COMPOSITION)}
        # Each fold finds its moves again on its places, as `Fold` does; the
        # agreed move is still filed, and keeps its recorded placement.
        moves = moves_in(places, moves)
        decide(places, moves, turn=2)
        assert places["m.py@b1"].text == self.REMAINDER
        assert places["m.py@b5"].text == self.LANDED
        assert all(end.state is State.AGREED for end in places.values())
        assert places["m.py@b5"].filed[0].mark.instruction is Instruction.MOVE

    def test_a_stet_keeps_both_ends_to_come(self):
        places, moves = self._places()
        decide(places, moves)
        moves["m.py@b1 -> m.py@b5"].answers[1] = {"b": self._placement("stet")}
        decide(places, moves, turn=1)
        assert moves["m.py@b1 -> m.py@b5"].placement is Placement.CONTESTED
        for end in places.values():
            assert (end.state, end.owed) == (State.TO_COME, ())
            assert end.filed[0].mark.instruction is Instruction.MOVE

    def test_the_movers_withdraw_takes_the_move_off_both_ends(self):
        places, moves = self._places()
        decide(places, moves)
        moves["m.py@b1 -> m.py@b5"].answers[1] = {"a": self._placement("withdraw")}
        decide(places, moves, turn=1)
        assert all(end.filed == [] for end in places.values())
        assert all(
            end.state is State.STANDS and end.text is None for end in places.values()
        )

    def _two_movers(self):
        """`a`'s move, filed by `c` too, read by `b`."""
        places, _ = self._places(readers=("a", "b", "c"))
        for end in places.values():
            end.filed.append(Filed("c", end.filed[0].mark, end.filed[0].touch))
        return places, moves_in(places)

    def test_a_withdrawn_mover_is_not_owed_the_placement(self):
        """A mover that withdrew has had its say, as a role that withdrew its
        side has at a place, so the other mover's move is agreed without it."""
        places, moves = self._two_movers()
        decide(places, moves)
        moves[self.KEY].answers[1] = {
            "a": self._placement("withdraw"),
            "b": self._placement("agree"),
        }
        decide(places, moves, turn=1)
        move = moves[self.KEY]
        assert (move.placement, move.owed, list(move.movers)) == (
            Placement.AGREED,
            (),
            ["c"],
        )

    def test_a_move_its_other_mover_withdrew_from_goes_to_the_chief(self):
        """`b` defers, so no role but the mover left holds a view."""
        places, moves = self._two_movers()
        decide(places, moves)
        defer = self._placement("query", {"shape": str(Shape.OUTSIDE_MY_ROLE)})
        moves[self.KEY].answers[1] = {"a": self._placement("withdraw"), "b": defer}
        decide(places, moves, turn=1)
        assert (moves[self.KEY].placement, moves[self.KEY].owed) == (
            Placement.OPEN,
            (),
        )

    def test_a_second_withdraw_by_a_withdrawn_mover_is_not_refused(self):
        places, moves = self._two_movers()
        decide(places, moves)
        moves[self.KEY].answers[1] = {"a": self._placement("withdraw")}
        decide(places, moves, turn=1)
        moves[self.KEY].answers[2] = {
            "a": self._placement("withdraw"),
            "b": self._placement("agree"),
        }
        decide(places, moves, turn=2)
        move = moves[self.KEY]
        assert (move.placement, move.reasons) == (Placement.AGREED, ())

    def test_a_human_placement_answer_refuses_the_move(self):
        places, moves = self._places()
        decide(places, moves)
        human = {
            "shape": str(Shape.HUMAN_REVIEW_NECESSARY),
            "attempted": "a",
            "settles": "b",
        }
        moves["m.py@b1 -> m.py@b5"].answers[1] = {"b": self._placement("query", human)}
        decide(places, moves, turn=1)
        move = moves["m.py@b1 -> m.py@b5"]
        assert move.placement is Placement.REFUSED
        assert any("b: " in why and "human" in why for why in move.reasons)
        assert all(end.text is None for end in places.values())

    def _stetted(self):
        """A move `b` stetted in turn 1: contested, both ends `to-come`."""
        places, moves = self._places()
        decide(places, moves)
        moves["m.py@b1 -> m.py@b5"].answers[1] = {"b": self._placement("stet")}
        return places, moves

    def test_a_ruling_at_an_end_of_an_undecided_move_is_refused(self):
        places, moves = self._stetted()
        places["m.py@b5"].disposition = a_typed_ruling(
            address="m.py@b5", name="taken_in", side="a", prose="", reason="r"
        )
        decide(places, moves, turn=1)
        assert places["m.py@b5"].state is State.REFUSED
        assert places["m.py@b5"].reasons == (
            "copy-chief: taken_in cannot close a place that is to-come",
        )

    def test_the_chief_rules_the_placement_and_then_each_ends_words(self):
        """The placement ruling agrees the move; each end is then an ordinary
        place, closed by its own ruling, so the two texts need not come from
        one side."""
        recast = "# four\n# five\n# two, as the chief words it\n"
        places, moves = self._stetted()
        moves["m.py@b1 -> m.py@b5"].disposition = a_typed_ruling(
            address="m.py@b1",
            name="taken_in",
            side="a",
            prose="",
            reason="r",
            to="m.py@b5",
        )
        places["m.py@b1"].disposition = a_typed_ruling(
            address="m.py@b1", name="taken_in", side="a", prose="", reason="r"
        )
        places["m.py@b5"].disposition = a_typed_ruling(
            address="m.py@b5",
            name="recast",
            side="copy-chief",
            prose=recast,
            reason="r",
        )
        decide(places, moves, turn=1)
        assert moves["m.py@b1 -> m.py@b5"].placement is Placement.AGREED
        origin, destination = places["m.py@b1"], places["m.py@b5"]
        assert (origin.state, origin.text) == (State.STANDS, self.REMAINDER)
        assert (destination.state, destination.text) == (State.STANDS, recast)

    def _agreed_by_b(self, destination_readers=("a", "b"), **kwargs):
        """`a`'s move, which `b` agreed in turn 1, with `b` reading the
        destination's page only where `destination_readers` says so."""
        places, _ = self._places(**kwargs)
        places["m.py@b5"].readers = destination_readers
        moves = moves_in(places)
        decide(places, moves)
        moves[self.KEY].answers[1] = {"b": self._placement("agree")}
        decide(places, moves, turn=1)
        assert moves[self.KEY].placement is Placement.AGREED
        return places, moves

    def _chief_rules_end(self, places, moves, address, name, side, prose=""):
        places[address].disposition = a_typed_ruling(
            address=address, name=name, side=side, prose=prose, reason="r"
        )
        decide(places, moves_in(places, moves), turn=1)
        return places[address]

    def _split_reason(self, address):
        return (
            f"copy-chief: the ruling at {address} puts back the text the agreed"
            f" move {self.KEY} changed here, which splits the move; withdraw a"
            " move on its placement, where `taken_in original` takes it off both"
            " ends, and at an end rule the move's text or a further mark"
        )

    @pytest.mark.parametrize(
        ("destination_readers", "address"),
        [(("a", "b"), "m.py@b1"), (("a",), "m.py@b5")],
        ids=["agreed-by-two-roles", "arrival-on-a-page-the-agreeing-role-never-read"],
    )
    def test_original_at_one_end_of_an_agreed_move_is_refused(
        self, destination_readers, address
    ):
        """`Process: #283`: a move is approved whole, so the original at one
        end -- the paragraph back at its origin, or the arrival dropped --
        would duplicate or lose the paragraph while the move reads agreed."""
        places, moves = self._agreed_by_b(destination_readers)
        end = self._chief_rules_end(places, moves, address, "taken_in", ORIGINAL)
        assert (end.state, end.text) == (State.REFUSED, None)
        assert end.reasons == (self._split_reason(address),)

    def test_a_recast_to_the_pre_move_text_is_refused_as_the_original_is(self):
        places, moves = self._agreed_by_b(("a",))
        end = self._chief_rules_end(
            places, moves, "m.py@b5", "recast", "copy-chief", prose=self.LANDING
        )
        assert end.state is State.REFUSED
        assert end.reasons == (self._split_reason("m.py@b5"),)

    @pytest.mark.parametrize(
        ("name", "side", "prose", "text"),
        [
            ("taken_in", "a", "", LANDED),
            ("recast", "copy-chief", "# four\n# two, reworded\n# five\n", None),
        ],
        ids=["the-moves-own-text", "a-recast-of-the-arrival"],
    )
    def test_a_ruling_that_keeps_the_move_at_an_end_stands(
        self, name, side, prose, text
    ):
        places, moves = self._agreed_by_b(("a",))
        end = self._chief_rules_end(places, moves, "m.py@b5", name, side, prose)
        assert (end.state, end.text) == (State.STANDS, text or prose)

    @pytest.mark.parametrize("address", ["m.py@b1", "m.py@b5"])
    def test_the_movers_withdraw_at_one_end_of_an_agreed_move_is_refused(self, address):
        """`Process: #283`: a mover's `withdraw` on an end's words would put
        that end back while the other keeps the move, leaving the paragraph
        at both ends or at neither. A move is withdrawn on its placement."""
        base, change, claim = {
            "m.py@b1": (
                BASE,
                "# one\n# TWO\n# three\n",
                {"false": "two", "true": "TWO"},
            ),
            "m.py@b5": (
                self.LANDING,
                "# four and five\n",
                {"false": "four\n# five", "true": "four and five"},
            ),
        }[address]
        rival = _mark(
            Instruction.CORRECT,
            change=change,
            raw_text=base,
            claim=claim,
            address=address,
        )
        places, moves = self._places()
        places[address].filed.append(Filed("b", rival, Touch.OWN))
        moves = moves_in(places)
        decide(places, moves)
        moves[self.KEY].answers[1] = {"b": self._placement("agree")}
        decide(places, moves, turn=1)
        assert moves[self.KEY].placement is Placement.AGREED
        assert places[address].state is State.CONTESTED
        places[address].answers[2] = {"a": _answer("withdraw")}
        decide(places, moves_in(places, moves), turn=2)
        end = places[address]
        assert (end.state, end.text) == (State.REFUSED, None)
        assert end.reasons == (
            f"a: a withdraw at {address} takes the agreed move {self.KEY} off"
            " this end alone, which splits the move; withdraw the move on its"
            " placement, which takes it off both ends",
        )

    def test_a_further_mark_at_an_end_of_an_agreed_move_is_taken_in(self):
        """`Process: #283`: once agreed, a move's ends are split for further
        marks -- here a patch on top of the arrival."""
        patch = _mark(
            Instruction.PATCH,
            change="# 4\n# five\n",
            raw_text=self.LANDING,
            claim={"from": "four", "to": "4"},
            address="m.py@b5",
        )
        places, moves = self._agreed_by_b(
            ("a",),
            landed="# four\n# five\n# two\n",
            extra=(Filed("a", patch, Touch.OWN),),
        )
        end = self._chief_rules_end(places, moves, "m.py@b5", "taken_in", "a")
        assert (end.state, end.text) == (State.STANDS, "# 4\n# five\n# two\n")


def test_an_agreed_move_leaves_the_reverse_move_between_its_places_filed():
    """Two moves between one pair of places, in opposite directions, are two
    moves: agreeing one settles it alone, and the other stays filed and open."""
    forward = _mark(
        Instruction.MOVE,
        change="# two\n",
        raw_text="# four\n# two\n# five\n",
        claim={"from": "m.py@b1", "to": "m.py@b5"},
    )
    reverse = _mark(
        Instruction.MOVE,
        change="# four\n",
        raw_text="# one\n# four\n# two\n# three\n",
        claim={"from": "m.py@b5", "to": "m.py@b1"},
        address="m.py@b5",
    )
    origin = _place(
        Filed("a", forward, Touch.ORIGIN), Filed("c", reverse, Touch.DESTINATION)
    )
    destination = _place(
        Filed("a", forward, Touch.DESTINATION),
        Filed("c", reverse, Touch.ORIGIN),
        base="# four\n# five\n",
        address="m.py@b5",
    )
    destination.anchor = "y = 5"
    origin.readers = destination.readers = ("a", "c")
    places = {"m.py@b1": origin, "m.py@b5": destination}
    moves = moves_in(places)
    decide(places, moves)
    moves["m.py@b1 -> m.py@b5"].answers[1] = {
        "c": _answer("agree", question=Question.PLACEMENT)
    }
    decide(places, moves, turn=1)
    assert moves["m.py@b1 -> m.py@b5"].placement is Placement.AGREED
    assert moves["m.py@b5 -> m.py@b1"].placement is Placement.OPEN
    for end in places.values():
        assert any(
            one.role == "c" and one.mark.instruction is Instruction.MOVE
            for one in end.filed
        )


def test_a_correct_that_drops_an_unnamed_word_is_noted_and_not_refused():
    """`decision-log.md Process: #163` and `#177`: the words a change drops
    that its claim never named are advisory, so the place comes to the change
    as any lone change does, and the note rides beside it."""
    correct = _mark(
        Instruction.CORRECT,
        change="# one\n# TWO\n",
        claim={"false": "two", "true": "TWO"},
    )
    got = marks_pass(_place(Filed("a", correct, Touch.OWN)))
    assert got.state is State.COMPOSED
    assert got.text == "# one\n# TWO\n"
    assert got.notes == ("a: its change drops 'three', which its claim never names",)


def test_a_correct_that_keeps_every_unnamed_word_is_not_noted():
    correct = _mark(
        Instruction.CORRECT,
        change="# one\n# TWO\n# three\n",
        claim={"false": "two", "true": "TWO"},
    )
    got = marks_pass(_place(Filed("a", correct, Touch.OWN)))
    assert got.state is State.COMPOSED
    assert got.notes == ()


def _derived(instruction, claim, base):
    change, why = derived_change(instruction, claim, base, address="m.py@b1")
    assert why == [] and change is not None
    return _mark(instruction, change=change, raw_text=base, claim=claim)


def _a_line_added(line, text):
    return _mark(Instruction.ADD, change=line, raw_text=text)


class TestWhoFiledDoesNotDecideWhetherEditsCompose:
    """One rule decides whether edits compose: one role filing both, or two
    roles filing one each, reach the same text and the same question."""

    @pytest.mark.parametrize(
        "base, first, second, composed",
        (
            (
                "# Alpha: one. Beta: two.\n",
                {"false": "one", "true": "1"},
                {"false": "two", "true": "2"},
                "# Alpha: 1. Beta: 2.\n",
            ),
            (
                "# Alpha: one and two.\n",
                {"false": "one", "true": "1"},
                {"false": "two", "true": "2"},
                "# Alpha: 1 and 2.\n",
            ),
        ),
    )
    def test_one_role_or_two_compose_to_one_text(self, base, first, second, composed):
        def folded(other):
            place = _place(
                Filed("a", _derived(Instruction.CORRECT, first, base), Touch.OWN),
                Filed(other, _derived(Instruction.CORRECT, second, base), Touch.OWN),
                base=base,
            )
            place.readers = ("a", "b")
            got = marks_pass(place)
            return got.state, got.text, got.question

        assert (
            folded("a")
            == folded("b")
            == (
                State.COMPOSED,
                composed,
                Question.COMPOSITION,
            )
        )


def _groupings(items):
    """Every way to split `items` into non-empty groups, order kept within each."""
    if not items:
        yield []
        return
    first, *rest = items
    for groups in _groupings(rest):
        for i in range(len(groups)):
            yield [*groups[:i], [first, *groups[i]], *groups[i + 1 :]]
        yield [[first], *groups]


def _outcome(base, groups):
    """The composed text, or "clash", with each group filed by its own role."""
    sides = {}
    for i, group in enumerate(groups):
        role = f"r{i}"
        text, why = composed_side(
            role, [Filed(role, m, Touch.OWN) for m in group], base
        )
        if why:
            return "clash"
        sides[role] = base if text is None else text
    place = _place(base=base)
    place.readers = tuple(sides)
    got = _from_sides(place, sides)
    return "clash" if got.state is State.CONTESTED else got.text


_LINES = "# one\n# two\n# three\n"


def _grouping_cases():
    """Eight edit sets, 28 groupings in all, and the outcome every one must reach."""
    s7 = "# Alpha: one. Beta: two.\n"
    one_sentence = "# Alpha: one and two.\n"
    words = "# alpha beta gamma\n"
    c = Instruction.CORRECT
    yield (
        s7,
        [
            _derived(c, {"false": "one", "true": "1"}, s7),
            _derived(c, {"false": "two", "true": "2"}, s7),
        ],
        "# Alpha: 1. Beta: 2.\n",
    )
    yield (
        one_sentence,
        [
            _derived(c, {"false": "one", "true": "1"}, one_sentence),
            _derived(c, {"false": "two", "true": "2"}, one_sentence),
        ],
        "# Alpha: 1 and 2.\n",
    )
    yield (
        _LINES,
        [
            _derived(c, {"false": "one", "true": "1"}, _LINES),
            _derived(c, {"false": "two", "true": "2"}, _LINES),
            _derived(c, {"false": "three", "true": "3"}, _LINES),
        ],
        "# 1\n# 2\n# 3\n",
    )
    yield (
        _LINES,
        [
            _derived(Instruction.DROP, {"drop": "one"}, _LINES),
            _derived(Instruction.DROP, {"drop": "two"}, _LINES),
        ],
        "# three\n",
    )
    yield (
        _LINES,
        [
            _derived(c, {"false": "one", "true": "1"}, _LINES),
            _derived(c, {"false": "two", "true": "2"}, _LINES),
            _derived(c, {"false": "two", "true": "II"}, _LINES),
        ],
        "clash",
    )
    yield (
        _LINES,
        [
            _a_line_added("# INSERTED\n", "# one\n# INSERTED\n# two\n# three\n"),
            _derived(c, {"false": "one", "true": "1"}, _LINES),
            _derived(c, {"false": "two", "true": "2"}, _LINES),
        ],
        "# 1\n# INSERTED\n# 2\n# three\n",
    )
    yield (
        words,
        [
            _derived(Instruction.PATCH, {"from": "alpha beta gamma", "to": "x"}, words),
            _derived(Instruction.PATCH, {"from": "alpha", "to": "alpha new"}, words),
        ],
        "clash",
    )
    yield (
        _LINES,
        [
            _derived(c, {"false": "one", "true": "1"}, _LINES),
            _derived(c, {"false": "two", "true": "2"}, _LINES),
            _derived(c, {"false": "one", "true": "1"}, _LINES),
        ],
        "# 1\n# 2\n# three\n",
    )


@pytest.mark.parametrize("base, edits, outcome", list(_grouping_cases()))
def test_every_grouping_of_the_edits_into_roles_reaches_one_outcome(
    base, edits, outcome
):
    """However the edits are split between roles -- all to one, one each, or
    any grouping between -- they compose to one text or all clash."""
    got = {
        tuple(map(tuple, groups)): _outcome(
            base, [[edits[i] for i in g] for g in groups]
        )
        for groups in _groupings(list(range(len(edits))))
    }
    assert set(got.values()) == {outcome}, got


def test_a_note_survives_the_state_the_place_comes_to():
    """A refusal is decided after the notes are collected, and keeps them."""
    correct = _mark(
        Instruction.CORRECT,
        change="# one\n# TWO\n",
        claim={"false": "two", "true": "TWO"},
    )
    move = _mark(
        Instruction.MOVE,
        change="# nowhere\n",
        claim={"from": "m.py@b1", "to": "m.py@b5"},
    )
    got = marks_pass(
        _place(Filed("a", correct, Touch.OWN), Filed("b", move, Touch.ORIGIN))
    )
    assert got.state is State.REFUSED
    assert got.notes == ("a: its change drops 'three', which its claim never names",)


class TestWrapEquivalence:
    """Equivalent prose wrapped at different columns unifies rather than contesting."""

    def test_two_roles_wrapping_same_hash_comment_settle_after_clean_reader(self):
        base = "# Verify the old files match the draft.\n"
        wrap_80 = (
            "# Verify the stage checkout files match the run's starting\n"
            "# manuscript.\n"
        )
        wrap_50 = (
            "# Verify the stage checkout files\n"
            "# match the run's starting\n"
            "# manuscript.\n"
        )
        assert max(len(line) for line in wrap_80.splitlines()) <= 88
        place = _place(
            Filed(
                "block-context",
                _mark(
                    Instruction.CORRECT,
                    change=wrap_50,
                    raw_text=base,
                    claim={"false": "old files", "true": "stage checkout files"},
                ),
                Touch.OWN,
            ),
            Filed(
                "function-context",
                _mark(
                    Instruction.CORRECT,
                    change=wrap_80,
                    raw_text=base,
                    claim={"false": "old files", "true": "stage checkout files"},
                ),
                Touch.OWN,
            ),
            Filed(
                "module-context",
                _mark(Instruction.CLEAN, raw_text=base),
                Touch.OWN,
            ),
            base=base,
        )
        place.readers = ("block-context", "function-context", "module-context")

        after_marks = marks_pass(place)
        assert after_marks.state is State.COMPOSED
        assert after_marks.text == wrap_80
        assert after_marks.owed == ("module-context",)
        assert after_marks.sides == {
            "block-context": wrap_80,
            "function-context": wrap_80,
        }

        after_marks.answers[1] = {
            "module-context": _answer("clean", question=Question.COMPOSITION)
        }
        fold = Fold({after_marks.address: after_marks}, turn=1).run()
        assert fold.committed
        decided = fold.decided[place.address]
        assert decided.state is State.AGREED
        assert decided.text == wrap_80
        assert decided.owed == ()
        decided_events = [e for e in fold.events if isinstance(e, events.Decided)]
        assert len(decided_events) == 1
        assert decided_events[0].stands == (
            "block-context",
            "function-context",
            "module-context",
        )

    def test_representative_prefers_88_col_fit_and_fewer_lines_independently_of_order(
        self,
    ):
        base = "# Old sentence here.\n"
        wide_100 = (
            "# Verify the stage checkout files match the starting manuscript "
            "before opening the proof in full.\n"
        )
        fit_80 = (
            "# Verify the stage checkout files match the starting manuscript "
            "before\n# opening the proof in full.\n"
        )
        choppy_45 = (
            "# Verify the stage checkout files\n"
            "# match the starting manuscript\n"
            "# before opening the proof\n"
            "# in full.\n"
        )
        assert len(wide_100.rstrip("\n")) > 88
        assert max(len(line) for line in fit_80.splitlines()) <= 88

        # 80-col 2-line wrap beats both >88-col unwrapped and choppy 4-line wrap.
        place_a = _place(base=base)
        place_a.readers = ("a", "b", "c")
        got_a = _from_sides(place_a, {"a": wide_100, "b": choppy_45, "c": fit_80})
        assert got_a.state is State.AGREED and got_a.text == fit_80

        place_b = _place(base=base)
        place_b.readers = ("a", "b", "c")
        got_b = _from_sides(place_b, {"c": fit_80, "a": choppy_45, "b": wide_100})
        assert got_b.state is State.AGREED and got_b.text == fit_80

        # When all exceed 88 columns, smaller max_width wins.
        wider_110 = (
            "# Verify the stage checkout files match the starting manuscript "
            "before opening the proof in full detail now.\n"
        )
        narrower_95 = (
            "# Verify the stage checkout files match the starting manuscript "
            "before opening the proof in full\n# detail now.\n"
        )
        assert len(wider_110.rstrip("\n")) > 88
        assert max(len(line) for line in narrower_95.splitlines()) > 88
        assert max(len(line) for line in narrower_95.splitlines()) < len(
            wider_110.rstrip("\n")
        )
        place_c = _place(base=base)
        place_c.readers = ("a", "b")
        got_c = _from_sides(place_c, {"a": wider_110, "b": narrower_95})
        assert got_c.state is State.AGREED and got_c.text == narrower_95

        # Equal width-tier and line-count tie-breaks deterministically on string.
        tie_a = "# Alpha beta gamma\n# delta epsilon.\n"
        tie_b = "# Alpha beta\n# gamma delta epsilon.\n"
        assert len(tie_a.splitlines()) == len(tie_b.splitlines()) == 2
        p1 = _place(base=base)
        p1.readers = ("a", "b")
        p2 = _place(base=base)
        p2.readers = ("a", "b")
        res1 = _from_sides(p1, {"a": tie_a, "b": tie_b}).text
        res2 = _from_sides(p2, {"b": tie_b, "a": tie_a}).text
        assert res1 == res2 == min(tie_a, tie_b)

    def test_single_role_rewrap_keeps_exact_text_and_differs_from_base(self):
        base = "# Verify the stage checkout files match the starting manuscript.\n"
        rewrapped = (
            "# Verify the stage checkout files\n# match the starting manuscript.\n"
        )
        place = _place(
            Filed(
                "a",
                _mark(
                    Instruction.CORRECT,
                    change=rewrapped,
                    raw_text=base,
                    claim={"false": "files match", "true": "files\n# match"},
                ),
                Touch.OWN,
            ),
            base=base,
        )
        place.readers = ("a",)
        got = marks_pass(place)
        assert got.state is State.COMPOSED
        assert got.text == rewrapped
        assert got.changed

    def test_python_docstring_summary_and_args_continuation_unify(self):
        base = (
            '    """Old summary.\n\n    Args:\n        x: old description.\n    """\n'
        )
        doc_a = (
            '    """Summarize the folded place and record every role that\n'
            "    answered it.\n\n"
            "    Args:\n"
            "        x: the place under review including every filed mark\n"
            "            from this round.\n"
            '    """\n'
        )
        doc_b = (
            '    """Summarize the folded place and\n'
            "    record every role that answered it.\n\n"
            "    Args:\n"
            "        x: the place under review including\n"
            "            every filed mark from this round.\n"
            '    """\n'
        )
        place = Place(
            address="m.py@a1",
            anchor="def summarize(x):",
            base=base,
            readers=("a", "b"),
            filed=[
                Filed(
                    "a",
                    _mark(
                        Instruction.CORRECT,
                        change=doc_a,
                        raw_text=base,
                        claim={"false": "Old", "true": "New"},
                        address="m.py@a1",
                    ),
                    Touch.OWN,
                ),
                Filed(
                    "b",
                    _mark(
                        Instruction.CORRECT,
                        change=doc_b,
                        raw_text=base,
                        claim={"false": "Old", "true": "New"},
                        address="m.py@a1",
                    ),
                    Touch.OWN,
                ),
            ],
        )
        got = marks_pass(place)
        assert got.state is State.AGREED
        assert sorted(got.sides) == ["a", "b"]
        assert got.sides["a"] == got.sides["b"] == got.text

    def test_rust_doc_comment_wrapped_at_two_widths_settles_agreed(self):
        base = "/// Old rust doc.\n"
        rust_80 = (
            "/// Verify the stage checkout files match the run's starting\n"
            "/// manuscript.\n"
        )
        rust_45 = (
            "/// Verify the stage checkout files\n"
            "/// match the run's starting\n"
            "/// manuscript.\n"
        )
        place = Place(
            address="lib.rs@a1",
            anchor="pub fn check() {}",
            base=base,
            readers=("a", "b"),
            filed=[
                Filed(
                    "a",
                    _mark(
                        Instruction.CORRECT,
                        change=rust_45,
                        raw_text=base,
                        claim={"false": "Old", "true": "New"},
                        address="lib.rs@a1",
                    ),
                    Touch.OWN,
                ),
                Filed(
                    "b",
                    _mark(
                        Instruction.CORRECT,
                        change=rust_80,
                        raw_text=base,
                        claim={"false": "Old", "true": "New"},
                        address="lib.rs@a1",
                    ),
                    Touch.OWN,
                ),
            ],
        )
        got = marks_pass(place)
        assert got.state is State.AGREED
        assert got.text == rust_80
        assert got.sides == {"a": rust_80, "b": rust_80}

    def test_wrap_equivalent_pair_composes_with_disjoint_third_role_edit(self):
        base = "# First sentence stays.\n# Second sentence old.\n"
        a_side = (
            "# First sentence revised and wrapped\n"
            "# differently.\n"
            "# Second sentence old.\n"
        )
        b_side = (
            "# First sentence revised\n"
            "# and wrapped differently.\n"
            "# Second sentence old.\n"
        )
        c_side = "# First sentence stays.\n# Second sentence new.\n"
        place = _place(base=base)
        place.readers = ("a", "b", "c")
        got = _from_sides(place, {"a": a_side, "b": b_side, "c": c_side})
        assert got.state is State.COMPOSED
        assert got.text == (
            "# First sentence revised\n"
            "# and wrapped differently.\n"
            "# Second sentence new.\n"
        )
        assert got.owed == ("a", "b", "c")

    @pytest.mark.parametrize(
        "address, anchor, base, side_a, side_b",
        [
            pytest.param(
                "m.py@b1",
                "x = 1",
                "# Returns value.\n",
                "# Returns count.\n",
                "# Returns total.\n",
                id="different-words",
            ),
            pytest.param(
                "m.py@b1",
                "x = 1",
                "# Old.\n",
                "# First.\n#\n# Second.\n",
                "# First. Second.\n",
                id="paragraph-break-vs-single-paragraph",
            ),
            pytest.param(
                "m.py@b1",
                "x = 1",
                "# Old.\n",
                "# - first\n# - second\n",
                "# - first - second\n",
                id="bullet-list-vs-flattened",
            ),
            pytest.param(
                "m.py@b1",
                "x = 1",
                "# Old.\n",
                "# 1. first\n# 2. second\n",
                "# 1. first 2. second\n",
                id="numbered-list-vs-flattened",
            ),
            pytest.param(
                "m.py@a1",
                "def f(x, y):",
                '    """Old.\n    """\n',
                (
                    '    """Summary.\n\n'
                    "    Args:\n"
                    "        x: one.\n"
                    "        y: two.\n"
                    '    """\n'
                ),
                '    """Summary.\n\n    Args:\n        x: one. y: two.\n    """\n',
                id="separate-args-vs-flattened",
            ),
            pytest.param(
                "m.py@a1",
                "def f():",
                '    """Old.\n    """\n',
                '    """Summary.\n\n    Returns:\n        The value.\n    """\n',
                '    """Summary.\n\n    Returns: The value.\n    """\n',
                id="section-header-vs-inline",
            ),
            pytest.param(
                "m.py@a1",
                "def f():",
                '    """Old.\n    """\n',
                '    """Summary.\n\n    >>> f()\n    1\n    """\n',
                '    """Summary.\n\n    >>> f() 1\n    """\n',
                id="doctest-vs-flattened",
            ),
            pytest.param(
                "m.py@b1",
                "x = 1",
                "# Old.\n",
                "# | a |\n# | b |\n",
                "# | a | | b |\n",
                id="table-rows-vs-flattened",
            ),
            pytest.param(
                "m.py@a1",
                "def f():",
                '    """Old."""\n',
                '    """Summary."""\n',
                "    '''Summary.'''\n",
                id="different-docstring-quotes",
            ),
            pytest.param(
                "lib.rs@a1",
                "pub fn f() {}",
                "/// Old doc.\n",
                "/// Doc\n/// text.\n",
                "// Doc text.\n",
                id="different-rust-comment-openers",
            ),
            pytest.param(
                "m.py@b1",
                "x = 1",
                "    # Old.\n",
                "    # Same\n    # words.\n",
                "# Same words.\n",
                id="different-leading-indent",
            ),
            pytest.param(
                "m.py@b1",
                "x = 1",
                "# Old.\n",
                "# ```python\n# x = 1\n# y = 2\n# ```\n",
                "# ```python\n# x = 1 y = 2\n# ```\n",
                id="code-fence-lines-vs-flattened",
            ),
            pytest.param(
                "m.py@b1",
                "x = 1",
                "# Old.\n",
                "",
                "# \n",
                id="empty-drop-vs-empty-comment-marker",
            ),
            pytest.param(
                "m.py@b1",
                "x = 1",
                "# Old.\n",
                (
                    "# ````markdown\n# ```python\n# x = 1\n# ```\n"
                    "# alpha\n# beta\n# ````\n"
                ),
                "# ````markdown\n# ```python\n# x = 1\n# ```\n# alpha beta\n# ````\n",
                id="nested-fence-does-not-close-outer-fence",
            ),
            pytest.param(
                "m.py@a1",
                "def f():",
                '    """Old."""\n',
                '    """Part one.""" """Part two."""\n',
                "    '''Part one.''' '''Part two.'''\n",
                id="concatenated-docstring-different-quotes",
            ),
        ],
    )
    def test_structural_differences_are_not_unified_and_remain_contested(
        self, address, anchor, base, side_a, side_b
    ):
        place = Place(
            address=address,
            anchor=anchor,
            base=base,
            readers=("a", "b"),
        )
        got = _from_sides(place, {"a": side_a, "b": side_b})
        assert got.state is State.CONTESTED
        assert got.question is Question.ESCALATION
        assert got.sides == {"a": side_a, "b": side_b}

    def test_parenthesised_docstring_wraps_with_same_quotes_unify(self):
        base = '    """Old."""\n'
        doc_a = (
            "    (\n"
            '        """Summarize the folded place and record every role that\n'
            '        answered it."""\n'
            "    )\n"
        )
        doc_b = (
            "    (\n"
            '        """Summarize the folded place and record every role\n'
            '        that answered it."""\n'
            "    )\n"
        )
        place = Place(
            address="m.py@a1",
            anchor="def summarize():",
            base=base,
            readers=("a", "b"),
        )
        got = _from_sides(place, {"a": doc_a, "b": doc_b})
        assert got.state is State.AGREED
        assert got.sides["a"] == got.sides["b"] == got.text

    def test_rust_delimited_doc_comment_wraps_unify(self):
        base = "/** Old doc. */\n"
        doc_a = (
            "/**\n * Verify the stage checkout files match\n * the manuscript.\n */\n"
        )
        doc_b = (
            "/**\n * Verify the stage checkout files\n * match the manuscript.\n */\n"
        )
        place = Place(
            address="lib.rs@a1",
            anchor="pub fn check() {}",
            base=base,
            readers=("a", "b"),
        )
        got = _from_sides(place, {"a": doc_a, "b": doc_b})
        assert got.state is State.AGREED
        assert got.sides["a"] == got.sides["b"] == got.text

    @pytest.mark.parametrize(
        ("address", "anchor", "base", "side_a", "side_b"),
        [
            pytest.param(
                "m.py@a1",
                "def f():",
                '    """Old."""\n',
                (
                    '    """Intro prose that wraps\n'
                    "    across two lines.\n"
                    "\n"
                    "    ```python\n"
                    "    if True:\n"
                    "        return 1\n"
                    "    ```\n"
                    "\n"
                    "    Outro prose that wraps\n"
                    '    across two lines."""\n'
                ),
                (
                    '    """Intro prose that wraps across\n'
                    "    two lines.\n"
                    "\n"
                    "    ```python\n"
                    "    if True:\n"
                    "      return 1\n"
                    "    ```\n"
                    "\n"
                    "    Outro prose that wraps across\n"
                    '    two lines."""\n'
                ),
                id="code-fence-indent-differs",
            ),
            pytest.param(
                "m.py@a1",
                "def f():",
                '    """Old."""\n',
                (
                    '    """Intro wraps\n'
                    "    here.\n"
                    "\n"
                    "    ```python\n"
                    "    return 1\n"
                    "    ```\n"
                    "\n"
                    "    Outro wraps\n"
                    '    here."""\n'
                ),
                (
                    '    """Intro wraps here.\n'
                    "\n"
                    "    ```python\n"
                    "    return  1\n"
                    "    ```\n"
                    "\n"
                    '    Outro wraps here."""\n'
                ),
                id="code-fence-internal-spacing-differs",
            ),
            pytest.param(
                "m.py@a1",
                "def f():",
                '    """Old."""\n',
                (
                    '    """Intro wraps\n'
                    "    here.\n"
                    "\n"
                    "    >>> f(1)\n"
                    "    2\n"
                    "\n"
                    "    Outro wraps\n"
                    '    here."""\n'
                ),
                (
                    '    """Intro wraps here.\n'
                    "\n"
                    "    >>> f( 1)\n"
                    "    2\n"
                    "\n"
                    '    Outro wraps here."""\n'
                ),
                id="doctest-internal-spacing-differs",
            ),
            pytest.param(
                "m.py@a1",
                "def f():",
                '    """Old."""\n',
                '    """Example:\n    >>> f(1)\n    2\n    """\n',
                '    """Example:\n      >>> f(1)\n    2\n    """\n',
                id="doctest-indent-differs",
            ),
        ],
    )
    def test_verbatim_code_fence_and_doctest_whitespace_stays_contested(
        self, address, anchor, base, side_a, side_b
    ):
        place = Place(
            address=address,
            anchor=anchor,
            base=base,
            readers=("a", "b"),
        )
        got = _from_sides(place, {"a": side_a, "b": side_b})
        assert got.state is State.CONTESTED
        assert got.question is Question.ESCALATION

    def test_prose_around_identical_code_fence_unifies_when_soft_wrapped(self):
        base = '    """Old."""\n'
        doc_a = (
            '    """Intro prose that wraps\n'
            "    across two lines.\n"
            "\n"
            "    ```python\n"
            "    if True:\n"
            "        return 1\n"
            "    ```\n"
            "\n"
            "    Outro prose that wraps\n"
            '    across two lines."""\n'
        )
        doc_b = (
            '    """Intro prose that wraps across\n'
            "    two lines.\n"
            "\n"
            "    ```python\n"
            "    if True:\n"
            "        return 1\n"
            "    ```\n"
            "\n"
            "    Outro prose that wraps across\n"
            '    two lines."""\n'
        )
        place = Place(
            address="m.py@a1",
            anchor="def f():",
            base=base,
            readers=("a", "b"),
        )
        got = _from_sides(place, {"a": doc_a, "b": doc_b})
        assert got.state is State.AGREED
        assert got.sides["a"] == got.sides["b"] == got.text

    def test_single_line_and_multi_line_rust_delimited_comments_unify_on_wrap(self):
        single = "    /* Keep positive values only. */"
        multi = "    /* Keep positive\n     * values only. */"
        place = Place(
            address="lib.rs@b1",
            anchor="let x = 1;",
            base="    /* Old. */",
            readers=("a", "b"),
        )
        got = _from_sides(place, {"a": single, "b": multi})
        assert got.state is State.AGREED
        assert got.sides["a"] == got.sides["b"] == got.text

    def test_parenthesised_multi_literal_same_quotes_unify_mixed_contest(self):
        same_a = '    ("Keep positive "\n     "values only.")\n'
        same_b = '    ("Keep positive values "\n     "only.")\n'
        place_same = Place(
            address="m.py@a1",
            anchor="def f():",
            base='    """Old."""\n',
            readers=("a", "b"),
        )
        got_same = _from_sides(place_same, {"a": same_a, "b": same_b})
        assert got_same.state is State.AGREED
        assert got_same.sides["a"] == got_same.sides["b"] == got_same.text

        mixed_a = '    ("Keep positive "\n     "values only.")\n'
        mixed_b = "    (\"Keep positive \"\n     'values only.')\n"
        place_mixed = Place(
            address="m.py@a1",
            anchor="def f():",
            base='    """Old."""\n',
            readers=("a", "b"),
        )
        got_mixed = _from_sides(place_mixed, {"a": mixed_a, "b": mixed_b})
        assert got_mixed.state is State.CONTESTED
        assert got_mixed.sides == {"a": mixed_a, "b": mixed_b}

    def test_unparsed_python_docstrings_with_trailing_code_stay_contested(self):
        side_a = '    """Doc."""\n    x = 1\n'
        side_b = '    """Doc."""\n    x  =  1\n'
        place = Place(
            address="m.py@a1",
            anchor="def f():",
            base='    """Old."""\n',
            readers=("a", "b"),
        )
        got = _from_sides(place, {"a": side_a, "b": side_b})
        assert got.state is State.CONTESTED
        assert got.sides == {"a": side_a, "b": side_b}

    def test_owed_a_say_treats_wrap_equivalent_side_as_accepted(self):
        base = "# Old sentence here.\n"
        text = "# Verify the stage checkout files match the manuscript.\n"
        wrapped = "# Verify the stage checkout files\n# match the manuscript.\n"
        place = _place(base=base)
        place.readers = ("a", "b")
        assert owed_a_say(place, text, {"a": wrapped, "b": text}) == ()

    def test_series_on_anchor_and_wrap_width_drive_selected_representative(self):
        anchor = "result = compute_value(first_arg, second_arg, third_arg)  "
        single = "# Keep exact order."
        wrapped = "# Keep exact\n# order."
        place = Place(
            address="m.py@c0",
            anchor=anchor,
            base="# Old.",
            readers=("a", "b"),
        )
        got = _from_sides(place, {"a": single, "b": wrapped}, wrap_width=70)
        assert got.state is State.AGREED
        assert got.text == wrapped
