"""Stage 7a: the sentences a write removes that end up at no place they were sent.

On a reader-backed page, wrapped prose lines within a fragment are folded
within paragraph, heading, list, table, fence, and named field boundaries
before splitting on sentence ends. On a freeform file, comment leaders are
stripped from delimited comments and contiguous line-comment runs, and prose files
fold paragraphs, headings, and blockquotes under the same boundaries.

On a reader-backed page, a removed sentence survives only when it appears at
the paragraph's corresponding cue on the draft page or at the destination cue
of an agreed move in a closed chief edit copy whose origin matches that cue and
whose moved text carries the sentence. On a freeform file, in-file survival is
checked against the file's raw text or folded prose, and cross-file `moved_to`
survival requires the sentence in the moved origin comment block (or whole
origin file when no line number is available) and in each subsequent hop's
moved origin comment block. A sentence removed any other way is listed, so the
author can give it a home.
"""

from collections.abc import Sequence
from pathlib import Path

from comment_review.binder.page import Page
from comment_review.desk.collator import cite_address
from comment_review.desk.proof.chief_copy import ChiefCopy
from comment_review.desk.proof.freeform import FreeformDecisions, parse_freeform_at
from comment_review.flows.jacket import MANUSCRIPT
from comment_review.flows.on_the_page import real_path
from comment_review.flows.page_for import page_of
from comment_review.flows.read_diagnostics import format_failure
from comment_review.flows.source import source_of
from comment_review.flows.stage import freeform_snapshot_dir
from comment_review.machine.repo import Source as FileSource
from comment_review.reading.addresser import cue_of, unflatten
from comment_review.reading.comment import comment_form
from comment_review.reading.diagnostics import ReadFailure
from comment_review.reading.paragraph import Paragraph
from comment_review.reading.prose import (
    fragment_paragraphs,
    freeform_comment_block_at,
    freeform_paragraphs,
    join_normalized_paragraphs,
    normalize_prose,
    prose_sentences,
)
from comment_review.reading.series import Series


class UnreadableOverlay(Exception):
    """An overlay holds a file absent from `repo` or an unreadable draft page."""

    def __init__(self, reasons: list[str]) -> None:
        """Hold every offending overlay entry and summarize in the message."""
        super().__init__("; ".join(reasons))
        self.reasons = reasons


def lost_sentences(
    repo: Path,
    overlays: list[Path],
    copies: Sequence[ChiefCopy] = (),
    freeform_decisions: Sequence[FreeformDecisions] = (),
    run_dir: Path | None = None,
) -> list[tuple[str, str]]:
    """Each removed sentence found neither at its own cue nor where a move sent it.

    Args:
        repo: the checkout as it stands before the write.
        overlays: directories holding draft pages at their repo paths. Any file
            not matching a real file inside `repo`, or any reader-backed draft
            that fails to read or parse, raises `UnreadableOverlay`.
        copies: the run's closed post-fold `ChiefCopy`s, read for their moves.
        freeform_decisions: closed `FreeformDecisions` records, read for
            `moved_to` relocations out of freeform files.
        run_dir: optional run directory holding `manuscript/` and
            `freeform/snapshots/<stage>/` for per-stage freeform origin reads.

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

    source_results: dict[tuple[str, Path], tuple[FileSource, str] | ReadFailure] = {}
    page_results: dict[tuple[str, Path], Page | ReadFailure] = {}
    cue_maps: dict[tuple[str, Path], dict[str, Paragraph]] = {}
    cue_raw: dict[tuple[str, Path, str], str] = {}
    cue_prose: dict[tuple[str, Path, str], str] = {}
    file_prose: dict[tuple[str, Path], str] = {}

    def get_source_result(rel: str, path: Path) -> tuple[FileSource, str] | ReadFailure:
        key = (rel, path)
        if key not in source_results:
            got = source_of(path)
            source_results[key] = (
                got
                if isinstance(got, ReadFailure)
                else (got, normalize_prose(got.text))
            )
        return source_results[key]

    def get_source(rel: str, path: Path) -> tuple[FileSource, str] | None:
        got = get_source_result(rel, path)
        return None if isinstance(got, ReadFailure) else got

    def get_page_result(rel: str, path: Path) -> Page | ReadFailure:
        key = (rel, path)
        if key not in page_results:
            held = get_source_result(rel, path)
            if isinstance(held, ReadFailure):
                page_results[key] = held
            else:
                page_results[key] = page_of(path, rel=rel, source=held[0])
        return page_results[key]

    def get_page(rel: str, path: Path) -> Page | None:
        got = get_page_result(rel, path)
        return got if isinstance(got, Page) else None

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

    dest_paths: dict[str, Path | None] = {}

    def destination_path(dest_rel: str) -> Path | None:
        if dest_rel not in dest_paths:
            path = written.get(dest_rel)
            if path is None:
                candidate = (repo_resolved / dest_rel).resolve()
                path = (
                    candidate
                    if candidate.is_relative_to(repo_resolved) and candidate.is_file()
                    else None
                )
            dest_paths[dest_rel] = path
        return dest_paths[dest_rel]

    def destination_holds(dest_rel: str, dest_cue: str, sentence: str) -> bool:
        path = destination_path(dest_rel)
        if path is None:
            return False
        if dest_cue:
            return holds_at_cue(dest_rel, path, dest_cue, sentence)
        return holds_in_file(dest_rel, path, sentence)

    moves = _moves(copies)
    known_paths = sorted(
        {*written, *(sheet.path for copy in copies for sheet in copy.sheets)}
    )
    stage_order = [copy.stage for copy in copies]
    freeform_moves = _freeform_moves(
        freeform_decisions,
        known_paths,
        repo_resolved=repo_resolved,
        run_dir=run_dir,
        stage_order=stage_order,
    )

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

    def survives_freeform_move(origin_rel: str, sentence: str) -> bool:
        stack = [origin_rel]
        visited = {origin_rel}
        while stack:
            cur_rel = stack.pop()
            for base, dest_rel, dest_cue in freeform_moves.get(cur_rel, ()):
                if sentence not in base:
                    continue
                if dest_cue:
                    if destination_holds(dest_rel, dest_cue, sentence):
                        return True
                    if survives_move(dest_rel, dest_cue, sentence):
                        return True
                else:
                    if destination_holds(dest_rel, "", sentence):
                        return True
                    if dest_rel not in visited:
                        visited.add(dest_rel)
                        stack.append(dest_rel)
        return False

    lost: list[tuple[str, str]] = []
    bad_drafts: list[str] = []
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
        if before_cues is not None and after_cues is None:
            failure = get_page_result(rel, after_path)
            detail = (
                format_failure(failure, path=rel)
                if isinstance(failure, ReadFailure)
                else "could not parse draft page"
            )
            bad_drafts.append(f"{after_path}: {detail}")
            continue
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
                if holds_in_file(rel, after_path, sentence):
                    continue
                if before_page is None and survives_freeform_move(rel, sentence):
                    continue
                lost.append((rel, sentence))
    if bad_drafts:
        raise UnreadableOverlay(bad_drafts)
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


def _pre_stage_freeform_text(
    rel: str,
    stage_name: str,
    stage_order: Sequence[str],
    seen_stages: Sequence[str],
    run_dir: Path | None,
    repo_resolved: Path,
) -> str | None:
    """Read `rel` from the stage's prior snapshot, manuscript, or `repo`."""
    roots: list[Path] = []
    if run_dir is not None:
        run_resolved = run_dir.resolve()
        prior: list[str] = (
            list(reversed(stage_order[: stage_order.index(stage_name)]))
            if stage_name in stage_order
            else list(reversed(seen_stages))
        )
        roots.extend(
            freeform_snapshot_dir(run_resolved, prev_stage) for prev_stage in prior
        )
        roots.append(run_resolved / MANUSCRIPT)
    roots.append(repo_resolved)
    for raw_root in roots:
        base = raw_root.resolve()
        candidate = (base / rel).resolve()
        if candidate.is_relative_to(base) and candidate.is_file():
            got = _source(candidate)
            return got.text if got is not None else None
    return None


def _freeform_moves(
    decisions_list: Sequence[FreeformDecisions],
    known_paths: Sequence[str],
    *,
    repo_resolved: Path,
    run_dir: Path | None = None,
    stage_order: Sequence[str] = (),
) -> dict[str, list[tuple[str, str, str]]]:
    """Freeform `moved_to` relocations keyed by origin path to `(base, dest, cue)`."""
    known_list = list(known_paths)
    out: dict[str, list[tuple[str, str, str]]] = {}
    text_cache: dict[tuple[str, str], str | None] = {}
    base_cache: dict[tuple[str, str, int | None], str] = {}
    seen_stages: list[str] = []
    for record in decisions_list:
        for decision in record.decisions:
            dest = decision.moved_to
            if not dest:
                continue
            origin_spec = (
                decision.moved_from
                if decision.instruction == "add" and decision.moved_from
                else decision.at
            )
            locator = parse_freeform_at(origin_spec)
            if locator is not None:
                origin_rel, origin_line = locator
            else:
                origin_rel, origin_line = decision.path, None
            base_key = (record.stage, origin_rel, origin_line)
            if base_key not in base_cache:
                text_key = (record.stage, origin_rel)
                if text_key not in text_cache:
                    text_cache[text_key] = _pre_stage_freeform_text(
                        origin_rel,
                        record.stage,
                        stage_order,
                        seen_stages,
                        run_dir,
                        repo_resolved,
                    )
                origin_text = text_cache[text_key]
                base_cache[base_key] = (
                    ""
                    if origin_text is None
                    else (
                        freeform_comment_block_at(origin_rel, origin_text, origin_line)
                        if origin_line is not None
                        else join_normalized_paragraphs(
                            freeform_paragraphs(origin_rel, origin_text)
                        )
                    )
                )
            base = base_cache[base_key]
            if not base:
                continue
            parsed_line = parse_freeform_at(dest)
            if parsed_line is not None:
                out.setdefault(origin_rel, []).append((base, parsed_line[0], ""))
                continue
            addr = cite_address(dest)
            if addr is not None:
                real = real_path(addr[0], known_list)
                out.setdefault(origin_rel, []).append((base, real, addr[1]))
                continue
            out.setdefault(origin_rel, []).append((base, dest, ""))
        seen_stages.append(record.stage)
    return out


def _source(path: Path) -> FileSource | None:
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
