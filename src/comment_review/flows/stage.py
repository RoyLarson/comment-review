"""A run's stages, as its jacket records them: opened, reopened, closed and read.

    open_stage(jacket_file, name, repo) -> (lines, problems)
    reopen_stage(jacket_file, name, repo) -> (lines, problems)
    close_stage(jacket_file, name, chief_path, repo) -> problems
    cleanup_worktrees(jacket_file, repo) -> (lines, problems)
    refresh_stage_proof(proof_out, proof, jacket_path) -> problems
    stage_of(jacket_file, name) -> (OpenStage | None, problems)
    replay_chain(tree, run_dir, jacket, jacket_file, repo, copies, accepted)
    replay(jacket_file, repo, out, only) -> (lines, problems)
    closed_copies(jacket_file) -> (copies, problems)

A stage opens once every stage its `reads` chain names has closed. The first
open copies the manuscript and writes `<run-dir>/original_binder.json` as the
run's baseline of the checkout. A stage reading `"original"` is gathered from
the checkout. Any other stage is gathered from `<run-dir>/root<name>`, built
through `replay_chain`, with stage views written to `<run-dir>/views<name>/`
so the worktree holds no view sidecars, and invariant manuscript-root `Page.sha`
values propagated from `original_binder.json` onto the stage binder.

`stage close` replays the chain through the closing stage in a temporary
worktree, publishes the cumulative bundle `<run-dir>/proof_<stage>/`
(`pages/`, `views/`, `imprimatur.json`) via `flows.set_proof`, records the
closed chief copy in the jacket, and removes `root<stage>` for non-first
stages. `stage cleanup` removes any remaining `root*` worktrees for the run.

`stage reopen` works on open or closed stages: it verifies the checkout against
the baseline, removes the target stage and every downstream stage in reverse
topology order (roots, views, proof bundles, binders, copies, freeform stage
outputs, round files, and final proof/accepted/scratch directories), clears
their jacket entries, and opens the target stage again.

`replay` replays every closed chief copy over the manuscript, checks per-cue
`ChiefPlace.base` equality against the live tree under `--only`, and publishes
`<out>/{pages,views,imprimatur.json}` via `flows.set_proof`.
"""

import json
import shutil
import tempfile
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import NamedTuple

from comment_review import constants, exceptions
from comment_review.desk.collator import CueLookup
from comment_review.desk.proof.chief_copy import ChiefCopy, PlaceOutcome
from comment_review.desk.proof.freeform import FreeformDecisions
from comment_review.desk.proof.master_proof import MasterProof
from comment_review.desk.stages import Stage
from comment_review.desk.topology import REVISE, read
from comment_review.differences import DEFAULT_WRAP_WIDTH, wrap_width_problem
from comment_review.docket.docket import Docket
from comment_review.flows import proof_views, revise, set_proof
from comment_review.flows.chief_copy import preview_chief_copy
from comment_review.flows.distribute import IncompatibleBinder
from comment_review.flows.fan_out import (
    OverlappingShards,
    UncoveredPage,
    received_binder_of,
    write_dealt,
)
from comment_review.flows.freeform import (
    _cue_lookup_for,
    decode_freeform_decisions,
    load_freeform_report,
    validate_stage_freeform_decisions,
    validate_stage_freeform_report,
)
from comment_review.flows.gather import (
    admitted_files_in_scope,
    gather,
    not_gathered,
)
from comment_review.flows.jacket import (
    FREEFORM_DIR,
    FREEFORM_DRAFTS,
    JACKET_FILE,
    MANUSCRIPT,
    MANUSCRIPT_DELETED,
    Closed,
    Jacket,
    StageEntry,
    exclude_paths,
    load_jacket,
    manuscript_deleted,
    manuscript_root_from,
    resolved_path,
    run_exclusion,
    save_jacket,
    snapshot_manuscript,
    stored_path,
)
from comment_review.flows.page_for import page_of
from comment_review.flows.proof_io import (
    decode_chief_copy,
    load_binder,
    repo_root_of,
)
from comment_review.flows.proof_setter import Refusal
from comment_review.flows.read_diagnostics import format_failure
from comment_review.flows.source import Cache, source_of
from comment_review.flows.transcribe import (
    CannotAdmit,
    CannotApprove,
    CannotTranscribe,
    ChiefTranscription,
    transcribe_chief,
)
from comment_review.machine.repo import (
    git_worktree_add,
    git_worktree_remove,
    remove_tree,
    sha256_hex,
    walk_files,
    write_raw,
)
from comment_review.reading.addresser import cue_of, flatten
from comment_review.reading.context import ReadingContext
from comment_review.reading.diagnostics import ReadFailure
from comment_review.reading.language import INSTALLED_REGISTRY
from comment_review.reading.series import ADDRESSED, Series

#: Where the run's baseline binder sits, under the run dir.
ORIGINAL_BINDER = "original_binder.json"

#: Where per-stage freeform draft snapshots sit, under the run dir.
FREEFORM_SNAPSHOTS = (FREEFORM_DIR, "snapshots")

#: Where a stage's copies are written, under the run dir.
COPIES = "copies"


def freeform_decided_path(run_dir: Path, stage_name: str) -> Path:
    """Default path for stage `stage_name`'s `decided_<stage>.json` file."""
    return run_dir / FREEFORM_DIR / f"decided_{stage_name}.json"


def freeform_snapshot_dir(run_dir: Path, stage_name: str) -> Path:
    """Directory holding stage `stage_name`'s sealed freeform draft snapshot."""
    return run_dir.joinpath(*FREEFORM_SNAPSHOTS, stage_name)


# Bound to names for Python 3.11 syntax stability.
DEAL_REFUSALS = (OverlappingShards, UncoveredPage, IncompatibleBinder)
BUILD_ERRORS = (OSError, exceptions.Refused)


class _Refused(Exception):
    """What a stage or the run refuses, with every reason."""

    def __init__(self, reasons: list[str]) -> None:
        super().__init__("; ".join(reasons))
        self.reasons = reasons


class UnreadableInput(Exception):
    """The jacket or a closed proof cannot be read as one, with every reason."""

    def __init__(self, reasons: list[str]) -> None:
        """Hold every reason and say them in the message too."""
        super().__init__("; ".join(reasons))
        self.reasons = reasons


class ChainResult(NamedTuple):
    """Accumulated documented cues, views, and new out-of-scope paths."""

    written: dict[str, set[str]]
    views: list[proof_views.StageView]
    known: set[str] = set()
    newly_seen: tuple[str, ...] = ()


def _rows(jacket_file: Path, name: str) -> tuple[Jacket, list[Stage], Stage]:
    """The jacket, its topology rows and the row named `name`."""
    jacket, problems = load_jacket(jacket_file)
    if jacket is None:
        raise UnreadableInput(problems)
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
    """Build stage `name`'s tree, gather it, seed its copies and record it."""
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
    loaded = _load_closed_records(
        jacket_file,
        jacket,
        [one.name for one in chain],
        lambda waiting: (
            f"stage {name!r} reads after {', '.join(waiting)}, which has not"
            " closed -- close each earlier stage first"
        ),
    )
    prior_copies = loaded.copies
    prev_snapshot = loaded.last_snapshot
    run_dir = jacket_file.parent.resolve()
    if not (run_dir / MANUSCRIPT).exists():
        _, problems = snapshot_manuscript(repo, jacket.scope, run_dir, jacket.ref)
        if problems:
            raise _Refused(problems)
    if not chain:
        if (run_dir / ORIGINAL_BINDER).exists() or bool(jacket.stages):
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
    views_dir = run_dir / f"views{name}"
    try:
        result = replay_chain(
            root,
            run_dir,
            jacket,
            jacket_file,
            repo,
            prior_copies,
            freeform_snapshot=prev_snapshot,
        )
        with _setting(views_dir):
            set_proof.publish_views(views_dir, repo, result.views)
        with _guard_original_binder(run_dir):
            with _setting(root):
                _persist_unseen(repo, run_dir, result.known, result.newly_seen)
            return _gather_and_seed(
                jacket_file,
                jacket,
                stage,
                repo,
                root.resolve(),
                sorted(result.written),
                wrap_width=effective_width,
            )
    except BaseException:
        remove_tree(views_dir, ignore_errors=True)
        git_worktree_remove(repo, root)
        raise


class _LoadedClosed(NamedTuple):
    """Verified closed records loaded in one pass over a stage sequence."""

    copies: list[tuple[str, ChiefCopy]]
    decisions: list[FreeformDecisions]
    last_snapshot: dict[str, bytes]


def _read_sealed_bytes(name: str, label: str, path: Path, expected_sha: str) -> bytes:
    """Read `path` and verify its hex sha256 against `expected_sha`."""
    try:
        raw = path.read_bytes()
    except OSError as err:
        raise UnreadableInput([f"stage {name!r}'s {label} {path}: {err}"]) from err
    if sha256_hex(raw) != expected_sha:
        raise _Refused([f"stage {name!r}'s {label} {path} changed since it closed"])
    return raw


def _load_closed_freeform_decisions(
    jacket_file: Path, name: str, closed: Closed
) -> FreeformDecisions | None:
    """Load and verify stage `name`'s sealed `FreeformDecisions`, if present."""
    if closed.freeform_decided is None or closed.freeform_decided_sha256 is None:
        return None
    path = resolved_path(closed.freeform_decided, jacket_file)
    raw = _read_sealed_bytes(
        name, "closed freeform decisions", path, closed.freeform_decided_sha256
    )
    decisions, broken, unreadable = decode_freeform_decisions(path, raw)
    if unreadable:
        raise UnreadableInput(unreadable)
    if broken or decisions is None:
        raise _Refused(broken)
    if decisions.stage != name:
        raise _Refused(
            [
                f"stage {name!r}'s closed freeform decisions {path} records stage"
                f" {decisions.stage!r}"
            ]
        )
    return decisions


def _load_freeform_snapshot(
    run_dir: Path, name: str, closed: Closed
) -> dict[str, bytes]:
    """Load and verify every file sealed in stage `name`'s `freeform_snapshot`."""
    if not closed.freeform_snapshot:
        return {}
    snap_dir = freeform_snapshot_dir(run_dir, name).resolve()
    loaded: dict[str, bytes] = {}
    for rel, digest in sorted(closed.freeform_snapshot.items()):
        path = (snap_dir / rel).resolve()
        if not path.is_relative_to(snap_dir):
            raise _Refused(
                [f"stage {name!r}'s freeform snapshot path {rel!r} escapes {snap_dir}"]
            )
        loaded[rel] = _read_sealed_bytes(name, "freeform snapshot", path, digest)
    return loaded


def _prev_freeform_snapshot(
    run_dir: Path, jacket: Jacket, chain: list[Stage]
) -> dict[str, bytes]:
    """Verified freeform snapshot bytes from the immediate predecessor stage."""
    if not chain:
        return {}
    prev_name = chain[-1].name
    prev_closed = _closed(jacket, prev_name)
    if prev_closed is None:
        return {}
    return _load_freeform_snapshot(run_dir, prev_name, prev_closed)


def _load_closed_records(
    jacket_file: Path,
    jacket: Jacket,
    names: list[str],
    waiting_message: Callable[[list[str]], str],
) -> _LoadedClosed:
    """Load closed `ChiefCopy`s, `FreeformDecisions`, and last snapshot in one pass."""
    run_dir = jacket_file.parent.resolve()
    closed = {one: _closed(jacket, one) for one in names}
    waiting = [one for one, entry in closed.items() if entry is None]
    if waiting:
        raise _Refused([waiting_message(waiting)])
    copies: list[tuple[str, ChiefCopy]] = []
    decisions_out: list[FreeformDecisions] = []
    last_snapshot: dict[str, bytes] = {}
    for one, entry in closed.items():
        if entry is None:
            continue
        copy = _closed_copy(jacket_file, one, entry)
        decisions = _load_closed_freeform_decisions(jacket_file, one, entry)
        if decisions is not None:
            decisions_out.append(decisions)
        last_snapshot = _load_freeform_snapshot(run_dir, one, entry)
        copies.append((one, copy))
    return _LoadedClosed(copies, decisions_out, last_snapshot)


def _load_closed(
    jacket_file: Path,
    jacket: Jacket,
    names: list[str],
    waiting_message: Callable[[list[str]], str],
) -> list[tuple[str, ChiefCopy]]:
    """Load each stage's closed post-fold `ChiefCopy` and verify freeform seals."""
    return _load_closed_records(jacket_file, jacket, names, waiting_message).copies


def _closed_copy(jacket_file: Path, name: str, closed: Closed) -> ChiefCopy:
    """Stage `name`'s closed post-fold `ChiefCopy`, refused if bytes changed."""
    path = resolved_path(closed.chief, jacket_file)
    raw = _read_sealed_bytes(name, "closed chief copy", path, closed.sha256)
    copy, problems = decode_chief_copy(path, raw)
    if copy is None:
        raise UnreadableInput(problems)
    return copy


@contextmanager
def _setting(root: Path) -> Iterator[None]:
    """Route `CannotAdmit` to `UnreadableInput` and other build errors to `_Refused`."""
    try:
        yield
    except CannotAdmit as unread:
        raise UnreadableInput(list(unread.reasons)) from unread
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
    admitted_files: dict[str, Path] | None = None,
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
        freeform: set[str] = set()
        if admitted_files is not None:
            freeform = {
                rel
                for rel, path in admitted_files.items()
                if INSTALLED_REGISTRY.is_freeform(path)
            }
        return {sheet.path: sheet.sha for sheet in first.sheets}, freeform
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
    """Refuse when any admitted file in `repo` differs from the original baseline."""
    repo_resolved = repo.resolve()
    run_resolved = run_dir.resolve()
    exclude = run_exclusion(repo_resolved, run_resolved)
    admitted_files = admitted_files_in_scope(
        repo_resolved, jacket.scope, exclude=exclude
    )
    page_shas, freeform = _load_original_baseline(
        run_resolved,
        jacket,
        jacket_file=jacket_file,
        copies=copies,
        admitted_files=admitted_files,
    )
    known = set(page_shas) | freeform
    scoped = set(admitted_files)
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
    docket: Docket,
    known: set[str],
) -> list[str]:
    """Verify out-of-scope pages `docket` schedules and record them in `known`."""
    repo_resolved = repo.resolve()
    run_resolved = run_dir.resolve()
    exclude = run_exclusion(repo_resolved, run_resolved)
    new_schedules = [
        schedule
        for schedule in docket.schedules
        if schedule.path not in known
        and not constants.can_escape(schedule.path)
        and schedule.path in exclude_paths((schedule.path,), repo_resolved, exclude)
    ]
    if not new_schedules:
        return []
    problems: list[str] = []
    for schedule in new_schedules:
        problem = _page_drift_problem(repo_resolved, schedule.path, schedule.sha)
        if problem is not None:
            problems.append(problem)
    if problems:
        raise _Refused(problems)
    new_paths = [schedule.path for schedule in new_schedules]
    known.update(new_paths)
    return new_paths


def _persist_unseen(
    repo: Path,
    run_dir: Path,
    known: set[str],
    newly_seen: tuple[str, ...],
) -> None:
    """Write updated `original_binder.json` once newly verified arrivals commit."""
    if not newly_seen:
        return
    repo_resolved = repo.resolve()
    run_resolved = run_dir.resolve()
    targets = [repo_resolved / rel for rel in sorted(known)]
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


def _refusal_lines(stage: str, refusals: list[Refusal]) -> list[str]:
    """One line per refusal setting stage `stage`'s proof."""
    return [
        f"stage {stage!r}: REFUSED at {one.step}: {one.path or '<the set>'}"
        f" -- {one.why}"
        for one in refusals
    ]


def _overlay_bytes(files: Mapping[str, bytes], root: Path) -> None:
    """Write every verified `(rel, bytes)` entry onto `root`."""
    root_resolved = root.resolve()
    for rel, raw in sorted(files.items()):
        target = (root_resolved / rel).resolve()
        if not target.is_relative_to(root_resolved):
            raise _Refused([f"freeform snapshot path {rel!r} escapes {root}"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)


def _overlay(source: Path, root: Path) -> None:
    """Copy every file under `source` to the same relative path under `root`."""
    if not source.is_dir():
        return
    for path in walk_files(source):
        target = root / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)


def _unscoped_written(
    root: Path, written: list[str], scope: tuple[str, ...]
) -> list[str]:
    """Return paths in `written` not matched by or contained under `scope`."""
    if not written:
        return []
    root_resolved = root.resolve()
    scoped_entries = [
        (scoped, scoped.is_dir())
        for raw in scope
        if not constants.can_escape(raw)
        for scoped in ((root_resolved / raw).resolve(),)
        if scoped.is_relative_to(root_resolved)
    ]
    unscoped: list[str] = []
    for rel in written:
        if constants.can_escape(rel):
            unscoped.append(rel)
            continue
        target = (root_resolved / rel).resolve()
        if not target.is_relative_to(root_resolved):
            unscoped.append(rel)
            continue
        if any(
            target == scoped or (is_dir and target.is_relative_to(scoped))
            for scoped, is_dir in scoped_entries
        ):
            continue
        unscoped.append(rel)
    return unscoped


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
    """Gather `root`, propagate manuscript-root shas, seed copies, record stage."""
    unscoped = _unscoped_written(root, written, jacket.scope)
    targets = [root / rel for rel in (*jacket.scope, *unscoped)]
    arrivals = frozenset(unscoped)
    got = gather(root, targets, stage=stage.name)
    if got.unreadable:
        raise _Refused([not_gathered(len(targets), got.unreadable)])
    run_dir = jacket_file.parent
    binder_path = run_dir / f"binder{stage.name}.json"
    original_path = run_dir / ORIGINAL_BINDER
    binder = got.binder
    if stage.reads.startswith(REVISE) and original_path.exists():
        original_shas, _ = _load_binder_baseline(original_path)
        binder = replace(
            binder,
            pages=tuple(
                replace(page, sha=original_shas[page.path])
                if page.path in original_shas
                else page
                for page in binder.pages
            ),
        )
    wire = binder.serialize()
    try:
        raw_binder = json.dumps(wire, indent=1, default=str)
        write_raw(binder_path, raw_binder)
        if not stage.reads.startswith(REVISE) and not original_path.exists():
            write_raw(original_path, raw_binder)
        copies = write_dealt(
            binder,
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
        f"stage {stage.name!r} opened: manuscript root {original_root};"
        f" proof root {root}; binder {binder_path},"
        f" {places} places on {len(wire['pages'])} pages",
        *(line for _, line in copies),
    ]


def _check_accepted_bases(
    name: str,
    copy: ChiefCopy,
    tree: Path,
    only: tuple[str, ...],
    declined_places: dict[str, list[str]],
    declined_pages: dict[str, list[str]],
) -> None:
    """Refuse accepted places whose `ChiefPlace.base` disagrees with live `tree`."""
    if not only:
        return
    wanted = set(only)
    tree_resolved = tree.resolve()
    problems: list[str] = []
    for sheet in copy.sheets:
        selected = [place for place in sheet.places if place.address in wanted]
        if not selected:
            continue
        if sheet.reading is None:
            raise CannotAdmit(
                (f"chief copy: {sheet.path}: reading context is missing; regather",)
            )
        if not sheet.sha.strip():
            raise CannotAdmit(
                (f"chief copy: {sheet.path}: original sha is missing; regather",)
            )
        if constants.can_escape(sheet.path):
            raise CannotAdmit(
                (f"chief copy: {sheet.path}: path escapes the repository; regather",)
            )
        sheet_target = (tree_resolved / sheet.path).resolve()
        if not sheet_target.is_relative_to(tree_resolved):
            raise CannotAdmit(
                (
                    f"chief copy: {sheet.path}: resolves outside the repository;"
                    " regather",
                )
            )
        page = page_of(sheet_target, rel=sheet.path, reading_context=sheet.reading)
        if isinstance(page, ReadFailure):
            problems.append(
                f"stage {name!r}: REFUSED at read: {sheet.path} --"
                f" {format_failure(page, path=sheet.path)}"
            )
            continue
        live = {cue_of(p.address).cue: p.raw_text for p in page.paragraphs if p.address}
        for place in selected:
            addr = cue_of(place.address)
            actual = live.get(addr.cue, "")
            if actual == place.base:
                continue
            deps = declined_places.get(place.address) or declined_pages.get(addr.path)
            suffix = ""
            if deps:
                noun = "it" if len(deps) == 1 else "them"
                suffix = (
                    f"; depends on omitted {', '.join(deps)} -- accept {noun}"
                    f" too, or decline {name}:{place.address}"
                )
            problems.append(
                f"stage {name!r}: REFUSED at verify: {place.address} --"
                f" expected base {place.base!r}, live text is {actual!r}{suffix}"
            )
    if problems:
        raise _Refused(problems)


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


def replay_chain(
    tree: Path,
    run_dir: Path,
    jacket: Jacket,
    jacket_file: Path,
    repo: Path,
    copies: list[tuple[str, ChiefCopy]],
    *,
    accepted: dict[str, tuple[str, ...]] | None = None,
    freeform_snapshot: Mapping[str, bytes] | None = None,
) -> ChainResult:
    """Replay `copies` over the manuscript in `tree`, accumulating cues and views."""
    written: dict[str, set[str]] = {}
    views: list[proof_views.StageView] = []
    declined_places: dict[str, list[str]] = {}
    declined_pages: dict[str, list[str]] = {}
    newly_seen: list[str] = []
    plain_copies = [copy for _, copy in copies]
    with _setting(tree):
        _start(tree, run_dir)
        if freeform_snapshot:
            _overlay_bytes(freeform_snapshot, tree)
        known = _verify_checkout_unchanged(
            repo,
            run_dir,
            jacket,
            jacket_file=jacket_file,
            copies=plain_copies,
        )
        for name, copy in copies:
            only = None if accepted is None else accepted[name]
            if only is not None:
                _check_accepted_bases(
                    name, copy, tree, only, declined_places, declined_pages
                )
            try:
                transcription = transcribe_chief(copy, tree, only=only)
            except CannotApprove as refused:
                raise _Refused(
                    [
                        f"stage {name!r}: the approval names a place this chief copy"
                        " cannot set",
                        *refused.reasons,
                    ]
                ) from refused
            docket = transcription.docket
            newly_seen.extend(_verify_unseen(repo, run_dir, docket, known))
            refusals, documented = set_proof.apply_docket(
                docket, tree, run_dir, manuscript_root=repo
            )
            if refusals:
                raise _Refused(_refusal_lines(name, refusals))
            for schedule in docket.schedules:
                cues = written.setdefault(schedule.path, set())
                cues.update(documented.get(schedule.path, ()))
            views.append(_stage_view(transcription, only=only))
            if only is not None:
                for address in _declined_addresses(copy, only):
                    declined_places.setdefault(address, []).append(f"{name}:{address}")
                    declined_pages.setdefault(cue_of(address).path, []).append(
                        f"{name}:{address}"
                    )
    return ChainResult(
        dict(sorted(written.items())),
        views,
        known=known,
        newly_seen=tuple(newly_seen),
    )


def _remove_path(path: Path, left: list[str]) -> None:
    """Remove a file, symlink, or directory tree, appending failures to `left`."""
    if not path.exists() and not path.is_symlink():
        return
    try:
        if path.is_dir() and not path.is_symlink():
            remove_tree(path)
        else:
            path.unlink(missing_ok=True)
    except OSError as err:
        left.append(f"{path} ({err})")


def reopen_stage(
    jacket_file: Path,
    name: str,
    repo: Path,
    *,
    wrap_width: int | None = None,
) -> tuple[list[str], list[str]]:
    """Discard stage `name` and all downstream stages, then open `name` again."""
    try:
        jacket, _rows_list, _stage = _rows(jacket_file, name)
        effective_width = _resolve_open_wrap_width(jacket, wrap_width, reopening=True)
        resolved_repo = repo.resolve()
        run_dir = jacket_file.parent.resolve()
        if name in jacket.stages:
            _verify_checkout_unchanged(
                resolved_repo, run_dir, jacket, jacket_file=jacket_file
            )
        _discard(jacket_file, name, resolved_repo)
        return (
            _open(
                jacket_file,
                name,
                resolved_repo,
                wrap_width=effective_width,
            ),
            [],
        )
    except _Refused as refused:
        return [], refused.reasons


def _prune_empty_dirs(start: Path, stop: Path) -> None:
    """Remove empty directories from `start` upward, stopping before `stop`."""
    cur = start
    while cur != stop and cur.is_relative_to(stop):
        try:
            cur.rmdir()
        except OSError:
            return
        cur = cur.parent


def _rollback_freeform_drafts(
    run_dir: Path,
    prev_snapshot: Mapping[str, bytes],
    known_freeform: set[str],
    left: list[str],
) -> None:
    """Restore `freeform/draft/` for tracked freeform paths to `prev_snapshot`."""
    draft_dir = run_dir.joinpath(*FREEFORM_DRAFTS)
    for rel, raw in sorted(prev_snapshot.items()):
        target = draft_dir / rel
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        except OSError as err:
            left.append(f"{target} ({err})")
    for rel in sorted(known_freeform - set(prev_snapshot)):
        target = draft_dir / rel
        if target.exists() or target.is_symlink():
            _remove_path(target, left)
            _prune_empty_dirs(target.parent, draft_dir)


def _discard(jacket_file: Path, name: str, repo: Path) -> None:
    """Remove stage `name` and every downstream stage in reverse topology order."""
    jacket, rows, _stage = _rows(jacket_file, name)
    if name not in jacket.stages:
        raise _Refused([f"stage {name!r} has not opened -- open it with `stage open`"])
    run_dir = jacket_file.parent.resolve()
    idx = next(i for i, row in enumerate(rows) if row.name == name)
    downstream = list(reversed(rows[idx:]))
    cleared_names = {row.name for row in downstream}
    left: list[str] = []

    prev_snapshot = _prev_freeform_snapshot(run_dir, jacket, _chain(rows, _stage))

    known_freeform: set[str] = set()
    original_path = run_dir / ORIGINAL_BINDER
    if original_path.is_file():
        orig_binder, _ = load_binder(original_path)
        if orig_binder is not None:
            known_freeform.update(orig_binder.freeform)

    for row in downstream:
        k = row.name
        if _chain(rows, row):
            root = run_dir / f"root{k}"
            git_worktree_remove(repo, root)
            if root.exists() or root.is_symlink():
                left.append(str(root))
        for directory in (
            run_dir / f"views{k}",
            run_dir / f"proof_{k}",
            freeform_snapshot_dir(run_dir, k),
        ):
            _remove_path(directory, left)
        _remove_path(freeform_decided_path(run_dir, k), left)
        entry = jacket.stages.get(k)
        if entry is not None:
            binder_path = resolved_path(entry.binder, jacket_file)
            if binder_path.is_file():
                stage_binder, _ = load_binder(binder_path)
                if stage_binder is not None:
                    known_freeform.update(stage_binder.freeform)
            for stored in entry.dispatched:
                copy = resolved_path(stored, jacket_file)
                _remove_path(copy, left)
                _remove_path(received_binder_of(copy), left)
                _remove_path(run_dir / FREEFORM_DIR / copy.stem, left)
            _remove_path(binder_path, left)
            if entry.closed is not None:
                known_freeform.update(entry.closed.freeform_snapshot)
                chief_path = resolved_path(entry.closed.chief, jacket_file)
                if chief_path.is_relative_to(run_dir):
                    _remove_path(chief_path, left)
                if entry.closed.freeform_decided is not None:
                    decided_path = resolved_path(
                        entry.closed.freeform_decided, jacket_file
                    )
                    if decided_path.is_relative_to(run_dir):
                        _remove_path(decided_path, left)
        for fixed in (run_dir / f"binder{k}.json", run_dir / f"{k}_chief.json"):
            _remove_path(fixed, left)
        for pattern in (f"{k}_batch*", f"{k}_proof*", f"{k}_ruling*"):
            for matched in sorted(run_dir.glob(pattern)):
                _remove_path(matched, left)
        freeform_dir = run_dir / FREEFORM_DIR
        if freeform_dir.is_dir():
            for matched in sorted(freeform_dir.glob(f"{k}_*")):
                _remove_path(matched, left)

    def _refuse_left() -> None:
        if left:
            raise _Refused(
                [
                    f"stage {name!r} is still open; cannot remove {', '.join(left)}"
                    " -- remove each and reopen the stage"
                ]
            )

    _refuse_left()
    _rollback_freeform_drafts(run_dir, prev_snapshot, known_freeform, left)
    _refuse_left()

    for shared in (run_dir / "proof", run_dir / "accepted", run_dir / "scratch"):
        _remove_path(shared, left)

    _refuse_left()
    try:
        save_jacket(
            jacket_file,
            replace(
                jacket,
                stages={
                    one: e
                    for one, e in jacket.stages.items()
                    if one not in cleared_names
                },
            ),
        )
    except BUILD_ERRORS as err:
        raise _Refused([f"stage {name!r}: {err}"]) from err


def cleanup_worktrees(
    jacket_file: Path, repo: Path | None = None
) -> tuple[list[str], list[str]]:
    """Remove any remaining `root*` worktrees under the jacket's run directory."""
    jacket, problems = load_jacket(jacket_file)
    if jacket is None:
        raise UnreadableInput(problems)
    run_dir = jacket_file.parent.resolve()
    try:
        original_repo = _original_repo_for_close(run_dir, repo, jacket_file=jacket_file)
    except _Refused as refused:
        return [], refused.reasons
    if original_repo is None:
        return [], [f"{jacket_file}: cannot locate checkout root to remove worktrees"]
    rows, _ = read(jacket.topology)
    targets: dict[Path, None] = {}
    for row in rows:
        if _chain(rows, row):
            candidate = run_dir / f"root{row.name}"
            if candidate.exists() or candidate.is_symlink():
                targets[candidate] = None
    for candidate in sorted(run_dir.glob("root*")):
        if not (candidate.is_dir() or candidate.is_symlink()):
            continue
        if candidate.resolve() == original_repo.resolve():
            continue
        targets[candidate] = None
    removed: list[str] = []
    left: list[str] = []
    for target in targets:
        git_worktree_remove(original_repo, target)
        if target.exists() or target.is_symlink():
            left.append(f"could not remove {target}")
        else:
            removed.append(f"removed {target}")
    return removed, left


def _stage_view(
    transcription: ChiefTranscription, only: tuple[str, ...] | None = None
) -> proof_views.StageView:
    """Build a `StageView` covering every sheet page on `transcription`."""
    docket = transcription.docket
    paths = {flat: rel for flat, (rel, _page) in transcription.pages.items()}
    readings: dict[str, ReadingContext | None] = {
        rel: page.reading for rel, page in transcription.pages.values()
    }
    for schedule in docket.schedules:
        paths.setdefault(flatten(schedule.path), schedule.path)
        readings.setdefault(schedule.path, schedule.reading)
    return proof_views.StageView(
        places=tuple(transcription.places.values()),
        only=only,
        paths=paths,
        readings=readings,
    )


def _original_repo_for_close(
    run_dir: Path,
    repo: Path | None,
    *,
    jacket_file: Path | None = None,
) -> Path | None:
    """Checkout root for replay, close, and cleanup."""
    if repo is not None:
        if not repo.is_dir():
            raise _Refused([f"checkout {repo} does not exist or is not a directory"])
        return repo.resolve()
    candidate_jacket = jacket_file if jacket_file is not None else run_dir / JACKET_FILE
    if candidate_jacket.is_file():
        jacket, problems = load_jacket(candidate_jacket)
        if jacket is not None and not problems:
            found = manuscript_root_from(jacket, candidate_jacket)
            if found is not None:
                return found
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


def _publish_replayed_bundle(
    bundle: Path,
    jacket_file: Path,
    jacket: Jacket,
    repo: Path,
    copies: list[tuple[str, ChiefCopy]],
    *,
    accepted: dict[str, tuple[str, ...]] | None = None,
    freeform_snapshot: Mapping[str, bytes] | None = None,
    require_fresh: bool = False,
    persist_unseen: bool = True,
) -> set_proof.SetProofResult:
    """Replay `copies` in a temp worktree and publish `bundle` via `set_proof`."""
    run_dir = jacket_file.parent.resolve()
    scratch = Path(tempfile.mkdtemp(prefix="replay-", dir=run_dir))
    tree = (scratch / "tree").resolve()
    try:
        why = git_worktree_add(repo, tree, jacket.ref)
        if why:
            raise _Refused([why])
        chain_result = replay_chain(
            tree,
            run_dir,
            jacket,
            jacket_file,
            repo,
            copies,
            accepted=accepted,
            freeform_snapshot=freeform_snapshot,
        )
        with _setting(bundle):
            result = set_proof.publish_bundle(
                bundle,
                source_tree=tree,
                written=chain_result.written,
                manuscript_root=repo,
                views=chain_result.views,
                view_repo=repo,
                require_fresh=require_fresh,
            )
        if (
            persist_unseen
            and not result.refusals
            and not result.unproven
            and chain_result.newly_seen
        ):
            with _guard_original_binder(run_dir):
                _persist_unseen(
                    repo, run_dir, chain_result.known, chain_result.newly_seen
                )
        return result
    finally:
        git_worktree_remove(repo, tree)
        remove_tree(scratch, ignore_errors=True)


def _set_proof_problems(name: str, result: set_proof.SetProofResult) -> list[str]:
    """Format refusals or `prove_unchanged` failures from `SetProofResult`."""
    if result.refusals:
        return _refusal_lines(name, result.refusals)
    if result.unproven:
        return list(result.proof_messages)
    return []


def _read_optional_bytes(path: Path) -> bytes | None:
    return path.read_bytes() if path.is_file() else None


def _restore_optional_file(path: Path, prior: bytes | None) -> None:
    """Restore `path` to `prior` bytes, or unlink it when `prior` is None."""
    if prior is not None:
        if _read_optional_bytes(path) != prior:
            path.write_bytes(prior)
    else:
        path.unlink(missing_ok=True)


@contextmanager
def _guard_original_binder(run_dir: Path) -> Iterator[None]:
    """Restore `original_binder.json` to its prior state if the body raises."""
    path = run_dir / ORIGINAL_BINDER
    prior = _read_optional_bytes(path)
    try:
        yield
    except BaseException:
        _restore_optional_file(path, prior)
        raise


def _collect_freeform_drafts(
    run_dir: Path, stage_name: str, freeform_paths: set[str]
) -> dict[str, bytes]:
    """Read every file under `<run-dir>/freeform/draft/`, refusing unscoped paths."""
    draft_dir = run_dir.joinpath(*FREEFORM_DRAFTS)
    if not draft_dir.is_dir():
        return {}
    out: dict[str, bytes] = {}
    problems: list[str] = []
    for path in walk_files(draft_dir):
        rel = path.relative_to(draft_dir).as_posix()
        if rel not in freeform_paths:
            problems.append(
                f"stage {stage_name!r}: freeform draft {rel!r} is not in the stage's"
                " freeform set"
            )
            continue
        out[rel] = path.read_bytes()
    if problems:
        raise _Refused(problems)
    return out


def _validate_and_account_freeform(
    *,
    jacket_file: Path,
    run_dir: Path,
    stage: Stage,
    entry: StageEntry,
    prev_snapshot: Mapping[str, bytes],
    freeform_decided: Path | None,
) -> tuple[dict[str, bytes], str | None, str | None]:
    """Validate stage freeform reports, enforce byte accounting, and read decisions."""
    stage_binder, binder_why = load_binder(resolved_path(entry.binder, jacket_file))
    if stage_binder is None:
        raise UnreadableInput(binder_why)
    freeform_paths = set(stage_binder.freeform)
    input_root = resolved_path(entry.root, jacket_file)
    if not input_root.is_dir():
        raise _Refused(
            [f"stage {stage.name!r}: stage root {input_root} does not exist"]
        )
    manuscript_dir = run_dir / MANUSCRIPT

    baseline_cache: dict[str, bytes | None] = {}

    def baseline_bytes_of(rel: str) -> bytes | None:
        if rel not in baseline_cache:
            baseline_cache[rel] = _read_optional_bytes(manuscript_dir / rel)
        return baseline_cache[rel]

    def prev_bytes_of(rel: str) -> bytes | None:
        if rel in prev_snapshot:
            return prev_snapshot[rel]
        return baseline_bytes_of(rel)

    line_counts: dict[str, int] = {}
    for rel in sorted(freeform_paths):
        raw_prev = prev_bytes_of(rel)
        if raw_prev is not None:
            try:
                line_counts[rel] = len(constants.text_lines(raw_prev.decode("utf-8")))
            except UnicodeDecodeError:
                continue

    if len(entry.dispatched) != len(stage.dispatches):
        raise _Refused(
            [
                f"stage {stage.name!r}: jacket records {len(entry.dispatched)}"
                f" dispatched copies, and its row dispatches {len(stage.dispatches)}"
            ]
        )

    shared_cache: Cache = {}
    shared_lookup: CueLookup | None = None

    def stage_lookup() -> CueLookup:
        nonlocal shared_lookup
        if shared_lookup is None:
            shared_lookup, admit_why = _cue_lookup_for(stage_binder, input_root)
            if shared_lookup is None:
                raise UnreadableInput(admit_why)
        return shared_lookup

    problems: list[str] = []
    for stored, dispatch in zip(entry.dispatched, stage.dispatches, strict=True):
        findings_path = run_dir / FREEFORM_DIR / Path(stored).stem / "findings.json"
        if not findings_path.exists() and not findings_path.is_symlink():
            continue
        report, broken, unreadable = load_freeform_report(findings_path)
        if unreadable:
            raise UnreadableInput(unreadable)
        if broken or report is None:
            problems.extend(broken)
            continue
        lookup_arg = (
            stage_lookup()
            if any(f.sources for item in report.files for f in item.findings)
            else None
        )
        problems.extend(
            validate_stage_freeform_report(
                report,
                where=str(findings_path),
                stage=stage.name,
                role=str(dispatch.role),
                freeform_paths=freeform_paths,
                input_root=input_root,
                line_counts=line_counts,
                binder=stage_binder,
                cue_lookup=lookup_arg,
                cache=shared_cache,
            )
        )
    if problems:
        raise _Refused(problems)

    current_drafts = _collect_freeform_drafts(run_dir, stage.name, freeform_paths)
    changed: list[str] = []
    for rel in sorted(freeform_paths | set(prev_snapshot) | set(current_drafts)):
        prev_raw = prev_bytes_of(rel)
        curr_raw = (
            current_drafts[rel] if rel in current_drafts else baseline_bytes_of(rel)
        )
        if curr_raw != prev_raw:
            changed.append(rel)

    decided_candidate = (
        freeform_decided
        if freeform_decided is not None
        else freeform_decided_path(run_dir, stage.name)
    )
    if freeform_decided is not None and not decided_candidate.is_file():
        raise UnreadableInput([f"cannot read {decided_candidate}: file does not exist"])
    if not decided_candidate.exists() and not decided_candidate.is_symlink():
        if changed:
            raise _Refused(
                [
                    f"stage {stage.name!r}: freeform file(s) changed without decisions"
                    f" in {decided_candidate}: {', '.join(changed)}"
                ]
            )
        return current_drafts, None, None

    try:
        decided_raw = decided_candidate.read_bytes()
    except exceptions.READ_ERRORS as err:
        raise UnreadableInput([f"cannot read {decided_candidate}: {err}"]) from err
    decisions, broken, unreadable = decode_freeform_decisions(
        decided_candidate, decided_raw
    )
    if unreadable:
        raise UnreadableInput(unreadable)
    if broken or decisions is None:
        raise _Refused(broken)
    dec_lookup = stage_lookup() if any(d.sources for d in decisions.decisions) else None
    dec_problems = validate_stage_freeform_decisions(
        decisions,
        where=str(decided_candidate),
        stage=stage.name,
        freeform_paths=freeform_paths,
        input_root=input_root,
        binder=stage_binder,
        cue_lookup=dec_lookup,
        cache=shared_cache,
    )
    if dec_problems:
        raise _Refused(dec_problems)
    decided_paths = {d.path for d in decisions.decisions}
    unaccounted = sorted(set(changed) - decided_paths)
    if unaccounted:
        raise _Refused(
            [
                f"stage {stage.name!r}: freeform file(s) changed without decisions"
                f" in {decided_candidate}: {', '.join(unaccounted)}"
            ]
        )
    return (
        current_drafts,
        stored_path(decided_candidate, jacket_file),
        sha256_hex(decided_raw),
    )


def _write_freeform_snapshot(
    run_dir: Path, stage_name: str, files: Mapping[str, bytes]
) -> dict[str, str]:
    """Write `freeform/snapshots/<stage_name>/` and return `{rel: sha256}`."""
    snap_dir = freeform_snapshot_dir(run_dir, stage_name)
    remove_tree(snap_dir, ignore_errors=True)
    if files:
        snap_dir.mkdir(parents=True, exist_ok=True)
        _overlay_bytes(files, snap_dir)
    return {rel: sha256_hex(raw) for rel, raw in sorted(files.items())}


def close_stage(
    jacket_file: Path,
    name: str,
    chief_path: Path,
    repo: Path | None = None,
    *,
    freeform_decided: Path | None = None,
) -> list[str]:
    """Record `chief_path` as stage `name`'s closed chief copy and set proof."""
    try:
        _close(
            jacket_file,
            name,
            chief_path,
            repo=repo,
            freeform_decided=freeform_decided,
        )
    except _Refused as refused:
        return refused.reasons
    return []


def _close(
    jacket_file: Path,
    name: str,
    chief_path: Path,
    *,
    repo: Path | None = None,
    freeform_decided: Path | None = None,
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
    run_dir = jacket_file.parent.resolve()
    original_repo = _original_repo_for_close(run_dir, repo, jacket_file=jacket_file)
    if original_repo is None:
        raise _Refused([f"{jacket_file}: cannot locate checkout root to close {name}"])
    chain = _chain(rows, stage)
    loaded = _load_closed_records(
        jacket_file,
        jacket,
        [one.name for one in chain],
        lambda waiting: (
            f"stage {name!r} reads after {', '.join(waiting)}, which has not"
            " closed -- close each earlier stage first"
        ),
    )
    prior_copies = loaded.copies
    prev_snapshot = loaded.last_snapshot
    current_drafts, sealed_decided, sealed_decided_sha = _validate_and_account_freeform(
        jacket_file=jacket_file,
        run_dir=run_dir,
        stage=stage,
        entry=entry,
        prev_snapshot=prev_snapshot,
        freeform_decided=freeform_decided,
    )
    proof_stage_dir = run_dir / f"proof_{name}"
    with _guard_original_binder(run_dir):
        result = _publish_replayed_bundle(
            proof_stage_dir,
            jacket_file,
            jacket,
            original_repo,
            [*prior_copies, (name, chief_copy)],
            freeform_snapshot=prev_snapshot,
            require_fresh=False,
        )
        failed = _set_proof_problems(name, result)
        if failed:
            raise _Refused(failed)
        try:
            snapshot_digests = _write_freeform_snapshot(run_dir, name, current_drafts)
            closed = Closed(
                stored_path(chief_path, jacket_file),
                sha256_hex(raw),
                freeform_decided=sealed_decided,
                freeform_decided_sha256=sealed_decided_sha,
                freeform_snapshot=snapshot_digests,
            )
            save_jacket(
                jacket_file,
                replace(
                    jacket,
                    stages={**jacket.stages, name: replace(entry, closed=closed)},
                ),
            )
        except BUILD_ERRORS as err:
            raise _Refused([f"stage {name!r}: {err}"]) from err
    if chain:
        git_worktree_remove(original_repo, run_dir / f"root{name}")


def refresh_stage_proof(
    proof_out: Path,
    proof: MasterProof,
    *,
    jacket_path: Path | None = None,
    root: Path | None = None,
) -> list[str]:
    """Refresh pre-close `<run-dir>/proof_<stage>/` after a Stage 5 round.

    Discovers `<proof_out.parent>/jacket.json` when `jacket_path` is omitted.
    Returns `[]` as a no-op when no matching jacket run is present, the stage
    has already closed, or none of the run markers exist on disk.
    """
    jacket_file = (
        jacket_path.resolve()
        if jacket_path is not None
        else proof_out.resolve().parent / JACKET_FILE
    )
    if not jacket_file.is_file():
        return []
    jacket, problems = load_jacket(jacket_file)
    if jacket is None:
        raise UnreadableInput(problems)
    stage_name = proof.stage
    entry = jacket.stages.get(stage_name)
    if entry is None or entry.closed is not None:
        return []
    if jacket_path is None:
        if root is not None:
            compare_root: Path | None = root.resolve()
        else:
            proof_root = repo_root_of(None, (proof.read_from,))
            compare_root = (
                proof_root.resolve()
                if proof_root is not None and str(proof_root).strip()
                else None
            )
        if compare_root is not None and compare_root != resolved_path(
            entry.root, jacket_file
        ):
            return []
    run_dir = jacket_file.parent.resolve()
    manuscript_dir = run_dir / MANUSCRIPT
    deleted_file = run_dir / MANUSCRIPT_DELETED
    original_binder = run_dir / ORIGINAL_BINDER
    markers = (
        (manuscript_dir, manuscript_dir.is_dir()),
        (deleted_file, deleted_file.is_file()),
        (original_binder, original_binder.is_file()),
    )
    if not any(path.exists() or path.is_symlink() for path, _ok in markers):
        return []
    missing = [path.name for path, ok in markers if not ok]
    if missing:
        return [
            f"stage {stage_name!r}: run directory {run_dir} is missing"
            f" {', '.join(missing)}"
        ]
    try:
        rows, _ = read(jacket.topology)
        stage = next((row for row in rows if row.name == stage_name), None)
        if stage is None:
            return []
        original_repo = _original_repo_for_close(run_dir, None, jacket_file=jacket_file)
        if original_repo is None:
            return []
        chain = _chain(rows, stage)
        loaded = _load_closed_records(
            jacket_file,
            jacket,
            [one.name for one in chain],
            lambda waiting: (
                f"stage {stage_name!r} reads after {', '.join(waiting)},"
                " which has not closed"
            ),
        )
        prior_copies = loaded.copies
        prev_snapshot = loaded.last_snapshot
        preview = preview_chief_copy(proof)
        result = _publish_replayed_bundle(
            run_dir / f"proof_{stage_name}",
            jacket_file,
            jacket,
            original_repo,
            [*prior_copies, (stage_name, preview)],
            freeform_snapshot=prev_snapshot,
            require_fresh=False,
            persist_unseen=False,
        )
        return _set_proof_problems(stage_name, result)
    except CannotAdmit as unread:
        raise UnreadableInput(list(unread.reasons)) from unread
    except _Refused as refused:
        return refused.reasons


def replay(
    jacket_file: Path, repo: Path, out: Path, only: tuple[str, ...] | None = None
) -> tuple[list[str], list[str]]:
    """Set every stage's closed proof over the manuscript and publish `out`."""
    try:
        jacket, problems = load_jacket(jacket_file)
        if jacket is None:
            raise UnreadableInput(problems)
        copies = _all_closed(jacket_file, jacket)
        accepted = _accepted(only, [name for name, _ in copies])
        result = _publish_replayed_bundle(
            out,
            jacket_file,
            jacket,
            repo.resolve(),
            copies,
            accepted=accepted,
            require_fresh=True,
            persist_unseen=False,
        )
        failed = _set_proof_problems("replay", result)
        if failed:
            raise _Refused(failed)
        return [
            *(f"{rel} -> {out / 'pages' / rel}" for rel in result.written),
            f"{len(result.written)} page(s) drafted for review",
        ], []
    except _Refused as refused:
        return [], refused.reasons


def closed_copies(
    jacket_file: Path,
) -> tuple[list[tuple[str, ChiefCopy]], list[str]]:
    """Every stage's closed `ChiefCopy`, in topology order, once all closed."""
    copies, _decisions, problems = closed_run_records(jacket_file)
    return copies, problems


def closed_run_records(
    jacket_file: Path,
) -> tuple[list[tuple[str, ChiefCopy]], list[FreeformDecisions], list[str]]:
    """Every closed stage's `ChiefCopy` and `FreeformDecisions` in one pass."""
    jacket, problems = load_jacket(jacket_file)
    if jacket is None:
        raise UnreadableInput(problems)
    rows, _ = read(jacket.topology)
    try:
        loaded = _load_closed_records(
            jacket_file,
            jacket,
            [row.name for row in rows],
            lambda waiting: (
                f"stage {', '.join(waiting)} has not closed -- every stage of the"
                " topology closes before the run is set"
            ),
        )
    except _Refused as refused:
        return [], [], refused.reasons
    return loaded.copies, loaded.decisions, []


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


class Dispatched(NamedTuple):
    """One copy an open stage dispatched."""

    name: str
    copy: Path
    binder: Path
    role: str


class OpenStage(NamedTuple):
    """What `collate` folds an open stage from, all of it off the jacket."""

    row: Stage
    root: Path
    binder: Path
    dispatched: tuple[Dispatched, ...]
    downstream_readers: bool = False
    wrap_width: int = DEFAULT_WRAP_WIDTH
    prior_settled: tuple[tuple[str, str, str], ...] = ()
    manuscript_root: Path | None = None


def stage_of(jacket_file: Path, name: str) -> tuple[OpenStage | None, list[str]]:
    """Stage `name` as the jacket records it, while it is open."""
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
            manuscript_root=manuscript_root_from(jacket, jacket_file, rows),
        ),
        [],
    )
