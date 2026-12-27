"""The `human` CLI command: inspect, record, and update three-table `human.toml`."""

import json
import re
import tomllib
from pathlib import Path

import pytest
from conftest import run_command
from helpers import (
    TYPOS,
    a_clean,
    a_jacket_naming,
    a_move,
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
from comment_review.desk.proof.mark import Shape
from comment_review.flows.bus import CopiesReturned, handle
from comment_review.flows.human import (
    CodeConcernRecord,
    ConcernClaim,
    HumanLedger,
    MatterDecision,
    QuestionRecord,
    corrections_to_matter,
    format_human_ledger,
    read_human_ledger,
    upsert_ledger,
)
from comment_review.flows.page_for import page_of
from comment_review.flows.proof_io import save_batch, save_proof

F0 = "m.py@f0"
B1 = "m.py@b1"
LICENCE = "# Licensed under the example terms."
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


def _query_mark(at: str, reason: str, *, settles: str = "the author") -> dict:
    mark = a_query(at, Shape.HUMAN_REVIEW_NECESSARY)
    mark["reason"] = reason
    mark["claim"]["settles"] = settles
    return mark


def test_show_and_record_matter_approval_from_copy_clears_check(
    tmp_path, monkeypatch, capsys
):
    _root, binder = _repo_with_matter(tmp_path)
    copy = copies_over(binder, {"ownership-context": {"m.py@b0": a_clean("m.py@b0")}})[
        0
    ]
    copy["sheets"][0]["marks"].append(
        a_move("m.py@f0", "m.py@b0", change=LICENCE, reads=f"# body\n{LICENCE}\n")
    )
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
    assert "ownership-context" in out
    assert F0 in out
    assert "matter_approval" in out
    assert "status: pending" in out
    assert re.search(r"[0-9a-f]{12}", out)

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
        "--kind",
        "matter_approval",
        "--answer",
        "yes",
    )
    assert code == report.OK, out
    assert human_path.is_file()
    loaded, problems = read_human_ledger(
        human_path.read_text(encoding="utf-8"), str(human_path)
    )
    assert problems == []
    ([expected], declined) = corrections_to_matter([returned(copy)], HumanLedger())
    assert declined == []
    assert loaded.matter_approvals == (
        MatterDecision(
            expected.role, expected.at, expected.action, expected.digest, True, "yes"
        ),
    )

    check_args = ("--edit-copy", str(copy_path), "--binder", str(binder_path))
    code, out = run_command(
        monkeypatch, capsys, check_command, *check_args, "--human", str(human_path)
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
    assert text.count("[[matter_approval]]") == 1
    assert "[[answer]]" not in text
    loaded, problems = read_human_ledger(text, str(human_path))
    assert problems == []
    assert loaded.matter_approvals == (
        MatterDecision(
            expected.role, expected.at, expected.action, expected.digest, False, "no"
        ),
    )

    code, out = run_command(
        monkeypatch, capsys, check_command, *check_args, "--human", str(human_path)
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
    assert "status: declined" in out


def test_jacket_stage_code_concern_binds_both_roles_and_survives_withdrawal(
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

    code, out = run_command(monkeypatch, capsys, human_command, *jacket_flags, "--show")
    assert code == report.OK, out
    assert out.count("kind: code_concern") == 2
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
    loaded, problems = read_human_ledger(
        human_path.read_text(encoding="utf-8"), str(human_path)
    )
    assert problems == []
    assert loaded.code_concerns == (
        CodeConcernRecord(
            B1,
            (
                ConcernClaim("block-context", "branch A is unreachable"),
                ConcernClaim("function-context", "helper duplicates guard"),
            ),
            "Confirmed as intentional",
        ),
    )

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

    # Role A withdraws; check still shows Role B's claim answered.
    code, out = run_command(
        monkeypatch,
        capsys,
        check_command,
        "--edit-copy",
        str(copy_paths[1]),
        "--binder",
        str(binder_path),
        "--human",
        str(human_path),
    )
    assert code == report.ASKS_THE_HUMAN, out
    assert "Confirmed as intentional" in out


def test_multiline_answer_at_file_and_control_escapes_round_trip(
    tmp_path, monkeypatch, capsys
):
    binder = a_real_binder_over(tmp_path / "repo", {B1: BASE})
    copy = copies_over(
        binder, {"block-context": {B1: _query_mark(B1, "does this match?")}}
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
    assert parsed["question"][0]["answer"] == expected
    loaded, problems = read_human_ledger(toml_text, str(human_path))
    assert problems == []
    assert loaded.questions[0].answer == expected

    tricky = HumanLedger(
        questions=(
            QuestionRecord(
                "block-context",
                B1,
                'Q: "a\\b"\t\x08\x0c\r\n\x01\x7f',
                "A: \b\f\t\r\n\x1f\x7f",
            ),
        )
    )
    serialized, problems = format_human_ledger(tricky, "mem.toml")
    assert problems == [] and serialized is not None
    assert read_human_ledger(serialized, "mem.toml") == (tricky, [])


def test_turn_answers_with_from_proof_isolates_mark_stage_prompts(
    tmp_path, monkeypatch, capsys
):
    root = tmp_path / "repo"
    (root / CITED).parent.mkdir(parents=True)
    (root / CITED).write_bytes((Path(__file__).parents[1] / CITED).read_bytes())
    (root / "m.py").write_text(
        f"{LICENCE}\n\n# body\nv0 = 0\n\n{TYPOS}\n", encoding="utf-8"
    )
    page = page_of(root / "m.py", rel="m.py")
    assert isinstance(page, Page), page
    binder = bind([page], read_from={"root": str(root)})
    by_role = {
        "ownership-context": {"m.py@b0": a_clean("m.py@b0"), B1: a_clean(B1)},
        "block-context": {
            "m.py@b0": a_clean("m.py@b0"),
            B1: patched(B1)["block-context"][B1],
        },
        "function-context": {
            "m.py@b0": a_clean("m.py@b0"),
            B1: patched(B1)["function-context"][B1],
        },
    }
    wires = copies_over(binder, by_role)
    for wire in wires:
        if wire["role"] == "ownership-context":
            wire["sheets"][0]["marks"].append(
                a_move(
                    "m.py@f0", "m.py@b0", change=LICENCE, reads=f"# body\n{LICENCE}\n"
                )
            )
    copies = [returned(wire, wire["role"]) for wire in wires]
    ([approval], _) = corrections_to_matter(copies, HumanLedger())
    ledger = upsert_ledger(HumanLedger(), approval, "yes")
    out, result = handle(CopiesReturned("4c", copies, binder, root, None, ledger))
    assert result is not None and result.batch is not None, out

    proof_path = tmp_path / "proof.json"
    batch_path = tmp_path / "batch.json"
    save_proof(proof_path, result.proof)
    save_batch(batch_path, result.batch)

    block_slots = result.batch["block-context"]
    func_slots = result.batch["function-context"]
    own_slots = result.batch["ownership-context"]

    def _fill_slot(slot: dict, role: str) -> dict:
        if slot["address"] == B1 and role == "block-context":
            return {
                **slot,
                "instruction": "query",
                "claim": {
                    "shape": "human-review-necessary",
                    "attempted": "checked module",
                    "settles": "the author",
                },
                "reason": "which claim stands?",
            }
        if slot["question"] == "placement":
            return {**slot, "instruction": "agree", "reason": "ok"}
        return {
            **slot,
            "instruction": "clean",
            "reason": "composed text reads accurately",
            "sources": a_source(),
        }

    block_answers = _write_json(
        tmp_path / "block_answers.json",
        {"block-context": [_fill_slot(s, "block-context") for s in block_slots]},
    )
    func_answers = _write_json(
        tmp_path / "func_answers.json",
        {"function-context": [_fill_slot(s, "function-context") for s in func_slots]},
    )
    own_answers = _write_json(
        tmp_path / "own_answers.json",
        {"ownership-context": [_fill_slot(s, "ownership-context") for s in own_slots]},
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
    assert F0 not in out
    assert "matter_approval" not in out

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
        "--answers",
        f"ownership-context={own_answers}",
        "--proof-out",
        str(tmp_path / "proof2.json"),
        "--human",
        str(human_path),
    )
    assert code == report.ASKS_THE_HUMAN, out
    assert "Keep edited one" in out


def test_recast_prose_flag_is_removed_and_recast_on_f_is_refused(
    tmp_path, monkeypatch, capsys
):
    with pytest.raises(SystemExit) as exc:
        run_command(
            monkeypatch,
            capsys,
            human_command,
            "--at",
            F0,
            "--recast-prose",
            RECAST,
            "--reason",
            "style",
            "--show",
            with_stderr=True,
        )
    assert exc.value.code == report.UNREADABLE
    assert "unrecognized arguments" in capsys.readouterr().err

    root, binder = _repo_with_matter(tmp_path)
    wire = copies_over(binder, {"ownership-context": {"m.py@b0": a_clean("m.py@b0")}})[
        0
    ]
    wire["sheets"][0]["marks"].append(
        a_move("m.py@f0", "m.py@b0", change=LICENCE, reads=f"# body\n{LICENCE}\n")
    )
    copies = [returned(wire, wire["role"])]
    ([approval], _) = corrections_to_matter(copies, HumanLedger())
    approved = upsert_ledger(HumanLedger(), approval, "yes")
    out, result = handle(CopiesReturned("4a", copies, binder, root, None, approved))
    assert result is not None, out
    proof_path = tmp_path / "proof.json"
    save_proof(proof_path, result.proof)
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
        RECAST,
        "--reason",
        "house phrasing",
        "--proof-out",
        str(final_path),
    )
    assert code == report.BROKEN, out
    assert "f place" in out
    assert not final_path.exists()


def test_ambiguous_queries_kind_filter_blank_fields_and_corrupt_toml(
    tmp_path, monkeypatch, capsys
):
    binder = a_real_binder_over(tmp_path / "repo", {B1: BASE})
    wires = copies_over(
        binder,
        {
            "block-context": {B1: _query_mark(B1, "first question about wording")},
            "function-context": {
                B1: _query_mark(
                    B1, "second question about scope", settles="code concern"
                )
            },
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
    assert "pass --kind" in out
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
        "--kind",
        "code_concern",
        "--answer",
        "keep scope",
    )
    assert code == report.OK, out
    loaded, problems = read_human_ledger(
        human_path.read_text(encoding="utf-8"), str(human_path)
    )
    assert problems == []
    assert loaded.code_concerns == (
        CodeConcernRecord(
            B1,
            (ConcernClaim("function-context", "second question about scope"),),
            "keep scope",
        ),
    )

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
        "--question",
        "   ",
        "--answer",
        "yes",
    )
    assert code == report.BROKEN, out
    assert "--question must not be empty or whitespace" in out

    corrupt = tmp_path / "corrupt.toml"
    corrupt.write_text("[[question\n", encoding="utf-8")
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
    assert corrupt.read_text(encoding="utf-8") == "[[question\n"

    assert cli_main.Command.HUMAN in cli_main.COMMANDS


def test_expand_args_runs_before_validate_args(tmp_path, monkeypatch, capsys):
    _root, binder = _repo_with_matter(tmp_path)
    copy = copies_over(binder, {"block-context": {"m.py@b0": a_clean("m.py@b0")}})[0]
    copy_path = _write_json(tmp_path / "copy.json", copy)
    missing = tmp_path / "does-not-exist.txt"

    code, out = run_command(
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
    assert code == report.UNREADABLE, out
    assert "does-not-exist.txt" in out


def test_from_answers_skips_null_template_slots_and_refuses_duplicate_filled(
    tmp_path, monkeypatch, capsys
):
    root = tmp_path / "repo"
    binder = a_real_binder_over(root, {"m.py@b1": TYPOS, "m.py@b2": TYPOS})
    marks = {
        **patched("m.py@b1"),
        "block-context": {
            **patched("m.py@b1")["block-context"],
            **patched("m.py@b2")["block-context"],
        },
        "function-context": {
            **patched("m.py@b1")["function-context"],
            **patched("m.py@b2")["function-context"],
        },
    }
    copies = [returned(wire) for wire in copies_over(binder, marks)]
    out, result = handle(CopiesReturned("4c", copies, binder, root))
    assert result is not None and result.batch, out
    batch_path = tmp_path / "batch.json"
    save_batch(batch_path, result.batch)
    slots = result.batch["block-context"]
    assert len(slots) == 2

    filled_1 = {
        **slots[0],
        "instruction": "query",
        "reason": "needs author",
        "claim": {
            "shape": str(Shape.HUMAN_REVIEW_NECESSARY),
            "attempted": "checked",
            "settles": "the author",
        },
    }
    filled_2 = {
        **slots[1],
        "instruction": "clean",
        "reason": "fine",
        "sources": a_source(),
    }
    shard1 = _write_json(tmp_path / "s1.json", {"block-context": [filled_1, slots[1]]})
    shard2 = _write_json(tmp_path / "s2.json", {"block-context": [slots[0], filled_2]})

    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--sent",
        str(batch_path),
        "--from-answers",
        f"block-context={shard1}",
        "--from-answers",
        f"block-context={shard2}",
        "--show",
    )
    assert code == report.OK, out
    assert "needs author" in out

    dup_entry = a_typed_answer(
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
    a1 = _write_json(tmp_path / "a1.json", {"block-context": [dup_entry]})
    a2 = _write_json(tmp_path / "a2.json", {"block-context": [dup_entry]})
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


def test_from_answers_single_shard_batch_skips_unsent_template_slot(
    tmp_path, monkeypatch, capsys
):
    root = tmp_path / "repo"
    binder = a_real_binder_over(root, {"m.py@b1": TYPOS, "m.py@b2": TYPOS})
    marks = {
        "block-context": {
            **patched("m.py@b1")["block-context"],
            **patched("m.py@b2")["block-context"],
        },
        "function-context": {
            **patched("m.py@b1")["function-context"],
            **patched("m.py@b2")["function-context"],
        },
    }
    copies = [returned(wire) for wire in copies_over(binder, marks)]
    out, result = handle(CopiesReturned("4c", copies, binder, root))
    assert result is not None and result.batch, out
    slots = result.batch["block-context"]
    assert len(slots) == 2

    shard1_batch = _write_json(
        tmp_path / "shard1_batch.json", {"block-context": [slots[0]]}
    )
    filled_1 = {
        **slots[0],
        "instruction": "query",
        "reason": "needs author",
        "claim": {
            "shape": str(Shape.HUMAN_REVIEW_NECESSARY),
            "attempted": "checked",
            "settles": "the author",
        },
    }
    shard1 = _write_json(tmp_path / "s1.json", {"block-context": [filled_1, slots[1]]})
    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--sent",
        str(shard1_batch),
        "--from-answers",
        f"block-context={shard1}",
        "--show",
    )
    assert code == report.OK, out
    assert "needs author" in out


def test_from_answers_prefers_batch_slot_root_over_from_proof(
    tmp_path, monkeypatch, capsys
):
    root = tmp_path / "repo"
    other = tmp_path / "other"
    other.mkdir()
    binder = a_real_binder_over(root, {"m.py@b1": TYPOS})
    copies = [returned(wire) for wire in copies_over(binder, patched("m.py@b1"))]
    out, result = handle(CopiesReturned("4c", copies, binder, root))
    assert result is not None and result.batch, out

    proof_wire = result.proof.serialize()
    proof_wire["read_from"] = {"root": str(other)}
    for entry in proof_wire["edit_copies"]:
        entry["read_from"] = {"root": str(other)}
    proof_path = _write_json(tmp_path / "proof.json", proof_wire)
    batch_path = tmp_path / "batch.json"
    save_batch(batch_path, result.batch)
    (slot,) = result.batch["block-context"]
    filled = {
        **slot,
        "instruction": "clean",
        "reason": "reads true",
        "sources": a_source(),
    }
    ans_path = _write_json(tmp_path / "ans.json", {"block-context": [filled]})
    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--sent",
        str(batch_path),
        "--from-answers",
        f"block-context={ans_path}",
        "--from-proof",
        str(proof_path),
        "--show",
        with_stderr=True,
    )
    assert code == report.OK, out
    assert "does not resolve" not in out


def test_from_answers_without_checkout_root_is_unreadable(
    tmp_path, monkeypatch, capsys
):
    root = tmp_path / "repo"
    binder = a_real_binder_over(root, {"m.py@b1": TYPOS})
    copies = [returned(wire) for wire in copies_over(binder, patched("m.py@b1"))]
    out, result = handle(CopiesReturned("4c", copies, binder, root))
    assert result is not None and result.batch, out
    (slot,) = result.batch["block-context"]
    slot_no_root = {k: v for k, v in slot.items() if k != "read_from"}
    batch_path = _write_json(tmp_path / "batch.json", {"block-context": [slot_no_root]})
    filled = {
        **slot_no_root,
        "instruction": "query",
        "reason": "needs author",
        "claim": {
            "shape": str(Shape.HUMAN_REVIEW_NECESSARY),
            "attempted": "checked",
            "settles": "the author",
        },
    }
    ans_path = _write_json(tmp_path / "ans.json", {"block-context": [filled]})
    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--sent",
        str(batch_path),
        "--from-answers",
        f"block-context={ans_path}",
        "--show",
        with_stderr=True,
    )
    assert code == report.UNREADABLE, out
    assert "no checkout root in batch slots; pass --from-proof" in out


def test_show_reports_missing_dispatched_copy_on_stderr(tmp_path, monkeypatch, capsys):
    binder = a_real_binder_over(tmp_path / "repo", {B1: BASE})
    wires = copies_over(
        binder,
        {
            "block-context": {B1: _query_mark(B1, "kept question")},
            "function-context": {B1: a_clean(B1)},
        },
    )
    binder_path = _write_json(tmp_path / "binder.json", binder.serialize())
    kept_path = _write_json(tmp_path / "block-context.json", wires[0])
    missing_path = tmp_path / "function-context.json"
    jacket_flags = a_jacket_naming(binder_path, [kept_path, missing_path])

    code, out = run_command(
        monkeypatch, capsys, human_command, *jacket_flags, "--show", with_stderr=True
    )
    assert code == report.BROKEN, out
    assert "not returned" in out
    assert "function-context" in out
    assert "kept question" in out


def test_show_reports_rejected_turn_answer_notes_on_stderr(
    tmp_path, monkeypatch, capsys
):
    root = tmp_path / "repo"
    binder = a_real_binder_over(root, {"m.py@b1": TYPOS, "m.py@b2": TYPOS})
    marks = {
        "block-context": {
            **patched("m.py@b1")["block-context"],
            **patched("m.py@b2")["block-context"],
        },
        "function-context": {
            **patched("m.py@b1")["function-context"],
            **patched("m.py@b2")["function-context"],
        },
    }
    copies = [returned(wire) for wire in copies_over(binder, marks)]
    out, result = handle(CopiesReturned("4c", copies, binder, root))
    assert result is not None and result.batch, out
    batch_path = tmp_path / "batch.json"
    save_batch(batch_path, result.batch)
    slots = result.batch["block-context"]
    valid_query = {
        **slots[0],
        "instruction": "query",
        "reason": "visible author question",
        "claim": {
            "shape": str(Shape.HUMAN_REVIEW_NECESSARY),
            "attempted": "checked",
            "settles": "the author",
        },
    }
    invalid_answer = {
        **slots[1],
        "instruction": "banana",
        "reason": "not an instruction",
    }
    ans_path = _write_json(
        tmp_path / "ans.json", {"block-context": [valid_query, invalid_answer]}
    )
    code, out = run_command(
        monkeypatch,
        capsys,
        human_command,
        "--sent",
        str(batch_path),
        "--from-answers",
        f"block-context={ans_path}",
        "--show",
        with_stderr=True,
    )
    assert code == report.BROKEN, out
    assert "banana" in out
    assert "visible author question" in out
