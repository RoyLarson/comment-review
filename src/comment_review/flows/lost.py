"""Stage 7a: the sentences a write removes that end up at no place they were sent.

On a reader-backed page, wrapped prose lines within a fragment are folded
within paragraph, heading, list, table, fence, and named field boundaries
before splitting on sentence ends. On a freeform file, comment leaders are
stripped from delimited comments and contiguous line-comment runs, and prose files
fold paragraphs, headings, and blockquotes under the same boundaries.

A removed sentence survives when it appears, whitespace-normalized, in its own
file's raw text or folded prose as written, or when a move a closed proof
agreed took it from its place and it appears in the file the move's destination
names. The match is at file granularity: an address holds for one reading of a
file, and the drafts are read afresh. A sentence removed any other way -- a
drop, a correct, a patch -- is listed, so the author can give it a home.
"""

import re
from collections.abc import Sequence
from pathlib import Path

from comment_review import constants
from comment_review.binder.page import Page
from comment_review.desk.proof.master_proof import MasterProof
from comment_review.desk.proof.move import Placement
from comment_review.flows.page_for import page_of
from comment_review.flows.source import source_of
from comment_review.machine.repo import Source, git_ls_files
from comment_review.reading.addresser import cue_of, unflatten
from comment_review.reading.comment import Fragment, comment_form
from comment_review.reading.diagnostics import ReadFailure
from comment_review.reading.series import Series

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_PROSE_SUFFIXES = frozenset({".md", ".markdown", ".rst", ".txt", ".adoc"})
_PROSE_NAMES = frozenset({"README", "LICENSE", "COPYING", "NOTICE", "CHANGELOG"})
_MARKDOWN_SUFFIXES = frozenset({".md", ".markdown"})
_SLASH_SUFFIXES = frozenset(
    {
        ".c",
        ".h",
        ".cc",
        ".cpp",
        ".cxx",
        ".hpp",
        ".hh",
        ".js",
        ".jsx",
        ".mjs",
        ".cjs",
        ".ts",
        ".tsx",
        ".go",
        ".java",
        ".cs",
        ".swift",
        ".kt",
        ".kts",
        ".scala",
        ".zig",
    }
)
_DASH_SUFFIXES = frozenset({".sql", ".lua", ".hs", ".ada"})
_HASH_SUFFIXES = frozenset(
    {
        ".sh",
        ".bash",
        ".zsh",
        ".rb",
        ".pl",
        ".r",
        ".jl",
        ".toml",
        ".yaml",
        ".yml",
        ".ini",
        ".cfg",
        ".conf",
        ".mk",
    }
)
_SLASH_LEADERS = frozenset({"///", "//!", "//"})
_DASH_LEADERS = frozenset({"--"})
_HASH_LEADERS = frozenset({"#", "--"})
_ALL_LEADERS = frozenset({"///", "//!", "//", "--", "#"})
_LIST_OR_FIELD = re.compile(
    r"^(?:"
    r"[-*+]\s+"
    r"|\d+[.)]\s+"
    r"|(?:\*{0,2}[A-Za-z_][A-Za-z0-9_.]*(?:\s*\([^)]*\))?|:[A-Za-z_][A-Za-z0-9_ ]*):\s+"
    r")"
)
_MD_HEADING = re.compile(r"^(#{1,6})(?:[ \t]+(.*)|[ \t]*)$")
_QUOTE_PREFIX = re.compile(r"^([ \t]*(?:>[ \t]?)+)(.*)$")
_LINE_COMMENT = re.compile(r"^([ \t]*)(///|//!|//|--|#)(.*)$")
_OPENED_LINE0 = re.compile(
    r"^[ \t]*(?:[rRuUbBfF]{0,2}(?:\"\"\"|'''|\"|')|/\*[*!]?)[ \t]?"
)
_DELIMITED_STAR = re.compile(r"^[ \t]*\*[ \t]?")


def lost_sentences(
    repo: Path, overlays: list[Path], proofs: Sequence[MasterProof] = ()
) -> list[tuple[str, str]] | None:
    """Each removed sentence found neither in its own file nor where a move sent it.

    Args:
        repo: the checkout as it stands before the write.
        overlays: directories holding drafts at their repo paths. A file in
            one that the checkout does not hold is not a draft and is skipped.
        proofs: the run's closed proofs, read for the moves they agreed.

    Returns:
        `(path, sentence)` pairs in path order, each sentence normalized; or
        None when git cannot list the tracked files.
    """
    tracked = git_ls_files(repo)
    if tracked is None:
        return None
    written = {rel: repo / rel for rel in tracked}
    changed = []
    for overlay in overlays:
        for path in sorted(p for p in overlay.rglob("*") if p.is_file()):
            rel = path.relative_to(overlay).as_posix()
            if (repo / rel).is_file():
                written[rel] = path
                changed.append(rel)

    removed = []
    for rel in sorted(changed):
        before = _source(repo / rel)
        after = _source(written[rel])
        if before is None or (after is not None and before.text == after.text):
            continue
        removed.extend((rel, s) for s in _lines(repo / rel, rel, before))

    sources: dict[str, tuple[Source, str] | None] = {}
    proses: dict[str, str] = {}

    def holds(rel: str, sentence: str) -> bool:
        """Whether `rel` as written holds `sentence`: raw text first, then prose.

        A file is parsed only for a sentence its raw text does not hold.
        """
        if rel not in written:
            return False
        if rel not in sources:
            got = _source(written[rel])
            sources[rel] = (got, _normal(got.text)) if got else None
        held = sources[rel]
        if held is None:
            return False
        source, raw = held
        if sentence in raw:
            return True
        if rel not in proses:
            proses[rel] = "\0".join(
                _normal(t) for t in _prose(written[rel], rel, source)
            )
        return sentence in proses[rel]

    moves = _moves(proofs)
    return list(
        dict.fromkeys(
            (rel, s)
            for rel, s in removed
            if not holds(rel, s)
            and not any(
                holds(to, s)
                for origin, base, to in moves
                if origin == rel and s in base
            )
        )
    )


def _moves(proofs: Sequence[MasterProof]) -> list[tuple[str, str, str]]:
    """Each agreed move: its origin's path and base prose, its destination's path."""
    out = []
    for proof in proofs:
        paths = list(proof.page_readings)
        bases = {place.address: place.base for place in proof.places}
        for move in proof.moves:
            if move.placement is not Placement.AGREED:
                continue
            origin_addr = cue_of(move.origin)
            origin = unflatten(origin_addr.path, paths)
            to = unflatten(cue_of(move.destination).path, paths)
            if origin and to:
                raw_base = bases.get(move.origin, "")
                prose_base = comment_form(
                    Path(origin), Series.of(origin_addr.cue), raw_base
                ).text
                combined = "\0".join(
                    part for part in (_normal(prose_base), _normal(raw_base)) if part
                )
                out.append((origin, combined, to))
    return out


def _source(path: Path) -> Source | None:
    """The file's source, or None when it does not read as text."""
    got = source_of(path)
    return None if isinstance(got, ReadFailure) else got


def _prose(path: Path, rel: str, source: Source) -> list[str]:
    """The file's prose paragraphs: page paragraph texts, or freeform paragraphs."""
    page = page_of(path, rel=rel, source=source)
    if isinstance(page, Page):
        return [p.text for p in page.paragraphs if p.text]
    return _freeform_paragraphs(rel, source.text)


def _lines(path: Path, rel: str, source: Source) -> list[str]:
    """The file's folded paragraphs split at sentence ends, each piece normalized."""
    page = page_of(path, rel=rel, source=source)
    if isinstance(page, Page):
        paragraphs = [
            paragraph
            for p in page.paragraphs
            if p.text
            for fragment in p.comment.fragments
            for paragraph in _fragment_paragraphs(fragment)
        ]
    else:
        paragraphs = _freeform_paragraphs(rel, source.text)
    return [
        s
        for paragraph in paragraphs
        for s in _SENTENCE_END.split(_normal(paragraph))
        if s
    ]


def _indent_width(ws: str) -> int:
    """Column width of leading whitespace, expanding tabs to four spaces."""
    return len(ws.expandtabs(4))


def _entry_from(raw: str, offset: int = 0) -> tuple[int, str, bool]:
    """One line as `(indent, text, False)`, or a blank marker when empty."""
    text = raw.strip()
    if not text:
        return (0, "", False)
    ws = raw[: len(raw) - len(raw.lstrip(" \t"))]
    return (_indent_width(ws) - offset, text, False)


def _fold_entries(
    entries: Sequence[tuple[int, str, bool]], *, allow_first_hanging: bool = False
) -> list[str]:
    """Fold wrapped lines within paragraph, heading, list, and field boundaries."""
    paragraphs: list[list[str]] = []
    para_indent: int | None = None
    in_item = False
    prev_header = False
    in_fence = False
    hanging = False

    def reset(*, header: bool = False) -> None:
        nonlocal para_indent, in_item, prev_header, hanging
        para_indent = None
        in_item = False
        prev_header = header
        hanging = False

    for index, (indent, text, is_heading) in enumerate(entries):
        if not text:
            reset()
            continue
        if text.startswith(("```", "~~~")):
            paragraphs.append([text])
            in_fence = not in_fence
            reset(header=True)
            continue
        if in_fence or (
            is_heading
            or _MD_HEADING.match(text)
            or text.startswith("|")
            or text.endswith(":")
        ):
            paragraphs.append([text])
            reset(header=True)
            continue
        is_item = _LIST_OR_FIELD.match(text) is not None
        if is_item or prev_header or para_indent is None:
            paragraphs.append([text])
            para_indent = indent
            in_item = is_item
            prev_header = False
            hanging = allow_first_hanging and index == 0 and not is_item
            continue
        if indent < para_indent:
            paragraphs.append([text])
            para_indent = indent
            in_item = False
            prev_header = False
            hanging = False
            continue
        if indent > para_indent and not in_item:
            if hanging:
                paragraphs[-1].append(text)
                para_indent = indent
                hanging = False
                continue
            paragraphs.append([text])
            para_indent = indent
            in_item = False
            prev_header = False
            continue
        paragraphs[-1].append(text)
        hanging = False

    return [" ".join(paragraph) for paragraph in paragraphs]


def _fragment_paragraphs(fragment: Fragment) -> list[str]:
    """Fold wrapped prose lines within `fragment` using raw line structure.

    `positions` maps each prose character to its raw offset; where the two do
    not line up (such as decoded concatenated literals), `fragment.text` is
    returned whole.
    """
    text, at, raw = fragment.text, fragment.positions, fragment.raw_text
    if not text:
        return []
    if len(at) != len(text):
        return [text]

    bounds: list[tuple[int, int]] = []
    pos = 0
    for match in constants.LINE_BREAK.finditer(raw):
        bounds.append((pos, match.start()))
        pos = match.end()
    bounds.append((pos, len(raw)))

    line_spans: dict[int, tuple[int, int]] = {}
    line_idx = 0
    for i, ch in enumerate(text):
        if ch.isspace():
            continue
        raw_at = at[i]
        while line_idx + 1 < len(bounds) and raw_at > bounds[line_idx][1]:
            line_idx += 1
        if line_idx not in line_spans:
            line_spans[line_idx] = (raw_at, raw_at)
        else:
            line_spans[line_idx] = (line_spans[line_idx][0], raw_at)

    if not line_spans:
        return []
    first_line = min(line_spans)
    last_line = max(line_spans)
    first_raw_line = raw[bounds[0][0] : bounds[0][1]]
    opened_match = _OPENED_LINE0.match(first_raw_line)
    base_indent = _indent_width(
        first_raw_line[: len(first_raw_line) - len(first_raw_line.lstrip(" \t"))]
    )
    is_delimited = first_raw_line.lstrip(" \t").startswith("/*")

    entries: list[tuple[int, str, bool]] = []
    for idx in range(first_line, last_line + 1):
        if idx not in line_spans:
            entries.append((0, "", False))
            continue
        lo, hi = line_spans[idx]
        prefix = raw[bounds[idx][0] : lo]
        content = _normal(raw[lo : hi + 1])
        if opened_match is not None:
            if idx == 0:
                indent = _indent_width(prefix[opened_match.end() :])
            elif is_delimited:
                star = _DELIMITED_STAR.match(prefix)
                if star is not None:
                    indent = _indent_width(prefix[star.end() :])
                else:
                    indent = _indent_width(prefix) - base_indent
            else:
                indent = _indent_width(prefix) - base_indent
        else:
            lc = _LINE_COMMENT.match(prefix)
            if lc is not None:
                after = lc.group(3)
                if after.startswith((" ", "\t")):
                    after = after[1:]
                indent = _indent_width(after)
            else:
                indent = _indent_width(prefix)
        entries.append((indent, content, False))

    return _fold_entries(
        entries, allow_first_hanging=(opened_match is not None and first_line == 0)
    )


def _line_leaders_for(suffix: str) -> frozenset[str]:
    """Line-comment leaders admitted for a freeform code file suffix."""
    if suffix in _SLASH_SUFFIXES:
        return _SLASH_LEADERS
    if suffix in _DASH_SUFFIXES:
        return _DASH_LEADERS
    if suffix in _HASH_SUFFIXES:
        return _HASH_LEADERS
    return _ALL_LEADERS


def _match_line_comment(
    line: str, line_index: int, allowed: frozenset[str]
) -> tuple[str, str, str] | None:
    """`(base_ws, leader, rest)` when `line` opens an allowed line comment."""
    if line_index == 0 and line.lstrip(" \t").startswith("#!"):
        return None
    lc = _LINE_COMMENT.match(line)
    if lc is None:
        return None
    base_ws, leader, after = lc.group(1), lc.group(2), lc.group(3)
    if leader not in allowed:
        return None
    if leader == "--":
        if after and after[0] not in (" ", "\t", "-"):
            return None
        if after.startswith("-") and not after.strip("-"):
            return None
    return base_ws, leader, after


def _freeform_paragraphs(rel: str, text: str) -> list[str]:
    """Extract and fold comment or prose paragraphs from a freeform file."""
    path = Path(rel)
    suffix = path.suffix.lower()
    lines = constants.scan_lines(text)
    if suffix in _PROSE_SUFFIXES or path.name.upper() in _PROSE_NAMES:
        return _prose_file_paragraphs(lines, is_markdown=(suffix in _MARKDOWN_SUFFIXES))
    return _freeform_code_paragraphs(lines, _line_leaders_for(suffix))


def _prose_file_paragraphs(lines: list[str], *, is_markdown: bool) -> list[str]:
    """Fold prose lines, headings, blockquotes, and angle-bracket delimited comments."""
    paragraphs: list[str] = []
    entries: list[tuple[int, str, bool]] = []
    in_fence = False

    def flush_entries() -> None:
        if entries:
            paragraphs.extend(_fold_entries(entries))
            entries.clear()

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            entries.append((0, stripped, False))
            in_fence = not in_fence
            i += 1
            continue
        if in_fence:
            entries.append((0, stripped, False))
            i += 1
            continue
        if stripped.startswith("<!--"):
            flush_entries()
            at = line.find("<!--")
            sub_paragraphs, next_i, next_col = _collect_delimited_comment(
                lines, i, at, "<!--", "-->"
            )
            paragraphs.extend(sub_paragraphs)
            if next_i >= n:
                break
            tail = lines[next_i][next_col:].strip()
            if tail:
                paragraphs.extend(
                    _prose_file_paragraphs([tail], is_markdown=is_markdown)
                )
            i = next_i + 1
            continue
        if is_markdown:
            heading = _MD_HEADING.match(stripped)
            if heading is not None:
                title = (heading.group(2) or "").strip()
                entries.append((0, title, True) if title else (0, "", False))
                i += 1
                continue
            quote = _QUOTE_PREFIX.match(line)
            if quote is not None:
                flush_entries()
                quote_entries: list[tuple[int, str, bool]] = []
                while i < n:
                    qm = _QUOTE_PREFIX.match(lines[i])
                    if qm is None:
                        break
                    rest = qm.group(2)
                    q_stripped = rest.strip()
                    if not q_stripped:
                        quote_entries.append((0, "", False))
                    else:
                        hm = _MD_HEADING.match(q_stripped)
                        if hm is not None:
                            title = (hm.group(2) or "").strip()
                            quote_entries.append(
                                (0, title, True) if title else (0, "", False)
                            )
                        else:
                            quote_entries.append(_entry_from(rest))
                    i += 1
                paragraphs.extend(_fold_entries(quote_entries))
                continue
        entries.append(_entry_from(line))
        i += 1

    flush_entries()
    return paragraphs


def _freeform_code_paragraphs(
    lines: list[str], allowed_leaders: frozenset[str]
) -> list[str]:
    """Extract and fold delimited comments and line-comment runs from freeform code."""
    paragraphs: list[str] = []
    allow_slashes = "//" in allowed_leaders
    i = 0
    col = 0
    n = len(lines)
    while i < n:
        if col == 0:
            matched = _match_line_comment(lines[i], i, allowed_leaders)
            if matched is not None:
                base_ws, leader, _ = matched
                entries: list[tuple[int, str, bool]] = []
                while i < n:
                    nxt = _match_line_comment(lines[i], i, allowed_leaders)
                    if nxt is None or nxt[0] != base_ws or nxt[1] != leader:
                        break
                    after = nxt[2]
                    if after.startswith((" ", "\t")):
                        after = after[1:]
                    entries.append(_entry_from(after))
                    i += 1
                paragraphs.extend(_fold_entries(entries))
                continue
        found = _scan_code_comment(lines[i], col, allow_slashes=allow_slashes)
        if found is None:
            i += 1
            col = 0
            continue
        at, opener, closer = found
        if not closer:
            text = lines[i][at + len(opener) :].strip()
            if text:
                paragraphs.append(text)
            i += 1
            col = 0
            continue
        sub_paragraphs, next_i, next_col = _collect_delimited_comment(
            lines, i, at, opener, closer
        )
        paragraphs.extend(sub_paragraphs)
        if next_i >= n:
            break
        i = next_i
        col = next_col
        if col >= len(lines[i]):
            i += 1
            col = 0
    return paragraphs


def _scan_code_comment(
    line: str, start: int, *, allow_slashes: bool = True
) -> tuple[int, str, str] | None:
    """First delimited opener or whitespace-preceded `//` outside single-line quotes."""
    i = start
    quote: str | None = None
    n = len(line)
    while i < n:
        ch = line[i]
        if quote is not None:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ('"', "'", "`"):
            quote = ch
            i += 1
            continue
        if line.startswith("<!--", i):
            return i, "<!--", "-->"
        if line.startswith("/*", i):
            return i, "/*", "*/"
        if (
            allow_slashes
            and line.startswith("//", i)
            and (i == 0 or line[i - 1].isspace())
        ):
            return i, "//", ""
        i += 1
    return None


def _collect_delimited_comment(
    lines: list[str], start_line: int, col: int, opener: str, closer: str
) -> tuple[list[str], int, int]:
    """Fold one `/* ... */` or `<!-- ... -->` comment, returning end cursor."""
    line = lines[start_line]
    open_len = len(opener) + (
        1
        if opener == "/*"
        and line[col + 2 : col + 4] != "*/"
        and line[col + 2 : col + 3] in ("*", "!")
        else 0
    )
    base_indent = _indent_width(line[:col])
    close_col = line.find(closer, col + open_len)
    if close_col != -1:
        inner = line[col + open_len : close_col].strip()
        return ([inner] if inner else []), start_line, close_col + len(closer)

    entries: list[tuple[int, str, bool]] = []
    head = line[col + open_len :]
    if head.startswith((" ", "\t")):
        head = head[1:]
    head_entry = _entry_from(head)
    inline_head = bool(head_entry[1])
    if inline_head:
        entries.append(head_entry)

    for j in range(start_line + 1, len(lines)):
        cur = lines[j]
        close_col = cur.find(closer)
        if close_col != -1:
            entry = _delimited_interior_entry(cur[:close_col], opener, base_indent)
            if entry[1]:
                entries.append(entry)
            return (
                _fold_entries(entries, allow_first_hanging=inline_head),
                j,
                close_col + len(closer),
            )
        entries.append(_delimited_interior_entry(cur, opener, base_indent))
    return (
        _fold_entries(entries, allow_first_hanging=inline_head),
        len(lines),
        0,
    )


def _delimited_interior_entry(
    segment: str, opener: str, base_indent: int
) -> tuple[int, str, bool]:
    """One interior or closing slice of a delimited comment."""
    if opener == "/*":
        star = _DELIMITED_STAR.match(segment)
        if star is not None:
            return _entry_from(segment[star.end() :])
    return _entry_from(segment, base_indent)


def _normal(text: str) -> str:
    """`text` with every whitespace run collapsed to one space."""
    return " ".join(text.split())
