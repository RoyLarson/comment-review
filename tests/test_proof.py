"""`proof` comparison views: DiffMark (`.diff`), `diff3` (`.diff3`), and pending
human queries across `--copy` and `--jacket`."""

import json
from pathlib import Path

import pytest
from conftest import run_command
from helpers import (
    BASE,
    REPO,
    a_closed_run,
    a_real_binder_over,
    a_source,
    answer,
    binder_of,
    deal,
    git_in,
    returned,
    taken_in_as_filed,
    turn,
)

from comment_review.commands import proof as proof_command
from comment_review.commands import report
from comment_review.differences import unified
from comment_review.flows import lost, prove_unchanged, revise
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
from comment_review.machine.repo import sha256_hex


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
    diff_file = out_dir / "views" / "pkg/mod.py.diff"
    diff3_file = out_dir / "views" / "pkg/mod.py.diff3"
    assert diff_file.is_file()
    assert not diff3_file.exists()

    expected = "".join(unified(doc_base, doc_after, "pkg:mod.py@a0")) + "".join(
        unified(b1_base, "", "pkg:mod.py@b1")
    )
    assert diff_file.read_text(encoding="utf-8") == expected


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
    diff_text = (out_dir / "views" / "pkg/mod.py.diff").read_text(encoding="utf-8")
    diff3_text = (out_dir / "views" / "pkg/mod.py.diff3").read_text(encoding="utf-8")

    assert diff_text == "".join(unified(b1_base, composed, "pkg:mod.py@b1"))
    expected_diff3 = (
        "<<<<<<< conflict\n"
        "||||||| base\n"
        "# first old note\n"
        "# second old note\n"
        "======= 1:correct\n"
        "# first new note\n"
        "# second old note\n"
        "======= 2:patch\n"
        "# first old note\n"
        "# second new note\n"
        ">>>>>>> end\n"
    )
    assert diff3_text == (
        f"=== pkg:mod.py@b1 ===\n{expected_diff3}composed:\n{composed}\n"
    )
    assert "<<<<<<< conflict\n" in diff3_text
    assert "||||||| base\n" in diff3_text
    assert "======= 1:correct\n" in diff3_text
    assert "======= 2:patch\n" in diff3_text
    assert ">>>>>>> end\n" in diff3_text


def test_jacket_proof_writes_diff_from_base_to_composed_text(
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
    assert (out_dir / "views" / "m.py.diff").read_text(encoding="utf-8") == "".join(
        unified(base, composed, "m.py@b1")
    )


def test_stage_close_and_jacket_proof_write_diff3_from_composed_sides(
    tmp_path, monkeypatch, capsys
):
    from comment_review.commands import stage as stage_command
    from comment_review.flows.bus import AnswersReturned, CopiesReturned, handle
    from comment_review.flows.chief_copy import synthesize_chief_copy
    from comment_review.flows.gather import gather
    from comment_review.flows.jacket import JACKET_FILE, put_topology
    from comment_review.flows.proof_io import load_binder, save_json
    from comment_review.flows.stage import open_stage, stage_of
    from comment_review.flows.topology import compose as compose_topology

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"m.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / "m.py"]).binder
    topology = compose_topology(
        [("4a", [("block-context", 1), ("function-context", 1)])], initial
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("m.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    lines, reasons = open_stage(jacket_file, "4a", repo)
    assert reasons == [] and lines
    stage_4a, why = stage_of(jacket_file, "4a")
    assert stage_4a is not None and not why

    by_role = {
        "block-context": {
            "m.py@b1": _correct_mark("m.py@b1", "one", "ONE", "# ONE\n# two\n# three")
        },
        "function-context": {
            "m.py@b1": _correct_mark(
                "m.py@b1", "three", "THREE", "# one\n# two\n# THREE"
            )
        },
    }
    copies = []
    for dispatched in stage_4a.dispatched:
        wire = json.loads(dispatched.copy.read_text(encoding="utf-8"))
        for sheet in wire["sheets"]:
            for entry in sheet["marks"]:
                mark = by_role[wire["role"]].get(entry["address"])
                if mark is not None:
                    entry.update(mark)
        copies.append(returned(wire, wire["role"]))

    stage_binder, why = load_binder(stage_4a.binder)
    assert stage_binder is not None, why
    names = tuple(d.name for d in stage_4a.dispatched)
    out, collated = handle(
        CopiesReturned(
            "4a",
            copies,
            stage_binder,
            repo,
            stage_4a.row,
            dispatched=names,
        )
    )
    assert collated is not None, out
    place0 = collated.proof.places[0]
    first_line = (repo / "m.py").read_text(encoding="utf-8").splitlines()[0].strip()
    answers = {
        role: [
            {
                "address": "m.py@b1",
                "anchor": place0.anchor,
                "question": "composition",
                "instruction": "clean",
                "reason": "accept composed",
                "sources": [{"cite": "m.py:1", "verbatim": first_line}],
            }
        ]
        for role in ("block-context", "function-context")
    }
    out, closed = handle(AnswersReturned(collated.proof, answers, repo))
    assert closed is not None, out
    chief = synthesize_chief_copy(closed.proof, repo)
    chief_path = tmp_path / "4a_chief.json"
    save_json(chief_path, chief.serialize())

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
        str(chief_path),
        with_stderr=True,
    )
    assert code == 0, printed
    stage_diff3 = (run_dir / "proof_4a" / "views" / "m.py.diff3").read_text(
        encoding="utf-8"
    )
    assert "=== m.py@b1 ===\n" in stage_diff3
    assert "||||||| base\n" in stage_diff3
    assert "======= block-context\n" in stage_diff3
    assert "======= function-context\n" in stage_diff3
    assert "composed:\n# ONE\n# two\n# THREE\n" in stage_diff3

    out_dir = tmp_path / "out"
    code, printed = run_command(
        monkeypatch,
        capsys,
        proof_command,
        "--jacket",
        str(jacket_file),
        "--repo",
        str(repo),
        "--out",
        str(out_dir),
    )
    assert code == 0, printed
    replay_diff3 = (out_dir / "views" / "m.py.diff3").read_text(encoding="utf-8")
    assert replay_diff3 == stage_diff3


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

    from helpers import chief_docket_of

    stage2_repo = tmp_path / "stage2_repo"
    loaded_proof1, why = load_proof(proof1_path)
    assert loaded_proof1 is not None, why
    pulled = revise.pull(chief_docket_of(loaded_proof1, repo), repo, stage2_repo)
    assert pulled.refusals == []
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
    from comment_review.flows.chief_copy import synthesize_chief_copy

    chief1 = synthesize_chief_copy(loaded_proof1, repo)
    chief1_path = stage1_dir / "chief1.json"
    chief1_path.write_text(
        json.dumps(chief1.serialize(), indent=2),
        encoding="utf-8",
    )
    loaded_proof2, why = load_proof(proof2_path)
    assert loaded_proof2 is not None, why
    chief2_raw = synthesize_chief_copy(loaded_proof2, stage2_repo)
    orig_shas = {sheet.path: sheet.sha for sheet in chief1.sheets}
    from dataclasses import replace

    chief2 = replace(
        chief2_raw,
        sheets=tuple(
            replace(sheet, sha=orig_shas.get(sheet.path, sheet.sha))
            for sheet in chief2_raw.sheets
        ),
    )
    chief2_path = stage2_dir / "chief2.json"
    chief2_path.write_text(
        json.dumps(chief2.serialize(), indent=2),
        encoding="utf-8",
    )
    stages = {
        "4a": StageEntry(
            stored_path(repo, jacket),
            "binder.json",
            (),
            Closed(
                stored_path(chief1_path, jacket), sha256_hex(chief1_path.read_bytes())
            ),
        ),
        "4b": StageEntry(
            stored_path(repo, jacket),
            "binder.json",
            (),
            Closed(
                stored_path(chief2_path, jacket), sha256_hex(chief2_path.read_bytes())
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
    assert (out_dir / "views" / "m.py.diff").read_text(encoding="utf-8") == "".join(
        unified(base, final, "m.py@b1")
    )
    assert not (out_dir / "views" / "m.py.diff3").exists()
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
    drafted = (out_dir / "pages" / "pkg/mod.py").read_text(encoding="utf-8")
    assert b1_base in drafted
    assert b2_after in drafted
    assert (repo / "pkg/mod.py").read_bytes() == original_bytes

    diff_text = (out_dir / "views" / "pkg/mod.py.diff").read_text(encoding="utf-8")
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
    assert not (out_dir / "pages" / "pkg/mod.py").exists()
    assert (repo / "pkg/mod.py").read_bytes() == original_bytes
    assert (out_dir / "views" / "pkg/mod.py.diff").read_text(encoding="utf-8") == (
        f"--- pkg:mod.py@b1 (pending human review)\n{question}\n"
    )


def test_downstream_tools_use_partitioned_pages_and_lost_refuses_bundle_root(
    tmp_path, monkeypatch, capsys
):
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
    assert (out_dir / "pages" / "pkg/mod.py").is_file()
    assert (out_dir / "views" / "pkg/mod.py.diff").is_file()
    assert (out_dir / "views" / "pkg/mod.py.diff3").is_file()
    assert (out_dir / "imprimatur.json").is_file()

    with pytest.raises(lost.UnreadableOverlay) as exc_info:
        lost.lost_sentences(repo, [out_dir])
    assert any("imprimatur.json" in r for r in exc_info.value.reasons)
    assert any("views/pkg/mod.py.diff" in r for r in exc_info.value.reasons)

    missing = lost.lost_sentences(repo, [out_dir / "pages"])
    assert all(not rel.endswith((".diff", ".diff3")) for rel, _ in missing)

    proved = prove_unchanged.run(
        repo, out_dir / "pages", [repo / "pkg/mod.py"], approved={}
    )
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

    monkeypatch.setattr(
        "sys.argv",
        [
            "proof",
            "--copy",
            str(copy),
            "--repo",
            str(repo),
            "--out",
            str(dangling),
        ],
    )
    assert proof_command.main() == 2
    got = capsys.readouterr()
    assert got.out == ""
    assert "REFUSED: --out" in got.err
    assert "already exists" in got.err
    assert not missing.exists()
