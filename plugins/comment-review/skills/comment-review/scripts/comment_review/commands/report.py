"""The exit codes and the console report the fold's commands share.

`collate`, `turn` and `disposition` fold through `flows.bus` and print its
events here, so a caller branching on a code branches once. `check` exits
these codes and prints a human question as `collate` does; `mark` exits the
first three. What each code means for one command is in that command's
`main()` docstring.

`human_ledger` reads the `--human` TOML ledger that `check`, `collate`,
`disposition` and `turn` each take, and hands its problems to `refused`.

Not a command: `__main__.Command` does not name it.
"""

import argparse
import io
import sys
from collections.abc import Callable, Sequence
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any, TextIO

from comment_review import constants
from comment_review.flows.answers import shard_batches
from comment_review.flows.chief_copy import synthesize_chief_copy
from comment_review.flows.fill import read_at_value
from comment_review.flows.human import HumanLedger
from comment_review.flows.proof_io import (
    load_human_ledger,
    save_batch,
    save_json,
    save_proof,
    save_text,
)
from comment_review.flows.report import (
    FoldOutcome,
    advised_lines,
    event_lines,
    fold_outcome,
    is_unreadable,
)
from comment_review.flows.report import counted as counted
from comment_review.flows.stage import UnreadableInput, refresh_stage_proof
from comment_review.flows.transcribe import CannotAdmit, CannotTranscribe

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


class SourceAction(argparse.Action):
    """`--cite` opens a source; `--verbatim` and `--ran` land on the last one."""

    def __call__(
        self,
        parser: argparse.ArgumentParser,
        namespace: argparse.Namespace,
        values,
        option_string: str | None = None,
    ) -> None:
        """Append a `--cite` entry or attach `--verbatim`/`--ran` to it."""
        sources = getattr(namespace, self.dest, None) or []
        if option_string == "--cite":
            sources.append({"cite": values})
        elif not sources:
            parser.error(f"{option_string} needs a --cite before it")
        else:
            sources[-1][str(option_string).lstrip("-")] = values
        setattr(namespace, self.dest, sources)


_SOURCE_PROSE_KEYS = ("verbatim", "ran")


def expand_args(args: argparse.Namespace, value_fields: Sequence[str]) -> list[str]:
    """Resolve `@path` values on prose `value_fields` and source prose fields."""
    problems: list[str] = []

    def resolve(value: object) -> str | None:
        if not isinstance(value, str):
            return None
        text, why = read_at_value(value)
        if text is None:
            problems.append(why)
        return text

    for field in value_fields:
        text = resolve(getattr(args, field))
        if text is not None:
            setattr(args, field, text)
    for source in getattr(args, "sources", None) or ():
        for key in _SOURCE_PROSE_KEYS:
            if key in source:
                text = resolve(source[key])
                if text is not None:
                    source[key] = text
    return problems


def _synthesize_chief(
    out_path: str, proof, root: Path | None
) -> tuple[Any, int | None]:
    """Synthesize a post-fold `ChiefCopy` in memory without touching disk."""
    if root is None:
        return None, refused([f"{out_path}: no checkout root to synthesize chief copy"])
    try:
        chief = synthesize_chief_copy(proof, root)
    except CannotAdmit as unread:
        return None, refused(list(unread.reasons))
    except CannotTranscribe as stopped:
        for line in stopped.reasons:
            _safe_print(line)
        return None, BROKEN
    return chief, None


def write_chief_copy(out_path: str | None, proof, root: Path | None) -> int | None:
    """Synthesize and save a post-fold `ChiefCopy` to `out_path` if given.

    Returns None on success or when `out_path` is unset, else an exit code.
    """
    if not out_path:
        return None
    chief, err = _synthesize_chief(out_path, proof, root)
    if err is not None:
        return err
    save_json(Path(out_path), chief.serialize())
    print(f"{out_path}: the copy chief's edit copy")
    return None


def persist_round(
    code: int,
    out: list,
    proof,
    *,
    proof_out: str | None,
    chief_out: str | None = None,
    root: Path | None = None,
    jacket_path: str | None = None,
    batch_out: str | None = None,
    batch: dict[str, list[dict]] | None = None,
    next_turn: int = 1,
    edit_copies: Sequence = (),
    summary: str | None = None,
) -> int:
    """Persist a committed round after validating `ChiefCopy` synthesis in memory.

    When `code == OK` and `chief_out` is set, `synthesize_chief_copy` runs before
    `refresh_proof` modifies `proof_<stage>/`, so any synthesis refusal leaves
    `proof_<stage>/`, `proof_out`, `chief_out`, and `batch_out` untouched.
    """
    chief = None
    if code == OK and chief_out:
        chief, err = _synthesize_chief(chief_out, proof, root)
        if err is not None:
            return err
    if proof_out:
        err = refresh_proof(code, proof_out, proof, jacket_path=jacket_path, root=root)
        if err is not None:
            return err
    print_report(out)
    if chief is not None and chief_out:
        save_json(Path(chief_out), chief.serialize())
        print(f"{chief_out}: the copy chief's edit copy")
    if proof_out:
        save_proof(Path(proof_out), proof)
    if summary:
        print(summary)
    if batch_out:
        save_next_batch(batch_out, batch, next_turn, edit_copies)
    return code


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
    """Clear stale turn batch shards, then write `batch` and shards when non-empty."""
    if not out_path:
        return
    base = Path(out_path)
    if base.parent.is_dir():
        for stale in base.parent.glob(f"{base.stem}_*{base.suffix}"):
            if stale.is_file() or stale.is_symlink():
                stale.unlink(missing_ok=True)
    if not batch:
        base.unlink(missing_ok=True)
        return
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


def human_ledger(path: str | None) -> tuple[HumanLedger, list[str]]:
    """The `--human` TOML ledger, read, or the reasons it will not read.

    Args:
        path: what `--human` said, or None where it was not given.

    Returns:
        `(the ledger, [])`; `(HumanLedger(), [])` for None;
        `(HumanLedger(), problems)` where the file cannot be opened or any
        table entry will not read -- a caller hands the problems to `refused`.
    """
    if path is None:
        return HumanLedger(), []
    return load_human_ledger(Path(path))


def lines(event: object) -> list[str]:
    """One event as the lines a reader sees, or none where it reports nothing."""
    return event_lines(event)


#: The heading for advisory notes the chief reads after a committed fold.
FOR_THE_CHIEF = "for the chief -- advisory notes:"


def refresh_proof(
    code: int,
    proof_out: str | None,
    proof,
    *,
    jacket_path: str | None = None,
    root: Path | None = None,
) -> int | None:
    """Refresh pre-close `proof_<stage>/` on round exit codes 0, 3, or 4."""
    if not proof_out or code not in (OK, REREADS, ESCALATIONS):
        return None
    try:
        problems = refresh_stage_proof(
            Path(proof_out),
            proof,
            jacket_path=Path(jacket_path) if jacket_path else None,
            root=root,
        )
    except UnreadableInput as unread:
        return refused(unread.reasons)
    if not problems:
        return None
    for line in problems:
        _safe_print(line, file=sys.stderr)
    return BROKEN


def print_report(out: list) -> None:
    """Every event's own lines, unreadable refusals on stderr, notes last.

    A note is for the chief and changes nothing, so it sits under its own
    heading below the places rather than between them. Only a committed fold
    emits one (`desk.work.fold`), so the heading prints only over a
    committed round.
    """
    for event in out:
        stream = sys.stderr if is_unreadable(event) else None
        for line in lines(event):
            _safe_print(line, file=stream)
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
