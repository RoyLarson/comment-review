"""TRANSCRIBE -- an edit copy, as the docket the write chain reads.

    transcribe_copy(copy, repo)                  one edit_copy, folded
    transcribe_copy(copy, repo, only=(...))      the approved places of one

`transcribe_copy` admits and folds one `EditCopy` through `flows.verify.admit`,
and each place the copy's role proposes a text for becomes one alteration.
`only` is the author's partial approval over that copy's places; naming a place
the copy does not carry or one end of a move without the other raises
`CannotApprove`.

A rolled-back fold is a refusal, not an empty docket. `CannotTranscribe`
carries the events' own reasons, and `commands/proof.py` prints them.

Transcription is its own flow because a flow may reach both ends and neither
end may reach the other: this reads the pages, takes the middle's fold from
`flows.verify.admit`, and builds the write end's `Docket`.
"""

from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import NamedTuple

from comment_review.binder.page import Page
from comment_review.desk import report as events
from comment_review.desk.marks.table import INSTRUCTIONS, Stance
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.desk.proof.mark import MoveMark
from comment_review.desk.proof.move import key_of
from comment_review.desk.proof.place import Place
from comment_review.docket.docket import Alteration, Docket, Schedule
from comment_review.flows.human import HumanQuery
from comment_review.flows.on_the_page import PageCache, no_page, page_named
from comment_review.flows.verify import admit
from comment_review.reading.addresser import cue_of, flatten
from comment_review.reading.context import Imprint
from comment_review.reading.diagnostics import ReadFailure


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
    """A page identity the copy claims will not admit, and nothing is set.

    It is an input that cannot be read -- regathered, or the invocation
    corrected -- and never a ruling to send back to a role, so
    `commands/proof.py` catches it first and exits 2.
    """


class CannotApprove(CannotTranscribe):
    """The approval cannot be honoured as it was named, and nothing is set."""


def cue_order_key(address: str, order: Mapping[str, int]) -> tuple[int, str]:
    """Cue position from `order`, sorting unknown cues after known ones."""
    cue = cue_of(address).cue
    return (order.get(cue, len(order)), address)


def _touched_by_page(copy: EditCopy) -> dict[str, list[str]]:
    """The flattened page name -> every address this copy's marks write there.

    Sorted within a page, so two runs over one copy name them in one order.
    Where a mark writes is its row's answer (`desk.marks.table.Row.places`).
    """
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


def _schedules_of(
    pages: dict[str, tuple[str, Page]],
    decided: dict[str, list[Place]],
    shas: dict[str, str],
    role: str,
) -> tuple[Schedule, ...]:
    """One schedule per page a text was decided on, each page's places in order."""
    schedules: list[Schedule] = []
    for name, (rel, page) in pages.items():
        here = decided.get(name)
        if not here:
            continue
        order = {cue: i for i, cue in enumerate(page.cues.places)}
        here.sort(key=lambda place: cue_order_key(place.address, order)[0])
        schedules.append(
            Schedule(
                path=rel,
                sha=shas[name],
                alterations=tuple(
                    Alteration(
                        cue=cue_of(place.address).cue,
                        text=place.text or None,
                        anchor=place.anchor,
                    )
                    for place in here
                ),
                role=role,
                reading=page.reading,
            )
        )
    return tuple(schedules)


class CopyTranscription(NamedTuple):
    """One edit copy transcribed into a docket with its fold and pending queries.

    Attributes:
        docket: the transcribed `Docket`, empty when only human queries stand.
        pages: flattened page name -> `(real relative path, Page)`.
        places: address -> folded `Place` with the copy's role text applied.
        pending: unanswered human queries and unapproved matter changes.
    """

    docket: Docket
    pages: dict[str, tuple[str, Page]]
    places: dict[str, Place]
    pending: tuple[HumanQuery, ...]


def _scope_to_only(
    copy: EditCopy, only: tuple[str, ...]
) -> tuple[EditCopy | None, set[str]]:
    """Validate `only` against `copy` and keep only sheets and marks it touches.

    Returns:
        `(None, set())` when `only` is empty; otherwise `(filtered_copy, wanted)`.

    Raises:
        CannotApprove: an address in `only` is not carried by `copy`, or only
            one end of a move on `copy` is approved.
    """
    named = list(dict.fromkeys(only))
    if not named:
        return None, set()
    wanted = set(named)
    carried: set[str] = set()
    move_problems: list[str] = []
    seen_moves: set[str] = set()
    for sheet in copy.sheets:
        for mark in sheet.marks:
            row = INSTRUCTIONS[mark.instruction]
            if row.pairs(mark) in (Stance.UNSETTLABLE, Stance.DEFERS):
                continue
            for address, _touch in row.places(mark):
                carried.add(address)
            if isinstance(mark, MoveMark):
                move_key = key_of(mark.address, mark.destination)
                if (
                    move_key not in seen_moves
                    and len(wanted.intersection((mark.address, mark.destination))) == 1
                ):
                    seen_moves.add(move_key)
                    move_problems.append(
                        f"{copy.role} {move_key}: approve both ends of this"
                        " move together"
                    )
    problems = [
        f"{copy.role} {address}: this copy carries no place here, so nothing"
        " was decided to approve"
        for address in named
        if address not in carried
    ]
    problems.extend(move_problems)
    if problems:
        raise CannotApprove(tuple(problems))

    wanted_pages = {cue_of(address).path for address in wanted}
    sheets = tuple(
        replace(
            sheet,
            marks=tuple(
                mark
                for mark in sheet.marks
                if any(
                    address in wanted
                    for address, _touch in INSTRUCTIONS[mark.instruction].places(mark)
                )
            ),
        )
        for sheet in copy.sheets
        if flatten(sheet.path) in wanted_pages
    )
    return replace(copy, sheets=sheets), wanted


def transcribe_copy(
    copy: EditCopy, repo: Path, *, only: tuple[str, ...] | None = None
) -> CopyTranscription:
    """Fold one `edit_copy` into its docket, keeping its places and open queries.

    Args:
        copy: a returned edit_copy, already through `EditCopy.deserialize`.
        repo: the checkout whose pages the write end sets.
        only: the places approved by the author, or None to transcribe every
            changed place on `copy`.

    Raises:
        CannotAdmit: a page identity the copy claims will not admit.
        CannotApprove: `only` names a place the copy does not carry, or one end
            of a move without the other.
        CannotTranscribe: `flows.verify.admit` refuses the copy, or an edited
            page is unreadable.
    """
    if only is not None:
        target, wanted = _scope_to_only(copy, only)
        if target is None:
            return CopyTranscription(Docket(()), {}, {}, ())
    else:
        target = copy
        wanted = None

    admission = admit([target], repo)
    if admission.unadmitted:
        raise CannotAdmit(tuple(one.message for one in admission.unadmitted))
    refused = [
        events.refusal_line(one.role, one.address or "(the copy)", one.message)
        for one in admission.problems
    ]
    if refused or admission.fold is None:
        raise CannotTranscribe(tuple(refused))
    fold = admission.fold

    decided: dict[str, list[Place]] = {}
    for address, place in fold.decided.items():
        # A copy is its role's draft: each place reads as that role's marks
        # set it, though a change no other role read is carried to the chief
        # and a move it alone filed waits on the chief's placement ruling.
        place.text = place.sides.get(copy.role, place.text)
        if place.text is not None and (wanted is None or address in wanted):
            decided.setdefault(cue_of(address).path, []).append(place)

    known = [sheet.path for sheet in target.sheets]
    touched = (
        _touched_by_page(target)
        if wanted is None
        else {name: sorted(p.address for p in here) for name, here in decided.items()}
    )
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

    shas = {name: page.sha for name, (_rel, page) in pages.items()}
    shas.update({flatten(sheet.path): sheet.sha for sheet in target.sheets})
    pending = tuple(
        [
            *(query for query, answer in admission.asks if answer is None),
            *admission.approvals,
        ]
    )
    return CopyTranscription(
        docket=Docket(schedules=_schedules_of(pages, decided, shas, copy.role)),
        pages=pages,
        places=fold.decided,
        pending=pending,
    )
