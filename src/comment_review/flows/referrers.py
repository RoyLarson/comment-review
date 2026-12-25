"""Stage 3, inbound: the git search behind `referrers`."""

import re
from collections.abc import Collection
from pathlib import Path
from typing import overload

from comment_review import exceptions
from comment_review.concordance.referrers import tokens_for
from comment_review.constants import without_mark
from comment_review.machine.repo import git, read_raw

#: POSIX extended regular expression metacharacters escaped in literal tokens.
_ERE_META = re.compile(r"([.^$*+?()\[\]{}|\\])")
#: Character class matching characters outside an ASCII identifier word.
_NON_WORD = "[^A-Za-z0-9_]"
#: Zero-width citation matcher for ASCII identifiers (backtick, call, attribute).
_ID_CITATION = re.compile(
    r"(?:(?<=`)(?=[A-Za-z_][A-Za-z0-9_]*`)"
    r"|(?<![A-Za-z0-9_])(?=[A-Za-z_][A-Za-z0-9_]*\()"
    r"|(?<=\.)(?=[A-Za-z_][A-Za-z0-9_]*(?![A-Za-z0-9_])))"
    r"([A-Za-z_][A-Za-z0-9_]*)"
)
#: Per-call `-e` argument length limit to stay under Windows CreateProcess caps.
_MAX_PATTERN_CHARS = 24_000


def _escape_ere(token: str) -> str:
    """Escape POSIX extended regular expression metacharacters in `token`."""
    return _ERE_META.sub(r"\\\1", token)


def _matcher(token: str) -> re.Pattern[str]:
    """Compiled regex matching citations of a non-ASCII identifier token."""
    escaped = re.escape(token)
    return re.compile(
        f"`{escaped}`|(?:^|{_NON_WORD}){escaped}\\(|\\.{escaped}(?:{_NON_WORD}|$)"
    )


def _minimal_groups(tokens: list[str]) -> tuple[list[str], dict[str, list[str]]]:
    """Group `tokens` under shortest substring representatives for `git grep`.

    If `short` is a literal substring of `token`, any line holding `token`
    already holds `short`, so `git grep` only needs to select lines matching
    the minimal set while Python attributes matches across every token.
    """
    minimal: list[str] = []
    groups: dict[str, list[str]] = {}
    for token in sorted(tokens, key=lambda t: (len(t), t)):
        owner = next((short for short in minimal if short in token), None)
        if owner is None:
            minimal.append(token)
            groups[token] = [token]
        else:
            groups[owner].append(token)
    return minimal, groups


def _chunk_tokens(tokens: list[str]) -> list[tuple[list[str], str]]:
    """Group tokens into batches within `_MAX_PATTERN_CHARS` of one `-e` union.

    Uses a single alternation per `git grep` call rather than one `-e` flag per
    token: repeated `-e` flags scale quadratically in `git grep` on real token
    sets, whereas one `-E` alternation finishes in a single pass.
    """
    minimal, groups = _minimal_groups(tokens)
    chunks: list[tuple[list[str], str]] = []
    batch: list[str] = []
    parts: list[str] = []
    size = 0
    for rep in minimal:
        escaped = _escape_ere(rep)
        piece_size = len(escaped) + (1 if parts else 0)
        if parts and size + piece_size > _MAX_PATTERN_CHARS:
            chunks.append((batch, "|".join(parts)))
            batch = []
            parts = []
            size = 0
        batch.extend(groups[rep])
        parts.append(escaped)
        size += len(escaped) + (1 if len(parts) > 1 else 0)
    if parts:
        chunks.append((batch, "|".join(parts)))
    return chunks


def _fixed_buckets(fixed_tokens: list[str]) -> dict[str, dict[str, list[str]]]:
    """Bucket minimal fixed tokens by their trailing 3-char anchor substring."""
    minimal, groups = _minimal_groups(fixed_tokens)
    buckets: dict[str, dict[str, list[str]]] = {}
    for rep in minimal:
        anchor = rep[-3:] if len(rep) >= 3 else rep
        buckets.setdefault(anchor, {})[rep] = groups[rep]
    return buckets


def harvest_tokens(
    repo: Path, under_review: Collection[str]
) -> tuple[set[str], list[str]]:
    """Collect citation tokens for `under_review` relative paths under `repo`.

    Returns `(tokens, unreadable)` where unreadable entries are formatted as
    `"<rel> (<ExceptionType>)"`; path and stem tokens are still harvested for
    unreadable files so callers can search them while reporting the gap.
    """
    all_tokens: set[str] = set()
    unreadable: list[str] = []
    for rel in sorted(under_review):
        target = repo / rel
        try:
            text = without_mark(read_raw(target))
        except exceptions.READ_ERRORS as e:
            text = ""
            unreadable.append(f"{rel} ({type(e).__name__})")
        all_tokens.update(tokens_for(Path(rel), text))
    return all_tokens, unreadable


def _search_batch(
    repo: Path, batch: list[str], union_pattern: str
) -> tuple[dict[str, set[str]] | None, str]:
    """Run one `git grep` for `batch` and attribute matched files per token.

    Omits `-o` so overlapping matches on one line (such as `run(bar())` or
    `foo.bar.baz()`) are all attributed rather than consuming each other's
    delimiter characters.
    """
    hits: dict[str, set[str]] = {token: set() for token in batch}
    try:
        got = git(
            repo,
            "grep",
            "-I",
            "--no-color",
            "--no-line-number",
            "--no-column",
            "--no-heading",
            "--no-break",
            "--null",
            "-E",
            "-e",
            union_pattern,
            "--",
            timeout=60,
        )
    except exceptions.GIT_ERRORS as e:
        return None, type(e).__name__
    if got.returncode == 1:
        return hits, ""
    if got.returncode != 0:
        return None, f"git grep exit {got.returncode}"
    ascii_ids = {t for t in batch if t.isidentifier() and t.isascii()}
    other_ids = [
        (t, _matcher(t)) for t in batch if t.isidentifier() and not t.isascii()
    ]
    fixed_buckets = _fixed_buckets([t for t in batch if not t.isidentifier()])
    for record in got.stdout.split("\n"):
        if not record:
            continue
        path, sep, line = record.partition("\0")
        if not sep:
            continue
        if ascii_ids:
            for name in _ID_CITATION.findall(line):
                if name in ascii_ids:
                    hits[name].add(path)
        for token, pattern in other_ids:
            if path not in hits[token] and token in line and pattern.search(line):
                hits[token].add(path)
        for anchor, reps in fixed_buckets.items():
            if anchor not in line:
                continue
            for rep, children in reps.items():
                if rep not in line:
                    continue
                for token in children:
                    if path not in hits[token] and token in line:
                        hits[token].add(path)
    return hits, ""


def _files_naming_many(
    repo: Path, tokens: Collection[str]
) -> tuple[dict[str, list[str]] | None, str]:
    """Search deduplicated `tokens` in batched `git grep` calls."""
    token_list = sorted(set(tokens))
    if not token_list:
        return {}, ""
    results: dict[str, list[str]] = {}
    for batch, union_pattern in _chunk_tokens(token_list):
        batch_hits, reason = _search_batch(repo, batch, union_pattern)
        if batch_hits is None:
            return None, reason
        for token, paths in batch_hits.items():
            results[token] = sorted(paths)
    return results, ""


@overload
def files_naming(repo: Path, tokens: str) -> tuple[list[str] | None, str]: ...


@overload
def files_naming(
    repo: Path, tokens: Collection[str]
) -> tuple[dict[str, list[str]] | None, str]: ...


def files_naming(
    repo: Path, tokens: str | Collection[str]
) -> tuple[list[str] | dict[str, list[str]] | None, str]:
    """Tracked files citing `tokens` as backticks, calls, attributes, or paths.

    A single `str` returns `(files, "")` or `(None, reason)`. A collection
    batches deduplicated tokens into one `git grep` invocation (split only when
    the `-e` alternation exceeds `_MAX_PATTERN_CHARS`) and returns
    `({token: files}, "")` or `(None, reason)`.

    `git grep` exits 1 for a genuine zero-match search; any other nonzero (a
    bad pathspec, a corrupt index), or a timeout, means the search never
    completed. Collapsing both into empty results reads a failed search as
    "nothing found", so None is a third state here, the same as in
    `git_ls_files`.
    """
    if isinstance(tokens, str):
        found, reason = _files_naming_many(repo, [tokens])
        if found is None:
            return None, reason
        return found[tokens], ""
    return _files_naming_many(repo, tokens)
