"""Stage 7a: the sentences a write removes that end up at no place they were sent.

On a reader-backed page, wrapped prose lines within a fragment are folded
within paragraph, heading, list, table, fence, and named field boundaries
before splitting on sentence ends. On a freeform file, comment leaders are
stripped from delimited comments and contiguous line-comment runs, and prose files
fold paragraphs, headings, and blockquotes under the same boundaries.

A removed sentence survives when it appears, whitespace-normalized, in its own
file's raw text or folded prose as written, or when a move in a closed chief
edit copy took it from its place and it appears in the file the move's
destination names. The match is at file granularity: an address holds for one
reading of a file, and the drafts are read afresh. A sentence removed any other
way -- a drop, a correct, a patch -- is listed, so the author can give it a
home.
"""

from collections.abc import Sequence
from pathlib import Path

from comment_review.binder.page import Page
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.desk.proof.mark import MoveMark
from comment_review.flows.page_for import page_of
from comment_review.flows.source import source_of
from comment_review.machine.repo import Source, git_ls_files
from comment_review.reading.addresser import cue_of, unflatten
from comment_review.reading.comment import comment_form
from comment_review.reading.diagnostics import ReadFailure
from comment_review.reading.prose import (
    fragment_paragraphs,
    freeform_paragraphs,
    normalize_prose,
    prose_sentences,
)
from comment_review.reading.series import Series


def lost_sentences(
    repo: Path, overlays: list[Path], copies: Sequence[EditCopy] = ()
) -> list[tuple[str, str]] | None:
    """Each removed sentence found neither in its own file nor where a move sent it.

    Args:
        repo: the checkout as it stands before the write.
        overlays: directories holding drafts at their repo paths. A file in
            one that the checkout does not hold is not a draft and is skipped.
        copies: the run's closed chief edit copies, read for their moves.

    Returns:
        `(path, sentence)` pairs in path order, each sentence normalized; or
        None when git cannot list the tracked files.
    """
    tracked = git_ls_files(repo)
    if tracked is None:
        return None
    written = {rel: repo / rel for rel in tracked}
    changed = []
    for overlay in overlays:
        for path in sorted(p for p in overlay.rglob("*") if p.is_file()):
            rel = path.relative_to(overlay).as_posix()
            if (repo / rel).is_file():
                written[rel] = path
                changed.append(rel)

    removed = []
    sources: dict[str, tuple[Source, str] | None] = {}
    for rel in sorted(changed):
        before = _source(repo / rel)
        after = _source(written[rel])
        sources[rel] = (
            (after, normalize_prose(after.text)) if after is not None else None
        )
        if before is None or (after is not None and before.text == after.text):
            continue
        removed.extend((rel, s) for s in _lines(repo / rel, rel, before))

    proses: dict[str, str] = {}

    def holds(rel: str, sentence: str) -> bool:
        """Whether `rel` as written holds `sentence`: raw text first, then prose.

        A file is parsed only for a sentence its raw text does not hold.
        """
        if rel not in written:
            return False
        if rel not in sources:
            got = _source(written[rel])
            sources[rel] = (got, normalize_prose(got.text)) if got else None
        held = sources[rel]
        if held is None:
            return False
        source, raw = held
        if sentence in raw:
            return True
        if rel not in proses:
            proses[rel] = "\0".join(
                normalize_prose(t) for t in _prose(written[rel], rel, source)
            )
        return sentence in proses[rel]

    moves = _moves(copies)
    return list(
        dict.fromkeys(
            (rel, s)
            for rel, s in removed
            if not holds(rel, s)
            and not any(holds(to, s) for base, to in moves.get(rel, ()) if s in base)
        )
    )


def _moves(copies: Sequence[EditCopy]) -> dict[str, list[tuple[str, str]]]:
    """Each agreed move, keyed by origin path to `(moved_prose, destination)` pairs."""
    out: dict[str, list[tuple[str, str]]] = {}
    for copy in copies:
        paths = [sheet.path for sheet in copy.sheets]
        for sheet in copy.sheets:
            for mark in sheet.marks:
                if not isinstance(mark, MoveMark):
                    continue
                origin_addr = cue_of(mark.address)
                origin = unflatten(origin_addr.path, paths)
                to = unflatten(cue_of(mark.destination).path, paths)
                if not origin or not to:
                    continue
                raw_base = mark.change
                prose_base = comment_form(
                    Path(origin), Series.of(origin_addr.cue), raw_base
                ).text
                combined = "\0".join(
                    part
                    for part in (normalize_prose(prose_base), normalize_prose(raw_base))
                    if part
                )
                out.setdefault(origin, []).append((combined, to))
    return out


def _source(path: Path) -> Source | None:
    """The file's source, or None when it does not read as text."""
    got = source_of(path)
    return None if isinstance(got, ReadFailure) else got


def _page_paragraphs(page: Page) -> list[str]:
    """Folded paragraphs across every non-empty paragraph on `page`."""
    out: list[str] = []
    for p in page.paragraphs:
        if not p.raw_text.strip():
            continue
        comment = p.comment
        if not comment.text:
            continue
        for fragment in comment.fragments:
            out.extend(fragment_paragraphs(fragment))
    return out


def _prose(path: Path, rel: str, source: Source) -> list[str]:
    """The file's prose paragraphs: folded page fragments, or freeform paragraphs."""
    page = page_of(path, rel=rel, source=source)
    if isinstance(page, Page):
        return _page_paragraphs(page)
    return freeform_paragraphs(rel, source.text)


def _lines(path: Path, rel: str, source: Source) -> list[str]:
    """The file's folded paragraphs split at sentence ends, each piece normalized."""
    page = page_of(path, rel=rel, source=source)
    if isinstance(page, Page):
        paragraphs = _page_paragraphs(page)
    else:
        paragraphs = freeform_paragraphs(rel, source.text)
    return prose_sentences(paragraphs)
