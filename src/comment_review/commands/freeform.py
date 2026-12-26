"""The `freeform` command: write and validate freeform findings and decisions.

    comment_review freeform sweep --findings PATH --binder BINDER --copy COPY \
        --repo ROOT --file REL --swept LINE[,LINE...] [--replace]
    comment_review freeform mark --findings PATH --binder BINDER --copy COPY \
        --repo ROOT --at REL:LINE (--clear | --instruction INST \
        --reason TEXT_OR_AT_PATH [--shape SHAPE --attempted TEXT_OR_AT_PATH \
        --settles TEXT_OR_AT_PATH] [--moved-to DEST] \
        [--cite CITE [--verbatim TEXT_OR_AT_PATH] [--ran TEXT_OR_AT_PATH]]...)
    comment_review freeform decide --decided PATH --jacket JACKET --stage STAGE \
        --repo ROOT --at REL:LINE (--clear | --instruction INST \
        --roles ROLE[,ROLE...] --reason TEXT_OR_AT_PATH \
        [--moved-from ORIG_REL:LINE] [--moved-to DEST] \
        [--cite CITE [--verbatim TEXT_OR_AT_PATH] [--ran TEXT_OR_AT_PATH]]...)

Prose flags (`--reason`, `--attempted`, `--settles`, `--verbatim`, `--ran`)
accept `@path` plain-text files; path, locator, role, instruction, shape, and
`--cite` flags are taken literally. Exits `OK` (0) on write, `BROKEN` (1) on
stdout with the artifact untouched on refusal, and `UNREADABLE` (2) on stderr
when an input file or `@path` cannot be read.
"""

import argparse
import sys
from pathlib import Path

from comment_review import constants
from comment_review.commands.report import (
    BROKEN,
    OK,
    SourceAction,
    expand_args,
    refused,
)
from comment_review.flows.freeform import (
    DECISION_INSTRUCTIONS,
    REPORT_INSTRUCTIONS,
    record_decision,
    record_mark,
    record_sweep,
)

#: Prose-valued options whose `@path` values are resolved after `parse_args`.
_VALUE_FIELDS = ("reason", "attempted", "settles")


def _add_source_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--cite",
        dest="sources",
        action=SourceAction,
        metavar="PATH:LINE|PATH@CUE",
        help="one source (exact starting line or canonical path@cue)",
    )
    parser.add_argument(
        "--verbatim",
        dest="sources",
        action=SourceAction,
        help="the text at the last --cite, or @path",
    )
    parser.add_argument(
        "--ran",
        dest="sources",
        action=SourceAction,
        help="the command that settled it, or @path",
    )


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="verb", required=True)

    sweep = sub.add_parser("sweep", help="record swept line numbers for a file")
    sweep.add_argument("--findings", required=True, metavar="PATH")
    sweep.add_argument("--binder", required=True, metavar="BINDER")
    sweep.add_argument("--copy", required=True, metavar="COPY")
    sweep.add_argument("--repo", required=True, metavar="ROOT")
    sweep.add_argument("--file", required=True, metavar="REL")
    sweep.add_argument("--swept", required=True, metavar="LINE[,LINE...]")
    sweep.add_argument("--replace", action="store_true")

    mark = sub.add_parser("mark", help="record or clear one freeform finding")
    mark.add_argument("--findings", required=True, metavar="PATH")
    mark.add_argument("--binder", required=True, metavar="BINDER")
    mark.add_argument("--copy", required=True, metavar="COPY")
    mark.add_argument("--repo", required=True, metavar="ROOT")
    mark.add_argument("--at", required=True, metavar="REL:LINE")
    mark.add_argument("--clear", action="store_true")
    mark.add_argument("--instruction", choices=list(REPORT_INSTRUCTIONS))
    mark.add_argument("--reason", help="why, in prose, or @path")
    mark.add_argument("--shape", help="query shape")
    mark.add_argument("--attempted", help="query attempted text, or @path")
    mark.add_argument("--settles", help="query settles text, or @path")
    mark.add_argument("--moved-to", dest="moved_to", metavar="DEST")
    _add_source_flags(mark)

    decide = sub.add_parser("decide", help="record or clear one freeform decision")
    decide.add_argument("--decided", required=True, metavar="PATH")
    decide.add_argument("--jacket", required=True, metavar="JACKET")
    decide.add_argument("--stage", required=True, metavar="STAGE")
    decide.add_argument("--repo", required=True, metavar="ROOT")
    decide.add_argument("--at", required=True, metavar="REL:LINE")
    decide.add_argument("--clear", action="store_true")
    decide.add_argument("--instruction", choices=list(DECISION_INSTRUCTIONS))
    decide.add_argument("--roles", metavar="ROLE[,ROLE...]")
    decide.add_argument("--reason", help="why, in prose, or @path")
    decide.add_argument("--moved-from", dest="moved_from", metavar="ORIG_REL:LINE")
    decide.add_argument("--moved-to", dest="moved_to", metavar="DEST")
    _add_source_flags(decide)
    return ap


def _finish(done: str | None, broken: list[str], unreadable: list[str]) -> int:
    if unreadable:
        return refused(unreadable)
    if broken or done is None:
        for line in broken:
            print(line)
        return BROKEN
    print(done)
    return OK


def _validate_clear_or_placing(
    ap: argparse.ArgumentParser,
    verb: str,
    clear: bool,
    has_placing: bool,
    missing_required: bool,
    required_msg: str,
) -> None:
    if clear:
        if has_placing:
            ap.error(f"--clear removes a {verb}; it takes no filing flag")
    elif missing_required:
        ap.error(required_msg)


def main() -> int:
    """Record swept lines, a freeform finding, or a stage freeform decision."""
    constants.utf8_console()
    ap = _build_parser()
    args = ap.parse_args()
    if args.verb == "mark":
        fields = _VALUE_FIELDS
    elif args.verb == "decide":
        fields = ("reason",)
    else:
        fields = ()
    why = expand_args(args, fields)
    if why:
        return refused(why)

    if args.verb == "sweep":
        done, broken, unreadable = record_sweep(
            findings_path=Path(args.findings),
            binder_path=Path(args.binder),
            copy_path=Path(args.copy),
            repo=Path(args.repo),
            rel=args.file,
            swept_spec=args.swept,
            replace=args.replace,
        )
        return _finish(done, broken, unreadable)

    if args.verb == "mark":
        placing = ("instruction", "reason", "shape", "attempted", "settles", "moved_to")
        has_placing = bool(args.sources) or any(
            getattr(args, key) is not None for key in placing
        )
        _validate_clear_or_placing(
            ap,
            "finding",
            args.clear,
            has_placing,
            not args.instruction or args.reason is None,
            "mark requires --instruction and --reason, or --clear",
        )
        done, broken, unreadable = record_mark(
            findings_path=Path(args.findings),
            binder_path=Path(args.binder),
            copy_path=Path(args.copy),
            repo=Path(args.repo),
            at=args.at,
            clear=args.clear,
            instruction=args.instruction,
            reason=args.reason,
            shape=args.shape,
            attempted=args.attempted,
            settles=args.settles,
            moved_to=args.moved_to,
            raw_sources=args.sources,
        )
        return _finish(done, broken, unreadable)

    placing = ("instruction", "roles", "reason", "moved_from", "moved_to")
    has_placing = bool(args.sources) or any(
        getattr(args, key) is not None for key in placing
    )
    _validate_clear_or_placing(
        ap,
        "decision",
        args.clear,
        has_placing,
        not args.instruction or args.roles is None or args.reason is None,
        "decide requires --instruction, --roles, and --reason, or --clear",
    )
    done, broken, unreadable = record_decision(
        decided_path=Path(args.decided),
        jacket_path=Path(args.jacket),
        stage=args.stage,
        repo=Path(args.repo),
        at=args.at,
        clear=args.clear,
        instruction=args.instruction,
        roles_spec=args.roles,
        reason=args.reason,
        moved_from=args.moved_from,
        moved_to=args.moved_to,
        raw_sources=args.sources,
    )
    return _finish(done, broken, unreadable)


if __name__ == "__main__":
    sys.exit(main())
