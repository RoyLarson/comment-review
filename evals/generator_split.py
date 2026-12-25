"""Split a corpus's comment and docstring counts by commit authorship.

    uv run python evals/generator_split.py <corpus-dir> [paths...]

The corpus set was built around curation level -- a heavily reviewed project
should carry fewer defects per paragraph than a solo one. That is probably the
wrong variable. The reference corpus's profile (87 of 303 paragraphs over a
six-line cap, an 85-line comment run) does not appear in an older project by
the same author, which points at the generator rather than at the author or the
review culture.

This measures that directly, and inside one repository, so author, domain,
reviewer and house style are all held constant. The only thing that varies is
whether the commit introducing a line carries an assistant trailer.

! It is a correlation over commits, not an experiment. A trailer says an
assistant was involved, not that it wrote the prose; a human may have edited it
afterwards, and a paragraph's lines can come from several commits. `mixed`
paragraphs are reported separately rather than forced into a bucket, and the
line counts are printed so a lopsided split is visible rather than averaged
away.
"""

import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from comment_review.binder.page import Page  # noqa: E402
from comment_review.constants import utf8_console  # noqa: E402
from comment_review.flows.page_for import page_of  # noqa: E402
from comment_review.machine.repo import walk_files  # noqa: E402
from comment_review.reading.language import INSTALLED_REGISTRY  # noqa: E402
from comment_review.reading.paragraph import Paragraph  # noqa: E402
from comment_review.reading.series import Kind  # noqa: E402

# `Co-Authored-By: Claude`, `Assisted-by: ...`, `Generated with ...`. Broad on
# purpose: a false positive dilutes the contrast and understates the effect,
# which is the safe direction for a claim like this one.
#
# !! Two shapes, because they are punctuated differently. A trailer is
# `Key: value` at the start of a line. The footer is a sentence with no colon
# and no line start to anchor to -- an emoji, then
# `Generated with [Claude Code](...)`, and an emoji is not `\s`. One pattern
# demanding both `^\s*` and `\s*:` matched only the trailer, so a commit
# carrying just the footer was filed under `human` -- biasing the split
# against the very effect this module measures. Measured 2026-08-17: both real
# footer forms returned False.
# !! A leading boundary too. With `\b` only on the right, `ai` matched the tail
# of ordinary words: `Co-authored-by: Priya Desai` and `Nikolai Petrov` both
# read as assisted, filing a human co-author's whole commit under `assisted` and
# moving its paragraphs out of `human`. The split then reports an authorship
# effect the data does not contain -- which is the one failure this module
# cannot tolerate, since the effect is the whole measurement.
#
# ! False positives over-matching a tool name only dilute the contrast; matching
# a person moves real human prose into the other bucket and manufactures the
# result.
TOOLS = r"(?<![A-Za-z])(claude|copilot|gpt|codex|cursor|gemini|llm|ai)\b"
ASSISTED = re.compile(
    r"(?im)^\s*(co-authored-by|assisted-by)\s*:.*"
    + TOOLS
    + r"|generated[- ]with\b.*"
    + TOOLS
)


def git(repo: Path, *args: str) -> str:
    """Run git in `repo` with quotePath disabled and return stdout, or ""."""
    r = subprocess.run(
        ["git", "-c", "core.quotePath=false", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return r.stdout if r.returncode == 0 else ""


def line_authors(repo: Path, path: str) -> dict[int, str]:
    """Line number -> commit sha, from one blame pass over the whole file."""
    out: dict[int, str] = {}
    blame = git(repo, "blame", "--porcelain", "--", path)
    for chunk in blame.splitlines():
        m = re.match(r"^([0-9a-f]{40}) \d+ (\d+) ?(\d+)?$", chunk)
        if m:
            sha, start, n = m.group(1), int(m.group(2)), int(m.group(3) or 1)
            for i in range(start, start + n):
                out[i] = sha
    return out


def assisted_shas(repo: Path, shas: set[str]) -> set[str]:
    """Which of these commits carry an assistant trailer."""
    if not shas:
        return set()
    hits: set[str] = set()
    for sha in shas:
        if ASSISTED.search(git(repo, "log", "-1", "--format=%B", sha)):
            hits.add(sha)
    return hits


def _bucket_for(shas: list[str], aid: set[str]) -> str:
    """Classify one paragraph from the commit SHAs of its lines."""
    if not shas:
        return "unknown"
    assisted = sum(1 for sha in shas if sha in aid)
    if assisted == len(shas):
        return "assisted"
    if assisted == 0:
        return "human"
    return "mixed"


def main() -> int:
    """Split the corpus's paragraphs by the authorship of the commits behind them."""
    utf8_console()
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    repo = Path(sys.argv[1]).resolve()
    # Targets are relative to the corpus, not to the cwd you invoked from --
    # the corpus is the subject and the caller is somewhere else entirely.
    targets = [repo / p for p in sys.argv[2:]] or [repo]

    files = sorted(
        {
            f
            for t in targets
            for f in walk_files(t)
            if INSTALLED_REGISTRY.for_path(f) is not None
        }
    )

    pending: list[tuple[str, Paragraph, list[int]]] = []
    unparsed: list[str] = []
    all_shas: set[str] = set()
    per_file: dict[str, dict[int, str]] = {}

    for f in files:
        resolved = f.resolve()
        rel = (
            resolved.relative_to(repo).as_posix()
            if resolved.is_relative_to(repo)
            else f.as_posix()
        )
        page = page_of(f, rel=rel)
        if not isinstance(page, Page):
            # A file this repo's own reader refuses is a gap in the split,
            # not a crash in it.
            unparsed.append(rel)
            continue
        per_file[rel] = line_authors(repo, rel)
        all_shas.update(per_file[rel].values())
        non_comment_lines = {
            line
            for p in page.paragraphs
            if (p.kind == Kind.DOCSTRING or Kind.holds_no_prose(p.kind))
            and p.original_start is not None
            and p.original_end is not None
            for line in range(p.original_start, p.original_end + 1)
        }
        for paragraph in page.paragraphs:
            if Kind.holds_no_prose(paragraph.kind) or not paragraph.text.strip():
                continue
            lines = (
                [
                    n
                    for n in range(paragraph.start, paragraph.end + 1)
                    if n not in non_comment_lines
                ]
                if paragraph.kind == Kind.COMMENT
                else list(range(paragraph.start, paragraph.end + 1))
            )
            pending.append((rel, paragraph, lines))

    # ! A shallow clone silently corrupts this. Blame attributes every line
    # older than the horizon to the graft commit, so one sha swallows most of
    # the file and the split measures clone depth instead of authorship.
    # !! Ask git rather than building `repo/.git/shallow`: a `local` corpus is
    # a linked worktree where `.git` is a file, and `--git-common-dir` locates
    # the common dir that holds `shallow` (resolved against `repo` when git
    # answers relative `.git`).
    common = git(repo, "rev-parse", "--git-common-dir").strip() or ".git"
    gitdir = Path(common) if Path(common).is_absolute() else repo / common
    shallow = gitdir / "shallow"
    grafts = (
        set(shallow.read_text(encoding="utf-8").split()) if shallow.exists() else set()
    )
    if grafts:
        swallowed = sum(1 for m in per_file.values() for s in m.values() if s in grafts)
        total_lines = sum(len(m) for m in per_file.values()) or 1
        pct = 100 * swallowed / total_lines
        print(
            f"! shallow clone: {pct:.0f}% of blamed lines land on a graft commit.\n"
            f"  Authorship is unknowable beyond the horizon; this split is invalid.\n"
            f"  Refetch with depth = 0 in corpora.toml.\n"
        )
        if pct > 10:
            return 2

    aid = assisted_shas(repo, all_shas)
    buckets: dict[str, list[Paragraph]] = defaultdict(list)
    for rel, paragraph, lines in pending:
        blame = per_file.get(rel, {})
        got = [blame[i] for i in lines if i in blame]
        buckets[_bucket_for(got, aid)].append(paragraph)

    if unparsed:
        print(f"! {len(unparsed)} files could not be paged:")
        for name in unparsed[:5]:
            print(f"    {name}")
        if len(unparsed) > 5:
            print(f"    ... and {len(unparsed) - 5} more")
        print()

    total_commits = len(all_shas)
    print(f"{repo.name}: {len(files)} files, {total_commits} commits touching them")
    print(f"  {len(aid)} of {total_commits} carry an assistant trailer\n")

    print(f"{'bucket':10s} {'paragraphs':>10s} {'mean L':>7s} {'>6L':>6s} {'>6L%':>6s}")
    for key in ("human", "assisted", "mixed", "unknown"):
        bs = buckets.get(key) or []
        if not bs:
            continue
        n = len(bs)
        over = sum(1 for b in bs if b.kind == Kind.COMMENT and b.lines > 6)
        mean = sum(b.lines for b in bs) / n
        print(f"{key:10s} {n:10d} {mean:7.1f} {over:6d} {100 * over / n:5.1f}%")

    print(
        "\n! A trailer means an assistant was involved in the commit, not that it\n"
        "  wrote the prose. `mixed` paragraphs straddle both and are not forced\n"
        "  into a bucket. Read this as a correlation worth following, not a\n"
        "  result."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
