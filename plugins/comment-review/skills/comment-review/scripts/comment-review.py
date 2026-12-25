"""The shipped entry point. `python <skill>/scripts/comment-review.py <command>`.

This is the one file in the tree that modifies `sys.path`: everything below it
imports by the package's own name (`from comment_review.x import y`), so its
parent directory must be on `sys.path` before `comment_review` can resolve.

The filename is hyphenated on purpose so `comment-review.py` cannot be
imported, only run; the importable package beside it is `comment_review`.
Both in `src/` and in the shipped skill's `scripts/` directory, the file's
parent holds `comment_review/`, so the same entry point runs in both places.
"""

import sys
from pathlib import Path


def _run() -> int:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")
    # Check the floor before importing `comment_review`, which uses 3.11+ stdlib.
    if sys.version_info < (3, 11):  # noqa: UP036
        sys.stderr.write(
            "error: comment-review requires Python 3.11 or newer"
            f" (running Python {sys.version_info[0]}.{sys.version_info[1]})\n"
        )
        return 2
    parent = str(Path(__file__).resolve().parent)
    if not sys.path or sys.path[0] != parent:
        sys.path.insert(0, parent)
    from comment_review.__main__ import main

    return main()


if __name__ == "__main__":
    sys.exit(_run())
