"""`flows/stage.py`: sharded stage open after a cross-file move outside scope."""

import json
from pathlib import Path

import pytest
from conftest import run_command
from helpers import (
    BASE,
    TWO,
    _overlaid,
    a_clean,
    a_correct_setting,
    a_move,
    a_real_binder_over,
    git_in,
    taken_in_as_filed,
)

from comment_review.commands import addresses as addresses_command
from comment_review.commands import check as check_command
from comment_review.commands import collate as collate_command
from comment_review.commands import diff_mark as diff_mark_command
from comment_review.commands import disposition as disposition_command
from comment_review.commands import lost as lost_command
from comment_review.commands import mark as mark_command
from comment_review.commands import proof as proof_command
from comment_review.commands import prove_unchanged as prove_unchanged_command
from comment_review.commands import report
from comment_review.commands import turn as turn_command
from comment_review.flows.chief_copy import synthesize_chief_copy
from comment_review.flows.fan_out import received_binder_of
from comment_review.flows.gather import gather
from comment_review.flows.jacket import (
    JACKET_FILE,
    MANUSCRIPT,
    load_jacket,
    put_topology,
    resolved_path,
)
from comment_review.flows.proof_io import load_binder, load_proof, save_json
from comment_review.flows.source import source_of
from comment_review.flows.stage import (
    ORIGINAL_BINDER,
    _Refused,
    _verify_checkout_unchanged,
    cleanup_worktrees,
    close_stage,
    open_stage,
    reopen_stage,
    replay,
)
from comment_review.flows.topology import compose
from comment_review.reading.diagnostics import ReadFailure


def test_sharded_4c_opens_checks_and_collates_after_4a_unscoped_move(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    a_real_binder_over(
        repo,
        {
            "a.py@b1": BASE,
            "a.py@b2": TWO,
            "b.py@b1": BASE,
        },
    )
    (repo / "n.py").write_text("v0 = 0\nv1 = 1\n", encoding="utf-8", newline="\n")
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    scope = ("a.py", "b.py")
    initial = gather(repo.resolve(), [repo / rel for rel in scope])
    assert not initial.unreadable, initial.unreadable
    topology = compose(
        [
            ("4a", [("ownership-context", 2)]),
            ("4c", [("block-context", 2), ("function-context", 2)]),
        ],
        initial.binder,
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", scope, repo) == []
    jacket_file = run_dir / JACKET_FILE

    lines_4a, reasons_4a = open_stage(jacket_file, "4a", repo)
    assert reasons_4a == [] and lines_4a

    jacket, problems = load_jacket(jacket_file)
    assert jacket is not None, problems
    marks_4a = {
        "a.py@b1": a_move(
            "a.py@b1",
            "n.py@b0",
            change=BASE.rstrip("\n"),
            reads=BASE.rstrip("\n"),
        ),
        "a.py@b2": a_clean("a.py@b2"),
        "b.py@b1": a_clean("b.py@b1"),
    }
    for stored in jacket.stages["4a"].dispatched:
        copy_path = resolved_path(stored, jacket_file)
        copy = json.loads(copy_path.read_text(encoding="utf-8"))
        _overlaid(copy, marks_4a)
        copy_path.write_text(json.dumps(copy), encoding="utf-8")

    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4a",
        "--proof-out",
        str(tmp_path / "proof0.json"),
        with_stderr=True,
    )
    assert code == report.OK, printed
    loaded_4a, why = load_proof(tmp_path / "proof0.json")
    assert loaded_4a is not None, why
    chief_4a = tmp_path / "chief4a.json"
    save_json(chief_4a, synthesize_chief_copy(loaded_4a, repo).serialize())
    assert close_stage(jacket_file, "4a", chief_4a) == []

    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [], reasons_4c
    assert lines_4c

    jacket, problems = load_jacket(jacket_file)
    assert jacket is not None, problems
    entry_4c = jacket.stages["4c"]
    root_4c = resolved_path(entry_4c.root, jacket_file)
    copies_by_role: dict[str, list[list[str]]] = {}

    for stored in entry_4c.dispatched:
        copy_path = resolved_path(stored, jacket_file)
        copy = json.loads(copy_path.read_text(encoding="utf-8"))
        sheet_paths = [sheet["path"] for sheet in copy["sheets"]]
        copies_by_role.setdefault(copy["role"], []).append(sheet_paths)

        received, why = load_binder(received_binder_of(copy_path))
        assert received is not None, why
        assert [page.path for page in received.pages] == sheet_paths
        if "n.py" in sheet_paths:
            moved_rows = [
                p.raw_text for p in received.paragraphs if p.address.startswith("n.py@")
            ]
            assert BASE.rstrip("\n") in moved_rows

        marks_4c = {
            mark["address"]: a_clean(mark["address"])
            for sheet in copy["sheets"]
            for mark in sheet["marks"]
        }
        _overlaid(copy, marks_4c)
        copy_path.write_text(json.dumps(copy), encoding="utf-8")

        code, printed = run_command(
            monkeypatch,
            capsys,
            check_command,
            "--edit-copy",
            str(copy_path),
            "--binder",
            str(received_binder_of(copy_path)),
            "--repo",
            str(root_4c),
            with_stderr=True,
        )
        assert code == report.OK, printed

    for role in ("block-context", "function-context"):
        shards = copies_by_role[role]
        assert len(shards) == 2
        holding_arrival = [shard for shard in shards if "n.py" in shard]
        assert len(holding_arrival) == 1
        flat = [path for shard in shards for path in shard]
        assert sorted(flat) == ["a.py", "b.py", "n.py"]

    proof_4c = tmp_path / "proof4c.json"
    chief_4c = tmp_path / "chief4c.json"
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4c",
        "--proof-out",
        str(proof_4c),
        "--chief-out",
        str(chief_4c),
        with_stderr=True,
    )
    assert code == report.OK, printed
    assert close_stage(jacket_file, "4c", chief_4c) == []


def _run_two_stage_clean(
    tmp_path: Path,
    monkeypatch,
    capsys,
    repo: Path,
    run_dir: Path,
    scope: tuple[str, ...],
):
    """Open, cleanly collate, and close stage 4a, then open stage 4c."""
    initial = gather(repo.resolve(), [repo / rel for rel in scope])
    assert not initial.unreadable, initial.unreadable
    topology = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [("block-context", 1)]),
        ],
        initial.binder,
    )
    run_dir.mkdir(exist_ok=True)
    assert put_topology(run_dir, topology, "HEAD", scope, repo) == []
    jacket_file = run_dir / JACKET_FILE

    lines_4a, reasons_4a = open_stage(jacket_file, "4a", repo)
    assert reasons_4a == [] and lines_4a

    jacket, problems = load_jacket(jacket_file)
    assert jacket is not None, problems
    for stored in jacket.stages["4a"].dispatched:
        copy_path = resolved_path(stored, jacket_file)
        copy = json.loads(copy_path.read_text(encoding="utf-8"))
        marks = {
            mark["address"]: a_clean(mark["address"])
            for sheet in copy["sheets"]
            for mark in sheet["marks"]
        }
        _overlaid(copy, marks)
        copy_path.write_text(json.dumps(copy), encoding="utf-8")

    proof_4a = tmp_path / "proof4a.json"
    chief_4a = tmp_path / "chief4a.json"
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4a",
        "--proof-out",
        str(proof_4a),
        "--chief-out",
        str(chief_4a),
        with_stderr=True,
    )
    assert code == report.OK, printed
    assert close_stage(jacket_file, "4a", chief_4a) == []
    return jacket_file


def _close_stage_clean(
    tmp_path: Path,
    monkeypatch,
    capsys,
    jacket_file: Path,
    stage: str,
    proof_name: str,
) -> None:
    """Fill every mark as `clean`, collate, and close `stage`."""
    jacket, problems = load_jacket(jacket_file)
    assert jacket is not None, problems
    for stored in jacket.stages[stage].dispatched:
        copy_path = resolved_path(stored, jacket_file)
        copy = json.loads(copy_path.read_text(encoding="utf-8"))
        marks = {
            mark["address"]: a_clean(mark["address"])
            for sheet in copy["sheets"]
            for mark in sheet["marks"]
        }
        _overlaid(copy, marks)
        copy_path.write_text(json.dumps(copy), encoding="utf-8")

    proof_path = tmp_path / proof_name
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        stage,
        "--proof-out",
        str(proof_path),
        with_stderr=True,
    )
    assert code == report.OK, printed
    loaded, why = load_proof(proof_path)
    assert loaded is not None, why
    chief_path = tmp_path / f"chief_{stage}.json"
    stage_root = resolved_path(jacket.stages[stage].root, jacket_file)
    save_json(chief_path, synthesize_chief_copy(loaded, stage_root).serialize())
    assert close_stage(jacket_file, stage, chief_path) == []


def test_out_of_scope_changes_do_not_block_open_or_replay(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE, "b.py@b1": BASE})
    tracked_other = repo / "tracked_other.py"
    tracked_other.write_text("x = 1\n", encoding="utf-8", newline="\n")
    tracked_gone = repo / "tracked_gone.py"
    tracked_gone.write_text("y = 2\n", encoding="utf-8", newline="\n")
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    notes = repo / "notes_outside_scope.txt"
    notes.write_text("initial scratch note\n", encoding="utf-8", newline="\n")

    run_dir = tmp_path / "run"
    jacket_file = _run_two_stage_clean(
        tmp_path, monkeypatch, capsys, repo, run_dir, ("a.py", "b.py")
    )

    notes.write_text("modified mid-run\n", encoding="utf-8", newline="\n")
    tracked_other.write_text("x = 2\n", encoding="utf-8", newline="\n")
    tracked_gone.unlink()
    board_dir = repo / "TODO"
    board_dir.mkdir()
    (board_dir / "board.md").write_text("- [~] item\n", encoding="utf-8", newline="\n")

    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [], reasons_4c
    assert lines_4c

    _close_stage_clean(tmp_path, monkeypatch, capsys, jacket_file, "4c", "proof4c.json")

    notes.unlink()
    (board_dir / "board.md").write_text("- [x] item\n", encoding="utf-8", newline="\n")
    lines_replay, reasons_replay = replay(jacket_file, repo, tmp_path / "out_ok")
    assert reasons_replay == [], reasons_replay
    assert lines_replay == ["0 page(s) drafted for review"]


def test_scoped_directory_addition_and_deletion_refuse_open_and_replay(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"other.py@b1": BASE})
    (repo / "pkg").mkdir(parents=True)
    for name in ("a.py", "b.py"):
        (repo / "pkg" / name).write_text(
            f"v0 = 0\n{BASE}v1 = 1\n", encoding="utf-8", newline="\n"
        )
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    run_dir = tmp_path / "run"
    jacket_file = _run_two_stage_clean(
        tmp_path, monkeypatch, capsys, repo, run_dir, ("pkg",)
    )

    added = repo / "pkg" / "extra.py"
    added.write_text("z = 3\n", encoding="utf-8", newline="\n")
    _lines, refused_add_open = open_stage(jacket_file, "4c", repo)
    assert any(
        "pkg/extra.py: added since the run started" in r for r in refused_add_open
    ), refused_add_open
    added.unlink()

    removed = repo / "pkg" / "b.py"
    saved_b = removed.read_bytes()
    removed.unlink()
    _lines, refused_del_open = open_stage(jacket_file, "4c", repo)
    assert any(
        "pkg/b.py: deleted since the run started" in r for r in refused_del_open
    ), refused_del_open
    removed.write_bytes(saved_b)

    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [], reasons_4c
    assert lines_4c
    _close_stage_clean(tmp_path, monkeypatch, capsys, jacket_file, "4c", "proof4c.json")

    added.write_text("z = 3\n", encoding="utf-8", newline="\n")
    _lines, refused_add_replay = replay(jacket_file, repo, tmp_path / "out_added")
    assert any(
        "pkg/extra.py: added since the run started" in r for r in refused_add_replay
    ), refused_add_replay
    added.unlink()

    removed.unlink()
    _lines, refused_del_replay = replay(jacket_file, repo, tmp_path / "out_deleted")
    assert any(
        "pkg/b.py: deleted since the run started" in r for r in refused_del_replay
    ), refused_del_replay


@pytest.mark.parametrize("direction", ["lf-to-crlf", "crlf-to-lf"])
def test_eol_only_rewrite_on_in_scope_files_refuses_open_and_replay(
    tmp_path: Path, monkeypatch, capsys, direction: str
) -> None:
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE, "b.py@b1": BASE})
    if direction == "crlf-to-lf":
        a_path = repo / "a.py"
        a_path.write_bytes(a_path.read_bytes().replace(b"\n", b"\r\n"))
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    run_dir = tmp_path / "run"
    jacket_file = _run_two_stage_clean(
        tmp_path, monkeypatch, capsys, repo, run_dir, ("a.py", "b.py")
    )
    original_binder, problems = load_binder(run_dir / ORIGINAL_BINDER)
    assert original_binder is not None, problems
    original_sha = {p.path: p.sha for p in original_binder.pages}["a.py"]

    raw_a = (repo / "a.py").read_bytes()
    rewritten = (
        raw_a.replace(b"\n", b"\r\n")
        if direction == "lf-to-crlf"
        else raw_a.replace(b"\r\n", b"\n")
    )
    (repo / "a.py").write_bytes(rewritten)
    held_new = source_of(repo / "a.py")
    assert not isinstance(held_new, ReadFailure)
    expected = (
        f"a.py: changed since the run started -- started at {original_sha},"
        f" reads now as {held_new.sha}"
    )

    _lines, refused_open = open_stage(jacket_file, "4c", repo)
    assert expected in refused_open, refused_open

    (repo / "a.py").write_bytes(raw_a)
    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [] and lines_4c
    _close_stage_clean(tmp_path, monkeypatch, capsys, jacket_file, "4c", "proof4c.json")

    (repo / "a.py").write_bytes(rewritten)
    _lines, refused_replay = replay(jacket_file, repo, tmp_path / "out_eol")
    assert expected in refused_replay, refused_replay


def test_verify_checkout_unchanged_reads_stored_binder_shas_not_manuscript_or_tree(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE, "b.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    run_dir = tmp_path / "run"
    jacket_file = _run_two_stage_clean(
        tmp_path, monkeypatch, capsys, repo, run_dir, ("a.py", "b.py")
    )
    binder_4a, problems = load_binder(run_dir / "binder4a.json")
    assert binder_4a is not None, problems
    sha_4a = {p.path: p.sha for p in binder_4a.pages}["a.py"]

    # Mutate manuscript/a.py and drop original_binder.json so fallback reads
    # binder4a.json.
    (run_dir / ORIGINAL_BINDER).unlink()
    tampered = b"# tampered manuscript\n"
    (run_dir / MANUSCRIPT / "a.py").write_bytes(tampered)

    jacket, problems = load_jacket(jacket_file)
    assert jacket is not None, problems
    assert _verify_checkout_unchanged(
        repo, run_dir, jacket, jacket_file=jacket_file
    ) == {"a.py", "b.py"}

    # Even when repo/a.py matches manuscript/a.py byte-for-byte, comparing against
    # binder4a.json's stored page.sha detects the drift and reports sha_4a.
    (repo / "a.py").write_bytes(tampered)
    held_new = source_of(repo / "a.py")
    assert not isinstance(held_new, ReadFailure)
    expected = (
        f"a.py: changed since the run started -- started at {sha_4a},"
        f" reads now as {held_new.sha}"
    )
    with pytest.raises(_Refused) as exc_info:
        _verify_checkout_unchanged(repo, run_dir, jacket, jacket_file=jacket_file)
    assert expected in exc_info.value.reasons


def test_reopen_first_stage_verifies_against_original_binder_and_keeps_baseline(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE, "b.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    scope = ("a.py", "b.py")
    initial = gather(repo.resolve(), [repo / rel for rel in scope])
    assert not initial.unreadable, initial.unreadable
    topology = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [("block-context", 1), ("function-context", 1)]),
        ],
        initial.binder,
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", scope, repo) == []
    jacket_file = run_dir / JACKET_FILE

    lines_4a, reasons_4a = open_stage(jacket_file, "4a", repo)
    assert reasons_4a == [] and lines_4a
    original_bytes = (run_dir / ORIGINAL_BINDER).read_bytes()

    saved_a = (repo / "a.py").read_bytes()
    (repo / "a.py").write_bytes(saved_a.replace(b"\n", b"\r\n"))
    _lines, refused = reopen_stage(jacket_file, "4a", repo)
    assert any("a.py: changed since the run started" in r for r in refused), refused
    assert (run_dir / ORIGINAL_BINDER).read_bytes() == original_bytes

    (repo / "a.py").write_bytes(saved_a)
    lines_reopened, reasons_reopened = reopen_stage(jacket_file, "4a", repo)
    assert reasons_reopened == [] and lines_reopened
    assert (run_dir / ORIGINAL_BINDER).read_bytes() == original_bytes


def test_original_binder_grows_only_after_verifying_new_file_sha(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE})
    (repo / "n.py").write_text("v0 = 0\nv1 = 1\n", encoding="utf-8", newline="\n")
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    scope = ("a.py",)
    initial = gather(repo.resolve(), [repo / rel for rel in scope])
    assert not initial.unreadable, initial.unreadable
    topology = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [("block-context", 1), ("function-context", 1)]),
        ],
        initial.binder,
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", scope, repo) == []
    jacket_file = run_dir / JACKET_FILE

    lines_4a, reasons_4a = open_stage(jacket_file, "4a", repo)
    assert reasons_4a == [] and lines_4a
    jacket, problems = load_jacket(jacket_file)
    assert jacket is not None, problems
    copy_path = resolved_path(jacket.stages["4a"].dispatched[0], jacket_file)
    copy = json.loads(copy_path.read_text(encoding="utf-8"))
    _overlaid(
        copy,
        {
            "a.py@b1": a_move(
                "a.py@b1",
                "n.py@b0",
                change=BASE.rstrip("\n"),
                reads=BASE.rstrip("\n"),
            )
        },
    )
    copy_path.write_text(json.dumps(copy), encoding="utf-8")
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4a",
        "--proof-out",
        str(tmp_path / "proof0.json"),
        with_stderr=True,
    )
    assert code == report.OK, printed
    loaded_4a, why = load_proof(tmp_path / "proof0.json")
    assert loaded_4a is not None, why
    chief_4a = tmp_path / "chief4a.json"
    save_json(chief_4a, synthesize_chief_copy(loaded_4a, repo).serialize())
    saved_n = (repo / "n.py").read_bytes()
    (repo / "n.py").write_bytes(saved_n.replace(b"\n", b"\r\n"))
    refused_close = close_stage(jacket_file, "4a", chief_4a)
    assert any("n.py: changed since the run started" in r for r in refused_close), (
        refused_close
    )
    still_ungrown, problems = load_binder(run_dir / ORIGINAL_BINDER)
    assert still_ungrown is not None, problems
    assert [p.path for p in still_ungrown.pages] == ["a.py"]

    (repo / "n.py").write_bytes(saved_n)
    assert close_stage(jacket_file, "4a", chief_4a) == []
    grown, problems = load_binder(run_dir / ORIGINAL_BINDER)
    assert grown is not None, problems
    assert [p.path for p in grown.pages] == ["a.py", "n.py"]

    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [] and lines_4c
    _close_stage_clean(tmp_path, monkeypatch, capsys, jacket_file, "4c", "proof4c.json")
    (repo / "n.py").write_bytes(saved_n.replace(b"\n", b"\r\n"))
    _lines, refused_replay = replay(jacket_file, repo, tmp_path / "out_moved_eol")
    assert any("n.py: changed since the run started" in r for r in refused_replay), (
        refused_replay
    )


def test_freeform_eol_rewrite_in_scope_refuses_open_and_replay(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE})
    notes_js = repo / "notes.js"
    notes_js.write_text("// one\n// two\n", encoding="utf-8", newline="\n")
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    run_dir = tmp_path / "run"
    jacket_file = _run_two_stage_clean(
        tmp_path, monkeypatch, capsys, repo, run_dir, ("a.py", "notes.js")
    )
    saved_js = notes_js.read_bytes()
    notes_js.write_bytes(saved_js.replace(b"\n", b"\r\n"))
    _lines, refused_open = open_stage(jacket_file, "4c", repo)
    assert any("notes.js: changed since the run started" in r for r in refused_open), (
        refused_open
    )

    notes_js.write_bytes(saved_js)
    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [] and lines_4c
    _close_stage_clean(tmp_path, monkeypatch, capsys, jacket_file, "4c", "proof4c.json")

    notes_js.write_bytes(saved_js.replace(b"\n", b"\r\n"))
    _lines, refused_replay = replay(jacket_file, repo, tmp_path / "out_js_eol")
    assert any(
        "notes.js: changed since the run started" in r for r in refused_replay
    ), refused_replay


def test_unignored_run_dir_inside_repo_excludes_itself_and_checks_when_equal_to_repo(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE, "b.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    run_dir = repo / ".tmp_run"
    jacket_file = _run_two_stage_clean(
        tmp_path, monkeypatch, capsys, repo, run_dir, ("a.py", "b.py")
    )
    assert not (run_dir / "manuscript" / ".tmp_run").exists()

    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [], reasons_4c
    assert lines_4c

    jacket, problems = load_jacket(jacket_file)
    assert jacket is not None, problems
    root_4c = resolved_path(jacket.stages["4c"].root, jacket_file)
    assert not (root_4c / ".tmp_run").exists()

    # Passing `run_dir == repo` to `_verify_checkout_unchanged` must not exclude `repo`.
    (repo / "a.py").write_text("# changed\n", encoding="utf-8", newline="\n")
    with pytest.raises(_Refused, match="a.py: changed since the run started"):
        _verify_checkout_unchanged(repo, repo, jacket, jacket_file=jacket_file)


def test_stage_of_downstream_readers_accounts_for_series_and_cap(
    tmp_path: Path,
) -> None:
    from comment_review.flows.stage import stage_of

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")
    initial = gather(repo.resolve(), [repo / "a.py"])
    assert not initial.unreadable, initial.unreadable

    # 4a (series ["f"]) -> 4c (omitted series defaults to a, b, c) -> 6 (cap > 0)
    topology = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [("block-context", 1), ("function-context", 1)]),
            ("6", [("compact", 1)]),
        ],
        initial.binder,
        keys={
            "4a": {"series": ["f"]},
            "6": {"cap": 5, "series": ["b", "c"]},
        },
    )
    run_dir = tmp_path / "run_full"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("a.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    _lines, reasons = open_stage(jacket_file, "4a", repo)
    assert reasons == []
    s_4a, why = stage_of(jacket_file, "4a")
    assert s_4a is not None and not why
    assert s_4a.downstream_readers is False

    # 4a (series ["f", "a", "b", "c"]) -> 4c (series ["f", "a", "b", "c"])
    topo_explicit_f = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [("block-context", 1), ("function-context", 1)]),
        ],
        initial.binder,
        keys={
            "4a": {"series": ["f", "a", "b", "c"]},
            "4c": {"series": ["f", "a", "b", "c"]},
        },
    )
    run_f = tmp_path / "run_explicit_f"
    run_f.mkdir()
    assert put_topology(run_f, topo_explicit_f, "HEAD", ("a.py",), repo) == []
    jacket_f = run_f / JACKET_FILE
    _lines, reasons = open_stage(jacket_f, "4a", repo)
    assert reasons == []
    s_4a_f, why = stage_of(jacket_f, "4a")
    assert s_4a_f is not None and not why
    assert s_4a_f.downstream_readers is True

    # Even with downstream_readers=True, f places and f-touching moves stay open.
    from comment_review.desk.evaluate.move import moves_in
    from comment_review.desk.evaluate.passes import decide
    from comment_review.desk.proof.mark import Touch, read_mark
    from comment_review.desk.proof.move import Placement
    from comment_review.desk.proof.place import Filed, Place
    from comment_review.desk.proof.state import State

    move_entry, why_m = read_mark(
        "m.py@f0",
        {
            "address": "m.py@f0",
            "anchor": "<module>",
            "raw_text": "# note\n",
            "instruction": "move",
            "claim": {"from": "m.py@f0", "to": "m.py@b1"},
            "reason": "rehome",
            "sources": [{"cite": "m.py:1", "verbatim": "# note"}],
            "change": "# note\n",
        },
    )
    assert move_entry is not None and why_m == []
    places = {
        "m.py@f0": Place(
            "m.py@f0",
            "<module>",
            "# note\n",
            filed=[Filed("ownership-context", move_entry, Touch.ORIGIN)],
            readers=("ownership-context",),
        ),
        "m.py@b1": Place(
            "m.py@b1",
            "x = 1",
            "",
            filed=[Filed("ownership-context", move_entry, Touch.DESTINATION)],
            readers=("ownership-context",),
        ),
    }
    moves = moves_in(places)
    decide(places, moves, turn=0, downstream_readers=True)
    assert moves["m.py@f0 -> m.py@b1"].placement is Placement.OPEN
    assert places["m.py@f0"].state is State.TO_COME
    # Single-side f place also refuses downstream auto-settlement.
    lone_f = {
        "m.py@f0": Place(
            "m.py@f0",
            "<module>",
            "# note\n",
            filed=[Filed("ownership-context", move_entry, Touch.ORIGIN)],
            readers=("ownership-context",),
        )
    }
    decide(lone_f, {}, turn=0, downstream_readers=True)
    assert lone_f["m.py@f0"].state is State.COMPOSED

    # Simulate 4c open directly with a 2-stage topology: 4c -> 6 (cap > 0)
    topo_capped = compose(
        [
            ("4c", [("block-context", 1), ("function-context", 1)]),
            ("6", [("block-context", 1), ("function-context", 1)]),
        ],
        initial.binder,
        keys={"6": {"cap": 5, "series": ["b", "c"]}},
    )
    run_capped = tmp_path / "run_capped"
    run_capped.mkdir()
    assert put_topology(run_capped, topo_capped, "HEAD", ("a.py",), repo) == []
    jacket_capped = run_capped / JACKET_FILE
    _lines, reasons = open_stage(jacket_capped, "4c", repo)
    assert reasons == []
    s_4c, why = stage_of(jacket_capped, "4c")
    assert s_4c is not None and not why
    assert s_4c.downstream_readers is False

    # Downstream multi-role stage narrows series to exclude part of current series
    topo_narrow = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [("block-context", 1), ("function-context", 1)]),
        ],
        initial.binder,
        keys={
            "4a": {"series": ["a", "b"]},
            "4c": {"series": ["a"]},
        },
    )
    run_narrow = tmp_path / "run_narrow"
    run_narrow.mkdir()
    assert put_topology(run_narrow, topo_narrow, "HEAD", ("a.py",), repo) == []
    jacket_narrow = run_narrow / JACKET_FILE
    _lines, reasons = open_stage(jacket_narrow, "4a", repo)
    assert reasons == []
    s_narrow, why = stage_of(jacket_narrow, "4a")
    assert s_narrow is not None and not why
    assert s_narrow.downstream_readers is False


def test_directory_scope_with_readme_admits_identically_across_gather_and_open(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    from comment_review.flows.gather import admitted_files_in_scope

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"other.py@b1": BASE})
    (repo / "pkg").mkdir(parents=True)
    (repo / "pkg" / "a.py").write_text(
        f"v0 = 0\n{BASE}v1 = 1\n", encoding="utf-8", newline="\n"
    )
    (repo / "pkg" / "README.md").write_text(
        "# Package notes\n", encoding="utf-8", newline="\n"
    )
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    admitted = admitted_files_in_scope(repo, ("pkg",))
    assert list(admitted) == ["pkg/a.py"]

    run_dir = tmp_path / "run"
    jacket_file = _run_two_stage_clean(
        tmp_path, monkeypatch, capsys, repo, run_dir, ("pkg",)
    )
    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [], reasons_4c
    assert lines_4c


def test_stage_open_propagates_manuscript_root_shas_to_downstream_binder(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    scope = ("a.py",)
    initial = gather(repo.resolve(), [repo / "a.py"])
    assert not initial.unreadable, initial.unreadable
    topology = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [("block-context", 1), ("function-context", 1)]),
        ],
        initial.binder,
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", scope, repo) == []
    jacket_file = run_dir / JACKET_FILE
    lines_4a, reasons_4a = open_stage(jacket_file, "4a", repo)
    assert reasons_4a == [] and lines_4a
    jacket, problems = load_jacket(jacket_file)
    assert jacket is not None, problems
    copy_path = resolved_path(jacket.stages["4a"].dispatched[0], jacket_file)
    copy = json.loads(copy_path.read_text(encoding="utf-8"))
    _overlaid(
        copy,
        {"a.py@b1": a_correct_setting("a.py@b1", "two", TWO)},
    )
    copy_path.write_text(json.dumps(copy), encoding="utf-8")
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4a",
        "--proof-out",
        str(tmp_path / "proof4a.json"),
        with_stderr=True,
    )
    assert code == report.OK, printed
    loaded_4a, why = load_proof(tmp_path / "proof4a.json")
    assert loaded_4a is not None, why
    chief_4a = tmp_path / "chief4a.json"
    save_json(chief_4a, synthesize_chief_copy(loaded_4a, repo).serialize())
    assert close_stage(jacket_file, "4a", chief_4a) == []

    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [] and lines_4c
    original_binder, why = load_binder(run_dir / ORIGINAL_BINDER)
    binder_4c, why_4c = load_binder(run_dir / "binder4c.json")
    assert original_binder is not None and not why
    assert binder_4c is not None and not why_4c
    assert {p.path: p.sha for p in binder_4c.pages} == {
        p.path: p.sha for p in original_binder.pages
    }
    root_4c = run_dir / "root4c"
    assert TWO in (root_4c / "a.py").read_text(encoding="utf-8")
    assert not (root_4c / "a.py.diff").exists()
    assert (run_dir / "views4c" / "a.py.diff").is_file()
    status = git_in(root_4c, "status", "--porcelain")
    assert ".diff" not in status and ".diff3" not in status


def test_setting_routes_cannot_admit_to_unreadable_input(tmp_path: Path) -> None:
    from comment_review.flows.stage import UnreadableInput, _setting
    from comment_review.flows.transcribe import CannotAdmit

    with pytest.raises(UnreadableInput, match="bad reading"):
        with _setting(tmp_path):
            raise CannotAdmit(("bad reading",))


def test_4a_f0_move_plus_4c_b1_edit_accumulates_imprimatur_at_4c_close(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"m.py@b1": BASE})
    (repo / "m.py").write_text(
        f"#!/usr/bin/env python3\nv0 = 0\n{BASE}v1 = 1\n",
        encoding="utf-8",
        newline="\n",
    )
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / "m.py"])
    assert not initial.unreadable, initial.unreadable
    topology = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [("block-context", 1)]),
        ],
        initial.binder,
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("m.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE

    lines_4a, reasons_4a = open_stage(jacket_file, "4a", repo)
    assert reasons_4a == [] and lines_4a
    jacket, problems = load_jacket(jacket_file)
    assert jacket is not None, problems
    copy_4a_path = resolved_path(jacket.stages["4a"].dispatched[0], jacket_file)
    copy_4a = json.loads(copy_4a_path.read_text(encoding="utf-8"))
    _overlaid(copy_4a, {"m.py@b1": a_clean("m.py@b1")})
    f0_mark = a_move(
        "m.py@f0",
        "m.py@b1",
        change="#!/usr/bin/env python3",
        reads="# one\n# two\n# three\n#!/usr/bin/env python3",
    )
    f0_mark["anchor"] = "<module>"
    f0_mark["sources"] = [{"cite": "m.py:1", "verbatim": "#!/usr/bin/env python3"}]
    copy_4a["sheets"][0]["marks"].append(f0_mark)
    copy_4a_path.write_text(json.dumps(copy_4a), encoding="utf-8")
    human = tmp_path / "human.toml"
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4a",
        "--proof-out",
        str(tmp_path / "proof0.json"),
        with_stderr=True,
    )
    assert code == report.ASKS_THE_HUMAN, printed
    digest = printed.split("[", 1)[1].split("]", 1)[0]
    human.write_text(
        '[[matter_approval]]\nrole = "ownership-context"\nat = "m.py@f0"\n'
        f'action = "move -> m.py@b1"\ndigest = "{digest}"\napproved = true\n'
        'note = "move ok"\n',
        encoding="utf-8",
    )
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4a",
        "--proof-out",
        str(tmp_path / "proof0.json"),
        "--human",
        str(human),
        with_stderr=True,
    )
    assert code == report.REREADS, printed
    taken_in_as_filed(tmp_path, monkeypatch, capsys)
    loaded_4a, why = load_proof(tmp_path / "final.json")
    assert loaded_4a is not None, why
    chief_4a = tmp_path / "chief4a.json"
    save_json(chief_4a, synthesize_chief_copy(loaded_4a, repo).serialize())
    assert close_stage(jacket_file, "4a", chief_4a) == []

    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [] and lines_4c
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    copy_4c_path = resolved_path(jacket.stages["4c"].dispatched[0], jacket_file)
    copy_4c = json.loads(copy_4c_path.read_text(encoding="utf-8"))
    _overlaid(
        copy_4c,
        {
            "m.py@b1": a_correct_setting(
                "m.py@b1",
                "two",
                "# one\n# TWO\n# three\n#!/usr/bin/env python3",
            )
        },
    )
    copy_4c_path.write_text(json.dumps(copy_4c), encoding="utf-8")
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4c",
        "--proof-out",
        str(tmp_path / "proof0.json"),
        with_stderr=True,
    )
    assert code == report.ESCALATIONS, printed
    taken_in_as_filed(tmp_path, monkeypatch, capsys)
    loaded_4c, why = load_proof(tmp_path / "final.json")
    assert loaded_4c is not None, why
    chief_4c = tmp_path / "chief4c.json"
    root_4c = resolved_path(jacket.stages["4c"].root, jacket_file)
    save_json(chief_4c, synthesize_chief_copy(loaded_4c, root_4c).serialize())
    assert close_stage(jacket_file, "4c", chief_4c) == []

    imp = json.loads(
        (run_dir / "proof_4c" / "imprimatur.json").read_text(encoding="utf-8")
    )
    assert imp == {"m.py": ["f0"]}
    assert "# TWO" in (run_dir / "proof_4c" / "pages" / "m.py").read_text(
        encoding="utf-8"
    )
    assert not (run_dir / "root4c").exists()


def test_save_next_batch_clears_stale_shards_and_base(tmp_path: Path) -> None:
    from comment_review.commands.report import save_next_batch

    base = tmp_path / "4c_batch.json"
    stale_1 = tmp_path / "4c_batch_block-context_1.json"
    stale_2 = tmp_path / "4c_batch_function-context_2.json"
    unrelated = tmp_path / "4a_batch_block-context_1.json"
    for p in (base, stale_1, stale_2, unrelated):
        p.write_text("{}", encoding="utf-8")

    save_next_batch(str(base), {"block-context": [{"address": "m.py@b1"}]}, 2, ())
    assert base.is_file()
    assert not stale_1.exists()
    assert not stale_2.exists()
    assert unrelated.is_file()

    stale_3 = tmp_path / "4c_batch_block-context_3.json"
    stale_3.write_text("{}", encoding="utf-8")
    save_next_batch(str(base), None, 3, ())
    assert not base.exists()
    assert not stale_3.exists()
    assert unrelated.is_file()


def test_refresh_stage_proof_renders_decided_composed_and_contested_diff3(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    from comment_review.flows.stage import refresh_stage_proof

    repo = tmp_path / "repo"
    a_real_binder_over(
        repo,
        {
            "m.py@b1": "# alpha\n# beta\n",
            "m.py@b2": "# gamma\n",
        },
    )
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / "m.py"])
    assert not initial.unreadable, initial.unreadable
    topology = compose(
        [("4c", [("block-context", 1), ("function-context", 1)])],
        initial.binder,
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("m.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    lines, reasons = open_stage(jacket_file, "4c", repo)
    assert reasons == [] and lines
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    by_role = {
        "block-context": {
            "m.py@b1": a_correct_setting("m.py@b1", "alpha", "# ALPHA\n# beta"),
            "m.py@b2": a_correct_setting("m.py@b2", "gamma", "# GAMMA ONE"),
        },
        "function-context": {
            "m.py@b1": a_correct_setting("m.py@b1", "beta", "# alpha\n# BETA"),
            "m.py@b2": a_correct_setting("m.py@b2", "gamma", "# GAMMA TWO"),
        },
    }
    for stored in jacket.stages["4c"].dispatched:
        copy_path = resolved_path(stored, jacket_file)
        copy = json.loads(copy_path.read_text(encoding="utf-8"))
        _overlaid(copy, by_role[copy["role"]])
        copy_path.write_text(json.dumps(copy), encoding="utf-8")

    proof_out = run_dir / "4c_proof0.json"
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4c",
        "--proof-out",
        str(proof_out),
        with_stderr=True,
    )
    assert code == report.ESCALATIONS, printed
    bundle = run_dir / "proof_4c"
    assert (bundle / "imprimatur.json").is_file()
    drafted = (bundle / "pages" / "m.py").read_text(encoding="utf-8")
    assert "# ALPHA\n# BETA" in drafted
    assert "# gamma" in drafted
    assert "GAMMA ONE" not in drafted and "GAMMA TWO" not in drafted
    diff3 = (bundle / "views" / "m.py.diff3").read_text(encoding="utf-8")
    assert "=== m.py@b1 ===" in diff3
    assert "=== m.py@b2 ===" in diff3
    assert "GAMMA ONE" in diff3 and "GAMMA TWO" in diff3

    loaded, why = load_proof(proof_out)
    assert loaded is not None, why
    assert refresh_stage_proof(proof_out, loaded) == []
    assert refresh_stage_proof(tmp_path / "standalone" / "proof.json", loaded) == []


def test_stage_cleanup_removes_remaining_root_worktrees(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    from comment_review.flows.stage import cleanup_worktrees

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE, "b.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    run_dir = tmp_path / "run"
    jacket_file = _run_two_stage_clean(
        tmp_path, monkeypatch, capsys, repo, run_dir, ("a.py", "b.py")
    )
    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [] and lines_4c
    assert (run_dir / "root4c").is_dir()

    removed, problems = cleanup_worktrees(jacket_file)
    assert problems == []
    assert any("root4c" in line for line in removed)
    assert not (run_dir / "root4c").exists()
    assert repo.is_dir()


def test_refresh_stage_proof_raises_unreadable_on_corrupt_jacket(
    tmp_path: Path,
) -> None:
    from comment_review.desk.proof.master_proof import MasterProof
    from comment_review.flows.jacket import discover_run_roots
    from comment_review.flows.stage import UnreadableInput, refresh_stage_proof

    bad_jacket = tmp_path / JACKET_FILE
    bad_jacket.write_text("{not valid json", encoding="utf-8")
    proof = MasterProof(stage="4a", read_from={}, edit_copies=(), page_readings={})
    with pytest.raises(UnreadableInput):
        refresh_stage_proof(tmp_path / "proof0.json", proof)

    sub = tmp_path / "standalone"
    sub.mkdir()
    copy_path = sub / "copy.json"
    copy_path.write_text("{}", encoding="utf-8")
    assert discover_run_roots(copy_path, stage_name="") == (None, None, {})


def test_publish_bundle_exdev_fallback_inside_repo_and_close_routes_oserror(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    import errno
    import os

    from comment_review.flows import set_proof

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"m.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    bundle = repo / ".comment-review" / "proof_4a"
    real_replace = os.replace
    exdev_calls: list[tuple[Path, Path]] = []

    def cross_volume_replace(src: str | os.PathLike[str], dst: str | os.PathLike[str]):
        src_path, dst_path = Path(src), Path(dst)
        if src_path.parent.name.startswith(f".{bundle.name}-staging-"):
            exdev_calls.append((src_path, dst_path))
            raise OSError(errno.EXDEV, "cross-device link")
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", cross_volume_replace)
    result = set_proof.publish_bundle(
        bundle,
        source_tree=repo,
        written={"m.py": ()},
        manuscript_root=repo,
        views=(),
        view_repo=repo,
    )
    assert not result.refusals and not result.unproven
    assert exdev_calls
    assert (bundle / "pages" / "m.py").is_file()
    assert (bundle / "imprimatur.json").is_file()
    assert [p.name for p in bundle.parent.iterdir()] == ["proof_4a"]

    monkeypatch.setattr(os, "replace", real_replace)
    initial = gather(repo.resolve(), [repo / "m.py"])
    assert not initial.unreadable, initial.unreadable
    topology = compose(
        [("4a", [("block-context", 1), ("function-context", 1)])],
        initial.binder,
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("m.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    lines, reasons = open_stage(jacket_file, "4a", repo)
    assert reasons == [] and lines
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    for stored in jacket.stages["4a"].dispatched:
        copy_path = resolved_path(stored, jacket_file)
        copy = json.loads(copy_path.read_text(encoding="utf-8"))
        _overlaid(copy, {"m.py@b1": a_clean("m.py@b1")})
        copy_path.write_text(json.dumps(copy), encoding="utf-8")

    def fail_publish(*args, **kwargs):
        raise OSError(errno.EACCES, "permission denied")

    real_publish = set_proof.publish_bundle
    monkeypatch.setattr(set_proof, "publish_bundle", fail_publish)
    proof_out = run_dir / "4a_proof0.json"
    chief_path = run_dir / "4a_chief.json"
    monkeypatch.setattr(
        "sys.argv",
        [
            "collate",
            "--jacket",
            str(jacket_file),
            "--stage",
            "4a",
            "--proof-out",
            str(proof_out),
            "--chief-out",
            str(chief_path),
        ],
    )
    code = collate_command.main()
    captured = capsys.readouterr()
    assert code == report.BROKEN
    assert captured.out == ""
    assert "cannot build" in captured.err
    assert not proof_out.exists()
    assert not chief_path.exists()

    monkeypatch.setattr(set_proof, "publish_bundle", real_publish)
    code = collate_command.main()
    capsys.readouterr()
    assert code == report.OK
    assert chief_path.is_file()

    monkeypatch.setattr(set_proof, "publish_bundle", fail_publish)
    close_reasons = close_stage(jacket_file, "4a", chief_path, repo)
    assert close_reasons
    assert any("cannot build" in line for line in close_reasons)


def test_refresh_stage_proof_ignores_sibling_jacket_with_mismatched_root(
    tmp_path: Path,
) -> None:
    from comment_review.desk.proof.master_proof import MasterProof
    from comment_review.flows.stage import refresh_stage_proof

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"m.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    other_repo = tmp_path / "other_repo"
    other_repo.mkdir()

    initial = gather(repo.resolve(), [repo / "m.py"])
    assert not initial.unreadable, initial.unreadable
    topology = compose([("4a", [("block-context", 1)])], initial.binder)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("m.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    lines, reasons = open_stage(jacket_file, "4a", repo)
    assert reasons == [] and lines
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None

    proof_out = run_dir / "other_proof.json"
    other_proof = MasterProof(
        stage="4a",
        read_from={"root": str(other_repo.resolve())},
        edit_copies=(),
        page_readings={},
    )
    assert refresh_stage_proof(proof_out, other_proof) == []
    assert not (run_dir / "proof_4a").exists()

    stage_root = resolved_path(jacket.stages["4a"].root, jacket_file)
    matching_proof = MasterProof(
        stage="4a",
        read_from={"root": str(stage_root)},
        edit_copies=(),
        page_readings={},
    )
    assert refresh_stage_proof(proof_out, matching_proof) == []
    assert (run_dir / "proof_4a").is_dir()


@pytest.mark.parametrize(
    "present",
    [
        ("manuscript",),
        ("manuscript-deleted.json",),
        ("original_binder.json",),
        ("manuscript", "manuscript-deleted.json"),
    ],
    ids=["manuscript-only", "deleted-only", "binder-only", "no-original-binder"],
)
def test_refresh_stage_proof_noop_without_markers_and_refuses_partial(
    tmp_path: Path, present: tuple[str, ...]
) -> None:
    import shutil

    from comment_review.desk.proof.master_proof import MasterProof
    from comment_review.flows.jacket import MANUSCRIPT_DELETED
    from comment_review.flows.stage import refresh_stage_proof

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"m.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / "m.py"])
    assert not initial.unreadable, initial.unreadable
    topology = compose([("4a", [("block-context", 1)])], initial.binder)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("m.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    lines, reasons = open_stage(jacket_file, "4a", repo)
    assert reasons == [] and lines

    backup = tmp_path / "backup"
    backup.mkdir()
    for name in (MANUSCRIPT, MANUSCRIPT_DELETED, ORIGINAL_BINDER):
        shutil.move(str(run_dir / name), str(backup / name))

    proof_out = run_dir / "proof0.json"
    proof = MasterProof(
        stage="4a",
        read_from={"root": str(repo.resolve())},
        edit_copies=(),
        page_readings={},
    )
    assert refresh_stage_proof(proof_out, proof) == []
    assert not (run_dir / "proof_4a").exists()

    for name in present:
        shutil.move(str(backup / name), str(run_dir / name))

    problems = refresh_stage_proof(proof_out, proof)
    assert problems
    expected_missing = {MANUSCRIPT, MANUSCRIPT_DELETED, ORIGINAL_BINDER} - set(present)
    for name in expected_missing:
        assert any(name in line for line in problems), (expected_missing, problems)


def test_original_repo_for_close_and_callers_use_explicit_jacket_file(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    from comment_review.desk.proof.master_proof import MasterProof
    from comment_review.flows.stage import (
        _original_repo_for_close,
        cleanup_worktrees,
        refresh_stage_proof,
    )

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE, "b.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    run_dir = tmp_path / "run"
    jacket_file = _run_two_stage_clean(
        tmp_path, monkeypatch, capsys, repo, run_dir, ("a.py", "b.py")
    )
    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [] and lines_4c
    assert (run_dir / "root4c").is_dir()

    custom_jacket = run_dir / "custom_jacket.json"
    jacket_file.rename(custom_jacket)
    orig_path = run_dir / ORIGINAL_BINDER
    saved_orig = orig_path.read_bytes()
    orig_wire = json.loads(saved_orig.decode("utf-8"))
    orig_wire["read_from"] = {
        **orig_wire.get("read_from", {}),
        "root": str(tmp_path / "wrong_root"),
    }
    orig_path.write_text(json.dumps(orig_wire), encoding="utf-8")

    assert (
        _original_repo_for_close(run_dir, None, jacket_file=custom_jacket)
        == repo.resolve()
    )

    proof_4c = MasterProof(
        stage="4c",
        read_from={"root": str((run_dir / "root4c").resolve())},
        edit_copies=(),
        page_readings={},
    )
    assert (
        refresh_stage_proof(
            run_dir / "proof4c.json", proof_4c, jacket_path=custom_jacket
        )
        == []
    )
    assert (run_dir / "proof_4c").is_dir()

    removed, problems = cleanup_worktrees(custom_jacket)
    assert problems == []
    assert any("root4c" in line for line in removed)
    assert not (run_dir / "root4c").exists()


def test_validate_and_account_freeform_refuses_missing_entry_root(
    tmp_path: Path,
) -> None:
    from dataclasses import replace

    from comment_review.desk.topology import read
    from comment_review.flows.stage import _validate_and_account_freeform

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"m.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / "m.py"])
    topology = compose([("4a", [("block-context", 1)])], initial.binder)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("m.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    lines, reasons = open_stage(jacket_file, "4a", repo)
    assert reasons == [] and lines
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    rows, _ = read(jacket.topology)
    missing_entry = replace(jacket.stages["4a"], root="missing_root")
    with pytest.raises(_Refused, match="stage root .* does not exist"):
        _validate_and_account_freeform(
            jacket_file=jacket_file,
            run_dir=run_dir,
            stage=rows[0],
            entry=missing_entry,
            prev_snapshot={},
            freeform_decided=None,
        )


def test_discard_refuses_before_touching_shared_dirs_or_freeform_drafts(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    from comment_review.flows import stage as stage_mod

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE, "b.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    run_dir = tmp_path / "run"
    jacket_file = _run_two_stage_clean(
        tmp_path, monkeypatch, capsys, repo, run_dir, ("a.py", "b.py")
    )
    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [] and lines_4c

    sentinels = [
        run_dir / "proof" / "keep.txt",
        run_dir / "accepted" / "keep.txt",
        run_dir / "scratch" / "keep.txt",
        run_dir / "freeform" / "draft" / "keep.js",
    ]
    for path in sentinels:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("keep", encoding="utf-8")

    jacket_before = jacket_file.read_bytes()

    def leave_worktree(_repo: Path, _target: Path) -> None:
        return None

    monkeypatch.setattr(stage_mod, "git_worktree_remove", leave_worktree)
    _lines, problems = reopen_stage(jacket_file, "4c", repo)
    assert problems and any("root4c" in line for line in problems), problems
    for path in sentinels:
        assert path.read_text(encoding="utf-8") == "keep", path
    assert jacket_file.read_bytes() == jacket_before


def test_discard_freeform_rollback_failure_preserves_shared_dirs_and_jacket(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    from comment_review.flows import stage as stage_mod

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE})
    (repo / "notes.js").write_text("// one\n", encoding="utf-8", newline="\n")
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    run_dir = tmp_path / "run"
    jacket_file = _run_two_stage_clean(
        tmp_path, monkeypatch, capsys, repo, run_dir, ("a.py", "notes.js")
    )
    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [] and lines_4c

    shared_sentinels = [
        run_dir / "proof" / "keep.txt",
        run_dir / "accepted" / "keep.txt",
        run_dir / "scratch" / "keep.txt",
    ]
    for path in shared_sentinels:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("keep", encoding="utf-8")

    draft_target = run_dir / "freeform" / "draft" / "notes.js"
    draft_target.parent.mkdir(parents=True, exist_ok=True)
    draft_target.write_text("// draft\n", encoding="utf-8")

    jacket_before = jacket_file.read_bytes()
    real_remove_path = stage_mod._remove_path

    def fail_on_freeform_draft(target: Path, left: list[str]) -> None:
        if target == draft_target:
            left.append(f"{target} (permission denied)")
            return
        real_remove_path(target, left)

    monkeypatch.setattr(stage_mod, "_remove_path", fail_on_freeform_draft)
    _lines, problems = reopen_stage(jacket_file, "4c", repo)
    assert problems and any(str(draft_target) in line for line in problems), problems
    for path in shared_sentinels:
        assert path.read_text(encoding="utf-8") == "keep", path
    assert jacket_file.read_bytes() == jacket_before


@pytest.mark.parametrize("had_prior", [True, False])
def test_open_and_close_restore_original_binder_on_failure_after_persist(
    tmp_path: Path, monkeypatch, capsys, had_prior: bool
) -> None:
    from comment_review import exceptions
    from comment_review.flows import stage as stage_mod

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE, "b.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    run_dir = tmp_path / "run"
    jacket_file = _run_two_stage_clean(
        tmp_path, monkeypatch, capsys, repo, run_dir, ("a.py", "b.py")
    )
    orig_path = run_dir / ORIGINAL_BINDER
    saved_orig = orig_path.read_bytes()
    prior_bytes = saved_orig if had_prior else None
    if not had_prior:
        orig_path.unlink()

    def mutate_original(_repo, target_run_dir: Path, _known, _newly_seen) -> None:
        (target_run_dir / ORIGINAL_BINDER).write_bytes(b'{"mutated": true}')

    def fail_seed(*args, **kwargs):
        raise _Refused(["seed failed"])

    real_persist = stage_mod._persist_unseen
    real_seed = stage_mod._gather_and_seed
    monkeypatch.setattr(stage_mod, "_persist_unseen", mutate_original)
    monkeypatch.setattr(stage_mod, "_gather_and_seed", fail_seed)
    _lines, problems = open_stage(jacket_file, "4c", repo)
    assert problems == ["seed failed"]
    if had_prior:
        assert orig_path.read_bytes() == prior_bytes
    else:
        assert not orig_path.exists()

    monkeypatch.setattr(stage_mod, "_gather_and_seed", real_seed)
    monkeypatch.setattr(stage_mod, "_persist_unseen", real_persist)
    if not had_prior:
        orig_path.write_bytes(saved_orig)
    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [] and lines_4c

    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    for stored in jacket.stages["4c"].dispatched:
        copy_path = resolved_path(stored, jacket_file)
        copy = json.loads(copy_path.read_text(encoding="utf-8"))
        marks = {
            mark["address"]: a_clean(mark["address"])
            for sheet in copy["sheets"]
            for mark in sheet["marks"]
        }
        _overlaid(copy, marks)
        copy_path.write_text(json.dumps(copy), encoding="utf-8")
    proof_4c = tmp_path / "proof4c.json"
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4c",
        "--proof-out",
        str(proof_4c),
        with_stderr=True,
    )
    assert code == report.OK, printed
    loaded_4c, why = load_proof(proof_4c)
    assert loaded_4c is not None, why
    chief_4c = tmp_path / "chief4c.json"
    stage_root = resolved_path(jacket.stages["4c"].root, jacket_file)
    save_json(chief_4c, synthesize_chief_copy(loaded_4c, stage_root).serialize())

    real_publish = stage_mod._publish_replayed_bundle

    def publish_and_mutate(*args, **kwargs):
        res = real_publish(*args, **kwargs)
        (run_dir / ORIGINAL_BINDER).write_bytes(b'{"mutated": true}')
        return res

    def fail_save(*args, **kwargs):
        raise exceptions.Refused("save failed")

    monkeypatch.setattr(stage_mod, "_publish_replayed_bundle", publish_and_mutate)
    monkeypatch.setattr(stage_mod, "save_jacket", fail_save)
    if not had_prior:
        orig_path.unlink()
    else:
        orig_path.write_bytes(prior_bytes or b"")
    close_problems = close_stage(jacket_file, "4c", chief_4c, repo)
    assert close_problems and any("save failed" in p for p in close_problems)
    if had_prior:
        assert orig_path.read_bytes() == prior_bytes
    else:
        assert not orig_path.exists()


def test_gather_and_seed_keeps_file_under_directory_scope_out_of_arrivals(
    tmp_path: Path, monkeypatch
) -> None:
    from comment_review.desk.topology import read
    from comment_review.flows import stage as stage_mod

    repo = tmp_path / "repo"
    (repo / "src" / "z").mkdir(parents=True)
    (repo / "other").mkdir(parents=True)
    (repo / "src" / "z" / "a.py").write_text(
        f"v0 = 0\n{BASE}v1 = 1\n", encoding="utf-8"
    )
    (repo / "other" / "b.py").write_text(f"v0 = 0\n{BASE}v1 = 1\n", encoding="utf-8")
    git_in(repo, "init", "-q")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / "src"])
    assert not initial.unreadable, initial.unreadable
    topology = compose([("4c", [("block-context", 1)])], initial.binder)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("src",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    rows, _ = read(jacket.topology)

    seen_targets: list[Path] = []
    seen_arrivals: list[frozenset[str]] = []
    real_gather = stage_mod.gather
    real_write_dealt = stage_mod.write_dealt

    def spy_gather(root, targets, **kwargs):
        seen_targets.extend(targets)
        return real_gather(root, targets, **kwargs)

    def spy_write_dealt(*args, arrivals=frozenset(), **kwargs):
        seen_arrivals.append(arrivals)
        return real_write_dealt(*args, arrivals=arrivals, **kwargs)

    monkeypatch.setattr(stage_mod, "gather", spy_gather)
    monkeypatch.setattr(stage_mod, "write_dealt", spy_write_dealt)
    lines = stage_mod._gather_and_seed(
        jacket_file,
        jacket,
        rows[0],
        repo,
        repo,
        ["src/z/a.py", "other/b.py"],
        wrap_width=88,
    )
    assert lines
    assert seen_arrivals == [frozenset({"other/b.py"})]
    assert seen_targets == [repo / "src", repo / "other/b.py"]


def _setup_4a_4c_run(
    tmp_path: Path,
    files: dict[str, str],
    scope: tuple[str, ...],
    roles_4c: tuple[str, ...],
) -> tuple[Path, Path, Path, Path]:
    repo = tmp_path / "repo"
    repo.mkdir()
    for rel, body in files.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8", newline="\n")
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / rel for rel in scope])
    assert not initial.unreadable, initial.unreadable
    topology = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [(role, 1) for role in roles_4c]),
        ],
        initial.binder,
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", scope, repo) == []
    jacket_file = run_dir / JACKET_FILE
    lines_4a, reasons_4a = open_stage(jacket_file, "4a", repo)
    assert reasons_4a == [] and lines_4a
    jacket, problems = load_jacket(jacket_file)
    assert jacket is not None, problems
    copy_4a = resolved_path(jacket.stages["4a"].dispatched[0], jacket_file)
    return repo, run_dir, jacket_file, copy_4a


def _open_4c_and_find_b1(
    monkeypatch, capsys, jacket_file: Path, repo: Path, main_file: str
) -> tuple[Path, dict[str, Path]]:
    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [] and lines_4c
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    entry_4c = jacket.stages["4c"]
    root_4c = resolved_path(entry_4c.root, jacket_file)

    code, out = run_command(
        monkeypatch,
        capsys,
        addresses_command,
        "find",
        "--file",
        main_file,
        "--repo",
        str(root_4c),
        "--line",
        "2",
        "--series",
        "b",
        with_stderr=True,
    )
    assert code == report.OK and f"{main_file}@b1" in out, out

    copies_4c: dict[str, Path] = {}
    for stored in entry_4c.dispatched:
        p = resolved_path(stored, jacket_file)
        role = json.loads(p.read_text(encoding="utf-8"))["role"]
        copies_4c[role] = p
    return root_4c, copies_4c


def _finish_4c_and_verify_only_refusal(
    tmp_path: Path,
    monkeypatch,
    capsys,
    *,
    repo: Path,
    run_dir: Path,
    jacket_file: Path,
    root_4c: Path,
    copies_4c: dict[str, Path],
    peer_roles: tuple[str, ...],
    composed_addrs: tuple[str, ...],
    chief_order: tuple[str, ...],
    pages_to_prove: tuple[str, ...],
    main_file: str,
    cite: str,
) -> Path:
    def cli(mod, *argv: str) -> tuple[int, str]:
        return run_command(monkeypatch, capsys, mod, *argv, with_stderr=True)

    for role, copy_path in copies_4c.items():
        code, out = cli(
            check_command,
            "--edit-copy",
            str(copy_path),
            "--binder",
            str(received_binder_of(copy_path)),
        )
        assert code == report.OK, (role, out)

    # Keep intermediate proofs outside run_dir so intermediate steps do not
    # rebuild proof_4c before close_stage builds the closed stage proof.
    proof_4c = tmp_path / "4c_proof0.json"
    batch_4c = run_dir / "4c_batch1.json"
    code, out = cli(
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4c",
        "--proof-out",
        str(proof_4c),
        "--batch-out",
        str(batch_4c),
    )
    assert code == report.REREADS, out

    ans_args: list[str] = []
    for peer in peer_roles:
        ans_path = run_dir / f"4c_ans_{peer}.json"
        ans_args.extend(["--answers", f"{peer}={ans_path}"])
        for addr in composed_addrs:
            code, out = cli(
                diff_mark_command,
                "--sent",
                str(batch_4c),
                "--answers",
                str(ans_path),
                "--role",
                peer,
                "--address",
                addr,
                "--instruction",
                "clean",
                "--reason",
                "adopted block-context proposal",
                "--cite",
                cite,
                "--repo",
                str(root_4c),
            )
            assert code == report.OK, (peer, addr, out)

    turn1_4c = tmp_path / "4c_proof1.json"
    code, out = cli(
        turn_command,
        "--proof",
        str(proof_4c),
        *ans_args,
        "--proof-out",
        str(turn1_4c),
    )
    assert code == report.ESCALATIONS, out
    assert "for the chief -- advisory notes:" in out, out
    for addr in chief_order:
        assert f"{addr}: stage 4a:" in out, (addr, out)

    chief_4c = run_dir / "4c_chief.json"
    prev_proof = turn1_4c
    for idx, addr in enumerate(chief_order, start=1):
        next_proof = tmp_path / f"4c_disp{idx}.json"
        is_last = idx == len(chief_order)
        extra = ("--out", str(chief_4c)) if is_last else ()
        expected_rc = report.OK if is_last else report.ESCALATIONS
        code, out = cli(
            disposition_command,
            "--proof",
            str(prev_proof),
            "--proof-out",
            str(next_proof),
            *extra,
            "--address",
            addr,
            "--ruling",
            "taken_in",
            "--side",
            "block-context",
            "--reason",
            f"accept {addr} proposal",
        )
        assert code == expected_rc, (addr, out)
        prev_proof = next_proof

    assert chief_4c.is_file()
    assert close_stage(jacket_file, "4c", chief_4c, repo) == []

    out_full = tmp_path / "out_full"
    code, out = cli(
        proof_command,
        "--jacket",
        str(jacket_file),
        "--repo",
        str(repo),
        "--out",
        str(out_full),
    )
    assert code == report.OK, out

    pages_dir = out_full / "pages"
    code, out = cli(
        prove_unchanged_command,
        "--drafts",
        str(pages_dir),
        "--repo",
        str(repo),
        "--imprimatur",
        str(out_full / "imprimatur.json"),
        *pages_to_prove,
    )
    assert code == report.OK and f"{len(pages_to_prove)} proven." in out, out

    out_selective = tmp_path / "out_selective"
    code, out = cli(
        proof_command,
        "--jacket",
        str(jacket_file),
        "--repo",
        str(repo),
        "--only",
        f"4c:{main_file}@b1",
        "--out",
        str(out_selective),
    )
    assert code == report.BROKEN, out
    assert f"depends on omitted 4a:{main_file}@b1" in out, out
    assert not out_selective.exists()
    return pages_dir


def test_4a_whole_paragraph_drop_then_4c_add_at_vacated_address(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo, run_dir, jacket_file, copy_4a = _setup_4a_4c_run(
        tmp_path,
        {"m.py": "v0 = 0\n# Old block note.\nv1 = 1\n"},
        ("m.py",),
        ("block-context", "function-context"),
    )
    try:
        code, out = run_command(
            monkeypatch,
            capsys,
            mark_command,
            "--edit-copy",
            str(copy_4a),
            "--address",
            "m.py@b1",
            "--instruction",
            "drop",
            "--drop",
            "# Old block note.",
            "--reason",
            "obsolete note on v1",
            "--cite",
            "m.py:3",
            "--repo",
            str(repo),
            with_stderr=True,
        )
        assert code == report.OK, out

        proof_4a = tmp_path / "4a_proof0.json"
        code, out = run_command(
            monkeypatch,
            capsys,
            collate_command,
            "--jacket",
            str(jacket_file),
            "--stage",
            "4a",
            "--proof-out",
            str(proof_4a),
            with_stderr=True,
        )
        assert code == report.REREADS, out

        chief_4a = run_dir / "4a_chief.json"
        code, out = run_command(
            monkeypatch,
            capsys,
            disposition_command,
            "--proof",
            str(proof_4a),
            "--proof-out",
            str(tmp_path / "4a_final.json"),
            "--out",
            str(chief_4a),
            "--address",
            "m.py@b1",
            "--ruling",
            "taken_in",
            "--side",
            "ownership-context",
            "--reason",
            "confirm whole-paragraph drop at b1",
            with_stderr=True,
        )
        assert code == report.OK, out
        assert close_stage(jacket_file, "4a", chief_4a, repo) == []

        root_4c, copies_4c = _open_4c_and_find_b1(
            monkeypatch, capsys, jacket_file, repo, "m.py"
        )
        code, out = run_command(
            monkeypatch,
            capsys,
            mark_command,
            "--edit-copy",
            str(copies_4c["block-context"]),
            "--address",
            "m.py@b1",
            "--instruction",
            "add",
            "--missing",
            "note on v1 assignment",
            "--anchor",
            "`v1 = 1`",
            "--change",
            "# Replacement note on v1.",
            "--reason",
            "document v1 assignment",
            "--cite",
            "m.py:2",
            "--repo",
            str(root_4c),
            with_stderr=True,
        )
        assert code == report.OK, out

        pages_dir = _finish_4c_and_verify_only_refusal(
            tmp_path,
            monkeypatch,
            capsys,
            repo=repo,
            run_dir=run_dir,
            jacket_file=jacket_file,
            root_4c=root_4c,
            copies_4c=copies_4c,
            peer_roles=("function-context",),
            composed_addrs=("m.py@b1",),
            chief_order=("m.py@b1",),
            pages_to_prove=("m.py",),
            main_file="m.py",
            cite="m.py:2",
        )
        drafted_m = (pages_dir / "m.py").read_text(encoding="utf-8")
        assert "# Replacement note on v1." in drafted_m
        assert "# Old block note." not in drafted_m
    finally:
        cleanup_worktrees(jacket_file, repo)


def test_4a_auto_decided_moves_then_4c_edits_vacated_remaining_and_arrived(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo, run_dir, jacket_file, copy_4a = _setup_4a_4c_run(
        tmp_path,
        {
            "a.py": (
                "x = 0\n"
                "# Vacated note.\n"
                "x = 1\n"
                "# Kept first.\n"
                "\n"
                "# Movable second.\n"
                "def target():\n"
                "    return x\n"
            ),
            "b.py": "z = 9\n",
        },
        ("a.py",),
        ("block-context", "function-context", "module-context"),
    )
    try:
        for argv in (
            (
                "--address",
                "a.py@b1",
                "--instruction",
                "move",
                "--from",
                "a.py@b1",
                "--to",
                "b.py@b0",
                "--change",
                "# Vacated note.",
                "--raw-text",
                "# Vacated note.",
                "--reason",
                "note describes z in b.py",
                "--cite",
                "b.py:1",
            ),
            (
                "--address",
                "a.py@b2",
                "--instruction",
                "move",
                "--from",
                "Movable second.",
                "--to",
                "a.py@a1",
                "--change",
                "# Movable second.",
                "--raw-text",
                '    """Movable second."""',
                "--reason",
                "second paragraph documents target",
                "--cite",
                "a.py:7",
            ),
        ):
            code, out = run_command(
                monkeypatch,
                capsys,
                mark_command,
                "--edit-copy",
                str(copy_4a),
                *argv,
                "--repo",
                str(repo),
                with_stderr=True,
            )
            assert code == report.OK, out

        code, out = run_command(
            monkeypatch,
            capsys,
            check_command,
            "--edit-copy",
            str(copy_4a),
            "--binder",
            str(received_binder_of(copy_4a)),
            with_stderr=True,
        )
        assert code == report.OK, out

        chief_4a = run_dir / "4a_chief.json"
        code, out = run_command(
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
        assert code == report.OK, out
        assert chief_4a.is_file()
        assert close_stage(jacket_file, "4a", chief_4a, repo) == []

        root_4c, copies_4c = _open_4c_and_find_b1(
            monkeypatch, capsys, jacket_file, repo, "a.py"
        )
        jacket, _ = load_jacket(jacket_file)
        assert jacket is not None
        binder_4c, binder_why = load_binder(
            resolved_path(jacket.stages["4c"].binder, jacket_file)
        )
        assert binder_4c is not None, binder_why
        assert sorted(p.path for p in binder_4c.pages) == ["a.py", "b.py"]

        bc_copy = copies_4c["block-context"]
        for argv in (
            (
                "--address",
                "a.py@b1",
                "--instruction",
                "add",
                "--missing",
                "note on x reassignment",
                "--anchor",
                "`x = 1`",
                "--change",
                "# Replacement note on x.",
                "--reason",
                "state x reassignment at b1",
                "--cite",
                "a.py:2",
            ),
            (
                "--address",
                "a.py@b2",
                "--instruction",
                "correct",
                "--false",
                "Kept first.",
                "--true",
                "Kept first updated.",
                "--reason",
                "update remaining gap paragraph",
                "--cite",
                "a.py:4",
            ),
            (
                "--address",
                "a.py@a1",
                "--instruction",
                "patch",
                "--from",
                "Movable second.",
                "--to",
                "Return x from target.",
                "--reason",
                "describe target return value",
                "--cite",
                "a.py:6",
            ),
            (
                "--address",
                "b.py@b0",
                "--instruction",
                "clean",
                "--cite",
                "b.py:3",
            ),
        ):
            code, out = run_command(
                monkeypatch,
                capsys,
                mark_command,
                "--edit-copy",
                str(bc_copy),
                *argv,
                "--repo",
                str(root_4c),
                with_stderr=True,
            )
            assert code == report.OK, out

        for peer in ("function-context", "module-context"):
            peer_copy = copies_4c[peer]
            for addr, cite in (
                ("a.py@b2", "a.py:4"),
                ("a.py@a1", "a.py:6"),
                ("b.py@b0", "b.py:3"),
            ):
                code, out = run_command(
                    monkeypatch,
                    capsys,
                    mark_command,
                    "--edit-copy",
                    str(peer_copy),
                    "--address",
                    addr,
                    "--instruction",
                    "clean",
                    "--cite",
                    cite,
                    "--repo",
                    str(root_4c),
                    with_stderr=True,
                )
                assert code == report.OK, (peer, addr, out)

        pages_dir = _finish_4c_and_verify_only_refusal(
            tmp_path,
            monkeypatch,
            capsys,
            repo=repo,
            run_dir=run_dir,
            jacket_file=jacket_file,
            root_4c=root_4c,
            copies_4c=copies_4c,
            peer_roles=("function-context", "module-context"),
            composed_addrs=("a.py@b1", "a.py@b2", "a.py@a1"),
            chief_order=("a.py@a1", "a.py@b1", "a.py@b2"),
            pages_to_prove=("a.py", "b.py"),
            main_file="a.py",
            cite="a.py:4",
        )
        drafted_a = (pages_dir / "a.py").read_text(encoding="utf-8")
        assert "# Replacement note on x." in drafted_a
        assert "# Kept first updated." in drafted_a
        assert '"""Return x from target."""' in drafted_a
        drafted_b = (pages_dir / "b.py").read_text(encoding="utf-8")
        assert "# Vacated note." in drafted_b

        code, out = run_command(
            monkeypatch,
            capsys,
            lost_command,
            "--repo",
            str(repo),
            "--jacket",
            str(jacket_file),
            str(pages_dir),
            with_stderr=True,
        )
        assert code == report.OK, out
        assert "Vacated note." not in out, out
        assert "Kept first." in out, out
        assert "Movable second." in out, out
    finally:
        cleanup_worktrees(jacket_file, repo)
