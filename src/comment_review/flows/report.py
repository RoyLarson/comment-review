"""Console-independent rendering and outcome classification for fold reports."""

from enum import StrEnum

from comment_review.desk import report as events
from comment_review.desk.proof.answer import Question
from comment_review.desk.proof.move import Placement
from comment_review.desk.proof.place import Place
from comment_review.desk.proof.state import CARRIED, DECIDED, State
from comment_review.desk.report import refusal_line as refusal_line


class FoldOutcome(StrEnum):
    """The outcome category one fold's events come to."""

    OK = "ok"
    BROKEN = "broken"
    UNREADABLE = "unreadable"
    REREADS = "rereads"
    ESCALATIONS = "escalations"
    ASKS_THE_HUMAN = "asks_the_human"


def rollback_refusals(refusals: list) -> list:
    """Wrap envelope refusals in a rollback event list."""
    return events.rollback(refusals)


def event_lines(event: object) -> list[str]:
    """One event as the lines a reader sees, or none where it reports nothing."""
    if isinstance(event, events.AsksTheHuman):
        if event.answer:
            return [
                f"answered by the human {event.at}: {event.role} -- {event.answer};"
                f" {event.role} replaces this query with its mark or answer"
            ]
        return [
            f"asks the human {event.at}: {event.role} -- {event.question}; ask it,"
            f" record the answer in the answers file, and send it back to {event.role}"
        ]
    if isinstance(event, events.AsksMatterApproval):
        return [
            f"asks matter approval {event.at}: {event.role} -- {event.action}"
            f" [{event.digest}]: {event.reason}; record approval or decline"
            " in human.toml"
        ]
    if isinstance(event, events.Refused):
        where = event.address or "(the copy)"
        return [
            events.refusal_line(event.role, where, reason) for reason in event.reasons
        ]
    if isinstance(event, events.CarriedForward):
        roles = ", ".join(event.roles)
        return [f"{event.state} {event.address}: {roles} ({event.question})"]
    if isinstance(event, events.PlacementCarried):
        roles = ", ".join(event.roles)
        return [
            f"{event.placement} {event.origin} -> {event.destination}:"
            f" {roles} (placement)"
        ]
    if isinstance(event, events.Decided):
        ruling = event.disposition
        if ruling is not None:
            return [
                f"{ruling.name} {event.address}: {ruling.taken_side} -- {ruling.reason}"
            ]
        return [f"decided {event.address}: {', '.join(event.stands) or 'original'}"]
    # `Committed` and `RolledBack` print nothing, and `Advised` prints under its own
    # heading, after the places -- see `commands.report.print_report`.
    return []


def answered_query_lines(role: str, at: str, question: str, answer: str) -> list[str]:
    """Render one answered human query in the shared fold wording."""
    return event_lines(events.AsksTheHuman(role, at, question, answer))


def matter_approval_lines(
    role: str, at: str, action: str, digest: str, reason: str
) -> list[str]:
    """Render one pending matter approval without role-return instructions."""
    return event_lines(events.AsksMatterApproval(role, at, action, digest, reason))


def is_unreadable(event: object) -> bool:
    """Whether `event` is a `Refused` reporting an unreadable input."""
    return isinstance(event, events.Refused) and event.unreadable


def advised_lines(out: list) -> list[str]:
    """Formatted advisory note lines for the chief, in event order."""
    lines: list[str] = []
    for one in out:
        if isinstance(one, events.Advised):
            where = one.address or "(the copy)"
            for note in one.notes:
                lines.append(f"{one.role} {where}: {note}")
    return lines


def fold_outcome(out: list) -> FoldOutcome:
    """Classify the outcome one fold's events come to."""
    if any(isinstance(one, events.RolledBack) for one in out):
        if any(isinstance(one, events.Refused) and one.unreadable for one in out):
            return FoldOutcome.UNREADABLE
        if any(isinstance(one, events.Refused) for one in out):
            return FoldOutcome.BROKEN
        if any(
            isinstance(one, (events.AsksTheHuman, events.AsksMatterApproval))
            for one in out
        ):
            return FoldOutcome.ASKS_THE_HUMAN
        return FoldOutcome.BROKEN
    carried = [one for one in out if isinstance(one, events.CarriedForward)]
    placements = [one for one in out if isinstance(one, events.PlacementCarried)]
    if any(one.question is Question.ESCALATION for one in carried):
        return FoldOutcome.ESCALATIONS
    if any(one.placement is Placement.CONTESTED for one in placements):
        return FoldOutcome.ESCALATIONS
    if placements or any(one.question is Question.COMPOSITION for one in carried):
        return FoldOutcome.REREADS
    return FoldOutcome.OK


def counted(places: tuple[Place, ...]) -> str:
    """What the written proof holds, by the state each of its places came to.

    Args:
        places: `MasterProof.places`.

    Returns:
        `"N places -- D decided, C carried forward, T to come"`.

    Decided is counted rather than subtracted, and `desk.proof.state.DECIDED`
    is the one set of decided states both this and `flows.transcribe._unclosed`
    read.
    """
    states = [str(place.state or "") for place in places]
    carried = sum(1 for state in states if state in CARRIED)
    decided = sum(1 for state in states if state in DECIDED)
    to_come = sum(1 for state in states if state == State.TO_COME)
    return (
        f"{len(states)} places -- {decided} decided,"
        f" {carried} carried forward, {to_come} to come"
    )
