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
    a_move,
    a_real_binder_over,
    git_in,
)

from comment_review.commands import check as check_command
from comment_review.commands import collate as collate_command
from comment_review.commands import report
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
    lines_reopened, reasons_reopened = open_stage(jacket_file, "4a", repo)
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
    assert close_stage(jacket_file, "4a", chief_4a) == []

    before_grow, problems = load_binder(run_dir / ORIGINAL_BINDER)
    assert before_grow is not None, problems
    assert [p.path for p in before_grow.pages] == ["a.py"]

    saved_n = (repo / "n.py").read_bytes()
    (repo / "n.py").write_bytes(saved_n.replace(b"\n", b"\r\n"))
    _lines, refused_open = open_stage(jacket_file, "4c", repo)
    assert any("n.py: changed since the run started" in r for r in refused_open), (
        refused_open
    )
    still_ungrown, problems = load_binder(run_dir / ORIGINAL_BINDER)
    assert still_ungrown is not None, problems
    assert [p.path for p in still_ungrown.pages] == ["a.py"]

    (repo / "n.py").write_bytes(saved_n)
    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [] and lines_4c
    grown, problems = load_binder(run_dir / ORIGINAL_BINDER)
    assert grown is not None, problems
    assert [p.path for p in grown.pages] == ["a.py", "n.py"]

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
