"""The `human` CLI command: inspect, record, and update `human.toml` answers."""

import json
import re
import tomllib
from dataclasses import replace
from pathlib import Path

import pytest
from conftest import run_command
from helpers import (
    TYPOS,
    a_clean,
    a_correct_setting,
    a_jacket_naming,
    a_query,
    a_real_binder_over,
    a_source,
    a_typed_answer,
    copies_over,
    patched,
    returned,
)

from comment_review import __main__ as cli_main
from comment_review.binder.binder import Binder, bind
from comment_review.binder.page import Page
from comment_review.commands import check as check_command
from comment_review.commands import collate as collate_command
from comment_review.commands import disposition as disposition_command
from comment_review.commands import human as human_command
from comment_review.commands import report
from comment_review.commands import turn as turn_command
from comment_review.desk.proof.answer import Question
from comment_review.desk.proof.disposition import CHIEF
from comment_review.desk.proof.mark import Shape
from comment_review.flows.bus import CopiesReturned, handle
from comment_review.flows.human import (
    HumanAnswer,
    HumanQuery,
    answered,
    corrections_to_matter,
    format_answers,
    read_answers,
    upsert_answer,
)
from comment_review.flows.page_for import page_of
from comment_review.flows.proof_io import save_batch, save_proof

F0 = "m.py@f0"
B1 = "m.py@b1"
LICENCE = "# Licensed under the example terms."
SAMPLE = "# Licensed under the sample terms."
RECAST = "# Licensed under the recast terms."
CITED = "src/comment_review/desk/proof/mark.py"
BASE = "# one\n# two\n# three"


def _repo_with_matter(tmp_path: Path) -> tuple[Path, Binder]:
    root = tmp_path / "repo"
    (root / CITED).parent.mkdir(parents=True)
    (root / CITED).write_bytes((Path(__file__).parents[1] / CITED).read_bytes())
    (root / "m.py").write_text(f"{LICENCE}\n\n# body\nv0 = 0\n", encoding="utf-8")
    page = page_of(root / "m.py", rel="m.py")
    assert isinstance(page, Page), page
    return root, bind([page], read_from={"root": str(root)})


def _write_json(path: Path, data: object) -> Path:
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path


def _query_mark(
    at: str,
    reason: str,
    *,
    settles: str = "the author",
) -> dict:
    mark = a_query(at, Shape.HUMAN_REVIEW_NECESSARY)
    mark["reason"] = reason
    mark["claim"]["settles"] = settles
    return mark


def test_show_and_record_matter_approval_from_copy_clears_check(
    tmp_path, monkeypatch, capsys
):
    _root, binder = _repo_with_matter(tmp_path)
    copy = copies_over(binder, {"block-context": {"m.py@b0": a_clean("m.py@b0")}})[0]
    copy["sheets"][0]["marks"].append(a_correct_setting(F0, LICENCE, SAMPLE))
    binder_path = _write_json(tmp_path / "binder.json", binder.serialize())
    copy_path = _write_json(tmp_path / "copy.json", copy)
    human_path = tmp_path / "human.toml"

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--from-copy",
        str(copy_path),
        "--human",
        str(human_path),
        "--show",
    )
    assert code == report.OK, out
    assert not human_path.exists()
    assert "block-context" in out
    assert F0 in out
    assert "matter approval" in out
    assert "(unanswered)" in out
    assert re.search(r"\[[0-9a-f]{12}\]", out)

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(human_path),
        "--from-copy",
        str(copy_path),
        "--at",
        F0,
        "--answer",
        "yes",
    )
    assert code == report.OK, out
    assert human_path.is_file()
    loaded, problems = read_answers(
        human_path.read_text(encoding="utf-8"), str(human_path)
    )
    assert problems == []
    ([expected], declined) = corrections_to_matter([returned(copy)], ())
    assert declined == []
    assert loaded == [HumanAnswer(expected.role, expected.at, expected.question, "yes")]

    check_args = ("--edit-copy", str(copy_path), "--binder", str(binder_path))
    code, out = run_command(
        monkeypatch,
        capsys,
        check_command,
        *check_args,
        "--human",
        str(human_path),
    )
    assert code == report.OK, out

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(human_path),
        "--from-copy",
        str(copy_path),
        "--at",
        F0,
        "--answer",
        "no",
    )
    assert code == report.OK, out
    text = human_path.read_text(encoding="utf-8")
    assert text.count("[[answer]]") == 1
    loaded, problems = read_answers(text, str(human_path))
    assert problems == []
    assert loaded == [HumanAnswer(expected.role, expected.at, expected.question, "no")]

    code, out = run_command(
        monkeypatch,
        capsys,
        check_command,
        *check_args,
        "--human",
        str(human_path),
    )
    assert code == report.BROKEN, out
    assert "the human declined this matter change ('no') -- withdraw it" in out

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--from-copy",
        str(copy_path),
        "--human",
        str(human_path),
        "--show",
    )
    assert code == report.OK, out
    assert "answer: no" in out


def test_jacket_stage_code_concern_satisfies_both_roles_in_collate(
    tmp_path, monkeypatch, capsys
):
    binder = a_real_binder_over(tmp_path / "repo", {B1: BASE})
    wires = copies_over(
        binder,
        {
            "block-context": {
                B1: _query_mark(B1, "branch A is unreachable", settles="code concern")
            },
            "function-context": {
                B1: _query_mark(B1, "helper duplicates guard", settles="code concern")
            },
        },
    )
    binder_path = _write_json(tmp_path / "binder.json", binder.serialize())
    copy_paths = [
        _write_json(tmp_path / f"{wire['role']}.json", wire) for wire in wires
    ]
    jacket_flags = a_jacket_naming(binder_path, copy_paths)
    human_path = tmp_path / "human.toml"

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        *jacket_flags,
        "--show",
    )
    assert code == report.OK, out
    assert out.count("kind: code concern") == 2
    assert "branch A is unreachable" in out
    assert "helper duplicates guard" in out

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(human_path),
        *jacket_flags,
        "--at",
        B1,
        "--answer",
        "Confirmed as intentional",
    )
    assert code == report.OK, out
    loaded, problems = read_answers(
        human_path.read_text(encoding="utf-8"), str(human_path)
    )
    assert problems == []
    assert len(loaded) == 1
    assert loaded[0].answer == "Confirmed as intentional"

    code, out = run_command(
        monkeypatch,
        capsys,
        collate_command,
        *jacket_flags,
        "--proof-out",
        str(tmp_path / "proof.json"),
        "--human",
        str(human_path),
    )
    assert code == report.ASKS_THE_HUMAN, out
    assert out.count("Confirmed as intentional") == 2


def test_updating_code_concern_without_role_collapses_sibling_and_chief(
    tmp_path, monkeypatch, capsys
):
    binder = a_real_binder_over(tmp_path / "repo", {B1: BASE})
    q1_text = "branch A is unreachable"
    q2_text = "helper duplicates guard"
    wires = copies_over(
        binder,
        {
            "block-context": {B1: _query_mark(B1, q1_text, settles="code concern")},
            "function-context": {B1: _query_mark(B1, q2_text, settles="code concern")},
        },
    )
    c1 = _write_json(tmp_path / "c1.json", wires[0])
    c2 = _write_json(tmp_path / "c2.json", wires[1])
    human_path = tmp_path / "human.toml"
    prior_entries = [
        HumanAnswer("function-context", B1, q2_text, "old answer"),
        HumanAnswer(CHIEF, B1, "old chief note", "old chief"),
        HumanAnswer("block-context", "m.py@b2", "other q", "keep me"),
    ]
    prior_text, problems = format_answers(prior_entries, str(human_path))
    assert problems == [] and prior_text is not None
    human_path.write_text(prior_text, encoding="utf-8")

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(human_path),
        "--from-copy",
        str(c1),
        "--from-copy",
        str(c2),
        "--at",
        B1,
        "--answer",
        "new answer",
    )
    assert code == report.OK, out
    loaded, problems = read_answers(
        human_path.read_text(encoding="utf-8"), str(human_path)
    )
    assert problems == []
    queries = [
        HumanQuery("block-context", B1, q1_text, code_concern=True),
        HumanQuery("function-context", B1, q2_text, code_concern=True),
    ]
    resolved = [(q.role, a.answer if a else None) for q, a in answered(queries, loaded)]
    assert resolved == [
        ("block-context", "new answer"),
        ("function-context", "new answer"),
    ]
    assert [one for one in loaded if one.at == B1] == [
        HumanAnswer("block-context", B1, q1_text, "new answer")
    ]
    assert [one for one in loaded if one.at == "m.py@b2"] == [
        HumanAnswer("block-context", "m.py@b2", "other q", "keep me")
    ]

    ordinary = HumanQuery("module-context", B1, "ordinary q")
    approval = HumanQuery(
        "block-context",
        B1,
        "approve this correct [0123456789ab] to the file's matter: reason",
    )
    mixed_existing = [
        HumanAnswer("function-context", B1, q2_text, "old answer"),
        HumanAnswer(ordinary.role, B1, ordinary.question, "keep ordinary"),
        HumanAnswer(approval.role, B1, approval.question, "yes"),
    ]
    collapsed = upsert_answer(
        mixed_existing,
        HumanAnswer("block-context", B1, q1_text, "new answer"),
        queries=[*queries, ordinary, approval],
        collapse_code_concern=True,
    )
    assert collapsed == [
        HumanAnswer("block-context", B1, q1_text, "new answer"),
        HumanAnswer(ordinary.role, B1, ordinary.question, "keep ordinary"),
        HumanAnswer(approval.role, B1, approval.question, "yes"),
    ]


def test_multiline_answer_at_file_and_control_escapes_round_trip(
    tmp_path, monkeypatch, capsys
):
    binder = a_real_binder_over(tmp_path / "repo", {B1: BASE})
    copy = copies_over(
        binder,
        {"block-context": {B1: _query_mark(B1, "does this match?")}},
    )[0]
    copy_path = _write_json(tmp_path / "copy.json", copy)
    raw_answer = 'Line 1 with "quotes" and \\backslash\\\r\n\tLine 2\r\n'
    answer_file = tmp_path / "answer.txt"
    answer_file.write_bytes(raw_answer.encode("utf-8"))
    human_path = tmp_path / "human.toml"

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(human_path),
        "--from-copy",
        str(copy_path),
        "--at",
        B1,
        "--answer",
        f"@{answer_file}",
    )
    assert code == report.OK, out
    toml_text = human_path.read_text(encoding="utf-8")
    parsed = tomllib.loads(toml_text)
    expected = 'Line 1 with "quotes" and \\backslash\\\n\tLine 2'
    assert parsed["answer"][0]["answer"] == expected
    loaded, problems = read_answers(toml_text, str(human_path))
    assert problems == []
    assert loaded[0].answer == expected

    tricky = [
        HumanAnswer(
            "block-context",
            B1,
            'Q: "a\\b"\t\x08\x0c\r\n\x01\x7f',
            "A: \b\f\t\r\n\x1f\x7f",
        )
    ]
    serialized, problems = format_answers(tricky, "mem.toml")
    assert problems == []
    assert serialized is not None
    assert read_answers(serialized, "mem.toml") == (tricky, [])


def test_from_proof_sent_and_from_answers_records_turn_query(
    tmp_path, monkeypatch, capsys
):
    root = tmp_path / "repo"
    binder = a_real_binder_over(root, {B1: TYPOS})
    wires = copies_over(binder, patched(B1))
    copies = [returned(wire, wire["role"]) for wire in wires]
    out, result = handle(CopiesReturned("4c", copies, binder, root))
    assert result is not None and result.batch is not None, out

    proof_path = tmp_path / "proof.json"
    batch_path = tmp_path / "batch.json"
    save_proof(proof_path, result.proof)
    save_batch(batch_path, result.batch)

    block_slot = result.batch["block-context"][0]
    func_slot = result.batch["function-context"][0]
    block_answers = _write_json(
        tmp_path / "block_answers.json",
        {
            "block-context": [
                {
                    **block_slot,
                    "instruction": "query",
                    "claim": {
                        "shape": "human-review-necessary",
                        "attempted": "checked module",
                        "settles": "the author",
                    },
                    "reason": "which claim stands?",
                }
            ]
        },
    )
    func_answers = _write_json(
        tmp_path / "func_answers.json",
        {
            "function-context": [
                {
                    **func_slot,
                    "instruction": "clean",
                    "reason": "composed text reads accurately",
                    "sources": a_source(),
                }
            ]
        },
    )
    human_path = tmp_path / "human.toml"

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--from-proof",
        str(proof_path),
        "--sent",
        str(batch_path),
        "--from-answers",
        f"block-context={block_answers}",
        "--show",
    )
    assert code == report.OK, out
    assert "which claim stands?" in out
    assert B1 in out

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(human_path),
        "--from-proof",
        str(proof_path),
        "--sent",
        str(batch_path),
        "--from-answers",
        f"block-context={block_answers}",
        "--at",
        B1,
        "--answer",
        "Keep edited one",
    )
    assert code == report.OK, out

    code, out = run_command(
        monkeypatch,
        capsys,
        turn_command,
        "--proof",
        str(proof_path),
        "--answers",
        f"block-context={block_answers}",
        "--answers",
        f"function-context={func_answers}",
        "--proof-out",
        str(tmp_path / "proof2.json"),
        "--human",
        str(human_path),
    )
    assert code == report.ASKS_THE_HUMAN, out
    assert "Keep edited one" in out

    recorded_place = replace(
        result.proof.places[0],
        answers={
            1: {
                "block-context": a_typed_answer(
                    address=B1,
                    anchor="v0 = 0",
                    question=Question.COMPOSITION,
                    name="query",
                    reason="recorded turn question",
                    claim={
                        "shape": "human-review-necessary",
                        "attempted": "read source",
                        "settles": "the author",
                    },
                )
            }
        },
    )
    recorded_proof = replace(result.proof, places=(recorded_place,))
    recorded_proof_path = tmp_path / "recorded_proof.json"
    save_proof(recorded_proof_path, recorded_proof)
    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--from-proof",
        str(recorded_proof_path),
        "--show",
    )
    assert code == report.OK, out
    assert "recorded turn question" in out


def test_recast_prose_and_reason_approves_disposition(tmp_path, monkeypatch, capsys):
    root, binder = _repo_with_matter(tmp_path)
    wires = copies_over(
        binder,
        {
            "block-context": {"m.py@b0": a_clean("m.py@b0")},
            "function-context": {"m.py@b0": a_clean("m.py@b0")},
        },
    )
    wires[0]["sheets"][0]["marks"].append(a_correct_setting(F0, LICENCE, SAMPLE))
    copies = [returned(wire, wire["role"]) for wire in wires]
    ([approval], declined) = corrections_to_matter(copies, ())
    assert declined == []
    approved = (HumanAnswer(approval.role, approval.at, approval.question, "yes"),)
    out, result = handle(CopiesReturned("4c", copies, binder, root, None, approved))
    assert result is not None, out

    proof_path = tmp_path / "proof.json"
    save_proof(proof_path, result.proof)
    prose_file = tmp_path / "prose.txt"
    reason_file = tmp_path / "reason.txt"
    prose_file.write_text(f"{RECAST}\n", encoding="utf-8")
    reason_file.write_text("house phrasing\n", encoding="utf-8")
    final_path = tmp_path / "final.json"
    code, out = run_command(
        monkeypatch,
        capsys,
        disposition_command,
        "--proof",
        str(proof_path),
        "--address",
        F0,
        "--ruling",
        "recast",
        "--prose",
        f"@{prose_file}",
        "--reason",
        f"@{reason_file}",
        "--proof-out",
        str(final_path),
    )
    assert code == report.ASKS_THE_HUMAN, out
    assert CHIEF in out

    human_path = tmp_path / "human.toml"

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(human_path),
        "--at",
        B1,
        "--recast-prose",
        f"@{prose_file}",
        "--reason",
        f"@{reason_file}",
        "--answer",
        "yes",
    )
    assert code == report.BROKEN, out
    assert not human_path.exists()

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(human_path),
        "--at",
        F0,
        "--recast-prose",
        f"@{prose_file}",
        "--reason",
        f"@{reason_file}",
        "--answer",
        "yes",
    )
    assert code == report.OK, out

    code, out = run_command(
        monkeypatch,
        capsys,
        disposition_command,
        "--proof",
        str(proof_path),
        "--address",
        F0,
        "--ruling",
        "recast",
        "--prose",
        f"@{prose_file}",
        "--reason",
        f"@{reason_file}",
        "--proof-out",
        str(final_path),
        "--human",
        str(human_path),
    )
    assert code == report.OK, out


def test_ambiguous_queries_unknown_at_empty_answer_and_corrupt_toml(
    tmp_path, monkeypatch, capsys
):
    binder = a_real_binder_over(tmp_path / "repo", {B1: BASE})
    wires = copies_over(
        binder,
        {
            "block-context": {B1: _query_mark(B1, "first question about wording")},
            "function-context": {B1: _query_mark(B1, "second question about scope")},
        },
    )
    c1 = _write_json(tmp_path / "c1.json", wires[0])
    c2 = _write_json(tmp_path / "c2.json", wires[1])
    human_path = tmp_path / "human.toml"

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(human_path),
        "--from-copy",
        str(c1),
        "--from-copy",
        str(c2),
        "--at",
        B1,
        "--answer",
        "yes",
    )
    assert code == report.BROKEN, out
    assert "block-context" in out
    assert "function-context" in out
    assert not human_path.exists()

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(human_path),
        "--from-copy",
        str(c1),
        "--from-copy",
        str(c2),
        "--at",
        B1,
        "--question",
        "about scope",
        "--answer",
        "keep scope",
    )
    assert code == report.OK, out
    loaded, problems = read_answers(
        human_path.read_text(encoding="utf-8"), str(human_path)
    )
    assert problems == []
    assert loaded == [
        HumanAnswer("function-context", B1, "second question about scope", "keep scope")
    ]

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(human_path),
        "--from-copy",
        str(c1),
        "--at",
        "m.py@b99",
        "--answer",
        "yes",
    )
    assert code == report.BROKEN, out
    assert "m.py@b99" in out
    assert B1 in out

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(human_path),
        "--from-copy",
        str(c1),
        "--at",
        B1,
        "--answer",
        "   \t\n  ",
    )
    assert code == report.BROKEN, out

    corrupt = tmp_path / "corrupt.toml"
    corrupt.write_text("[[answer\n", encoding="utf-8")
    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(corrupt),
        "--from-copy",
        str(c1),
        "--show",
    )
    assert code == report.UNREADABLE
    assert corrupt.read_text(encoding="utf-8") == "[[answer\n"

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(corrupt),
        "--from-copy",
        str(c1),
        "--at",
        B1,
        "--answer",
        "yes",
    )
    assert code == report.UNREADABLE
    assert corrupt.read_text(encoding="utf-8") == "[[answer\n"

    assert cli_main.Command.HUMAN in cli_main.COMMANDS


def test_show_with_answer_refuses_before_expanding_at_path(
    tmp_path, monkeypatch, capsys
):
    _root, binder = _repo_with_matter(tmp_path)
    copy = copies_over(binder, {"block-context": {"m.py@b0": a_clean("m.py@b0")}})[0]
    copy_path = _write_json(tmp_path / "copy.json", copy)
    missing = tmp_path / "does-not-exist.txt"

    with pytest.raises(SystemExit) as exc:
        run_command(
            monkeypatch,
            capsys,
            human_command,
            "--from-copy",
            str(copy_path),
            "--show",
            "--answer",
            f"@{missing}",
            with_stderr=True,
        )
    assert exc.value.code == report.UNREADABLE
    assert "--show reads questions; it takes no --answer" in capsys.readouterr().err


def test_blank_question_recast_prose_and_reason_are_broken(
    tmp_path, monkeypatch, capsys
):
    _root, binder = _repo_with_matter(tmp_path)
    copy = copies_over(binder, {"block-context": {"m.py@b0": a_clean("m.py@b0")}})[0]
    copy["sheets"][0]["marks"].append(a_correct_setting(F0, LICENCE, SAMPLE))
    copy_path = _write_json(tmp_path / "copy.json", copy)
    human_path = tmp_path / "human.toml"

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--human",
        str(human_path),
        "--from-copy",
        str(copy_path),
        "--at",
        F0,
        "--question",
        "   ",
        "--answer",
        "yes",
    )
    assert code == report.BROKEN, out
    assert "--question must not be empty or whitespace" in out

    for flag, extra in (
        ("--recast-prose", ("--recast-prose", "  ", "--reason", "valid reason")),
        ("--reason", ("--recast-prose", RECAST, "--reason", "\t\n")),
    ):
        code, out = run_command(
            monkeypatch,
            capsys,
            human_command,
            "--human",
            str(human_path),
            "--at",
            F0,
            *extra,
            "--answer",
            "yes",
        )
        assert code == report.BROKEN, out
        assert f"{flag} must not be empty or whitespace" in out
    assert not human_path.exists()


def test_duplicate_slot_keys_across_repeated_from_answers_are_broken(
    tmp_path, monkeypatch, capsys
):
    root = tmp_path / "repo"
    binder = a_real_binder_over(root, {"m.py@b1": TYPOS})
    copies = [returned(wire) for wire in copies_over(binder, patched("m.py@b1"))]
    out, result = handle(CopiesReturned("4c", copies, binder, root))
    assert result is not None and result.batch, out
    batch_path = tmp_path / "batch.json"
    save_batch(batch_path, result.batch)
    entry = a_typed_answer(
        address="m.py@b1",
        anchor="v0 = 0",
        name="query",
        reason="needs author",
        claim={
            "shape": str(Shape.HUMAN_REVIEW_NECESSARY),
            "attempted": "checked",
            "settles": "the author",
        },
        question=Question.COMPOSITION,
    ).serialize()
    a1 = _write_json(tmp_path / "a1.json", {"block-context": [entry]})
    a2 = _write_json(tmp_path / "a2.json", {"block-context": [entry]})

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--sent",
        str(batch_path),
        "--from-answers",
        f"block-context={a1}",
        "--from-answers",
        f"block-context={a2}",
        "--show",
    )
    assert code == report.BROKEN, out
    assert "answered in both" in out
