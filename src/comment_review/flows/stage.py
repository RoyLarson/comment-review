"""A run's stages, as its jacket records them: opened, reopened, closed and read.

    open_stage(jacket_file, name, repo) -> (lines, problems)
    reopen_stage(jacket_file, name, repo) -> (lines, problems)
    close_stage(jacket_file, name, proof) -> problems
    stage_of(jacket_file, name) -> (OpenStage | None, problems)
                            an open stage's row, root, binder and copies,
                            which `collate --jacket` folds
    replay(jacket_file, repo, out, only) -> (lines, problems)
                            every closed proof set over the manuscript, which
                            `proof --jacket` drafts
    closed_proofs(jacket_file) -> (proofs, problems)
                            every stage's closed proof, which `lost --jacket`
                            reads for its agreed moves

A stage opens once every stage its `reads` chain names has closed. The first
open copies the manuscript and writes `<run-dir>/original_binder.json` as the
run's baseline of the checkout. A stage reading `"original"` is gathered from
the checkout; reopening it checks the checkout against `original_binder.json`
before re-seeding. Any other stage is gathered from `<run-dir>/root<name>`,
built here.

The build starts from a worktree of the jacket's pre-edit commit and sets the
manuscript over it, removing the tracked files the checkout had deleted, so the
tree is the checkout as the run started. It verifies the checkout directly
against `original_binder.json` (and grows `original_binder.json` when an earlier
stage's docket touches an out-of-scope file after verifying that file against
its recorded sha). It then sets each earlier stage's closed proof over that in
chain order through `revise.pull`, so the docket's sha refusal and the address
gate run on every stage tree, and last copies in each file under
`<run-dir>/freeform/draft/`. A root already on disk is refused and left as it
is; a build that refuses removes its root. Once the stage is recorded, removing
its root is the caller's.

The gather is the scope plus every page an earlier docket wrote, so a file
that received moved text is read even when the scope does not name it. Its
`read_from` carries the stage's name. The stage's copies are seeded from the
row the jacket holds, dealing any page written outside the scope across each
role's dispatches, into `<run-dir>/copies/`, and the jacket records the root,
the binder and the copies dispatched.

A stage that is open and has not closed reopens: its built root, its binder,
its copies and their received binders are removed, its jacket entry is cleared
last, and it opens again under the installed reader.

A stage closes when it is open and the proof is closed, stamped with its name,
and folded every copy the jacket records the stage dispatched. A jacket's
stages form one chain and a stage opens only once the one before it closed,
so one stage is open at a time.

The jacket records the proof's path and the sha256 of its bytes, and
`open_stage`, `reopen_stage`, `replay` and `closed_proofs` each refuse a proof
whose bytes changed since.

A run is set once every stage has closed. `replay` builds a tree as a root is
built, without the freeform drafts, and sets each stage's closed proof over it
in topology order, restricted to the places the author accepted where they
named any.

`UnreadableInput` is raised where the jacket or a proof will not read,
apart from the refusals each function returns; `stage`, `collate`, `proof`
and `lost` each catch it and exit on it as an unreadable input.
"""

import json
import shutil
import tempfile
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import NamedTuple

from comment_review import exceptions
from comment_review.desk.proof.master_proof import MasterProof
from comment_review.desk.stages import Stage
from comment_review.desk.topology import REVISE, read
from comment_review.docket.docket import Docket
from comment_review.flows import imprimatur, proof_views, revise
from comment_review.flows.distribute import IncompatibleBinder
from comment_review.flows.fan_out import (
    OverlappingShards,
    UncoveredPage,
    received_binder_of,
    write_dealt,
)
from comment_review.flows.gather import gather, not_gathered
from comment_review.flows.jacket import (
    JACKET_FILE,
    MANUSCRIPT,
    Closed,
    Jacket,
    StageEntry,
    exclude_paths,
    load_jacket,
    manuscript_deleted,
    resolved_path,
    run_exclusion,
    save_jacket,
    snapshot_manuscript,
    stored_path,
)
from comment_review.flows.proof_io import decode_proof, load_binder
from comment_review.flows.proof_setter import Refusal
from comment_review.flows.read_diagnostics import format_failure
from comment_review.flows.source import source_of
from comment_review.flows.transcribe import (
    CannotAdmit,
    CannotApprove,
    CannotTranscribe,
    docket_of_proof,
    unclosed,
)
from comment_review.machine.repo import (
    can_escape,
    git_worktree_add,
    git_worktree_remove,
    remove_tree,
    sha256_hex,
    walk_files,
    write_raw,
)
from comment_review.reading.addresser import cue_of, flatten
from comment_review.reading.diagnostics import ReadFailure

#: Where the run's baseline binder sits, under the run dir.
ORIGINAL_BINDER = "original_binder.json"

#: Where the freeform drafts a stage tree takes last sit, under the run dir.
FREEFORM_DRAFTS = ("freeform", "draft")

#: Where a stage's copies are written, under the run dir.
COPIES = "copies"

# Bound to names, for the reason `exceptions.py`'s module docstring gives.
DEAL_REFUSALS = (OverlappingShards, UncoveredPage, IncompatibleBinder)
BUILD_ERRORS = (OSError, exceptions.Refused)


class _Refused(Exception):
    """What a stage or the run refuses, with every reason."""

    def __init__(self, reasons: list[str]) -> None:
        super().__init__("; ".join(reasons))
        self.reasons = reasons


class UnreadableInput(Exception):
    """The jacket or a closed proof cannot be read as one, with every reason.

    An input that cannot be read, not a refusal of the stage, so the command
    exits on it with its own code.
    """

    def __init__(self, reasons: list[str]) -> None:
        """Hold every reason and say them in the message too."""
        super().__init__("; ".join(reasons))
        self.reasons = reasons


def _rows(jacket_file: Path, name: str) -> tuple[Jacket, list[Stage], Stage]:
    """The jacket, its topology rows and the row named `name`."""
    jacket, problems = load_jacket(jacket_file)
    if jacket is None:
        raise UnreadableInput(problems)
    # The jacket's reader has read the topology, so it reads again.
    rows, _ = read(jacket.topology)
    stage = next((row for row in rows if row.name == name), None)
    if stage is None:
        known = ", ".join(row.name for row in rows)
        raise _Refused(
            [f"stage {name!r} is not a row of the topology -- it holds: {known}"]
        )
    return jacket, rows, stage


def _chain(rows: list[Stage], stage: Stage) -> list[Stage]:
    """The stages `stage` reads after, earliest first; [] if it reads the original."""
    by_name = {row.name: row for row in rows}
    chain: list[Stage] = []
    reads = stage.reads
    # `read` refuses a `reads` naming no earlier row, so every name is a row.
    while reads.startswith(REVISE):
        earlier = by_name[reads[len(REVISE) :]]
        chain.insert(0, earlier)
        reads = earlier.reads
    return chain


def _closed(jacket: Jacket, name: str) -> Closed | None:
    entry = jacket.stages.get(name)
    return entry.closed if entry is not None else None


def open_stage(jacket_file: Path, name: str, repo: Path) -> tuple[list[str], list[str]]:
    """Build stage `name`'s tree, gather it, seed its copies and record it.

    Args:
        jacket_file: the run's `jacket.json`; its directory is the run dir.
        name: the stage to open, a row of the jacket's topology.
        repo: the checkout the run reviews.

    Returns:
        `(the lines to print, [])`, or `([], every reason it did not open)`.

    Raises:
        UnreadableInput: `jacket_file` cannot be read as a jacket, or an
            earlier stage's closed proof cannot be read.
    """
    try:
        return _open(jacket_file, name, repo.resolve()), []
    except _Refused as refused:
        return [], refused.reasons


def _open(jacket_file: Path, name: str, repo: Path) -> list[str]:
    jacket, rows, stage = _rows(jacket_file, name)
    if name in jacket.stages:
        raise _Refused([f"stage {name!r} has already opened"])
    chain = _chain(rows, stage)
    proofs = [
        proof
        for _, proof in _load_closed(
            jacket_file,
            jacket,
            [one.name for one in chain],
            lambda waiting: (
                f"stage {name!r} reads after {', '.join(waiting)}, which has not"
                " closed -- close each earlier stage first"
            ),
        )
    ]
    run_dir = jacket_file.parent.resolve()
    if not (run_dir / MANUSCRIPT).exists():
        _, problems = snapshot_manuscript(repo, jacket.scope, run_dir, jacket.ref)
        if problems:
            raise _Refused(problems)
    if not chain:
        if (run_dir / ORIGINAL_BINDER).exists():
            _verify_checkout_unchanged(repo, run_dir, jacket, jacket_file=jacket_file)
        return _gather_and_seed(jacket_file, jacket, stage, repo, [])
    root = (run_dir / f"root{name}").resolve()
    if root.exists() or root.is_symlink():
        raise _Refused(
            [f"{root} already exists -- a leftover root is removed, never reused"]
        )
    why = git_worktree_add(repo, root, jacket.ref)
    if why:
        raise _Refused([why])
    try:
        written = _build(root, run_dir, proofs, repo, jacket, jacket_file)
        return _gather_and_seed(jacket_file, jacket, stage, root.resolve(), written)
    except BaseException:
        # An unrecorded root would be a leftover the next `stage open` refuses.
        git_worktree_remove(repo, root)
        raise


def _load_closed(
    jacket_file: Path,
    jacket: Jacket,
    names: list[str],
    waiting_message: Callable[[list[str]], str],
) -> list[tuple[str, MasterProof]]:
    """Load each stage's closed proof in `names` order, or refuse any still open."""
    closed = {one: _closed(jacket, one) for one in names}
    waiting = [one for one, proof in closed.items() if proof is None]
    if waiting:
        raise _Refused([waiting_message(waiting)])
    return [
        (one, _closed_proof(jacket_file, one, proof))
        for one, proof in closed.items()
        if proof is not None
    ]


def _closed_proof(jacket_file: Path, name: str, closed: Closed) -> MasterProof:
    """Stage `name`'s closed proof, refused where its bytes changed since it closed."""
    path = resolved_path(closed.proof, jacket_file)
    try:
        raw = path.read_bytes()
    except OSError as err:
        raise UnreadableInput([f"stage {name!r}'s closed proof {path}: {err}"]) from err
    if sha256_hex(raw) != closed.sha256:
        raise _Refused(
            [f"stage {name!r}'s closed proof {path} changed since it closed"]
        )
    proof, problems = decode_proof(path, raw)
    if proof is None:
        raise UnreadableInput(problems)
    return proof


def _build(
    root: Path,
    run_dir: Path,
    proofs: list[MasterProof],
    repo: Path,
    jacket: Jacket,
    jacket_file: Path,
) -> list[str]:
    """Set the manuscript, each proof and the freeform drafts over `root`.

    Returns:
        Every page an earlier docket wrote, repo-relative posix, sorted.
    """
    written: set[str] = set()
    with _setting(root):
        _start(root, run_dir)
        known = _verify_checkout_unchanged(
            repo,
            run_dir,
            jacket,
            jacket_file=jacket_file,
            proofs=proofs,
        )
        for proof in proofs:
            docket = docket_of_proof(proof, root)
            _verify_unseen(
                repo,
                run_dir,
                jacket,
                docket,
                known,
                jacket_file=jacket_file,
                proofs=proofs,
            )
            refusals, _ = _set(docket, root, run_dir)
            if refusals:
                raise _Refused(_refusal_lines(proof.stage, refusals))
            written.update(schedule.path for schedule in docket.schedules)
        _overlay(run_dir.joinpath(*FREEFORM_DRAFTS), root)
    return sorted(written)


@contextmanager
def _setting(root: Path) -> Iterator[None]:
    """Turn what setting a proof over `root` raises into the stage's refusal."""
    try:
        yield
    except CannotTranscribe as refused:
        raise _Refused(list(refused.reasons)) from refused
    except revise.AddressesMoved as moved:
        raise _Refused([f"the address space moved -- {moved}"]) from moved
    except OSError as err:
        raise _Refused([f"cannot build {root}: {err}"]) from err


def _start(root: Path, run_dir: Path) -> None:
    """Set the manuscript over `root` and remove the files the checkout had deleted."""
    deleted, problems = manuscript_deleted(run_dir)
    if problems:
        raise _Refused(problems)
    _overlay(run_dir / MANUSCRIPT, root)
    for rel in deleted:
        (root / rel).unlink(missing_ok=True)


def _scoped_files(
    base: Path, scope: Iterable[str], repo: Path, exclude: Path | None
) -> set[str]:
    """Repo-relative posix paths matched by `scope` under `base`, outside `exclude`."""
    rels: set[str] = set()
    for target in scope:
        if can_escape(target):
            continue
        rels.update(
            path.relative_to(base).as_posix() for path in walk_files(base / target)
        )
    return exclude_paths(rels, repo, exclude)


def _load_binder_baseline(binder_path: Path) -> tuple[dict[str, str], set[str]]:
    """Load `(page_shas, freeform)` from `binder_path` or raise `UnreadableInput`."""
    binder, problems = load_binder(binder_path)
    if binder is None:
        raise UnreadableInput(problems)
    return {page.path: page.sha for page in binder.pages}, set(binder.freeform)


def _load_original_baseline(
    run_dir: Path,
    jacket: Jacket,
    *,
    jacket_file: Path | None = None,
    proofs: Iterable[MasterProof] = (),
) -> tuple[dict[str, str], set[str]]:
    """Load `(page_shas, freeform)` from the run's original baseline.

    Reads `<run-dir>/original_binder.json` when present; otherwise falls back
    to the first topology stage's recorded binder, or to the first stage's
    closed proof when a pre-built jacket carries no binder file.
    """
    original_path = run_dir / ORIGINAL_BINDER
    if original_path.exists():
        return _load_binder_baseline(original_path)
    rows, _ = read(jacket.topology)
    resolved_jacket = jacket_file if jacket_file is not None else run_dir / JACKET_FILE
    proof_list = tuple(proofs)
    if rows and rows[0].name in jacket.stages:
        binder_path = resolved_path(jacket.stages[rows[0].name].binder, resolved_jacket)
        if binder_path.is_file() or not proof_list:
            return _load_binder_baseline(binder_path)
    if proof_list:
        first = proof_list[0]
        page_shas = {
            **first.page_shas,
            **{
                sheet.path: sheet.sha
                for copy in first.edit_copies
                for sheet in copy.sheets
            },
        }
        return page_shas, set()
    return _load_binder_baseline(original_path)


def _page_drift_problem(repo_resolved: Path, rel: str, expected_sha: str) -> str | None:
    """Return a refusal if `repo_resolved / rel` moved or its sha changed."""
    now_path = repo_resolved / rel
    if not now_path.is_file():
        return f"{rel}: deleted since the run started"
    held = source_of(now_path)
    if isinstance(held, ReadFailure):
        return (
            f"{rel}: changed since the run started -- {format_failure(held, path=rel)}"
        )
    if held.sha != expected_sha:
        return (
            f"{rel}: changed since the run started -- started at"
            f" {expected_sha}, reads now as {held.sha}"
        )
    return None


def _verify_checkout_unchanged(
    repo: Path,
    run_dir: Path,
    jacket: Jacket,
    *,
    jacket_file: Path | None = None,
    proofs: Iterable[MasterProof] = (),
) -> set[str]:
    """Refuse when any run file in `repo` differs from the original baseline."""
    repo_resolved = repo.resolve()
    run_resolved = run_dir.resolve()
    exclude = run_exclusion(repo_resolved, run_resolved)
    page_shas, freeform = _load_original_baseline(
        run_resolved, jacket, jacket_file=jacket_file, proofs=proofs
    )
    known = set(page_shas) | freeform
    scoped = _scoped_files(repo_resolved, jacket.scope, repo_resolved, exclude)
    problems: list[str] = [
        f"{rel}: added since the run started" for rel in sorted(scoped - known)
    ]
    for rel, expected_sha in sorted(page_shas.items()):
        problem = _page_drift_problem(repo_resolved, rel, expected_sha)
        if problem is not None:
            problems.append(problem)
    for rel in sorted(freeform):
        now_path = repo_resolved / rel
        if not now_path.is_file():
            problems.append(f"{rel}: deleted since the run started")
            continue
        was_path = run_resolved / MANUSCRIPT / rel
        try:
            was_bytes = was_path.read_bytes()
            now_bytes = now_path.read_bytes()
        except OSError as err:
            problems.append(f"{rel}: changed since the run started -- {err}")
        else:
            if was_bytes != now_bytes:
                problems.append(
                    f"{rel}: changed since the run started -- started at"
                    f" {sha256_hex(was_bytes)[:16]}, reads now as"
                    f" {sha256_hex(now_bytes)[:16]}"
                )
    if problems:
        raise _Refused(problems)
    return known


def _verify_unseen(
    repo: Path,
    run_dir: Path,
    jacket: Jacket,
    docket: Docket,
    known: set[str],
    *,
    jacket_file: Path | None = None,
    proofs: Iterable[MasterProof] = (),
) -> None:
    """Verify out-of-scope pages `docket` schedules and grow the original binder."""
    repo_resolved = repo.resolve()
    run_resolved = run_dir.resolve()
    exclude = run_exclusion(repo_resolved, run_resolved)
    new_schedules = [
        schedule
        for schedule in docket.schedules
        if schedule.path not in known
        and not can_escape(schedule.path)
        and schedule.path in exclude_paths((schedule.path,), repo_resolved, exclude)
    ]
    if not new_schedules:
        return
    known_snapshot = _verify_checkout_unchanged(
        repo_resolved,
        run_resolved,
        jacket,
        jacket_file=jacket_file,
        proofs=proofs,
    )
    problems: list[str] = []
    for schedule in new_schedules:
        problem = _page_drift_problem(repo_resolved, schedule.path, schedule.sha)
        if problem is not None:
            problems.append(problem)
    if problems:
        raise _Refused(problems)
    new_paths = [schedule.path for schedule in new_schedules]
    targets = [repo_resolved / rel for rel in (*sorted(known_snapshot), *new_paths)]
    got = gather(repo_resolved, targets)
    if got.unreadable:
        raise _Refused([not_gathered(len(targets), got.unreadable)])
    wire = got.binder.serialize()
    try:
        write_raw(
            run_resolved / ORIGINAL_BINDER,
            json.dumps(wire, indent=1, default=str),
        )
    except BUILD_ERRORS as err:
        raise _Refused(
            [f"cannot write {run_resolved / ORIGINAL_BINDER}: {err}"]
        ) from err
    known.update(new_paths)


def _set(
    docket: Docket, root: Path, run_dir: Path
) -> tuple[list[Refusal], dict[str, tuple[str, ...]]]:
    """Set `docket` over `root` through `revise.pull`.

    Returns:
        `(what refused, {})`, or `([], revise.Pulled.documented)` once set.
    """
    if not docket.schedules:
        return [], {}
    scratch = Path(tempfile.mkdtemp(prefix="pull-", dir=run_dir))
    try:
        pulled = revise.pull(docket, root, scratch / "revise")
        if pulled.refusals:
            return pulled.refusals, {}
        for schedule in docket.schedules:
            shutil.copyfile(pulled.root / schedule.path, root / schedule.path)
        return [], pulled.documented
    finally:
        remove_tree(scratch, ignore_errors=True)


def _refusal_lines(
    stage: str, refusals: list[Refusal], why: Callable[[Refusal], str] = lambda _: ""
) -> list[str]:
    """One line per refusal setting stage `stage`'s proof, each with `why` after it."""
    return [
        f"stage {stage!r}: REFUSED at {one.step}: {one.path or '<the set>'}"
        f" -- {one.why}{why(one)}"
        for one in refusals
    ]


def _overlay(source: Path, root: Path) -> None:
    """Copy every file under `source` to the same relative path under `root`."""
    if not source.is_dir():
        return
    for path in walk_files(source):
        target = root / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)


def _gather_and_seed(
    jacket_file: Path,
    jacket: Jacket,
    stage: Stage,
    root: Path,
    written: list[str],
) -> list[str]:
    """Gather `root`, seed the stage's copies, record the stage; the lines to print."""
    unscoped = [rel for rel in written if rel not in jacket.scope]
    targets = [root / rel for rel in (*jacket.scope, *unscoped)]
    arrivals = frozenset(unscoped)
    got = gather(root, targets, stage=stage.name)
    if got.unreadable:
        raise _Refused([not_gathered(len(targets), got.unreadable)])
    run_dir = jacket_file.parent
    binder_path = run_dir / f"binder{stage.name}.json"
    original_path = run_dir / ORIGINAL_BINDER
    wire = got.binder.serialize()
    try:
        raw_binder = json.dumps(wire, indent=1, default=str)
        write_raw(binder_path, raw_binder)
        if not stage.reads.startswith(REVISE) and not original_path.exists():
            write_raw(original_path, raw_binder)
        copies = write_dealt(got.binder, stage, run_dir / COPIES, arrivals=arrivals)
        entry = StageEntry(
            root=stored_path(root, jacket_file),
            binder=stored_path(binder_path, jacket_file),
            dispatched=tuple(stored_path(path, jacket_file) for path, _ in copies),
        )
        save_jacket(
            jacket_file, replace(jacket, stages={**jacket.stages, stage.name: entry})
        )
    except DEAL_REFUSALS as refused:
        raise _Refused([f"stage {stage.name!r}: {refused}"]) from refused
    except BUILD_ERRORS as err:
        raise _Refused([f"stage {stage.name!r}: {err}"]) from err
    places = sum(len(page["rows"]) for page in wire["pages"])
    return [
        f"stage {stage.name!r} opened: root {root}; binder {binder_path},"
        f" {places} places on {len(wire['pages'])} pages",
        *(line for _, line in copies),
    ]


def reopen_stage(
    jacket_file: Path, name: str, repo: Path
) -> tuple[list[str], list[str]]:
    """Discard open stage `name`'s root, binder and copies, then open it again.

    The stage is gathered again under the installed reader. A stage that reads
    `"original"` was gathered from the checkout, so no root is removed.

    Returns:
        `(the lines to print, [])`, or `([], every reason it did not reopen)`.
        A removal that leaves anything on disk keeps the stage's entry, so the
        jacket still records what is there and a later reopen removes it.

    Raises:
        UnreadableInput: `jacket_file` cannot be read as a jacket, or an
            earlier stage's closed proof cannot be read.
    """
    try:
        _discard(jacket_file, name, repo.resolve())
        return _open(jacket_file, name, repo.resolve()), []
    except _Refused as refused:
        return [], refused.reasons


def _discard(jacket_file: Path, name: str, repo: Path) -> None:
    """Remove what `stage open` wrote for stage `name`, then its jacket entry."""
    jacket, rows, stage = _rows(jacket_file, name)
    entry = jacket.stages.get(name)
    if entry is None:
        raise _Refused([f"stage {name!r} has not opened -- open it with `stage open`"])
    if entry.closed is not None:
        raise _Refused([f"stage {name!r} has closed, and a closed stage stays closed"])
    # Only one stage is open at a time, so no later stage has an entry to clear.
    roots = [jacket_file.parent / f"root{name}"] if _chain(rows, stage) else []
    for root in roots:
        git_worktree_remove(repo, root)
    files = [resolved_path(entry.binder, jacket_file)]
    # Each dispatch's freeform directory is named for its copy; a relaunch
    # reuses the name, so the discarded run's findings go with the copy.
    folders = []
    for stored in entry.dispatched:
        copy = resolved_path(stored, jacket_file)
        files += [copy, received_binder_of(copy)]
        folders.append(jacket_file.parent / "freeform" / copy.stem)
    left = [str(root) for root in roots if root.exists() or root.is_symlink()]
    for path in files:
        try:
            path.unlink(missing_ok=True)
        except OSError as err:
            left.append(f"{path} ({err})")
    for folder in folders:
        try:
            remove_tree(folder)
        except FileNotFoundError:
            pass
        except OSError as err:
            left.append(f"{folder} ({err})")
    if left:
        raise _Refused(
            [
                f"stage {name!r} is still open; cannot remove {', '.join(left)}"
                " -- remove each and reopen the stage"
            ]
        )
    try:
        save_jacket(
            jacket_file,
            replace(
                jacket,
                stages={one: e for one, e in jacket.stages.items() if one != name},
            ),
        )
    except BUILD_ERRORS as err:
        raise _Refused([f"stage {name!r}: {err}"]) from err


def close_stage(jacket_file: Path, name: str, proof_path: Path) -> list[str]:
    """Record `proof_path` as stage `name`'s closed proof.

    Returns:
        `[]` once the jacket records it, or every reason it does not.

    Raises:
        UnreadableInput: `jacket_file` cannot be read as a jacket, or
            `proof_path` as a master proof.
    """
    try:
        _close(jacket_file, name, proof_path)
    except _Refused as refused:
        return refused.reasons
    return []


def _close(jacket_file: Path, name: str, proof_path: Path) -> None:
    jacket, _, _ = _rows(jacket_file, name)
    entry = jacket.stages.get(name)
    if entry is None:
        raise _Refused([f"stage {name!r} has not opened"])
    if entry.closed is not None:
        raise _Refused([f"stage {name!r} has already closed"])
    try:
        raw = proof_path.read_bytes()
    except exceptions.READ_ERRORS as err:
        raise UnreadableInput([f"cannot read {proof_path}: {err}"]) from err
    proof, problems = decode_proof(proof_path, raw)
    if proof is None:
        raise UnreadableInput(problems)
    if proof.stage != name:
        raise _Refused(
            [f"{proof_path} is stage {proof.stage!r}'s proof, not stage {name!r}'s"]
        )
    still_open = unclosed(proof)
    if still_open:
        raise _Refused([f"{proof_path} has not closed", *still_open])
    if proof.returned != entry.dispatched:
        missing = [one for one in entry.dispatched if one not in proof.returned]
        raise _Refused(
            [
                f"{proof_path} folded {len(proof.returned)} of the"
                f" {len(entry.dispatched)} copies stage {name!r} dispatched"
                + (f"; not returned: {', '.join(missing)}" if missing else "")
            ]
        )
    try:
        closed = Closed(stored_path(proof_path, jacket_file), sha256_hex(raw))
        save_jacket(
            jacket_file,
            replace(
                jacket, stages={**jacket.stages, name: replace(entry, closed=closed)}
            ),
        )
    except BUILD_ERRORS as err:
        raise _Refused([f"stage {name!r}: {err}"]) from err


def replay(
    jacket_file: Path, repo: Path, out: Path, only: tuple[str, ...] | None = None
) -> tuple[list[str], list[str]]:
    """Set every stage's closed proof over the manuscript; draft each page written.

    The tree is built as `stage open` builds a root, and each stage's proof is
    set over it in topology order through `revise.pull`, so a stage's place on
    a page whose replayed text differs from the text that stage read is
    refused by the docket's sha refusal.

    Args:
        jacket_file: the run's `jacket.json`.
        repo: the checkout the run reviews.
        out: where the drafts are written, one per page a proof set, at its
            repo path, beside the `imprimatur` record of the `a` places
            (docstrings) and `f0` (approved interpreter-line changes) each
            page's proof let change. Must not exist yet.
        only: the places the author accepted, each `<stage>:<address>`; None
            accepts every place.

    Returns:
        `(the lines to print, [])`, or `([], every reason nothing was drafted)`.
        A sha refusal names each place an earlier stage set on that page that
        the author did not accept.

    Raises:
        UnreadableInput: `jacket_file` cannot be read as a jacket, a closed
            proof cannot be read, or a page identity it claims will not admit.
    """
    try:
        return _replay(jacket_file, repo.resolve(), out, only), []
    except _Refused as refused:
        return [], refused.reasons


def closed_proofs(
    jacket_file: Path,
) -> tuple[list[tuple[str, MasterProof]], list[str]]:
    """Every stage's closed proof, in topology order, once every stage has closed.

    Returns:
        `([(stage, proof), ...], [])`, or `([], every reason they are not all
        closed, or that a closed proof changed since its stage closed)`.

    Raises:
        UnreadableInput: `jacket_file` cannot be read as a jacket, or a closed
            proof cannot be read.
    """
    jacket, problems = load_jacket(jacket_file)
    if jacket is None:
        raise UnreadableInput(problems)
    try:
        return _all_closed(jacket_file, jacket), []
    except _Refused as refused:
        return [], refused.reasons


def _all_closed(jacket_file: Path, jacket: Jacket) -> list[tuple[str, MasterProof]]:
    rows, _ = read(jacket.topology)
    return _load_closed(
        jacket_file,
        jacket,
        [row.name for row in rows],
        lambda waiting: (
            f"stage {', '.join(waiting)} has not closed -- every stage of the"
            " topology closes before the run is set"
        ),
    )


def _replay(
    jacket_file: Path, repo: Path, out: Path, only: tuple[str, ...] | None
) -> list[str]:
    jacket, problems = load_jacket(jacket_file)
    if jacket is None:
        raise UnreadableInput(problems)
    proofs = _all_closed(jacket_file, jacket)
    accepted = _accepted(only, [name for name, _ in proofs])
    run_dir = jacket_file.parent.resolve()
    scratch = Path(tempfile.mkdtemp(prefix="replay-", dir=run_dir))
    tree = (scratch / "tree").resolve()
    try:
        why = git_worktree_add(repo, tree, jacket.ref)
        if why:
            raise _Refused([why])
        with _setting(tree):
            _start(tree, run_dir)
            known = _verify_checkout_unchanged(
                repo,
                run_dir,
                jacket,
                jacket_file=jacket_file,
                proofs=[proof for _, proof in proofs],
            )
        written, views = _replayed(
            tree, run_dir, jacket, jacket_file, proofs, accepted, repo, known
        )
        try:
            for rel in written:
                (out / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(tree / rel, out / rel)
            imprimatur.save(out, written)
            proof_views.save_replay(out, repo, views)
        except OSError as err:
            remove_tree(out, ignore_errors=True)
            raise _Refused([f"cannot write the drafts into {out}: {err}"]) from err
    finally:
        git_worktree_remove(repo, tree)
        remove_tree(scratch, ignore_errors=True)
    return [
        *(f"{rel} -> {out / rel}" for rel in written),
        f"{len(written)} page(s) drafted for review",
    ]


def _accepted(
    only: tuple[str, ...] | None, names: list[str]
) -> dict[str, tuple[str, ...]] | None:
    """Each stage's accepted addresses, from `<stage>:<address>`; None accepts all."""
    if only is None:
        return None
    by_stage: dict[str, list[str]] = {name: [] for name in names}
    bad = []
    for one in only:
        name, colon, address = one.partition(":")
        if colon and address and name in by_stage:
            by_stage[name].append(address)
        else:
            bad.append(
                f"{one!r} names no stage's place -- name each as <stage>:<address>,"
                f" the stage one of {', '.join(names)}"
            )
    if bad:
        raise _Refused(bad)
    return {name: tuple(addresses) for name, addresses in by_stage.items()}


def _replayed(
    tree: Path,
    run_dir: Path,
    jacket: Jacket,
    jacket_file: Path,
    proofs: list[tuple[str, MasterProof]],
    accepted: dict[str, tuple[str, ...]] | None,
    repo: Path,
    known: set[str],
) -> tuple[dict[str, set[str]], list[proof_views.StageView]]:
    """Set the manuscript and each stage's accepted places over `tree`.

    Returns:
        `(written, views)`: every page a proof set (repo-relative posix,
        sorted) -> the `a` places (docstrings) and `f0` (approved
        interpreter-line changes) that any stage's proof let change on it, and
        the accepted stage views for comparison rendering.
    """
    written: dict[str, set[str]] = {}
    views: list[proof_views.StageView] = []
    # The flattened page name -> each `<stage>:<address>` set there that the
    # author did not accept.
    declined: dict[str, list[str]] = {}

    def unaccepted(name: str, one: Refusal) -> str:
        names = declined.get(flatten(one.path), []) if one.step == "verify" else []
        if not names:
            return ""
        return (
            f"; stage {name!r} read {one.path} with {', '.join(names)} set, and the"
            f" author did not accept {'it' if len(names) == 1 else 'them'} -- accept"
            f" {'it' if len(names) == 1 else 'them'} too, or decline stage"
            f" {name!r}'s places on {one.path}"
        )

    with _setting(tree):
        for name, proof in proofs:
            only = None if accepted is None else accepted[name]
            try:
                docket = docket_of_proof(proof, tree, only=only)
            except CannotAdmit as unread:
                raise UnreadableInput(list(unread.reasons)) from unread
            except CannotApprove as refused:
                raise _Refused(
                    [
                        f"stage {name!r}: the approval names a place this proof"
                        " cannot set",
                        *refused.reasons,
                    ]
                ) from refused
            _verify_unseen(
                repo,
                run_dir,
                jacket,
                docket,
                known,
                jacket_file=jacket_file,
                proofs=[one for _, one in proofs],
            )
            refusals, documented = _set(docket, tree, run_dir)
            if refusals:
                raise _Refused(
                    _refusal_lines(name, refusals, partial(unaccepted, name))
                )
            for schedule in docket.schedules:
                cues = written.setdefault(schedule.path, set())
                cues.update(documented.get(schedule.path, ()))
            views.append(
                proof_views.StageView(
                    proof=proof,
                    only=only,
                    paths={flatten(s.path): s.path for s in docket.schedules},
                    readings={s.path: s.reading for s in docket.schedules},
                )
            )
            if only is not None:
                for place in proof.places:
                    if place.changed and place.address not in only:
                        declined.setdefault(cue_of(place.address).path, []).append(
                            f"{name}:{place.address}"
                        )
    return dict(sorted(written.items())), views


class Dispatched(NamedTuple):
    """One copy an open stage dispatched.

    Attributes:
        name: the copy as the jacket records it, relative to the jacket file.
        copy: the copy's path.
        binder: its received binder's path.
        role: the role its dispatch names.
    """

    name: str
    copy: Path
    binder: Path
    role: str


class OpenStage(NamedTuple):
    """What `collate` folds an open stage from, all of it off the jacket.

    Attributes:
        row: the stage's topology row.
        root: the tree the stage was gathered from.
        binder: the stage's binder.
        dispatched: each copy the stage dispatched, in dispatch order.
    """

    row: Stage
    root: Path
    binder: Path
    dispatched: tuple[Dispatched, ...]


def stage_of(jacket_file: Path, name: str) -> tuple[OpenStage | None, list[str]]:
    """Stage `name` as the jacket records it, while it is open.

    Returns:
        `(the stage, [])`, or `(None, reasons)` where it is not a row, has not
        opened, has closed, or records another count of copies than its row
        dispatches.

    Raises:
        UnreadableInput: `jacket_file` cannot be read as a jacket.
    """
    try:
        jacket, _, row = _rows(jacket_file, name)
    except _Refused as refused:
        return None, refused.reasons
    entry = jacket.stages.get(name)
    if entry is None:
        return None, [f"stage {name!r} has not opened -- open it with `stage open`"]
    if entry.closed is not None:
        return None, [f"stage {name!r} has already closed"]
    if len(entry.dispatched) != len(row.dispatches):
        return None, [
            f"{jacket_file} records {len(entry.dispatched)} copies for stage"
            f" {name!r}, and its row dispatches {len(row.dispatches)}"
        ]
    dispatched = []
    for stored, dispatch in zip(entry.dispatched, row.dispatches, strict=True):
        copy = resolved_path(stored, jacket_file)
        dispatched.append(
            Dispatched(stored, copy, received_binder_of(copy), str(dispatch.role))
        )
    return (
        OpenStage(
            row,
            resolved_path(entry.root, jacket_file),
            resolved_path(entry.binder, jacket_file),
            tuple(dispatched),
        ),
        [],
    )
