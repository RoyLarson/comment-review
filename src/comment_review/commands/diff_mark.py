"""The `diff_mark` command: inspect turn batch slots and file validated answers.

    comment_review diff_mark --sent BATCH.json --role ROLE \
        [--address ADDR] [--to DEST] --show
    comment_review diff_mark --sent BATCH.json --answers ANSWERS.json --role ROLE \
        --address ADDR [--to DEST] --instruction INSTR \
        [--side OTHER_ROLE] [--change TEXT_OR_AT_PATH] \
        [--shape SHAPE --attempted TEXT --settles TEXT] \
        [--reason TEXT_OR_AT_PATH] \
        [--cite PATH:LINE [--verbatim TEXT] [--ran CMD]]... \
        [--repo ROOT] [--append]
    comment_review diff_mark --sent BATCH.json --answers ANSWERS.json --role ROLE \
        --address ADDR [--to DEST] --clear

The flow is `flows.diff_mark`; this parses the console, expands `@path` values
through `flows.fill.read_at_value`, and maps outcomes to `commands.report` exit
codes (`OK`, `BROKEN`, `UNREADABLE`).

Every written answer file uses the strict single-key `{ROLE: [entries]}`
envelope in the sent batch's slot order. By default, filing replaces any
existing entry at the same slot key; `--append` appends a second composable
rewrite at that slot key, and `--clear` removes the slot's entries.
"""

import argparse
from pathlib import Path

from comment_review.commands.report import (
    BROKEN,
    OK,
    SourceAction,
    expand_args,
    refused,
)
from comment_review.commands.report import UNREADABLE as UNREADABLE
from comment_review.flows.answers import batch_slots_of
from comment_review.flows.diff_mark import (
    ANSWER_NAMES,
    CLAIM_FLAGS,
    clear_answer,
    file_answer,
    format_slot,
    matching_slots,
)
from comment_review.flows.proof_io import load_batch

#: String-valued options whose `@path` values are resolved after `parse_args`.
_VALUE_FIELDS = (
    "sent",
    "answers",
    "address",
    "to",
    *CLAIM_FLAGS,
    "reason",
    "change",
    "repo",
)


def _print_lines(lines: list[str]) -> int:
    for line in lines:
        print(line)
    return BROKEN


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sent", required=True, metavar="PATH", help="sent turn batch")
    ap.add_argument("--role", required=True, help="whose turn slots these are")
    ap.add_argument("--answers", metavar="PATH", help="role's answer JSON file")
    ap.add_argument("--address", help="the slot's origin address")
    ap.add_argument("--to", help="the slot's destination address (placement only)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument(
        "--show", action="store_true", help="print matching sent slots and exit"
    )
    mode.add_argument(
        "--clear",
        action="store_true",
        help="remove existing answer(s) at --address / --to",
    )
    ap.add_argument(
        "--instruction",
        choices=list(ANSWER_NAMES),
        help="the turn answer instruction to file",
    )
    ap.add_argument("--side", help="claim.side (escalation agree)")
    ap.add_argument("--change", help="whole updated paragraph, or @path")
    ap.add_argument("--shape", help="claim.shape (query)")
    ap.add_argument("--attempted", help="claim.attempted (query)")
    ap.add_argument("--settles", help="claim.settles (query)")
    ap.add_argument("--reason", help="why, in prose, or @path")
    ap.add_argument(
        "--cite",
        dest="sources",
        action=SourceAction,
        metavar="PATH:LINE|PATH@CUE",
        help="one source (exact starting line or canonical path@cue)",
    )
    ap.add_argument(
        "--verbatim",
        dest="sources",
        action=SourceAction,
        help="the text at the last --cite",
    )
    ap.add_argument(
        "--ran",
        dest="sources",
        action=SourceAction,
        help="the command that settled it",
    )
    ap.add_argument(
        "--repo",
        help="checkout a --cite resolves against (default: the slot's read_from.root)",
    )
    ap.add_argument(
        "--append",
        action="store_true",
        help="append a second composable rewrite instead of replacing the slot",
    )
    return ap


def main() -> int:
    """Show matching sent slots, clear a filed answer, or file one validated answer."""
    ap = _build_parser()
    args = ap.parse_args()
    why = expand_args(args, _VALUE_FIELDS)
    if why:
        return refused(why)

    placing = (*CLAIM_FLAGS, "reason", "change", "instruction")
    has_placing = (
        bool(args.sources)
        or args.append
        or any(getattr(args, key) is not None for key in placing)
    )
    if args.show:
        if args.answers is not None or has_placing:
            ap.error("--show reads the batch; it takes no --answers or filing flag")
    elif args.clear:
        if has_placing:
            ap.error(
                "--clear places nothing; it takes no answer, claim, source, text,"
                " or --append flag"
            )
        if not args.answers or not args.address:
            ap.error("--clear needs --answers and --address")
    elif not args.answers or not args.address or not args.instruction:
        ap.error("filing needs --answers, --address, and --instruction")

    batch, why = load_batch(Path(args.sent))
    if why:
        return refused(why)
    slots = batch_slots_of(batch, args.role)
    if not slots:
        print(f"{args.sent}: no slots were sent to {args.role}")
        return BROKEN

    if args.show:
        matched = matching_slots(slots, address=args.address, to=args.to)
        if not matched:
            if args.address and args.to:
                target = f"{args.address} -> {args.to}"
            elif args.to:
                target = f"to {args.to}"
            else:
                target = args.address or ""
            print(f"{args.sent}: no slot for {args.role} matching {target}")
            return BROKEN
        print("\n\n".join(format_slot(slot) for slot in matched))
        return OK

    if args.clear:
        done, broken, unreadable = clear_answer(
            slots=slots,
            answers_path=Path(args.answers),
            role=args.role,
            address=args.address,
            to=args.to or "",
        )
    else:
        done, broken, unreadable = file_answer(
            slots=slots,
            answers_path=Path(args.answers),
            role=args.role,
            address=args.address,
            to=args.to or "",
            instruction=args.instruction,
            claim_values={key: getattr(args, key) for key in CLAIM_FLAGS},
            reason=args.reason,
            change=args.change,
            sources=args.sources,
            repo=args.repo,
            append=args.append,
        )
    if unreadable:
        return refused(unreadable)
    if broken or done is None:
        return _print_lines(broken)
    print(done)
    return OK
