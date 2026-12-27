"""TRANSCRIBE -- an edit copy or post-fold `ChiefCopy`, as a docket.

    transcribe_copy(copy, repo)                  one single-role edit_copy
    transcribe_chief(chief, repo, only=None)     one post-fold `ChiefCopy`

`transcribe_copy` admits and folds one single-role `EditCopy` through
`flows.verify.admit` and rejects `copy.role == CHIEF`. `transcribe_chief`
projects a post-fold `ChiefCopy` directly into a `Docket` in O(places) without
running `admit` or `Fold`, enforcing two-end `--only` atomicity over
`chief.moves`.

A rolled-back fold or invalid approval raises `CannotTranscribe` (or its
subclasses `CannotAdmit` / `CannotApprove`) with the reasons.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import NamedTuple

from comment_review.binder.page import Page
from comment_review.desk import report as events
from comment_review.desk.proof.chief_copy import (
    ChiefCopy,
    ChiefPlace,
    ChiefSheet,
    PlaceOutcome,
)
from comment_review.desk.proof.disposition import CHIEF
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.desk.proof.move import key_of
from comment_review.desk.proof.place import Place
from comment_review.docket.docket import Alteration, Docket, Schedule
from comment_review.flows.human import HumanPrompt, prompts_from_asks
from comment_review.flows.on_the_page import PageCache, no_page, page_named
from comment_review.flows.read_diagnostics import format_failure
from comment_review.flows.reading_context import admit_pages
from comment_review.flows.source import source_of
from comment_review.flows.verify import admit
from comment_review.reading.addresser import cue_of, flatten
from comment_review.reading.context import Imprint, ReadingContext
from comment_review.reading.diagnostics import ReadFailure


class _ImprintedSheet(NamedTuple):
    """Non-optional reading view of a `ChiefSheet` for `admit_pages`."""

    path: str
    sha: str
    reading: ReadingContext


class CannotTranscribe(Exception):
    """A refusal to transcribe the input.

    Attributes:
        reasons: messages explaining why transcription was refused.
    """

    def __init__(self, reasons: tuple[str, ...]) -> None:
        """Hold every refusal and say it in the message too."""
        super().__init__("; ".join(reasons))
        self.reasons = reasons


class CannotAdmit(CannotTranscribe):
    """A page identity the input claims will not admit, and nothing is set."""


class CannotApprove(CannotTranscribe):
    """The approval cannot be honoured as it was named, and nothing is set."""


def cue_order_key(address: str, order: Mapping[str, int]) -> tuple[int, str]:
    """Cue position from `order`, sorting unknown cues after known ones."""
    cue = cue_of(address).cue
    return (order.get(cue, len(order)), address)


def _touched_by_page(copy: EditCopy) -> dict[str, list[str]]:
    """The flattened page name -> every address this copy's marks write there."""
    from comment_review.desk.marks.table import INSTRUCTIONS

    out: dict[str, set[str]] = {}
    for sheet in copy.sheets:
        for mark in sheet.marks:
            for address, _touch in INSTRUCTIONS[mark.instruction].places(mark):
                name = cue_of(address).path
                if name:
                    out.setdefault(name, set()).add(address)
    return {name: sorted(addresses) for name, addresses in out.items()}


def _pages_of(
    repo: Path,
    known: list[str],
    touched: dict[str, list[str]],
    who: str,
    noun: str,
    cache: PageCache,
    imprints: dict[str, Imprint],
) -> tuple[dict[str, tuple[str, Page]], list[str]]:
    """Every page a transcription writes at, read from `repo`, and refusals."""
    out: dict[str, tuple[str, Page]] = {}
    refused: list[str] = []
    for name in dict.fromkeys([flatten(path) for path in known] + list(touched)):
        rel, page = page_named(
            name,
            known,
            repo,
            cache,
            imprints=imprints,
        )
        if not isinstance(page, ReadFailure):
            out[name] = (rel, page)
        elif name in touched:
            detail = "; ".join(d.message for d in page.diagnostics)
            refused.append(
                f"{who} {rel or name}: {no_page(rel or name)}: {detail},"
                f" so the {noun} at"
                f" {', '.join(touched[name])} cannot be set"
            )
    return out, refused


class _Scheduled(NamedTuple):
    """One alteration candidate passed to `_schedules_of`."""

    address: str
    anchor: str
    text: str | None


def _schedules_of(
    pages: dict[str, tuple[str, Page]],
    decided: dict[str, list[_Scheduled]],
    shas: dict[str, str],
) -> tuple[Schedule, ...]:
    """One schedule per page a text was decided on, each page's places in order."""
    schedules: list[Schedule] = []
    for name, (rel, page) in pages.items():
        here = decided.get(name)
        if not here:
            continue
        order = {cue: i for i, cue in enumerate(page.cues.places)}
        here.sort(key=lambda item: cue_order_key(item.address, order)[0])
        schedules.append(
            Schedule(
                path=rel,
                sha=shas[name],
                alterations=tuple(
                    Alteration(
                        cue=cue_of(item.address).cue,
                        text=item.text,
                        anchor=item.anchor,
                    )
                    for item in here
                ),
                reading=page.reading,
            )
        )
    return tuple(schedules)


class CopyTranscription(NamedTuple):
    """One single-role edit copy transcribed into a docket and pending queries."""

    docket: Docket
    pages: dict[str, tuple[str, Page]]
    places: dict[str, Place]
    pending: tuple[HumanPrompt, ...]


class ChiefTranscription(NamedTuple):
    """One post-fold `ChiefCopy` transcribed directly into a docket."""

    docket: Docket
    pages: dict[str, tuple[str, Page]]
    places: dict[str, ChiefPlace]


def _validate_chief_only(chief: ChiefCopy, only: tuple[str, ...]) -> set[str]:
    """Validate `--only` addresses and two-end move atomicity on `chief`."""
    named = list(dict.fromkeys(only))
    wanted = set(named)
    carried = {place.address for sheet in chief.sheets for place in sheet.places}
    problems = [
        f"{CHIEF} {address}: this chief copy carries no place here, so nothing"
        " was decided to approve"
        for address in named
        if address not in carried
    ]
    for origin, destination in dict.fromkeys(
        (move.origin, move.destination) for move in chief.moves
    ):
        if len(wanted.intersection((origin, destination))) == 1:
            problems.append(
                f"{CHIEF} {key_of(origin, destination)}: approve both"
                " ends of this move together"
            )
    if problems:
        raise CannotApprove(tuple(problems))
    return wanted


def transcribe_chief(
    chief: ChiefCopy, repo: Path, *, only: tuple[str, ...] | None = None
) -> ChiefTranscription:
    """Project a post-fold `ChiefCopy` directly into a `Docket` without folding.

    Args:
        chief: validated post-fold `ChiefCopy`.
        repo: checkout whose pages are read for cue ordering and reading checks.
        only: optional approved addresses; naming an absent address or only one
            end of a `ChiefMove` raises `CannotApprove`.

    Raises:
        CannotAdmit: a sheet reading context fails admission.
        CannotApprove: `only` is invalid or splits a `ChiefMove`.
        CannotTranscribe: a page holding changes cannot be read.
    """
    wanted: set[str] | None = None
    if only is not None:
        if not only:
            return ChiefTranscription(Docket(()), {}, {})
        wanted = _validate_chief_only(chief, only)

    target_sheets: tuple[ChiefSheet, ...] = (
        chief.sheets
        if wanted is None
        else tuple(
            sheet
            for sheet in chief.sheets
            if any(place.address in wanted for place in sheet.places)
        )
    )
    imprinted: list[_ImprintedSheet] = []
    missing_identity: list[str] = []
    for sheet in target_sheets:
        if sheet.reading is None:
            missing_identity.append(
                f"chief copy: {sheet.path}: reading context is missing; regather"
            )
            continue
        if not sheet.sha.strip():
            missing_identity.append(
                f"chief copy: {sheet.path}: original sha is missing; regather"
            )
            continue
        imprinted.append(_ImprintedSheet(sheet.path, sheet.sha, sheet.reading))
    if missing_identity:
        raise CannotAdmit(tuple(missing_identity))
    imprints, unadmitted = admit_pages(("chief copy", imprinted))
    if unadmitted:
        raise CannotAdmit(tuple(one.text for one in unadmitted))

    changed_by_page: dict[str, list[_Scheduled]] = {}
    places_out: dict[str, ChiefPlace] = {}
    for sheet in target_sheets:
        flat = flatten(sheet.path)
        for place in sheet.places:
            if wanted is not None and place.address not in wanted:
                continue
            places_out[place.address] = place
            if place.outcome in (PlaceOutcome.SET, PlaceOutcome.DELETED):
                changed_by_page.setdefault(flat, []).append(
                    _Scheduled(
                        place.address,
                        place.anchor,
                        None if place.outcome is PlaceOutcome.DELETED else place.text,
                    )
                )

    known = [sheet.path for sheet in target_sheets]
    touched = {
        name: sorted(item.address for item in here)
        for name, here in changed_by_page.items()
    }
    cache: PageCache = {}
    pages, unreadable = _pages_of(
        repo, known, touched, CHIEF, "places", cache, imprints
    )
    if unreadable:
        raise CannotTranscribe(tuple(unreadable))

    shas = {flatten(sheet.path): sheet.sha for sheet in target_sheets}
    return ChiefTranscription(
        docket=Docket(schedules=_schedules_of(pages, changed_by_page, shas)),
        pages=pages,
        places=places_out,
    )


def transcribe_copy(
    copy: EditCopy, repo: Path, *, manuscript_root: Path | None = None
) -> CopyTranscription:
    """Fold one single-role `edit_copy` into its docket for draft preview.

    Raises:
        CannotAdmit: a page identity the copy claims will not admit.
        CannotTranscribe: `copy.role` is `CHIEF`, `flows.verify.admit` refuses
            the copy, or an edited page is unreadable.
    """
    if copy.role == CHIEF:
        raise CannotTranscribe(
            (
                f"{copy.role}: transcribe_copy reads single-role edit copies"
                " only; use transcribe_chief for a post-fold ChiefCopy",
            )
        )
    admission = admit([copy], repo, manuscript_root=manuscript_root)
    if admission.unadmitted:
        raise CannotAdmit(tuple(one.message for one in admission.unadmitted))
    refused = [
        events.refusal_line(one.role, one.address or "(the copy)", one.message)
        for one in admission.problems
    ]
    if refused or admission.fold is None:
        raise CannotTranscribe(tuple(refused))
    fold = admission.fold

    decided: dict[str, list[_Scheduled]] = {}
    for address, place in fold.decided.items():
        place.text = place.sides.get(copy.role, place.text)
        if place.text is not None:
            decided.setdefault(cue_of(address).path, []).append(
                _Scheduled(address, place.anchor, place.text or None)
            )

    known = [sheet.path for sheet in copy.sheets]
    touched = _touched_by_page(copy)
    pages, unreadable = _pages_of(
        repo,
        known,
        touched,
        copy.role,
        "marks",
        admission.pages,
        admission.imprints,
    )
    if unreadable:
        raise CannotTranscribe(tuple(unreadable))

    copy_shas = {flatten(sheet.path): sheet.sha for sheet in copy.sheets}
    resolved_ms = manuscript_root.resolve() if manuscript_root is not None else None
    shas: dict[str, str] = {}
    for name, (rel, page) in pages.items():
        if name in copy_shas:
            shas[name] = copy_shas[name]
        elif resolved_ms is not None:
            sha_path = (resolved_ms / rel).resolve()
            if not sha_path.is_relative_to(resolved_ms):
                raise CannotTranscribe(
                    (f"{rel}: names a file outside the manuscript root under review",)
                )
            if sha_path.exists() or sha_path.is_symlink():
                sha_held = source_of(sha_path)
                if isinstance(sha_held, ReadFailure):
                    raise CannotTranscribe((format_failure(sha_held, path=rel),))
                shas[name] = sha_held.sha
            else:
                shas[name] = page.sha
        else:
            shas[name] = page.sha
    pending = tuple([*prompts_from_asks(admission.asks), *admission.approvals])
    return CopyTranscription(
        docket=Docket(schedules=_schedules_of(pages, decided, shas)),
        pages=pages,
        places=fold.decided,
        pending=pending,
    )
