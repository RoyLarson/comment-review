"""A run's stages, as its jacket records them: opened, reopened, closed and read.

    open_stage(jacket_file, name, repo) -> (lines, problems)
    reopen_stage(jacket_file, name, repo) -> (lines, problems)
    close_stage(jacket_file, name, chief_path) -> problems
    stage_of(jacket_file, name) -> (OpenStage | None, problems)
                            an open stage's row, root, binder, copies and
                            downstream-reader flag, which `collate --jacket`
                            folds
    replay(jacket_file, repo, out, only) -> (lines, problems)
                            every closed chief edit copy set over the
                            manuscript, which `proof --jacket` drafts
    closed_copies(jacket_file) -> (copies, problems)
                            every stage's closed chief edit copy, which
                            `lost --jacket` reads for its agreed moves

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
its recorded sha). It then sets each earlier stage's closed copy-chief edit
copy over that in chain order through `revise.pull`, so the docket's sha
refusal and the address gate run on every stage tree, and last copies in each
file under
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
`open_stage`, `reopen_stage`, `replay` and `closed_copies` each refuse a proof
whose bytes changed since.

A run is set once every stage has closed. `replay` builds a tree as a root is
built, without the freeform drafts, and sets each stage's closed copy-chief
edit copy over it in topology order, restricted to the places the author
accepted where they named any.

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
from comment_review.desk.proof.chief_copy import ChiefCopy, PlaceOutcome
from comment_review.desk.stages import Stage
from comment_review.desk.topology import REVISE, read
from comment_review.differences import DEFAULT_WRAP_WIDTH, wrap_width_problem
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
from comment_review.flows.proof_io import decode_chief_copy, load_binder
from comment_review.flows.proof_setter import Refusal
from comment_review.flows.read_diagnostics import format_failure
from comment_review.flows.source import source_of
from comment_review.flows.transcribe import (
    CannotAdmit,
    CannotApprove,
    CannotTranscribe,
    ChiefTranscription,
    transcribe_chief,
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
from comment_review.reading.series import ADDRESSED, Series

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


def open_stage(
    jacket_file: Path,
    name: str,
    repo: Path,
    *,
    wrap_width: int | None = None,
) -> tuple[list[str], list[str]]:
    """Build stage `name`'s tree, gather it, seed its copies and record it.

    Args:
        jacket_file: the run's `jacket.json`; its directory is the run dir.
        name: the stage to open, a row of the jacket's topology.
        repo: the checkout the run reviews.
        wrap_width: optional run wrap width recorded on first open and checked
            against the jacket on subsequent opens.

    Returns:
        `(the lines to print, [])`, or `([], every reason it did not open)`.

    Raises:
        UnreadableInput: `jacket_file` cannot be read as a jacket, or an
            earlier stage's closed proof cannot be read.
    """
    try:
        return _open(jacket_file, name, repo.resolve(), wrap_width=wrap_width), []
    except _Refused as refused:
        return [], refused.reasons


def _resolve_open_wrap_width(
    jacket: Jacket, wrap_width: int | None, *, reopening: bool
) -> int:
    """Validate and resolve the run's wrap width for stage open or reopen."""
    if wrap_width is not None:
        why = wrap_width_problem(wrap_width)
        if why:
            raise _Refused([why])
    if reopening or jacket.stages:
        if wrap_width is not None and wrap_width != jacket.wrap_width:
            raise _Refused(
                [f"jacket records wrap_width {jacket.wrap_width}, not {wrap_width}"]
            )
        return jacket.wrap_width
    return jacket.wrap_width if wrap_width is None else wrap_width


def _open(
    jacket_file: Path,
    name: str,
    repo: Path,
    *,
    wrap_width: int | None = None,
) -> list[str]:
    jacket, rows, stage = _rows(jacket_file, name)
    effective_width = _resolve_open_wrap_width(jacket, wrap_width, reopening=False)
    if name in jacket.stages:
        raise _Refused([f"stage {name!r} has already opened"])
    chain = _chain(rows, stage)
    copies = [
        copy
        for _, copy in _load_closed(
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
        return _gather_and_seed(
            jacket_file, jacket, stage, repo, repo, [], wrap_width=effective_width
        )
    root = (run_dir / f"root{name}").resolve()
    if root.exists() or root.is_symlink():
        raise _Refused(
            [f"{root} already exists -- a leftover root is removed, never reused"]
        )
    why = git_worktree_add(repo, root, jacket.ref)
    if why:
        raise _Refused([why])
    try:
        written = _build(root, run_dir, copies, repo, jacket, jacket_file)
        return _gather_and_seed(
            jacket_file,
            jacket,
            stage,
            repo,
            root.resolve(),
            written,
            wrap_width=effective_width,
        )
    except BaseException:
        # An unrecorded root would be a leftover the next `stage open` refuses.
        git_worktree_remove(repo, root)
        raise


def _load_closed(
    jacket_file: Path,
    jacket: Jacket,
    names: list[str],
    waiting_message: Callable[[list[str]], str],
) -> list[tuple[str, ChiefCopy]]:
    """Load each stage's closed post-fold `ChiefCopy` in `names` order."""
    closed = {one: _closed(jacket, one) for one in names}
    waiting = [one for one, entry in closed.items() if entry is None]
    if waiting:
        raise _Refused([waiting_message(waiting)])
    return [
        (one, _closed_copy(jacket_file, one, entry))
        for one, entry in closed.items()
        if entry is not None
    ]


def _closed_copy(jacket_file: Path, name: str, closed: Closed) -> ChiefCopy:
    """Stage `name`'s closed post-fold `ChiefCopy`, refused if bytes changed."""
    path = resolved_path(closed.chief, jacket_file)
    try:
        raw = path.read_bytes()
    except OSError as err:
        raise UnreadableInput(
            [f"stage {name!r}'s closed chief copy {path}: {err}"]
        ) from err
    if sha256_hex(raw) != closed.sha256:
        raise _Refused(
            [f"stage {name!r}'s closed chief copy {path} changed since it closed"]
        )
    copy, problems = decode_chief_copy(path, raw)
    if copy is None:
        raise UnreadableInput(problems)
    return copy


def _build(
    root: Path,
    run_dir: Path,
    copies: list[ChiefCopy],
    repo: Path,
    jacket: Jacket,
    jacket_file: Path,
) -> list[str]:
    """Set the manuscript, each chief copy, comparison views, and freeform drafts."""
    written: set[str] = set()
    views: list[proof_views.StageView] = []
    with _setting(root):
        _start(root, run_dir)
        known = _verify_checkout_unchanged(
            repo,
            run_dir,
            jacket,
            jacket_file=jacket_file,
            copies=copies,
        )
        for copy in copies:
            transcription = transcribe_chief(copy, root)
            docket = transcription.docket
            _verify_unseen(
                repo,
                run_dir,
                jacket,
                docket,
                known,
                jacket_file=jacket_file,
                copies=copies,
            )
            refusals, _ = _set(docket, root, run_dir)
            if refusals:
                raise _Refused(_refusal_lines(copy.stage, refusals))
            written.update(schedule.path for schedule in docket.schedules)
            views.append(_stage_view(transcription))
        proof_views.save_replay(root, repo, views)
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
    copies: Iterable[ChiefCopy] = (),
) -> tuple[dict[str, str], set[str]]:
    """Load `(page_shas, freeform)` from the run's original baseline.

    Reads `<run-dir>/original_binder.json` when present; otherwise falls back
    to the first topology stage's recorded binder, or to the first stage's
    closed `ChiefCopy` when a pre-built jacket carries no binder file.
    """
    original_path = run_dir / ORIGINAL_BINDER
    if original_path.exists():
        return _load_binder_baseline(original_path)
    rows, _ = read(jacket.topology)
    resolved_jacket = jacket_file if jacket_file is not None else run_dir / JACKET_FILE
    copy_list = tuple(copies)
    if rows and rows[0].name in jacket.stages:
        binder_path = resolved_path(jacket.stages[rows[0].name].binder, resolved_jacket)
        if binder_path.is_file() or not copy_list:
            return _load_binder_baseline(binder_path)
    if copy_list:
        first = copy_list[0]
        return {sheet.path: sheet.sha for sheet in first.sheets}, set()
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
    copies: Iterable[ChiefCopy] = (),
) -> set[str]:
    """Refuse when any run file in `repo` differs from the original baseline."""
    repo_resolved = repo.resolve()
    run_resolved = run_dir.resolve()
    exclude = run_exclusion(repo_resolved, run_resolved)
    page_shas, freeform = _load_original_baseline(
        run_resolved, jacket, jacket_file=jacket_file, copies=copies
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
    copies: Iterable[ChiefCopy] = (),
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
        copies=copies,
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
    original_root: Path,
    root: Path,
    written: list[str],
    *,
    wrap_width: int,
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
        copies = write_dealt(
            got.binder,
            stage,
            run_dir / COPIES,
            arrivals=arrivals,
            wrap_width=wrap_width,
        )
        entry = StageEntry(
            root=stored_path(root, jacket_file),
            binder=stored_path(binder_path, jacket_file),
            dispatched=tuple(stored_path(path, jacket_file) for path, _ in copies),
        )
        save_jacket(
            jacket_file,
            replace(
                jacket,
                wrap_width=wrap_width,
                stages={**jacket.stages, stage.name: entry},
            ),
        )
    except DEAL_REFUSALS as refused:
        raise _Refused([f"stage {stage.name!r}: {refused}"]) from refused
    except BUILD_ERRORS as err:
        raise _Refused([f"stage {stage.name!r}: {err}"]) from err
    places = sum(len(page["rows"]) for page in wire["pages"])
    return [
        f"stage {stage.name!r} opened: original root {original_root};"
        f" proof root {root}; binder {binder_path},"
        f" {places} places on {len(wire['pages'])} pages",
        *(line for _, line in copies),
    ]


def reopen_stage(
    jacket_file: Path,
    name: str,
    repo: Path,
    *,
    wrap_width: int | None = None,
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
        jacket, _rows_list, _stage = _rows(jacket_file, name)
        effective_width = _resolve_open_wrap_width(jacket, wrap_width, reopening=True)
        _discard(jacket_file, name, repo.resolve())
        return (
            _open(
                jacket_file,
                name,
                repo.resolve(),
                wrap_width=effective_width,
            ),
            [],
        )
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


def _stage_view(
    transcription: ChiefTranscription, only: tuple[str, ...] | None = None
) -> proof_views.StageView:
    """Build a `StageView` from one transcribed `ChiefCopy`."""
    docket = transcription.docket
    return proof_views.StageView(
        places=tuple(transcription.places.values()),
        only=only,
        paths={flatten(s.path): s.path for s in docket.schedules},
        readings={s.path: s.reading for s in docket.schedules},
    )


def _original_repo_for_close(run_dir: Path, repo: Path | None) -> Path | None:
    """Checkout root for cumulative comparison views written by `stage close`."""
    if repo is not None:
        if not repo.is_dir():
            raise _Refused([f"checkout {repo} does not exist or is not a directory"])
        return repo.resolve()
    binder_path = run_dir / ORIGINAL_BINDER
    if not binder_path.is_file():
        return None
    binder, problems = load_binder(binder_path)
    if binder is None:
        raise UnreadableInput(problems)
    raw_root = binder.read_from.get("root")
    if not isinstance(raw_root, str) or not raw_root:
        raise _Refused([f"{binder_path} records no checkout root"])
    candidate = Path(raw_root)
    if not candidate.is_dir():
        raise _Refused(
            [
                f"checkout {candidate} from {binder_path} does not exist"
                " or is not a directory"
            ]
        )
    return candidate.resolve()


def _filtered_view(
    view: proof_views.StageView, drafted_paths: set[str]
) -> proof_views.StageView:
    """Restrict `view` to pages drafted in the closing stage's set proof."""
    paths = {flat: rel for flat, rel in view.paths.items() if rel in drafted_paths}
    flats = set(paths)
    return proof_views.StageView(
        places=tuple(p for p in view.places if cue_of(p.address).path in flats),
        only=view.only,
        paths=paths,
        readings={
            rel: ctx for rel, ctx in view.readings.items() if rel in drafted_paths
        },
    )


def _views_through_stage(
    jacket_file: Path,
    jacket: Jacket,
    rows: list[Stage],
    stage: Stage,
    transcription: ChiefTranscription,
) -> list[proof_views.StageView]:
    """Transcribe earlier closed stages and append `transcription`'s view."""
    prior_views: list[proof_views.StageView] = []
    for prev in _chain(rows, stage):
        prev_entry = jacket.stages.get(prev.name)
        if prev_entry is None or prev_entry.closed is None:
            raise _Refused(
                [
                    f"stage {stage.name!r} reads after {prev.name!r},"
                    " which has not closed"
                ]
            )
        prev_root = resolved_path(prev_entry.root, jacket_file)
        if not prev_root.is_dir():
            raise _Refused([f"stage {prev.name!r}'s root {prev_root} does not exist"])
        prev_copy = _closed_copy(jacket_file, prev.name, prev_entry.closed)
        try:
            prev_tx = transcribe_chief(prev_copy, prev_root)
        except CannotAdmit as unread:
            raise UnreadableInput(list(unread.reasons)) from unread
        except CannotTranscribe as refused:
            raise _Refused(list(refused.reasons)) from refused
        prior_views.append(_stage_view(prev_tx))
    return [*prior_views, _stage_view(transcription)]


def close_stage(
    jacket_file: Path, name: str, chief_path: Path, repo: Path | None = None
) -> list[str]:
    """Record `chief_path` as stage `name`'s closed chief edit copy and set proof.

    Returns:
        `[]` once the jacket records it and `<run-dir>/proof_<name>/` is built,
        or every reason it does not.

    Raises:
        UnreadableInput: `jacket_file` cannot be read as a jacket, or
            `chief_path` as an edit copy.
    """
    try:
        _close(jacket_file, name, chief_path, repo=repo)
    except _Refused as refused:
        return refused.reasons
    return []


def _close(
    jacket_file: Path, name: str, chief_path: Path, *, repo: Path | None = None
) -> None:
    jacket, rows, stage = _rows(jacket_file, name)
    entry = jacket.stages.get(name)
    if entry is None:
        raise _Refused([f"stage {name!r} has not opened"])
    if entry.closed is not None:
        raise _Refused([f"stage {name!r} has already closed"])
    try:
        raw = chief_path.read_bytes()
    except exceptions.READ_ERRORS as err:
        raise UnreadableInput([f"cannot read {chief_path}: {err}"]) from err
    chief_copy, problems = decode_chief_copy(chief_path, raw)
    if chief_copy is None:
        raise UnreadableInput(problems)
    if chief_copy.stage != name:
        raise _Refused(
            [
                f"{chief_path} is stage {chief_copy.stage!r}'s chief copy,"
                f" not stage {name!r}'s"
            ]
        )
    if chief_copy.dispatched != entry.dispatched:
        missing = [one for one in entry.dispatched if one not in chief_copy.dispatched]
        raise _Refused(
            [
                f"{chief_path} folded {len(chief_copy.dispatched)} of the"
                f" {len(entry.dispatched)} copies stage {name!r} dispatched"
                + (f"; not returned: {', '.join(missing)}" if missing else "")
            ]
        )
    if chief_copy.wrap_width != jacket.wrap_width:
        raise _Refused(
            [
                f"{chief_path} has wrap_width {chief_copy.wrap_width}, expected"
                f" jacket wrap_width {jacket.wrap_width}"
            ]
        )
    stage_root = resolved_path(entry.root, jacket_file)
    original_repo = _original_repo_for_close(jacket_file.parent.resolve(), repo)
    try:
        transcription = transcribe_chief(chief_copy, stage_root)
    except CannotAdmit as unread:
        raise UnreadableInput(list(unread.reasons)) from unread
    except CannotTranscribe as refused:
        raise _Refused(list(refused.reasons)) from refused

    proof_stage_dir = jacket_file.parent.resolve() / f"proof_{name}"
    views: list[proof_views.StageView] | None = None
    if transcription.docket.schedules and original_repo is not None:
        drafted_paths = {s.path for s in transcription.docket.schedules}
        views = [
            _filtered_view(view, drafted_paths)
            for view in _views_through_stage(
                jacket_file, jacket, rows, stage, transcription
            )
        ]
    remove_tree(proof_stage_dir, ignore_errors=True)
    scratch_parent: Path | None = None
    try:
        if transcription.docket.schedules:
            if proof_stage_dir.resolve().is_relative_to(stage_root.resolve()):
                scratch_parent = Path(tempfile.mkdtemp(prefix="proof-stage-"))
                target_dir = scratch_parent / proof_stage_dir.name
            else:
                target_dir = proof_stage_dir
            pulled = revise.pull(transcription.docket, stage_root, target_dir)
            if pulled.refusals:
                raise _Refused(_refusal_lines(name, pulled.refusals))
            imprimatur.save(target_dir, pulled.documented)
            replay_repo = original_repo if original_repo is not None else stage_root
            replay_views = (
                views
                if original_repo is not None and views is not None
                else [_stage_view(transcription)]
            )
            proof_views.save_replay(target_dir, replay_repo, replay_views)
            if target_dir != proof_stage_dir:
                shutil.copytree(target_dir, proof_stage_dir)
        else:
            proof_stage_dir.mkdir(parents=True, exist_ok=True)
            imprimatur.save(proof_stage_dir, {})
        closed = Closed(stored_path(chief_path, jacket_file), sha256_hex(raw))
        save_jacket(
            jacket_file,
            replace(
                jacket, stages={**jacket.stages, name: replace(entry, closed=closed)}
            ),
        )
    except revise.AddressesMoved as moved:
        remove_tree(proof_stage_dir, ignore_errors=True)
        raise _Refused([f"the address space moved -- {moved}"]) from moved
    except BUILD_ERRORS as err:
        remove_tree(proof_stage_dir, ignore_errors=True)
        raise _Refused([f"stage {name!r}: {err}"]) from err
    except BaseException:
        remove_tree(proof_stage_dir, ignore_errors=True)
        raise
    finally:
        if scratch_parent is not None:
            remove_tree(scratch_parent, ignore_errors=True)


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


def closed_copies(
    jacket_file: Path,
) -> tuple[list[tuple[str, ChiefCopy]], list[str]]:
    """Every stage's closed `ChiefCopy`, in topology order, once all closed.

    Returns:
        `([(stage, copy), ...], [])`, or `([], every reason they are not all
        closed, or that a closed copy changed since its stage closed)`.

    Raises:
        UnreadableInput: `jacket_file` cannot be read as a jacket, or a closed
            `ChiefCopy` cannot be read.
    """
    jacket, problems = load_jacket(jacket_file)
    if jacket is None:
        raise UnreadableInput(problems)
    try:
        return _all_closed(jacket_file, jacket), []
    except _Refused as refused:
        return [], refused.reasons


def _all_closed(jacket_file: Path, jacket: Jacket) -> list[tuple[str, ChiefCopy]]:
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
    copies = _all_closed(jacket_file, jacket)
    accepted = _accepted(only, [name for name, _ in copies])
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
                copies=[copy for _, copy in copies],
            )
        written, views = _replayed(
            tree, run_dir, jacket, jacket_file, copies, accepted, repo, known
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


def _check_declined_shas(
    name: str,
    copy: ChiefCopy,
    tree: Path,
    declined: dict[str, list[str]],
    only: tuple[str, ...],
) -> None:
    """Report a sha refusal naming declined earlier places before transcription."""
    wanted = set(only)
    touched: set[str] = set()
    for sheet in copy.sheets:
        for place in sheet.places:
            if place.address in wanted:
                touched.add(cue_of(place.address).path)
    for move in copy.moves:
        if move.origin in wanted:
            touched.add(cue_of(move.origin).path)
        if move.destination in wanted:
            touched.add(cue_of(move.destination).path)
    for sheet in copy.sheets:
        flat = flatten(sheet.path)
        names = declined.get(flat)
        if not names or flat not in touched:
            continue
        held = source_of(tree / sheet.path)
        if not isinstance(held, ReadFailure) and held.sha != sheet.sha:
            raise _Refused(
                [
                    f"stage {name!r}: REFUSED at verify: {sheet.path} --"
                    f" the file has changed since it was read -- read at"
                    f" {sheet.sha}, reads now as {held.sha}; stage {name!r}"
                    f" read {sheet.path} with {', '.join(names)} set, and"
                    f" the author did not accept"
                    f" {'it' if len(names) == 1 else 'them'} -- accept"
                    f" {'it' if len(names) == 1 else 'them'} too, or decline"
                    f" stage {name!r}'s places on {sheet.path}"
                ]
            )


def _declined_addresses(copy: ChiefCopy, only: tuple[str, ...]) -> list[str]:
    """Changed addresses on `copy` omitted by `only`, in sheet/place order."""
    accepted = set(only)
    changed = dict.fromkeys(
        place.address
        for sheet in copy.sheets
        for place in sheet.places
        if place.outcome in (PlaceOutcome.SET, PlaceOutcome.DELETED)
    )
    return [address for address in changed if address not in accepted]


def _replayed(
    tree: Path,
    run_dir: Path,
    jacket: Jacket,
    jacket_file: Path,
    copies: list[tuple[str, ChiefCopy]],
    accepted: dict[str, tuple[str, ...]] | None,
    repo: Path,
    known: set[str],
) -> tuple[dict[str, set[str]], list[proof_views.StageView]]:
    """Set the manuscript and each stage's accepted places over `tree`."""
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
        for name, copy in copies:
            only = None if accepted is None else accepted[name]
            if only is not None:
                _check_declined_shas(name, copy, tree, declined, only)
            try:
                transcription = transcribe_chief(copy, tree, only=only)
            except CannotAdmit as unread:
                raise UnreadableInput(list(unread.reasons)) from unread
            except CannotApprove as refused:
                raise _Refused(
                    [
                        f"stage {name!r}: the approval names a place this chief copy"
                        " cannot set",
                        *refused.reasons,
                    ]
                ) from refused
            docket = transcription.docket
            _verify_unseen(
                repo,
                run_dir,
                jacket,
                docket,
                known,
                jacket_file=jacket_file,
                copies=[one for _, one in copies],
            )
            refusals, documented = _set(docket, tree, run_dir)
            if refusals:
                raise _Refused(
                    _refusal_lines(name, refusals, partial(unaccepted, name))
                )
            for schedule in docket.schedules:
                cues = written.setdefault(schedule.path, set())
                cues.update(documented.get(schedule.path, ()))
            views.append(_stage_view(transcription, only=only))
            if only is not None:
                for address in _declined_addresses(copy, only):
                    declined.setdefault(cue_of(address).path, []).append(
                        f"{name}:{address}"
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
        downstream_readers: whether a later non-compaction multi-role stage
            reads this stage's settled tree.
    """

    row: Stage
    root: Path
    binder: Path
    dispatched: tuple[Dispatched, ...]
    downstream_readers: bool = False
    wrap_width: int = DEFAULT_WRAP_WIDTH
    prior_settled: tuple[tuple[str, str, str], ...] = ()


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
        jacket, rows, row = _rows(jacket_file, name)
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
    idx = next(i for i, r in enumerate(rows) if r.name == name)
    non_matter_addressed = set(ADDRESSED) - {Series.COVERS.value.letter}
    current_series = set(row.series) if row.series else non_matter_addressed
    covered_downstream: set[str] = set()
    for later in rows[idx + 1 :]:
        if not later.cap and len({d.role for d in later.dispatches}) >= 2:
            covered_downstream.update(
                later.series if later.series else non_matter_addressed
            )
    downstream_readers = current_series <= covered_downstream
    prior_map: dict[str, tuple[str, str]] = {}
    chain = _chain(rows, row)
    if chain:
        try:
            ancestors = _load_closed(
                jacket_file,
                jacket,
                [one.name for one in chain],
                lambda waiting: (
                    f"stage {name!r} reads after {', '.join(waiting)}, which has not"
                    " closed -- close each earlier stage first"
                ),
            )
        except _Refused as refused:
            return None, refused.reasons
        for ancestor_name, ancestor_chief in ancestors:
            for sheet in ancestor_chief.sheets:
                for place in sheet.places:
                    if place.outcome in (PlaceOutcome.SET, PlaceOutcome.DELETED):
                        prior_map[place.address] = (ancestor_name, place.reason)
    prior_settled = tuple(
        (address, st, rsn) for address, (st, rsn) in sorted(prior_map.items())
    )
    return (
        OpenStage(
            row,
            resolved_path(entry.root, jacket_file),
            resolved_path(entry.binder, jacket_file),
            tuple(dispatched),
            downstream_readers=downstream_readers,
            wrap_width=jacket.wrap_width,
            prior_settled=prior_settled,
        ),
        [],
    )
