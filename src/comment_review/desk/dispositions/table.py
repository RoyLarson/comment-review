"""The dispositions table: what the chief may close, and the text it sets.

What a ruling owes, and the side it takes where it names none, are its type's,
in `desk.proof.disposition`; the table is keyed by the ruling's name.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from comment_review.desk.proof.disposition import (
    ORIGINAL,
    Disposition,
    RecastRuling,
    TakenInRuling,
)
from comment_review.desk.proof.source import Source
from comment_review.desk.proof.state import CARRIED, DECIDED, State

Sets = Callable[[Any, str, dict[str, str]], str | None]


def _a_sides_text(disposition, base, sides):
    if disposition.side == ORIGINAL:
        return None
    return sides[disposition.side]


def _the_prose(disposition: RecastRuling, base, sides):
    return disposition.prose


@dataclass(frozen=True)
class DispositionRow:
    """One disposition, as a reader of what it does at a place sees it."""

    closes: frozenset[State]
    sets: Sets
    supplies_prose: bool = False

    def can_close(self, state: State | None) -> bool:
        """Whether this ruling can close a place in the given state."""
        return state in self.closes

    def prose_of(self, disposition: Disposition) -> str:
        """The chief's prose for a prose-supplying ruling, or "" otherwise."""
        return disposition.prose if isinstance(disposition, RecastRuling) else ""

    def sources_of(self, disposition: Disposition) -> tuple[Source, ...]:
        """The chief's cited sources for a prose-supplying ruling, or () otherwise."""
        return disposition.sources if isinstance(disposition, RecastRuling) else ()


DISPOSITIONS: dict[str, DispositionRow] = {
    "taken_in": DispositionRow(CARRIED, _a_sides_text),
    # A recast also closes a decided place, so the chief can bring the roles'
    # text into line with the style sheet.
    "recast": DispositionRow(CARRIED | DECIDED, _the_prose, supplies_prose=True),
}

TAKEN_IN_NAME = TakenInRuling.name
RECAST_NAME = RecastRuling.name
