"""The `stage` command: open, reopen, close, or remove worktrees for a run.

    comment_review stage open --jacket <run-dir>/jacket.json --stage 4c [--repo .]
    comment_review stage reopen --jacket <run-dir>/jacket.json --stage 4c [--repo .]
    comment_review stage close --jacket <run-dir>/jacket.json --stage 4c
        --chief C [--repo .]
    comment_review stage cleanup --jacket <run-dir>/jacket.json [--repo .]

The work is `flows.stage`; this is only the console face of it.

`open` builds the stage's tree from the jacket, gathers it into
`<run-dir>/binder<stage>.json`, seeds one copy per dispatch into
`<run-dir>/copies/` and prints one line per copy. `reopen` discards an open or
closed stage and every downstream stage, then opens it again. `close` records a
closed copy-chief edit copy as the stage's, publishes `<run-dir>/proof_<stage>/`,
and removes `root<stage>` for non-first stages. `cleanup` removes any remaining
`root*` worktrees under the run directory.

! Exit codes. 0 succeeded; 1 refused, every reason on stderr; 2 the jacket or a
chief edit copy cannot be read as one, on stderr, or the arguments are not usable.
"""

import argparse
import sys
from pathlib import Path

from comment_review.commands.report import refused
from comment_review.flows.stage import (
    UnreadableInput,
    cleanup_worktrees,
    close_stage,
    open_stage,
    reopen_stage,
)


def main() -> int:
    """Open, reopen or close one stage of the run the jacket records."""
    ap = argparse.ArgumentParser(description=__doc__)
    verbs = ap.add_subparsers(dest="verb", required=True)
    opening = verbs.add_parser("open", help="build, gather and seed a stage")
    reopening = verbs.add_parser(
        "reopen",
        help="discard an open or closed stage and downstream stages, then reopen",
    )
    closing = verbs.add_parser(
        "close", help="record a stage's closed chief edit copy and build its set proof"
    )
    cleanup_parser = verbs.add_parser(
        "cleanup", help="remove any remaining root* worktrees for a run"
    )
    for verb in (opening, reopening, closing):
        verb.add_argument("--jacket", required=True, help="the run's jacket.json")
        verb.add_argument("--stage", required=True, help="the stage, by its row name")
    cleanup_parser.add_argument("--jacket", required=True, help="the run's jacket.json")
    for verb in (opening, reopening):
        verb.add_argument("--repo", default=".", help="the checkout under review")
        verb.add_argument(
            "--wrap-width",
            type=int,
            default=None,
            help="column wrap width for comment merging (default: jacket width or 88)",
        )
    closing.add_argument(
        "--chief", required=True, help="the stage's copy-chief edit copy"
    )
    closing.add_argument(
        "--freeform-decided",
        dest="freeform_decided",
        default=None,
        help="path to decided_<stage>.json"
        " (default: <run-dir>/freeform/decided_<stage>.json)",
    )
    for verb in (closing, cleanup_parser):
        verb.add_argument(
            "--repo",
            default=None,
            help="the checkout under review (default: original_binder.json's root)",
        )
    args = ap.parse_args()

    jacket = Path(args.jacket)
    try:
        if args.verb == "open":
            lines, problems = open_stage(
                jacket, args.stage, Path(args.repo), wrap_width=args.wrap_width
            )
        elif args.verb == "reopen":
            lines, problems = reopen_stage(
                jacket, args.stage, Path(args.repo), wrap_width=args.wrap_width
            )
        elif args.verb == "cleanup":
            repo = Path(args.repo) if args.repo is not None else None
            lines, problems = cleanup_worktrees(jacket, repo=repo)
        else:
            repo = Path(args.repo) if args.repo is not None else None
            decided = (
                Path(args.freeform_decided)
                if args.freeform_decided is not None
                else None
            )
            lines, problems = (
                [],
                close_stage(
                    jacket,
                    args.stage,
                    Path(args.chief),
                    repo=repo,
                    freeform_decided=decided,
                ),
            )
    except UnreadableInput as unread:
        return refused(unread.reasons)
    for line in problems:
        print(line, file=sys.stderr)
    if problems:
        return 1
    for line in lines:
        print(line)
    if args.verb == "close":
        print(f"stage {args.stage!r} closed on {args.chief}")
    return 0
