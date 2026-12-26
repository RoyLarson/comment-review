"""The marks table: one row per instruction, and every reader asks the row.

A row says which places a mark touches, what text it sets at each, what
problems it has against its base, and how it pairs with other marks at a place.
It also says what a mark is told about itself without being
refused for it, and whether the role writes the paragraph a mark carries.
What a mark's claim carries, and every other fact its own read needs, is its
type's, in `desk.proof.mark`; the table is keyed by instruction, which each
type names, and its callables take the typed mark.
"""

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum, auto
from typing import Any

from comment_review.desk.marks.rules import comment_at, first_word_dropped
from comment_review.desk.proof.mark import (
    Amendment,
    CorrectMark,
    DropMark,
    Instruction,
    Mark,
    MoveMark,
    QueryMark,
    Shape,
    Touch,
)
from comment_review.desk.proof.source import Source


class Stance(StrEnum):
    """How a mark stands toward the other marks at its place.

    `ABSTAINS` and `DEFERS` are not one stance. A `clean` holds a view -- it
    read the paragraph and found nothing to report -- so a text nobody has
    shown it still owes it a say. A deferring `query` holds none: it hands the
    place to another role for the rest of the review, and nothing waits on it
    (`desk.evaluate.passes.owed_a_say`).
    """

    @staticmethod
    def _generate_next_value_(name, start, count, last_values):
        return name.lower()

    PROPOSES = auto()
    ABSTAINS = auto()
    DEFERS = auto()
    UNSETTLABLE = auto()


Sets = Callable[[Any, Touch, str], str | None]
Reads = Callable[[Any, Touch, str], list[str]]
Notes = Callable[[Any, Touch, str], list[str]]
Pairs = Callable[[Any], Stance]


def _nothing(mark, touch, base):
    return None


def _no_problems(mark, touch, base):
    return []


def _no_notes(mark, touch, base):
    return []


def _the_change(mark, touch, base):
    return mark.change


def _the_raw_text(mark, touch, base):
    return mark.raw_text


def _without_once(address: str, base: str, snippet: str, anchor: str) -> str | None:
    form = comment_at(address, base, anchor=anchor)
    unwrapped = comment_at(address, snippet).text
    return form.without_once(unwrapped)


def _move_sets(mark, touch, base):
    if touch is Touch.ORIGIN:
        return _without_once(mark.address, base, mark.change, mark.anchor)
    return mark.raw_text


def _move_reads(mark, touch, base):
    if touch is Touch.ORIGIN:
        if _without_once(mark.address, base, mark.change, mark.anchor) is None:
            return [f"the snippet is not in the origin's paragraph: {mark.change!r}"]
        return []
    dropped = first_word_dropped(base, mark.raw_text)
    if dropped is not None:
        return [f"the destination text does not keep {dropped!r}"]
    dropped = first_word_dropped(mark.change, mark.raw_text)
    if dropped is not None:
        return [f"the destination text does not keep {dropped!r}"]
    return []


def _correct_notes(mark: CorrectMark, touch, base):
    """The first unnamed word a `correct` drops from its base, as one note or none.

    The claim's `false` clause is the part of the paragraph the mark says it
    is replacing, so the rest of the base is what it said nothing about and
    what the change is expected to keep. A word missing from there is the
    only one worth telling anyone about, and it is advisory: the chief reads
    it and the place is decided either way.
    """
    rest = base.replace(mark.false, "", 1)
    word = first_word_dropped(rest, mark.change)
    if word is None:
        return []
    return [f"its change drops {word!r}, which its claim never names"]


def _add_reads(mark, touch, base):
    for held in (base, mark.change):
        dropped = first_word_dropped(held, mark.raw_text)
        if dropped is not None:
            return [f"the text does not keep {dropped!r}"]
    return []


def _proposes(mark):
    return Stance.PROPOSES


def _abstains(mark):
    return Stance.ABSTAINS


def _query_stance(mark: QueryMark):
    if mark.shape is Shape.HUMAN_REVIEW_NECESSARY:
        return Stance.UNSETTLABLE
    return Stance.DEFERS


@dataclass(frozen=True)
class Row:
    """One instruction, as every reader of a mark at a place sees it.

    `sets` returns None where the mark sets nothing, "" for a delete, else the
    text. `reads` returns the problems the row finds; `flows.fill` runs it
    before a mark is placed and the evaluator before it is folded, so a mark
    reaching the evaluator has been read.
    """

    touches: tuple[Touch, ...] = (Touch.OWN,)
    sets: Sets = _nothing
    reads: Reads = _no_problems
    #: What a mark of this row should be told about itself without being
    #: refused for it. A note reaches the chief as an `Advised` event and
    #: changes no place's state.
    notes: Notes = _no_notes
    pairs: Pairs = _proposes
    #: True where `raw_text` is the paragraph as it will read and the role
    #: writes it, rather than the seeded paragraph as it stands. `flows.fill`
    #: takes it from the entry for these rows and from the page for every other.
    carries_raw_text: bool = False
    #: True where this row seeds empty comments and docstrings during distribute.
    seeds_empty: bool = False
    #: True where this instruction is admitted in freeform reviewer reports.
    admitted_on_freeform: bool = False
    #: True where this instruction is admitted in freeform decision records.
    admitted_on_freeform_decision: bool = False

    @property
    def is_move(self) -> bool:
        """Whether this row touches a destination place."""
        return Touch.DESTINATION in self.touches

    def query_settles(self, mark: Mark) -> str:
        """The `settles` clause of a query mark, or "" for any other mark."""
        return mark.settles if isinstance(mark, QueryMark) else ""

    def proposed_change(self, mark: Mark) -> str:
        """The `change` text of an amendment mark, or "" for any other mark."""
        return mark.change if isinstance(mark, Amendment) else ""

    def as_move(self, mark: Mark) -> MoveMark | None:
        """`mark` narrowed to `MoveMark` when this row moves text, else None."""
        return mark if isinstance(mark, MoveMark) else None

    def places(self, mark: Mark) -> tuple[tuple[str, Touch], ...]:
        """Every place a mark of this row writes at, with which touch each is.

        This is the one answer to where a mark writes; every flow that walks a
        mark's places asks it. `touches` names the places, in order. A
        destination is the address the mark sends its paragraph to
        (`Mark.destination`), and every other touch is the mark's own address.
        A place with no address is left out, so a mark that may carry none
        writes nowhere.
        """
        out = []
        for touch in self.touches:
            where = mark.destination if touch is Touch.DESTINATION else mark.address
            if where:
                out.append((where, touch))
        return tuple(out)


INSTRUCTIONS: dict[Instruction, Row] = {
    Instruction.CLEAN: Row(pairs=_abstains),
    Instruction.QUERY: Row(pairs=_query_stance, admitted_on_freeform=True),
    Instruction.DROP: Row(
        sets=_the_change,
        seeds_empty=True,
        admitted_on_freeform=True,
        admitted_on_freeform_decision=True,
    ),
    Instruction.CORRECT: Row(
        sets=_the_change,
        notes=_correct_notes,
        admitted_on_freeform=True,
        admitted_on_freeform_decision=True,
    ),
    Instruction.PATCH: Row(
        sets=_the_change,
        admitted_on_freeform=True,
        admitted_on_freeform_decision=True,
    ),
    Instruction.ADD: Row(
        sets=_the_raw_text,
        reads=_add_reads,
        carries_raw_text=True,
        admitted_on_freeform=True,
        admitted_on_freeform_decision=True,
    ),
    Instruction.MOVE: Row(
        touches=(Touch.ORIGIN, Touch.DESTINATION),
        sets=_move_sets,
        reads=_move_reads,
        carries_raw_text=True,
    ),
}


#: Instruction name used when seeding an empty comment or docstring.
EMPTY_DROP_INSTRUCTION: str = str(
    next(name for name, row in INSTRUCTIONS.items() if row.seeds_empty)
)
#: Instruction names admitted on freeform reviewer findings reports.
FREEFORM_INSTRUCTIONS: tuple[str, ...] = tuple(
    str(name) for name, row in INSTRUCTIONS.items() if row.admitted_on_freeform
)
#: Instruction names admitted on freeform decision records.
FREEFORM_DECISION_INSTRUCTIONS: tuple[str, ...] = tuple(
    str(name) for name, row in INSTRUCTIONS.items() if row.admitted_on_freeform_decision
)
#: Freeform instruction name that carries query claim fields.
FREEFORM_QUERY_INSTRUCTION: str = str(Instruction.QUERY)


def make_empty_drop(
    *,
    address: str,
    anchor: str,
    raw_text: str,
    reason: str,
    sources: tuple[Source, ...],
    drop: str,
) -> dict:
    """Serialize a seeded drop mark for a comment or docstring holding no prose."""
    return DropMark(
        address=address,
        anchor=anchor,
        raw_text=raw_text,
        reason=reason,
        sources=sources,
        drop=drop,
        change="",
    ).serialize()
