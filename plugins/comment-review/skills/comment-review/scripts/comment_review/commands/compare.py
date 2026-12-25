"""The `compare` command: the original against the revise a role is holding.

It does what bibliography calls collation: it compares two states of one text to find
where they differ. `docs/vocabulary.md` declares that sense for this command and keeps
the word itself for `collator.py`'s copy-desk sense. Prints, per page whose text
differs, the unified diff `differences.unified` renders; then one line per address
whose row-level text differs between the two roots.

!! The role that set an address is not printed. It lives on
`flows.revise.Pulled.set_by`, and this command receives no `Pulled`:
`--original` and `--revise` are two bare directories, so a changed address
is printed alone, the one fact two directory trees can answer.

The work is `flows.compare`; this is only the console face of it.
"""

import argparse
import sys
from pathlib import Path

from comment_review.flows.compare import compare_trees


def main(argv: list[str] | None = None) -> int:
    """Print what changed between `--original` and `--revise`.

    Returns:
        0 whether or not anything changed -- agreement is success, not a
        no-op. 2 when `--original` or `--revise` is not a directory.
    """
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "paths", nargs="*", help="pages to compare; default every page under --revise"
    )
    ap.add_argument(
        "--original", required=True, help="the checkout, or an earlier revise"
    )
    ap.add_argument("--revise", required=True, help="the revise root a role is holding")
    args = ap.parse_args(argv)

    original = Path(args.original)
    revise = Path(args.revise)
    if not original.is_dir():
        print(f"CANNOT READ {args.original}: not a directory")
        return 2
    if not revise.is_dir():
        print(f"CANNOT READ {args.revise}: not a directory")
        return 2

    result = compare_trees(original, revise, args.paths)
    for diff in result.diffs:
        _write_diff(diff)

    if result.changed_addresses:
        print()
        for address in result.changed_addresses:
            print(f"{address}\trole not tracked -- no docket reaches compare")

    for line in result.skipped:
        print(f"NOT COMPARED {line}", file=sys.stderr)

    return 0


def _write_diff(text: str) -> None:
    r"""Write diff text without platform newline translation.

    On Windows, text-mode stdout translates every `\\n` to `\\r\\n`, turning
    CRLF content lines into `\\r\\r\\n`, which `git apply` rejects. Writing
    UTF-8 bytes to `stdout.buffer` keeps every line ending as rendered; streams
    without a buffer receive the text directly.
    """
    buffer = getattr(sys.stdout, "buffer", None)
    if buffer is not None:
        sys.stdout.flush()
        buffer.write(text.encode("utf-8"))
        buffer.flush()
    else:
        sys.stdout.write(text)
