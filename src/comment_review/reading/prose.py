"""Comment and prose paragraph extraction, section folding, and wrap keys.

`fold_sections` folds `BodyLine` records in one pass into sections of
`ProseRun` entries across fences, doctests, tables, headings, shebangs,
section headers, list/field items, and indented literal runs. On a
reader-backed fragment, `fragment_paragraphs` and `wrap_key` read the
fragment's `body_lines` and `delimiter`. On a freeform file, comment leaders
are stripped from delimited comments and contiguous line-comment runs, and
prose files fold paragraphs, headings, blockquotes, and angle-bracket
delimited comments through the same `fold_sections`.
"""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from comment_review import constants
from comment_review.reading.comment import Fragment, comment_at
from comment_review.reading.source import BodyLine, indent_width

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
_HASH_LEADERS = frozenset({"#"})
_ALL_LEADERS = frozenset({"///", "//!", "//", "--", "#"})
_LIST_OR_FIELD = re.compile(
    r"^(?:"
    r"[-*+]\s+"
    r"|\d+[.)]\s+"
    r"|:[A-Za-z_][A-Za-z0-9_ ]*:\s+"
    r"|\*\*[A-Za-z_][A-Za-z0-9_.]*\*\*\s*:\s+"
    r"|[A-Za-z_][A-Za-z0-9_.]*(?:\s*\([^)]*\))?\s*:\s+"
    r")"
)
_MD_HEADING = re.compile(r"^(#{1,6})(?:[ \t]+(.*)|[ \t]*)$")
_FENCE = re.compile(r"^(`{3,}|~{3,})(.*)$")
_QUOTE_PREFIX = re.compile(r"^([ \t]*(?:>[ \t]?)+)(.*)$")
_LINE_COMMENT = re.compile(r"^([ \t]*)(///|//!|//|--|#)(.*)$")
_DELIMITED_STAR = re.compile(r"^[ \t]*\*[ \t]?")


@dataclass(frozen=True)
class ProseRun:
    """One contiguous prose or verbatim run inside a folded section."""

    verbatim: bool
    text: str
    lines: tuple[BodyLine, ...] = field(default=(), compare=False, repr=False)


def normalize_prose(text: str) -> str:
    """Return `text` with every whitespace run collapsed to one space."""
    return " ".join(text.split())


def prose_sentences(paragraphs: Iterable[str]) -> list[str]:
    """Split each paragraph at sentence ends with whitespace normalized."""
    return [
        sentence
        for paragraph in paragraphs
        for sentence in _SENTENCE_END.split(normalize_prose(paragraph))
        if sentence
    ]


def _next_fence(in_fence: str | None, fence_match: re.Match[str] | None) -> str | None:
    """Updated opening fence delimiter after inspecting one line."""
    if fence_match is None:
        return in_fence
    fence_seq, rest = fence_match.group(1), fence_match.group(2)
    match in_fence:
        case None:
            return None if fence_seq in rest else fence_seq
        case opener if (
            fence_seq[0] == opener[0]
            and len(fence_seq) >= len(opener)
            and not rest.strip()
        ):
            return None
        case _:
            return in_fence


def _finalize_run(verbatim: bool, lines: list[BodyLine]) -> ProseRun:
    if verbatim:
        text = "\n".join(line.raw.rstrip("\r\n") for line in lines)
    else:
        text = normalize_prose(" ".join(line.raw.strip() for line in lines))
    return ProseRun(verbatim=verbatim, text=text, lines=tuple(lines))


def fold_sections(
    lines: Sequence[BodyLine], *, allow_first_hanging: bool = False
) -> tuple[tuple[ProseRun, ...], ...]:
    """Fold `BodyLine` records in one pass into sections of `ProseRun` entries.

    Blank lines split sections except inside code fences. Code
    fences (3+ backticks or tildes; inline single-line spans are prose),
    `>>>` / `...` doctests and lines following them within a section, `|`
    table rows, ATX headings, `is_heading`, `is_shebang`, and 4-space indented
    runs (`indent >= base + 4` outside list/field items) stay verbatim.
    """
    sections: list[tuple[ProseRun, ...]] = []
    runs: list[tuple[bool, list[BodyLine]]] = []
    para_indent: int | None = None
    in_item = False
    prev_header = False
    hanging = False
    in_fence: str | None = None
    in_doctest = False
    indented_base: int | None = None

    def reset_flow(*, header: bool = False) -> None:
        nonlocal para_indent, in_item, prev_header, hanging, indented_base
        para_indent = None
        in_item = False
        prev_header = header
        hanging = False
        indented_base = None

    def flush_section() -> None:
        nonlocal in_doctest
        if runs:
            sections.append(
                tuple(_finalize_run(verbatim, group) for verbatim, group in runs)
            )
            runs.clear()
        in_doctest = False
        reset_flow()

    for index, line in enumerate(lines):
        stripped = line.raw.strip()
        if not stripped:
            if in_fence is not None:
                runs[-1][1].append(line)
            else:
                flush_section()
            continue

        fence_match = (
            _FENCE.match(stripped) if stripped.startswith(("```", "~~~")) else None
        )
        if in_fence is not None:
            runs[-1][1].append(line)
            in_fence = _next_fence(in_fence, fence_match)
            if in_fence is None:
                reset_flow(header=True)
            continue

        opened_fence = _next_fence(None, fence_match)
        if opened_fence is not None:
            runs.append((True, [line]))
            in_fence = opened_fence
            in_doctest = False
            reset_flow(header=True)
            continue

        is_doctest_prompt = stripped.startswith(">>>")
        if in_doctest or is_doctest_prompt or stripped.startswith("..."):
            if in_doctest and runs and runs[-1][0]:
                runs[-1][1].append(line)
            else:
                runs.append((True, [line]))
            if is_doctest_prompt:
                in_doctest = True
            reset_flow(header=True)
            continue

        if (
            line.is_heading
            or line.is_shebang
            or (stripped.startswith("#") and _MD_HEADING.match(stripped))
        ):
            runs.append((True, [line]))
            reset_flow(header=True)
            continue

        if stripped.startswith("|"):
            runs.append((True, [line]))
            reset_flow(header=True)
            continue

        if indented_base is not None:
            if line.indent >= indented_base:
                runs[-1][1].append(line)
                continue
            reset_flow()

        if stripped.endswith(":"):
            runs.append((False, [line]))
            reset_flow(header=True)
            continue

        is_item = _LIST_OR_FIELD.match(stripped) is not None
        if is_item or prev_header or para_indent is None:
            runs.append((False, [line]))
            para_indent = line.indent
            in_item = is_item
            prev_header = False
            hanging = allow_first_hanging and index == 0 and not is_item
            continue

        if line.indent > para_indent and not in_item and hanging:
            runs[-1][1].append(line)
            para_indent = line.indent
            hanging = False
            continue

        if not in_item and not hanging and line.indent >= para_indent + 4:
            runs.append((True, [line]))
            indented_base = para_indent + 4
            continue

        if line.indent < para_indent or (line.indent > para_indent and not in_item):
            runs.append((False, [line]))
            para_indent = line.indent
            in_item = False
            prev_header = False
            hanging = False
            continue

        runs[-1][1].append(line)
        hanging = False

    flush_section()
    return tuple(sections)


def _sections_to_paragraphs(sections: tuple[tuple[ProseRun, ...], ...]) -> list[str]:
    out: list[str] = []
    for section in sections:
        for run in section:
            if run.verbatim:
                out.extend(
                    line.strip() for line in run.text.split("\n") if line.strip()
                )
            else:
                out.append(run.text)
    return out


def fragment_paragraphs(fragment: Fragment) -> list[str]:
    """Fold wrapped prose lines within `fragment` using its `body_lines`.

    Where `body_lines` is empty (such as a manually constructed fragment),
    `fragment.text` is returned whole when nonempty.
    """
    if not fragment.text:
        return []
    if not fragment.body_lines:
        return [fragment.text]
    sections = fold_sections(
        fragment.body_lines, allow_first_hanging=fragment.allow_first_hanging
    )
    return _sections_to_paragraphs(sections)


def wrap_key(address: str, anchor: str, text: str) -> tuple[object, ...]:
    """Wrap-equivalence key preserving structure, delimiters, indent, and prose."""
    comment = comment_at(address, text, anchor=anchor)
    if any(part.delimiter.kind == "unparsed" for part in comment.fragments):
        return ("unparsed", text)
    if comment.text == "":
        return ("", "") if text == "" else ("", text)
    lines = constants.text_lines(text)
    first_line = lines[0] if lines else ""
    first_indent = first_line[: len(first_line) - len(first_line.lstrip(" \t"))]
    trailing_newline = text.endswith(("\n", "\r"))
    fragment_keys = []
    for part in comment.fragments:
        delim = part.delimiter
        envelope = (
            delim.kind,
            delim.opener,
            delim.closer,
            delim.parenthesised,
            delim.quotes if delim.kind == "literal" else (),
        )
        sections = fold_sections(
            part.body_lines, allow_first_hanging=part.allow_first_hanging
        )
        section_keys = tuple(
            tuple((run.verbatim, run.text) for run in section) for section in sections
        )
        fragment_keys.append((envelope, part.suffix, section_keys))
    return (first_indent, trailing_newline, tuple(fragment_keys))


def freeform_paragraphs(rel: str, text: str) -> list[str]:
    """Extract and fold comment or prose paragraphs from a freeform file."""
    path = Path(rel)
    suffix = path.suffix.lower()
    lines = constants.scan_lines(text)
    if suffix in _PROSE_SUFFIXES or path.name.upper() in _PROSE_NAMES:
        return _prose_file_paragraphs(lines, is_markdown=(suffix in _MARKDOWN_SUFFIXES))
    return _freeform_code_paragraphs(lines, _line_leaders_for(suffix))


def _entry_from(raw: str, offset: int = 0) -> BodyLine:
    """One line as a `BodyLine`, preserving raw text and relative indent."""
    if not raw.strip():
        return BodyLine(0, "")
    ws = raw[: len(raw) - len(raw.lstrip(" \t"))]
    return BodyLine(indent_width(ws) - offset, raw.lstrip(" \t"))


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


def _heading_entry(heading: re.Match[str]) -> BodyLine:
    """One markdown heading match as a `BodyLine`, or blank if empty."""
    title = (heading.group(2) or "").strip()
    return BodyLine(0, title, is_heading=True) if title else BodyLine(0, "")


def _prose_file_paragraphs(lines: list[str], *, is_markdown: bool) -> list[str]:
    """Fold prose lines, headings, blockquotes, and angle-bracket delimited comments."""
    paragraphs: list[str] = []
    entries: list[BodyLine] = []
    in_fence: str | None = None

    def flush_entries() -> None:
        if entries:
            paragraphs.extend(_sections_to_paragraphs(fold_sections(entries)))
            entries.clear()

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()
        fence_match = (
            _FENCE.match(stripped) if stripped.startswith(("```", "~~~")) else None
        )
        if in_fence is not None:
            entries.append(BodyLine(0, stripped))
            in_fence = _next_fence(in_fence, fence_match)
            i += 1
            continue
        opened_fence = _next_fence(None, fence_match)
        if opened_fence is not None:
            entries.append(BodyLine(0, stripped))
            in_fence = opened_fence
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
                entries.append(_heading_entry(heading))
                i += 1
                continue
            quote = _QUOTE_PREFIX.match(line)
            if quote is not None:
                flush_entries()
                quote_entries: list[BodyLine] = []
                while i < n:
                    qm = _QUOTE_PREFIX.match(lines[i])
                    if qm is None:
                        break
                    rest = qm.group(2)
                    q_stripped = rest.strip()
                    if not q_stripped:
                        quote_entries.append(BodyLine(0, ""))
                    else:
                        hm = _MD_HEADING.match(q_stripped)
                        if hm is not None:
                            quote_entries.append(_heading_entry(hm))
                        else:
                            quote_entries.append(_entry_from(rest))
                    i += 1
                paragraphs.extend(_sections_to_paragraphs(fold_sections(quote_entries)))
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
                entries: list[BodyLine] = []
                while i < n:
                    nxt = _match_line_comment(lines[i], i, allowed_leaders)
                    if nxt is None or nxt[0] != base_ws or nxt[1] != leader:
                        break
                    after = nxt[2]
                    if after.startswith((" ", "\t")):
                        after = after[1:]
                    entries.append(_entry_from(after))
                    i += 1
                paragraphs.extend(_sections_to_paragraphs(fold_sections(entries)))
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
    base_indent = indent_width(line[:col])
    close_col = line.find(closer, col + open_len)
    if close_col != -1:
        inner = line[col + open_len : close_col].strip()
        return ([inner] if inner else []), start_line, close_col + len(closer)

    entries: list[BodyLine] = []
    head = line[col + open_len :]
    if head.startswith((" ", "\t")):
        head = head[1:]
    head_entry = _entry_from(head)
    inline_head = bool(head_entry.raw.strip())
    if inline_head:
        entries.append(head_entry)

    for j in range(start_line + 1, len(lines)):
        cur = lines[j]
        close_col = cur.find(closer)
        if close_col != -1:
            entry = _delimited_interior_entry(cur[:close_col], opener, base_indent)
            if entry.raw.strip():
                entries.append(entry)
            return (
                _sections_to_paragraphs(
                    fold_sections(entries, allow_first_hanging=inline_head)
                ),
                j,
                close_col + len(closer),
            )
        entries.append(_delimited_interior_entry(cur, opener, base_indent))
    return (
        _sections_to_paragraphs(
            fold_sections(entries, allow_first_hanging=inline_head)
        ),
        len(lines),
        0,
    )


def _delimited_interior_entry(segment: str, opener: str, base_indent: int) -> BodyLine:
    """One interior or closing slice of a delimited comment."""
    if opener == "/*":
        star = _DELIMITED_STAR.match(segment)
        if star is not None:
            return _entry_from(segment[star.end() :])
    return _entry_from(segment, base_indent)
