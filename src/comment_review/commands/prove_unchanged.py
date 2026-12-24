"""The `prove_unchanged` command: its argument parsing and its exit code.

The work is `flows.prove_unchanged`; this is only the console face of it.

!! A MODULE DOES ONE JOB AND HAS NO CLI; A FLOW CALLS MODULES;
A COMMAND EXPOSES A FLOW. Ruled 2026-08-24 -- `decision-log.md Process: #12`.
"""

import argparse
from pathlib import Path

from comment_review.commands.report import refused as report_refused
from comment_review.flows import imprimatur
from comment_review.flows.prove_unchanged import run


def main() -> int:
    """Prove every named path, and report what could not be proven.

    Returns:
        0 when every page proves; 1 when any does not; 2 when the
        `--imprimatur` file will not read.
    """
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", help="the originals, in the repo")
    ap.add_argument(
        "--drafts",
        required=True,
        help="the `--out` `proof` wrote, holding each draft at its repo path",
    )
    ap.add_argument("--repo", default=".", help="repo root, holding the originals")
    # Optional, and its absence approves no docstring presence or interpreter-line
    # change: a page without it may still change a docstring's text, never
    # whether one or the interpreter line is there.
    ap.add_argument(
        "--imprimatur",
        help="the imprimatur.json `proof` wrote beside the drafts -- the `a`"
        " places (docstrings) and `f0` (approved interpreter-line changes) each"
        " page was approved to alter",
    )
    args = ap.parse_args()

    approved: dict[str, frozenset[str]] = {}
    if args.imprimatur:
        loaded, problems = imprimatur.load(Path(args.imprimatur))
        if loaded is None:
            return report_refused(problems)
        approved = loaded
    report = run(
        Path(args.repo),
        Path(args.drafts),
        [Path(raw) for raw in args.paths],
        approved=approved,
    )
    for message in report.messages:
        print(message)
    print()
    if report.failures:
        print(f"{report.failures} unproven. WRITE's claim does NOT hold.")
        return 1
    proven = len(args.paths) - report.freeform
    counts = []
    if proven:
        counts.append(f"{proven} proven")
    if report.freeform:
        counts.append(f"{report.freeform} UNCHECKED (no reader)")
    print(", ".join(counts) + ".")
    return 0
