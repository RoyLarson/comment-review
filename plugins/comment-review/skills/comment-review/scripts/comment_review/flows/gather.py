"""Stage 2, gather: every page in scope, bound into one binder.

    gather(repo, targets, stage) -> Gathering
    page_in(path, repo) -> the page one file reads as, or why not
    not_gathered(handed_in, unreadable) -> text

A page is one file -- its paragraphs in order among the code they sit with --
and `flows.page_for.page_of` builds one. This walks the files in scope, builds
their pages, binds them, and names the gaps in the tree's name corpus.
The command prints and decides the exit code; nothing here does either.

!! The chain is data. `STEPS` is the sequence, each step reads and writes one
`Gathering`, and a new producer is one more element. The other half of stage
3 -- which files name the files under review -- is `flows.referrers`, run by
its own command, not a step here.

That is the whole subject: read every file in scope as a page, and bind the
pages for the agents.

! Most of a page holds no prose -- an empty `interval`, an `undocumented`
declaration, a bare `margin`. Those are addressable, so an `add` can cite the
place its missing sentence belongs in, and nobody owes them a record. Coverage
is over the paragraphs that hold prose.

**Every file handed in is gathered, or the command errors** -- a file it could
not read or parse, or a named file no reader claims, is named in `unreadable`,
and the command exits nonzero on it, because a paragraph missing from the binder
is a paragraph nobody reviews. The exception is a source file with no reader:
the binder lists it as freeform, unopened, for the reviewers to read as it
stands.
"""

import ast
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from comment_review import exceptions
from comment_review.binder.binder import Binder, bind
from comment_review.binder.page import Page
from comment_review.concordance.code_names import WALKED_TREE_ROW, no_harvester
from comment_review.constants import can_escape, without_mark
from comment_review.flows.page_for import page_of
from comment_review.flows.read_diagnostics import format_failure
from comment_review.flows.reading_context import context_for
from comment_review.flows.source import source_of
from comment_review.machine.repo import (
    EXCLUDED_DIRS,
    git_ls_files,
    relative_to,
    tracked_paths,
    walk_files,
)
from comment_review.reading.addresser import SEPARATOR
from comment_review.reading.coordinates import SourceCoordinates
from comment_review.reading.diagnostics import (
    DetachedDocumentation,
    ReadDiagnostic,
    ReadFailure,
)
from comment_review.reading.language import INSTALLED_REGISTRY


@dataclass
class Gathering:
    """One gather, at whatever step of `STEPS` it has reached.

    ! The gaps are lists of reasons, not raises. A file that cannot be read is
    named in `unreadable` and the command decides the exit code, so the emit
    refuses on one record rather than the walk raising mid-way.

    ! `binder` is set by the bind step and has no default. A gather that
    stopped at a gap before it has none, and reading it is an
    `AttributeError`, which is the honest answer; a placeholder binder would
    be one that says nothing was gathered.
    """

    repo: Path
    targets: list[Path]
    absent: bool = False
    #: the stage `stage open` built `repo` for, or "" for a plain gather
    stage: str = ""
    #: what the walk found that has a language record, or that the caller named
    files: list[Path] = field(default_factory=list)
    #: files the walk came across with no record -- reported, never refused
    no_record: list[str] = field(default_factory=list)
    #: source files with no reader, repo-relative posix, sorted, each once
    freeform: list[str] = field(default_factory=list)
    #: a file in scope that produced no page, a target that matched nothing, or a
    #: freeform file outside the repository, and why
    unreadable: list[str] = field(default_factory=list)
    #: the name corpus's unreadable or unparseable files and the walked-tree caveat
    unread: list[str] = field(default_factory=list)
    #: tracked files with no Python name harvester, repo-relative
    no_harvester: list[str] = field(default_factory=list)
    #: what a read noted without refusing the file, one printable line per
    #: warning of the read, naming its file and line; the run proceeds and the
    #: command prints them
    warnings: list[str] = field(default_factory=list)
    pages: list[Page] = field(default_factory=list)
    binder: Binder = field(init=False)


def _classify_walked(path: Path, resolved: Path, named: set[Path]) -> str:
    """Classify one walked path as `reader`, `freeform`, `named`, or `no_record`."""
    if INSTALLED_REGISTRY.for_path(path) is not None:
        return "reader"
    if INSTALLED_REGISTRY.is_freeform(path):
        return "freeform"
    if resolved in named:
        return "named"
    return "no_record"


def admitted_files_in_scope(
    repo: Path,
    scope: Sequence[str],
    *,
    exclude: Path | None = None,
) -> dict[str, Path]:
    """Map repo-relative posix paths to resolved files admitted by `gather`.

    Admits files under `scope` with an installed reader, freeform source files,
    and explicitly named files. Unrecorded files found only by walking a
    directory, paths resolving outside `repo`, and paths resolving inside
    `exclude` are skipped.
    """
    repo_resolved = repo.resolve()
    exclude_resolved = exclude.resolve() if exclude is not None else None
    targets = [repo_resolved / raw for raw in scope if not can_escape(raw)]
    by_target = {t: sorted(walk_files(t)) for t in targets}
    named = {t.resolve() for t in targets if t.is_file()}
    admitted: dict[str, Path] = {}
    for path in sorted({f for found in by_target.values() for f in found}):
        resolved = path.resolve()
        if not resolved.is_relative_to(repo_resolved):
            continue
        if exclude_resolved is not None and resolved.is_relative_to(exclude_resolved):
            continue
        if _classify_walked(path, resolved, named) != "no_record":
            admitted[_repo_relative(path, repo_resolved)] = resolved
    return admitted


def _walk(g: Gathering) -> None:
    """Which files are in scope, and which targets named nothing."""
    # Each target is walked once; the matched-nothing test below reads these lists.
    by_target = {t: sorted(walk_files(t)) for t in g.targets}
    named = {t.resolve() for t in g.targets if t.is_file()}
    freeform = set()

    # This loop tells a named file from a found one. A file the caller named is
    # refused when nothing can read it; a file the walk came across is reported
    # and skipped, because a directory holds READMEs and lockfiles and refusing
    # on those makes the form unusable. A source file with no reader is neither:
    # it is listed for the reviewers, named or found, and never opened, so a
    # binary cannot fail the gather.
    for path in sorted({f for found in by_target.values() for f in found}):
        resolved = path.resolve()
        kind = _classify_walked(path, resolved, named)
        if kind in ("reader", "named"):
            g.files.append(path)
        elif kind == "freeform":
            rel = _repo_relative(path, g.repo)
            # A page outside the repo is refused at the write; nothing writes a
            # freeform path through that check, so it is refused here. Resolved,
            # because a path relative to the cwd can read as inside the repo.
            if not resolved.is_relative_to(g.repo):
                g.unreadable.append(f"{rel} (outside the repository)")
            else:
                freeform.add(rel)
        else:
            g.no_record.append(path.as_posix())
    g.freeform = sorted(freeform)
    # A path argument that matched no file joins `unreadable`, so a typo errors
    # on the same rule every other gap does.
    g.unreadable.extend(
        f"{t.as_posix()} (matched no files)"
        for t, found in by_target.items()
        if not found
    )


def _pages(g: Gathering) -> None:
    """One page per file in scope, or the reason there is none."""
    for path in g.files:
        got = page_in(path, g.repo)
        if isinstance(got, str):
            g.unreadable.append(got)
            continue
        g.pages.append(got)
        rel = got.path
        located = [w for w in got.read.warnings if w.span is not None]
        if located:
            coordinates = SourceCoordinates(got.text)

            # The phrase is the warning's code as words, then the owner a
            # detached doc was written for.
            g.warnings.extend(
                f"warning: {rel}:{coordinates.position(w.span.start).line}:"
                f" {w.code.replace('-', ' ')}{_owner(w)}"
                for w in located
                if w.span is not None
            )


def page_in(path: Path, repo: Path) -> Page | str:
    """One file in scope read as a page, addressed against `repo`.

    Returns:
        The page, or the reason there is none as the gather prints it.
    """
    context = context_for(path)
    if isinstance(context, ReadFailure):
        return format_failure(context, path=path.as_posix())
    source = source_of(path)
    if isinstance(source, ReadFailure):
        return format_failure(source, path=path.as_posix())
    # !! Every paragraph's path is repo-relative where its file is under `repo`;
    # one outside it keeps the path as passed, which `_repo_relative` explains.
    # It is what `--repo` is for: the binder, the file lists and every citation
    # a reviewer writes all resolve against that root, so a paragraph carrying
    # an absolute path is a paragraph no consumer can place: joined to another
    # root, an absolute right-hand side wins, and a write lands on the source
    # file.
    rel = _repo_relative(path, repo)
    # !! A path holding the separator cannot be addressed, so it is a gap and not
    # a paragraph with a broken name. `flatten` joins segments on `:`, which
    # Windows forbids in a filename; POSIX forbids only `/` and NUL, so a POSIX
    # checkout can hold `a:b.py`, whose address would be the address of `a/b.py`.
    #
    # ! It reads the repo-relative path, which is the one addressed. The absolute
    # path holds a colon on every Windows run -- the drive letter -- so checking
    # `path` here refuses the whole tree.
    if SEPARATOR in rel:
        return f"{rel} (a path may not hold '{SEPARATOR}')"
    # ! The repo-relative path goes in, so the page comes back addressed against
    # the root every citation resolves to.
    got = page_of(path, rel=rel, source=source, reading_context=context)
    if isinstance(got, ReadFailure):
        return format_failure(got, path=rel)
    return got


def _owner(warning: ReadDiagnostic) -> str:
    """The owner a detached doc was written for, as the warning line ends it."""
    if not isinstance(warning, DetachedDocumentation):
        return ""
    if warning.owner_line is None:
        return " (owner: module)"
    return f" (owner on line {warning.owner_line})"


def _name_gaps(g: Gathering) -> None:
    """The rows naming every gap in the tree's name corpus."""
    rels = git_ls_files(g.repo)
    g.unread, g.no_harvester = _name_corpus(g.repo, tracked_paths(g.repo, rels))


def _name_corpus(repo: Path, tracked: set[Path] | None) -> tuple[list[str], list[str]]:
    """Check Python files parse and collect repo-relative corpus gap rows.

    Tracked files only, when git can say which. A vendored, generated or
    gitignored tree under the repo root would otherwise skew the gap lists.

    Args:
        repo: the root to scan.
        tracked: absolute paths git reports as tracked, or None when git could
            not answer -- then the whole tree is walked and a gap row says so.

    Returns:
        `(unread, unharvested)`: `unread` holds `WALKED_TREE_ROW` when
        `tracked` is None plus Python files that could not be read or parsed;
        `unharvested` holds `no_harvester` rows for files with no Python
        harvester. Every file path in both lists is repo-relative.
    """
    root = repo.resolve()
    unread = [WALKED_TREE_ROW] if tracked is None else []
    unharvested: list[str] = []
    candidates = (
        (
            path
            for path in sorted(tracked)
            if path.is_file()
            and path.is_relative_to(root)
            and not EXCLUDED_DIRS.intersection(path.relative_to(root).parts)
        )
        if tracked is not None
        else walk_files(root)
    )
    for path in candidates:
        rel = _repo_relative(path, root)
        gap = no_harvester(Path(rel))
        if gap is not None:
            unharvested.append(gap)
            continue
        try:
            text = without_mark(path.read_text(encoding="utf-8"))
            ast.parse(text)
        except exceptions.PARSE_ERRORS as e:
            unread.append(f"{rel} ({type(e).__name__})")
    return unread, unharvested


def _bind(g: Gathering) -> None:
    """The binder, with the root it was read from stated relative to the cwd."""
    # !! Relative to `Path.cwd()`. `str(repo)` on the resolved path would put
    # a native absolute path -- `C:\\Users\\<name>\\projects\\...` on Windows --
    # into an artifact that is handed to agents and kept as evidence, beside
    # `pages[].path` values that are repo-relative posix, written by
    # `_repo_relative` below.
    #
    # ! `machine.repo.relative_to` owns the two cases this line must not
    # carry: the `..` walk to a stage root outside the checkout, and two
    # different drives, where no relative path exists at all.
    root = relative_to(g.repo, Path.cwd()).as_posix()
    read_from: dict = {"root": root}
    if g.stage:
        read_from["stage"] = g.stage
    g.binder = bind(
        g.pages,
        read_from=read_from,
        absent=g.absent,
        freeform=tuple(g.freeform),
    )


#: The chain, in the order it runs. Each step reads the `Gathering` the steps
#: before it filled and writes its own fields; a new producer is a new element.
#: A step that names a gap in `unreadable` is the last one that runs.
STEPS: tuple[Callable[[Gathering], None], ...] = (_walk, _pages, _bind, _name_gaps)


def gather(
    repo: Path,
    targets: list[Path],
    absent: bool = False,
    stage: str = "",
) -> Gathering:
    """Every page under `targets`, bound, with the gaps named.

    Args:
        repo: the root every citation resolves against, resolved.
        targets: the files and directories in scope, as the caller spelled them.
        absent: carry the empty places too -- see the command's
            `--include-absent`.
        stage: the stage `repo` was built for, stamped into `read_from`;
            "" stamps none.

    Returns:
        The `Gathering` the steps wrote to, up to the first that named a gap
        in `unreadable`. `binder` is set when no step did.
    """
    g = Gathering(repo, targets, absent, stage)
    for step in STEPS:
        step(g)
        if g.unreadable:
            break
    return g


def _repo_relative(path: Path, repo: Path) -> str:
    """`path` as `repo` sees it: posix and relative where it is under `repo`.

    Args:
        path: the file gathered.
        repo: the root every citation resolves against.

    Returns:
        The posix path relative to `repo`. A file not under `repo` keeps the
        path as it was passed, unresolved -- the command joins each argument to
        the resolved repo, so `--repo /r ../other/x.py` records `/r/../other/x.py`.
        There is no relative-to-`repo` form of such a file and inventing one with
        `..` would hand a consumer a path that escapes the root it was given, so
        it is passed through and the consumers refuse it: `flows/proof_setter.py`
        writes nothing for a page path that is not relative to the repository.
    """
    try:
        return path.resolve().relative_to(repo).as_posix()
    except ValueError:
        return path.as_posix()


def not_gathered(handed_in: int, unreadable: list[str]) -> str:
    """The refusal, worded once."""
    listed = "\n".join(f"    {u}" for u in unreadable)
    return (
        f"NOT GATHERED -- these are gaps, not passes:\n{listed}\n"
        f"ERROR: {len(unreadable)} of {handed_in} files handed in were not"
        " gathered. Every file is gathered or this errors."
    )
