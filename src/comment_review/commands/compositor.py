"""The `compositor` command: its argument parsing and its exit code.

The flow acquires and sets each source; this command presents its comparisons.
"""

import argparse
from pathlib import Path

from comment_review.flows.compositor import round_trip
from comment_review.flows.read_diagnostics import format_failure
from comment_review.reading.diagnostics import ReadFailure
from comment_review.results.compositor import identity, lossless


def main(argv: list[str] | None = None) -> int:
    """Compare each round trip; fail on refusals or lost or invented lines."""
    parser = argparse.ArgumentParser(description="Set a page as text.")
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument(
        "--repo",
        default=".",
        help="repo root relative paths resolve against",
    )
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    same = moved = broken = 0
    for raw in args.paths:
        target = raw if raw.is_absolute() else repo / raw
        result = round_trip(target)
        if isinstance(result, ReadFailure):
            broken += 1
            print(f"  LOSSY   {format_failure(result, path=raw.as_posix())}")
            continue
        gone = lossless(result.original, result.rendered)
        if gone is not None:
            broken += 1
            print(f"  LOSSY   {raw} -- {gone}")
            continue
        why = identity(result.original, result.rendered)
        if why is None:
            same += 1
            print(f"  set     {raw}")
        else:
            moved += 1
            print(f"  moved   {raw} -- {why}")
    print(f"\n{same} identical, {moved} normalised, {broken} LOSSY")
    # Read or rendering refusals and lost or invented lines fail. A byte
    # difference retaining every line is reported as successful normalisation.
    return 1 if broken else 0
