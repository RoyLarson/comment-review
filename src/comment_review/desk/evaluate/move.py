"""The passes that find a move on the places and decide its placement.

    moves_in         every move filed on the places, with its movers and readers
    placement_pass   one move's placement, from what was filed and answered
    decide_ends      a final placement, written onto the two place records
    cover_ends       the ends the chief's placement ruling decides
    keep_ends        an agreed move's ends, refused a ruling that restores one
    keep_movers      an agreed move's ends, refused a mover's withdraw at one
    hold_ends        an undecided placement, held on its two ends

The move itself -- its fields, its placements and its name -- is
`desk.proof.move`.
"""

from typing import assert_never

from comment_review.desk.answers.table import (
    ANSWERS,
    PlacementAnswerRow,
    PlacementEffect,
    SideAnswerRow,
    SideEffect,
    asks_human,
)
from comment_review.desk.marks.table import INSTRUCTIONS, Stance
from comment_review.desk.proof.answer import Question
from comment_review.desk.proof.disposition import CHIEF, ORIGINAL, Disposition
from comment_review.desk.proof.mark import Touch
from comment_review.desk.proof.move import FINAL, UNDECIDED, Move, Placement, key_of
from comment_review.desk.proof.place import Filed, Place
from comment_review.desk.proof.state import State
from comment_review.reading.addresser import is_matter


def moves_in(
    places: dict[str, Place], recorded: dict[str, "Move"] | None = None
) -> dict[str, Move]:
    """Every move filed on these places, carrying what the record holds of each.

    A move is a placement mark found at its origin, where it is filed with
    `Touch.ORIGIN`, and named by its two addresses. A move the record holds
    and no place files any longer -- withdrawn -- keeps its record with no
    movers, so its final placement is still reported.

    Args:
        places: address -> place, as the fold holds them.
        recorded: key -> move, as the proof last recorded them; None at the
            first fold.

    Returns:
        key -> move, movers and readers derived from these places.
    """
    out: dict[str, Move] = dict(recorded or {})
    for move in out.values():
        move.filed = {}
    for place in places.values():
        for one in place.filed:
            mark = one.mark
            move_mark = INSTRUCTIONS[mark.instruction].as_move(mark)
            if one.touch is not Touch.ORIGIN or move_mark is None:
                continue
            written = INSTRUCTIONS[mark.instruction].places(mark)
            destination = next(
                (where for where, touch in written if touch is Touch.DESTINATION), ""
            )
            if not destination:
                continue
            key = key_of(place.address, destination)
            move = out.setdefault(key, Move(place.address, destination))
            move.filed[one.role] = move_mark
    for move in out.values():
        ends = (places.get(move.origin), places.get(move.destination))
        move.readers = tuple(
            sorted({role for end in ends if end for role in end.readers})
        )
        move.movers = dict(move.filed)
    return out


def note_prior_stage(place: Place) -> None:
    """Attach an advisory note naming `place.prior_stage` once when set."""
    if not place.prior_stage:
        return
    note = f"{CHIEF}: stage {place.prior_stage}: {place.prior_reason}"
    if note not in place.notes:
        place.notes = (*place.notes, note)


def placement_pass(
    move: Move,
    places: dict[str, Place],
    turn: int,
    *,
    downstream_readers: bool = False,
) -> Move:
    """Decide one move's placement from what was filed at its ends and answered.

    A mover's filing is its agreement. The roles owed a say are the readers
    of either page, less the movers, less a role whose every mark at both
    ends defers; an answer up to `turn` narrows them. A move with one mover
    and no other such reader stays open with no role owed, for the chief's
    placement ruling. A final placement is left as it is.

    Each later vote replaces the role's earlier vote. Deferral removes its
    prior acceptance or contest and leaves other readers owing their say.
    A mover that withdrew has had its say: it is not owed one on the movers
    left, it is not the second party a lone mover needs, and a second
    withdraw from it changes nothing.

    Args:
        move: the move, its movers and readers from `moves_in`.
        places: the fold's places, where its two ends are read.
        turn: the last turn whose placement answers are applied.
        downstream_readers: when True, a lone mover settles as agreed because
            a later non-compaction multi-role stage reads the result.

    Returns:
        `move`, decided.
    """
    ends = [
        end for end in (places.get(move.origin), places.get(move.destination)) if end
    ]
    reasons: list[str] = []
    for end in ends:
        for one in end.filed:
            if INSTRUCTIONS[one.mark.instruction].pairs(one.mark) is Stance.UNSETTLABLE:
                reasons.append(
                    f"{one.role}: human query must be replaced before folding: "
                    f"{one.mark.reason}"
                )
    reasons += [
        f"{role}: human query must be replaced before folding: {answer.reason}"
        for at, answers in move.answers.items()
        if at <= turn
        for role, answer in answers.items()
        if asks_human(answer)
    ]
    if reasons:
        move.placement, move.reasons, move.owed = Placement.REFUSED, tuple(reasons), ()
        return move
    if move.placement in FINAL and move.disposition is None:
        return move
    deferring = _deferring_on(move, places)
    movers = dict(move.filed)
    accepted: set[str] = set()
    stetted: set[str] = set()
    withdrawn: set[str] = set()
    for at in sorted(t for t in move.answers if t <= turn):
        for role, answer in move.answers[at].items():
            row = ANSWERS.get((answer.question, answer.name))
            if row is None or answer.question is not Question.PLACEMENT:
                reasons.append(f"{role}: {answer.name} is not an answer to a placement")
                continue
            if not isinstance(row, PlacementAnswerRow):
                reasons.append(f"{role}: expected a placement row")
                continue
            effect = row.effect(answer)
            if not isinstance(effect, PlacementEffect):
                reasons.append(f"{role}: invalid placement effect")
                continue
            match effect:
                case PlacementEffect.ACCEPTS:
                    accepted.add(role)
                    stetted.discard(role)
                    deferring.discard(role)
                case PlacementEffect.CONTESTS:
                    stetted.add(role)
                    accepted.discard(role)
                    deferring.discard(role)
                case PlacementEffect.REMOVES:
                    if role in movers:
                        movers.pop(role)
                        withdrawn.add(role)
                    elif role not in withdrawn:
                        reasons.append(
                            f"{role}: only the role that filed a move withdraws it --"
                            " stet it to keep the paragraph where it is"
                        )
                case PlacementEffect.HUMAN_QUERY:
                    reasons.append(
                        f"{role}: human query must be replaced before folding: "
                        f"{answer.reason}"
                    )
                case PlacementEffect.DEFERS:
                    accepted.discard(role)
                    stetted.discard(role)
                    deferring.add(role)
                case _:
                    assert_never(effect)
    move.movers = movers
    move.reasons, move.owed = tuple(reasons), ()
    if reasons:
        move.placement = Placement.REFUSED
    elif not movers:
        move.placement = Placement.WITHDRAWN
    elif stetted:
        move.placement = Placement.CONTESTED
        move.owed = tuple(sorted((set(movers) | stetted) - deferring))
    else:
        owed = set(move.readers) - set(movers) - deferring - accepted - withdrawn
        move.owed = tuple(sorted(owed))
        # A move no role but its one mover read is put to the chief, owed to
        # no role, unless a later multi-role stage reads its result; moves
        # touching `Series.COVERS` (`f`) stay open for human approval and chief
        # ruling regardless of downstream stages.
        touches_matter = any(
            is_matter(addr) for addr in (move.origin, move.destination)
        )
        unread = (
            len(movers) == 1
            and not (set(move.readers) - set(movers) - deferring - withdrawn)
            and (touches_matter or not downstream_readers)
        )
        prior_ends = [end for end in ends if end.prior_stage]
        if owed:
            move.placement = Placement.OPEN
        elif prior_ends and move.disposition is None:
            move.placement = Placement.CONTESTED
        elif unread:
            move.placement = Placement.OPEN
        else:
            move.placement = Placement.AGREED
    if move.disposition is not None:
        _ruled(move, move.disposition)
    return move


def _deferring_on(move: Move, places: dict[str, Place]) -> set[str]:
    """The roles whose every mark at either end of this move defers."""
    stances: dict[str, set[Stance]] = {}
    for address in (move.origin, move.destination):
        end = places.get(address)
        for one in end.filed if end else ():
            stance = INSTRUCTIONS[one.mark.instruction].pairs(one.mark)
            stances.setdefault(one.role, set()).add(stance)
    return {role for role, held in stances.items() if held == {Stance.DEFERS}}


def _ruled(move: Move, ruling: Disposition) -> None:
    """The chief's placement ruling, applied to the move the roles left.

    Only an undecided move takes one. The original keeps the paragraph where
    it is; a mover's side agrees the move as that mover filed it, and any
    other mover's filing comes off when the placement is decided.
    """
    if move.placement not in UNDECIDED:
        move.placement, move.reasons = (
            Placement.REFUSED,
            (f"{CHIEF}: a placement that is {move.placement} takes no ruling",),
        )
    elif ruling.taken_side == ORIGINAL:
        move.movers, move.placement = {}, Placement.WITHDRAWN
    elif ruling.taken_side in move.movers:
        move.movers = {ruling.taken_side: move.movers[ruling.taken_side]}
        move.placement = Placement.AGREED
    else:
        move.placement, move.reasons = (
            Placement.REFUSED,
            (
                f"{CHIEF}: a placement is taken in from a mover or the original,"
                f" and {ruling.taken_side!r} filed no move here",
            ),
        )
    move.owed = ()


def _is_this_move(one: Filed, move: Move) -> bool:
    """Whether this filing writes this move's origin and destination, in that order.

    Ordered, not as a set of two addresses: a move the other way between the
    same two places is another move, and settling this one leaves it filed.
    """
    written = INSTRUCTIONS[one.mark.instruction].places(one.mark)
    return (move.origin, Touch.ORIGIN) in written and (
        move.destination,
        Touch.DESTINATION,
    ) in written


def decide_ends(move: Move, places: dict[str, Place]) -> None:
    """Take off the two ends the filings a final placement no longer stands on.

    `decision-log.md Process: #205`: an agreed move stays filed at both ends,
    and each end is decided against the move itself -- its row sets the
    remainder at the origin and the arrival at the destination. AGREED: a
    mover the placement did not keep -- one that withdrew, or one the chief
    did not take in (`Process: #196`) -- comes off. WITHDRAWN: every filing
    of this move comes off. Nothing is added.
    """
    if move.placement not in FINAL:
        return
    for end in (places.get(move.origin), places.get(move.destination)):
        if end is None:
            continue
        end.filed = [
            one
            for one in end.filed
            if not _is_this_move(one, move)
            or (move.placement is Placement.AGREED and one.role in move.movers)
        ]


def cover_ends(move: Move, places: dict[str, Place]) -> None:
    """Decide the ends a move the chief took in from its mover sets, and no more.

    The chief's placement ruling is the second party at each end whose one
    side is the mover's and reads exactly as the move sets it there: the
    remainder at the origin, the arrival at the destination. Such an end is
    carried to nobody (`passes._from_sides`) and is decided here, so the two
    ends are never ruled apart. A role that deferred on the move is not owed
    a say at either end, even one it filed nothing at, since the move it
    declined to read is what sets that end. An end where the mover changed
    more than the move sets, or that a role holding a view is owed, stays
    carried, for its own ruling.
    """
    ruling = move.disposition
    if (
        move.placement is not Placement.AGREED
        or ruling is None
        or ruling.taken_side not in move.movers
    ):
        return
    mark = move.movers[ruling.taken_side]
    row = INSTRUCTIONS[mark.instruction]
    deferring = _deferring_on(move, places)
    for address, touch in (
        (move.origin, Touch.ORIGIN),
        (move.destination, Touch.DESTINATION),
    ):
        end = places.get(address)
        if end is None:
            continue
        if not (
            end.state is State.COMPOSED
            or (end.state is State.CONTESTED and bool(end.prior_stage))
        ):
            continue
        if set(end.owed) - deferring:
            continue
        if set(end.sides) != {ruling.taken_side}:
            continue
        sets = row.sets(mark, touch, end.base)
        if end.sides[ruling.taken_side] == (end.base if sets is None else sets):
            end.state, end.question, end.owed = State.STANDS, None, ()


def keep_ends(move: Move, places: dict[str, Place]) -> None:
    """Refuse a chief's ruling that puts an end of an agreed move back as it was.

    An agreed move is approved whole. A ruling at one end that sets the end's
    base -- `taken_in original`, or a `recast` to that text -- would leave the
    paragraph at both ends or at neither while the move reads agreed. A ruling
    that keeps the move's text, or a further mark on it, stands.
    """
    if move.placement is not Placement.AGREED:
        return
    for end in (places.get(move.origin), places.get(move.destination)):
        if end is None or end.disposition is None or end.state is not State.STANDS:
            continue
        if end.text is None or end.text == end.base:
            end.state, end.text, end.reasons = (
                State.REFUSED,
                None,
                (
                    f"{CHIEF}: the ruling at {end.address} puts back the text the"
                    f" agreed move {move.key} changed here, which splits the move;"
                    " withdraw a move on its placement, where `taken_in original`"
                    " takes it off both ends, and at an end rule the move's text"
                    " or a further mark",
                ),
            )


def keep_movers(move: Move, places: dict[str, Place], turn: int) -> None:
    """Refuse a mover's `withdraw` on the words at one end of an agreed move.

    The withdraw takes the mover's side off that end alone, so the end is
    decided without the move while the other end keeps it: the paragraph would
    stand at both ends or at neither. A move is withdrawn on its placement.

    Args:
        move: the move whose ends are kept.
        places: the fold's places, where its two ends are read. Mutated.
        turn: the last turn whose answers are applied.
    """
    if move.placement is not Placement.AGREED:
        return
    for end in (places.get(move.origin), places.get(move.destination)):
        if end is None or end.state is State.REFUSED:
            continue
        withdrew = sorted(
            {
                role
                for at, by_role in end.answers.items()
                if at <= turn
                for role, answer in by_role.items()
                if role in move.movers
                and isinstance(
                    row := ANSWERS.get((answer.question, answer.name)), SideAnswerRow
                )
                and row.effect(answer) is SideEffect.REMOVES
            }
        )
        if withdrew:
            end.state, end.text, end.reasons = (
                State.REFUSED,
                None,
                tuple(
                    f"{role}: a withdraw at {end.address} takes the agreed move"
                    f" {move.key} off this end alone, which splits the move;"
                    " withdraw the move on its placement, which takes it off"
                    " both ends"
                    for role in withdrew
                ),
            )


def hold_ends(move: Move, places: dict[str, Place]) -> None:
    """Hold a move's two ends to its placement while it is not final.

    While placement is unresolved, ends marked `refused` retain that state.
    The remaining ends become `to-come`, with their text and questions cleared.

    Args:
        move: the move whose ends are held.
        places: the fold's places, where its two ends are read. Mutated.
    """
    if move.placement in FINAL:
        return
    ends = [
        end for end in (places.get(move.origin), places.get(move.destination)) if end
    ]
    for end in ends:
        if move.placement is Placement.CONTESTED and move.disposition is None:
            note_prior_stage(end)
        if end.state is not State.REFUSED:
            end.state, end.text, end.question, end.owed = (
                State.TO_COME,
                None,
                None,
                (),
            )
