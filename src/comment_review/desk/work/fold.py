"""The Unit of Work: one fold over the places of a stage.

It hands the places to `desk.evaluate.passes.decide`, which runs the passes in
their one order, and commits -- every place decided, no place refused -- or
rolls back, in which case the flow saves nothing and the events are the
report. It reads no file and knows no container of the read or write end; the
flow derives the places and saves the result.

`asked` reads back which roles a carried-forward place is put to, for the
fold's own report, the batch, and the checks `flows.bus` runs on the fold's
result; `put_to` names the chief where that is no role.
"""

from copy import deepcopy
from dataclasses import dataclass, field

from comment_review.desk import report as events
from comment_review.desk.evaluate.move import moves_in
from comment_review.desk.evaluate.passes import decide_dispositions, decide_roles
from comment_review.desk.proof.disposition import CHIEF
from comment_review.desk.proof.move import Move, Placement, is_undecided
from comment_review.desk.proof.place import Place
from comment_review.desk.proof.state import CARRIED, State
from comment_review.differences import DEFAULT_WRAP_WIDTH


@dataclass
class Fold:
    """One stage's places, folded to a commit or a rollback in one pass.

    The fold finds its moves on its own places (`moves_in`), so a move's two
    ends are decided as one move whoever builds the fold. `recorded` is what
    the proof last saved of each move -- its placement and the answers on it
    -- and is empty at a stage's first fold.
    """

    places: dict[str, Place]
    recorded: dict[str, Move] = field(default_factory=dict)
    turn: int = 0
    downstream_readers: bool = False
    wrap_width: int = DEFAULT_WRAP_WIDTH
    events: list = field(default_factory=list)
    committed: bool = False
    moves: dict[str, Move] = field(init=False)
    role_places: tuple[Place, ...] = field(default=(), init=False)
    role_moves: tuple[Move, ...] = field(default=(), init=False)

    def __post_init__(self) -> None:
        """Find the moves filed on these places, keeping what `recorded` holds."""
        self.moves = moves_in(self.places, self.recorded)

    @property
    def decided(self) -> dict[str, Place]:
        """The places, if committed -- empty on a rollback, nothing to save."""
        return self.places if self.committed else {}

    @property
    def decided_moves(self) -> dict[str, Move]:
        """The moves, if committed -- empty on a rollback, nothing to save."""
        return self.moves if self.committed else {}

    def run(self) -> "Fold":
        """Decide every place, then commit or roll back.

        A place that carries advisory notes reports them beside whatever it
        came to, and the fold commits over them: an `Advised` is for the
        chief to read, not a reason to give up the round.

        A rollback reports its refusals and itself, and nothing else
        (`desk.report`): the refusals are gathered apart from what a
        commit reports, and only a commit reports the second list.
        """
        has_dispositions = any(
            place.disposition is not None for place in self.places.values()
        ) or any(move.disposition is not None for move in self.moves.values())
        if not has_dispositions:
            decide_roles(
                self.places,
                self.moves,
                self.turn,
                downstream_readers=self.downstream_readers,
                wrap_width=self.wrap_width,
            )
            self.role_places = tuple(deepcopy(place) for place in self.places.values())
            self.role_moves = tuple(
                deepcopy(move).recorded() for move in self.moves.values()
            )
        else:
            place_dispositions = {
                addr: place.disposition for addr, place in self.places.items()
            }
            move_dispositions = {
                key: move.disposition for key, move in self.moves.items()
            }
            for place in self.places.values():
                place.disposition = None
            for move in self.moves.values():
                move.disposition = None
            decide_roles(
                self.places,
                self.moves,
                self.turn,
                downstream_readers=self.downstream_readers,
                wrap_width=self.wrap_width,
            )
            self.role_places = tuple(deepcopy(place) for place in self.places.values())
            self.role_moves = tuple(
                deepcopy(move).recorded() for move in self.moves.values()
            )
            for addr, disposition in place_dispositions.items():
                self.places[addr].disposition = disposition
            for key, disposition in move_dispositions.items():
                self.moves[key].disposition = disposition
            decide_dispositions(
                self.places,
                self.moves,
                self.turn,
                downstream_readers=self.downstream_readers,
                wrap_width=self.wrap_width,
            )
        refusals: list[events.Refused] = []
        on_commit: list = []
        for address in sorted(self.places):
            place = self.places[address]
            if place.state is State.REFUSED:
                for role, reasons in _by_role(place.reasons).items():
                    refusals.append(events.Refused(role, address, reasons))
            elif place.state is State.TO_COME:
                # An end waiting on its move asks nothing: the move's own
                # `PlacementCarried`, below, is what is put to the roles.
                pass
            elif place.state in CARRIED:
                on_commit.append(
                    events.CarriedForward(
                        address, place.state, place.question, put_to(asked(place))
                    )
                )
            else:
                stands = tuple(sorted(place.sides)) if place.changed else ()
                on_commit.append(events.Decided(address, place.disposition, stands))
            # A place's notes go with what a commit reports, whatever state
            # the place came to, and nothing branches on them.
            for role, notes in _by_role(place.notes).items():
                on_commit.append(events.Advised(role, address, notes))
        for key in sorted(self.moves):
            move = self.moves[key]
            if move.placement is Placement.REFUSED:
                # The move's own reasons, once, at its own key; an end's
                # reasons were reported at that end.
                for role, reasons in _by_role(move.reasons).items():
                    refusals.append(events.Refused(role, key, reasons))
            elif is_undecided(move):
                on_commit.append(
                    events.PlacementCarried(
                        move.origin, move.destination, move.placement, put_to(move.owed)
                    )
                )
        if refusals:
            self.events.extend(events.rollback(refusals))
            return self
        self.events += on_commit
        self.committed = True
        self.events.append(events.Committed())
        return self


def asked(place: Place) -> tuple[str, ...]:
    """Who a carried-forward place is put to, sorted by role id.

    The pass that carried it forward decided this: a text is put to the roles
    that have not accepted it, and a place with no one text yet to the roles
    that hold the texts (`desk.evaluate.passes.owed_a_say`). Reading
    it back rather than deriving it again is what keeps the rule in one place.

    Args:
        place: a place the fold is carrying forward.

    Returns:
        The roles, as the pass recorded them, which the batch, the unanswered
        check, the refusal of an answer the place was not put to, and the
        fold's own report all read. Empty where nothing is carried forward,
        and on a carried place no other role read, which is put to the chief
        alone (`put_to`).
    """
    return place.owed


def put_to(owed: tuple[str, ...]) -> tuple[str, ...]:
    """Who a carried place or undecided move is put to, as a report names them.

    `owed` is the roles a turn is sent to; where it is empty the chief rules
    with no turn run, so the chief is named instead.
    """
    return owed or (CHIEF,)


def _by_role(reasons: tuple[str, ...]) -> dict[str, tuple[str, ...]]:
    out: dict[str, list[str]] = {}
    for reason in reasons:
        role, _, why = reason.partition(": ")
        out.setdefault(role, []).append(why)
    return {role: tuple(whys) for role, whys in out.items()}
