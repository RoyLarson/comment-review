"""The exit codes and the console report the fold's commands share.

`collate`, `turn` and `disposition` fold through `flows.bus` and print its
events here, so a caller branching on a code branches once. `check` exits
these codes and prints a human question as `collate` does; `mark` exits the
first three. What each code means for one command is in that command's
`main()` docstring.

`human_answers` reads the `--human` answers file that `check`, `collate`,
`disposition` and `turn` each take, and hands its problems to `refused`.

Not a command: `__main__.Command` does not name it.
"""

import io
import sys
from collections.abc import Callable, Sequence
from contextlib import redirect_stdout
from pathlib import Path
from typing import TextIO

from comment_review import constants
from comment_review.flows.answers import shard_batches
from comment_review.flows.human import HumanAnswer
from comment_review.flows.proof_io import load_answers, save_batch, save_text
from comment_review.flows.report import (
    FoldOutcome,
    advised_lines,
    event_lines,
    fold_outcome,
)
from comment_review.flows.report import counted as counted

#: Exit codes.
OK = 0
BROKEN = 1
UNREADABLE = 2
REREADS = 3
ESCALATIONS = 4
# The run paused for the person: human questions and nothing else, nothing
# saved, and the round runs again once each role has the answer.
ASKS_THE_HUMAN = 5
# A copy the stage dispatched did not come back, so no role has a line to act
# on; nothing was folded, and that dispatch is launched again.
NOT_RETURNED = 6


def _safe_print(line: str, *, file: TextIO | None = None) -> None:
    """Print `line`, escaping unpaired UTF-16 surrogates so encoding cannot fail."""
    if constants.holds_surrogate(line):
        line = constants.escape_surrogates(line)
    print(line, file=file)


def refused(why: list[str]) -> int:
    """A file that is not what it says: every reason on stderr, `UNREADABLE`."""
    for line in why:
        _safe_print(line, file=sys.stderr)
    return UNREADABLE


def run_with_out(out_path: str | None, fn: Callable[[], int]) -> int:
    """Run `fn`, writing its stdout to `out_path` only when it exits 0."""
    if not out_path:
        return fn()
    printed = io.StringIO()
    with redirect_stdout(printed):
        code = fn()
    if code == 0:
        save_text(Path(out_path), printed.getvalue())
    return code


def save_next_batch(
    out_path: str | None,
    batch: dict[str, list[dict]] | None,
    next_turn: int,
    edit_copies: Sequence = (),
) -> None:
    """Write `batch` and any per-shard turn batches when non-empty, then report."""
    # Nothing carried forward is no batch rather than an empty one: a file
    # holding `{}` would be handed to roles as a turn with nothing in it.
    if not out_path or not batch:
        return
    base = Path(out_path)
    save_batch(base, batch)
    sizes = ", ".join(f"{role} {len(slots)}" for role, slots in sorted(batch.items()))
    print(f"{out_path}: turn {next_turn}'s batch -- {sizes}")
    for role, idx, total, shard_slots in shard_batches(batch, edit_copies):
        shard_path = base.parent / f"{base.stem}_{role}_{idx}{base.suffix}"
        save_batch(shard_path, {role: shard_slots})
        print(
            f"{shard_path}: turn {next_turn}'s shard {idx}/{total}"
            f" for {role} -- {len(shard_slots)} slot(s)"
        )


def human_answers(path: str | None) -> tuple[tuple[HumanAnswer, ...], list[str]]:
    """The `--human` answers file, read, or the reasons it will not read.

    Args:
        path: what `--human` said, or None where it was not given.

    Returns:
        `(the answers, [])`; `((), [])` for None; `((), problems)` where the
        file cannot be opened or any section will not read -- a caller hands
        the problems to `refused`.
    """
    if path is None:
        return (), []
    return load_answers(Path(path))


def lines(event: object) -> list[str]:
    """One event as the lines a reader sees, or none where it reports nothing."""
    return event_lines(event)


#: The heading for advisory notes the chief reads after a committed fold.
FOR_THE_CHIEF = "for the chief -- advisory notes:"


def print_report(out: list) -> None:
    """Every event's own lines on stdout, the advisory notes last.

    A note is for the chief and changes nothing, so it sits under its own
    heading below the places rather than between them. Only a committed fold
    emits one (`desk.work.fold`), so the heading prints only over a
    committed round.
    """
    for event in out:
        for line in lines(event):
            _safe_print(line)
    notes = advised_lines(out)
    if notes:
        print(FOR_THE_CHIEF)
        for line in notes:
            _safe_print(line)


_OUTCOME_CODES = {
    FoldOutcome.OK: OK,
    FoldOutcome.BROKEN: BROKEN,
    FoldOutcome.UNREADABLE: UNREADABLE,
    FoldOutcome.REREADS: REREADS,
    FoldOutcome.ESCALATIONS: ESCALATIONS,
    FoldOutcome.ASKS_THE_HUMAN: ASKS_THE_HUMAN,
}


def code_for(out: list) -> int:
    """The exit code one fold's events come to.

    A rollback is `UNREADABLE` where a `Refused` in `out` is `unreadable` --
    an input whose page identity will not admit -- `BROKEN` where any other
    `Refused` is, and
    `ASKS_THE_HUMAN` where it holds human questions and no refusal: the run
    is paused for the person, nothing was saved, and every question is on
    stdout beside the role that owes it.
    Otherwise the strongest claim on a person's attention wins -- an
    escalation or a contested placement (`ESCALATIONS`) over a composition or
    an open placement (`REREADS`), and `OK` where the fold carried nothing forward.
    """
    return _OUTCOME_CODES[fold_outcome(out)]
