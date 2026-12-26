"""What the chief rules at a carried-forward place, or on an undecided move.

    ORIGINAL            the `side` that keeps the paragraph as it stands
    CHIEF               the chief's own `side`, and the chief's name as a role
    Disposition         what every ruling carries, its wire entry and its read
    TakenInRuling       `taken_in`: one side's text, or the original, stands
    RecastRuling        `recast`: the chief's own prose stands
    RULINGS             the ruling types, for the message naming them
    disposition_type()  the type a ruling's name names -- the one dispatch
    read_disposition()  an entry read as the type its name names, or problems

A ruling's type owns its fields, its wire entry and every check on itself:
reading an entry into its type IS that check. What a ruling does at a place --
which states it closes, the text it sets -- is `desk.dispositions.table`'s.

A placement ruling is not a type of its own. It is a ruling of either name
that carries `to`, naming the move by its two addresses: its side says whose
text stands and `to` says which record it is for, and the move's own pass
decides what each side means there.
"""

from dataclasses import dataclass
from typing import Any, ClassVar, Self

from comment_review.desk.proof.answer import answer_type
from comment_review.desk.proof.mark import (
    INSTRUCTION_NAMES,
    as_text,
    filled,
    paragraph_problems,
    read_text,
)
from comment_review.desk.proof.source import Source, checked
from comment_review.desk.proof.source import problems as source_entry_problems
from comment_review.desk.proof.wire import surrogate_problems, unknown_field_problems
from comment_review.reading.addresser import is_matter

ORIGINAL = "original"
CHIEF = "copy-chief"


@dataclass(frozen=True)
class Disposition:
    """What every chief's ruling carries, at a place or on a move's placement.

    Never built itself: a ruling is one of the types below.

    Attributes:
        address: the place, or a move's origin.
        side: the side named, "" where the entry named none -- `taken_side`
            is the side the ruling takes.
        reason: why, in prose.
        to: a placement ruling's destination, naming the move with `address`
            as a placement answer does. Empty on a ruling at a place.
    """

    address: str
    side: str
    reason: str
    to: str

    #: The ruling's name -- `answer` on the wire.
    name: ClassVar[str]
    #: The fields that must be filled, besides `address` and `reason`.
    owes: ClassVar[tuple[str, ...]]
    #: The fields that must be given as text, which may be empty.
    owes_given: ClassVar[tuple[str, ...]] = ()
    #: The side taken where the entry names none -- `CHIEF` on `recast`, ""
    #: where the ruling must name its own.
    default_side: ClassVar[str] = ""
    #: Whether this ruling is admitted on a `Series.COVERS` (`f`) place.
    admitted_on_matter: ClassVar[bool] = False
    #: Scalar wire keys carried on every ruling entry.
    SCALAR_FIELDS = ("address", "side", "prose", "reason", "to")
    #: All top-level wire keys accepted by `read`.
    FIELDS = (*SCALAR_FIELDS, "answer", "sources")

    @property
    def taken_side(self) -> str:
        """The side this ruling takes: its own, or where it names none, its type's."""
        return self.side or self.default_side

    def _prose(self) -> str:
        """This ruling's `prose` as the wire carries it; "" where it takes none."""
        return ""

    def _sources(self) -> tuple[Source, ...]:
        """This ruling's `sources` as the wire carries them; () where it takes none."""
        return ()

    def serialize(self) -> dict:
        """This ruling as a ruling carries it; its name is `answer` on the wire."""
        wire: dict[str, Any] = {
            "address": self.address,
            "side": self.side,
            "prose": self._prose(),
            "reason": self.reason,
            "to": self.to,
            "answer": self.name,
        }
        sources = self._sources()
        if sources:
            wire["sources"] = list(sources)
        return wire

    @classmethod
    def read(cls, where: str, data: dict) -> "tuple[Self | None, list[str]]":
        """One entry naming this ruling, read as this type.

        Unknown top-level keys, non-string scalar fields, cross-type fields,
        and disallowed `f`-series rulings are refused.

        Returns:
            `(ruling, [])`, or `(None, [one message per broken rule])`.
        """
        out: list[str] = unknown_field_problems(where, cls.name, data, cls.FIELDS)
        values: dict[str, str] = {}
        for key in cls.SCALAR_FIELDS:
            text, why = read_text(where, key, data.get(key))
            values[key] = text
            out += why
        if not filled(values["address"]):
            out.append(f"{where}: {cls.name} needs the `address`")
        if not filled(values["reason"]):
            out.append(f"{where}: {cls.name} needs a `reason`")
        if not cls.admitted_on_matter and (
            is_matter(values["address"]) or is_matter(values["to"])
        ):
            out.append(f"{where}: {cls.name} is not admitted on an f place")
        out += [
            f"{where}: {cls.name} needs `{key}`"
            for key in cls.owes
            if not filled(values[key])
        ]
        out += [
            f"{where}: {cls.name} needs `{key}`"
            for key in cls.owes_given
            if not isinstance(data.get(key), str)
        ]
        out += surrogate_problems(where, ((key, data.get(key)) for key in values))
        own, own_problems = cls._read_own(where, data, values)
        out += own_problems
        if out:
            return None, out
        return (
            cls(
                address=values["address"],
                side=values["side"],
                reason=values["reason"],
                to=values["to"],
                **own,
            ),
            [],
        )

    @classmethod
    def _read_own(
        cls, where: str, data: dict, values: dict[str, str]
    ) -> tuple[dict[str, Any], list[str]]:
        """This type's own fields and any validation problems."""
        return {}, []


@dataclass(frozen=True)
class TakenInRuling(Disposition):
    """`taken_in`: the side it names -- a role's, or the original -- stands."""

    name: ClassVar[str] = "taken_in"
    owes: ClassVar[tuple[str, ...]] = ("side",)
    admitted_on_matter: ClassVar[bool] = True

    @classmethod
    def _read_own(
        cls, where: str, data: dict, values: dict[str, str]
    ) -> tuple[dict[str, Any], list[str]]:
        problems: list[str] = []
        if values["prose"]:
            problems.append(f"{where}: {cls.name} takes no `prose`")
        raw_sources = data.get("sources")
        if raw_sources is not None and (
            not isinstance(raw_sources, list) or raw_sources
        ):
            problems.append(f"{where}: {cls.name} takes no `sources`")
        return {}, problems


@dataclass(frozen=True)
class RecastRuling(Disposition):
    """`recast`: the chief's own prose stands.

    Attributes:
        prose: the paragraph as the chief sets it; empty drops the paragraph
            whole.
        sources: optional `{cite, verbatim}` evidence entries supplied by the
            chief for the recast.
    """

    prose: str
    sources: tuple[Source, ...] = ()

    name: ClassVar[str] = "recast"
    owes: ClassVar[tuple[str, ...]] = ()
    owes_given: ClassVar[tuple[str, ...]] = ("prose",)
    default_side: ClassVar[str] = CHIEF

    def _prose(self) -> str:
        return self.prose

    def _sources(self) -> tuple[Source, ...]:
        return self.sources

    @classmethod
    def _read_own(
        cls, where: str, data: dict, values: dict[str, str]
    ) -> tuple[dict[str, Any], list[str]]:
        problems: list[str] = []
        if values["to"]:
            problems.append(f"{where}: {cls.name} takes no `to`")
        if values["side"] and values["side"] != CHIEF:
            problems.append(
                f"{where}: {cls.name} takes no non-chief `side` ({values['side']!r})"
            )
        if "prose" in data and isinstance(data.get("prose"), str):
            problems += paragraph_problems(
                where,
                cls.name,
                "prose",
                values["prose"],
                "",
                may_empty=True,
                address=values["address"],
            )
        raw_sources = data.get("sources")
        if raw_sources is None:
            return ({} if problems else {"prose": values["prose"], "sources": ()}), (
                problems
            )
        if not isinstance(raw_sources, list):
            return {}, [*problems, f"{where}: `sources` must be a list"]
        listed = tuple(raw_sources)
        why = source_entry_problems(where, listed)
        if why or problems:
            return {}, [*problems, *why]
        return {"prose": values["prose"], "sources": checked(listed)}, []


#: The ruling types, for the message that names what the chief may give.
RULINGS: tuple[type[Disposition], ...] = (TakenInRuling, RecastRuling)


def disposition_type(name: str) -> type[Disposition] | None:
    """The type a ruling named `name` is read as, or None for no ruling."""
    match name:
        case "taken_in":
            return TakenInRuling
        case "recast":
            return RecastRuling
        case _:
            return None


def read_disposition(
    where: str, entry: object
) -> "tuple[Disposition | None, list[str]]":
    """One entry read as the type its name names, or named problems.

    An entry that is not an object is refused, and so is a name that is a
    role's instruction or answer, or no ruling's at all -- each as one message,
    with nothing else asked of it. Every other refusal is the type's own read.
    """
    if not isinstance(entry, dict):
        return None, [f"{where}: a ruling must be an object"]
    data: dict = entry
    name = as_text(data.get("answer"))
    if name in INSTRUCTION_NAMES or answer_type(name) is not None:
        return None, [
            f"{where}: `{name}` is a role's answer; the chief's `--ruling` is owed here"
        ]
    kind = disposition_type(name)
    if kind is None:
        names = ", ".join(sorted(one.name for one in RULINGS))
        return None, [f"{where}: `--ruling` (`answer`) must be one of {names}"]
    return kind.read(where, data)
