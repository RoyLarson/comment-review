"""Comparison views written beside the drafted pages in `proof`'s `--out`.

    save_copy(out, transcription)    `.diff` (DiffMark and pending human queries)
                                     and `.diff3` (multi-mark compositions)
    save_docket(out, docket, repo)   `.diff` (DiffMark) for each changed place
    save_replay(out, repo, views)    `.diff` (initial base to final text) and
                                     `.diff3` (composed places) across stages

Each view is written beside its drafted source page at `<out>/<rel>.diff` and
`<out>/<rel>.diff3`, after `revise.pull` or stage replay has succeeded, never
inside `flows.revise.pull`.
"""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

from comment_review import differences
from comment_review.binder.page import Page
from comment_review.desk.evaluate.passes import proposing
from comment_review.desk.marks.table import INSTRUCTIONS
from comment_review.desk.proof.chief_copy import ChiefPlace, PlaceOutcome
from comment_review.desk.proof.place import Place
from comment_review.docket.docket import Docket
from comment_review.flows.human import (
    CodeConcernPrompt,
    HumanPrompt,
    RoleQuestion,
)
from comment_review.flows.on_the_page import real_path
from comment_review.flows.page_for import page_of
from comment_review.flows.read_diagnostics import format_failure
from comment_review.flows.transcribe import CopyTranscription, cue_order_key
from comment_review.machine.repo import remove_tree, write_raw
from comment_review.reading.addresser import address_for, cue_of
from comment_review.reading.context import ReadingContext
from comment_review.reading.diagnostics import ReadFailure


class StageView(NamedTuple):
    """One accepted stage chief copy's settled places and paths/readings used."""

    places: tuple[ChiefPlace, ...]
    only: tuple[str, ...] | None
    paths: dict[str, str]
    readings: dict[str, ReadingContext | None]


_Diff3Record = tuple[str, str, dict[str, str], str]


def _terminate(text: str) -> str:
    """Append LF to non-empty `text` when it lacks a trailing line break."""
    if text and not text.endswith(("\n", "\r")):
        return text + "\n"
    return text


def _order_key(address: str, order: Mapping[str, int]) -> tuple[int, str]:
    """Cue position on its page, sorting unknown cues after known ones."""
    return (cue_order_key(address.split(" -> ", 1)[0], order)[0], address)


def _render_pending(prompt: HumanPrompt) -> str:
    """One pending human review or matter approval entry for `<rel>.diff`."""
    if isinstance(prompt, RoleQuestion):
        return _terminate(f"--- {prompt.at} (pending human review)\n{prompt.question}")
    if isinstance(prompt, CodeConcernPrompt):
        body = "\n".join(f"{claim.role}: {claim.question}" for claim in prompt.asked)
        return _terminate(f"--- {prompt.at} (pending code concern)\n{body}")
    return _terminate(
        f"--- {prompt.at} (pending matter approval)\n"
        f"{prompt.action} [{prompt.digest}]: {prompt.reason}"
    )


def _render_diff3(address: str, base: str, sides: dict[str, str], composed: str) -> str:
    """One composed paragraph entry for `<rel>.diff3`."""
    rendered = "".join(differences.diff3(base, sides))
    return f"=== {address} ===\n{_terminate(rendered)}composed:\n{_terminate(composed)}"


def _mark_sides(place: Place) -> dict[str, str] | None:
    """Per-mark side texts when two or more proposing marks touch `place`."""
    here = proposing(place.filed)
    if len(here) < 2:
        return None
    return {
        f"{i + 1}:{one.mark.instruction}": (
            INSTRUCTIONS[one.mark.instruction].sets(one.mark, one.touch, place.base)
            or ""
        )
        for i, one in enumerate(here)
    }


def _write_diff_entries(
    out: Path,
    rel: str,
    entries: list[tuple[str, int, str]],
    order: Mapping[str, int],
) -> None:
    """Write `<out>/<rel>.diff` when `entries` is non-empty."""
    if not entries:
        return
    ordered = sorted(entries, key=lambda item: (*_order_key(item[0], order), item[1]))
    write_raw(out / f"{rel}.diff", "".join(text for _, _, text in ordered))


def _write_diff3_entries(
    out: Path,
    rel: str,
    records: list[_Diff3Record],
    order: Mapping[str, int],
) -> None:
    """Write `<out>/<rel>.diff3` when `records` is non-empty."""
    if not records:
        return
    ordered = sorted(records, key=lambda item: _order_key(item[0], order))
    body = "".join(
        _render_diff3(address, base, sides, composed)
        for address, base, sides, composed in ordered
    )
    write_raw(out / f"{rel}.diff3", body)


def _load_page(repo: Path, rel: str, reading: ReadingContext | None) -> Page:
    """Read `rel` in `repo`, raising OSError with the formatted failure."""
    page = page_of(repo / rel, rel=rel, reading_context=reading)
    if isinstance(page, ReadFailure):
        raise OSError(format_failure(page, path=rel))
    return page


def _cue_order(page: Page) -> dict[str, int]:
    """Mapping from cue to its place index on `page`."""
    return {cue: i for i, cue in enumerate(page.cues.places)}


def _origin_rel(
    address: str, pages: Mapping[str, tuple[str, Page]], known: list[str]
) -> str:
    """Repository-relative path for the origin half of `address`."""
    name = cue_of(address.split(" -> ", 1)[0]).path
    held = pages.get(name)
    return held[0] if held is not None else real_path(name, known)


def save_copy(out: Path, transcription: CopyTranscription) -> None:
    """Write `.diff` and `.diff3` views for one transcribed edit copy."""
    known = [rel for rel, _page in transcription.pages.values()]
    diffs_by_rel: dict[str, list[tuple[str, int, str]]] = {}
    diff3_by_rel: dict[str, list[_Diff3Record]] = {}
    orders: dict[str, dict[str, int]] = {
        rel: _cue_order(page) for rel, page in transcription.pages.values()
    }

    for address, place in transcription.places.items():
        rel = _origin_rel(address, transcription.pages, known)
        if place.text is not None and place.base != place.text:
            rendered = "".join(differences.unified(place.base, place.text, address))
            diffs_by_rel.setdefault(rel, []).append((address, 1, rendered))
        sides = _mark_sides(place)
        if sides is not None and place.text is not None:
            diff3_by_rel.setdefault(rel, []).append(
                (address, place.base, sides, place.text)
            )

    for query in transcription.pending:
        rel = _origin_rel(query.at, transcription.pages, known)
        diffs_by_rel.setdefault(rel, []).append((query.at, 0, _render_pending(query)))

    for rel in sorted(set(diffs_by_rel) | set(diff3_by_rel)):
        order = orders.get(rel, {})
        _write_diff_entries(out, rel, diffs_by_rel.get(rel, []), order)
        _write_diff3_entries(out, rel, diff3_by_rel.get(rel, []), order)


def save_docket(out: Path, docket: Docket, repo: Path) -> None:
    """Write `.diff` views for each changed paragraph in `docket`."""
    for schedule in sorted(docket.schedules, key=lambda s: s.path):
        page = _load_page(repo, schedule.path, schedule.reading)
        texts = {
            cue_of(p.address).cue: p.raw_text for p in page.paragraphs if p.address
        }
        entries: list[tuple[str, int, str]] = []
        for alteration in schedule.alterations:
            base = texts.get(alteration.cue, "")
            after = alteration.text or ""
            if base != after:
                address = address_for(schedule.path, alteration.cue)
                rendered = "".join(differences.unified(base, after, address))
                entries.append((address, 1, rendered))
        _write_diff_entries(out, schedule.path, entries, _cue_order(page))


def save_replay(out: Path, repo: Path, views: Sequence[StageView]) -> None:
    """Write accumulated `.diff` and per-stage `.diff3` views for a replay."""
    diffs: dict[tuple[str, str], list[str]] = {}
    diff3_by_rel: dict[str, list[_Diff3Record]] = {}
    readings: dict[str, ReadingContext | None] = {}

    for view in views:
        for place in view.places:
            has_sides = len(place.composed_sides) >= 2
            if place.outcome is PlaceOutcome.STANDS and not has_sides:
                continue
            if view.only is not None and place.address not in view.only:
                continue
            rel = view.paths.get(cue_of(place.address).path)
            if rel is None:
                continue
            if rel not in readings:
                readings[rel] = view.readings.get(rel)
            after = place.text
            if place.outcome is not PlaceOutcome.STANDS:
                key = (rel, place.address)
                if key not in diffs:
                    diffs[key] = [place.base, after]
                else:
                    diffs[key][1] = after
            if has_sides:
                diff3_by_rel.setdefault(rel, []).append(
                    (place.address, place.base, dict(place.composed_sides), after)
                )

    diffs_by_rel: dict[str, list[tuple[str, int, str]]] = {}
    for (rel, address), (initial_base, final_after) in diffs.items():
        if initial_base != final_after:
            rendered = "".join(differences.unified(initial_base, final_after, address))
            diffs_by_rel.setdefault(rel, []).append((address, 1, rendered))

    for rel in sorted(set(diffs_by_rel) | set(diff3_by_rel)):
        order = _cue_order(_load_page(repo, rel, readings.get(rel)))
        _write_diff_entries(out, rel, diffs_by_rel.get(rel, []), order)
        _write_diff3_entries(out, rel, diff3_by_rel.get(rel, []), order)


def save_views(
    out: Path,
    repo: Path,
    docket: Docket,
    transcription: CopyTranscription | None = None,
) -> None:
    """Save comparison views for `transcription` or `docket`; remove `out` on error."""
    try:
        if transcription is not None:
            save_copy(out, transcription)
        else:
            save_docket(out, docket, repo)
    except OSError:
        remove_tree(out, ignore_errors=True)
        raise
