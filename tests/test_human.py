"""Three-table `HumanLedger`, typed prompts, matter approvals, and prompt sources."""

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
    a_typed_answer,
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
from comment_review.desk.proof.mark import Instruction, Shape, Touch
from comment_review.flows import human as human_flow
from comment_review.flows.bus import (
    CopiesReturned,
    DispositionsWritten,
    handle,
)
from comment_review.flows.human import (
    AnsweredAsk,
    CodeConcernPrompt,
    CodeConcernRecord,
    ConcernClaim,
    EditCopiesSource,
    HumanLedger,
    MatterApprovalPrompt,
    MatterDecision,
    QuestionRecord,
    RoleQuestion,
    RoundPrompts,
    StandaloneProofSource,
    TurnAnswersSource,
    corrections_to_matter,
    format_human_ledger,
    format_prompts,
    is_affirmative,
    match_prompt,
    prompts_from_asks,
    prompts_in_answers,
    prompts_in_copies,
    read_human_ledger,
    resolve_round_prompts,
    upsert_ledger,
)
from comment_review.flows.page_for import page_of
from comment_review.flows.report import event_lines

BASE = "# one\n# two\n# three"


def _copies(tmp_path: Path, by_role: dict):
    binder = a_real_binder_over(tmp_path / "repo", {"m.py@b1": BASE, "m.py@b2": BASE})
    return [returned(wire) for wire in copies_over(binder, by_role)]


def _answer(
    name: str,
    shape: str = "",
    question: Question = Question.COMPOSITION,
    at: str = "m.py@b1",
    settles: str = "the author",
    change: str = "",
    reason: str = "why",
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


def _code_concern_query(
    address: str, reason: str, settles: str = "code concern"
) -> dict:
    mark = a_query(address, Shape.HUMAN_REVIEW_NECESSARY)
    mark["reason"] = reason
    mark["claim"]["settles"] = settles
    return mark


def test_deleted_legacy_human_symbols_are_absent():
    for name in (
        "HumanQuery",
        "HumanAnswer",
        "FIELDS",
        "_MATTER_PREFIX",
        "_MATTER_CLAUSE",
        "_is_matter_approval",
        "_code_concern_answer",
        "queries_in_copies_and_matter",
        "queries_in_proof",
        "corrections_in_answers",
        "corrections_in_rulings",
        "read_answers",
        "format_answers",
        "upsert_answer",
        "match_query",
        "recast_approval",
        "ChiefRecastSource",
    ):
        assert not hasattr(human_flow, name), f"legacy symbol {name} still exists"


def test_human_review_query_in_copy_becomes_role_question(tmp_path):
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
    got = prompts_in_copies(copies)
    assert len(got) == 1
    assert isinstance(got[0], RoleQuestion)
    assert (got[0].role, got[0].at) == ("block-context", "m.py@b1")
    assert got[0].question


def test_deferring_query_is_not_a_human_prompt(tmp_path):
    copies = _copies(
        tmp_path,
        {
            "block-context": {
                "m.py@b1": a_query("m.py@b1", Shape.OUTSIDE_MY_ROLE),
                "m.py@b2": a_query("m.py@b2", Shape.UNABLE_TO_DETERMINE),
            }
        },
    )
    assert prompts_in_copies(copies) == []


def test_human_review_answer_is_found_under_its_slot_key():
    given = {
        "module-context": {
            "m.py@b1": _answer("clean"),
            "m.py@b1 -> m.py@b5": _answer(
                "query", "human-review-necessary", Question.PLACEMENT
            ),
        },
        "block-context": {"m.py@b2": _answer("query", "outside-my-role", at="m.py@b2")},
    }
    assert prompts_in_answers(given) == [
        RoleQuestion("module-context", "m.py@b1 -> m.py@b5", "why")
    ]


def test_three_table_ledger_round_trips():
    ledger = HumanLedger(
        questions=(
            QuestionRecord("block-context", "m.py@b1", "Is this true?", "Yes."),
        ),
        code_concerns=(
            CodeConcernRecord(
                "m.py@b1",
                (
                    ConcernClaim("block-context", "helper does two jobs"),
                    ConcernClaim("function-context", "split helper"),
                ),
                "file a TODO",
            ),
        ),
        matter_approvals=(
            MatterDecision(
                "ownership-context",
                "m.py@b1",
                "move -> m.py@f0",
                "0123456789ab",
                True,
                "yes",
            ),
        ),
    )
    text, problems = format_human_ledger(ledger, "human.toml")
    assert problems == [] and text is not None
    assert "[[question]]" in text
    assert "[[code_concern]]" in text
    assert "[[matter_approval]]" in text
    assert "[[answer]]" not in text
    parsed, problems = read_human_ledger(text, "human.toml")
    assert problems == []
    assert parsed == ledger


@pytest.mark.parametrize(
    "text",
    [
        '[[answer]]\nrole = "block-context"\nat = "m.py@b1"\n'
        'question = "q"\nanswer = "a"\n',
        '[[answers]]\nrole = "block-context"\n',
    ],
)
def test_legacy_answer_tables_are_rejected(text):
    ledger, why = read_human_ledger(text, "human.toml")
    assert ledger == HumanLedger()
    assert why and "legacy" in why[0]


def test_malformed_three_table_ledger_is_refused():
    _, why = read_human_ledger("[[question\n", "human.toml")
    assert why and why[0].startswith("human.toml: not TOML")

    _, why = read_human_ledger("", "human.toml")
    assert why == [
        "human.toml: holds no [[question]], [[code_concern]], or"
        " [[matter_approval]] table"
    ]

    _, why = read_human_ledger('mystery = "x"\n', "human.toml")
    assert why and "unknown top-level key 'mystery'" in why[0]

    _, why = read_human_ledger('question = "x"\n', "human.toml")
    assert why == ["human.toml: `question` must be an array of tables, [[question]]"]

    _, why = read_human_ledger(
        '[[question]]\nrole = "block-context"\nat = "m.py@b1"\nquestion = "q"\n',
        "human.toml",
    )
    assert why == ["human.toml: question 1 needs answer"]

    _, why = read_human_ledger(
        '[[code_concern]]\nat = "m.py@b1"\nanswer = "fix"\nasked = []\n',
        "human.toml",
    )
    assert why and "non-empty" in why[0]

    _, why = read_human_ledger(
        '[[matter_approval]]\nrole = "ownership-context"\nat = "m.py@f0"\n'
        'action = "move -> m.py@b1"\ndigest = "BAD"\napproved = true\n',
        "human.toml",
    )
    assert why and "digest" in why[0]

    _, why = read_human_ledger(
        '[[matter_approval]]\nrole = "ownership-context"\nat = "m.py@f0"\n'
        'action = "move -> m.py@b1"\ndigest = "0123456789ab"\napproved = "yes"\n',
        "human.toml",
    )
    assert why and "approved" in why[0]


def test_duplicate_question_and_duplicate_concern_claim_are_refused():
    dup_q = (
        '[[question]]\nrole = "block-context"\nat = "m.py@b1"\n'
        'question = "q"\nanswer = "yes"\n\n'
        '[[question]]\nrole = "block-context"\nat = "m.py@b1"\n'
        'question = "q"\nanswer = "no"\n'
    )
    _, why = read_human_ledger(dup_q, "human.toml")
    assert why and "already answers" in why[0]

    dup_c = (
        '[[code_concern]]\nat = "m.py@b1"\nanswer = "one"\n'
        'asked = [{ role = "block-context", question = "q1" }]\n\n'
        '[[code_concern]]\nat = "m.py@b1"\nanswer = "two"\n'
        'asked = [{ role = "block-context", question = "q1" }]\n'
    )
    _, why = read_human_ledger(dup_c, "human.toml")
    assert why and "already answered" in why[0]


def test_role_question_text_resembling_matter_approval_stays_in_question_table():
    tricky = RoleQuestion(
        "block-context",
        "m.py@b1",
        "approve this move -> m.py@f0 [deadbeefcafe] to the file's matter: wording?",
    )
    ledger = upsert_ledger(HumanLedger(), tricky, "no")
    assert ledger.matter_approvals == ()
    assert ledger.code_concerns == ()
    assert ledger.questions == (
        QuestionRecord(tricky.role, tricky.at, tricky.question, "no"),
    )
    text, why = format_human_ledger(ledger, "human.toml")
    assert why == [] and text is not None
    assert "[[question]]" in text
    assert "[[matter_approval]]" not in text


def test_multi_role_code_concern_claim_binding_handles_withdrawal_and_new_role():
    ledger = upsert_ledger(
        HumanLedger(),
        CodeConcernPrompt(
            "m.py@b1",
            (
                ConcernClaim("block-context", "qA"),
                ConcernClaim("function-context", "qB"),
            ),
        ),
        "intentional",
    )
    assert ledger.code_concerns == (
        CodeConcernRecord(
            "m.py@b1",
            (
                ConcernClaim("block-context", "qA"),
                ConcernClaim("function-context", "qB"),
            ),
            "intentional",
        ),
    )

    # Role A withdraws; Role B's claim still matches the recorded entry.
    solo_b = resolve_round_prompts(
        TurnAnswersSource(
            {
                "function-context": {
                    "m.py@b1": _answer(
                        "query",
                        "human-review-necessary",
                        at="m.py@b1",
                        settles="code concern",
                        reason="qB",
                    )
                }
            }
        ),
        ledger,
    )
    assert len(solo_b.asks) == 1
    assert solo_b.asks[0].role == "function-context"
    assert solo_b.asks[0].answer == "intentional"

    # Role C files a brand-new code concern at the same place: stays pending.
    with_c = resolve_round_prompts(
        TurnAnswersSource(
            {
                "function-context": {
                    "m.py@b1": _answer(
                        "query",
                        "human-review-necessary",
                        at="m.py@b1",
                        settles="code concern",
                        reason="qB",
                    )
                },
                "module-context": {
                    "m.py@b1": _answer(
                        "query",
                        "human-review-necessary",
                        at="m.py@b1",
                        settles="code concern",
                        reason="qC",
                    )
                },
            }
        ),
        ledger,
    )
    assert [(a.role, a.answer) for a in with_c.asks] == [
        ("function-context", "intentional"),
        ("module-context", ""),
    ]


def test_role_filtered_code_concern_update_preserves_other_claim():
    initial = upsert_ledger(
        HumanLedger(),
        CodeConcernPrompt(
            "m.py@b1",
            (
                ConcernClaim("block-context", "qA"),
                ConcernClaim("function-context", "qB"),
            ),
        ),
        "shared",
    )
    prompt_a, err = match_prompt(
        [
            CodeConcernPrompt(
                "m.py@b1",
                (
                    ConcernClaim("block-context", "qA"),
                    ConcernClaim("function-context", "qB"),
                ),
            )
        ],
        at="m.py@b1",
        role="block-context",
    )
    assert err == "" and isinstance(prompt_a, CodeConcernPrompt)
    updated = upsert_ledger(initial, prompt_a, "block only")
    text, why = format_human_ledger(updated, "human.toml")
    assert why == [] and text is not None
    parsed, why = read_human_ledger(text, "human.toml")
    assert why == []
    assert parsed.code_concerns == (
        CodeConcernRecord(
            "m.py@b1", (ConcernClaim("function-context", "qB"),), "shared"
        ),
        CodeConcernRecord(
            "m.py@b1", (ConcernClaim("block-context", "qA"),), "block only"
        ),
    )


def test_asks_matter_approval_event_omits_send_back_to_role():
    event = events.AsksMatterApproval(
        "ownership-context", "m.py@b1", "move -> m.py@f0", "0123456789ab", "licence"
    )
    lines = event_lines(event)
    assert len(lines) == 1
    assert "send it back to" not in lines[0]
    assert "ownership-context" in lines[0]
    assert "m.py@b1" in lines[0]
    assert "0123456789ab" in lines[0]
    assert report.code_for(events.rollback([event])) == report.ASKS_THE_HUMAN


def test_move_into_and_out_of_matter_use_digest_gated_decisions():
    licence = "# Licensed under example terms."
    note = "# Existing note."
    binder = a_binder_over({"mod.py@f0": licence, "mod.py@b1": note})
    moved_reads = f"{note}\n{licence}"
    wire = copies_over(
        binder, {"ownership-context": {"mod.py@b1": a_clean("mod.py@b1")}}
    )[0]
    wire["sheets"][0]["marks"].append(
        a_move("mod.py@f0", "mod.py@b1", change=licence, reads=moved_reads)
    )
    copies = [returned(wire)]
    approvals, declined = corrections_to_matter(copies, HumanLedger())
    assert declined == []
    assert len(approvals) == 1
    (asked,) = approvals
    digest = hashlib.sha256(f"{licence}\0{moved_reads}".encode()).hexdigest()[:12]
    assert isinstance(asked, MatterApprovalPrompt)
    assert (asked.role, asked.at, asked.action, asked.digest) == (
        "ownership-context",
        "mod.py@f0",
        "move -> mod.py@b1",
        digest,
    )

    approved = HumanLedger(
        matter_approvals=(
            MatterDecision(
                asked.role, asked.at, asked.action, asked.digest, True, "yes"
            ),
        )
    )
    assert corrections_to_matter(copies, approved) == ([], [])
    resolved = resolve_round_prompts(EditCopiesSource(tuple(copies)), approved)
    assert resolved.approvals == ()
    assert len(resolved.settled_approvals) == 1
    assert resolved.settled_approvals[0][0] == asked

    wrong_digest = HumanLedger(
        matter_approvals=(
            MatterDecision(asked.role, asked.at, asked.action, "0" * 12, True, "yes"),
        )
    )
    assert corrections_to_matter(copies, wrong_digest) == ([asked], [])

    refused = HumanLedger(
        matter_approvals=(
            MatterDecision(
                asked.role, asked.at, asked.action, asked.digest, False, "no"
            ),
        )
    )
    assert corrections_to_matter(copies, refused) == (
        [],
        [
            Problem(
                "ownership-context",
                "mod.py@f0",
                "the human declined this matter change ('no') -- withdraw it",
            )
        ],
    )


def test_corrections_to_matter_asks_row_places(monkeypatch):
    assert "MoveMark" not in vars(human_flow)
    binder = a_binder_over({"m.py@b1": "# one"})
    wire = copies_over(
        binder,
        {"block-context": {"m.py@b1": a_correct_setting("m.py@b1", "one", "# two")}},
    )[0]
    copies = [returned(wire)]
    assert corrections_to_matter(copies, HumanLedger()) == ([], [])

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
    approvals, declined = corrections_to_matter(copies, HumanLedger())
    assert declined == []
    assert len(approvals) == 1
    assert approvals[0].action == "correct -> m.py@f0"


def test_changing_matter_move_text_under_same_reason_invalidates_approval():
    binder = a_binder_over({"m.py@b1": "# one"})
    base = [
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
    ([qm], _) = corrections_to_matter(base, HumanLedger())
    approved = upsert_ledger(HumanLedger(), qm, "yes")
    assert corrections_to_matter(base, approved) == ([], [])

    dest_changed = [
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
    pending, _ = corrections_to_matter(dest_changed, approved)
    assert len(pending) == 1

    snip_changed = [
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
    pending_snip, _ = corrections_to_matter(snip_changed, approved)
    assert len(pending_snip) == 1


@pytest.mark.parametrize(
    "word",
    ["yes", "YES!", "  y. ", "approve", "Approved!", "accept", "accepted.", "OK!"],
)
def test_affirmative_words(word):
    assert is_affirmative(word) is True


@pytest.mark.parametrize("reply", ["no", "No.", "refused", "decline", "yes, change it"])
def test_non_affirmative_words(reply):
    assert is_affirmative(reply) is False


def test_turn_answers_source_does_not_resurface_proof_mark_stage_prompts(tmp_path):
    root = tmp_path / "repo"
    cited = "src/comment_review/desk/proof/mark.py"
    (root / cited).parent.mkdir(parents=True)
    (root / cited).write_bytes((Path(__file__).parents[1] / cited).read_bytes())
    licence = "# Licensed under example terms."
    (root / "m.py").write_text(f"{licence}\n\n# body\nv0 = 0\n", encoding="utf-8")
    page = page_of(root / "m.py", rel="m.py")
    assert isinstance(page, Page)
    binder = bind([page], read_from={"root": str(root)})
    move_wire = copies_over(
        binder, {"ownership-context": {"m.py@b0": a_clean("m.py@b0")}}
    )[0]
    move_wire["sheets"][0]["marks"].append(
        a_move("m.py@f0", "m.py@b0", change=licence, reads=f"# body\n{licence}\n")
    )
    copies = [returned(move_wire)]
    ([approval], _) = corrections_to_matter(copies, HumanLedger())
    ledger = upsert_ledger(HumanLedger(), approval, "yes")
    out, collated = handle(CopiesReturned("4a", copies, binder, root, None, ledger))
    assert collated is not None, out

    standalone = resolve_round_prompts(StandaloneProofSource(collated.proof), ledger)
    assert len(standalone.settled_approvals) == 1

    turn_only = resolve_round_prompts(
        TurnAnswersSource({}, proof=collated.proof), ledger
    )
    assert turn_only.prompts == ()
    assert turn_only.approvals == ()
    assert turn_only.settled_approvals == ()
    assert turn_only.asks == ()


def test_declined_matter_move_rolls_back_collate_with_broken(tmp_path):
    cited = "src/comment_review/desk/proof/mark.py"
    root = tmp_path / "repo"
    (root / cited).parent.mkdir(parents=True)
    (root / cited).write_bytes((Path(__file__).parents[1] / cited).read_bytes())
    licence = "# Licensed under the example terms."
    note = "# one"
    (root / "m.py").write_text(f"{licence}\n\n{note}\nv0 = 0\n", encoding="utf-8")
    page = page_of(root / "m.py", rel="m.py")
    assert isinstance(page, Page)
    binder = bind([page], read_from={"root": str(root)})

    wire = copies_over(binder, {"ownership-context": {"m.py@b0": a_clean("m.py@b0")}})[
        0
    ]
    wire["sheets"][0]["marks"].append(
        a_move("m.py@f0", "m.py@b0", change=licence, reads=f"{note}\n{licence}\n")
    )
    copies = [returned(wire)]
    ([q_copy], _) = corrections_to_matter(copies, HumanLedger())
    no_copy = upsert_ledger(HumanLedger(), q_copy, "no")
    out, res = handle(CopiesReturned("4a", copies, binder, root, None, no_copy))
    assert res is None
    assert report.code_for(out) == report.BROKEN
    assert any(
        isinstance(e, events.Refused)
        and any("declined this matter change ('no')" in r for r in e.reasons)
        for e in out
    )

    yes_copy = upsert_ledger(HumanLedger(), q_copy, "yes")
    out, collated = handle(CopiesReturned("4a", copies, binder, root, None, yes_copy))
    assert collated is not None, out
    recast_out, recast_res = handle(
        DispositionsWritten(
            collated.proof,
            [
                {
                    "address": "m.py@f0",
                    "answer": "recast",
                    "prose": "# replaced",
                    "reason": "sheet",
                }
            ],
        )
    )
    assert recast_res is None
    assert report.code_for(recast_out) == report.BROKEN


def test_match_prompt_disambiguates_by_kind():
    q = RoleQuestion("block-context", "m.py@b1", "Is this third-party?")
    c = CodeConcernPrompt(
        "m.py@b1", (ConcernClaim("function-context", "split helper"),)
    )
    m = MatterApprovalPrompt(
        "ownership-context", "m.py@b1", "move -> m.py@f0", "0123456789ab", "licence"
    )
    chosen, err = match_prompt([q, c, m], at="m.py@b1")
    assert chosen is None and "pass --kind" in err
    assert match_prompt([q, c, m], at="m.py@b1", kind="question") == (q, "")
    assert match_prompt([q, c, m], at="m.py@b1", kind="code_concern") == (c, "")
    assert match_prompt([q, c, m], at="m.py@b1", kind="matter_approval") == (m, "")


def test_format_prompts_distinguishes_declined_and_pending_sibling_matter_approvals():
    declined_prompt = MatterApprovalPrompt(
        "ownership-context", "m.py@f0", "move -> m.py@b1", "0123456789ab", "first"
    )
    pending_prompt = MatterApprovalPrompt(
        "ownership-context", "m.py@f0", "move -> m.py@b2", "fedcba987654", "second"
    )
    declined_decision = MatterDecision(
        declined_prompt.role,
        declined_prompt.at,
        declined_prompt.action,
        declined_prompt.digest,
        False,
        "no",
    )
    resolved = RoundPrompts(
        prompts=(declined_prompt, pending_prompt),
        asks=(),
        approvals=(pending_prompt,),
        settled_approvals=(),
        declined=(
            Problem(
                declined_prompt.role,
                declined_prompt.at,
                "the human declined this matter change ('no') -- withdraw it",
            ),
        ),
        declined_approvals=((declined_prompt, declined_decision),),
    )
    sections = format_prompts(resolved).split("\n\n")
    assert len(sections) == 2
    assert "action: move -> m.py@b1" in sections[0]
    assert "status: declined" in sections[0]
    assert "note: no" in sections[0]
    assert "action: move -> m.py@b2" in sections[1]
    assert "status: pending" in sections[1]
    assert "note:" not in sections[1]


def test_match_prompt_prefers_exact_question_over_substring_across_prompts():
    q_exact = RoleQuestion("block-context", "m.py@b1", "check wording")
    q_longer = RoleQuestion("function-context", "m.py@b1", "check wording again")
    assert match_prompt(
        [q_exact, q_longer], at="m.py@b1", question="check wording"
    ) == (
        q_exact,
        "",
    )
    assert match_prompt([q_exact, q_longer], at="m.py@b1", question="again") == (
        q_longer,
        "",
    )

    m_exact = MatterApprovalPrompt(
        "ownership-context",
        "m.py@f0",
        "move -> m.py@b1",
        "0123456789ab",
        "check wording",
    )
    m_longer = MatterApprovalPrompt(
        "ownership-context",
        "m.py@f0",
        "move -> m.py@b2",
        "fedcba987654",
        "check wording again",
    )
    assert match_prompt(
        [m_exact, m_longer], at="m.py@f0", question="check wording"
    ) == (
        m_exact,
        "",
    )

    c_pair = CodeConcernPrompt(
        "m.py@b1",
        (
            ConcernClaim("block-context", "check wording"),
            ConcernClaim("function-context", "check wording again"),
        ),
    )
    assert match_prompt([c_pair], at="m.py@b1", question="check wording") == (
        CodeConcernPrompt("m.py@b1", (ConcernClaim("block-context", "check wording"),)),
        "",
    )


def test_prompts_from_asks_groups_unanswered_concerns_and_skips_answered():
    asks = (
        AnsweredAsk("block-context", "m.py@b1", "answered q", "yes", False),
        AnsweredAsk("block-context", "m.py@b1", "open q", "", False),
        AnsweredAsk("block-context", "m.py@b2", "c1", "", True),
        AnsweredAsk("function-context", "m.py@b2", "c2", "", True),
        AnsweredAsk("module-context", "m.py@b2", "c3", "noted", True),
    )
    assert prompts_from_asks(asks) == [
        RoleQuestion("block-context", "m.py@b1", "open q"),
        CodeConcernPrompt(
            "m.py@b2",
            (
                ConcernClaim("block-context", "c1"),
                ConcernClaim("function-context", "c2"),
            ),
        ),
    ]
