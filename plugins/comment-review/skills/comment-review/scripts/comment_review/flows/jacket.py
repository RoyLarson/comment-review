"""The JACKET: the one record of a run, written only by commands.

    Jacket                  the pre-edit ref, the scope, the topology rows and
                            each opened stage's entry
    jacket_to_wire / jacket_from_wire
                            the wire pair; the reader refuses every malformed
                            shape by name
    load_jacket / save_jacket
                            `<run-dir>/jacket.json` off and onto disk
    stored_path / resolved_path
                            a path as the jacket records it, relative to the
                            jacket file, and back
    put_topology            write a built topology's rows into the run's jacket;
                            rows that are not one chain are refused
    snapshot_manuscript     copy the manuscript into `<run-dir>/manuscript/`
    manuscript_deleted      the tracked files the checkout had deleted

A job jacket holds every proof of one job. This one holds references, not
copies: a stage's binder and its closed proof each carry their own pages' shas,
so the jacket names those files and records the closed proof's sha256, and holds
no per-page sha of its own.

Every path the jacket records is relative to the jacket file's directory, so a
run reads the same from any working directory and no home path is written into
the record.

The manuscript is the text the run started from: each file in scope, walked as
`flows.gather` walks it, each untracked file the checkout holds, so text no
commit carries is reviewed and can be cited, and each tracked file whose bytes
differ from a fresh checkout of the pre-edit commit, with the list of tracked
files deleted. A later
stage's tree is built from it rather than from whatever the checkout holds by
then.

Nothing outside `flows` imports `Jacket`; a consumer declares a `Protocol` of
what it reads.
"""

import json
import re
import shutil
import tempfile
from collections.abc import Collection, Iterable
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import cast

from comment_review import exceptions
from comment_review.constants import can_escape
from comment_review.desk.proof.chief_copy import PlaceOutcome
from comment_review.desk.stages import Stage
from comment_review.desk.topology import REVISE, read
from comment_review.differences import DEFAULT_WRAP_WIDTH, wrap_width_problem
from comment_review.flows.proof_io import (
    _object,
    decode_chief_copy,
    load_text,
    save_json,
)
from comment_review.machine.repo import (
    EXCLUDED_DIRS,
    commit_of,
    git_ls_files,
    git_untracked,
    git_worktree_add,
    git_worktree_remove,
    relative_to,
    remove_tree,
    sha256_hex,
    walk_files,
)
from comment_review.reading.addresser import COVERS, cue_of
from comment_review.reading.series import Series

#: The jacket's file name under a run directory.
JACKET_FILE = "jacket.json"

#: The directory under a run directory the manuscript is copied into.
MANUSCRIPT = "manuscript"

#: The file under a run directory naming the tracked files the checkout had
#: deleted when the manuscript was copied.
MANUSCRIPT_DELETED = "manuscript-deleted.json"

#: Directory holding freeform reports, drafts, decisions, and snapshots.
FREEFORM_DIR = "freeform"

#: Where the freeform drafts a stage tree takes last sit, under the run dir.
FREEFORM_DRAFTS = (FREEFORM_DIR, "draft")

#: The wire's format number; a reader refuses any other.
FORMAT = 1

_SHA256 = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class Closed:
    """A stage's closed post-fold `ChiefCopy` and optional freeform state.

    Attributes:
        chief: the closed chief copy's path, relative to the jacket file.
        sha256: the hex sha256 of that file's bytes when the stage closed.
        freeform_decided: optional closed `decided_<stage>.json` path, relative
            to the jacket file.
        freeform_decided_sha256: hex sha256 of `freeform_decided` when closed.
        freeform_snapshot: mapping of freeform repo-relative paths to hex sha256
            digests captured in `freeform/snapshots/<stage>/`.
    """

    chief: str
    sha256: str
    freeform_decided: str | None = None
    freeform_decided_sha256: str | None = None
    freeform_snapshot: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Detach caller-owned `freeform_snapshot`."""
        object.__setattr__(self, "freeform_snapshot", dict(self.freeform_snapshot))


def _closed_to_wire(closed: Closed) -> dict[str, object]:
    """Serialize one `Closed` record, omitting absent optional freeform fields."""
    wire: dict[str, object] = {"chief": closed.chief, "sha256": closed.sha256}
    if closed.freeform_decided is not None:
        wire["freeform_decided"] = closed.freeform_decided
        wire["freeform_decided_sha256"] = closed.freeform_decided_sha256
    if closed.freeform_snapshot:
        wire["freeform_snapshot"] = dict(sorted(closed.freeform_snapshot.items()))
    return wire


@dataclass(frozen=True)
class StageEntry:
    """One opened stage, as the jacket records it.

    Attributes:
        root: the tree the stage was gathered from, relative to the jacket file.
        binder: the stage's binder, relative to the jacket file.
        dispatched: the names of the edit copies the stage dispatched.
        closed: the stage's closed proof, or None while the stage is open.
    """

    root: str
    binder: str
    dispatched: tuple[str, ...]
    closed: Closed | None = None


@dataclass(frozen=True)
class Jacket:
    """The run's record.

    Attributes:
        ref: the full sha of the pre-edit commit.
        scope: the paths under review, repo-relative, as the gather is given them.
        topology: the topology rows, verbatim -- text `desk.topology.read` accepts,
            forming one chain: the first row reads `"original"` and each
            other row reads `"revise:<the row above it>"`.
        stages: each opened stage's entry, by the stage's name, in opening order.
        wrap_width: column wrap width recorded for the run.
    """

    ref: str
    scope: tuple[str, ...]
    topology: str
    stages: dict[str, StageEntry] = field(default_factory=dict)
    wrap_width: int = DEFAULT_WRAP_WIDTH


def jacket_to_wire(jacket: Jacket) -> dict:
    """The jacket as its JSON object."""
    return {
        "format": FORMAT,
        "ref": jacket.ref,
        "scope": list(jacket.scope),
        "topology": jacket.topology,
        "wrap_width": jacket.wrap_width,
        "stages": {
            name: {
                "root": entry.root,
                "binder": entry.binder,
                "dispatched": list(entry.dispatched),
                "closed": None
                if entry.closed is None
                else _closed_to_wire(entry.closed),
            }
            for name, entry in jacket.stages.items()
        },
    }


def jacket_from_wire(where: str, value: object) -> tuple[Jacket | None, list[str]]:
    """The jacket this JSON value holds, or `(None, reasons)` naming `where`."""

    def refused(message: str) -> tuple[None, list[str]]:
        return None, [f"{where}: {message}"]

    why = _keys(
        value,
        {"format", "ref", "scope", "topology", "stages"},
        "the jacket",
        optional=("wrap_width",),
    )
    if why:
        return refused(why)
    wire = cast(dict, value)
    if type(wire["format"]) is not int or wire["format"] != FORMAT:
        return refused(f"format must be the integer {FORMAT}")
    raw_width = wire.get("wrap_width", DEFAULT_WRAP_WIDTH)
    why = wrap_width_problem(raw_width)
    if why:
        return refused(why)
    wrap_width = cast(int, raw_width)
    ref = wire["ref"]
    if not isinstance(ref, str) or not ref:
        return refused("ref must name the pre-edit commit")
    scope = wire["scope"]
    if not _strings(scope) or not scope:
        return refused("scope must be a non-empty list of paths")
    escaping = [p for p in scope if can_escape(p)]
    if escaping:
        return refused(f"scope path {escaping[0]!r} is not relative to the checkout")
    topology = wire["topology"]
    if not isinstance(topology, str):
        return refused("topology must be the topology's text")
    rows, why = read(topology)
    if why:
        return refused(why)
    why = _not_a_chain(rows)
    if why:
        return refused(why)
    raw_stages = wire["stages"]
    if not isinstance(raw_stages, dict):
        return refused("stages must be an object of stage name to entry")
    names = {row.name for row in rows}
    stages: dict[str, StageEntry] = {}
    for name, raw in raw_stages.items():
        if name not in names:
            return refused(f"stage {name!r} is not a row of the topology")
        entry, why = _entry(raw)
        if entry is None:
            return refused(f"stage {name!r}: {why}")
        stages[name] = entry
    return Jacket(ref, tuple(scope), topology, stages, wrap_width=wrap_width), []


def _not_a_chain(rows: list[Stage]) -> str:
    """Why these rows are not one chain, naming the stage that breaks it, or "".

    The run is set by replaying each stage's proof over the one before it, so
    the first row reads the original and every other row reads the revise of
    the row above it.
    """
    for before, row in zip([None, *rows], rows, strict=False):
        owed = "original" if before is None else f"{REVISE}{before.name}"
        if row.reads != owed:
            return (
                f"stage {row.name!r} reads {row.reads!r}, and a run's stages form"
                f" one chain, so it reads {owed!r}"
            )
    return ""


def _sha256_problem(value: object, what: str) -> str:
    """Why `value` is not a 64-digit lowercase hex sha256 string, or ''."""
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        return f"{what} must be 64 lowercase hex digits"
    return ""


def _closed_from_wire(raw_closed: object) -> tuple[Closed | None, str]:
    """One closed-stage wire object, or the reason it is not one."""
    why = _keys(
        raw_closed,
        {"chief", "sha256"},
        "closed",
        optional=(
            "freeform_decided",
            "freeform_decided_sha256",
            "freeform_snapshot",
        ),
    )
    if why:
        return None, why
    wire = cast(dict, raw_closed)
    why = _stored(wire["chief"], "closed chief") or _sha256_problem(
        wire["sha256"], "closed sha256"
    )
    if why:
        return None, why
    raw_decided = wire.get("freeform_decided")
    raw_decided_sha = wire.get("freeform_decided_sha256")
    if (raw_decided is None) != (raw_decided_sha is None):
        return (
            None,
            "closed freeform_decided and freeform_decided_sha256 must be set together",
        )
    if raw_decided is not None:
        why = _stored(raw_decided, "closed freeform_decided") or _sha256_problem(
            raw_decided_sha, "closed freeform_decided_sha256"
        )
        if why:
            return None, why
    raw_snapshot = wire.get("freeform_snapshot")
    snapshot: dict[str, str] = {}
    if raw_snapshot is not None:
        if not isinstance(raw_snapshot, dict):
            return None, "closed freeform_snapshot must be an object"
        for rel, digest in raw_snapshot.items():
            why = _stored(rel, "closed freeform_snapshot path")
            if why:
                return None, why
            if can_escape(rel):
                return (
                    None,
                    f"closed freeform_snapshot path {rel!r} escapes the checkout",
                )
            why = _sha256_problem(
                digest, f"closed freeform_snapshot digest for {rel!r}"
            )
            if why:
                return None, why
            snapshot[rel] = digest
    return (
        Closed(
            wire["chief"],
            wire["sha256"],
            freeform_decided=raw_decided,
            freeform_decided_sha256=raw_decided_sha,
            freeform_snapshot=snapshot,
        ),
        "",
    )


def _entry(raw: object) -> tuple[StageEntry | None, str]:
    """One stage's entry, or the reason it is not one."""
    why = _keys(raw, {"root", "binder", "dispatched", "closed"}, "the entry")
    if why:
        return None, why
    wire = cast(dict, raw)
    for key in ("root", "binder"):
        why = _stored(wire[key], key)
        if why:
            return None, why
    if not _strings(wire["dispatched"]):
        return None, "dispatched must be a list of copy names"
    raw_closed = wire["closed"]
    closed = None
    if raw_closed is not None:
        closed, why = _closed_from_wire(raw_closed)
        if closed is None:
            return None, why
    return (
        StageEntry(wire["root"], wire["binder"], tuple(wire["dispatched"]), closed),
        "",
    )


def _keys(
    value: object,
    required: set[str],
    what: str,
    *,
    optional: Collection[str] = (),
) -> str:
    """Why this is not an object holding `required` (plus any `optional`), or ""."""
    if not isinstance(value, dict):
        return f"{what} must be an object"
    missing = required - value.keys()
    if missing:
        return f"{what} is missing {', '.join(sorted(missing))}"
    extra = value.keys() - (required | set(optional))
    if extra:
        return f"{what} holds unknown keys: {', '.join(sorted(map(str, extra)))}"
    return ""


def _strings(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(one, str) for one in value)


def _stored(value: object, what: str) -> str:
    """Why this is not a path relative to the jacket file, or ""."""
    if not isinstance(value, str) or not value:
        return f"{what} must be a path"
    for path in (PurePosixPath(value), PureWindowsPath(value)):
        if path.is_absolute() or path.drive or path.root:
            return f"{what} {value!r} is not relative to the jacket file"
    return ""


def load_jacket(path: Path) -> tuple[Jacket | None, list[str]]:
    """The jacket at `path`, or every reason it is not one."""
    loaded, why = _object(path, "jacket")
    if loaded is None:
        return None, why
    return jacket_from_wire(str(path), loaded)


def save_jacket(path: Path, jacket: Jacket) -> None:
    """Write the jacket at `path`, refusing one its own reader would refuse.

    Raises:
        exceptions.Refused: the jacket does not read back, with the reasons.
    """
    wire = jacket_to_wire(jacket)
    _, problems = jacket_from_wire(str(path), wire)
    if problems:
        raise exceptions.Refused("; ".join(problems))
    save_json(path, wire)


def stored_path(path: Path, jacket_file: Path) -> str:
    """`path` as the jacket records it: posix, relative to the jacket file.

    Raises:
        exceptions.Refused: `path` and the jacket are on different drives, so
            no relative form exists.
    """
    got = relative_to(path, jacket_file.parent)
    if got.is_absolute():
        raise exceptions.Refused(
            f"{path} has no path relative to {jacket_file}; keep the run's trees"
            " on the jacket's drive"
        )
    return got.as_posix()


def resolved_path(stored: str, jacket_file: Path) -> Path:
    """The absolute path a path the jacket records names."""
    return (jacket_file.parent / stored).resolve()


def discover_jacket(path: Path) -> Path | None:
    """Return the nearest ancestor `jacket.json` for `path`, or None."""
    resolved = path.resolve()
    start = resolved if resolved.is_dir() else resolved.parent
    for directory in (start, *start.parents):
        candidate = directory / JACKET_FILE
        if candidate.is_file():
            return candidate
    return None


def manuscript_root_from(
    jacket: Jacket, jacket_file: Path, rows: list[Stage] | None = None
) -> Path | None:
    """Return the original checkout root from an already loaded `jacket`."""
    resolved_rows = rows if rows is not None else read(jacket.topology)[0]
    if not resolved_rows:
        return None
    first = jacket.stages.get(resolved_rows[0].name)
    if first is None:
        return None
    candidate = resolved_path(first.root, jacket_file)
    return candidate if candidate.is_dir() else None


def manuscript_root_of(jacket_file: Path) -> Path | None:
    """Return the original checkout root recorded by `jacket_file`, or None."""
    jacket, problems = load_jacket(jacket_file)
    if jacket is None or problems:
        return None
    return manuscript_root_from(jacket, jacket_file)


def _ancestor_documented(
    jacket: Jacket,
    jacket_file: Path,
    rows: list[Stage],
    stage_name: str,
) -> dict[str, tuple[str, ...]]:
    """Collect approved `a*`/`f0` cues from closed ancestor stages of `stage_name`."""
    by_name = {row.name: row for row in rows}
    stage = by_name.get(stage_name)
    if stage is None:
        return {}
    chain: list[Stage] = []
    reads = stage.reads
    while reads.startswith(REVISE):
        earlier = by_name[reads[len(REVISE) :]]
        chain.insert(0, earlier)
        reads = earlier.reads
    cues_by_path: dict[str, set[str]] = {}
    problems_found: list[str] = []
    for prev in chain:
        entry = jacket.stages.get(prev.name)
        if entry is None or entry.closed is None:
            continue
        path = resolved_path(entry.closed.chief, jacket_file)
        try:
            raw = path.read_bytes()
        except OSError as err:
            problems_found.append(
                f"stage {prev.name!r}'s closed chief copy {path}: {err}"
            )
            continue
        if sha256_hex(raw) != entry.closed.sha256:
            problems_found.append(
                f"stage {prev.name!r}'s closed chief copy {path}"
                " changed since it closed"
            )
            continue
        chief, problems = decode_chief_copy(path, raw)
        if chief is None or problems:
            detail = (
                "; ".join(problems) if problems else "could not be decoded as ChiefCopy"
            )
            problems_found.append(
                f"stage {prev.name!r}'s closed chief copy {path}: {detail}"
            )
            continue
        for sheet in chief.sheets:
            for place in sheet.places:
                if place.outcome not in (PlaceOutcome.SET, PlaceOutcome.DELETED):
                    continue
                cue = cue_of(place.address).cue
                if Series.of(cue) is Series.DECLARED or cue == f"{COVERS}0":
                    cues_by_path.setdefault(sheet.path, set()).add(cue)
    if problems_found:
        raise exceptions.Refused("; ".join(problems_found))
    return {path: tuple(sorted(cues)) for path, cues in sorted(cues_by_path.items())}


def discover_run_roots(
    copy_path: Path,
    *,
    binder_path: Path | None = None,
    repo: Path | None = None,
    stage_name: str = "",
) -> tuple[Path | None, Path | None, dict[str, tuple[str, ...]]]:
    """Discover `(stage_root, manuscript_root, ancestor_documented)` from a jacket.

    Staged inputs (`stage_name` non-empty) check ancestors of `copy_path` and
    `binder_path`, then `repo` if it matches a recorded stage root. Standalone
    inputs (`stage_name == ""`) latch onto a jacket only when `repo` matches a
    recorded stage root.
    """
    loaded: tuple[Path, Jacket, list[Stage]] | None = None
    matched_stage = stage_name
    if stage_name:
        candidates = [copy_path]
        if binder_path is not None:
            candidates.append(binder_path)
        for candidate in candidates:
            found = discover_jacket(candidate)
            if found is None:
                continue
            jacket, problems = load_jacket(found)
            if jacket is None or problems or stage_name not in jacket.stages:
                continue
            rows, why = read(jacket.topology)
            if why:
                continue
            loaded = (found, jacket, rows)
            break
    if loaded is None and repo is not None:
        found = discover_jacket(repo)
        if found is not None:
            jacket, problems = load_jacket(found)
            if jacket is not None and not problems:
                resolved_repo = repo.resolve()
                for name, entry in jacket.stages.items():
                    if resolved_path(entry.root, found) == resolved_repo:
                        rows, why = read(jacket.topology)
                        if not why:
                            loaded = (found, jacket, rows)
                            if not matched_stage:
                                matched_stage = name
                        break
    if loaded is None:
        return None, None, {}
    jacket_file, jacket, rows = loaded
    stage_root: Path | None = None
    if matched_stage and matched_stage in jacket.stages:
        candidate = resolved_path(jacket.stages[matched_stage].root, jacket_file)
        if candidate.is_dir():
            stage_root = candidate
    return (
        stage_root,
        manuscript_root_from(jacket, jacket_file, rows),
        _ancestor_documented(jacket, jacket_file, rows, matched_stage)
        if matched_stage
        else {},
    )


def put_topology(
    run_dir: Path, topology: str, ref: str, scope: tuple[str, ...], repo: Path
) -> list[str]:
    """Write `topology` into the run's jacket, creating the jacket where none is.

    A new jacket needs `ref` and `scope`. `ref` is resolved in `repo` to the
    full sha of the commit it names, and the sha is what the jacket records,
    so a branch or `HEAD` moving later does not move the run's pre-edit
    commit; a `ref` naming no commit is refused. An existing jacket keeps its
    own: a `ref` resolving to another commit, or a `scope` that differs, is
    refused, and so is any new topology once a stage has opened, because that
    stage's entry was built from the rows already recorded.

    Returns:
        `[]` once the jacket is written, or every reason it was not.
    """
    path = run_dir / JACKET_FILE
    sha = ""
    if ref:
        sha = commit_of(repo, ref) or ""
        if not sha:
            return [f"{ref!r} names no commit in {repo}"]
    if path.exists():
        jacket, problems = load_jacket(path)
        if jacket is None:
            return problems
        if jacket.stages:
            opened = ", ".join(jacket.stages)
            return [f"{path}: stage {opened} has opened, so its topology is fixed"]
        if sha and sha != jacket.ref:
            return [f"{path} records the pre-edit ref {jacket.ref}, not {sha}"]
        if scope and scope != jacket.scope:
            return [f"{path} records the scope {' '.join(jacket.scope)}"]
        jacket = replace(jacket, topology=topology)
    else:
        if not sha or not scope:
            return [
                f"{path} does not exist; a new jacket needs the pre-edit ref"
                " and the scope"
            ]
        jacket = Jacket(sha, scope, topology)
    try:
        save_jacket(path, jacket)
    except exceptions.Refused as refusal:
        return [str(refusal)]
    return []


def run_exclusion(repo: Path, run_dir: Path) -> Path | None:
    """The resolved run directory when it sits strictly inside `repo`, else None."""
    repo_resolved = repo.resolve()
    run_resolved = run_dir.resolve()
    if run_resolved != repo_resolved and run_resolved.is_relative_to(repo_resolved):
        return run_resolved
    return None


def exclude_paths(rels: Iterable[str], root: Path, exclude: Path | None) -> set[str]:
    """Return `root`-relative paths that do not resolve inside `exclude`."""
    if exclude is None:
        return set(rels)
    return {rel for rel in rels if not (root / rel).resolve().is_relative_to(exclude)}


def snapshot_manuscript(
    repo: Path, scope: tuple[str, ...], run_dir: Path, ref: str
) -> tuple[list[str], list[str]]:
    """Copy the manuscript from the checkout into `<run-dir>/manuscript/`.

    Each file in scope, walked as the gather walks it, each untracked file git
    does not ignore, and each tracked file whose bytes differ from a fresh
    checkout of `ref`, at its repo path, byte for byte. Each tracked file the
    checkout deleted is listed in `<run-dir>/manuscript-deleted.json`, so a
    worktree of `ref` with the manuscript over it and those files removed is
    the checkout as the run started, byte for byte. A manuscript already on
    disk is refused and left as it is; any other refusal leaves none.

    Returns:
        `(the repo-relative paths copied, sorted, [])`, or `([], reasons)`.
    """
    repo = repo.resolve()
    into = run_dir / MANUSCRIPT
    if into.exists() or into.is_symlink():
        return [], [f"{into} already exists; a run's manuscript is copied once"]
    rels: set[str] = set()
    problems: list[str] = []
    for target in scope:
        if can_escape(target):
            problems.append(f"{target} (not relative to the checkout)")
            continue
        found = [p.relative_to(repo).as_posix() for p in walk_files(repo / target)]
        if not found:
            problems.append(f"{target} (matched no files)")
        rels.update(found)
    untracked = git_untracked(repo)
    if untracked is None:
        problems.append(f"git could not list the untracked files in {repo}")
    if problems:
        return [], problems
    exclude_run = run_exclusion(repo, run_dir)
    untracked_kept = (
        rel
        for rel in cast(list[str], untracked)
        if not EXCLUDED_DIRS.intersection(Path(rel).parts)
    )
    rels.update(exclude_paths(untracked_kept, repo, exclude_run))
    present, deleted, problems = _differs_from_ref(
        repo, run_dir, ref, already_copied=rels
    )
    if problems:
        return [], problems
    rels.update(present)
    copied = sorted(rels)
    try:
        for rel in copied:
            (into / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(repo / rel, into / rel)
        save_json(run_dir / MANUSCRIPT_DELETED, sorted(deleted))
    except OSError as err:
        remove_tree(into, ignore_errors=True)
        return [], [f"cannot copy the manuscript into {into}: {err}"]
    return copied, []


def _differs_from_ref(
    repo: Path,
    run_dir: Path,
    ref: str,
    *,
    already_copied: Collection[str] = (),
) -> tuple[list[str], list[str], list[str]]:
    """The tracked paths whose checkout bytes differ from a checkout of `ref`.

    `ref` is checked out once, as a worktree under `run_dir` that is removed
    before this returns, and each path is compared byte for byte, so a line
    ending `core.autocrlf` or `.gitattributes` writes differently counts as a
    difference. A path tracked in `ref` or in the index is asked; one that is
    not a file in the checkout is deleted there.

    Returns:
        `(paths whose checkout file differs, paths the checkout deleted, [])`,
        each repo-relative posix, or `([], [], reasons)`.
    """
    run_dir.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="ref-", dir=run_dir))
    fresh = scratch / "ref"
    try:
        why = git_worktree_add(repo, fresh, ref)
        if why:
            return [], [], [why]
        in_ref = git_ls_files(fresh)
        in_index = git_ls_files(repo)
        if in_ref is None or in_index is None:
            return [], [], [f"git could not list the tracked files of {ref}"]
        present: list[str] = []
        deleted: list[str] = []
        for rel in sorted({*in_ref, *in_index}):
            mine = repo / rel
            if not mine.is_file():
                # A tracked directory -- a submodule -- is not a file to copy.
                if not mine.exists():
                    deleted.append(rel)
                continue
            if rel in already_copied:
                continue
            theirs = fresh / rel
            if not theirs.is_file() or not _same_bytes(mine, theirs):
                present.append(rel)
        return present, deleted, []
    except OSError as err:
        return [], [], [f"cannot compare {repo} with {ref}: {err}"]
    finally:
        git_worktree_remove(repo, fresh)
        remove_tree(scratch, ignore_errors=True)


def _same_bytes(one: Path, other: Path) -> bool:
    return one.stat().st_size == other.stat().st_size and (
        one.read_bytes() == other.read_bytes()
    )


def manuscript_deleted(run_dir: Path) -> tuple[list[str], list[str]]:
    """The tracked files the checkout had deleted when the run started.

    Returns:
        `(repo-relative paths, [])`, or `([], the reason they cannot be read)`.
    """
    path = run_dir / MANUSCRIPT_DELETED
    text, why = load_text(path)
    if text is None:
        return [], why
    try:
        value = json.loads(text)
    except ValueError:
        value = None
    if not _strings(value) or any(can_escape(rel) for rel in cast(list, value)):
        return [], [f"{path} is not a list of repo-relative paths"]
    return cast(list[str], value), []
