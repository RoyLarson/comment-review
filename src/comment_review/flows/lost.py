"""Stage 7a: the sentences a write removes that end up at no place they were sent.

On a reader-backed page, wrapped prose lines within a fragment are folded
within paragraph, heading, list, table, fence, and named field boundaries
before splitting on sentence ends. On a freeform file, comment leaders are
stripped from delimited comments and contiguous line-comment runs, and prose files
fold paragraphs, headings, and blockquotes under the same boundaries.

On a reader-backed page, a removed sentence survives only when it appears at
the paragraph's corresponding cue on the draft page or at the destination cue
of an agreed move in a closed chief edit copy whose origin matches that cue and
whose moved text carries the sentence. On a freeform file, survival is checked
against the file's raw text or folded prose. A sentence removed any other way
is listed, so the author can give it a home.
"""

from collections.abc import Sequence
from pathlib import Path

from comment_review.binder.page import Page
from comment_review.desk.proof.chief_copy import ChiefCopy
from comment_review.flows.page_for import page_of
from comment_review.flows.source import source_of
from comment_review.machine.repo import Source
from comment_review.reading.addresser import cue_of, unflatten
from comment_review.reading.comment import comment_form
from comment_review.reading.diagnostics import ReadFailure
from comment_review.reading.paragraph import Paragraph
from comment_review.reading.prose import (
    fragment_paragraphs,
    freeform_paragraphs,
    normalize_prose,
    prose_sentences,
)
from comment_review.reading.series import Series


class UnreadableOverlay(Exception):
    """An overlay holds a file that does not exist as a file in `repo`."""

    def __init__(self, reasons: list[str]) -> None:
        """Hold every offending overlay entry and summarize in the message."""
        super().__init__("; ".join(reasons))
        self.reasons = reasons


def lost_sentences(
    repo: Path, overlays: list[Path], copies: Sequence[ChiefCopy] = ()
) -> list[tuple[str, str]]:
    """Each removed sentence found neither at its own cue nor where a move sent it.

    Args:
        repo: the checkout as it stands before the write.
        overlays: directories holding draft pages at their repo paths. Any file
            not matching a real file inside `repo` raises `UnreadableOverlay`.
        copies: the run's closed post-fold `ChiefCopy`s, read for their moves.

    Returns:
        `(path, sentence)` pairs in path order, each sentence normalized.
    """
    repo_resolved = repo.resolve()
    written: dict[str, Path] = {}
    bad_overlay: list[str] = []
    for overlay in overlays:
        for path in sorted(p for p in overlay.rglob("*") if p.is_file()):
            rel = path.relative_to(overlay).as_posix()
            target = (repo_resolved / rel).resolve()
            if not target.is_relative_to(repo_resolved) or not target.is_file():
                bad_overlay.append(
                    f"{overlay}: {rel} is not a file in {repo} -- pass"
                    " <bundle>/pages rather than the proof bundle root"
                )
                continue
            written[rel] = path
    if bad_overlay:
        raise UnreadableOverlay(bad_overlay)

    sources: dict[tuple[str, Path], tuple[Source, str] | None] = {}
    pages: dict[tuple[str, Path], Page | None] = {}
    cue_maps: dict[tuple[str, Path], dict[str, Paragraph]] = {}
    cue_raw: dict[tuple[str, Path, str], str] = {}
    cue_prose: dict[tuple[str, Path, str], str] = {}
    file_prose: dict[tuple[str, Path], str] = {}

    def get_source(rel: str, path: Path) -> tuple[Source, str] | None:
        key = (rel, path)
        if key not in sources:
            got = _source(path)
            sources[key] = (got, normalize_prose(got.text)) if got is not None else None
        return sources[key]

    def get_page(rel: str, path: Path) -> Page | None:
        key = (rel, path)
        if key not in pages:
            held = get_source(rel, path)
            if held is None:
                pages[key] = None
            else:
                got = page_of(path, rel=rel, source=held[0])
                pages[key] = got if isinstance(got, Page) else None
        return pages[key]

    def get_cue_map(rel: str, path: Path) -> dict[str, Paragraph] | None:
        page = get_page(rel, path)
        if page is None:
            return None
        key = (rel, path)
        if key not in cue_maps:
            cue_maps[key] = {
                cue_of(p.address).cue: p for p in page.paragraphs if p.address
            }
        return cue_maps[key]

    def holds_in_file(rel: str, path: Path, sentence: str) -> bool:
        held = get_source(rel, path)
        if held is None:
            return False
        source, raw = held
        if sentence in raw:
            return True
        key = (rel, path)
        if key not in file_prose:
            page = get_page(rel, path)
            paragraphs = (
                _page_paragraphs(page)
                if page is not None
                else freeform_paragraphs(rel, source.text)
            )
            file_prose[key] = "\0".join(normalize_prose(t) for t in paragraphs)
        return sentence in file_prose[key]

    def holds_at_cue(rel: str, path: Path, cue: str, sentence: str) -> bool:
        by_cue = get_cue_map(rel, path)
        if by_cue is None:
            return holds_in_file(rel, path, sentence)
        paragraph = by_cue.get(cue)
        if paragraph is None or not paragraph.raw_text.strip():
            return False
        key = (rel, path, cue)
        if key not in cue_raw:
            cue_raw[key] = normalize_prose(paragraph.raw_text)
        if sentence in cue_raw[key]:
            return True
        if key not in cue_prose:
            cue_prose[key] = "\0".join(
                normalize_prose(t) for t in _paragraph_paragraphs(paragraph)
            )
        return sentence in cue_prose[key]

    def destination_holds(dest_rel: str, dest_cue: str, sentence: str) -> bool:
        path = written.get(dest_rel)
        if path is None:
            candidate = (repo_resolved / dest_rel).resolve()
            if not candidate.is_relative_to(repo_resolved) or not candidate.is_file():
                return False
            path = candidate
        return holds_at_cue(dest_rel, path, dest_cue, sentence)

    moves = _moves(copies)

    def survives_move(origin_rel: str, origin_cue: str, sentence: str) -> bool:
        stack = [(origin_rel, origin_cue)]
        visited = {(origin_rel, origin_cue)}
        while stack:
            cur_rel, cur_cue = stack.pop()
            for base, dest_rel, dest_cue in moves.get((cur_rel, cur_cue), ()):
                if sentence not in base:
                    continue
                if destination_holds(dest_rel, dest_cue, sentence):
                    return True
                nxt = (dest_rel, dest_cue)
                if nxt not in visited:
                    visited.add(nxt)
                    stack.append(nxt)
        return False

    lost: list[tuple[str, str]] = []
    for rel in sorted(written):
        before_path = repo_resolved / rel
        after_path = written[rel]
        before_held = get_source(rel, before_path)
        after_held = get_source(rel, after_path)
        if before_held is None or (
            after_held is not None and before_held[0].text == after_held[0].text
        ):
            continue
        before_cues = get_cue_map(rel, before_path)
        after_cues = get_cue_map(rel, after_path)
        if before_cues is not None and after_cues is not None:
            for cue, paragraph in before_cues.items():
                if not paragraph.raw_text.strip():
                    continue
                after_paragraph = after_cues.get(cue)
                if (
                    after_paragraph is not None
                    and after_paragraph.raw_text == paragraph.raw_text
                ):
                    continue
                for sentence in prose_sentences(_paragraph_paragraphs(paragraph)):
                    if holds_at_cue(rel, after_path, cue, sentence):
                        continue
                    if survives_move(rel, cue, sentence):
                        continue
                    lost.append((rel, sentence))
        else:
            before_page = get_page(rel, before_path)
            before_paragraphs = (
                _page_paragraphs(before_page)
                if before_page is not None
                else freeform_paragraphs(rel, before_held[0].text)
            )
            for sentence in prose_sentences(before_paragraphs):
                if not holds_in_file(rel, after_path, sentence):
                    lost.append((rel, sentence))
    return list(dict.fromkeys(lost))


def _moves(
    copies: Sequence[ChiefCopy],
) -> dict[tuple[str, str], list[tuple[str, str, str]]]:
    """Agreed moves keyed by `(origin_path, origin_cue)` to destination tuples."""
    out: dict[tuple[str, str], list[tuple[str, str, str]]] = {}
    for copy in copies:
        paths = [sheet.path for sheet in copy.sheets]
        for move in copy.moves:
            origin_addr = cue_of(move.origin)
            dest_addr = cue_of(move.destination)
            origin = unflatten(origin_addr.path, paths)
            to = unflatten(dest_addr.path, paths)
            if not origin or not to:
                continue
            raw_base = move.snippet
            prose_base = comment_form(
                Path(origin), Series.of(origin_addr.cue), raw_base
            ).text
            combined = "\0".join(
                part
                for part in (normalize_prose(prose_base), normalize_prose(raw_base))
                if part
            )
            out.setdefault((origin, origin_addr.cue), []).append(
                (combined, to, dest_addr.cue)
            )
    return out


def _source(path: Path) -> Source | None:
    """The file's source, or None when it does not read as text."""
    got = source_of(path)
    return None if isinstance(got, ReadFailure) else got


def _paragraph_paragraphs(paragraph: Paragraph) -> list[str]:
    """Folded prose paragraphs inside one non-empty `Paragraph`."""
    if not paragraph.raw_text.strip():
        return []
    comment = paragraph.comment
    if not comment.text:
        return []
    out: list[str] = []
    for fragment in comment.fragments:
        out.extend(fragment_paragraphs(fragment))
    return out


def _page_paragraphs(page: Page) -> list[str]:
    """Folded paragraphs across every non-empty paragraph on `page`."""
    out: list[str] = []
    for paragraph in page.paragraphs:
        out.extend(_paragraph_paragraphs(paragraph))
    return out
