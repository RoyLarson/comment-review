"""Stage reports rendered by the commands.

The stage reports refusals as `Refused`, human questions as `AsksTheHuman`,
and `f`-series move approvals as `AsksMatterApproval`. A rollback is reported
as `RolledBack`.

A committed fold reports decided and carried-forward places, move
placements and advisory notes.

`refusal_line` is the one wording of a refusal line, printed by the
commands and by `flows.transcribe`. `rollback` reports the blockers and
then the `RolledBack` they cause, for the fold, the bus and
`commands/collate.py`.
"""

from collections.abc import Iterable
from typing import NamedTuple

from comment_review.desk.proof.answer import Question
from comment_review.desk.proof.disposition import Disposition
from comment_review.desk.proof.move import Placement
from comment_review.desk.proof.state import State


class Refused(NamedTuple):
    """One role's problems at one place or one move, as the messages that refused it.

    `unreadable` marks a refusal of an input that cannot be read -- a page
    identity that will not admit -- which a regather or a corrected invocation
    answers, not a role.
    """

    role: str
    address: str
    reasons: tuple[str, ...]
    unreadable: bool = False


def refusal_line(role: str, where: str, reason: str) -> str:
    """Render one refusal using the location label supplied by its caller."""
    return f"{role} {where}: {reason}" if role else f"{where}: {reason}"


class AsksTheHuman(NamedTuple):
    """One question a role put to the human, found before the fold ran.

    A human question never folds, so it rolls the stage or the turn back like
    a refusal, and says what is owed next -- the human's answer where there is
    none yet (`answer` empty), or, where the answers file holds it, the role's
    replacement for its query.
    """

    role: str
    at: str
    question: str
    answer: str = ""


class AsksMatterApproval(NamedTuple):
    """One `ownership-context` `f`-series move waiting for author approval.

    A matter approval is a binary approve/decline decision recorded in
    `[[matter_approval]]`; it is never sent back to a role as a question.
    """

    role: str
    at: str
    action: str
    digest: str
    reason: str


class CarriedForward(NamedTuple):
    """A place the fold could not decide alone -- put to `roles` next.

    `roles` is the chief alone where no role is owed a turn on it.
    """

    address: str
    state: State
    question: Question | None
    roles: tuple[str, ...]


class PlacementCarried(NamedTuple):
    """A move whose placement the fold could not decide -- put to `roles` next.

    `open` is put to the readers of either page that did not file it and have
    neither agreed nor deferred, or to the chief alone where there are none;
    `contested` to its movers and the roles that stetted it, less those that
    defer.
    """

    origin: str
    destination: str
    placement: Placement
    roles: tuple[str, ...]


class Advised(NamedTuple):
    """What one role is told about one place without being refused for it.

    It reports and decides nothing: a place carrying notes takes whatever
    state its marks give it, and a fold that emits one still commits.
    """

    role: str
    address: str
    notes: tuple[str, ...]


class Decided(NamedTuple):
    """One place a fold decided, with the chief's ruling where there is one.

    `stands` names what the decided text is: empty where it is the base, and
    otherwise the roles whose side holds it, sorted.
    """

    address: str
    disposition: Disposition | None = None
    stands: tuple[str, ...] = ()


class Committed(NamedTuple):
    """The fold committed: every place decided, none refused."""


class RolledBack(NamedTuple):
    """The fold rolled back: at least one refusal or human question, nothing saved."""


def rollback(
    blockers: Iterable[Refused | AsksTheHuman | AsksMatterApproval],
) -> list[Refused | AsksTheHuman | AsksMatterApproval | RolledBack]:
    """Report the blockers in order, then the rollback they caused."""
    return [*blockers, RolledBack()]


Event = (
    Refused
    | AsksTheHuman
    | AsksMatterApproval
    | CarriedForward
    | PlacementCarried
    | Advised
    | Decided
    | Committed
    | RolledBack
)
