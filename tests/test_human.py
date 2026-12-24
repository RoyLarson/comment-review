"""Human questions: found before a fold, and the human's answers read back.

`decision-log.md Process: #197` and `#198`.
"""

import hashlib
from pathlib import Path

import pytest
from helpers import (
    a_binder_over,
    a_clean,
    a_correct_setting,
    a_move,
    a_query,
    a_real_binder_over,
    a_source,
    a_typed_answer,
    a_typed_ruling,
    an_add,
    copies_over,
    returned,
)

from comment_review.binder.binder import bind
from comment_review.binder.page import Page
from comment_review.commands import report
from comment_review.desk import report as events
from comment_review.desk.collator import Problem
from comment_review.desk.marks.table import INSTRUCTIONS, Row
from comment_review.desk.proof.answer import Question
from comment_review.desk.proof.disposition import CHIEF
from comment_review.desk.proof.mark import Instruction, Shape, Touch
from comment_review.desk.proof.state import DECIDED
from comment_review.flows import human as human_flow
from comment_review.flows.bus import (
    AnswersReturned,
    CopiesReturned,
    DispositionsWritten,
    handle,
)
from comment_review.flows.human import (
    HumanAnswer,
    HumanQuery,
    answered,
    corrections_in_answers,
    corrections_in_rulings,
    corrections_to_matter,
    queries_in_answers,
    queries_in_copies,
    read_answers,
)
from comment_review.flows.page_for import page_of

BASE = "# one\n# two\n# three"


def _copies(tmp_path, by_role):
    binder = a_real_binder_over(tmp_path / "repo", {"m.py@b1": BASE, "m.py@b2": BASE})
    return [returned(wire) for wire in copies_over(binder, by_role)]


def _answer(
    name,
    shape="",
    question=Question.COMPOSITION,
    at="m.py@b1",
    settles="the author",
    change="",
    reason="why",
):
    claim = (
        {"shape": shape, "attempted": "read it", "settles": settles} if shape else {}
    )
    return a_typed_answer(
        address=at,
        anchor="v0 = 0",
        question=question,
        name=name,
        reason=reason,
        change=change,
        claim=claim,
    )


def test_a_human_review_query_in_a_copy_is_found_with_its_role_and_place(tmp_path):
    copies = _copies(
        tmp_path,
        {
            "block-context": {
                "m.py@b1": a_query("m.py@b1", Shape.HUMAN_REVIEW_NECESSARY),
                "m.py@b2": a_clean("m.py@b2"),
            },
            "module-context": {
                "m.py@b1": a_clean("m.py@b1"),
                "m.py@b2": a_clean("m.py@b2"),
            },
        },
    )
    got = queries_in_copies(copies)
    assert [(q.role, q.at) for q in got] == [("block-context", "m.py@b1")]
    assert got[0].question  # the query's own reason


def test_a_deferring_query_is_not_a_human_question(tmp_path):
    """Review Focus 5."""
    copies = _copies(
        tmp_path,
        {
            "block-context": {
                "m.py@b1": a_query("m.py@b1", Shape.OUTSIDE_MY_ROLE),
                "m.py@b2": a_query("m.py@b2", Shape.UNABLE_TO_DETERMINE),
            }
        },
    )
    assert queries_in_copies(copies) == []


def test_a_human_review_answer_is_found_under_its_slot_key():
    given = {
        "module-context": {
            "m.py@b1": _answer("clean"),
            "m.py@b1 -> m.py@b5": _answer(
                "query", "human-review-necessary", Question.PLACEMENT
            ),
        },
        "block-context": {"m.py@b2": _answer("query", "outside-my-role", at="m.py@b2")},
    }
    got = queries_in_answers(given)
    assert got == [HumanQuery("module-context", "m.py@b1 -> m.py@b5", "why")]


def test_an_answers_file_reads_one_section_per_query():
    text = (
        '[[answer]]\nrole = "block-context"\nat = "m.py@b1"\n'
        'question = "Is this still true?"\nanswer = "Yes, keep it."\n'
    )
    got, problems = read_answers(text, "human.toml")
    assert problems == []
    assert got == [
        HumanAnswer("block-context", "m.py@b1", "Is this still true?", "Yes, keep it.")
    ]


def test_a_malformed_answers_file_is_named():
    """Review Focus 3."""
    _got, why = read_answers("[[answer\n", "human.toml")
    assert why and why[0].startswith("human.toml: not TOML")
    _got, why = read_answers('answer = "x"\n', "human.toml")
    assert why == ["human.toml: `answer` must be an array of tables, [[answer]]"]
    _got, why = read_answers(
        '[[answer]]\nrole = "block-context"\nat = "m.py@b1"\nquestion = "q"\n',
        "human.toml",
    )
    assert why == ["human.toml: answer 1 needs answer"]


@pytest.mark.parametrize("text", ["", '[[answers]]\nrole = "block-context"\n'])
def test_a_file_with_no_answer_table_is_refused(text):
    got, why = read_answers(text, "human.toml")
    assert got == []
    assert why == ["human.toml: holds no [[answer]] table"]


def test_each_query_is_paired_with_its_own_roles_answer():
    """Review Focus 2: a section for a role that did not ask is not an error."""
    queries = [
        HumanQuery("block-context", "m.py@b1", "q1"),
        HumanQuery("chief", "m.py@b2", "q2"),
    ]
    answers = [
        HumanAnswer("block-context", "m.py@b1", "q1", "a1"),
        HumanAnswer("module-context", "m.py@b1", "q1", "not this role's"),
    ]
    got = answered(queries, answers)
    assert [(q.at, a.answer if a else None) for q, a in got] == [
        ("m.py@b1", "a1"),
        ("m.py@b2", None),
    ]


def test_an_answer_to_another_question_at_the_place_leaves_the_query_open():
    """An answer settles the query whose role, place and question it names; one
    recorded for an earlier question there answers nothing new."""
    queries = [HumanQuery("block-context", "m.py@b1", "the new question")]
    answers = [HumanAnswer("block-context", "m.py@b1", "the old question", "old")]
    assert answered(queries, answers) == [(queries[0], None)]


def test_answers_to_distinct_questions_at_one_place_each_find_their_query():
    queries = [
        HumanQuery("block-context", "m.py@b1", "q1"),
        HumanQuery("block-context", "m.py@b1", "q2"),
    ]
    answers = [
        HumanAnswer("block-context", "m.py@b1", "q2", "a2"),
        HumanAnswer("block-context", "m.py@b1", "q1", "a1"),
    ]
    got = answered(queries, answers)
    assert [(q.question, a.answer if a else None) for q, a in got] == [
        ("q1", "a1"),
        ("q2", "a2"),
    ]


def _section(question, answer):
    return (
        f'[[answer]]\nrole = "block-context"\nat = "m.py@b1"\n'
        f'question = "{question}"\nanswer = "{answer}"\n'
    )


def test_two_answers_to_one_question_are_refused_by_name():
    text = _section("q", "yes") + _section("q", "no") + _section("other", "x")
    got, why = read_answers(text, "human.toml")
    assert why == [
        "human.toml: answer 2 answers block-context at m.py@b1 'q',"
        " which answer 1 already answers"
    ]
    assert got == [
        HumanAnswer("block-context", "m.py@b1", "q", "yes"),
        HumanAnswer("block-context", "m.py@b1", "other", "x"),
    ]


def test_a_move_into_the_matter_is_put_to_the_human_until_answered():
    """`decision-log.md Process: #274`, `#289`."""
    binder = a_binder_over({"m.py@b1": "# one", "m.py@b2": "# two"})
    wire = copies_over(
        binder,
        {
            "ownership-context": {
                "m.py@b1": a_move("m.py@b1", "m.py@f0"),
                "m.py@b2": a_clean("m.py@b2"),
            }
        },
    )[0]
    copies = [returned(wire)]
    approvals, declined = corrections_to_matter(copies, ())
    assert [q.at for q in approvals] == ["m.py@b1"]
    assert declined == []
    (asked,) = approvals
    assert "-> m.py@f0 [" in asked.question
    other = HumanAnswer("ownership-context", "m.py@b1", "another question", "yes")
    assert corrections_to_matter(copies, (other,)) == ([asked], [])
    yes = HumanAnswer("ownership-context", "m.py@b1", asked.question, "yes")
    assert corrections_to_matter(copies, (yes,)) == ([], [])


def test_corrections_to_matter_asks_row_places(monkeypatch):
    """`T3`: `corrections_to_matter` asks `Row.places` where a mark writes."""
    assert "MoveMark" not in vars(human_flow)
    binder = a_binder_over({"m.py@b1": "# one"})
    wire = copies_over(
        binder,
        {"block-context": {"m.py@b1": a_correct_setting("m.py@b1", "one", "# two")}},
    )[0]
    copies = [returned(wire)]
    assert corrections_to_matter(copies, ()) == ([], [])

    original = INSTRUCTIONS[Instruction.CORRECT]
    monkeypatch.setitem(
        INSTRUCTIONS,
        Instruction.CORRECT,
        Row(
            touches=(Touch.ORIGIN, Touch.DESTINATION),
            sets=original.sets,
            reads=original.reads,
            notes=original.notes,
            pairs=original.pairs,
        ),
    )
    monkeypatch.setattr(
        Row,
        "places",
        lambda self, mark: (
            (mark.address, Touch.ORIGIN),
            ("m.py@f0", Touch.DESTINATION),
        ),
    )
    approvals, declined = corrections_to_matter(copies, ())
    assert declined == []
    assert len(approvals) == 1
    assert "correct -> m.py@f0 [" in approvals[0].question


def test_changing_matter_mark_text_under_same_reason_invalidates_approval():
    """`T4`: editing `change` or `raw_text` changes the approval question."""
    binder = a_binder_over({"m.py@b1": "# one"})

    def copy_with(mark_entry):
        wire = copies_over(
            binder, {"ownership-context": {"m.py@b1": a_clean("m.py@b1")}}
        )[0]
        wire["sheets"][0]["marks"].append(mark_entry)
        return [returned(wire)]

    # 1. `correct` at an `f` place: changing `change` invalidates approval.
    v1 = copy_with(a_correct_setting("m.py@f0", "example", "# Version 1"))
    ([q1], _) = corrections_to_matter(v1, ())
    approved_v1 = (HumanAnswer(q1.role, q1.at, q1.question, "yes"),)
    assert corrections_to_matter(v1, approved_v1) == ([], [])

    v2 = copy_with(a_correct_setting("m.py@f0", "example", "# Version 2"))
    (pending, declined) = corrections_to_matter(v2, approved_v1)
    assert declined == []
    assert len(pending) == 1
    assert pending[0].question != q1.question

    # 2. `add` at an `f` place (`carries_raw_text`): changing `raw_text` invalidates.
    add1 = an_add("m.py@f0", reads="# Header one")
    c_add1 = copy_with(add1)
    ([qa1], _) = corrections_to_matter(c_add1, ())
    approved_add1 = (HumanAnswer(qa1.role, qa1.at, qa1.question, "yes"),)
    assert corrections_to_matter(c_add1, approved_add1) == ([], [])

    add2 = an_add("m.py@f0", reads="# Header two")
    (pending_add, _) = corrections_to_matter(copy_with(add2), approved_add1)
    assert len(pending_add) == 1
    assert pending_add[0].question != qa1.question

    # 3. `move` into an `f` place: changing origin `change` OR destination `raw_text`
    # invalidates prior approval.
    mv_base = [
        returned(
            copies_over(
                binder,
                {
                    "ownership-context": {
                        "m.py@b1": a_move(
                            "m.py@b1",
                            "m.py@f0",
                            change="# one",
                            reads="# Header\n# one",
                        )
                    }
                },
            )[0]
        )
    ]
    ([qm], _) = corrections_to_matter(mv_base, ())
    approved_mv = (HumanAnswer(qm.role, qm.at, qm.question, "yes"),)
    assert corrections_to_matter(mv_base, approved_mv) == ([], [])

    mv_dest_changed = [
        returned(
            copies_over(
                binder,
                {
                    "ownership-context": {
                        "m.py@b1": a_move(
                            "m.py@b1",
                            "m.py@f0",
                            change="# one",
                            reads="# Altered header\n# one",
                        )
                    }
                },
            )[0]
        )
    ]
    (pending_dest, _) = corrections_to_matter(mv_dest_changed, approved_mv)
    assert len(pending_dest) == 1

    mv_snip_changed = [
        returned(
            copies_over(
                binder,
                {
                    "ownership-context": {
                        "m.py@b1": a_move(
                            "m.py@b1",
                            "m.py@f0",
                            change="# one!",
                            reads="# Header\n# one",
                        )
                    }
                },
            )[0]
        )
    ]
    (pending_snip, _) = corrections_to_matter(mv_snip_changed, approved_mv)
    assert len(pending_snip) == 1


def test_changing_turn_answer_or_recast_matter_text_invalidates_approval():
    """`T4`: turn rewriting answers and chief recasts bind approval to text."""
    given_v1 = {
        "block-context": {
            "m.py@f0": _answer(
                "correct", at="m.py@f0", change="# Header v1", reason="stated"
            )
        }
    }
    ([qa1], declined) = corrections_in_answers(given_v1, ())
    assert declined == []
    approved_a1 = (HumanAnswer(qa1.role, qa1.at, qa1.question, "yes"),)
    assert corrections_in_answers(given_v1, approved_a1) == ([], [])

    given_v2 = {
        "block-context": {
            "m.py@f0": _answer(
                "correct", at="m.py@f0", change="# Header v2", reason="stated"
            )
        }
    }
    (pending_a2, declined_a2) = corrections_in_answers(given_v2, approved_a1)
    assert declined_a2 == []
    assert len(pending_a2) == 1
    assert pending_a2[0].question != qa1.question

    r1 = [
        a_typed_ruling(address="m.py@f0", name="recast", prose="# v1", reason="style")
    ]
    ([qr1], _) = corrections_in_rulings(r1, ())
    approved_r1 = (HumanAnswer(CHIEF, "m.py@f0", qr1.question, "yes"),)
    assert corrections_in_rulings(r1, approved_r1) == ([], [])

    r2 = [
        a_typed_ruling(address="m.py@f0", name="recast", prose="# v2", reason="style")
    ]
    (pending_r2, declined_r2) = corrections_in_rulings(r2, approved_r1)
    assert declined_r2 == []
    assert len(pending_r2) == 1
    assert pending_r2[0].question != qr1.question


@pytest.mark.parametrize(
    "word",
    [
        "yes",
        "YES!",
        "  y. ",
        "approve",
        "Approved!",
        "accept",
        "accepted.",
        "OK!",
    ],
)
def test_affirmative_answers_approve_matter_changes(word):
    """`T5`: affirmative answers clear the approval without reporting a refusal."""
    ruling = [
        a_typed_ruling(address="m.py@f0", name="recast", prose="# v1", reason="style")
    ]
    ([asked], _) = corrections_in_rulings(ruling, ())
    ans = HumanAnswer(CHIEF, "m.py@f0", asked.question, word)
    assert corrections_in_rulings(ruling, (ans,)) == ([], [])


@pytest.mark.parametrize("reply", ["no", "No.", "refused", "decline", "yes, change it"])
def test_non_affirmative_matter_answers_refuse_unwithdrawn_edits(reply):
    """`T5`: declining a matter edit refuses it instead of approving or re-asking."""
    binder = a_binder_over({"m.py@b1": "# one"})
    wire = copies_over(
        binder,
        {"ownership-context": {"m.py@b1": a_move("m.py@b1", "m.py@f0")}},
    )[0]
    copies = [returned(wire)]
    ([q_mark], _) = corrections_to_matter(copies, ())
    declined_mark = HumanAnswer(q_mark.role, q_mark.at, q_mark.question, reply)
    assert corrections_to_matter(copies, (declined_mark,)) == (
        [],
        [
            Problem(
                "ownership-context",
                "m.py@b1",
                f"the human declined this matter change ({reply!r}) -- withdraw it",
            )
        ],
    )

    given = {
        "block-context": {
            "m.py@f0": _answer(
                "correct", at="m.py@f0", change="# Header v1", reason="stated"
            )
        }
    }
    ([q_ans], _) = corrections_in_answers(given, ())
    declined_ans = HumanAnswer(q_ans.role, q_ans.at, q_ans.question, reply)
    assert corrections_in_answers(given, (declined_ans,)) == (
        [],
        [
            Problem(
                "block-context",
                "m.py@f0",
                f"the human declined this matter change ({reply!r}) -- withdraw it",
            )
        ],
    )

    rulings = [
        a_typed_ruling(address="m.py@f0", name="recast", prose="# v1", reason="style")
    ]
    ([q_rul], _) = corrections_in_rulings(rulings, ())
    declined_rul = HumanAnswer(q_rul.role, q_rul.at, q_rul.question, reply)
    assert corrections_in_rulings(rulings, (declined_rul,)) == (
        [],
        [
            Problem(
                CHIEF,
                "m.py@f0",
                f"the human declined this matter change ({reply!r}) -- withdraw it",
            )
        ],
    )


def test_declined_matter_edit_rolls_back_collate_turn_and_disposition_with_broken(
    tmp_path,
):
    """`T5`: `admit` and `bus` roll back with `BROKEN` (exit 1) when declined."""
    cited = "src/comment_review/desk/proof/mark.py"
    root = tmp_path / "repo"
    (root / cited).parent.mkdir(parents=True)
    (root / cited).write_bytes((Path(__file__).parents[1] / cited).read_bytes())
    licence = "# Licensed under the example terms."
    sample = "# Licensed under the sample terms."
    other = "# Licensed under the other terms."
    recast = "# Licensed under the stated terms."
    (root / "m.py").write_text(f"{licence}\n\n# one\nv0 = 0\n", encoding="utf-8")
    page = page_of(root / "m.py", rel="m.py")
    assert isinstance(page, Page)
    binder = bind([page], read_from={"root": str(root)})

    # 1. Collate (`CopiesReturned`): `answer = "no"` refuses with BROKEN (exit 1).
    wire = copies_over(binder, {"block-context": {"m.py@b0": a_clean("m.py@b0")}})[0]
    wire["sheets"][0]["marks"].append(a_correct_setting("m.py@f0", "example", sample))
    copies = [returned(wire)]
    ([q_copy], _) = corrections_to_matter(copies, ())
    no_copy = (HumanAnswer(q_copy.role, q_copy.at, q_copy.question, "no"),)
    out, res = handle(CopiesReturned("4c", copies, binder, root, None, no_copy))
    assert res is None
    assert report.code_for(out) == report.BROKEN
    assert any(
        isinstance(e, events.Refused)
        and any("declined this matter change ('no')" in r for r in e.reasons)
        for e in out
    )

    # 2. Turn (`AnswersReturned`): contested f0, rewriting answer declined -> BROKEN.
    wires = copies_over(
        binder,
        {
            role: {"m.py@b0": a_clean("m.py@b0")}
            for role in ("block-context", "function-context")
        },
    )
    wires[0]["sheets"][0]["marks"].append(
        a_correct_setting("m.py@f0", "example", sample)
    )
    wires[1]["sheets"][0]["marks"].append(
        a_correct_setting("m.py@f0", "example", other)
    )
    contested_copies = [returned(w) for w in wires]
    (qs_contested, _) = corrections_to_matter(contested_copies, ())
    yes_contested = tuple(
        HumanAnswer(q.role, q.at, q.question, "yes") for q in qs_contested
    )
    _, collated = handle(
        CopiesReturned("4c", contested_copies, binder, root, None, yes_contested)
    )
    assert collated is not None
    turn_payload = {
        "block-context": [
            {"address": "m.py@f0", "instruction": "hold", "reason": "mine stands"}
        ],
        "function-context": [
            {
                "address": "m.py@f0",
                "instruction": "correct",
                "reason": "stated",
                "change": recast,
                "sources": a_source(),
            }
        ],
    }
    paused_out, paused_res = handle(AnswersReturned(collated.proof, turn_payload, root))
    assert paused_res is None
    (turn_ask,) = [e for e in paused_out if isinstance(e, events.AsksTheHuman)]
    no_turn = (HumanAnswer(turn_ask.role, turn_ask.at, turn_ask.question, "no"),)
    out_turn, res_turn = handle(
        AnswersReturned(collated.proof, turn_payload, root, no_turn)
    )
    assert res_turn is None
    assert report.code_for(out_turn) == report.BROKEN

    # 3. Disposition (`DispositionsWritten`): chief recast declined -> BROKEN.
    withdrawn_payload = {
        "block-context": [
            {"address": "m.py@f0", "instruction": "hold", "reason": "mine stands"}
        ],
        "function-context": [
            {
                "address": "m.py@f0",
                "instruction": "withdraw",
                "reason": "withdrawing",
            }
        ],
    }
    _, settled = handle(AnswersReturned(collated.proof, withdrawn_payload, root))
    assert settled is not None
    assert {p.address: p.state for p in settled.proof.places}["m.py@f0"] in DECIDED
    ruling_payload = [
        {"address": "m.py@f0", "answer": "recast", "prose": recast, "reason": "sheet"}
    ]
    disp_paused, _ = handle(DispositionsWritten(settled.proof, ruling_payload))
    (disp_ask,) = [e for e in disp_paused if isinstance(e, events.AsksTheHuman)]
    no_disp = (HumanAnswer(disp_ask.role, disp_ask.at, disp_ask.question, "refused"),)
    out_disp, res_disp = handle(
        DispositionsWritten(settled.proof, ruling_payload, no_disp)
    )
    assert res_disp is None
    assert report.code_for(out_disp) == report.BROKEN


def _code_concern_query(
    address: str, reason: str, settles: str = "code concern"
) -> dict:
    mark = a_query(address, Shape.HUMAN_REVIEW_NECESSARY)
    mark["reason"] = reason
    mark["claim"]["settles"] = settles
    return mark


def test_code_concern_queries_are_detected_in_copies_and_answers(tmp_path):
    """`T2`: `settles == 'code concern'` marks `HumanQuery.code_concern`."""
    copies = _copies(
        tmp_path,
        {
            "block-context": {
                "m.py@b1": _code_concern_query(
                    "m.py@b1", "split helper", " Code Concern "
                ),
                "m.py@b2": a_query("m.py@b2", Shape.HUMAN_REVIEW_NECESSARY),
            }
        },
    )
    q1, q2 = queries_in_copies(copies)
    assert q1.code_concern is True
    assert q2.code_concern is False

    given = {
        "function-context": {
            "m.py@b1": _answer(
                "query",
                "human-review-necessary",
                at="m.py@b1",
                settles="code concern",
            ),
            "m.py@b2": _answer(
                "query",
                "human-review-necessary",
                at="m.py@b2",
                settles="the author",
            ),
        }
    }
    qa1, qa2 = queries_in_answers(given)
    assert qa1.code_concern is True
    assert qa2.code_concern is False


def test_one_answer_at_a_place_settles_every_roles_code_concern_there(tmp_path):
    """`T2`: multiple roles filing a code concern at one place share one answer."""
    copies = _copies(
        tmp_path,
        {
            "block-context": {
                "m.py@b1": _code_concern_query("m.py@b1", "helper does two jobs"),
                "m.py@b2": a_clean("m.py@b2"),
            },
            "function-context": {
                "m.py@b1": _code_concern_query("m.py@b1", "split this function"),
                "m.py@b2": a_clean("m.py@b2"),
            },
            "module-context": {
                "m.py@b1": _code_concern_query("m.py@b1", "module holds two subjects"),
                "m.py@b2": _code_concern_query("m.py@b2", "unanswered concern"),
            },
        },
    )
    queries = queries_in_copies(copies)
    assert len(queries) == 4

    # Answered once under `copy-chief` with composed question:
    chief_answer = [
        HumanAnswer("copy-chief", "m.py@b1", "composed code concern", "add a TODO")
    ]
    paired = answered(queries, chief_answer)
    assert [(q.role, q.at, a.answer if a else None) for q, a in paired] == [
        ("block-context", "m.py@b1", "add a TODO"),
        ("function-context", "m.py@b1", "add a TODO"),
        ("module-context", "m.py@b1", "add a TODO"),
        ("module-context", "m.py@b2", None),
    ]

    # Answered once under one of the roles' questions:
    role_answer = [
        HumanAnswer(
            "function-context", "m.py@b1", "split this function", "not a concern"
        )
    ]
    paired_by_role = answered(queries, role_answer)
    assert [(q.role, q.at, a.answer if a else None) for q, a in paired_by_role] == [
        ("block-context", "m.py@b1", "not a concern"),
        ("function-context", "m.py@b1", "not a concern"),
        ("module-context", "m.py@b1", "not a concern"),
        ("module-context", "m.py@b2", None),
    ]


def test_code_concern_matching_skips_matter_approvals_and_live_regular_queries():
    """`T2`: neither a matter approval nor a live regular query's answer at the
    same place falsely answers an unanswered code concern."""
    concern_at_f0 = HumanQuery(
        "module-context", "m.py@f0", "header embeds runtime config", code_concern=True
    )
    matter_yes = HumanAnswer(
        "ownership-context",
        "m.py@f0",
        "approve this add [0123456789ab] to the file's matter: licence",
        "yes",
    )
    assert answered([concern_at_f0], [matter_yes]) == [(concern_at_f0, None)]

    regular_q = HumanQuery(
        "block-context", "m.py@b1", "Is this third-party?", code_concern=False
    )
    concern_q = HumanQuery(
        "function-context", "m.py@b1", "split helper", code_concern=True
    )
    regular_a = HumanAnswer(
        "block-context", "m.py@b1", "Is this third-party?", "Yes, vendored"
    )
    assert answered([regular_q, concern_q], [regular_a]) == [
        (regular_q, regular_a),
        (concern_q, None),
    ]


def test_code_concern_matching_prefers_copy_chief_over_unmatched_role_answer():
    """A `copy-chief` composed answer at `at` wins over a historical unmatched
    role answer appended after it at the same place."""
    concern = HumanQuery(
        "function-context", "m.py@b1", "split this function", code_concern=True
    )
    chief = HumanAnswer("copy-chief", "m.py@b1", "composed concern", "add a TODO")
    stale = HumanAnswer(
        "ownership-context", "m.py@b1", "Is this third-party?", "Yes, vendored"
    )
    assert answered([concern], [chief, stale]) == [(concern, chief)]


def test_historical_resolved_ordinary_answer_does_not_answer_new_code_concern():
    """An earlier round's resolved ordinary-query answer at `at` (no longer in
    `queries`) leaves a new unanswered code concern at `at` open (`None`)."""
    concern = HumanQuery(
        "function-context", "m.py@b1", "split this function", code_concern=True
    )
    stale = HumanAnswer(
        "ownership-context", "m.py@b1", "Is this third-party?", "Yes, vendored"
    )
    assert answered([concern], [stale]) == [(concern, None)]


def test_a_move_out_of_matter_asks_human_with_digest_and_checks_answer():
    licence = "# Licensed under example terms."
    note = "# Existing note."
    binder = a_binder_over({"mod.py@f0": licence, "mod.py@b1": note})
    moved_reads = f"{note}\n{licence}"
    mark_entry = a_move("mod.py@f0", "mod.py@b1", change=licence, reads=moved_reads)
    wire = copies_over(
        binder,
        {
            "ownership-context": {
                "mod.py@b1": a_clean("mod.py@b1"),
            }
        },
    )[0]
    wire["sheets"][0]["marks"].append(mark_entry)
    copies = [returned(wire)]
    approvals, declined = corrections_to_matter(copies, ())
    assert declined == []
    assert len(approvals) == 1
    (asked,) = approvals
    assert asked.at == "mod.py@f0"
    digest = hashlib.sha256(f"{licence}\0{moved_reads}".encode()).hexdigest()[:12]
    assert f"approve this move -> mod.py@b1 [{digest}] to the file's matter:" in (
        asked.question
    )

    yes = HumanAnswer("ownership-context", asked.at, asked.question, "yes")
    assert corrections_to_matter(copies, (yes,)) == ([], [])

    wrong_digest = HumanAnswer(
        "ownership-context",
        asked.at,
        asked.question.replace(digest, "0" * 12),
        "yes",
    )
    assert corrections_to_matter(copies, (wrong_digest,)) == ([asked], [])

    declined_ans = HumanAnswer("ownership-context", asked.at, asked.question, "no")
    assert corrections_to_matter(copies, (declined_ans,)) == (
        [],
        [
            Problem(
                "ownership-context",
                "mod.py@f0",
                "the human declined this matter change ('no') -- withdraw it",
            )
        ],
    )


def test_turn_query_answer_code_concern_matches_by_place_across_roles():
    given = {
        "block-context": {
            "m.py@b1": _answer(
                "query",
                "human-review-necessary",
                at="m.py@b1",
                settles="code concern",
                reason="helper has two jobs",
            ),
        },
        "function-context": {
            "m.py@b1": _answer(
                "query",
                "human-review-necessary",
                at="m.py@b1",
                settles="Code Concern",
                reason="split this function",
            ),
        },
        "module-context": {
            "m.py@b2": _answer(
                "query",
                "human-review-necessary",
                at="m.py@b2",
                settles="code concern",
                reason="unanswered concern",
            ),
        },
    }
    queries = queries_in_answers(given)
    assert [q.code_concern for q in queries] == [True, True, True]

    role_answer = [
        HumanAnswer(
            "function-context", "m.py@b1", "split this function", "leave as one"
        )
    ]
    role_paired = [
        (q.role, q.at, a.answer if a else None)
        for q, a in answered(queries, role_answer)
    ]
    assert role_paired == [
        ("block-context", "m.py@b1", "leave as one"),
        ("function-context", "m.py@b1", "leave as one"),
        ("module-context", "m.py@b2", None),
    ]

    chief_answer = [
        HumanAnswer("copy-chief", "m.py@b1", "composed code concern", "file TODO")
    ]
    chief_paired = [
        (q.role, q.at, a.answer if a else None)
        for q, a in answered(queries, chief_answer)
    ]
    assert chief_paired == [
        ("block-context", "m.py@b1", "file TODO"),
        ("function-context", "m.py@b1", "file TODO"),
        ("module-context", "m.py@b2", None),
    ]
