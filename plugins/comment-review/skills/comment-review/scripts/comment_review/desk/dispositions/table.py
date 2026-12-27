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
from comment_review.desk.proof.mark import paragraph_problems
from comment_review.desk.proof.place import Place
from comment_review.desk.proof.source import Source
from comment_review.desk.proof.state import CARRIED, DECIDED, State
from comment_review.reading.addresser import is_matter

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
    admitted_on_matter: bool = True

    def can_close(self, state: State | None) -> bool:
        """Whether this ruling can close a place in the given state."""
        return state in self.closes

    def prose_of(self, disposition: Disposition) -> str:
        """The chief's prose for a prose-supplying ruling, or "" otherwise."""
        return disposition.prose if isinstance(disposition, RecastRuling) else ""

    def sources_of(self, disposition: Disposition) -> tuple[Source, ...]:
        """The chief's cited sources for a prose-supplying ruling, or () otherwise."""
        return disposition.sources if isinstance(disposition, RecastRuling) else ()

    def needs_sources(
        self, disposition: Disposition, *, has_contributing_sources: bool
    ) -> bool:
        """Whether this ruling requires cited sources given `place`'s evidence."""
        return (
            self.supplies_prose
            and not self.sources_of(disposition)
            and not has_contributing_sources
        )

    def reads(
        self,
        disposition: Disposition,
        place: Place,
        *,
        has_contributing_sources: bool = True,
    ) -> list[str]:
        """Problems applying `disposition` to `place`, besides state closing."""
        problems: list[str] = []
        if not self.admitted_on_matter and (
            is_matter(disposition.address) or is_matter(disposition.to)
        ):
            problems.append(f"{disposition.name} is not admitted on an f place")
        if self.supplies_prose:
            problems += paragraph_problems(
                place.address,
                disposition.name,
                "prose",
                self.prose_of(disposition),
                place.anchor,
                may_empty=True,
                address=place.address,
            )
        if (
            self.supplies_prose
            and place.state in DECIDED
            and self.prose_of(disposition)
            == (place.base if place.text is None else place.text)
        ):
            problems.append(
                "nothing to recast -- the prose is the text the roles decided"
            )
        elif self.needs_sources(
            disposition, has_contributing_sources=has_contributing_sources
        ):
            problems.append(
                f"{disposition.name} needs --cite when this place has no"
                " contributing sources"
            )
        return problems


DISPOSITIONS: dict[str, DispositionRow] = {
    "taken_in": DispositionRow(CARRIED, _a_sides_text, admitted_on_matter=True),
    # A recast also closes a decided place, so the chief can bring the roles'
    # text into line with the style sheet.
    "recast": DispositionRow(
        CARRIED | DECIDED,
        _the_prose,
        supplies_prose=True,
        admitted_on_matter=False,
    ),
}

TAKEN_IN_NAME = TakenInRuling.name
RECAST_NAME = RecastRuling.name
