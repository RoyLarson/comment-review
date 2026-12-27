"""What every entry point needs before it prints, and nothing else owns.

!! A LEAF WITH NO SIBLINGS. Ruled by Roy, 2026-08-22: *"the guard lives in a
constants.py file. The test verifies no readers or printers are missing the
guard."* It imports nothing from this package, so any module may take it without
acquiring a dependency on anything else.

!! IT EXISTS BECAUSE THERE WAS NOWHERE ELSE TO PUT IT. The console guard was
copy-pasted into TEN `main()` functions -- byte-identical in all ten while its
RATIONALE drifted into three wordings, five copies carrying none. The only
shared leaf was `repo.py`, whose first line states its subject as *"facts about
the checkout: git, the filesystem, and the exception tuples"*; stdout encoding
is not one of those, so deduplicating into it would have widened a module's
remit -- the defect `module-context` is chartered to catch. A module of its own
costs a file and keeps both rules.

! WHAT THE DRIFT LOOKED LIKE, since it is the reason this is one definition now:
`vocabulary.py`'s copy carried *"what it defends has CHANGED ... since the tree
went ASCII there are none"* -- a per-copy fact, sitting on three lines that were
identical in all ten. A comment true of one copy and false of nine cannot be
maintained.
"""

import re
import sys
from pathlib import PurePosixPath, PureWindowsPath

#: The three things that end a line of a FILE: CRLF, CR, LF. Nothing else.
LINE_BREAK = re.compile(r"\r\n|\r|\n")

#: The byte-order mark a file may open with. It belongs to the file's encoding,
#: not to the text of line 1, so a reader matches a marker after it.
BYTE_ORDER_MARK = "\N{ZERO WIDTH NO-BREAK SPACE}"


#: The error code of a replacement that holds no text.
EMPTY_PATCH = "empty-patch"

#: Unpaired UTF-16 surrogate code points, which UTF-8 cannot encode.
_SURROGATE = re.compile(r"[\ud800-\udfff]")


def holds_surrogate(text: str) -> bool:
    """Whether `text` holds an unpaired UTF-16 surrogate code point."""
    return _SURROGATE.search(text) is not None


def escape_surrogates(text: str) -> str:
    """Return `text` with unpaired UTF-16 surrogates escaped for UTF-8 output."""
    return text.encode("utf-8", "backslashreplace").decode("utf-8")


def holds_text(text: str) -> bool:
    """Whether any character is left once this text's white space is removed."""
    return bool(text.strip())


def line_ending_at(text: str, at: int) -> str:
    """The line ending that starts at `at`: CRLF, CR, LF, or "" at none."""
    match = LINE_BREAK.match(text, at)
    return match.group() if match else ""


def line_spans(text: str) -> list[tuple[int, int, int]]:
    """Each physical line as `(line_start, content_end, break_end)` offsets.

    Splits only on `LINE_BREAK`. A trailing break ends the last line and does
    not start another; an empty string yields an empty list.
    """
    spans: list[tuple[int, int, int]] = []
    start = 0
    for match in LINE_BREAK.finditer(text):
        spans.append((start, match.start(), match.end()))
        start = match.end()
    if start < len(text):
        spans.append((start, len(text), len(text)))
    return spans


def text_lines(text: str) -> list[str]:
    """This text as lines, split ONLY where a file's line actually ends.

    !! `str.splitlines()` SPLITS ON ELEVEN THINGS, and eight of them are not line
    endings. It breaks on the vertical tab, the form feed, the three ASCII file
    and record separators, the next-line control, and Unicode's own line and
    paragraph separators -- every one of which a file may hold INSIDE A STRING
    LITERAL, where it is data and not a line break at all.

    !! WHAT THAT COSTS IS A CORRUPTED FILE, PAST BOTH GATES. MEASURED 2026-08-22
    on a two-line Python file whose first line held a Unicode line separator
    inside a string: the reader saw THREE lines, the compositor rejoined them
    with newlines, and the file came back with the literal broken across two --
    an unterminated string, a `SyntaxError`. `identity` reported *3 lines in, 3
    out* and `lossless` returned None. **Both gates passed on a file that no
    longer compiles**, because both were counting the reader's own idea of a
    line rather than the file's.

    ! IT IS THE ONE SPLIT THE MODEL RESTS ON. A page is its lines; if the reader
    and the file disagree about what a line IS, every address, every anchor and
    every set-back line inherits that disagreement. So it is defined once, in
    the leaf, and nothing in the reading or setting path calls `splitlines`.

    ! A TRAILING BREAK ENDS THE LAST LINE; it does not begin another. A file
    ending in a newline holds as many lines as it has text on -- which is what
    `splitlines` answers too, and what the compositor's own trailing-newline
    rule assumes.
    """
    out = LINE_BREAK.split(text)
    if out and out[-1] == "":
        out.pop()
    return out


def without_mark(text: str) -> str:
    """The text without a byte-order mark opening it."""
    return text.removeprefix(BYTE_ORDER_MARK)


def mark_of(text: str) -> str:
    """The byte-order mark opening the text, or "" when it has none."""
    return text[: len(text) - len(without_mark(text))]


def scan_lines(text: str) -> list[str]:
    """`text_lines` with the byte-order mark removed from line 1.

    The mark is the file's encoding, not line 1's text, so a question about
    what line 1 holds -- blank, code, or a comment marker first -- is asked of
    these lines. The paragraphs and code lines a reader hands over keep the
    mark, since `text_lines` is what the file is.
    """
    lines = text_lines(text)
    if lines:
        lines[0] = without_mark(lines[0])
    return lines


def can_escape(rel: str) -> bool:
    """Whether joining this path to a root would land somewhere other than under it.

    Checks only the string itself -- absolute, drive-relative, rooted, or `..`
    segments. A caller with a resolved root in hand still checks the resolved
    target against it.
    """
    return any(
        bool(p.is_absolute() or p.drive or p.root) or ".." in p.parts
        for p in (PurePosixPath(rel), PureWindowsPath(rel))
    )


def utf8_console() -> None:
    """Print UTF-8 with replacement on stdout and stderr regardless of locale.

    Entry points emit prose read from source files or file names that the
    terminal encoding may not represent. Using `errors="replace"` avoids
    raising `UnicodeEncodeError` mid-report and losing findings already made.

    Guarded with `getattr` because callers that redirect `sys.stdout` or
    `sys.stderr` (such as `contextlib.redirect_stdout` with `io.StringIO`)
    pass streams without a `reconfigure` method.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")
