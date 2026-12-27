"""Typed freeform containers, CLI writers, snapshots, and prose-only `@path`."""

import argparse
import ast
import json
import subprocess
from pathlib import Path

from conftest import ROOT, run_command
from helpers import (
    BASE,
    TWO,
    a_clean,
    a_correct_setting,
    a_real_binder_over,
    taken_in_as_filed,
)

from comment_review.__main__ import COMMANDS, Command
from comment_review.commands import diff_mark as diff_mark_command
from comment_review.commands import disposition as disposition_command
from comment_review.commands import freeform as freeform_command
from comment_review.commands import gather as gather_command
from comment_review.commands import report
from comment_review.commands import stage as stage_command
from comment_review.commands import topology as topology_command
from comment_review.desk.proof.freeform import (
    DecidedFreeformFinding,
    FreeformDecisions,
    FreeformFile,
    FreeformFinding,
    FreeformReport,
)
from comment_review.desk.stages import Kind, Stage
from comment_review.flows.chief_copy import synthesize_chief_copy
from comment_review.flows.distribute import seed
from comment_review.flows.jacket import (
    JACKET_FILE,
    Closed,
    Jacket,
    StageEntry,
    jacket_from_wire,
    jacket_to_wire,
    load_jacket,
    resolved_path,
    save_jacket,
)
from comment_review.flows.proof_io import save_json, save_wire


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    ).stdout.strip()


def _commit(repo: Path) -> None:
    _git(
        repo,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-q",
        "-m",
        "fixture",
    )


def _row(name: str, reads: str, *roles: str, cap: int = 0) -> str:
    return (
        f'[[stage]]\nname = "{name}"\nkind = "editorial"\nreads = "{reads}"\n'
        + (f"cap = {cap}\n" if cap else "")
        + "".join(f'  [[stage.dispatch]]\n  role = "{role}"\n' for role in roles)
    )


def _run_freeform(monkeypatch, capsys, *argv: str) -> tuple[int, str, str]:
    monkeypatch.setattr("sys.argv", ["freeform", *argv])
    code = freeform_command.main()
    got = capsys.readouterr()
    return code, got.out, got.err


def _freeform_run(tmp_path: Path, *, with_compact: bool = False):
    """Committed repo holding `m.py` and `app.js` plus a jacket."""
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"m.py@b1": BASE})
    (repo / "app.js").write_text(
        "// line one\nconst count = 1;\n// line three\n",
        encoding="utf-8",
        newline="\n",
    )
    (repo / "notes.js").write_text(
        "// second file\nconst limit = 2;\n",
        encoding="utf-8",
        newline="\n",
    )
    _git(repo, "init")
    _git(repo, "config", "core.autocrlf", "false")
    _git(repo, "add", ".")
    _commit(repo)
    topology = _row("4a", "original", "block-context") + _row(
        "4c", "revise:4a", "block-context"
    )
    if with_compact:
        topology += _row("6", "revise:4c", "compact", cap=10)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    jacket_file = run_dir / JACKET_FILE
    save_jacket(
        jacket_file,
        Jacket(
            _git(repo, "rev-parse", "HEAD"), ("m.py", "app.js", "notes.js"), topology
        ),
    )
    return repo, run_dir, jacket_file


def _open_stage(tmp_path, monkeypatch, capsys, stage: str) -> None:
    code, out = run_command(
        monkeypatch,
        capsys,
        stage_command,
        "open",
        "--jacket",
        str(tmp_path / "run" / JACKET_FILE),
        "--stage",
        stage,
        "--repo",
        str(tmp_path / "repo"),
        with_stderr=True,
    )
    assert code == 0, out


def _close_stage(
    tmp_path, monkeypatch, capsys, stage: str, chief_path: Path, *extra: str
) -> tuple[int, str, str]:
    monkeypatch.setattr(
        "sys.argv",
        [
            "stage",
            "close",
            "--jacket",
            str(tmp_path / "run" / JACKET_FILE),
            "--stage",
            stage,
            "--chief",
            str(chief_path),
            *extra,
        ],
    )
    code = stage_command.main()
    got = capsys.readouterr()
    return code, got.out, got.err


def _fold_and_chief(tmp_path, monkeypatch, capsys, stage: str) -> Path:
    from comment_review.commands import collate as collate_command

    jacket_file = tmp_path / "run" / JACKET_FILE
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    for stored in jacket.stages[stage].dispatched:
        copy_path = resolved_path(stored, jacket_file)
        copy = json.loads(copy_path.read_text(encoding="utf-8"))
        for sheet in copy["sheets"]:
            for mark in sheet["marks"]:
                if mark["address"] == "m.py@b1":
                    if stage == "4a":
                        mark.update(a_correct_setting("m.py@b1", "two", TWO))
                    else:
                        mark.update(a_clean("m.py@b1"))
        copy_path.write_text(json.dumps(copy), encoding="utf-8")
    code, out = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        stage,
        "--proof-out",
        str(tmp_path / "proof0.json"),
        with_stderr=True,
    )
    if stage == "4a":
        assert code == report.REREADS, out
        closed = taken_in_as_filed(tmp_path, monkeypatch, capsys)
    else:
        assert code == report.OK, out
        from comment_review.flows.proof_io import load_proof

        closed, why = load_proof(tmp_path / "proof0.json")
        assert closed is not None, why
    stage_root = resolved_path(jacket.stages[stage].root, jacket_file)
    chief = synthesize_chief_copy(closed, stage_root)
    chief_path = tmp_path / f"{stage}_chief.json"
    save_json(chief_path, chief.serialize())
    return chief_path


def _copy_and_binder(tmp_path: Path, *, role: str = "block-context", stage: str = "4a"):
    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    (repo / "app.js").write_text(
        "// first note\nconst count = 1;\n// second note\n",
        encoding="utf-8",
        newline="\n",
    )
    (repo / "notes.js").write_text(
        "// other note\nconst limit = 2;\n",
        encoding="utf-8",
        newline="\n",
    )
    from dataclasses import replace

    binder = replace(binder, freeform=("app.js", "notes.js"))
    binder_path = tmp_path / "binder.json"
    save_json(binder_path, binder.serialize())
    copy_wire = seed(binder, role, stage=Stage(stage, Kind.EDITORIAL))
    copy_path = tmp_path / "copy.json"
    save_wire(copy_path, copy_wire)
    return repo, binder_path, copy_path


class TestFreeformContainers:
    def test_report_and_decisions_round_trip(self):
        finding = FreeformFinding(
            at="app.js:1",
            instruction="correct",
            reason="comment disagrees with constant",
            sources=({"cite": "app.js:2", "verbatim": "const count = 1;"},),
            moved_to="notes.js:1",
        )
        query = FreeformFinding(
            at="app.js:3",
            instruction="query",
            reason="cannot determine intent",
            sources=({"cite": "app.js:2", "verbatim": "const count = 1;"},),
            shape="unable-to-determine",
            attempted="checked callers",
            settles="owner confirmation",
        )
        rep = FreeformReport(
            role="block-context",
            stage="4a",
            files=(
                FreeformFile(path="app.js", swept=(1, 2, 3), findings=(finding, query)),
            ),
        )
        parsed_rep, why = FreeformReport.deserialize("findings.json", rep.serialize())
        assert why == []
        assert parsed_rep == rep

        decided = FreeformDecisions(
            stage="4a",
            decisions=(
                DecidedFreeformFinding(
                    at="app.js:1",
                    path="app.js",
                    instruction="correct",
                    roles=("block-context",),
                    reason="fixed count comment",
                    sources=({"cite": "app.js:2", "verbatim": "const count = 1;"},),
                    moved_from="notes.js:1",
                    moved_to="app.js:3",
                ),
            ),
        )
        wire = decided.serialize()
        assert list(wire) == ["stage", "decisions"]
        parsed_dec, why = FreeformDecisions.deserialize("decided.json", wire)
        assert why == []
        assert parsed_dec == decided

    def test_singular_source_rejected_on_finding_and_decision(self):
        bad_finding = {
            "at": "app.js:1",
            "instruction": "correct",
            "reason": "wrong",
            "source": [{"cite": "app.js:2", "verbatim": "const count = 1;"}],
        }
        got, why = FreeformFinding.deserialize("f", bad_finding)
        assert got is None
        assert any("source" in msg and "sources" in msg for msg in why)

        bad_decision = {
            "at": "app.js:1",
            "path": "app.js",
            "instruction": "correct",
            "roles": ["block-context"],
            "reason": "wrong",
            "source": [{"cite": "app.js:2", "verbatim": "const count = 1;"}],
        }
        got_d, why_d = DecidedFreeformFinding.deserialize("d", bad_decision)
        assert got_d is None
        assert any("source" in msg and "sources" in msg for msg in why_d)

    def test_missing_sources_key_rejected(self):
        got, why = FreeformFinding.deserialize(
            "f",
            {"at": "app.js:1", "instruction": "drop", "reason": "unused"},
        )
        assert got is None
        assert any("sources" in msg for msg in why)

    def test_invalid_instructions_and_query_fields_rejected(self):
        for bad_inst in ("clean", "move", "bogus"):
            got, why = FreeformFinding.deserialize(
                "f",
                {
                    "at": "app.js:1",
                    "instruction": bad_inst,
                    "reason": "no",
                    "sources": [],
                },
            )
            assert got is None and why

        got_q, why_q = DecidedFreeformFinding.deserialize(
            "d",
            {
                "at": "app.js:1",
                "path": "app.js",
                "instruction": "query",
                "roles": ["block-context"],
                "reason": "cannot decide query",
                "sources": [],
            },
        )
        assert got_q is None and why_q

        missing_q, why_mq = FreeformFinding.deserialize(
            "f",
            {
                "at": "app.js:1",
                "instruction": "query",
                "reason": "unclear",
                "sources": [],
            },
        )
        assert missing_q is None
        assert any("shape" in msg for msg in why_mq)

        extra_q, why_eq = FreeformFinding.deserialize(
            "f",
            {
                "at": "app.js:1",
                "instruction": "patch",
                "reason": "reword",
                "sources": [],
                "shape": "unable-to-determine",
            },
        )
        assert extra_q is None and why_eq

    def test_swept_bool_and_non_positive_and_path_mismatch_rejected(self):
        bad_file = {
            "path": "app.js",
            "swept": [True, 0],
            "findings": [
                {
                    "at": "notes.js:1",
                    "instruction": "drop",
                    "reason": "wrong file",
                    "sources": [],
                }
            ],
        }
        got, why = FreeformFile.deserialize("file", bad_file)
        assert got is None
        assert any("swept" in msg for msg in why)
        assert any("notes.js" in msg for msg in why)


class TestFreeformCLI:
    def test_registered_without_json_flag_or_command_utf8_console(self):
        assert Command.FREEFORM in COMMANDS
        assert "freeform" in COMMANDS
        path = ROOT / "src" / "comment_review" / "commands" / "freeform.py"
        text = path.read_text(encoding="utf-8")
        assert "--json" not in text
        tree = ast.parse(text)
        calls = [
            node.func.attr
            for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        ]
        assert "utf8_console" not in calls

    def test_sweep_mark_and_clear_round_trip(self, tmp_path, monkeypatch, capsys):
        repo, binder_path, copy_path = _copy_and_binder(tmp_path)
        findings_path = tmp_path / "findings.json"
        reason_file = tmp_path / "reason.txt"
        reason_file.write_text("line 1 contradicts count = 1\n", encoding="utf-8")

        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "sweep",
            "--findings",
            str(findings_path),
            "--binder",
            str(binder_path),
            "--copy",
            str(copy_path),
            "--repo",
            str(repo),
            "--file",
            "app.js",
            "--swept",
            "1,2",
        )
        assert code == 0 and err == "", (out, err)

        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "sweep",
            "--findings",
            str(findings_path),
            "--binder",
            str(binder_path),
            "--copy",
            str(copy_path),
            "--repo",
            str(repo),
            "--file",
            "app.js",
            "--swept",
            "3",
        )
        assert code == 0 and err == "", (out, err)

        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "mark",
            "--findings",
            str(findings_path),
            "--binder",
            str(binder_path),
            "--copy",
            str(copy_path),
            "--repo",
            str(repo),
            "--at",
            "app.js:1",
            "--instruction",
            "correct",
            "--reason",
            f"@{reason_file}",
            "--cite",
            "app.js:2",
        )
        assert code == 0 and err == "", (out, err)
        raw = json.loads(findings_path.read_text(encoding="utf-8"))
        assert raw["role"] == "block-context"
        assert raw["stage"] == "4a"
        assert raw["files"][0]["swept"] == [1, 2, 3]
        assert raw["files"][0]["findings"][0]["sources"] == [
            {"cite": "app.js:2", "verbatim": "const count = 1;"}
        ]
        assert (
            raw["files"][0]["findings"][0]["reason"] == "line 1 contradicts count = 1"
        )

        # --replace narrows swept lines while preserving findings
        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "sweep",
            "--findings",
            str(findings_path),
            "--binder",
            str(binder_path),
            "--copy",
            str(copy_path),
            "--repo",
            str(repo),
            "--file",
            "app.js",
            "--swept",
            "1",
            "--replace",
        )
        assert code == 0, (out, err)
        raw = json.loads(findings_path.read_text(encoding="utf-8"))
        assert raw["files"][0]["swept"] == [1]
        assert len(raw["files"][0]["findings"]) == 1

        # Out-of-bounds swept line rejected on stdout with exit 1
        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "sweep",
            "--findings",
            str(findings_path),
            "--binder",
            str(binder_path),
            "--copy",
            str(copy_path),
            "--repo",
            str(repo),
            "--file",
            "app.js",
            "--swept",
            "99",
        )
        assert code == 1 and err == "" and "99" in out

        # --clear removes finding at app.js:1
        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "mark",
            "--findings",
            str(findings_path),
            "--binder",
            str(binder_path),
            "--copy",
            str(copy_path),
            "--repo",
            str(repo),
            "--at",
            "app.js:1",
            "--clear",
        )
        assert code == 0 and err == "", (out, err)
        raw = json.loads(findings_path.read_text(encoding="utf-8"))
        assert raw["files"][0]["findings"] == []

    def test_mark_refuses_bad_cite_and_non_prose_at_path(
        self, tmp_path, monkeypatch, capsys
    ):
        repo, binder_path, copy_path = _copy_and_binder(tmp_path)
        findings_path = tmp_path / "findings.json"
        cite_file = tmp_path / "cite.txt"
        cite_file.write_text("app.js:2", encoding="utf-8")

        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "mark",
            "--findings",
            str(findings_path),
            "--binder",
            str(binder_path),
            "--copy",
            str(copy_path),
            "--repo",
            str(repo),
            "--at",
            "app.js:1",
            "--instruction",
            "drop",
            "--reason",
            "bad cite",
            "--cite",
            f"@{cite_file}",
        )
        assert code == 1 and err == ""
        assert "@" in out or "cite" in out

        # Path@cue citation resolves against binder pages
        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "mark",
            "--findings",
            str(findings_path),
            "--binder",
            str(binder_path),
            "--copy",
            str(copy_path),
            "--repo",
            str(repo),
            "--at",
            "app.js:1",
            "--instruction",
            "patch",
            "--reason",
            "cross ref",
            "--cite",
            "m.py@b1",
        )
        assert code == 0 and err == "", (out, err)

        # Unreadable findings JSON exits 2 on stderr
        bad_json = tmp_path / "bad.json"
        bad_json.write_text("{not json", encoding="utf-8")
        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "sweep",
            "--findings",
            str(bad_json),
            "--binder",
            str(binder_path),
            "--copy",
            str(copy_path),
            "--repo",
            str(repo),
            "--file",
            "app.js",
            "--swept",
            "1",
        )
        assert code == 2 and out == "" and "bad.json" in err

    def test_decide_validates_stage_roles_and_cites(
        self, tmp_path, monkeypatch, capsys
    ):
        repo, run_dir, jacket_file = _freeform_run(tmp_path)
        _open_stage(tmp_path, monkeypatch, capsys, "4a")
        decided_path = run_dir / "freeform" / "decided_4a.json"

        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "decide",
            "--decided",
            str(decided_path),
            "--jacket",
            str(jacket_file),
            "--stage",
            "4a",
            "--repo",
            str(repo),
            "--at",
            "app.js:1",
            "--instruction",
            "correct",
            "--roles",
            "block-context",
            "--reason",
            "updated comment",
            "--moved-to",
            "notes.js:1",
            "--cite",
            "app.js:2",
        )
        assert code == 0 and err == "", (out, err)
        data = json.loads(decided_path.read_text(encoding="utf-8"))
        assert list(data) == ["stage", "decisions"]
        assert data["stage"] == "4a"
        assert data["decisions"][0]["path"] == "app.js"
        assert data["decisions"][0]["moved_to"] == "notes.js:1"

        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "decide",
            "--decided",
            str(decided_path),
            "--jacket",
            str(jacket_file),
            "--stage",
            "4a",
            "--repo",
            str(repo),
            "--at",
            "app.js:1",
            "--instruction",
            "correct",
            "--roles",
            "not-an-actor",
            "--reason",
            "bad role",
        )
        assert code == 1 and err == "" and "not-an-actor" in out

        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "decide",
            "--decided",
            str(decided_path),
            "--jacket",
            str(jacket_file),
            "--stage",
            "4a",
            "--repo",
            str(repo),
            "--at",
            "missing.js:1",
            "--instruction",
            "drop",
            "--roles",
            "copy-chief",
            "--reason",
            "outside freeform set",
        )
        assert code == 1 and err == "" and "missing.js" in out

    def test_cue_lookup_for_and_writers_refuse_unadmitted_binder(
        self, tmp_path, monkeypatch, capsys
    ):
        from comment_review.flows.freeform import (
            _cue_lookup_for,
            validate_stage_freeform_decisions,
            validate_stage_freeform_report,
        )
        from comment_review.flows.proof_io import load_binder

        repo, binder_path, copy_path = _copy_and_binder(tmp_path)
        wire = json.loads(binder_path.read_text(encoding="utf-8"))
        wire["pages"][0]["reading"]["reader"] = "another-reader"
        binder_path.write_text(json.dumps(wire), encoding="utf-8")
        bad_binder, why = load_binder(binder_path)
        assert bad_binder is not None and not why

        lookup, admit_why = _cue_lookup_for(bad_binder, repo)
        assert lookup is None and any("reading context" in msg for msg in admit_why)

        findings_path = tmp_path / "findings.json"
        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "mark",
            "--findings",
            str(findings_path),
            "--binder",
            str(binder_path),
            "--copy",
            str(copy_path),
            "--repo",
            str(repo),
            "--at",
            "app.js:1",
            "--instruction",
            "correct",
            "--reason",
            "bad reading context",
            "--cite",
            "m.py@b1",
        )
        assert code == 2 and out == "" and "reading context" in err
        assert not findings_path.exists()

        report_obj = FreeformReport(
            role="block-context",
            stage="4a",
            files=(
                FreeformFile(
                    path="app.js",
                    swept=(1,),
                    findings=(
                        FreeformFinding(
                            at="app.js:1",
                            instruction="correct",
                            reason="r",
                            sources=({"cite": "m.py@b1", "verbatim": "x"},),
                        ),
                    ),
                ),
            ),
        )
        rep_problems = validate_stage_freeform_report(
            report_obj,
            where="findings.json",
            stage="4a",
            role="block-context",
            freeform_paths={"app.js"},
            input_root=repo,
            line_counts={"app.js": 3},
            binder=bad_binder,
        )
        assert any("reading context" in msg for msg in rep_problems), rep_problems

        dec_obj = FreeformDecisions(
            stage="4a",
            decisions=(
                DecidedFreeformFinding(
                    at="app.js:1",
                    path="app.js",
                    instruction="correct",
                    roles=("block-context",),
                    reason="r",
                    sources=({"cite": "m.py@b1", "verbatim": "x"},),
                ),
            ),
        )
        dec_problems = validate_stage_freeform_decisions(
            dec_obj,
            where="decided.json",
            stage="4a",
            freeform_paths={"app.js"},
            input_root=repo,
            binder=bad_binder,
        )
        assert any("reading context" in msg for msg in dec_problems), dec_problems

        stage_tmp = tmp_path / "stage_case"
        stage_repo, run_dir, jacket_file = _freeform_run(stage_tmp)
        _open_stage(stage_tmp, monkeypatch, capsys, "4a")
        jacket, _ = load_jacket(jacket_file)
        assert jacket is not None
        stage_binder_path = resolved_path(jacket.stages["4a"].binder, jacket_file)
        stage_wire = json.loads(stage_binder_path.read_text(encoding="utf-8"))
        stage_wire["pages"][0]["reading"]["reader"] = "another-reader"
        stage_binder_path.write_text(json.dumps(stage_wire), encoding="utf-8")
        decided_path = run_dir / "freeform" / "decided_4a.json"
        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "decide",
            "--decided",
            str(decided_path),
            "--jacket",
            str(jacket_file),
            "--stage",
            "4a",
            "--repo",
            str(stage_repo),
            "--at",
            "app.js:1",
            "--instruction",
            "correct",
            "--roles",
            "block-context",
            "--reason",
            "bad reading context",
            "--cite",
            "m.py@b1",
        )
        assert code == 2 and out == "" and "reading context" in err
        assert not decided_path.exists()

    def test_clear_succeeds_after_freeform_file_shrinks(
        self, tmp_path, monkeypatch, capsys
    ):
        repo, binder_path, copy_path = _copy_and_binder(tmp_path)
        findings_path = tmp_path / "findings.json"
        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "mark",
            "--findings",
            str(findings_path),
            "--binder",
            str(binder_path),
            "--copy",
            str(copy_path),
            "--repo",
            str(repo),
            "--at",
            "app.js:3",
            "--instruction",
            "drop",
            "--reason",
            "old note",
        )
        assert code == 0 and err == "", (out, err)
        (repo / "app.js").write_text("// only one line\n", encoding="utf-8")

        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "mark",
            "--findings",
            str(findings_path),
            "--binder",
            str(binder_path),
            "--copy",
            str(copy_path),
            "--repo",
            str(repo),
            "--at",
            "app.js:3",
            "--instruction",
            "drop",
            "--reason",
            "too late",
        )
        assert code == 1 and "line 3 outside 1..1" in out

        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "mark",
            "--findings",
            str(findings_path),
            "--binder",
            str(binder_path),
            "--copy",
            str(copy_path),
            "--repo",
            str(repo),
            "--at",
            "app.js:3",
            "--clear",
        )
        assert code == 0 and err == "", (out, err)
        assert (
            json.loads(findings_path.read_text(encoding="utf-8"))["files"][0][
                "findings"
            ]
            == []
        )

        stage_tmp = tmp_path / "stage_clear"
        stage_repo, run_dir, jacket_file = _freeform_run(stage_tmp)
        _open_stage(stage_tmp, monkeypatch, capsys, "4a")
        decided_path = run_dir / "freeform" / "decided_4a.json"
        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "decide",
            "--decided",
            str(decided_path),
            "--jacket",
            str(jacket_file),
            "--stage",
            "4a",
            "--repo",
            str(stage_repo),
            "--at",
            "app.js:3",
            "--instruction",
            "drop",
            "--roles",
            "block-context",
            "--reason",
            "old decision",
        )
        assert code == 0 and err == "", (out, err)
        (stage_repo / "app.js").write_text("// only one line\n", encoding="utf-8")

        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "decide",
            "--decided",
            str(decided_path),
            "--jacket",
            str(jacket_file),
            "--stage",
            "4a",
            "--repo",
            str(stage_repo),
            "--at",
            "app.js:3",
            "--instruction",
            "drop",
            "--roles",
            "block-context",
            "--reason",
            "too late",
        )
        assert code == 1 and "line 3 outside 1..1" in out

        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "decide",
            "--decided",
            str(decided_path),
            "--jacket",
            str(jacket_file),
            "--stage",
            "4a",
            "--repo",
            str(stage_repo),
            "--at",
            "app.js:3",
            "--clear",
        )
        assert code == 0 and err == "", (out, err)
        assert json.loads(decided_path.read_text(encoding="utf-8"))["decisions"] == []


class TestFreeformStageLifecycle:
    def test_closed_wire_round_trip_and_validation(self):
        sha = "a" * 64
        snap = {"app.js": "b" * 64}
        topology = _row("4a", "original", "block-context")
        jacket = Jacket(
            "0" * 40,
            ("m.py", "app.js"),
            topology,
            {
                "4a": StageEntry(
                    "root",
                    "binder4a.json",
                    (),
                    Closed(
                        chief="chief.json",
                        sha256=sha,
                        freeform_decided="freeform/decided_4a.json",
                        freeform_decided_sha256=sha,
                        freeform_snapshot=snap,
                    ),
                )
            },
        )
        wire = jacket_to_wire(jacket)
        back, why = jacket_from_wire("j", wire)
        assert why == [] and back == jacket

        # Partial freeform_decided without sha256 is rejected
        del wire["stages"]["4a"]["closed"]["freeform_decided_sha256"]
        bad, why = jacket_from_wire("j", wire)
        assert bad is None and why

        # Escaping freeform_snapshot path is rejected
        wire = jacket_to_wire(jacket)
        wire["stages"]["4a"]["closed"]["freeform_snapshot"] = {"../x.js": "b" * 64}
        bad, why = jacket_from_wire("j", wire)
        assert bad is None and why

    def test_close_validates_findings_and_enforces_byte_accounting_and_rollback(
        self, tmp_path, monkeypatch, capsys
    ):
        repo, run_dir, jacket_file = _freeform_run(tmp_path, with_compact=True)
        _open_stage(tmp_path, monkeypatch, capsys, "4a")
        chief_4a = _fold_and_chief(tmp_path, monkeypatch, capsys, "4a")

        jacket, _ = load_jacket(jacket_file)
        assert jacket is not None
        stem = Path(jacket.stages["4a"].dispatched[0]).stem
        bad_findings = run_dir / "freeform" / stem / "findings.json"
        bad_findings.parent.mkdir(parents=True, exist_ok=True)
        bad_findings.write_text(
            json.dumps(
                {
                    "role": "block-context",
                    "stage": "4a",
                    "files": [
                        {
                            "path": "app.js",
                            "swept": [1, 2],
                            "findings": [
                                {
                                    "at": "app.js:1",
                                    "instruction": "correct",
                                    "reason": "legacy singular key",
                                    "source": [
                                        {
                                            "cite": "app.js:2",
                                            "verbatim": "const count = 1;",
                                        }
                                    ],
                                }
                            ],
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        code, out, err = _close_stage(tmp_path, monkeypatch, capsys, "4a", chief_4a)
        assert code == 1 and "sources" in err

        # Fix findings via CLI writer
        bad_findings.unlink()
        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "mark",
            "--findings",
            str(bad_findings),
            "--binder",
            str(resolved_path(jacket.stages["4a"].binder, jacket_file)),
            "--copy",
            str(resolved_path(jacket.stages["4a"].dispatched[0], jacket_file)),
            "--repo",
            str(repo),
            "--at",
            "app.js:1",
            "--instruction",
            "correct",
            "--reason",
            "fixed line one",
            "--cite",
            "app.js:2",
        )
        assert code == 0, (out, err)

        # Edit freeform/draft/app.js without decided_4a.json -> refused
        draft_app = run_dir / "freeform" / "draft" / "app.js"
        draft_app.parent.mkdir(parents=True, exist_ok=True)
        v1 = b"// count is one\nconst count = 1;\n// line three\n"
        draft_app.write_bytes(v1)
        code, out, err = _close_stage(tmp_path, monkeypatch, capsys, "4a", chief_4a)
        assert code == 1 and "app.js" in err and "decided_4a.json" in err

        # Decision naming a file outside stage's freeform set is refused
        out_of_scope_dec = tmp_path / "extra_decided.json"
        save_json(
            out_of_scope_dec,
            FreeformDecisions(
                stage="4a",
                decisions=(
                    DecidedFreeformFinding(
                        at="app.js:1",
                        path="app.js",
                        instruction="correct",
                        roles=("block-context",),
                        reason="valid",
                    ),
                    DecidedFreeformFinding(
                        at="outside.js:1",
                        path="outside.js",
                        instruction="drop",
                        roles=("block-context",),
                        reason="not in scope",
                    ),
                ),
            ).serialize(),
        )
        code, out, err = _close_stage(
            tmp_path,
            monkeypatch,
            capsys,
            "4a",
            chief_4a,
            "--freeform-decided",
            str(out_of_scope_dec),
        )
        assert code == 1 and "outside.js" in err

        # Write decided_4a.json via CLI writer and close 4a
        decided_4a = run_dir / "freeform" / "decided_4a.json"
        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "decide",
            "--decided",
            str(decided_4a),
            "--jacket",
            str(jacket_file),
            "--stage",
            "4a",
            "--repo",
            str(repo),
            "--at",
            "app.js:1",
            "--instruction",
            "correct",
            "--roles",
            "block-context",
            "--reason",
            "updated line one",
            "--cite",
            "app.js:2",
        )
        assert code == 0, (out, err)
        code, out, err = _close_stage(tmp_path, monkeypatch, capsys, "4a", chief_4a)
        assert code == 0, (out, err)
        snap_4a = run_dir / "freeform" / "snapshots" / "4a" / "app.js"
        assert snap_4a.read_bytes() == v1

        # Open 4c: root4c overlays verified 4a snapshot
        _open_stage(tmp_path, monkeypatch, capsys, "4c")
        assert (run_dir / "root4c" / "app.js").read_bytes() == v1

        # Reverting draft to baseline bytes counts as a change and needs a decision
        draft_app.write_bytes((repo / "app.js").read_bytes())
        chief_4c = _fold_and_chief(tmp_path, monkeypatch, capsys, "4c")
        code, out, err = _close_stage(tmp_path, monkeypatch, capsys, "4c", chief_4c)
        assert code == 1 and "app.js" in err and "decided_4c.json" in err

        # Edit app.js to v2 in 4c, decide, and close 4c
        v2 = b"// count is 1\nconst count = 1;\n// line three\n"
        draft_app.write_bytes(v2)
        decided_4c = run_dir / "freeform" / "decided_4c.json"
        code, out, err = _run_freeform(
            monkeypatch,
            capsys,
            "decide",
            "--decided",
            str(decided_4c),
            "--jacket",
            str(jacket_file),
            "--stage",
            "4c",
            "--repo",
            str(repo),
            "--at",
            "app.js:1",
            "--instruction",
            "patch",
            "--roles",
            "block-context",
            "--reason",
            "shortened",
            "--cite",
            "app.js:2",
        )
        assert code == 0, (out, err)
        code, out, err = _close_stage(tmp_path, monkeypatch, capsys, "4c", chief_4c)
        assert code == 0, (out, err)
        snap_4c = run_dir / "freeform" / "snapshots" / "4c" / "app.js"
        assert snap_4c.read_bytes() == v2

        # Open 6=compact with zero freeform changes -> closes without decided_6.json
        _open_stage(tmp_path, monkeypatch, capsys, "6")
        chief_6 = _fold_and_chief(tmp_path, monkeypatch, capsys, "6")
        code, out, err = _close_stage(tmp_path, monkeypatch, capsys, "6", chief_6)
        assert code == 0, (out, err)
        assert (run_dir / "freeform" / "snapshots" / "6" / "app.js").read_bytes() == v2
        jacket, _ = load_jacket(jacket_file)
        assert jacket is not None
        assert jacket.stages["6"].closed is not None
        assert jacket.stages["6"].closed.freeform_decided is None

        # Reopen 4c -> rolls freeform/draft/app.js back to 4a snapshot (v1)
        code, out = run_command(
            monkeypatch,
            capsys,
            stage_command,
            "reopen",
            "--jacket",
            str(jacket_file),
            "--stage",
            "4c",
            "--repo",
            str(repo),
            with_stderr=True,
        )
        assert code == 0, out
        assert draft_app.read_bytes() == v1
        assert not (run_dir / "freeform" / "snapshots" / "4c").exists()
        assert not (run_dir / "freeform" / "snapshots" / "6").exists()
        assert not decided_4c.exists()

        # Reopen 4a -> rolls freeform/draft/app.js back to baseline (draft removed)
        code, out = run_command(
            monkeypatch,
            capsys,
            stage_command,
            "reopen",
            "--jacket",
            str(jacket_file),
            "--stage",
            "4a",
            "--repo",
            str(repo),
            with_stderr=True,
        )
        assert code == 0, out
        assert not draft_app.exists()
        assert not (run_dir / "freeform" / "snapshots" / "4a").exists()
        assert not decided_4a.exists()

    def test_discard_nonlinear_topology_uses_chain_predecessor(
        self, tmp_path, monkeypatch
    ):
        """Reopening a stage reading 'original' rolls back to baseline."""
        from comment_review.desk.stages import Dispatch, Role
        from comment_review.flows.stage import _discard

        repo, run_dir, jacket_file = _freeform_run(tmp_path)
        # Build a non-linear jacket directly: both 4a and 4b read 'original'.
        topology = _row("4a", "original", "block-context") + _row(
            "4b", "original", "block-context"
        )
        binder = a_real_binder_over(repo, {"m.py@b1": BASE})
        from dataclasses import replace

        binder = replace(binder, freeform=("app.js",))
        save_json(run_dir / "binder4a.json", binder.serialize())
        save_json(run_dir / "binder4b.json", binder.serialize())
        snap_4a = run_dir / "freeform" / "snapshots" / "4a" / "app.js"
        snap_4a.parent.mkdir(parents=True, exist_ok=True)
        snap_4a.write_bytes(b"// from 4a\n")
        from comment_review.machine.repo import sha256_hex

        sha_4a = sha256_hex(b"// from 4a\n")
        chief_4a = run_dir / "chief_4a.json"
        chief_4a.write_text("{}", encoding="utf-8")
        draft_app = run_dir / "freeform" / "draft" / "app.js"
        draft_app.parent.mkdir(parents=True, exist_ok=True)
        draft_app.write_bytes(b"// from 4b\n")
        # Bypass chain check in jacket_from_wire to exercise _discard directly.
        monkeypatch.setattr(
            "comment_review.flows.jacket._not_a_chain", lambda _rows: ""
        )
        monkeypatch.setattr(
            "comment_review.flows.stage._rows",
            lambda _jf, n: (
                Jacket(
                    "0" * 40,
                    ("m.py", "app.js"),
                    topology,
                    {
                        "4a": StageEntry(
                            "root",
                            "binder4a.json",
                            (),
                            Closed(
                                "chief_4a.json",
                                sha256_hex(b"{}"),
                                freeform_snapshot={"app.js": sha_4a},
                            ),
                        ),
                        "4b": StageEntry("root", "binder4b.json", ()),
                    },
                ),
                [
                    Stage(
                        "4a",
                        Kind.EDITORIAL,
                        "original",
                        (Dispatch(Role.BLOCK_CONTEXT, ()),),
                    ),
                    Stage(
                        "4b",
                        Kind.EDITORIAL,
                        "original",
                        (Dispatch(Role.BLOCK_CONTEXT, ()),),
                    ),
                ],
                Stage(
                    "4b",
                    Kind.EDITORIAL,
                    "original",
                    (Dispatch(Role.BLOCK_CONTEXT, ()),),
                ),
            ),
        )
        _discard(jacket_file, "4b", repo)
        assert not draft_app.exists()

    def test_close_refuses_dispatch_length_mismatch(
        self, tmp_path, monkeypatch, capsys
    ):
        _repo, _run_dir, jacket_file = _freeform_run(tmp_path)
        _open_stage(tmp_path, monkeypatch, capsys, "4a")
        chief_4a = _fold_and_chief(tmp_path, monkeypatch, capsys, "4a")
        jacket, _ = load_jacket(jacket_file)
        assert jacket is not None
        chief_wire = json.loads(chief_4a.read_text(encoding="utf-8"))
        chief_wire["dispatched"] = []
        chief_4a.write_text(json.dumps(chief_wire), encoding="utf-8")
        corrupted = Jacket(
            jacket.ref,
            jacket.scope,
            jacket.topology,
            {
                "4a": StageEntry(
                    jacket.stages["4a"].root,
                    jacket.stages["4a"].binder,
                    (),
                )
            },
        )
        save_jacket(jacket_file, corrupted)
        code, out, err = _close_stage(tmp_path, monkeypatch, capsys, "4a", chief_4a)
        assert code == 1 and "row dispatches" in err


class TestProseOnlyExpandArgsAndStderr:
    def test_report_expand_args_never_expands_cite(self, tmp_path):
        cite_file = tmp_path / "cite.txt"
        cite_file.write_text("m.py:1", encoding="utf-8")
        verb_file = tmp_path / "verb.txt"
        verb_file.write_text("const count = 1;\n", encoding="utf-8")
        ran_file = tmp_path / "ran.txt"
        ran_file.write_text("pytest -q\n", encoding="utf-8")
        ns = argparse.Namespace(
            reason="@" + str(verb_file),
            sources=[
                {
                    "cite": "@" + str(cite_file),
                    "verbatim": "@" + str(verb_file),
                    "ran": "@" + str(ran_file),
                }
            ],
        )
        assert report.expand_args(ns, ("reason",)) == []
        assert ns.reason == "const count = 1;"
        assert ns.sources[0]["cite"] == "@" + str(cite_file)
        assert ns.sources[0]["verbatim"] == "const count = 1;"
        assert ns.sources[0]["ran"] == "pytest -q"

    def test_value_fields_exclude_non_prose_flags(self):
        forbidden = {
            "repo",
            "address",
            "to",
            "side",
            "shape",
            "edit_copy",
            "sent",
            "answers",
            "at",
            "file",
            "roles",
            "moved_from",
            "moved_to",
            "cite",
            "findings",
            "decided",
            "binder",
            "copy",
            "jacket",
        }
        for mod in (
            diff_mark_command,
            disposition_command,
            freeform_command,
        ):
            assert not (set(mod._VALUE_FIELDS) & forbidden), (
                mod.__name__,
                mod._VALUE_FIELDS,
            )

    def test_gather_and_topology_exit_2_write_to_stderr(
        self, tmp_path, monkeypatch, capsys
    ):
        monkeypatch.setattr("sys.argv", ["gather"])
        assert gather_command.main() == 2
        got = capsys.readouterr()
        assert got.out == "" and "REFUSED: no paths" in got.err

        binder_path = tmp_path / "binder.json"
        binder = a_real_binder_over(tmp_path / "repo", {"m.py@b1": BASE})
        save_json(binder_path, binder.serialize())
        monkeypatch.setattr("sys.argv", ["topology", "--binder", str(binder_path)])
        assert topology_command.main() == 2
        got = capsys.readouterr()
        assert got.out == "" and "usage:" in got.err

    def test_sweep_accepts_none_and_empty_and_rejects_malformed(
        self, tmp_path, monkeypatch, capsys
    ):
        from comment_review.flows.freeform import parse_swept_lines

        assert parse_swept_lines("none") == ((), [])
        assert parse_swept_lines(" NONE ") == ((), [])
        assert parse_swept_lines("") == ((), [])
        assert parse_swept_lines("   ") == ((), [])
        for bad in ("1,none", "1,,2", "0", "-1", "abc"):
            lines, why = parse_swept_lines(bad)
            assert lines == () and why, bad

        repo, binder_path, copy_path = _copy_and_binder(tmp_path)
        (repo / "app.js").write_text("const count = 1;\n", encoding="utf-8")
        findings_path = tmp_path / "findings.json"
        for spec in ("none", ""):
            code, out, err = _run_freeform(
                monkeypatch,
                capsys,
                "sweep",
                "--findings",
                str(findings_path),
                "--binder",
                str(binder_path),
                "--copy",
                str(copy_path),
                "--repo",
                str(repo),
                "--file",
                "app.js",
                "--swept",
                spec,
            )
            assert code == 0 and err == "", (spec, out, err)
            saved = json.loads(findings_path.read_text(encoding="utf-8"))
            assert saved["files"] == [{"path": "app.js", "swept": [], "findings": []}]

        for bad in ("1,none", "1,,2"):
            code, out, err = _run_freeform(
                monkeypatch,
                capsys,
                "sweep",
                "--findings",
                str(findings_path),
                "--binder",
                str(binder_path),
                "--copy",
                str(copy_path),
                "--repo",
                str(repo),
                "--file",
                "app.js",
                "--swept",
                bad,
            )
            assert code == 1 and err == "" and out, (bad, out, err)
