"""One role's copy of the binder -- what goes out, and what comes back.

`flows.distribute.seed` deals one to an editorial role; the role fills it and
hands it back, and a master proof carries the copies its stage collated.
"""

from copy import deepcopy
from dataclasses import dataclass

from comment_review.desk.proof.mark import (
    Instruction,
    a_type,
    filled,
    read_member,
    read_text,
)
from comment_review.desk.proof.sheet import Sheet
from comment_review.desk.proof.wire import _written
from comment_review.desk.stages import COPY_ACTORS
from comment_review.differences import (
    DEFAULT_WRAP_WIDTH,
    validate_wrap_width,
    wrap_width_problem,
)
from comment_review.read_from import read_from_problem
from comment_review.reading.series import ADDRESSED


@dataclass(frozen=True)
class EditCopy:
    """One role's copy of the binder -- what goes out, and what comes back.

    Attributes:
        role: the editorial role it was seeded for and that filled it. It is
            what an outcome is decided from and what a place is sent back to.
        read_from: `{root}`, and `stage` where `stage open` built the tree
            -- which tree this copy was gathered from, so a later role can
            know it holds a stage's tree and not the checkout.
        stage: the stage this copy was dealt in, as the run's topology names
            it, or "" where the seed was handed no stage. A refusal names it,
            so a role reads which stage's row refused its ruling, and the
            collate handler folds a copy only in the stage it names.
        admits: the instructions this stage's roles may file, by name, or
            empty for every one of them.
            Each is one of the seven instructions.
            It rides on the copy for the reason `read_from` does: the rule
            is about the artifact in hand, so `commands/mark.py` and
            `commands/check.py` hold a copy to it without being handed the
            run's topology beside it. `flows.bus._on_copies` holds the
            returned marks to the stage's own row instead.
        sheets: one per page.
        dispatched: the copies folded into this chief edit copy, as the jacket
            names them; empty for role copies and copies built without a jacket.
        wrap_width: column wrap width recorded for the run's comment merges.
        cap: line cap this stage dealt under; 0 imposes no line floor.
        series: series letters this stage dealt; empty imposes no restriction.
    """

    role: str
    read_from: dict
    sheets: tuple[Sheet, ...]
    stage: str = ""
    admits: tuple[str, ...] = ()
    dispatched: tuple[str, ...] = ()
    wrap_width: int = DEFAULT_WRAP_WIDTH
    cap: int = 0
    series: tuple[str, ...] = ()

    @classmethod
    def seed(
        cls,
        role: str,
        read_from: dict,
        sheets: list,
        stage: str = "",
        admits: list | None = None,
        dispatched: list | None = None,
        wrap_width: int = DEFAULT_WRAP_WIDTH,
        cap: int = 0,
        series: list | tuple[str, ...] | None = None,
    ) -> dict:
        """One edit_copy as the wire dict `flows.distribute.seed` hands out.

        Args:
            role: the editorial role this copy is for.
            read_from: `{root}`, and `stage` where one was stamped -- which
                tree it was gathered from.
            sheets: one `Sheet.seed` dict per page.
            stage: the stage being dealt, or "" where the caller names none.
            admits: the instructions its roles may file, or None for all.
            dispatched: the copies folded into this chief edit copy, or None.
            wrap_width: column wrap width for the run (integer >= 1).
            cap: line cap this stage deals under (integer >= 0).
            series: series letters this stage deals, or None for all.

        Returns:
            `{role, read_from, sheets, stage, admits, dispatched, wrap_width,
            cap, series}`.
            ! `read_from` is copied, not aliased, as `bind`, `deserialize` and
            the bus's `_on_copies` all do with this field: a caller mutating its
            own dict afterward cannot change what this copy holds.
        """
        validate_wrap_width(wrap_width)
        if isinstance(cap, bool) or not isinstance(cap, int) or cap < 0:
            raise ValueError(f"cap must be a whole number of lines, not {cap!r}")
        series_list = list(series or [])
        outside = [one for one in series_list if one not in ADDRESSED]
        if outside:
            raise ValueError(
                f"series entry {outside[0]!r} is not one of {', '.join(ADDRESSED)}"
            )
        return _written(
            cls,
            {
                "role": role,
                "read_from": {**read_from},
                "sheets": deepcopy(sheets),
                "stage": stage,
                "admits": list(admits or []),
                "dispatched": list(dispatched or []),
                "wrap_width": wrap_width,
                "cap": cap,
                "series": series_list,
            },
        )

    @classmethod
    def deserialize(
        cls, where: str, data: object
    ) -> "tuple[EditCopy | None, list[str]]":
        """One edit_copy and every sheet under it, checked.

        ! Every bad sheet is reported, not the first. A copy handed back with two
        malformed sheets is two things to fix, and a parse that stopped at the
        first would make the second invisible until the next run.

        Args:
            where: how to name this copy in a message.
            data: one edit_copy, as `flows.distribute.seed` builds one.

        Returns:
            `(EditCopy, [])` or `(None, [messages])`. A `stage` that is not a
            string, an `admits` that is not a list, and an `admits` entry that
            names no instruction are each refused by name. An absent or null
            `stage` reads as "", no stage named; an absent or null `admits` as
            empty, every instruction admitted -- what a copy seeded without a
            stage row carries.
        """
        if not isinstance(data, dict):
            return None, [f"{where}: an edit_copy must be an object"]
        # !! Declared, not narrowed, because the read at `checked["read_from"]`
        # below sits past a loop. An `isinstance` narrow is invalidated at a loop
        # back-edge, so `ty` loses it before that read; an explicit annotation is
        # a declaration and survives.
        checked: dict = data
        role = checked.get("role")
        if not filled(role):
            return None, [f"{where}: an edit_copy needs the `role` that wrote it"]
        if role not in COPY_ACTORS:
            return None, [
                f"{where}: role {role!r} is not one of {', '.join(COPY_ACTORS)}"
            ]
        why_header = read_from_problem(checked)
        if why_header:
            return None, [f"{where}: {role}'s {why_header}"]
        raw_sheets = checked.get("sheets")
        if not isinstance(raw_sheets, list):
            return None, [f"{where}: {role} needs a `sheets` list"]
        sheets: list[Sheet] = []
        problems: list[str] = []
        for i, raw in enumerate(raw_sheets, 1):
            sheet, why = Sheet.deserialize(f"{where}: {role} sheet {i}", raw)
            if sheet is None:
                problems += why
            else:
                sheets.append(sheet)
        stage, why = read_text(f"{where}: {role}", "stage", checked.get("stage"))
        problems += why
        admits, why = _admits_of(f"{where}: {role}", checked.get("admits"))
        problems += why
        dispatched, why = _dispatched_of(f"{where}: {role}", checked.get("dispatched"))
        problems += why
        raw_width = checked.get("wrap_width", DEFAULT_WRAP_WIDTH)
        width_why = wrap_width_problem(raw_width)
        if width_why:
            problems.append(f"{where}: {role}: {width_why}")
            wrap_width = DEFAULT_WRAP_WIDTH
        else:
            wrap_width = raw_width
        raw_cap = checked.get("cap")
        if raw_cap is None:
            cap = 0
        elif isinstance(raw_cap, bool) or not isinstance(raw_cap, int) or raw_cap < 0:
            problems.append(f"{where}: {role}: `cap` must be a whole number of lines")
            cap = 0
        else:
            cap = raw_cap
        series, why = _series_of(f"{where}: {role}", checked.get("series"))
        problems += why
        if problems:
            return None, problems
        return (
            EditCopy(
                role=role,
                # ! Copied, not aliased -- `bind`, `seed` and the bus's `_on_copies`
                # all do the same with this field, so a caller mutating its own
                # dict cannot change what a parsed copy already holds.
                read_from={**checked["read_from"]},
                sheets=tuple(sheets),
                stage=stage,
                admits=admits,
                dispatched=dispatched,
                wrap_width=wrap_width,
                cap=cap,
                series=series,
            ),
            [],
        )

    def serialize(self) -> dict:
        """This edit_copy as the wire dict, the shape `seed` writes.

        ! `read_from` is copied, not aliased, matching `seed` and every other
        producer of this field.
        """
        wire = {
            "role": self.role,
            "read_from": {**self.read_from},
            "sheets": [sheet.serialize() for sheet in self.sheets],
            "stage": self.stage,
            "admits": list(self.admits),
            "dispatched": list(self.dispatched),
            "wrap_width": self.wrap_width,
            "cap": self.cap,
            "series": list(self.series),
        }
        return wire


def _admits_of(where: str, value: object) -> "tuple[tuple[str, ...], list[str]]":
    """A copy's `admits`, each entry one of the seven, or one problem per bad one.

    Absent or null is empty -- every instruction admitted.
    """
    if value is None:
        return (), []
    if not isinstance(value, list):
        return (), [
            f"{where}: `admits` must be a list of instructions, not {a_type(value)}"
        ]
    admits: list[str] = []
    problems: list[str] = []
    for one in value:
        member, why = read_member(where, "admits", one, Instruction)
        problems += why
        if member is not None:
            admits.append(str(member))
    return tuple(admits), problems


def _dispatched_of(where: str, value: object) -> "tuple[tuple[str, ...], list[str]]":
    """A chief copy's `dispatched` copy names, or one problem when malformed."""
    if value is None:
        return (), []
    if not isinstance(value, list) or not all(isinstance(one, str) for one in value):
        return (), [f"{where}: `dispatched` must list copy names"]
    return tuple(str(one) for one in value), []


def _series_of(where: str, value: object) -> "tuple[tuple[str, ...], list[str]]":
    """A copy's `series` letters, each addressed, or one problem per bad entry."""
    if value is None:
        return (), []
    if not isinstance(value, list):
        return (), [
            f"{where}: `series` must be a list of series letters, not {a_type(value)}"
        ]
    out: list[str] = []
    problems: list[str] = []
    for one in value:
        if not isinstance(one, str) or one not in ADDRESSED:
            problems.append(
                f"{where}: `series` entry {one!r} is not one of {', '.join(ADDRESSED)}"
            )
        else:
            out.append(one)
    return tuple(out), problems
