"""The `diff_mark` command: inspect turn batch slots and file validated answers."""

import json
from pathlib import Path

from conftest import run_command
from helpers import (
    BASE,
    DOS,
    TYPOS,
    a_clean,
    a_correct_setting,
    a_move,
    a_real_binder_over,
    copies_over,
    patched,
    returned,
)

from comment_review.commands import check as check_command
from comment_review.commands import diff_mark as diff_mark_command
from comment_review.commands import report
from comment_review.commands import turn as turn_command
from comment_review.flows.bus import CopiesReturned, handle
from comment_review.flows.proof_io import save_batch, save_proof


def _write_escalation(tmp_path: Path) -> tuple[Path, Path, Path]:
    """Write a real contested escalation proof and batch."""
    root = tmp_path / "repo"
    binder = a_real_binder_over(root, {"m.py@b1": BASE.rstrip("\n")})
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting(
                        "m.py@b1", "two", "# one\n# TWO\n# three"
                    )
                },
                "function-context": {
                    "m.py@b1": a_correct_setting(
                        "m.py@b1", "two", "# one\n# dos\n# three"
                    )
                },
            },
        )
    ]
    out, result = handle(CopiesReturned("4c", copies, binder, root, None))
    assert result is not None and result.batch, out
    proof_path = tmp_path / "proof0.json"
    batch_path = tmp_path / "batch1.json"
    save_proof(proof_path, result.proof)
    save_batch(batch_path, result.batch)
    return root, proof_path, batch_path


def _write_composition(tmp_path: Path) -> tuple[Path, Path, Path]:
    """Write a real composition proof and batch; return `(repo, proof, batch)`."""
    root = tmp_path / "repo"
    binder = a_real_binder_over(root, {"m.py@b1": TYPOS.rstrip("\n")})
    copies = [returned(wire) for wire in copies_over(binder, patched("m.py@b1"))]
    out, result = handle(CopiesReturned("4c", copies, binder, root, None))
    assert result is not None and result.batch, out
    proof_path = tmp_path / "proof0.json"
    batch_path = tmp_path / "batch1.json"
    save_proof(proof_path, result.proof)
    save_batch(batch_path, result.batch)
    return root, proof_path, batch_path


def _write_placement(tmp_path: Path) -> tuple[Path, Path, Path]:
    """Write a real open-move placement proof and batch."""
    root = tmp_path / "repo"
    binder = a_real_binder_over(
        root, {"m.py@b1": BASE.rstrip("\n"), "m.py@b2": "# four\n# five\n# six"}
    )
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_move(
                        "m.py@b1",
                        "m.py@b2",
                        change="# two\n",
                        reads="# four\n# five\n# six\n# two\n",
                    ),
                    "m.py@b2": a_clean("m.py@b2"),
                },
                "module-context": {
                    "m.py@b1": a_clean("m.py@b1"),
                    "m.py@b2": a_clean("m.py@b2"),
                },
            },
        )
    ]
    out, result = handle(CopiesReturned("4c", copies, binder, root, None))
    assert result is not None and result.batch, out
    proof_path = tmp_path / "proof0.json"
    batch_path = tmp_path / "batch1.json"
    save_proof(proof_path, result.proof)
    save_batch(batch_path, result.batch)
    return root, proof_path, batch_path


def test_diff_mark_is_in_COMMANDS():
    from comment_review.__main__ import COMMANDS

    assert "diff_mark" in COMMANDS


class TestShowMode:
    def test_show_renders_escalation_diff3_with_markers_on_own_lines(
        self, tmp_path, monkeypatch, capsys
    ):
        _, _, batch_path = _write_escalation(tmp_path)
        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--role",
            "block-context",
            "--show",
        )
        assert code == report.OK, out
        lines = out.splitlines()
        assert "<<<<<<< conflict" in lines
        assert "||||||| base" in lines
        assert "======= block-context" in lines
        assert "======= function-context" in lines
        assert ">>>>>>> end" in lines
        assert "sides: block-context, function-context" in out

    def test_show_renders_composition_raw_text_and_diff3(
        self, tmp_path, monkeypatch, capsys
    ):
        _, _, batch_path = _write_composition(tmp_path)
        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--show",
        )
        assert code == report.OK, out
        assert "question: composition" in out
        assert "raw_text:" in out
        assert "diff3:" in out
        assert out.index("raw_text:") < out.index("diff3:")
        lines = out.splitlines()
        assert "<<<<<<< conflict" in lines
        assert "||||||| base" in lines
        assert "======= block-context" in lines
        assert "======= function-context" in lines
        assert ">>>>>>> end" in lines

    def test_show_renders_placement_move_details(self, tmp_path, monkeypatch, capsys):
        _, _, batch_path = _write_placement(tmp_path)
        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--role",
            "module-context",
            "--address",
            "m.py@b1",
            "--to",
            "m.py@b2",
            "--show",
        )
        assert code == report.OK, out
        assert "question: placement" in out
        assert "to: m.py@b2" in out
        assert "block-context" in out
        assert "# two" in out

    def test_show_refuses_missing_role_or_unknown_address(
        self, tmp_path, monkeypatch, capsys
    ):
        _, _, batch_path = _write_escalation(tmp_path)
        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--role",
            "ownership-context",
            "--show",
        )
        assert code == report.BROKEN, out
        assert "no slots were sent to ownership-context" in out

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--role",
            "block-context",
            "--address",
            "m.py@b99",
            "--show",
        )
        assert code == report.BROKEN, out
        assert "m.py@b99" in out


class TestFilingMode:
    def test_escalation_correct_with_at_path_and_auto_verbatim_roundtrips(
        self, tmp_path, monkeypatch, capsys
    ):
        root, proof_path, batch_path = _write_escalation(tmp_path)
        change_file = tmp_path / "change.txt"
        reason_file = tmp_path / "reason.txt"
        change_file.write_text(DOS, encoding="utf-8")
        reason_file.write_text("adopting the cited comment text\n", encoding="utf-8")
        block_ans = tmp_path / "block.json"
        func_ans = tmp_path / "func.json"

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(block_ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "correct",
            "--change",
            f"@{change_file}",
            "--reason",
            f"@{reason_file}",
            "--cite",
            "m.py:1",
        )
        assert code == report.OK, out
        assert "1/1 answered, 0 remaining" in out
        saved = json.loads(block_ans.read_text(encoding="utf-8"))
        assert list(saved) == ["block-context"]
        assert saved["block-context"][0]["sources"] == [
            {"cite": "m.py:1", "verbatim": "v0 = 0"}
        ]
        assert saved["block-context"][0]["reason"] == "adopting the cited comment text"

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(func_ans),
            "--role",
            "function-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "hold",
            "--reason",
            "stands as filed",
        )
        assert code == report.OK, out

        code, out = run_command(
            monkeypatch,
            capsys,
            check_command,
            "--answers",
            str(block_ans),
            "--sent",
            str(batch_path),
            "--role",
            "block-context",
            "--repo",
            str(root),
        )
        assert code == report.OK, out

        code, out = run_command(
            monkeypatch,
            capsys,
            turn_command,
            "--proof",
            str(proof_path),
            "--answers",
            f"block-context={block_ans}",
            "--answers",
            f"function-context={func_ans}",
            "--proof-out",
            str(tmp_path / "proof1.json"),
        )
        assert code == report.OK, out

    def test_escalation_agree_and_hold_exits_ok(self, tmp_path, monkeypatch, capsys):
        _, proof_path, batch_path = _write_escalation(tmp_path)
        block_ans = tmp_path / "block.json"
        func_ans = tmp_path / "func.json"

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(block_ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "agree",
            "--side",
            "nobody",
            "--reason",
            "bad side",
        )
        assert code == report.BROKEN, out
        assert "nobody" in out
        assert not block_ans.exists()

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(block_ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "agree",
            "--side",
            "function-context",
            "--reason",
            "adopts theirs",
        )
        assert code == report.OK, out

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(func_ans),
            "--role",
            "function-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "hold",
            "--reason",
            "keeps mine",
        )
        assert code == report.OK, out

        code, out = run_command(
            monkeypatch,
            capsys,
            turn_command,
            "--proof",
            str(proof_path),
            "--answers",
            f"block-context={block_ans}",
            "--answers",
            f"function-context={func_ans}",
            "--proof-out",
            str(tmp_path / "proof1.json"),
        )
        assert code == report.OK, out

    def test_escalation_agree_and_withdraw_routes_to_chief(
        self, tmp_path, monkeypatch, capsys
    ):
        _, proof_path, batch_path = _write_escalation(tmp_path)
        block_ans = tmp_path / "block.json"
        func_ans = tmp_path / "func.json"

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(block_ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "agree",
            "--side",
            "function-context",
            "--reason",
            "adopts theirs",
        )
        assert code == report.OK, out

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(func_ans),
            "--role",
            "function-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "withdraw",
            "--reason",
            "stepping back",
        )
        assert code == report.OK, out

        proof_out = tmp_path / "proof1.json"
        code, out = run_command(
            monkeypatch,
            capsys,
            turn_command,
            "--proof",
            str(proof_path),
            "--answers",
            f"block-context={block_ans}",
            "--answers",
            f"function-context={func_ans}",
            "--proof-out",
            str(proof_out),
        )
        assert code == report.REREADS, out
        assert "copy-chief" in out

    def test_composition_withdraw_files_and_passes_check(
        self, tmp_path, monkeypatch, capsys
    ):
        root, proof_path, batch_path = _write_composition(tmp_path)
        block_ans = tmp_path / "block.json"
        func_ans = tmp_path / "func.json"

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(block_ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "withdraw",
            "--reason",
            "retracting line 1 edit",
        )
        assert code == report.OK, out

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(func_ans),
            "--role",
            "function-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "clean",
            "--reason",
            "keeping my line 3 edit",
            "--cite",
            "m.py:1",
        )
        assert code == report.OK, out

        code, out = run_command(
            monkeypatch,
            capsys,
            check_command,
            "--answers",
            str(block_ans),
            "--sent",
            str(batch_path),
            "--role",
            "block-context",
            "--repo",
            str(root),
        )
        assert code == report.OK, out

        proof_out = tmp_path / "proof1.json"
        code, out = run_command(
            monkeypatch,
            capsys,
            turn_command,
            "--proof",
            str(proof_path),
            "--answers",
            f"block-context={block_ans}",
            "--answers",
            f"function-context={func_ans}",
            "--proof-out",
            str(proof_out),
        )
        assert code == report.REREADS, out
        saved = json.loads(proof_out.read_text(encoding="utf-8"))
        place = next(p for p in saved["places"] if p["address"] == "m.py@b1")
        assert place["text"] == "# teh count\n# of the items\n# and the sum"
        assert place["sides"] == {
            "function-context": "# teh count\n# of the items\n# and the sum"
        }

    def test_composition_clean_and_query_pass_check_and_route_to_chief(
        self, tmp_path, monkeypatch, capsys
    ):
        root, proof_path, batch_path = _write_composition(tmp_path)
        block_ans = tmp_path / "block.json"
        func_ans = tmp_path / "func.json"

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(block_ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "clean",
            "--reason",
            "composed wording reads true",
            "--cite",
            "m.py:1",
        )
        assert code == report.OK, out

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(func_ans),
            "--role",
            "function-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "query",
            "--shape",
            "unable-to-determine",
            "--attempted",
            "checked the file",
            "--settles",
            "the caller",
            "--reason",
            "unclear without caller",
        )
        assert code == report.OK, out

        for role, path in (
            ("block-context", block_ans),
            ("function-context", func_ans),
        ):
            code, out = run_command(
                monkeypatch,
                capsys,
                check_command,
                "--answers",
                str(path),
                "--sent",
                str(batch_path),
                "--role",
                role,
                "--repo",
                str(root),
            )
            assert code == report.OK, out

        code, out = run_command(
            monkeypatch,
            capsys,
            turn_command,
            "--proof",
            str(proof_path),
            "--answers",
            f"block-context={block_ans}",
            "--answers",
            f"function-context={func_ans}",
            "--proof-out",
            str(tmp_path / "proof1.json"),
        )
        assert code == report.REREADS, out
        assert "copy-chief" in out

    def test_placement_agree_and_stet_and_reject_stray_side(
        self, tmp_path, monkeypatch, capsys
    ):
        root, _, batch_path = _write_placement(tmp_path)
        ans = tmp_path / "mod.json"

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(ans),
            "--role",
            "module-context",
            "--address",
            "m.py@b1",
            "--to",
            "m.py@b2",
            "--instruction",
            "agree",
            "--side",
            "block-context",
            "--reason",
            "fits",
        )
        assert code == report.BROKEN, out
        assert "--side" in out
        assert not ans.exists()

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(ans),
            "--role",
            "module-context",
            "--address",
            "m.py@b1",
            "--to",
            "m.py@b2",
            "--instruction",
            "stet",
            "--reason",
            "belongs at origin",
        )
        assert code == report.OK, out

        # Default replaces the previous placement answer.
        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(ans),
            "--role",
            "module-context",
            "--address",
            "m.py@b1",
            "--to",
            "m.py@b2",
            "--instruction",
            "agree",
            "--reason",
            "actually fits destination",
        )
        assert code == report.OK, out
        saved = json.loads(ans.read_text(encoding="utf-8"))
        assert len(saved["module-context"]) == 1
        assert saved["module-context"][0]["instruction"] == "agree"

        code, out = run_command(
            monkeypatch,
            capsys,
            check_command,
            "--answers",
            str(ans),
            "--sent",
            str(batch_path),
            "--role",
            "module-context",
            "--repo",
            str(root),
        )
        assert code == report.OK, out

    def test_append_composes_two_patches_and_refuses_conflict(
        self, tmp_path, monkeypatch, capsys
    ):
        root, _, batch_path = _write_escalation(tmp_path)
        ans = tmp_path / "block.json"

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "patch",
            "--change",
            "# ONE\n# TWO\n# three",
            "--reason",
            "first mend",
            "--cite",
            "m.py:1",
        )
        assert code == report.OK, out

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "patch",
            "--append",
            "--change",
            "# one\n# TWO\n# THREE",
            "--reason",
            "second mend",
            "--cite",
            "m.py:1",
        )
        assert code == report.OK, out
        saved = json.loads(ans.read_text(encoding="utf-8"))
        assert len(saved["block-context"]) == 2

        before = ans.read_bytes()
        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "patch",
            "--append",
            "--change",
            "# uno\n# TWO\n# three",
            "--reason",
            "conflicting mend",
            "--cite",
            "m.py:1",
        )
        assert code == report.BROKEN, out
        assert ans.read_bytes() == before

        code, out = run_command(
            monkeypatch,
            capsys,
            check_command,
            "--answers",
            str(ans),
            "--sent",
            str(batch_path),
            "--role",
            "block-context",
            "--repo",
            str(root),
        )
        assert code == report.OK, out

    def test_clear_removes_existing_answer_and_refuses_when_absent(
        self, tmp_path, monkeypatch, capsys
    ):
        _, _, batch_path = _write_escalation(tmp_path)
        ans = tmp_path / "block.json"

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "hold",
            "--reason",
            "mine",
        )
        assert code == report.OK, out

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--clear",
        )
        assert code == report.OK, out
        assert "0/1 answered, 1 remaining" in out
        assert json.loads(ans.read_text(encoding="utf-8")) == {"block-context": []}

        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--clear",
        )
        assert code == report.BROKEN, out
        assert "no answer placed" in out

    def test_show_with_to_and_no_address_formats_destination_without_none(
        self, tmp_path, monkeypatch, capsys
    ):
        _, _, batch_path = _write_placement(tmp_path)
        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--role",
            "module-context",
            "--to",
            "m.py@b99",
            "--show",
        )
        assert code == report.BROKEN, out
        assert "matching to m.py@b99" in out
        assert "None ->" not in out

    def test_invalid_instruction_with_stray_claim_flag_reports_not_an_answer(
        self, tmp_path, monkeypatch, capsys
    ):
        _, _, batch_path = _write_escalation(tmp_path)
        ans = tmp_path / "block.json"
        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "clean",
            "--side",
            "function-context",
        )
        assert code == report.BROKEN, out
        assert "clean is not an answer to escalation" in out
        assert not ans.exists()

    def test_append_uses_slot_wrap_width_for_rewritten_answers(
        self, tmp_path, monkeypatch, capsys
    ):
        from comment_review.flows.answers import answers_of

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

        root, _proof_path, batch_path = _write_escalation(tmp_path)
        batch = json.loads(batch_path.read_text(encoding="utf-8"))
        slot = batch["block-context"][0]
        slot["wrap_width"] = 72
        slot["raw_text"] = base
        slot["sides"]["block-context"] = base
        batch_path.write_text(json.dumps(batch), encoding="utf-8")
        ans = tmp_path / "block.json"
        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "patch",
            "--reason",
            "update keep to hold",
            "--cite",
            "m.py:1",
            "--change",
            edit_a,
            "--repo",
            str(root),
        )
        assert code == report.OK, out
        code, out = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(batch_path),
            "--answers",
            str(ans),
            "--role",
            "block-context",
            "--address",
            "m.py@b1",
            "--instruction",
            "patch",
            "--reason",
            "update failures to timeouts",
            "--cite",
            "m.py:1",
            "--change",
            edit_b,
            "--append",
            "--repo",
            str(root),
        )
        assert code == report.OK, out
        written = json.loads(ans.read_text(encoding="utf-8"))
        assert len(written["block-context"]) == 2
        composed_72, problems = answers_of(
            "block-context",
            {"m.py@b1": slot},
            written["block-context"],
            lambda _: "unsent",
            root,
        )
        assert problems == []
        wrapped = composed_72["m.py@b1"].serialize()["change"]
        assert len(wrapped.splitlines()) == 2
        assert all(len(line) <= 72 for line in wrapped.splitlines())

        composed_88, problems = answers_of(
            "block-context",
            {"m.py@b1": {**slot, "wrap_width": 88}},
            written["block-context"],
            lambda _: "unsent",
            root,
        )
        assert problems == []
        single = composed_88["m.py@b1"].serialize()["change"]
        assert len(single.splitlines()) == 1


def test_diff_mark_refuses_unowed_change_and_disallowed_admits(tmp_path):
    from comment_review.flows.diff_mark import file_answer

    (tmp_path / "m.py").write_text("x = 1\n", encoding="utf-8")
    ans = tmp_path / "ans.json"
    esc_slot = {
        "address": "m.py@b1",
        "question": "escalation",
        "anchor": "x = 1",
        "raw_text": "# a",
        "sides": {"compact": "# b"},
        "admits": ["patch", "drop", "clean", "query"],
        "read_from": {"root": str(tmp_path)},
    }
    done, broken, unreadable = file_answer(
        slots=[esc_slot],
        answers_path=ans,
        role="compact",
        address="m.py@b1",
        to="",
        instruction="hold",
        claim_values={},
        reason="keep",
        change="# nope",
    )
    assert done is None and not unreadable
    assert any("--change" in msg for msg in broken), broken

    done, broken, unreadable = file_answer(
        slots=[esc_slot],
        answers_path=ans,
        role="compact",
        address="m.py@b1",
        to="",
        instruction="correct",
        claim_values={},
        reason="rewrite",
        change="# c",
        sources=[{"cite": "m.py:1", "verbatim": "x = 1"}],
    )
    assert done is None and not unreadable
    assert any("correct" in msg for msg in broken), broken


def test_file_answer_refuses_dangling_symlink(tmp_path):
    import pytest

    from comment_review.flows.diff_mark import file_answer

    (tmp_path / "m.py").write_text("x = 1\n", encoding="utf-8")
    missing = tmp_path / "missing.json"
    dangling = tmp_path / "dangling.json"
    try:
        dangling.symlink_to(missing)
    except OSError as exc:
        pytest.skip(f"symlinks unavailable: {exc}")
    slot = {
        "address": "m.py@b1",
        "question": "escalation",
        "anchor": "x = 1",
        "raw_text": "# a",
        "sides": {"block-context": "# b"},
        "read_from": {"root": str(tmp_path)},
    }
    done, broken, unreadable = file_answer(
        slots=[slot],
        answers_path=dangling,
        role="block-context",
        address="m.py@b1",
        to="",
        instruction="hold",
        claim_values={},
        reason="keep",
    )
    assert done is None and broken == [] and unreadable
    assert not missing.exists()


def test_load_existing_refuses_dangling_symlink_via_is_symlink(tmp_path, monkeypatch):
    from pathlib import Path

    from comment_review.flows.diff_mark import _load_existing, clear_answer

    target = tmp_path / "dangling.json"
    real_is_symlink = Path.is_symlink

    def fake_is_symlink(self: Path) -> bool:
        if self == target:
            return True
        return real_is_symlink(self)

    monkeypatch.setattr(Path, "is_symlink", fake_is_symlink)
    existing, broken, unreadable = _load_existing(target, "block-context")
    assert existing is None and broken == [] and unreadable
    cleared, clear_broken, clear_unreadable = clear_answer(
        slots=[{"address": "m.py@b1"}],
        answers_path=target,
        role="block-context",
        address="m.py@b1",
        to="",
    )
    assert cleared is None and clear_broken == [] and clear_unreadable


def test_file_answer_without_checkout_root_is_unreadable(tmp_path, monkeypatch, capsys):
    from comment_review.flows.diff_mark import file_answer

    ans = tmp_path / "ans.json"
    slot = {
        "address": "m.py@b1",
        "question": "escalation",
        "anchor": "x = 1",
        "raw_text": "# a",
        "sides": {"block-context": "# b"},
    }
    done, broken, unreadable = file_answer(
        slots=[slot],
        answers_path=ans,
        role="block-context",
        address="m.py@b1",
        to="",
        instruction="hold",
        claim_values={},
        reason="keep",
    )
    assert done is None and broken == []
    assert any(
        "no checkout root in slot" in msg and "pass --repo" in msg for msg in unreadable
    ), unreadable
    assert not ans.exists()

    batch_path = tmp_path / "batch.json"
    batch_path.write_text(json.dumps({"block-context": [slot]}), encoding="utf-8")
    code, out = run_command(
        monkeypatch,
        capsys,
        diff_mark_command,
        "--sent",
        str(batch_path),
        "--answers",
        str(ans),
        "--role",
        "block-context",
        "--address",
        "m.py@b1",
        "--instruction",
        "hold",
        "--reason",
        "keep",
        with_stderr=True,
    )
    assert code == report.UNREADABLE, out
    assert "no checkout root in slot" in out
    assert not ans.exists()
