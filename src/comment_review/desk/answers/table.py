"""Thirteen answer rows, with separate effects for a side and a placement.

Escalation and composition answers act on the answering role's side at a
place. Placement answers act on its vote about a move.

ANSWERS is populated at import with the question/name dispatch rows shared by
side and placement reduction, answer rows, and asks_human. Production
consumers read it; reducer tests temporarily replace entries with monkeypatch
to exercise refusal paths.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import Enum, auto
from typing import TypeVar

from comment_review.desk.proof.answer import (
    AgreeAnswer,
    Answer,
    QueryAnswer,
    Question,
    Rewrite,
    answer_type,
)
from comment_review.desk.proof.mark import Shape


class SideEffect(Enum):
    """The complete set of operations on the answering role's side."""

    KEEPS = auto()
    REMOVES = auto()
    REPLACES = auto()
    ACCEPTS = auto()
    ADOPTS = auto()
    DEFERS = auto()
    HUMAN_QUERY = auto()


class PlacementEffect(Enum):
    """The complete set of operations on a role's placement position."""

    ACCEPTS = auto()
    CONTESTS = auto()
    REMOVES = auto()
    DEFERS = auto()
    HUMAN_QUERY = auto()


_Effect = TypeVar("_Effect", SideEffect, PlacementEffect)


def _always(effect: _Effect) -> Callable[[Answer], _Effect]:
    return lambda answer: effect


def _side_query_effect(answer: Answer) -> SideEffect:
    """Classify a typed query as a deferral or a question for the author."""
    if not isinstance(answer, QueryAnswer):
        raise ValueError("a side query effect requires QueryAnswer")
    if answer.shape is Shape.HUMAN_REVIEW_NECESSARY:
        return SideEffect.HUMAN_QUERY
    return SideEffect.DEFERS


def _placement_query_effect(answer: Answer) -> PlacementEffect:
    """Classify a typed placement query without giving it a side effect."""
    if not isinstance(answer, QueryAnswer):
        raise ValueError("a placement query effect requires QueryAnswer")
    if answer.shape is Shape.HUMAN_REVIEW_NECESSARY:
        return PlacementEffect.HUMAN_QUERY
    return PlacementEffect.DEFERS


SlotProblems = Callable[[str, Answer, Mapping[str, object]], list[str]]


def _no_slot_problems(
    address: str, answer: Answer, slot: Mapping[str, object]
) -> list[str]:
    return []


def _agree_slot_problems(
    address: str, answer: Answer, slot: Mapping[str, object]
) -> list[str]:
    if not isinstance(answer, AgreeAnswer):
        return [f"{address}: adoption requires AgreeAnswer"]
    sides = slot.get("sides")
    if isinstance(sides, dict) and answer.side not in sides:
        return [
            f"{address}: {answer.side!r} is not one of the sides in this slot"
            f" ({', '.join(sorted(str(key) for key in sides))})"
        ]
    return []


@dataclass(frozen=True)
class SideAnswerRow:
    """An escalation or composition answer's operation on its role's side."""

    effect: Callable[[Answer], SideEffect]
    claim_keys: tuple[str, ...] = ()
    owes_change: bool = False
    slot_problems: SlotProblems = _no_slot_problems
    admitted_on_matter: bool = True
    merge_priority: int = 0


@dataclass(frozen=True)
class PlacementAnswerRow:
    """A placement answer's operation on a move, never on its end's text."""

    effect: Callable[[Answer], PlacementEffect]
    claim_keys: tuple[str, ...] = ()
    owes_change: bool = False
    slot_problems: SlotProblems = _no_slot_problems
    admitted_on_matter: bool = True


ANSWERS: dict[tuple[Question, str], SideAnswerRow | PlacementAnswerRow] = {
    (Question.ESCALATION, "agree"): SideAnswerRow(
        _always(SideEffect.ADOPTS),
        claim_keys=("side",),
        slot_problems=_agree_slot_problems,
    ),
    (Question.ESCALATION, "hold"): SideAnswerRow(_always(SideEffect.KEEPS)),
    (Question.ESCALATION, "withdraw"): SideAnswerRow(_always(SideEffect.REMOVES)),
    (Question.ESCALATION, "correct"): SideAnswerRow(
        _always(SideEffect.REPLACES),
        owes_change=True,
        admitted_on_matter=False,
        merge_priority=2,
    ),
    (Question.ESCALATION, "patch"): SideAnswerRow(
        _always(SideEffect.REPLACES),
        owes_change=True,
        admitted_on_matter=False,
        merge_priority=1,
    ),
    (Question.COMPOSITION, "clean"): SideAnswerRow(_always(SideEffect.ACCEPTS)),
    (Question.COMPOSITION, "query"): SideAnswerRow(
        _side_query_effect, claim_keys=("shape", "attempted", "settles")
    ),
    (Question.COMPOSITION, "correct"): SideAnswerRow(
        _always(SideEffect.REPLACES),
        owes_change=True,
        admitted_on_matter=False,
        merge_priority=2,
    ),
    (Question.COMPOSITION, "patch"): SideAnswerRow(
        _always(SideEffect.REPLACES),
        owes_change=True,
        admitted_on_matter=False,
        merge_priority=1,
    ),
    (Question.PLACEMENT, "agree"): PlacementAnswerRow(_always(PlacementEffect.ACCEPTS)),
    (Question.PLACEMENT, "stet"): PlacementAnswerRow(_always(PlacementEffect.CONTESTS)),
    (Question.PLACEMENT, "withdraw"): PlacementAnswerRow(
        _always(PlacementEffect.REMOVES)
    ),
    (Question.PLACEMENT, "query"): PlacementAnswerRow(
        _placement_query_effect, claim_keys=("shape", "attempted", "settles")
    ),
}


def replacement_text(answer: Answer) -> str | None:
    """The `change` text of a rewriting answer, or None for any other answer."""
    return answer.change if isinstance(answer, Rewrite) else None


def adopted_side(answer: Answer) -> str:
    """The adopted role name on an escalation agreement, or "" otherwise."""
    return answer.side if isinstance(answer, AgreeAnswer) else ""


def query_settles(answer: Answer) -> str:
    """The `settles` clause on a query answer, or "" otherwise."""
    return answer.settles if isinstance(answer, QueryAnswer) else ""


def merge_rewrites(
    names: list[str],
    *,
    address: str,
    anchor: str,
    question: Question,
    reason: str,
    sources: tuple,
    change: str,
) -> Answer:
    """Build the merged rewriting answer using row `merge_priority`."""
    best = max(
        names,
        key=lambda name: (
            row.merge_priority
            if isinstance(row := ANSWERS.get((question, name)), SideAnswerRow)
            else 0
        ),
    )
    kind = answer_type(best)
    if kind is None or not issubclass(kind, Rewrite):
        raise ValueError(f"unknown rewrite answer {best!r}")
    return kind(
        address=address,
        anchor=anchor,
        question=question,
        reason=reason,
        sources=sources,
        change=change,
    )


def asks_human(answer: Answer) -> bool:
    """Whether the answer's row requires a human reply before the fold."""
    row = ANSWERS.get((answer.question, answer.name))
    if row is None:
        return False
    effect = row.effect(answer)
    if isinstance(row, SideAnswerRow):
        if not isinstance(effect, SideEffect):
            raise ValueError("a side row requires a side effect")
        return effect is SideEffect.HUMAN_QUERY
    if not isinstance(effect, PlacementEffect):
        raise ValueError("a placement row requires a placement effect")
    return effect is PlacementEffect.HUMAN_QUERY
