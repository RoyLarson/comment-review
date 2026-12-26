"""Tests for chief copy synthesis, CLI disposition, 4a->4c settlement, set proofs,
and transcription gates."""

import ast
import json
from pathlib import Path

import pytest
from conftest import ROOT, run_command
from helpers import (
    BASE,
    DOS,
    TWO,
    a_clean,
    a_correct_setting,
    a_drop,
    a_move,
    a_patch,
    a_real_binder_over,
    copies_over,
    git_in,
    returned,
)

from comment_review.commands import collate as collate_command
from comment_review.commands import disposition as disposition_command
from comment_review.commands import report
from comment_review.commands import stage as stage_command
from comment_review.commands import turn as turn_command
from comment_review.desk.proof.disposition import CHIEF
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.desk.proof.mark import (
    AddMark,
    CleanMark,
    CorrectMark,
    DropMark,
    MoveMark,
    PatchMark,
)
from comment_review.desk.proof.move import Placement
from comment_review.desk.proof.state import State
from comment_review.flows.bus import (
    CopiesReturned,
    DispositionsWritten,
    handle,
)
from comment_review.flows.gather import gather
from comment_review.flows.jacket import (
    JACKET_FILE,
    load_jacket,
    put_topology,
    resolved_path,
)
from comment_review.flows.proof_io import load_proof, save_proof
from comment_review.flows.stage import close_stage, open_stage, replay, stage_of
from comment_review.flows.topology import compose
from comment_review.flows.transcribe import CannotApprove, transcribe_copy

TRANSCRIBE_PATH = ROOT / "src" / "comment_review" / "flows" / "transcribe.py"


def _references_master_proof(source: str) -> list[str]:
    """Return AST descriptions for imports, names, attrs, or strings of MasterProof."""
    tree = ast.parse(source)
    hits: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module and "master_proof" in node.module:
                hits.append(f"from {node.module} import ...")
            for alias in node.names:
                if alias.name == "MasterProof":
                    hits.append(f"import {alias.name}")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if "master_proof" in alias.name or alias.name == "MasterProof":
                    hits.append(f"import {alias.name}")
        elif isinstance(node, ast.Name) and node.id == "MasterProof":
            hits.append("name MasterProof")
        elif isinstance(node, ast.Attribute) and node.attr == "MasterProof":
            hits.append("attr MasterProof")
        elif (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and node.value == "MasterProof"
        ):
            hits.append("const MasterProof")
    return hits


def test_transcribe_module_has_no_master_proof_reference():
    source = TRANSCRIBE_PATH.read_text(encoding="utf-8")
    assert _references_master_proof(source) == []


def test_master_proof_gate_itself_fires():
    bad = (
        "from comment_review.desk.proof.master_proof import MasterProof\n"
        "x = MasterProof\n"
    )
    assert _references_master_proof(bad)
    assert _references_master_proof("x = mod.MasterProof\n") == ["attr MasterProof"]
    assert _references_master_proof('x = "MasterProof"\n') == ["const MasterProof"]


def _make_repo(tmp_path: Path, files: dict[str, str]) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir(parents=True, exist_ok=True)
    for rel, text in files.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")
    return repo


def _fill_copy(path: Path, marks_by_addr: dict[str, dict]) -> None:
    wire = json.loads(path.read_text(encoding="utf-8"))
    for sheet in wire["sheets"]:
        new_marks = []
        for slot in sheet["marks"]:
            addr = slot["address"]
            if addr in marks_by_addr:
                replacement = dict(marks_by_addr[addr])
                if "anchor" not in replacement:
                    replacement["anchor"] = slot["anchor"]
                if "raw_text" not in replacement:
                    replacement["raw_text"] = slot["raw_text"]
                new_marks.append(replacement)
            else:
                new_marks.append(slot)
        sheet["marks"] = new_marks
    path.write_text(json.dumps(wire), encoding="utf-8")


def test_synthesize_chief_copy_covers_all_mark_kinds_and_round_trips(tmp_path: Path):
    from comment_review.flows.chief_copy import synthesize_chief_copy
    from comment_review.flows.page_for import page_of
    from comment_review.reading.diagnostics import ReadFailure

    repo = tmp_path / "repo"
    a_real_binder_over(
        repo,
        {
            "m.py@b1": BASE,
            "m.py@b2": TWO,
            "m.py@b3": "# drop me\n",
            "m.py@b4": "# keep me\n",
            "m.py@b5": "# move me\n",
        },
    )
    (repo / "n.py").write_text(
        "v0 = 0\n# dest\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    (repo / "m.py").write_text(
        (repo / "m.py").read_text(encoding="utf-8") + "def added():\n    return 1\n",
        encoding="utf-8",
        newline="\n",
    )
    binder = gather(repo.resolve(), [repo / "m.py"]).binder
    page = page_of(repo / "m.py", rel="m.py")
    assert not isinstance(page, ReadFailure)
    empty_cue = next(
        p.address
        for p in page.paragraphs
        if p.address.startswith("m.py@a") and not p.text
    )
    marks_b = {
        "m.py@b1": a_correct_setting("m.py@b1", "one", "# ONE\n# two\n# three\n"),
        "m.py@b2": a_patch("m.py@b2", "TWO", "two", "# one\n# two\n# three\n"),
        "m.py@b3": {**a_drop("m.py@b3", "# drop me"), "change": ""},
        "m.py@b4": a_clean("m.py@b4"),
        "m.py@b5": a_move(
            "m.py@b5", "n.py@b1", change="# move me", reads="# dest\n# move me"
        ),
        empty_cue: {
            "address": empty_cue,
            "instruction": "add",
            "claim": {"missing": "document return", "anchor": "`added`"},
            "reason": "missing docstring",
            "sources": [
                {
                    "cite": "m.py:1",
                    "verbatim": (repo / "m.py")
                    .read_text(encoding="utf-8")
                    .splitlines()[0]
                    .strip(),
                }
            ],
            "change": '"""Return one."""',
            "raw_text": '"""Return one."""',
        },
    }
    marks_f = {
        "m.py@b1": a_correct_setting("m.py@b1", "one", "# ONE\n# two\n# three\n"),
        "m.py@b2": a_patch("m.py@b2", "TWO", "two", "# one\n# two\n# three\n"),
        "m.py@b3": {**a_drop("m.py@b3", "# drop me"), "change": ""},
        "m.py@b4": a_clean("m.py@b4"),
        "m.py@b5": a_move(
            "m.py@b5", "n.py@b1", change="# move me", reads="# dest\n# move me"
        ),
        empty_cue: marks_b[empty_cue],
    }
    wires = copies_over(
        binder,
        {"block-context": marks_b, "function-context": marks_f},
    )
    for wire in wires:
        m_sheet = next(s for s in wire["sheets"] if s["path"] == "m.py")
        m_sheet["marks"].append(dict(marks_b[empty_cue]))
    copies = [returned(wire) for wire in wires]
    out, collated = handle(
        CopiesReturned(
            "4c", copies, binder, repo, dispatched=("a", "b"), returned=("a", "b")
        )
    )
    assert collated is not None, out
    closed = collated
    chief = synthesize_chief_copy(closed.proof, repo)
    assert isinstance(chief, EditCopy)
    assert chief.role == CHIEF
    assert chief.stage == "4c"
    assert chief.dispatched == ("a", "b")
    all_marks = [mark for sheet in chief.sheets for mark in sheet.marks]
    assert any(isinstance(m, CorrectMark) and m.address == "m.py@b1" for m in all_marks)
    assert any(isinstance(m, PatchMark) and m.address == "m.py@b2" for m in all_marks)
    assert any(isinstance(m, DropMark) and m.address == "m.py@b3" for m in all_marks)
    assert any(isinstance(m, CleanMark) and m.address == "m.py@b4" for m in all_marks)
    assert any(
        isinstance(m, MoveMark)
        and m.address == "m.py@b5"
        and m.destination == "n.py@b1"
        for m in all_marks
    )
    assert any(isinstance(m, AddMark) and m.address == empty_cue for m in all_marks)
    # Round-trip via deserialize + transcribe_copy.
    back, problems = EditCopy.deserialize("chief", chief.serialize())
    assert back is not None and problems == []
    assert back.dispatched == ("a", "b")
    transcription = transcribe_copy(back, repo)
    scheduled = {
        (s.path, a.cue): a.text
        for s in transcription.docket.schedules
        for a in s.alterations
    }
    assert scheduled[("m.py", "b1")] == "# ONE\n# two\n# three\n"
    assert scheduled[("m.py", "b2")] == "# one\n# two\n# three\n"
    assert scheduled[("m.py", "b3")] is None
    assert ("m.py", "b4") not in scheduled
    assert scheduled[("m.py", "b5")] is None
    assert scheduled[("n.py", "b1")] == "# dest\n# move me"
    # Verify n.py sheet keeps its recorded sha even if absent from edit_copies.
    n_sheet = next(s for s in back.sheets if s.path == "n.py")
    assert n_sheet.sha == closed.proof.page_shas["n.py"]


def test_4a_with_downstream_4c_auto_settles_except_whole_drop(tmp_path: Path):
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE, "a.py@b2": TWO, "a.py@b3": "# bye\n"})
    (repo / "n.py").write_text(
        "v0 = 0\n# dest\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / "a.py"]).binder
    topology = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [("block-context", 1), ("function-context", 1)]),
        ],
        initial,
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("a.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    lines, reasons = open_stage(jacket_file, "4a", repo)
    assert reasons == [] and lines

    stage_4a, why = stage_of(jacket_file, "4a")
    assert stage_4a is not None and not why
    assert stage_4a.downstream_readers is True

    _fill_copy(
        stage_4a.dispatched[0].copy,
        {
            "a.py@b1": a_move(
                "a.py@b1",
                "n.py@b1",
                change=BASE.rstrip("\n"),
                reads="# dest\n" + BASE.rstrip("\n"),
            ),
            "a.py@b2": a_patch("a.py@b2", "TWO", "two", "# one\n# two\n# three\n"),
            "a.py@b3": {**a_drop("a.py@b3", "# bye"), "change": ""},
        },
    )
    copies = [
        returned(json.loads(d.copy.read_text(encoding="utf-8")))
        for d in stage_4a.dispatched
    ]
    binder = gather(stage_4a.root, [stage_4a.root / "a.py"], stage="4a").binder
    out, result = handle(
        CopiesReturned(
            "4a",
            copies,
            binder,
            stage_4a.root,
            stage_4a.row,
            downstream_readers=stage_4a.downstream_readers,
        )
    )
    assert result is not None, out
    assert result.proof.downstream_readers is True
    by_addr = {p.address: p for p in result.proof.places}
    assert by_addr["a.py@b1"].state is State.STANDS
    assert by_addr["n.py@b1"].state is State.STANDS
    assert by_addr["a.py@b2"].state is State.STANDS
    assert by_addr["a.py@b3"].state is State.COMPOSED
    assert by_addr["a.py@b3"].owed == ()
    assert result.proof.moves[0].placement is Placement.AGREED


def test_disposition_cli_accumulates_rulings_and_writes_chief_copy_on_close(
    tmp_path: Path, monkeypatch, capsys
):
    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE, "m.py@b2": TWO})
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting(
                        "m.py@b1", "one", "# ONE\n# two\n# three\n"
                    ),
                    "m.py@b2": a_correct_setting(
                        "m.py@b2", "TWO", "# one\n# 2\n# three\n"
                    ),
                },
                "function-context": {
                    "m.py@b1": a_correct_setting("m.py@b1", "one", DOS),
                    "m.py@b2": a_correct_setting(
                        "m.py@b2", "TWO", "# one\n# 22\n# three\n"
                    ),
                },
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    p0 = tmp_path / "p0.json"
    p1 = tmp_path / "p1.json"
    p2 = tmp_path / "p2.json"
    chief_path = tmp_path / "4c_chief.json"
    save_proof(p0, collated.proof)

    code, printed = run_command(
        monkeypatch,
        capsys,
        disposition_command,
        "--proof",
        str(p0),
        "--proof-out",
        str(p1),
        "--out",
        str(chief_path),
        "--address",
        "m.py@b1",
        "--ruling",
        "taken_in",
        "--side",
        "function-context",
        "--reason",
        "pick function-context",
    )
    assert code == report.ESCALATIONS, printed
    assert "copy-chief" in printed
    assert p1.is_file()
    assert not chief_path.exists()

    prose_file = tmp_path / "prose.txt"
    prose_file.write_text("# FINAL\n# five\n# six\n", encoding="utf-8")
    reason_file = tmp_path / "reason.txt"
    reason_file.write_text("chief recast\n", encoding="utf-8")
    first_line = (repo / "m.py").read_text(encoding="utf-8").splitlines()[0].strip()

    code, printed = run_command(
        monkeypatch,
        capsys,
        disposition_command,
        "--proof",
        str(p1),
        "--proof-out",
        str(p2),
        "--out",
        str(chief_path),
        "--address",
        "m.py@b2",
        "--ruling",
        "recast",
        "--prose",
        f"@{prose_file}",
        "--reason",
        f"@{reason_file}",
        "--cite",
        "m.py:1",
        "--verbatim",
        first_line,
        "--repo",
        str(repo),
    )
    assert code == report.OK, printed
    assert chief_path.is_file()
    closed, why = load_proof(p2)
    assert closed is not None and not why
    by_addr = {p.address: p for p in closed.places}
    assert by_addr["m.py@b1"].text == DOS
    assert by_addr["m.py@b2"].text == "# FINAL\n# five\n# six"
    chief, why = EditCopy.deserialize(
        str(chief_path), json.loads(chief_path.read_text(encoding="utf-8"))
    )
    assert chief is not None and not why
    assert chief.role == CHIEF


def test_transcribe_copy_only_enforces_move_atomicity(tmp_path: Path):
    from comment_review.flows.chief_copy import synthesize_chief_copy

    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    (repo / "n.py").write_text(
        "v0 = 0\n# dest\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_move(
                        "m.py@b1", "n.py@b1", change="# two", reads="# dest\n# two"
                    )
                }
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    out, placed = handle(
        DispositionsWritten(
            collated.proof,
            [
                {
                    "address": "m.py@b1",
                    "to": "n.py@b1",
                    "answer": "taken_in",
                    "side": "block-context",
                    "reason": "go",
                }
            ],
        )
    )
    assert placed is not None, out
    chief = synthesize_chief_copy(placed.proof, repo)
    with pytest.raises(CannotApprove, match="both ends"):
        transcribe_copy(chief, repo, only=("m.py@b1",))
    with pytest.raises(CannotApprove, match="both ends"):
        transcribe_copy(chief, repo, only=("n.py@b1",))
    whole = transcribe_copy(chief, repo, only=("m.py@b1", "n.py@b1"))
    assert len(whole.docket.schedules) == 2


def test_stage_close_builds_set_proof_and_open_writes_views_and_prints_roots(
    tmp_path: Path, monkeypatch, capsys
):
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / "a.py"]).binder
    topology = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [("block-context", 1), ("function-context", 1)]),
        ],
        initial,
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("a.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    lines_4a, reasons_4a = open_stage(jacket_file, "4a", repo)
    assert reasons_4a == [], reasons_4a
    assert f"original root {repo.resolve()}; proof root {repo.resolve()}" in lines_4a[0]

    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    for stored in jacket.stages["4a"].dispatched:
        _fill_copy(
            resolved_path(stored, jacket_file),
            {"a.py@b1": a_patch("a.py@b1", "one", "ONE", "# ONE\n# two\n# three\n")},
        )

    chief_4a = tmp_path / "4a_chief.json"
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4a",
        "--proof-out",
        str(tmp_path / "4a_proof0.json"),
        "--chief-out",
        str(chief_4a),
        with_stderr=True,
    )
    assert code == report.OK, printed
    assert chief_4a.is_file()

    code, printed = run_command(
        monkeypatch,
        capsys,
        stage_command,
        "close",
        "--jacket",
        str(jacket_file),
        "--stage",
        "4a",
        "--chief",
        str(chief_4a),
        with_stderr=True,
    )
    assert code == 0, printed
    proof_4a_dir = run_dir / "proof_4a"
    assert (proof_4a_dir / "a.py").is_file()
    assert (proof_4a_dir / "a.py.diff").is_file()
    assert (proof_4a_dir / "imprimatur.json").is_file()

    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [], reasons_4c
    root_4c = run_dir / "root4c"
    assert (
        f"original root {repo.resolve()}; proof root {root_4c.resolve()}" in lines_4c[0]
    )
    assert (root_4c / "a.py.diff").is_file()
    # Close 4c with no changes to confirm empty proof_4c directory still exists.
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    for stored in jacket.stages["4c"].dispatched:
        _fill_copy(
            resolved_path(stored, jacket_file),
            {"a.py@b1": a_clean("a.py@b1")},
        )
    chief_4c = tmp_path / "4c_chief.json"
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4c",
        "--proof-out",
        str(tmp_path / "4c_proof0.json"),
        "--chief-out",
        str(chief_4c),
        with_stderr=True,
    )
    assert code == report.OK, printed
    assert close_stage(jacket_file, "4c", chief_4c) == []
    assert (run_dir / "proof_4c" / "imprimatur.json").is_file()
    lines_replay, reasons_replay = replay(jacket_file, repo, tmp_path / "final_out")
    assert reasons_replay == [], reasons_replay
    assert lines_replay
    assert (tmp_path / "final_out" / "a.py").is_file()
    assert (tmp_path / "final_out" / "a.py.diff").is_file()


def test_turn_command_emits_chief_out_when_settled(tmp_path: Path, monkeypatch, capsys):
    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting(
                        "m.py@b1", "one", "# ONE\n# two\n# three\n"
                    )
                },
                "function-context": {"m.py@b1": a_clean("m.py@b1")},
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    p0 = tmp_path / "p0.json"
    save_proof(p0, collated.proof)
    ans = tmp_path / "ans.json"
    ans.write_text(
        json.dumps(
            {
                "function-context": [
                    {
                        "address": "m.py@b1",
                        "instruction": "clean",
                        "reason": "agreed",
                        "sources": [
                            {
                                "cite": "m.py:1",
                                "verbatim": (repo / "m.py")
                                .read_text(encoding="utf-8")
                                .splitlines()[0]
                                .strip(),
                            }
                        ],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    chief_out = tmp_path / "chief.json"
    code, printed = run_command(
        monkeypatch,
        capsys,
        turn_command,
        "--proof",
        str(p0),
        "--answers",
        f"function-context={ans}",
        "--proof-out",
        str(tmp_path / "p1.json"),
        "--chief-out",
        str(chief_out),
    )
    assert code == report.OK, printed
    assert chief_out.is_file()
    chief, why = EditCopy.deserialize(
        str(chief_out), json.loads(chief_out.read_text(encoding="utf-8"))
    )
    assert chief is not None and not why
    assert chief.role == CHIEF


def test_synthesize_chief_copy_uses_move_disposition_side_for_contested_move(
    tmp_path: Path,
):
    from comment_review.flows.chief_copy import synthesize_chief_copy

    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    (repo / "n.py").write_text(
        "v0 = 0\n# dest\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_move(
                        "m.py@b1", "n.py@b1", change="# two", reads="# dest\n# two"
                    )
                },
                "function-context": {
                    "m.py@b1": a_move(
                        "m.py@b1", "n.py@b1", change="# three", reads="# dest\n# three"
                    )
                },
                "module-context": {
                    "m.py@b1": a_clean("m.py@b1"),
                },
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    out, placed = handle(
        DispositionsWritten(
            collated.proof,
            [
                {
                    "address": "m.py@b1",
                    "to": "n.py@b1",
                    "answer": "taken_in",
                    "side": "function-context",
                    "reason": "take second mover",
                }
            ],
            root=repo,
        )
    )
    assert placed is not None, out
    out, closed = handle(
        DispositionsWritten(
            placed.proof,
            [
                {
                    "address": "m.py@b1",
                    "answer": "recast",
                    "prose": "# one\n# two",
                    "reason": "match second mover remainder",
                }
            ],
            root=repo,
        )
    )
    assert closed is not None, out
    chief = synthesize_chief_copy(closed.proof, repo)
    move_marks = [m for s in chief.sheets for m in s.marks if isinstance(m, MoveMark)]
    assert len(move_marks) == 1
    assert move_marks[0].change == "# three"
    tx = transcribe_copy(chief, repo)
    scheduled = {
        (s.path, a.cue): a.text for s in tx.docket.schedules for a in s.alterations
    }
    assert scheduled[("m.py", "b1")] == "# one\n# two"
    assert scheduled[("n.py", "b1")] == "# dest\n# three"


def test_synthesize_chief_copy_splits_duplicate_substring_dest_recast(tmp_path: Path):
    from comment_review.flows.chief_copy import synthesize_chief_copy

    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    (repo / "n.py").write_text(
        "v0 = 0\n# note\n# note\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_move(
                        "m.py@b1",
                        "n.py@b1",
                        change="# two",
                        reads="# note\n# note\n# two",
                    )
                }
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    out, placed = handle(
        DispositionsWritten(
            collated.proof,
            [
                {
                    "address": "m.py@b1",
                    "to": "n.py@b1",
                    "answer": "taken_in",
                    "side": "block-context",
                    "reason": "move line",
                }
            ],
            root=repo,
        )
    )
    assert placed is not None, out
    out, closed = handle(
        DispositionsWritten(
            placed.proof,
            [
                {
                    "address": "n.py@b1",
                    "answer": "recast",
                    "prose": "# note\n# updated\n# two",
                    "reason": "disambiguate second note",
                }
            ],
            root=repo,
        )
    )
    assert closed is not None, out
    chief = synthesize_chief_copy(closed.proof, repo)
    dest_marks = [m for s in chief.sheets if s.path == "n.py" for m in s.marks]
    assert any(isinstance(m, PatchMark) for m in dest_marks)
    tx = transcribe_copy(chief, repo)
    scheduled = {
        (s.path, a.cue): a.text for s in tx.docket.schedules for a in s.alterations
    }
    assert scheduled[("m.py", "b1")] == "# one\n# three"
    assert scheduled[("n.py", "b1")] == "# note\n# updated\n# two"


def test_synthesize_chief_copy_handles_middle_span_move_with_origin_edit(
    tmp_path: Path,
):
    from comment_review.flows.chief_copy import synthesize_chief_copy

    repo = tmp_path / "repo"
    origin_base = "# head\n# middle\n# tail\n"
    binder = a_real_binder_over(repo, {"m.py@b1": origin_base})
    (repo / "n.py").write_text(
        "v0 = 0\n# dest\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_move(
                        "m.py@b1",
                        "n.py@b1",
                        change="# middle",
                        reads="# dest\n# middle",
                    )
                }
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    out, placed = handle(
        DispositionsWritten(
            collated.proof,
            [
                {
                    "address": "m.py@b1",
                    "to": "n.py@b1",
                    "answer": "taken_in",
                    "side": "block-context",
                    "reason": "move middle",
                }
            ],
            root=repo,
        )
    )
    assert placed is not None, out
    out, closed = handle(
        DispositionsWritten(
            placed.proof,
            [
                {
                    "address": "m.py@b1",
                    "answer": "recast",
                    "prose": "# HEAD\n# TAIL",
                    "reason": "edit both remaining lines",
                }
            ],
            root=repo,
        )
    )
    assert closed is not None, out
    chief = synthesize_chief_copy(closed.proof, repo)
    origin_marks = [m for s in chief.sheets if s.path == "m.py" for m in s.marks]
    assert any(isinstance(m, MoveMark) for m in origin_marks)
    assert any(isinstance(m, PatchMark) for m in origin_marks)
    tx = transcribe_copy(chief, repo)
    scheduled = {
        (s.path, a.cue): a.text for s in tx.docket.schedules for a in s.alterations
    }
    assert scheduled[("m.py", "b1")] == "# HEAD\n# TAIL"
    assert scheduled[("n.py", "b1")] == "# dest\n# middle"


def test_synthesize_chief_copy_handles_whole_move_origin_recast_without_crash(
    tmp_path: Path,
):
    from comment_review.flows.chief_copy import synthesize_chief_copy

    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    (repo / "n.py").write_text(
        "v0 = 0\n# dest\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_move(
                        "m.py@b1",
                        "n.py@b1",
                        change=BASE.rstrip("\n"),
                        reads="# dest\n" + BASE.rstrip("\n"),
                    )
                }
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    out, placed = handle(
        DispositionsWritten(
            collated.proof,
            [
                {
                    "address": "m.py@b1",
                    "to": "n.py@b1",
                    "answer": "taken_in",
                    "side": "block-context",
                    "reason": "move paragraph",
                }
            ],
            root=repo,
        )
    )
    assert placed is not None, out
    out, closed = handle(
        DispositionsWritten(
            placed.proof,
            [
                {
                    "address": "m.py@b1",
                    "answer": "recast",
                    "prose": "# replacement at origin",
                    "reason": "leave pointer note",
                }
            ],
            root=repo,
        )
    )
    assert closed is not None, out
    chief = synthesize_chief_copy(closed.proof, repo)
    assert any(isinstance(m, MoveMark) for sheet in chief.sheets for m in sheet.marks)
    with pytest.raises(CannotApprove, match="approve both ends"):
        transcribe_copy(chief, repo, only=("m.py@b1",))
    tx = transcribe_copy(chief, repo, only=("m.py@b1", "n.py@b1"))
    scheduled = {
        (s.path, a.cue): a.text for s in tx.docket.schedules for a in s.alterations
    }
    assert scheduled[("m.py", "b1")] == "# replacement at origin"
    assert scheduled[("n.py", "b1")] == "# dest\n" + BASE.rstrip("\n")


@pytest.mark.parametrize(
    ("origin_base", "moved", "origin_recast", "expected_origin"),
    [
        pytest.param(
            "# a\n# b\n",
            "# b",
            "# replacement",
            "# replacement",
            id="unterminated-last-line-partial-move",
        ),
        pytest.param(
            "# x\n# move\n# x\n",
            "# move\n",
            "# replacement",
            "# replacement",
            id="repeated-surviving-line",
        ),
        pytest.param(
            "# a\n# b\n# c\n",
            "# b\n",
            "",
            None,
            id="partial-middle-line-origin-dropped-empty",
        ),
        pytest.param(
            "# a\r\n# b",
            "# a\r\n# b",
            "# r1\r\n# r2",
            "# r1\n# r2",
            id="crlf-whole-move-origin-recast",
        ),
    ],
)
def test_synthesize_chief_copy_keeps_move_mark_on_partial_and_crlf_recasts(
    tmp_path: Path,
    origin_base: str,
    moved: str,
    origin_recast: str,
    expected_origin: str | None,
):
    from comment_review.flows.chief_copy import synthesize_chief_copy

    repo = tmp_path / "repo"
    repo.mkdir(parents=True, exist_ok=True)
    if "\r\n" in origin_base:
        a_real_binder_over(repo, {"m.py@b1": origin_base.replace("\r\n", "\n")})
        (repo / "m.py").write_bytes(f"v0 = 0\r\n{origin_base}\r\nv1 = 1\r\n".encode())
        got = gather(repo.resolve(), [repo / "m.py"])
        assert not got.unreadable, got.unreadable
        binder = got.binder
    else:
        binder = a_real_binder_over(repo, {"m.py@b1": origin_base})
    (repo / "n.py").write_text(
        "v0 = 0\n# dest\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    reads = "# dest\n" + moved.rstrip("\r\n")
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_move("m.py@b1", "n.py@b1", change=moved, reads=reads)
                }
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    out, placed = handle(
        DispositionsWritten(
            collated.proof,
            [
                {
                    "address": "m.py@b1",
                    "to": "n.py@b1",
                    "answer": "taken_in",
                    "side": "block-context",
                    "reason": "move it",
                }
            ],
            root=repo,
        )
    )
    assert placed is not None, out
    out, closed = handle(
        DispositionsWritten(
            placed.proof,
            [
                {
                    "address": "m.py@b1",
                    "answer": "recast",
                    "prose": origin_recast,
                    "reason": "recast origin",
                }
            ],
            root=repo,
        )
    )
    assert closed is not None, out
    chief = synthesize_chief_copy(closed.proof, repo)
    assert any(isinstance(m, MoveMark) for sheet in chief.sheets for m in sheet.marks)
    with pytest.raises(CannotApprove, match="approve both ends"):
        transcribe_copy(chief, repo, only=("m.py@b1",))
    tx = transcribe_copy(chief, repo, only=("m.py@b1", "n.py@b1"))
    scheduled = {
        (s.path, a.cue): a.text for s in tx.docket.schedules for a in s.alterations
    }
    assert scheduled[("m.py", "b1")] == expected_origin
    assert scheduled[("n.py", "b1")] == reads


@pytest.mark.parametrize(
    ("origin_base", "moved", "origin_recast", "expected_origin"),
    [
        pytest.param(
            "# first. second.",
            "second.",
            "# first. updated.",
            "# first. updated.",
            id="probe-a-inline-update",
        ),
        pytest.param(
            "# first. second.",
            "second.",
            "# replacement",
            "# replacement",
            id="probe-b-inline-single-line-replace",
        ),
        pytest.param(
            "# first. second.\n# third.",
            "second.",
            "# replacement",
            "# replacement",
            id="probe-c-inline-multi-line-base-replace",
        ),
        pytest.param(
            "# first. second.\n# third.",
            "second.",
            "# repl 1\n# repl 2",
            "# repl 1\n# repl 2",
            id="probe-c-inline-multi-line-recast",
        ),
    ],
)
def test_synthesize_chief_copy_keeps_move_mark_on_inline_unterminated_recasts(
    tmp_path: Path,
    origin_base: str,
    moved: str,
    origin_recast: str,
    expected_origin: str,
):
    from comment_review.flows import revise
    from comment_review.flows.chief_copy import synthesize_chief_copy

    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": origin_base})
    (repo / "n.py").write_text(
        "v0 = 0\n# dest\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    reads = "# dest\n# " + moved
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_move("m.py@b1", "n.py@b1", change=moved, reads=reads)
                }
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    out, placed = handle(
        DispositionsWritten(
            collated.proof,
            [
                {
                    "address": "m.py@b1",
                    "to": "n.py@b1",
                    "answer": "taken_in",
                    "side": "block-context",
                    "reason": "move inline span",
                }
            ],
            root=repo,
        )
    )
    assert placed is not None, out
    out, closed = handle(
        DispositionsWritten(
            placed.proof,
            [
                {
                    "address": "m.py@b1",
                    "answer": "recast",
                    "prose": origin_recast,
                    "reason": "recast origin",
                }
            ],
            root=repo,
        )
    )
    assert closed is not None, out
    chief = synthesize_chief_copy(closed.proof, repo)
    assert any(isinstance(m, MoveMark) for sheet in chief.sheets for m in sheet.marks)
    with pytest.raises(CannotApprove, match="approve both ends"):
        transcribe_copy(chief, repo, only=("m.py@b1",))
    tx = transcribe_copy(chief, repo, only=("m.py@b1", "n.py@b1"))
    pulled = revise.pull(tx.docket, repo, tmp_path / "draft")
    assert pulled.refusals == []
    assert (pulled.root / "m.py").read_text(
        encoding="utf-8"
    ) == f"v0 = 0\n{expected_origin}\nv1 = 1\n"
    assert (pulled.root / "n.py").read_text(
        encoding="utf-8"
    ) == f"v0 = 0\n{reads}\nv1 = 1\n"


def test_synthesize_chief_copy_refuses_uncited_synthetic_proof(tmp_path: Path):
    from copy import deepcopy
    from dataclasses import replace

    from comment_review.flows.chief_copy import synthesize_chief_copy
    from comment_review.flows.transcribe import CannotTranscribe

    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    copies = [
        returned(wire)
        for wire in copies_over(
            binder, {"block-context": {"m.py@b1": a_clean("m.py@b1")}}
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    uncited_place = deepcopy(collated.proof.places[0])
    uncited_place.filed = []
    uncited_place.answers = {}
    uncited_place.disposition = None
    uncited_place.state = State.STANDS
    uncited_place.text = "# changed without sources\n"
    synthetic = replace(collated.proof, places=(uncited_place,))
    with pytest.raises(
        CannotTranscribe,
        match=r"m\.py@b1: copy-chief mark has no cited sources -- rule with --cite",
    ):
        synthesize_chief_copy(synthetic, repo)


def test_synthesize_chief_copy_preserves_proof_wrap_width(tmp_path: Path):
    from comment_review.flows.chief_copy import synthesize_chief_copy

    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    copies = [
        returned({**wire, "wrap_width": 72})
        for wire in copies_over(
            binder, {"block-context": {"m.py@b1": a_clean("m.py@b1")}}
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    assert collated.proof.wrap_width == 72
    chief = synthesize_chief_copy(collated.proof, repo)
    assert chief.wrap_width == 72


def test_wrap_complement_vacates_margined_rust_block_comment():
    from comment_review.differences import compose_comment
    from comment_review.flows.chief_copy import _move_complement, _wrap_complement

    base_o = "/* first\n * second\n */\n"
    rem_text = "/* first\n */\n"
    raw_comp = _move_complement(base_o, rem_text)
    assert raw_comp is not None
    wrapped = _wrap_complement("lib.rs@b1", "let x = 1;", base_o, raw_comp)
    assert wrapped == "/* second */"
    assert (
        compose_comment(
            "lib.rs@b1", "let x = 1;", base_o, {"0": rem_text, "1": wrapped}
        )
        == ""
    )
