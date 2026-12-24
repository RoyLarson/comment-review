"""`proof` comparison views: DiffMark (`.diff`), `diff3` (`.diff3`), and pending
human queries across `--copy`, `--from-docket`, and `--jacket`."""

import json
from pathlib import Path

import pytest
from conftest import run_command
from helpers import (
    REPO,
    a_closed_run,
    a_source,
    answer,
    binder_of,
    deal,
    git_in,
    proof_to_docket,
    taken_in_as_filed,
    turn,
)

from comment_review.commands import compare as compare_command
from comment_review.commands import proof as proof_command
from comment_review.commands import report
from comment_review.differences import diff3, unified
from comment_review.flows import lost, prove_unchanged
from comment_review.flows.distribute import seed
from comment_review.flows.jacket import (
    JACKET_FILE,
    Closed,
    Jacket,
    StageEntry,
    save_jacket,
    snapshot_manuscript,
    stored_path,
)
from comment_review.flows.proof_io import load_proof
from comment_review.machine.digests import sha256_hex


def _write_copy(tmp_path: Path, name: str, wire: dict) -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(wire), encoding="utf-8", newline="")
    return path


def _set_mark(wire: dict, address: str, mark: dict) -> None:
    for sheet in wire["sheets"]:
        for i, entry in enumerate(sheet["marks"]):
            if entry["address"] == address:
                sheet["marks"][i] = {**entry, **mark}
                return
    raise AssertionError(f"no seeded slot for {address}")


def _append_mark(wire: dict, address: str, mark: dict) -> None:
    for sheet in wire["sheets"]:
        for entry in sheet["marks"]:
            if entry["address"] == address:
                sheet["marks"].append({**entry, **mark})
                return
    raise AssertionError(f"no seeded slot for {address}")


def _correct_mark(address: str, false: str, true: str, change: str) -> dict:
    return {
        "address": address,
        "instruction": "correct",
        "claim": {"false": false, "true": true},
        "reason": f"replace {false} with {true}",
        "sources": a_source(),
        "change": change,
    }


def _patch_mark(address: str, before: str, after: str, change: str) -> dict:
    return {
        "address": address,
        "instruction": "patch",
        "claim": {"from": before, "to": after},
        "reason": f"update {before} to {after}",
        "sources": a_source(),
        "change": change,
    }


def _drop_mark(address: str, text: str) -> dict:
    return {
        "address": address,
        "instruction": "drop",
        "claim": {"drop": text},
        "reason": "redundant comment",
        "sources": a_source(),
        "change": "",
    }


def _human_query_mark(address: str, question: str) -> dict:
    return {
        "address": address,
        "instruction": "query",
        "claim": {
            "shape": "human-review-necessary",
            "attempted": "checked module call sites",
            "settles": "whether the requirement still holds",
        },
        "reason": question,
        "sources": a_source(),
    }


def _two_comment_repo(tmp_path: Path):
    doc_base = '"""Eviction sweep.\n\nOld eviction claim.\n"""'
    b1_base = "# first old note\n# second old note"
    b2_base = "# third note"
    repo = tmp_path / "repo"
    page_path = repo / "pkg/mod.py"
    page_path.parent.mkdir(parents=True, exist_ok=True)
    source = f"{doc_base}\n\nv0 = 0\n\n{b1_base}\nv1 = 1\n\n{b2_base}\nv2 = 2\n"
    page_path.write_text(source, encoding="utf-8", newline="")
    cited = repo / "src/comment_review/desk/proof/mark.py"
    cited.parent.mkdir(parents=True, exist_ok=True)
    cited.write_bytes((REPO / "src/comment_review/desk/proof/mark.py").read_bytes())
    binder = binder_of(repo)
    texts = {row.address: row.raw_text for row in binder.paragraphs}
    assert texts["pkg:mod.py@a0"] == doc_base
    assert texts["pkg:mod.py@b1"] == b1_base
    assert texts["pkg:mod.py@b2"] == b2_base
    return repo, binder, doc_base, b1_base, b2_base


def test_copy_proof_writes_diff_for_rewrite_and_drop_and_skips_diff3(
    tmp_path, monkeypatch, capsys
):
    repo, binder, doc_base, b1_base, _b2_base = _two_comment_repo(tmp_path)
    doc_after = '"""Eviction sweep.\n\nUpdated eviction claim.\n"""'
    wire = seed(binder, "block-context")
    _set_mark(
        wire,
        "pkg:mod.py@a0",
        _correct_mark(
            "pkg:mod.py@a0", "Old eviction claim.", "Updated eviction claim.", doc_after
        ),
    )
    _set_mark(wire, "pkg:mod.py@b1", _drop_mark("pkg:mod.py@b1", b1_base))
    copy = _write_copy(tmp_path, "copy.json", wire)
    out_dir = tmp_path / "out"

    code, out = run_command(
        monkeypatch,
        capsys,
        proof_command,
        "--copy",
        str(copy),
        "--repo",
        str(repo),
        "--out",
        str(out_dir),
    )
    assert code == 0, out
    diff_file = out_dir / "pkg/mod.py.diff"
    diff3_file = out_dir / "pkg/mod.py.diff3"
    assert diff_file.is_file()
    assert not diff3_file.exists()

    expected = "".join(unified(doc_base, doc_after, "pkg:mod.py@a0")) + "".join(
        unified(b1_base, "", "pkg:mod.py@b1")
    )
    assert diff_file.read_text(encoding="utf-8") == expected


def test_from_docket_writes_diff_beside_draft_without_diff3(
    tmp_path, monkeypatch, capsys
):
    repo, binder, doc_base, b1_base, _b2_base = _two_comment_repo(tmp_path)
    b1_after = "# first new note\n# second old note"
    wire = seed(binder, "block-context")
    _set_mark(
        wire,
        "pkg:mod.py@b1",
        _patch_mark("pkg:mod.py@b1", "first old", "first new", b1_after),
    )
    _set_mark(wire, "pkg:mod.py@b2", _drop_mark("pkg:mod.py@b2", "# third note"))
    copy = _write_copy(tmp_path, "copy.json", wire)
    docket_file = tmp_path / "docket.json"
    code, out = run_command(
        monkeypatch,
        capsys,
        proof_command,
        "--copy",
        str(copy),
        "--repo",
        str(repo),
        "--to-docket",
        str(docket_file),
    )
    assert code == 0, out

    out_dir = tmp_path / "out"
    code, out = run_command(
        monkeypatch,
        capsys,
        proof_command,
        "--from-docket",
        str(docket_file),
        "--repo",
        str(repo),
        "--out",
        str(out_dir),
    )
    assert code == 0, out
    diff_file = out_dir / "pkg/mod.py.diff"
    assert (out_dir / "pkg/mod.py").is_file()
    assert diff_file.is_file()
    assert not (out_dir / "pkg/mod.py.diff3").exists()
    expected = "".join(unified(b1_base, b1_after, "pkg:mod.py@b1")) + "".join(
        unified("# third note", "", "pkg:mod.py@b2")
    )
    assert diff_file.read_text(encoding="utf-8") == expected
    assert doc_base in (out_dir / "pkg/mod.py").read_text(encoding="utf-8")


def test_copy_proof_writes_diff_and_diff3_when_two_marks_compose_one_paragraph(
    tmp_path, monkeypatch, capsys
):
    repo, binder, _doc_base, b1_base, _b2_base = _two_comment_repo(tmp_path)
    side_1 = "# first new note\n# second old note"
    side_2 = "# first old note\n# second new note"
    composed = "# first new note\n# second new note"
    wire = seed(binder, "block-context")
    _set_mark(
        wire,
        "pkg:mod.py@b1",
        _correct_mark("pkg:mod.py@b1", "first old", "first new", side_1),
    )
    _append_mark(
        wire,
        "pkg:mod.py@b1",
        _patch_mark("pkg:mod.py@b1", "second old", "second new", side_2),
    )
    copy = _write_copy(tmp_path, "copy.json", wire)
    out_dir = tmp_path / "out"

    code, out = run_command(
        monkeypatch,
        capsys,
        proof_command,
        "--copy",
        str(copy),
        "--repo",
        str(repo),
        "--out",
        str(out_dir),
    )
    assert code == 0, out
    diff_text = (out_dir / "pkg/mod.py.diff").read_text(encoding="utf-8")
    diff3_text = (out_dir / "pkg/mod.py.diff3").read_text(encoding="utf-8")

    assert diff_text == "".join(unified(b1_base, composed, "pkg:mod.py@b1"))
    expected_diff3 = "".join(diff3(b1_base, {"1:correct": side_1, "2:patch": side_2}))
    assert diff3_text == (
        f"=== pkg:mod.py@b1 ===\n{expected_diff3}composed:\n{composed}\n"
    )
    assert "<<<<<<< conflict\n" in diff3_text
    assert "||||||| base\n" in diff3_text
    assert "======= 1:correct\n" in diff3_text
    assert "======= 2:patch\n" in diff3_text
    assert ">>>>>>> end\n" in diff3_text


def test_jacket_proof_writes_diff_and_diff3_for_two_role_composition(
    tmp_path, monkeypatch, capsys
):
    base = "# overshoot downward -- see test_retry in test_client.py, where it"
    side_a = (
        "# overshoot downward -- see the test_retry_* tests in test_client.py, where it"
    )
    side_b = "# overshoot downward -- see test_retry in tests/test_client.py, where it"
    composed = (
        "# overshoot downward -- see the test_retry_* tests in tests/test_client.py,"
        " where it"
    )
    code = deal(
        tmp_path,
        monkeypatch,
        capsys,
        {
            "block-context": {
                "m.py@b1": _correct_mark(
                    "m.py@b1", "test_retry", "the test_retry_* tests", side_a
                )
            },
            "function-context": {
                "m.py@b1": _correct_mark(
                    "m.py@b1", "test_client.py", "tests/test_client.py", side_b
                )
            },
        },
        {"m.py@b1": base},
    )
    assert code == report.REREADS
    code, out = turn(
        tmp_path,
        monkeypatch,
        capsys,
        1,
        answer(
            tmp_path, 1, "block-context", "m.py@b1", instruction="clean", reason="ok"
        ),
        answer(
            tmp_path,
            1,
            "function-context",
            "m.py@b1",
            instruction="clean",
            reason="ok",
        ),
    )
    assert code == report.OK, out
    repo = tmp_path / "repo"
    jacket = a_closed_run(repo, tmp_path / "proof1.json")
    out_dir = tmp_path / "out"

    code, out = run_command(
        monkeypatch,
        capsys,
        proof_command,
        "--jacket",
        str(jacket),
        "--repo",
        str(repo),
        "--out",
        str(out_dir),
    )
    assert code == 0, out
    assert (out_dir / "m.py.diff").read_text(encoding="utf-8") == "".join(
        unified(base, composed, "m.py@b1")
    )
    diff3_text = (out_dir / "m.py.diff3").read_text(encoding="utf-8")
    assert "=== m.py@b1 ===\n" in diff3_text
    assert "||||||| base\n" in diff3_text
    assert "======= block-context\n" in diff3_text
    assert "======= function-context\n" in diff3_text
    assert f"composed:\n{composed}\n" in diff3_text


def test_jacket_proof_accumulates_diff_across_stages(tmp_path, monkeypatch, capsys):
    base = "# version one"
    mid = "# version two"
    final = "# version three"
    stage1_dir = tmp_path / "stage1"
    code = deal(
        stage1_dir,
        monkeypatch,
        capsys,
        {"block-context": {"m.py@b1": _correct_mark("m.py@b1", "one", "two", mid)}},
        {"m.py@b1": base},
        stage="4a",
    )
    assert code == report.REREADS
    taken_in_as_filed(stage1_dir, monkeypatch, capsys)
    proof1_path = stage1_dir / "final.json"
    repo = stage1_dir / "repo"

    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", "-A")
    git_in(repo, "commit", "-q", "--allow-empty", "-m", "fixture")
    ref = git_in(repo, "rev-parse", "HEAD")

    stage2_repo = tmp_path / "stage2_repo"
    docket_file = tmp_path / "stage1_docket.json"
    assert proof_to_docket(proof1_path, repo, docket_file) == []
    code, out = run_command(
        monkeypatch,
        capsys,
        proof_command,
        "--from-docket",
        str(docket_file),
        "--repo",
        str(repo),
        "--out",
        str(stage2_repo),
    )
    assert code == 0, out
    (stage2_repo / "src/comment_review/desk/proof").mkdir(parents=True)
    (stage2_repo / "src/comment_review/desk/proof/mark.py").write_bytes(
        (repo / "src/comment_review/desk/proof/mark.py").read_bytes()
    )
    from comment_review.binder.binder import bind
    from comment_review.flows.page_for import page_of
    from comment_review.reading.diagnostics import ReadFailure

    page2 = page_of(stage2_repo / "m.py", rel="m.py")
    assert not isinstance(page2, ReadFailure)
    binder2 = bind([page2], read_from={"root": str(stage2_repo)})
    stage2_dir = tmp_path / "stage2"
    stage2_dir.mkdir()
    wire2 = seed(binder2, "block-context")
    _set_mark(wire2, "m.py@b1", _correct_mark("m.py@b1", "two", "three", final))
    from helpers import a_jacket_over

    from comment_review.commands import collate as collate_command

    jacket2 = a_jacket_over(stage2_dir, binder2, [wire2], stage="4b")
    code, out = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket2),
        "--stage",
        "4b",
        "--proof-out",
        str(stage2_dir / "proof0.json"),
        "--batch-out",
        str(stage2_dir / "batch1.json"),
    )
    assert code == report.REREADS, out
    taken_in_as_filed(stage2_dir, monkeypatch, capsys)
    proof2_path = stage2_dir / "final.json"

    run_dir = tmp_path / "run"
    jacket = run_dir / JACKET_FILE
    _lines, problems = snapshot_manuscript(repo, ("m.py",), run_dir, ref)
    assert problems == [], problems
    topology = (
        '[[stage]]\nname = "4a"\nkind = "editorial"\n'
        '  [[stage.dispatch]]\n  role = "block-context"\n'
        '[[stage]]\nname = "4b"\nkind = "editorial"\nreads = "revise:4a"\n'
        '  [[stage.dispatch]]\n  role = "block-context"\n'
    )
    stages = {
        "4a": StageEntry(
            stored_path(repo, jacket),
            "binder.json",
            (),
            Closed(
                stored_path(proof1_path, jacket), sha256_hex(proof1_path.read_bytes())
            ),
        ),
        "4b": StageEntry(
            stored_path(repo, jacket),
            "binder.json",
            (),
            Closed(
                stored_path(proof2_path, jacket), sha256_hex(proof2_path.read_bytes())
            ),
        ),
    }
    save_jacket(jacket, Jacket(ref, ("m.py",), topology, stages))
    out_dir = tmp_path / "out"

    code, out = run_command(
        monkeypatch,
        capsys,
        proof_command,
        "--jacket",
        str(jacket),
        "--repo",
        str(repo),
        "--out",
        str(out_dir),
    )
    assert code == 0, out
    assert (out_dir / "m.py.diff").read_text(encoding="utf-8") == "".join(
        unified(base, final, "m.py@b1")
    )
    assert not (out_dir / "m.py.diff3").exists()
    loaded, why = load_proof(proof2_path)
    assert loaded is not None, why


def test_copy_proof_with_human_query_and_patch_sets_patch_and_marks_pending(
    tmp_path, monkeypatch, capsys
):
    repo, binder, _doc_base, b1_base, b2_base = _two_comment_repo(tmp_path)
    original_bytes = (repo / "pkg/mod.py").read_bytes()
    b2_after = "# updated third note"
    question = "Does the caller still require eviction before reads?"
    wire = seed(binder, "block-context")
    _set_mark(wire, "pkg:mod.py@b1", _human_query_mark("pkg:mod.py@b1", question))
    _set_mark(
        wire,
        "pkg:mod.py@b2",
        _patch_mark("pkg:mod.py@b2", "third note", "updated third note", b2_after),
    )
    copy = _write_copy(tmp_path, "copy.json", wire)
    out_dir = tmp_path / "out"

    code, out = run_command(
        monkeypatch,
        capsys,
        proof_command,
        "--copy",
        str(copy),
        "--repo",
        str(repo),
        "--out",
        str(out_dir),
    )
    assert code == 0, out
    drafted = (out_dir / "pkg/mod.py").read_text(encoding="utf-8")
    assert b1_base in drafted
    assert b2_after in drafted
    assert (repo / "pkg/mod.py").read_bytes() == original_bytes

    diff_text = (out_dir / "pkg/mod.py.diff").read_text(encoding="utf-8")
    expected = f"--- pkg:mod.py@b1 (pending human review)\n{question}\n" + "".join(
        unified(b2_base, b2_after, "pkg:mod.py@b2")
    )
    assert diff_text == expected


def test_copy_proof_with_only_human_query_succeeds_and_writes_pending_diff(
    tmp_path, monkeypatch, capsys
):
    repo, binder, _doc_base, _b1_base, _b2_base = _two_comment_repo(tmp_path)
    original_bytes = (repo / "pkg/mod.py").read_bytes()
    question = "Should this contract comment remain here?"
    wire = seed(binder, "block-context")
    _set_mark(wire, "pkg:mod.py@b1", _human_query_mark("pkg:mod.py@b1", question))
    copy = _write_copy(tmp_path, "copy.json", wire)
    out_dir = tmp_path / "out"

    code, out = run_command(
        monkeypatch,
        capsys,
        proof_command,
        "--copy",
        str(copy),
        "--repo",
        str(repo),
        "--out",
        str(out_dir),
    )
    assert code == 0, out
    assert out_dir.is_dir()
    assert not (out_dir / "pkg/mod.py").exists()
    assert (repo / "pkg/mod.py").read_bytes() == original_bytes
    assert (out_dir / "pkg/mod.py.diff").read_text(encoding="utf-8") == (
        f"--- pkg:mod.py@b1 (pending human review)\n{question}\n"
    )


def test_downstream_tools_ignore_diff_and_diff3_files(tmp_path, monkeypatch, capsys):
    repo, binder, _doc_base, b1_base, _b2_base = _two_comment_repo(tmp_path)
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", "-A")
    git_in(repo, "commit", "-q", "--allow-empty", "-m", "fixture")

    side_1 = "# first new note\n# second old note"
    side_2 = "# first old note\n# second new note"
    wire = seed(binder, "block-context")
    _set_mark(
        wire,
        "pkg:mod.py@b1",
        _correct_mark("pkg:mod.py@b1", "first old", "first new", side_1),
    )
    _append_mark(
        wire,
        "pkg:mod.py@b1",
        _patch_mark("pkg:mod.py@b1", "second old", "second new", side_2),
    )
    copy = _write_copy(tmp_path, "copy.json", wire)
    out_dir = tmp_path / "out"

    code, out = run_command(
        monkeypatch,
        capsys,
        proof_command,
        "--copy",
        str(copy),
        "--repo",
        str(repo),
        "--out",
        str(out_dir),
    )
    assert code == 0, out
    assert (out_dir / "pkg/mod.py.diff").is_file()
    assert (out_dir / "pkg/mod.py.diff3").is_file()

    code, out = run_command(
        monkeypatch,
        capsys,
        compare_command,
        "--original",
        str(repo),
        "--revise",
        str(out_dir),
        with_stderr=True,
    )
    assert code == 0, out
    assert ".diff" not in out
    assert "NOT COMPARED" not in out

    missing = lost.lost_sentences(repo, [out_dir])
    assert missing is not None
    assert all(not rel.endswith((".diff", ".diff3")) for rel, _ in missing)

    proved = prove_unchanged.run(repo, out_dir, [repo / "pkg/mod.py"], approved={})
    assert proved.failures == 0, proved.messages
    assert any("PROVEN" in msg for msg in proved.messages)


def test_out_refuses_dangling_symlink(tmp_path, monkeypatch, capsys):
    repo, binder, _doc_base, _b1_base, _b2_base = _two_comment_repo(tmp_path)
    wire = seed(binder, "block-context")
    _set_mark(wire, "pkg:mod.py@b2", _drop_mark("pkg:mod.py@b2", "# third note"))
    copy = _write_copy(tmp_path, "copy.json", wire)
    missing = tmp_path / "missing-out"
    dangling = tmp_path / "dangling-out"
    try:
        dangling.symlink_to(missing)
    except OSError as exc:
        pytest.skip(f"symlinks unavailable: {exc}")

    code, out = run_command(
        monkeypatch,
        capsys,
        proof_command,
        "--copy",
        str(copy),
        "--repo",
        str(repo),
        "--out",
        str(dangling),
    )
    assert code == 2, out
    assert "REFUSED: --out" in out
    assert "already exists" in out
    assert not missing.exists()
