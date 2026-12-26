"""Post-fold `ChiefCopy`: settled places and agreed moves from a closed proof.

A `ChiefCopy` carries no editorial marks and no role field. Each `ChiefPlace`
records one place's settled outcome (`stands`, `set`, or `deleted`), its base
and final raw text, surviving roles, reason, cited sources, and any authored
multi-role `composed_sides`. Each `ChiefMove` records an agreed move even when
its origin or destination paragraph was later edited or recast.
"""

from dataclasses import dataclass, field
from enum import StrEnum, auto
from typing import cast

from comment_review.desk.proof.mark import (
    a_type,
    filled,
    names_a_place,
    paragraph_problems,
    read_member,
)
from comment_review.desk.proof.source import Source, checked
from comment_review.desk.proof.source import problems as source_entry_problems
from comment_review.desk.proof.wire import surrogate_problems, unknown_field_problems
from comment_review.differences import DEFAULT_WRAP_WIDTH, wrap_width_problem
from comment_review.reading.addresser import folded, holds_carriage_return
from comment_review.reading.context import ReadingContext
from comment_review.reading.context_io import context_from_wire, context_to_wire

#: Wire format version for post-fold `ChiefCopy` documents.
CHIEF_COPY_FORMAT = 1


class PlaceOutcome(StrEnum):
    """What a closed stage decided for one place."""

    @staticmethod
    def _generate_next_value_(
        name: str, start: int, count: int, last_values: list[str]
    ) -> str:
        return name.lower()

    STANDS = auto()
    SET = auto()
    DELETED = auto()


def _read_str_fields(
    where: str, owner: str, data: dict, keys: tuple[str, ...]
) -> tuple[dict[str, str], list[str]]:
    """Read required string fields from `data` and check for lone surrogates."""
    values: dict[str, str] = {}
    problems: list[str] = []
    for key in keys:
        raw = data.get(key)
        if key not in data or not isinstance(raw, str):
            problems.append(
                f"{where}: {owner} `{key}` must be a string, not {a_type(raw)}"
            )
            values[key] = ""
        else:
            values[key] = raw
    problems += surrogate_problems(where, ((key, values[key]) for key in keys))
    return values, problems


def _place_address_problems(
    where: str, owner: str, field_name: str, value: str
) -> list[str]:
    """Validate that `value` names a filled `path@cue` place with no CR."""
    if not filled(value):
        return [f"{where}: {owner} needs `{field_name}`"]
    if holds_carriage_return(value):
        return [f"{where}: {owner} `{field_name}` {value!r} holds CR"]
    if not names_a_place(value):
        return [f"{where}: {owner} `{field_name}` {value!r} is not a `path@cue` place"]
    return []


def _read_str_tuple(
    where: str, field_name: str, raw: object, *, require_filled: bool = False
) -> tuple[tuple[str, ...], list[str]]:
    if raw is None:
        return (), []
    if not isinstance(raw, list):
        return (), [f"{where}: `{field_name}` must be a list of strings"]
    out: list[str] = []
    problems: list[str] = []
    for i, item in enumerate(raw, 1):
        if not isinstance(item, str) or (require_filled and not filled(item)):
            problems.append(
                f"{where}: `{field_name}` entry {i} must be a non-empty string"
                if require_filled
                else f"{where}: `{field_name}` entry {i} must be a string"
            )
        else:
            out.append(item)
    return tuple(out), problems


@dataclass(frozen=True)
class ChiefPlace:
    """One settled place carried by a post-fold `ChiefCopy`."""

    address: str
    anchor: str
    outcome: PlaceOutcome
    base: str
    text: str
    roles: tuple[str, ...]
    reason: str
    sources: tuple[Source, ...] = ()
    composed_sides: dict[str, str] = field(default_factory=dict)

    FIELDS = (
        "address",
        "anchor",
        "outcome",
        "base",
        "text",
        "roles",
        "reason",
        "sources",
        "composed_sides",
    )

    def __post_init__(self) -> None:
        """Detach caller-owned `composed_sides`."""
        object.__setattr__(self, "composed_sides", dict(self.composed_sides))

    def serialize(self) -> dict:
        """Serialize this settled place to its wire dict."""
        return {
            "address": self.address,
            "anchor": self.anchor,
            "outcome": str(self.outcome),
            "base": self.base,
            "text": self.text,
            "roles": list(self.roles),
            "reason": self.reason,
            "sources": list(self.sources),
            "composed_sides": dict(self.composed_sides),
        }

    @classmethod
    def deserialize(
        cls, where: str, entry: object
    ) -> "tuple[ChiefPlace | None, list[str]]":
        """Read and validate one `ChiefPlace` wire entry."""
        if not isinstance(entry, dict):
            return None, [f"{where}: a chief place must be an object"]
        data: dict = entry
        problems = unknown_field_problems(where, "chief_place", data, cls.FIELDS)
        values, str_problems = _read_str_fields(
            where, "chief_place", data, ("address", "anchor", "base", "text", "reason")
        )
        problems += str_problems
        address = values["address"]
        anchor = values["anchor"]
        base = values["base"]
        text = values["text"]
        reason = values["reason"]
        problems += _place_address_problems(where, "chief_place", "address", address)
        outcome, why = read_member(where, "outcome", data.get("outcome"), PlaceOutcome)
        problems += why
        roles, why = _read_str_tuple(
            where, "roles", data.get("roles"), require_filled=True
        )
        problems += why
        raw_sources = data.get("sources", [])
        if not isinstance(raw_sources, list):
            problems.append(f"{where}: `sources` must be a list")
            sources: tuple[Source, ...] = ()
        else:
            listed = tuple(raw_sources)
            problems += source_entry_problems(where, listed)
            sources = checked(listed) if not problems else ()
        raw_composed = data.get("composed_sides", {})
        composed_sides: dict[str, str] = {}
        if raw_composed is None:
            composed_sides = {}
        elif not isinstance(raw_composed, dict):
            problems.append(f"{where}: `composed_sides` must be an object")
        else:
            for key, val in raw_composed.items():
                if not isinstance(key, str) or not isinstance(val, str):
                    problems.append(
                        f"{where}: `composed_sides` must map strings to strings"
                    )
                else:
                    problems += surrogate_problems(
                        where,
                        (
                            (f"composed_sides key {key!r}", key),
                            (f"composed_sides[{key}]", val),
                        ),
                    )
                    composed_sides[key] = val
        if outcome is PlaceOutcome.STANDS and text != base:
            problems.append(
                f"{where}: stands chief_place requires `text` equal to `base`"
            )
        elif outcome is PlaceOutcome.DELETED:
            if text != "":
                problems.append(f"{where}: deleted chief_place requires empty `text`")
            if base == "":
                problems.append(
                    f"{where}: deleted chief_place requires non-empty `base`"
                )
        elif outcome is PlaceOutcome.SET:
            if text == base:
                problems.append(
                    f"{where}: set chief_place requires `text` different from `base`"
                )
            problems += paragraph_problems(
                where,
                "chief_place",
                "text",
                text,
                anchor,
                may_empty=False,
                address=address,
            )
        if problems or outcome is None:
            return None, problems
        return (
            cls(
                address=address,
                anchor=anchor,
                outcome=outcome,
                base=base,
                text=text,
                roles=roles,
                reason=reason,
                sources=sources,
                composed_sides=composed_sides,
            ),
            [],
        )


@dataclass(frozen=True)
class ChiefMove:
    """One agreed move preserved across subsequent edits or recasts."""

    origin: str
    destination: str
    snippet: str
    roles: tuple[str, ...]
    reason: str

    FIELDS = ("origin", "destination", "snippet", "roles", "reason")

    def serialize(self) -> dict:
        """Serialize this agreed move to its wire dict."""
        return {
            "origin": self.origin,
            "destination": self.destination,
            "snippet": self.snippet,
            "roles": list(self.roles),
            "reason": self.reason,
        }

    @classmethod
    def deserialize(
        cls, where: str, entry: object
    ) -> "tuple[ChiefMove | None, list[str]]":
        """Read and validate one `ChiefMove` wire entry."""
        if not isinstance(entry, dict):
            return None, [f"{where}: a chief move must be an object"]
        data: dict = entry
        problems = unknown_field_problems(where, "chief_move", data, cls.FIELDS)
        values, str_problems = _read_str_fields(
            where, "chief_move", data, ("origin", "destination", "snippet", "reason")
        )
        problems += str_problems
        origin = values["origin"]
        destination = values["destination"]
        snippet = values["snippet"]
        reason = values["reason"]
        for key, value in (("origin", origin), ("destination", destination)):
            problems += _place_address_problems(where, "chief_move", key, value)
        if (
            origin
            and destination
            and folded(origin)
            and folded(origin) == folded(destination)
        ):
            problems.append(
                f"{where}: chief_move `origin` and `destination` name the same place"
            )
        if not filled(snippet):
            problems.append(f"{where}: chief_move needs non-empty `snippet`")
        roles, why = _read_str_tuple(
            where, "roles", data.get("roles"), require_filled=True
        )
        problems += why
        if problems:
            return None, problems
        return (
            cls(
                origin=origin,
                destination=destination,
                snippet=snippet,
                roles=roles,
                reason=reason,
            ),
            [],
        )


@dataclass(frozen=True)
class ChiefSheet:
    """One page's settled places in a `ChiefCopy`."""

    path: str
    sha: str
    places: tuple[ChiefPlace, ...]
    reading: ReadingContext | None = None

    FIELDS = ("path", "sha", "places", "reading")

    def serialize(self) -> dict:
        """Serialize this sheet to its wire dict."""
        wire: dict[str, object] = {
            "path": self.path,
            "sha": self.sha,
            "places": [place.serialize() for place in self.places],
        }
        if self.reading is not None:
            wire["reading"] = context_to_wire(self.reading)
        return wire

    @classmethod
    def deserialize(
        cls, where: str, entry: object
    ) -> "tuple[ChiefSheet | None, list[str]]":
        """Read and validate one `ChiefSheet` wire entry, rejecting `marks`."""
        if not isinstance(entry, dict):
            return None, [f"{where}: a chief sheet must be an object"]
        data: dict = entry
        if "marks" in data:
            return None, [
                f"{where}: post-fold ChiefCopy rejects legacy `marks` entries"
            ]
        problems = unknown_field_problems(where, "chief_sheet", data, cls.FIELDS)
        path = data.get("path")
        if not filled(path):
            problems.append(f"{where}: chief_sheet needs `path`")
            path_str = ""
        else:
            path_str = path
        raw_sha = data.get("sha")
        if not isinstance(raw_sha, str):
            problems.append(
                f"{where}: chief_sheet `sha` must be a string, not {a_type(raw_sha)}"
            )
            sha = ""
        else:
            sha = raw_sha
        problems += surrogate_problems(where, (("path", path_str), ("sha", sha)))
        reading: ReadingContext | None = None
        if "reading" in data and data["reading"] is not None:
            reading, why = context_from_wire(where, data["reading"])
            problems += why
        raw_places = data.get("places")
        places: list[ChiefPlace] = []
        if not isinstance(raw_places, list):
            problems.append(f"{where}: chief_sheet needs a `places` list")
        else:
            for i, raw in enumerate(raw_places, 1):
                addr = raw.get("address") if isinstance(raw, dict) else None
                at = f"{where}: place {i}" + (f" at {addr}" if filled(addr) else "")
                place, why = ChiefPlace.deserialize(at, raw)
                if place is None:
                    problems += why
                else:
                    places.append(place)
        if problems:
            return None, problems
        return (
            cls(
                path=path_str,
                sha=sha,
                places=tuple(places),
                reading=reading,
            ),
            [],
        )


@dataclass(frozen=True)
class ChiefCopy:
    """The post-fold output of one closed stage."""

    format: int
    stage: str
    dispatched: tuple[str, ...]
    sheets: tuple[ChiefSheet, ...]
    moves: tuple[ChiefMove, ...] = ()
    wrap_width: int = DEFAULT_WRAP_WIDTH

    FIELDS = ("format", "stage", "wrap_width", "dispatched", "sheets", "moves")

    def serialize(self) -> dict:
        """Serialize this `ChiefCopy` to its wire dict."""
        return {
            "format": self.format,
            "stage": self.stage,
            "wrap_width": self.wrap_width,
            "dispatched": list(self.dispatched),
            "sheets": [sheet.serialize() for sheet in self.sheets],
            "moves": [move.serialize() for move in self.moves],
        }

    @classmethod
    def deserialize(
        cls, where: str, data: object
    ) -> "tuple[ChiefCopy | None, list[str]]":
        """Read and validate a post-fold `ChiefCopy`, rejecting marks/EditCopy JSON."""
        if not isinstance(data, dict):
            return None, [f"{where}: a chief copy must be an object"]
        checked_data: dict = data
        if "marks" in checked_data:
            return None, [f"{where}: post-fold ChiefCopy rejects legacy `marks` JSON"]
        if "role" in checked_data:
            return None, [
                f"{where}: post-fold ChiefCopy rejects EditCopy JSON (`role`)"
            ]
        if "edit_copies" in checked_data:
            return None, [
                f"{where}: post-fold ChiefCopy rejects MasterProof JSON (`edit_copies`)"
            ]
        problems = unknown_field_problems(where, "chief_copy", checked_data, cls.FIELDS)
        raw_format = checked_data.get("format")
        if type(raw_format) is not int or raw_format != CHIEF_COPY_FORMAT:
            problems.append(
                f"{where}: `format` must be the integer {CHIEF_COPY_FORMAT}"
            )
        raw_stage = checked_data.get("stage")
        if not isinstance(raw_stage, str):
            problems.append(
                f"{where}: `stage` must be a string, not {a_type(raw_stage)}"
            )
            stage = ""
        else:
            stage = raw_stage
        raw_width = checked_data.get("wrap_width", DEFAULT_WRAP_WIDTH)
        width_why = wrap_width_problem(raw_width)
        if width_why:
            problems.append(f"{where}: {width_why}")
            wrap_width = DEFAULT_WRAP_WIDTH
        else:
            wrap_width = cast(int, raw_width)
        dispatched, why = _read_str_tuple(
            where, "dispatched", checked_data.get("dispatched")
        )
        problems += why
        raw_sheets = checked_data.get("sheets")
        sheets: list[ChiefSheet] = []
        if not isinstance(raw_sheets, list):
            problems.append(f"{where}: chief copy needs a `sheets` list")
        else:
            for i, raw in enumerate(raw_sheets, 1):
                sheet, why = ChiefSheet.deserialize(f"{where}: sheet {i}", raw)
                if sheet is None:
                    problems += why
                else:
                    sheets.append(sheet)
        raw_moves = checked_data.get("moves", [])
        moves: list[ChiefMove] = []
        if not isinstance(raw_moves, list):
            problems.append(f"{where}: `moves` must be a list")
        else:
            for i, raw in enumerate(raw_moves, 1):
                move, why = ChiefMove.deserialize(f"{where}: move {i}", raw)
                if move is None:
                    problems += why
                else:
                    moves.append(move)
        problems += surrogate_problems(where, (("stage", stage),))
        if problems:
            return None, problems
        return (
            cls(
                format=CHIEF_COPY_FORMAT,
                stage=stage,
                dispatched=dispatched,
                sheets=tuple(sheets),
                moves=tuple(moves),
                wrap_width=wrap_width,
            ),
            [],
        )
