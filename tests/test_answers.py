"""The answers table: what a role's answer in a turn does to its own proposal,
and the contract that publishes the table's own sets."""

from dataclasses import FrozenInstanceError
from typing import Any

import pytest
from helpers import a_typed_answer

from comment_review.desk.answers.table import (
    ANSWERS,
    PlacementAnswerRow,
    PlacementEffect,
    SideAnswerRow,
    SideEffect,
    asks_human,
)
from comment_review.desk.proof.answer import (
    Answer,
    Question,
    Rewrite,
    answer_type,
    read_answer,
)
from comment_review.flows.answers import (
    Slot,
    answers_of,
    batch_slots_of,
    returned_slots_of,
    shard_batches,
)

EXPECTED_EFFECTS = {
    (Question.ESCALATION, "agree"): SideEffect.ADOPTS,
    (Question.ESCALATION, "hold"): SideEffect.KEEPS,
    (Question.ESCALATION, "withdraw"): SideEffect.REMOVES,
    (Question.ESCALATION, "correct"): SideEffect.REPLACES,
    (Question.ESCALATION, "patch"): SideEffect.REPLACES,
    (Question.COMPOSITION, "clean"): SideEffect.ACCEPTS,
    (Question.COMPOSITION, "withdraw"): SideEffect.REMOVES,
    (Question.COMPOSITION, "query"): SideEffect.DEFERS,
    (Question.COMPOSITION, "correct"): SideEffect.REPLACES,
    (Question.COMPOSITION, "patch"): SideEffect.REPLACES,
    (Question.PLACEMENT, "agree"): PlacementEffect.ACCEPTS,
    (Question.PLACEMENT, "stet"): PlacementEffect.CONTESTS,
    (Question.PLACEMENT, "withdraw"): PlacementEffect.REMOVES,
    (Question.PLACEMENT, "query"): PlacementEffect.DEFERS,
}


def test_admitted_rows_are_exactly_the_independent_contract():
    assert set(ANSWERS) == set(EXPECTED_EFFECTS)
    assert {effect.name for effect in SideEffect} == {
        "KEEPS",
        "REMOVES",
        "REPLACES",
        "ACCEPTS",
        "ADOPTS",
        "DEFERS",
        "HUMAN_QUERY",
    }
    assert {effect.name for effect in PlacementEffect} == {
        "ACCEPTS",
        "CONTESTS",
        "REMOVES",
        "DEFERS",
        "HUMAN_QUERY",
    }
    assert SideEffect.ACCEPTS != PlacementEffect.ACCEPTS


@pytest.mark.parametrize("key", sorted(ANSWERS))
def test_every_admitted_row_classifies_its_answer_with_its_own_subject(key):
    expected = EXPECTED_EFFECTS[key]
    question, name = key
    answer = _answer(question, name, change="# x", claim={"shape": "outside-my-role"})
    row = ANSWERS[key]
    assert isinstance(
        row, PlacementAnswerRow if question is Question.PLACEMENT else SideAnswerRow
    )
    assert row.effect(answer) is expected
    assert asks_human(answer) is False
    field_name = "effect"
    with pytest.raises(FrozenInstanceError):
        setattr(row, field_name, row.effect)


@pytest.mark.parametrize("question", (Question.COMPOSITION, Question.PLACEMENT))
@pytest.mark.parametrize(
    "shape", ("outside-my-role", "unable-to-determine", "human-review-necessary")
)
def test_human_classification_follows_the_query_row_for_each_subject(question, shape):
    answer = _answer(question, "query", claim={"shape": shape})
    assert asks_human(answer) is (shape == "human-review-necessary")


@pytest.mark.parametrize("question", (Question.COMPOSITION, Question.PLACEMENT))
def test_query_effect_requires_a_query_payload(question):
    with pytest.raises(ValueError, match="requires QueryAnswer"):
        ANSWERS[(question, "query")].effect(
            _answer(question, "clean" if question is Question.COMPOSITION else "agree")
        )


def _answer(question: Question, name: str, **fields) -> Answer:
    base: dict[str, Any] = {
        "address": "m.py@b1",
        "anchor": "x = 1",
        "question": question,
        "name": name,
        "reason": "a reason",
    }
    base.update(fields)
    return a_typed_answer(**base)


def _kind(name: str) -> type[Answer]:
    kind = answer_type(name)
    assert kind is not None, name
    return kind


def test_every_row_of_the_table_is_an_answer_type_and_its_question():
    """The table's `(question, name)` keys and the types' `asked` state one
    set from two sides, so the two are held equal."""
    typed = {(question, name) for _, name in ANSWERS for question in _kind(name).asked}
    assert typed == set(ANSWERS)
    assert answer_type("stet-it") is None


@pytest.mark.parametrize(("question", "name"), sorted(ANSWERS))
def test_each_answer_writes_the_wire_entry_it_read(question, name):
    """The wire is unchanged by the types: every key a turn carried is
    written back, and it reads back as the same answer."""
    kind = _kind(name)
    claim = (
        {"side": "x"}
        if (question, name) == (Question.ESCALATION, "agree")
        else {
            key: "outside-my-role" if key == "shape" else "x"
            for key in ANSWERS[(question, name)].claim_keys
        }
    )
    entry = {
        "address": "m.py@b1",
        "anchor": "x = 1",
        "question": str(question),
        "reason": "r",
        "change": "# x" if kind.owes_change else "",
        "claim": claim,
        "sources": [{"cite": "m.py:1", "verbatim": "x = 1"}],
        "instruction": name,
    }
    got, why = read_answer("m.py@b1", entry)
    assert why == [] and type(got) is kind
    assert got is not None
    assert got.serialize() == entry
    again, why = read_answer("m.py@b1", got.serialize())
    assert why == [] and again == got
    assert isinstance(got, Rewrite) is kind.owes_change


def test_the_escalation_answers():
    e = Question.ESCALATION
    assert ANSWERS[(e, "agree")].effect(_answer(e, "agree")) is SideEffect.ADOPTS
    assert ANSWERS[(e, "hold")].effect(_answer(e, "hold")) is SideEffect.KEEPS
    assert ANSWERS[(e, "withdraw")].effect(_answer(e, "withdraw")) is SideEffect.REMOVES
    assert (
        ANSWERS[(e, "correct")].effect(_answer(e, "correct", change="# x"))
        is SideEffect.REPLACES
    )
    assert _kind("patch").owes_change is True
    assert _kind("hold").owes_change is False


def test_the_composition_answers():
    c = Question.COMPOSITION
    assert ANSWERS[(c, "clean")].effect(_answer(c, "clean")) is SideEffect.ACCEPTS
    assert ANSWERS[(c, "withdraw")].effect(_answer(c, "withdraw")) is SideEffect.REMOVES
    deferring = _answer(c, "query", claim={"shape": "outside-my-role"})
    human = _answer(c, "query", claim={"shape": "human-review-necessary"})
    assert ANSWERS[(c, "query")].effect(deferring) is SideEffect.DEFERS
    assert ANSWERS[(c, "query")].effect(human) is SideEffect.HUMAN_QUERY
    assert (
        ANSWERS[(c, "correct")].effect(_answer(c, "correct", change="# x"))
        is SideEffect.REPLACES
    )
    got, why = read_answer(
        "m.py@b1",
        {
            "address": "m.py@b1",
            "question": "composition",
            "instruction": "withdraw",
            "reason": "stepping back",
        },
    )
    assert why == [] and got is not None and got.name == "withdraw"


def test_the_placement_answers():
    """`decision-log.md Process: #195` item 6: a move's placement is a question
    of its own, and its four answers act on the move, not on a side."""
    p = Question.PLACEMENT
    assert ANSWERS[(p, "agree")].effect(_answer(p, "agree")) is PlacementEffect.ACCEPTS
    assert ANSWERS[(p, "stet")].effect(_answer(p, "stet")) is PlacementEffect.CONTESTS
    assert (
        ANSWERS[(p, "withdraw")].effect(_answer(p, "withdraw"))
        is PlacementEffect.REMOVES
    )
    deferring = _answer(p, "query", claim={"shape": "outside-my-role"})
    human = _answer(p, "query", claim={"shape": "human-review-necessary"})
    assert ANSWERS[(p, "query")].effect(deferring) is PlacementEffect.DEFERS
    assert ANSWERS[(p, "query")].effect(human) is PlacementEffect.HUMAN_QUERY
    # A placement answer is about where the paragraph goes; none rewrites it.
    assert not any(_kind(name).owes_change for asked, name in ANSWERS if asked is p)
    assert {name for asked, name in ANSWERS if asked is p} == {
        "agree",
        "stet",
        "withdraw",
        "query",
    }


def test_a_placement_answer_is_read_against_its_question():
    got, why = read_answer(
        "m.py@b1",
        {
            "address": "m.py@b1",
            "question": "placement",
            "instruction": "stet",
            "reason": "r",
        },
    )
    assert why == [] and got is not None and got.name == "stet"
    for name in ("hold", "correct", "patch", "clean"):
        got, why = read_answer(
            "m.py@b1",
            {
                "address": "m.py@b1",
                "question": "placement",
                "instruction": name,
                "reason": "r",
            },
        )
        assert got is None and "not an answer to a placement" in why[0], name
    for question in ("escalation", "composition"):
        got, why = read_answer(
            "m.py@b1",
            {
                "address": "m.py@b1",
                "question": question,
                "instruction": "stet",
                "reason": "r",
            },
        )
        assert got is None and "not an answer to" in why[0], question


def test_an_answer_is_read_against_its_question():
    got, why = read_answer(
        "m.py@b1",
        {
            "address": "m.py@b1",
            "question": "escalation",
            "instruction": "hold",
            "reason": "r",
        },
    )
    assert why == [] and got is not None and got.name == "hold"
    got, why = read_answer(
        "m.py@b1",
        {
            "address": "m.py@b1",
            "question": "escalation",
            "instruction": "clean",
            "reason": "r",
        },
    )
    assert got is None and "not an answer to an escalation" in why[0]
    got, why = read_answer(
        "m.py@b1",
        {
            "address": "m.py@b1",
            "question": "escalation",
            "instruction": "correct",
            "reason": "r",
        },
    )
    assert got is None and "needs a `change`" in why[0]


def test_a_query_answer_with_no_shape_is_refused_rather_than_read_as_deferring():
    """The query row reads `claim.shape` to tell a place held for a person
    from a role standing aside, and a missing key fell to the second -- the
    difference between a review that stops for someone and one that does not.

    ! ASKED OF BOTH QUESTIONS, since the row is what carries the keys: a
    `query` answers a composition alone, so the escalation half is that it is
    not an answer there at all.
    """
    c = Question.COMPOSITION
    for claim in ({}, {"shape": ""}, {"attempted": "read it", "settles": "the chief"}):
        got, why = read_answer(
            "m.py@b1",
            {
                "address": "m.py@b1",
                "question": str(c),
                "instruction": "query",
                "reason": "r",
                "claim": claim,
            },
        )
        assert got is None, claim
        assert any("needs `claim.shape`" in one for one in why), why
    got, why = read_answer(
        "m.py@b1",
        {
            "address": "m.py@b1",
            "question": str(c),
            "instruction": "query",
            "reason": "r",
            "claim": {
                "shape": "outside-my-role",
                "attempted": "read it",
                "settles": "the chief",
            },
        },
    )
    assert why == [] and got is not None
    assert ANSWERS[(c, "query")].effect(got) is SideEffect.DEFERS
    got, why = read_answer(
        "m.py@b1",
        {
            "address": "m.py@b1",
            "question": "escalation",
            "instruction": "query",
            "reason": "r",
            "claim": {"shape": "outside-my-role"},
        },
    )
    assert got is None and "not an answer to an escalation" in why[0]


@pytest.mark.parametrize("question", ["composition", "placement"])
def test_a_query_answer_whose_shape_is_not_one_of_the_three_is_refused(question):
    """A mistyped `human-review-necessary` would otherwise read as deferring --
    a place nobody waits on -- instead of going to the author. Refused as a
    query mark's shape is, in the same words, so a query effect only ever
    sees one of the three."""
    entry = {
        "address": "m.py@b1",
        "question": question,
        "instruction": "query",
        "reason": "r",
        "claim": {"shape": "human-review", "attempted": "a", "settles": "s"},
    }
    got, why = read_answer("m.py@b1", entry)
    assert got is None
    assert why == [
        "m.py@b1: query needs `claim.shape` to be one of outside-my-role,"
        " unable-to-determine, human-review-necessary"
    ]


def test_a_placement_and_a_composition_at_one_origin_are_two_answers(tmp_path):
    """Review Focus 1: both are asked of one role at one address in one turn."""
    from comment_review.flows.answers import answers_of, slot_key

    sent = {
        "m.py@b1": {"question": "composition", "anchor": "x = 1"},
        slot_key({"address": "m.py@b1", "to": "m.py@b5"}): {
            "question": "placement",
            "anchor": "x = 1",
        },
    }
    (tmp_path / "m.py").write_text("x = 1\n")
    returned = [
        {
            "address": "m.py@b1",
            "instruction": "clean",
            "reason": "r",
            "sources": [{"cite": "m.py:1", "verbatim": "x = 1"}],
        },
        {"address": "m.py@b1", "to": "m.py@b5", "instruction": "agree", "reason": "r"},
    ]
    got, problems = answers_of("b", sent, returned, lambda a: "not sent", tmp_path, {})
    assert problems == []
    assert got["m.py@b1"].name == "clean"
    assert got["m.py@b1 -> m.py@b5"].name == "agree"


@pytest.mark.parametrize(
    "field,mutate",
    [
        ("address", lambda e: e.__setitem__("address", "m.py@b1\ud83d")),
        ("anchor", lambda e: e.__setitem__("anchor", "x = \ud83d")),
        ("reason", lambda e: e.__setitem__("reason", "why\ud83d")),
        ("change", lambda e: e.__setitem__("change", "# caf\ud83d")),
        ("claim.attempted", lambda e: e["claim"].__setitem__("attempted", "a\ud83d")),
        (
            "cite",
            lambda e: e["sources"][0].__setitem__("cite", "m.py:1\ud83d"),
        ),
        (
            "verbatim",
            lambda e: e["sources"][0].__setitem__("verbatim", "x = \ud83d"),
        ),
        (
            "ran",
            lambda e: e["sources"][0].__setitem__("ran", "pytest\ud83d"),
        ),
    ],
)
def test_read_answer_refuses_lone_surrogate(field, mutate):
    entry = {
        "address": "m.py@b1",
        "anchor": "x = 1",
        "question": "composition",
        "instruction": "query" if field == "claim.attempted" else "patch",
        "reason": "r",
        "change": "# caf",
        "claim": (
            {
                "shape": "human-review-necessary",
                "attempted": "read it",
                "settles": "author",
            }
            if field == "claim.attempted"
            else {}
        ),
        "sources": [{"cite": "m.py:1", "verbatim": "x = 1"}],
    }
    mutate(entry)
    got, why = read_answer("m.py@b1", entry)
    assert got is None
    assert any(f"`{field}`" in one and "surrogate" in one for one in why), why


#: The paragraph a composition slot asks about, and two sources that resolve
#: against the `m.py` `_several_at_one_slot` writes.
SLOT_TEXT = "# one\n# two\n# three"
FIRST = {"cite": "m.py:1", "verbatim": "x = 1"}
SECOND = {"cite": "m.py:2", "verbatim": "y = 2"}


def _several_at_one_slot(tmp_path, entries, slot=None):
    """`answers_of` over one role's entries, all at `m.py@b1`."""
    from comment_review.flows.answers import answers_of

    (tmp_path / "m.py").write_text("x = 1\ny = 2\n")
    sent = {
        "m.py@b1": slot
        or {"question": "composition", "anchor": "x = 1", "raw_text": SLOT_TEXT}
    }
    returned = [{"address": "m.py@b1", "reason": "r", **one} for one in entries]
    return answers_of("b", sent, returned, lambda a: "not sent", tmp_path, {})


def test_two_patches_to_different_sentences_compose_into_one_answer(tmp_path):
    """`decision-log.md Process: #308`: a role answers one slot twice, each
    answer mending its own sentence, and the slot takes both mends."""
    got, problems = _several_at_one_slot(
        tmp_path,
        [
            {
                "instruction": "patch",
                "change": "# ONE\n# two\n# three",
                "sources": [FIRST],
            },
            {
                "instruction": "patch",
                "change": "# one\n# two\n# THREE",
                "sources": [SECOND, FIRST],
            },
        ],
    )
    assert problems == []
    answer = got["m.py@b1"]
    assert answer.name == "patch"
    assert isinstance(answer, Rewrite)
    assert answer.change == "# ONE\n# two\n# THREE"
    assert answer.sources == (FIRST, SECOND)


def test_two_patches_to_two_sentences_of_one_line_compose_into_one_answer(tmp_path):
    slot = {
        "question": "composition",
        "anchor": "x = 1",
        "raw_text": "# Alpha: one. Beta: two.",
    }
    got, problems = _several_at_one_slot(
        tmp_path,
        [
            {
                "instruction": "patch",
                "change": "# Alpha: 1. Beta: two.",
                "sources": [FIRST],
            },
            {
                "instruction": "patch",
                "change": "# Alpha: one. Beta: 2.",
                "sources": [FIRST],
            },
        ],
        slot,
    )
    assert problems == []
    assert got["m.py@b1"].change == "# Alpha: 1. Beta: 2."


def test_a_correct_and_a_patch_compose_into_a_correct(tmp_path):
    got, problems = _several_at_one_slot(
        tmp_path,
        [
            {
                "instruction": "patch",
                "change": "# ONE\n# two\n# three",
                "sources": [FIRST],
            },
            {
                "instruction": "correct",
                "change": "# one\n# two\n# THREE",
                "sources": [SECOND],
            },
        ],
    )
    assert problems == []
    answer = got["m.py@b1"]
    assert answer.name == "correct"
    assert isinstance(answer, Rewrite) and answer.change == "# ONE\n# two\n# THREE"


def test_an_escalation_slot_composes_against_the_roles_own_side(tmp_path):
    """A single rewrite at an escalation replaces the role's side, so several
    are edits of that side. Against the place's text the two edits below
    would each span the line the side already changed, and meet."""
    side = "# one\n# TWO\n# three"
    slot = {
        "question": "escalation",
        "anchor": "x = 1",
        "raw_text": SLOT_TEXT,
        "sides": {"b": side, "c": "# one\n# dos\n# three"},
    }
    got, problems = _several_at_one_slot(
        tmp_path,
        [
            {
                "instruction": "patch",
                "change": "# ONE\n# TWO\n# three",
                "sources": [FIRST],
            },
            {
                "instruction": "patch",
                "change": "# one\n# TWO\n# THREE",
                "sources": [FIRST],
            },
        ],
        slot,
    )
    assert problems == []
    answer = got["m.py@b1"]
    assert isinstance(answer, Rewrite) and answer.change == "# ONE\n# TWO\n# THREE"


def test_two_rewrites_of_one_sentence_that_differ_are_refused(tmp_path):
    got, problems = _several_at_one_slot(
        tmp_path,
        [
            {
                "instruction": "patch",
                "change": "# one\n# TWO\n# three",
                "sources": [FIRST],
            },
            {
                "instruction": "patch",
                "change": "# one\n# dos\n# three",
                "sources": [FIRST],
            },
        ],
    )
    assert got == {}
    assert [(one.role, one.address) for one in problems] == [("b", "m.py@b1")]
    assert "base lines 2-2 were edited by answer 1, answer 2" in problems[0].message


def test_a_clean_beside_a_rewrite_is_refused(tmp_path):
    got, problems = _several_at_one_slot(
        tmp_path,
        [
            {"instruction": "clean", "sources": [FIRST]},
            {
                "instruction": "patch",
                "change": "# ONE\n# two\n# three",
                "sources": [FIRST],
            },
        ],
    )
    assert got == {}
    assert [(one.role, one.address) for one in problems] == [("b", "m.py@b1")]
    assert "clean" in problems[0].message and "patch" in problems[0].message


def test_a_hold_beside_a_withdraw_is_refused(tmp_path):
    slot = {"question": "escalation", "anchor": "x = 1", "raw_text": SLOT_TEXT}
    got, problems = _several_at_one_slot(
        tmp_path, [{"instruction": "hold"}, {"instruction": "withdraw"}], slot
    )
    assert got == {}
    assert [(one.role, one.address) for one in problems] == [("b", "m.py@b1")]
    assert "hold" in problems[0].message and "withdraw" in problems[0].message


@pytest.mark.parametrize(
    ("first", "second"),
    [("agree", "stet"), ("withdraw", "agree"), ("stet", "withdraw")],
)
def test_contradicting_placement_answers_are_refused(tmp_path, first, second):
    from comment_review.flows.answers import answers_of, slot_key

    key = slot_key({"address": "m.py@b1", "to": "m.py@b5"})
    returned = [
        {"address": "m.py@b1", "to": "m.py@b5", "instruction": name, "reason": "r"}
        for name in (first, second)
    ]
    got, problems = answers_of(
        "b",
        {key: {"question": "placement", "anchor": "x = 1"}},
        returned,
        lambda a: "not sent",
        tmp_path,
        {},
    )
    assert got == {}
    assert [(one.role, one.address) for one in problems] == [("b", key)]


def test_two_identical_cleans_collapse_to_one_answer(tmp_path):
    got, problems = _several_at_one_slot(
        tmp_path,
        [
            {"instruction": "clean", "sources": [FIRST]},
            {"instruction": "clean", "sources": [FIRST]},
        ],
    )
    assert problems == []
    assert got["m.py@b1"].name == "clean"


def test_two_queries_with_different_claims_are_refused(tmp_path):
    """`decision-log.md Process: #309`: a repeat collapses only when it says
    what the first says; two queries naming different shapes contradict."""

    def query(shape):
        claim = {"shape": shape, "attempted": "read it", "settles": "the author"}
        return {"instruction": "query", "claim": claim}

    got, problems = _several_at_one_slot(
        tmp_path, [query("outside-my-role"), query("human-review-necessary")]
    )
    assert got == {}
    assert [(one.role, one.address) for one in problems] == [("b", "m.py@b1")]
    assert "query" in problems[0].message


def test_each_of_several_answers_is_checked_on_its_own(tmp_path):
    """A source that does not resolve refuses the slot even when another
    answer beside it cites one that does."""
    got, problems = _several_at_one_slot(
        tmp_path,
        [
            {
                "instruction": "patch",
                "change": "# one\n# two\n# THREE",
                "sources": [{"cite": "m.py:1", "verbatim": "nothing like it"}],
            },
            {
                "instruction": "patch",
                "change": "# ONE\n# two\n# three",
                "sources": [FIRST],
            },
        ],
    )
    assert got == {}
    assert problems and all(one.address == "m.py@b1" for one in problems)


def _rewrite_entry(question: str, name: str, sources: list) -> dict:
    return {
        "address": "m.py@b1",
        "question": question,
        "instruction": name,
        "reason": "r",
        "change": "# x",
        "sources": sources,
    }


@pytest.mark.parametrize(
    ("question", "name"),
    [
        ("escalation", "correct"),
        ("composition", "correct"),
        ("escalation", "patch"),
        ("composition", "patch"),
        ("composition", "clean"),
    ],
)
def test_an_answer_with_no_source_is_refused(question, name):
    """A `correct`, `patch` or `clean` answer owes sources, as its mark does."""
    entry = _rewrite_entry(question, name, [])
    if name == "clean":
        entry.pop("change")
    got, why = read_answer("m.py@b1", entry)
    assert got is None
    assert why == [f"m.py@b1: {name} needs at least one source"]
    cited = [{"cite": "m.py:1", "verbatim": "x = 1"}]
    valid = _rewrite_entry(question, name, cited)
    if name == "clean":
        valid.pop("change")
    got, why = read_answer("m.py@b1", valid)
    assert why == [] and got is not None


@pytest.mark.parametrize(
    "claim", [None, {}, {"side": ""}, {"side": "   "}, {"side": 1}]
)
def test_escalation_agree_requires_claim_side(claim):
    entry: dict[str, Any] = {
        "address": "m.py@b1",
        "anchor": "x = 1",
        "question": "escalation",
        "instruction": "agree",
        "reason": "adopts their text",
    }
    if claim is not None:
        entry["claim"] = claim
    got, why = read_answer("m.py@b1", entry)
    assert got is None
    assert why == ["m.py@b1: agree needs `claim.side`"]


def test_escalation_agree_refuses_lone_surrogate_side():
    got, why = read_answer(
        "m.py@b1",
        {
            "address": "m.py@b1",
            "anchor": "x = 1",
            "question": "escalation",
            "instruction": "agree",
            "reason": "adopts their text",
            "claim": {"side": "b\ud83d"},
        },
    )
    assert got is None
    assert any("`claim.side`" in one and "surrogate" in one for one in why), why


def test_answers_of_refuses_escalation_agree_naming_unknown_side(tmp_path):
    slot = Slot(
        "m.py@b1",
        "x = 1",
        "escalation",
        raw_text="# a",
        sides={"block-context": "# b", "function-context": "# c"},
    )
    bad = [
        {
            "address": "m.py@b1",
            "instruction": "agree",
            "reason": "adopts",
            "claim": {"side": "module-context"},
        }
    ]
    got, problems = answers_of(
        "block-context", {"m.py@b1": slot}, bad, lambda a: "not sent", tmp_path, {}
    )
    assert got == {}
    assert [one.message for one in problems] == [
        "'module-context' is not one of the sides in this slot"
        " (block-context, function-context)"
    ]
    good = [
        {
            "address": "m.py@b1",
            "instruction": "agree",
            "reason": "adopts",
            "claim": {"side": "function-context"},
        }
    ]
    got, problems = answers_of(
        "block-context", {"m.py@b1": slot}, good, lambda a: "not sent", tmp_path, {}
    )
    assert problems == []
    assert got["m.py@b1"].serialize()["claim"] == {"side": "function-context"}


def test_two_escalation_agrees_with_different_sides_are_refused(tmp_path):
    slot = {
        "question": "escalation",
        "anchor": "x = 1",
        "raw_text": SLOT_TEXT,
        "sides": {"b": "# one\n# TWO\n# three", "c": "# one\n# dos\n# three"},
    }
    got, problems = _several_at_one_slot(
        tmp_path,
        [
            {"instruction": "agree", "claim": {"side": "b"}},
            {"instruction": "agree", "claim": {"side": "c"}},
        ],
        slot,
    )
    assert got == {}
    assert [(one.role, one.address) for one in problems] == [("b", "m.py@b1")]
    assert "agree" in problems[0].message


def test_slot_includes_diff3_only_when_non_empty():
    plain = Slot("m.py@b1", "x = 1", "composition", raw_text="# a", sides={"a": "# a"})
    assert "diff3" not in plain.answer_context()
    assert "diff3" not in plain.serialize({"root": "."})
    rendered = "<<<<<<< conflict\n||||||| base\n# a\n======= b\n# b\n>>>>>>> end\n"
    contested = Slot(
        "m.py@b1",
        "x = 1",
        "escalation",
        raw_text="# a",
        sides={"b": "# b"},
        diff3=rendered,
    )
    assert contested.answer_context()["diff3"] == rendered
    assert contested.serialize({"root": "."})["diff3"] == rendered


def test_batch_slots_of_reads_only_dict_mapping_to_list():
    batch = {"block-context": [{"address": "m.py@b1"}], "bad": "not a list"}
    assert batch_slots_of(batch, "block-context") == [{"address": "m.py@b1"}]
    assert batch_slots_of(batch, "bad") == []
    assert batch_slots_of(batch, "missing") == []
    assert batch_slots_of([{"address": "m.py@b1"}], "block-context") == []


@pytest.mark.parametrize(
    "loaded",
    [
        [{"address": "m.py@b1"}],
        {"address": "m.py@b1", "instruction": "hold"},
        {"other-role": []},
        {"block-context": [], "other-role": []},
        {"block-context": "not a list"},
        {"block-context": ["not an object"]},
    ],
)
def test_returned_slots_of_refuses_every_non_strict_envelope(loaded):
    entries, err = returned_slots_of(loaded, "block-context")
    assert entries is None
    assert err


def test_returned_slots_of_accepts_strict_single_key_envelope():
    entries, err = returned_slots_of(
        {"block-context": [{"address": "m.py@b1", "instruction": "hold"}]},
        "block-context",
    )
    assert err == ""
    assert entries == [{"address": "m.py@b1", "instruction": "hold"}]
    empty, err = returned_slots_of({"block-context": []}, "block-context")
    assert err == "" and empty == []


def test_shard_batches_routes_by_origin_then_destination_then_first_shard():
    from types import SimpleNamespace

    copies = [
        SimpleNamespace(
            role="block-context", sheets=(SimpleNamespace(path="pkg/a.py"),)
        ),
        SimpleNamespace(
            role="block-context", sheets=(SimpleNamespace(path="pkg/b.py"),)
        ),
        SimpleNamespace(
            role="function-context",
            sheets=(SimpleNamespace(path="pkg/a.py"), SimpleNamespace(path="pkg/b.py")),
        ),
    ]
    batch = {
        "block-context": [
            {"address": "pkg:a.py@b1"},
            {"address": "pkg:b.py@b1"},
            {"address": "pkg:c.py@b1", "to": "pkg:b.py@b2"},
            {"address": "pkg:z.py@b1"},
            {"address": ""},
        ],
        "function-context": [{"address": "pkg:a.py@b1"}],
    }
    sharded = shard_batches(batch, copies)
    assert sharded == [
        (
            "block-context",
            1,
            2,
            [
                {"address": "pkg:a.py@b1"},
                {"address": "pkg:z.py@b1"},
                {"address": ""},
            ],
        ),
        (
            "block-context",
            2,
            2,
            [
                {"address": "pkg:b.py@b1"},
                {"address": "pkg:c.py@b1", "to": "pkg:b.py@b2"},
            ],
        ),
    ]


def test_slot_carries_wrap_width_and_one_answer_composes_with_it(tmp_path):
    base = (
        "# Keep the retry queue ordered across worker restarts"
        " and transient failures.\n"
    )
    edit_a = (
        "# Hold the retry queue ordered across worker restarts"
        " and transient failures.\n"
    )
    edit_b = (
        "# Keep the retry queue ordered across worker restarts"
        " and transient timeouts.\n"
    )
    assert 72 < len(base.rstrip("\n")) < 88
    slot = Slot(
        "m.py@b1",
        "x = 1",
        "composition",
        raw_text=base,
        sides={"a": base},
        wrap_width=72,
    )
    assert slot.answer_context()["wrap_width"] == 72
    assert slot.serialize({"root": "."})["wrap_width"] == 72

    got_72, problems = _several_at_one_slot(
        tmp_path,
        [
            {"instruction": "patch", "change": edit_a, "sources": [FIRST]},
            {"instruction": "patch", "change": edit_b, "sources": [FIRST]},
        ],
        slot.answer_context(),
    )
    assert problems == []
    wrapped = got_72["m.py@b1"].serialize()["change"]
    assert len(wrapped.splitlines()) == 2
    assert all(len(line) <= 72 for line in wrapped.splitlines())

    got_88, problems = _several_at_one_slot(
        tmp_path,
        [
            {"instruction": "patch", "change": edit_a, "sources": [FIRST]},
            {"instruction": "patch", "change": edit_b, "sources": [FIRST]},
        ],
        {**slot.answer_context(), "wrap_width": 88},
    )
    assert problems == []
    single = got_88["m.py@b1"].serialize()["change"]
    assert single.splitlines() == [
        "# Hold the retry queue ordered across worker restarts and transient timeouts."
    ]


def test_read_answer_refuses_unknown_keys_bad_claim_to_and_unowed_change():
    base_hold = {
        "address": "m.py@b1",
        "question": "escalation",
        "instruction": "hold",
        "reason": "r",
    }
    got, why = read_answer("m.py@b1", {**base_hold, "bogus": 1})
    assert got is None and any("bogus" in one for one in why), why

    got, why = read_answer("m.py@b1", {**base_hold, "claim": "bad"})
    assert got is None and any("claim" in one for one in why), why

    got, why = read_answer("m.py@b1", {**base_hold, "claim": {"side": "a"}})
    assert got is None and any("side" in one for one in why), why

    got, why = read_answer("m.py@b1", {**base_hold, "to": "m.py@b2"})
    assert got is None and any("to" in one for one in why), why

    got, why = read_answer("m.py@b1", {**base_hold, "change": "# edited"})
    assert got is None and any("change" in one for one in why), why

    placement_agree = {
        "address": "m.py@b1",
        "question": "placement",
        "instruction": "agree",
        "reason": "fits",
        "claim": {"side": "b"},
    }
    got, why = read_answer("m.py@b1", placement_agree)
    assert got is None and any("side" in one for one in why), why


@pytest.mark.parametrize("instruction", ["correct", "patch"])
def test_read_answer_refuses_rewrites_on_f_series(instruction):
    entry = {
        "address": "m.py@f0",
        "question": "escalation",
        "instruction": instruction,
        "reason": "r",
        "change": "# updated",
        "sources": [FIRST],
    }
    got, why = read_answer("m.py@f0", entry)
    assert got is None and any("f place" in one for one in why), why


def test_answers_of_refuses_instruction_outside_slot_admits(tmp_path):
    (tmp_path / "m.py").write_text("x = 1\n", encoding="utf-8")
    slot = Slot(
        "m.py@b1",
        "x = 1",
        "composition",
        raw_text="# a",
        sides={"compact": "# b"},
        admits=("patch", "drop", "clean", "query"),
    )
    assert slot.answer_context()["admits"] == ["patch", "drop", "clean", "query"]
    bad = [
        {
            "address": "m.py@b1",
            "instruction": "correct",
            "reason": "rewrite",
            "change": "# c",
            "sources": [{"cite": "m.py:1", "verbatim": "x = 1"}],
        }
    ]
    got, problems = answers_of(
        "compact", {"m.py@b1": slot}, bad, lambda a: "not sent", tmp_path, {}
    )
    assert got == {}
    assert problems and "correct" in problems[0].message, problems


def test_answers_of_refuses_non_ownership_placement_redirect_to_f(tmp_path):
    (tmp_path / "m.py").write_text("x = 1\n", encoding="utf-8")
    sent = {
        "m.py@b1 -> m.py@b2": Slot(
            "m.py@b1",
            "x = 1",
            "placement",
            to="m.py@b2",
        )
    }
    returned = [
        {
            "address": "m.py@b1",
            "to": "m.py@f0",
            "instruction": "agree",
            "reason": "redirect",
        }
    ]
    got, problems = answers_of(
        "block-context", sent, returned, lambda _: "not sent", tmp_path, {}
    )
    assert got == {}
    assert any(
        "only ownership-context may redirect a placement to an f destination (m.py@f0)"
        in one.message
        for one in problems
    ), problems


def test_answers_of_strips_only_echoed_slot_metadata_and_fails_closed_admits(tmp_path):
    (tmp_path / "m.py").write_text("x = 1\n", encoding="utf-8")
    slot = Slot(
        "m.py@b1",
        "x = 1",
        "escalation",
        raw_text="# original",
        sides={"block-context": "# a", "function-context": "# b"},
    )
    echoed = [
        {
            **slot.serialize({"root": str(tmp_path)}),
            "instruction": "hold",
            "reason": "keep",
        }
    ]
    got, problems = answers_of(
        "block-context", {"m.py@b1": slot}, echoed, lambda _: "not sent", tmp_path, {}
    )
    assert problems == [] and "m.py@b1" in got

    stray_raw = [
        {
            "address": "m.py@b1",
            "instruction": "hold",
            "reason": "keep",
            "raw_text": "# mistaken",
        }
    ]
    got, problems = answers_of(
        "block-context",
        {"m.py@b1": slot},
        stray_raw,
        lambda _: "not sent",
        tmp_path,
        {},
    )
    assert got == {}
    assert any("raw_text" in one.message for one in problems), problems

    malformed_admits_slot = {**slot.answer_context(), "admits": "patch"}
    got, problems = answers_of(
        "block-context",
        {"m.py@b1": malformed_admits_slot},
        [{"address": "m.py@b1", "instruction": "hold", "reason": "keep"}],
        lambda _: "not sent",
        tmp_path,
        {},
    )
    assert got == {}
    assert any("admits" in one.message and "list" in one.message for one in problems), (
        problems
    )


def test_rewrite_refuses_anchor_line_in_change():
    got, why = read_answer(
        "m.py@b1 turn 1 block-context",
        {
            "address": "m.py@b1",
            "anchor": "v0 = 0",
            "question": "composition",
            "instruction": "patch",
            "reason": "fix",
            "sources": [{"cite": "m.py:1", "verbatim": "v0 = 0"}],
            "change": "# updated\nv0 = 0\n",
        },
    )
    assert got is None
    assert any("anchor's own line of code" in one for one in why), why

    sentinel, sentinel_why = read_answer(
        "m.py@a0 turn 1 block-context",
        {
            "address": "m.py@a0",
            "anchor": "<module>",
            "question": "composition",
            "instruction": "patch",
            "reason": "fix",
            "sources": [{"cite": "m.py:1", "verbatim": '"""old"""'}],
            "change": '"""Describes <module> behavior."""\n',
        },
    )
    assert sentinel is not None and sentinel_why == []


def test_answers_of_rejects_mismatched_echoed_anchor_and_uses_slot_anchor(tmp_path):
    (tmp_path / "m.py").write_text("v0 = 0\n", encoding="utf-8")
    slot = Slot("m.py@b1", "v0 = 0", "composition", raw_text="# old")
    src = [{"cite": "m.py:1", "verbatim": "v0 = 0"}]

    spoofed = [
        {
            "address": "m.py@b1",
            "anchor": "<module>",
            "instruction": "patch",
            "reason": "fix",
            "sources": src,
            "change": "# updated\nv0 = 0\n",
        }
    ]
    got, problems = answers_of(
        "block-context", {"m.py@b1": slot}, spoofed, lambda _: "not sent", tmp_path, {}
    )
    assert got == {}
    assert any(
        "anchor" in one.message and "does not match" in one.message for one in problems
    ), problems

    for omitted in ({}, {"anchor": ""}, {"anchor": None}):
        entry = {
            "address": "m.py@b1",
            **omitted,
            "instruction": "patch",
            "reason": "fix",
            "sources": src,
            "change": "# updated\nv0 = 0\n",
        }
        got, problems = answers_of(
            "block-context",
            {"m.py@b1": slot},
            [entry],
            lambda _: "not sent",
            tmp_path,
            {},
        )
        assert got == {}
        assert any("anchor's own line of code" in one.message for one in problems), (
            problems
        )

    empty_slot = Slot("m.py@a0", "", "composition", raw_text='"""old"""')
    got, problems = answers_of(
        "block-context",
        {"m.py@a0": empty_slot},
        [
            {
                "address": "m.py@a0",
                "anchor": "<module>",
                "instruction": "patch",
                "reason": "fix",
                "sources": src,
                "change": '"""new"""\n',
            }
        ],
        lambda _: "not sent",
        tmp_path,
        {},
    )
    assert got == {}
    assert any(
        "anchor" in one.message and "does not match" in one.message for one in problems
    ), problems

    matching = [
        {
            "address": "m.py@b1",
            "anchor": "v0 = 0",
            "instruction": "patch",
            "reason": "fix",
            "sources": src,
            "change": "# updated\n",
        }
    ]
    got, problems = answers_of(
        "block-context", {"m.py@b1": slot}, matching, lambda _: "not sent", tmp_path, {}
    )
    assert problems == []
    assert got["m.py@b1"].anchor == "v0 = 0"


def test_answers_of_refuses_unsent_untouched_template_unless_flagged(tmp_path):
    (tmp_path / "m.py").write_text("x = 1\n", encoding="utf-8")
    sent = {"m.py@b1": Slot("m.py@b1", "x = 1", "composition", raw_text="# a")}
    returned = [
        {
            "address": "m.py@b1",
            "instruction": "clean",
            "reason": "fine",
            "sources": [{"cite": "m.py:1", "verbatim": "x = 1"}],
        },
        {"address": "m.py@b99", "instruction": None},
    ]

    got, problems = answers_of(
        "block-context", sent, returned, lambda a: f"unsent {a}", tmp_path, {}
    )
    assert any(
        one.address == "m.py@b99" and one.message == "unsent m.py@b99"
        for one in problems
    ), problems
    assert "m.py@b1" in got

    got_allowed, problems_allowed = answers_of(
        "block-context",
        sent,
        returned,
        lambda a: f"unsent {a}",
        tmp_path,
        {},
        allow_unsent_templates=True,
    )
    assert problems_allowed == []
    assert "m.py@b1" in got_allowed

    with_data = [
        returned[0],
        {"address": "m.py@b99", "instruction": None, "reason": "stray"},
    ]
    _got_data, problems_data = answers_of(
        "block-context",
        sent,
        with_data,
        lambda a: f"unsent {a}",
        tmp_path,
        {},
        allow_unsent_templates=True,
    )
    assert any(
        one.address == "m.py@b99" and one.message == "unsent m.py@b99"
        for one in problems_data
    ), problems_data
