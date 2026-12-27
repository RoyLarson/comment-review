"""The `lost` command: its argument parsing and its exit code.

    python -m comment_review lost --repo D --jacket J.json <overlay...>

The work is `flows.stage.closed_copies` and `flows.lost.lost_sentences`; this
is only the console face of them.

Each overlay is a directory of draft pages at their repo paths: `<bundle>/pages`
and the freeform drafts. `--jacket` is the run's jacket, and every stage's
closed post-fold `ChiefCopy` is read from it for its moves.

Prints one tab-separated `<path>`, `<sentence>` line per removed sentence found
neither in its own file nor where a move sent it, then `<N> sentences in no
file`. It is an input to the author's ruling, so it exits 0 whatever it lists.
"""

import argparse
import sys
from pathlib import Path

from comment_review.commands import report
from comment_review.flows.lost import UnreadableOverlay, lost_sentences
from comment_review.flows.stage import UnreadableInput, closed_run_records


def main() -> int:
    """Print the removed sentences that end up at no place they were sent.

    Returns:
        0 when the list was printed; 1 when a stage of the jacket has not
        closed, or a closed copy-chief edit copy changed since its stage closed;
        2 when an overlay is not a directory, holds a file absent from `--repo`
        or an unreadable reader-backed draft, or the jacket or a proof will not load.
    """
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("overlays", nargs="+", help="directories of drafts")
    ap.add_argument("--repo", default=".", help="repo root")
    ap.add_argument(
        "--jacket",
        required=True,
        help="the run's jacket.json -- its closed post-fold chief copies",
    )
    args = ap.parse_args()

    overlays = [Path(raw) for raw in args.overlays]
    for overlay in overlays:
        if not overlay.is_dir():
            print(f"CANNOT READ {overlay}: not a directory", file=sys.stderr)
            return 2
    jacket_path = Path(args.jacket)
    try:
        closed, freeform_decisions, problems = closed_run_records(jacket_path)
    except UnreadableInput as unread:
        return report.refused(unread.reasons)
    if problems:
        for line in problems:
            print(f"REFUSED: {line}")
        return 1
    copies = [copy for _, copy in closed]
    try:
        lost = lost_sentences(
            Path(args.repo),
            overlays,
            copies,
            freeform_decisions=freeform_decisions,
            run_dir=jacket_path.resolve().parent,
        )
    except UnreadableOverlay as bad:
        return report.refused(bad.reasons)
    for rel, sentence in lost:
        print(f"{rel}\t{sentence}")
    print(f"{len(lost)} sentences in no file")
    return 0
