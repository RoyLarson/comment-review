"""Comment and prose paragraph extraction, section folding, and wrap keys.

`fold_sections` folds `BodyLine` records in one pass into sections of
`ProseRun` entries across fences, doctests, tables, headings, shebangs,
section headers, list/field items, and indented literal runs. On a
reader-backed fragment, `fragment_paragraphs`, `project_comment`, and
`wrap_key` read the fragment's `body_lines` and `delimiter`. On a freeform
file, comment leaders are stripped from delimited comments and contiguous
line-comment runs, and prose files fold paragraphs, headings, blockquotes, and
angle-bracket delimited comments through the same `fold_sections`.
"""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from comment_review import constants
from comment_review.reading.comment import Fragment, comment_at
from comment_review.reading.source import BodyLine, Delimiter, indent_width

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


@dataclass(frozen=True)
class FragmentLayout:
    """Formatting metadata needed to re-render prose runs inside one fragment."""

    index: int
    raw_text: str
    delimiter: Delimiter
    suffix: str
    ending: str
    opener_raw: str
    opener_sep: str
    closer_raw: str
    opener_alone: bool
    opener_line: str
    closer_alone: bool
    closer_line: str
    closer_sep: str
    continuation: str
    blank_line: str
    leading_blank_lines: tuple[str, ...]
    section_gap_lines: tuple[tuple[str, ...], ...]
    trailing_blank_lines: tuple[str, ...]


@dataclass(frozen=True)
class RunLayout:
    """Layout metadata for one prose or verbatim run within its fragment."""

    fragment_index: int
    section_index: int
    run_index: int
    first_prefix: str
    subsequent_prefix: str
    first_line_has_opener: bool
    last_line_has_closer: bool
    raw_lines: tuple[str, ...]


@dataclass(frozen=True)
class ProjectedToken:
    """One semantic token paired with its owning run location and raw text."""

    semantic: tuple[str, ...]
    fragment_index: int
    section_index: int
    run_index: int
    raw: str = ""


@dataclass(frozen=True)
class CommentProjection:
    """Structure-preserving projection of one comment's raw text."""

    raw_text: str
    valid_comment: bool
    can_splice: bool
    envelope_key: tuple[object, ...]
    fragments: tuple[FragmentLayout, ...]
    runs: tuple[RunLayout, ...]
    tokens: tuple[ProjectedToken, ...]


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


def _leading_ws(line: str) -> str:
    """Return leading spaces and tabs of `line`."""
    return line[: len(line) - len(line.lstrip(" \t"))]


def _closer_metadata(part: Fragment, content_lines: list[str]) -> tuple[bool, str, str]:
    """Return `(closer_alone, closer_line, closer_sep)` for a fragment."""
    if part.delimiter.kind not in ("delimited", "literal") or not part.closer_raw:
        return False, "", ""
    opener_alone = not part.allow_first_hanging
    if content_lines and (len(content_lines) > 1 or opener_alone):
        tail = content_lines[-1].rstrip(" \t")
        if tail.endswith(part.closer_raw):
            before = tail[: len(tail) - len(part.closer_raw)]
            if not before.strip():
                return True, content_lines[-1], ""
    if part.body_lines:
        last_raw = part.body_lines[-1].raw
        closer_sep = last_raw[len(last_raw.rstrip(" \t")) :]
        return False, "", closer_sep
    return False, "", ""


def _subsequent_prefix(
    part: Fragment, run: ProseRun, first_prefix: str, first_line_has_opener: bool
) -> str:
    """Continuation prefix for wrapping lines after the first line of `run`."""
    if len(run.lines) > 1:
        line1 = run.lines[1]
        return line1.raw_prefix + _leading_ws(line1.raw)
    if first_line_has_opener:
        return part.rest
    stripped = run.lines[0].raw.lstrip(" \t")
    item_match = _LIST_OR_FIELD.match(stripped)
    if item_match is not None:
        prefix_text = item_match.group(0)
        if stripped.startswith(("-", "*", "+")) or stripped[0].isdigit():
            return first_prefix + " " * len(prefix_text)
        return first_prefix + " " * 4
    return first_prefix


def _opener_sep(part: Fragment, *, is_enclosed: bool, opener_alone: bool) -> str:
    """Original whitespace following `opener_raw` on line 0 when enclosed."""
    if not is_enclosed:
        return ""
    if opener_alone or not part.body_lines:
        return " " if part.delimiter.kind == "delimited" else ""
    line0 = part.body_lines[0]
    after_prefix = line0.raw_prefix.removeprefix(part.opener_raw)
    if after_prefix != line0.raw_prefix:
        return after_prefix + _leading_ws(line0.raw)
    return _leading_ws(line0.raw)


@lru_cache(maxsize=512)
def project_comment(address: str, anchor: str, raw_text: str) -> CommentProjection:
    """Project `raw_text` into layout metadata and semantic tokens.

    Built directly over `comment_at` and `fold_sections` with no second parser.
    Line breaks are normalized to LF before projection so wrap equivalence and
    comment merging remain independent of CRLF/CR/LF input variations.
    """
    trailing_newline = raw_text.endswith(("\n", "\r"))
    if raw_text == "":
        return CommentProjection(
            raw_text=raw_text,
            valid_comment=False,
            can_splice=False,
            envelope_key=("RAW", ""),
            fragments=(),
            runs=(),
            tokens=(),
        )
    normalized = constants.LINE_BREAK.sub("\n", raw_text)
    comment = comment_at(address, normalized, anchor=anchor, newline="\n")
    if any(part.delimiter.kind == "unparsed" for part in comment.fragments):
        return CommentProjection(
            raw_text=raw_text,
            valid_comment=False,
            can_splice=False,
            envelope_key=("RAW", raw_text),
            fragments=(),
            runs=(),
            tokens=(),
        )
    norm_lines = constants.text_lines(normalized)
    first_indent = _leading_ws(norm_lines[0]) if norm_lines else ""
    frag_envelopes = tuple(
        (
            part.delimiter.kind,
            part.delimiter.opener,
            part.delimiter.closer,
            part.delimiter.parenthesised,
            part.delimiter.quotes if part.delimiter.kind == "literal" else (),
            part.suffix,
        )
        for part in comment.fragments
    )
    envelope_key: tuple[object, ...] = (first_indent, trailing_newline, frag_envelopes)
    can_splice = all(part.can_splice for part in comment.fragments)

    layouts: list[FragmentLayout] = []
    run_layouts: list[RunLayout] = []
    tokens: list[ProjectedToken] = []
    for f_idx, part in enumerate(comment.fragments):
        if f_idx > 0:
            tokens.append(ProjectedToken(("FRAG_BREAK",), f_idx, -1, -1))
        tail_len = len(part.suffix) if part.suffix else len(part.ending)
        content_raw = part.raw_text[:-tail_len] if tail_len else part.raw_text
        content_lines = constants.text_lines(content_raw)
        is_enclosed = part.delimiter.kind in ("delimited", "literal")
        opener_alone = is_enclosed and not part.allow_first_hanging
        opener_line = content_lines[0] if opener_alone and content_lines else ""
        closer_alone, closer_line, closer_sep = _closer_metadata(part, content_lines)
        opener_sep = _opener_sep(
            part, is_enclosed=is_enclosed, opener_alone=opener_alone
        )
        if is_enclosed:
            blank_line = (
                part.rest.rstrip(" \t") if part.delimiter.kind == "delimited" else ""
            )
        elif part.delimiter.kind == "line":
            blank_line = part.rest.rstrip(" \t")
        else:
            blank_line = ""

        sections = fold_sections(
            part.body_lines, allow_first_hanging=part.allow_first_hanging
        )
        cursor = 0
        leading_blanks: list[str] = []
        section_gaps: list[tuple[str, ...]] = []

        def take_blanks_before(
            target_line: BodyLine,
            _body: tuple[BodyLine, ...] = part.body_lines,
        ) -> tuple[str, ...]:
            nonlocal cursor
            blanks: list[str] = []
            while cursor < len(_body) and _body[cursor] is not target_line:
                blanks.append(_body[cursor].raw_prefix + _body[cursor].raw)
                cursor += 1
            return tuple(blanks)

        for s_idx, section in enumerate(sections):
            gap = take_blanks_before(section[0].lines[0])
            if s_idx == 0:
                leading_blanks.extend(gap)
            else:
                section_gaps.append(gap)
                tokens.append(ProjectedToken(("SEC_BREAK",), f_idx, s_idx, -1))
            for r_idx, run in enumerate(section):
                if r_idx > 0:
                    tokens.append(ProjectedToken(("RUN_BREAK",), f_idx, s_idx, r_idx))
                take_blanks_before(run.lines[0])
                cursor += len(run.lines)
                line0 = run.lines[0]
                first_prefix = line0.raw_prefix + _leading_ws(line0.raw)
                first_has_opener = (
                    is_enclosed and not opener_alone and s_idx == 0 and r_idx == 0
                )
                last_has_closer = (
                    is_enclosed
                    and bool(part.closer_raw)
                    and not closer_alone
                    and s_idx == len(sections) - 1
                    and r_idx == len(section) - 1
                )
                sub_prefix = (
                    first_prefix
                    if run.verbatim
                    else _subsequent_prefix(part, run, first_prefix, first_has_opener)
                )
                raw_run_lines = tuple(bl.raw_prefix + bl.raw for bl in run.lines)
                run_layouts.append(
                    RunLayout(
                        fragment_index=f_idx,
                        section_index=s_idx,
                        run_index=r_idx,
                        first_prefix=first_prefix,
                        subsequent_prefix=sub_prefix,
                        first_line_has_opener=first_has_opener,
                        last_line_has_closer=last_has_closer,
                        raw_lines=raw_run_lines,
                    )
                )
                if run.verbatim:
                    for bl in run.lines:
                        tokens.append(
                            ProjectedToken(
                                ("VERBATIM", bl.raw.rstrip("\r\n")),
                                f_idx,
                                s_idx,
                                r_idx,
                                raw=bl.raw_prefix + bl.raw,
                            )
                        )
                else:
                    words = run.text.split()
                    raw_seps = _extract_word_seps(run)
                    for w_idx, word in enumerate(words):
                        if w_idx > 0:
                            sep = (
                                raw_seps[w_idx - 1]
                                if w_idx - 1 < len(raw_seps)
                                else " "
                            )
                            tokens.append(
                                ProjectedToken(
                                    ("SOFT_SEP",),
                                    f_idx,
                                    s_idx,
                                    r_idx,
                                    raw=sep,
                                )
                            )
                        tokens.append(
                            ProjectedToken(
                                ("WORD", word),
                                f_idx,
                                s_idx,
                                r_idx,
                                raw=word,
                            )
                        )
        trailing_blanks = tuple(
            bl.raw_prefix + bl.raw for bl in part.body_lines[cursor:]
        )
        layouts.append(
            FragmentLayout(
                index=f_idx,
                raw_text=part.raw_text,
                delimiter=part.delimiter,
                suffix=part.suffix,
                ending=part.ending,
                opener_raw=part.opener_raw,
                opener_sep=opener_sep,
                closer_raw=part.closer_raw,
                opener_alone=opener_alone,
                opener_line=opener_line,
                closer_alone=closer_alone,
                closer_line=closer_line,
                closer_sep=closer_sep,
                continuation=part.rest,
                blank_line=blank_line,
                leading_blank_lines=tuple(leading_blanks),
                section_gap_lines=tuple(section_gaps),
                trailing_blank_lines=trailing_blanks,
            )
        )
    return CommentProjection(
        raw_text=raw_text,
        valid_comment=True,
        can_splice=can_splice,
        envelope_key=envelope_key,
        fragments=tuple(layouts),
        runs=tuple(run_layouts),
        tokens=tuple(tokens),
    )


def _extract_word_seps(run: ProseRun) -> list[str]:
    """Raw whitespace/continuation separators between adjacent prose words."""
    seps: list[str] = []
    seen_word = False
    for bl in run.lines:
        pieces = re.split(r"(\s+)", bl.raw.strip())
        if not pieces or pieces == [""]:
            continue
        if seen_word:
            seps.append(f"\n{bl.raw_prefix}{_leading_ws(bl.raw)}")
        else:
            seen_word = True
        for piece in pieces[1::2]:
            seps.append(piece)
    return seps


def envelope_core(proj: CommentProjection) -> tuple[object, ...]:
    """Envelope tuple excluding trailing-newline termination."""
    if not proj.valid_comment:
        return proj.envelope_key
    return (proj.envelope_key[0], proj.envelope_key[2])


def wrap_key_of(proj: CommentProjection) -> tuple[object, ...]:
    """Wrap-equivalence key computed directly from a `CommentProjection`."""
    if not proj.valid_comment:
        return ("RAW", proj.raw_text)
    semantic = tuple(
        token.semantic for token in proj.tokens if token.semantic != ("SOFT_SEP",)
    )
    return (proj.envelope_key, semantic)


def wrap_key(address: str, anchor: str, text: str) -> tuple[object, ...]:
    """Wrap-equivalence key preserving structure, delimiters, indent, and prose."""
    return wrap_key_of(project_comment(address, anchor, text))


def combine_normalized_paragraphs(paragraphs: Iterable[str]) -> str:
    """Combine normalized nonempty paragraphs with NUL separators."""
    return "\0".join(
        part for part in (normalize_prose(item) for item in paragraphs) if part
    )


def _freeform_paragraphs(
    rel: str, text: str, *, target_line: int | None = None
) -> list[str]:
    """Extract freeform prose/comment paragraphs, optionally scoped to `target_line`."""
    path = Path(rel)
    suffix = path.suffix.lower()
    lines = constants.scan_lines(text)
    if target_line is not None and not (0 <= target_line < len(lines)):
        return []
    if suffix in _PROSE_SUFFIXES or path.name.upper() in _PROSE_NAMES:
        return _prose_file_paragraphs(
            lines,
            is_markdown=(suffix in _MARKDOWN_SUFFIXES),
            target_line=target_line,
        )
    return _freeform_code_paragraphs(
        lines, _line_leaders_for(suffix), target_line=target_line
    )


def freeform_paragraphs(rel: str, text: str) -> list[str]:
    """Extract and fold comment or prose paragraphs from a freeform file."""
    return _freeform_paragraphs(rel, text)


def freeform_paragraph_at(rel: str, text: str, lineno: int) -> str:
    """Normalized paragraphs from the comment or prose paragraph at 1-based `lineno`."""
    return combine_normalized_paragraphs(
        _freeform_paragraphs(rel, text, target_line=lineno - 1)
    )


def _section_paragraphs_for_line(
    entry_lines: list[tuple[int, BodyLine]],
    target_line: int | None,
    *,
    allow_first_hanging: bool = False,
    whole_if_absent: bool = False,
) -> list[str]:
    """Fold `entry_lines`, keeping all sections or only the one at `target_line`."""
    if not entry_lines:
        return []
    target_entry: BodyLine | None = None
    if target_line is not None:
        target_entry = next(
            (entry for line_no, entry in entry_lines if line_no == target_line), None
        )
        if target_entry is None and not whole_if_absent:
            return []
        if target_entry is not None and not target_entry.raw.strip():
            return []
    sections = fold_sections(
        [entry for _, entry in entry_lines],
        allow_first_hanging=allow_first_hanging,
    )
    if target_entry is None:
        return _sections_to_paragraphs(sections)
    for section in sections:
        if any(bl is target_entry for run in section for bl in run.lines):
            return _sections_to_paragraphs((section,))
    return []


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


def _prose_file_paragraphs(
    lines: list[str], *, is_markdown: bool, target_line: int | None = None
) -> list[str]:
    """Fold prose lines, headings, blockquotes, and angle-bracket delimited comments."""
    paragraphs: list[str] = []
    entry_lines: list[tuple[int, BodyLine]] = []
    in_fence: str | None = None

    def flush_entries() -> None:
        if entry_lines:
            paragraphs.extend(_section_paragraphs_for_line(entry_lines, target_line))
            entry_lines.clear()

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        stripped = line.strip()
        fence_match = (
            _FENCE.match(stripped) if stripped.startswith(("```", "~~~")) else None
        )
        if in_fence is not None:
            entry_lines.append((i, BodyLine(0, stripped)))
            in_fence = _next_fence(in_fence, fence_match)
            i += 1
            continue
        opened_fence = _next_fence(None, fence_match)
        if opened_fence is not None:
            entry_lines.append((i, BodyLine(0, stripped)))
            in_fence = opened_fence
            i += 1
            continue
        if stripped.startswith("<!--"):
            flush_entries()
            at = line.find("<!--")
            sub_paragraphs, next_i, next_col = _collect_delimited_comment(
                lines, i, at, "<!--", "-->", target_line=target_line
            )
            paragraphs.extend(sub_paragraphs)
            if next_i >= n:
                break
            tail = lines[next_i][next_col:].strip()
            if tail and (target_line is None or target_line == next_i):
                paragraphs.extend(
                    _prose_file_paragraphs([tail], is_markdown=is_markdown)
                )
            i = next_i + 1
            continue
        if is_markdown:
            heading = _MD_HEADING.match(stripped)
            if heading is not None:
                entry_lines.append((i, _heading_entry(heading)))
                i += 1
                continue
            quote = _QUOTE_PREFIX.match(line)
            if quote is not None:
                flush_entries()
                quote_lines: list[tuple[int, BodyLine]] = []
                while i < n:
                    qm = _QUOTE_PREFIX.match(lines[i])
                    if qm is None:
                        break
                    rest = qm.group(2)
                    q_stripped = rest.strip()
                    if not q_stripped:
                        q_entry = BodyLine(0, "")
                    else:
                        hm = _MD_HEADING.match(q_stripped)
                        q_entry = (
                            _heading_entry(hm) if hm is not None else _entry_from(rest)
                        )
                    quote_lines.append((i, q_entry))
                    i += 1
                paragraphs.extend(
                    _section_paragraphs_for_line(quote_lines, target_line)
                )
                continue
        entry_lines.append((i, _entry_from(line)))
        i += 1

    flush_entries()
    return paragraphs


def _freeform_code_paragraphs(
    lines: list[str],
    allowed_leaders: frozenset[str],
    *,
    target_line: int | None = None,
) -> list[str]:
    """Extract and fold delimited comments and line-comment runs from freeform code."""
    paragraphs: list[str] = []
    allow_slashes = "//" in allowed_leaders
    allow_hash = allowed_leaders == _HASH_LEADERS
    i = 0
    col = 0
    n = len(lines)
    while i < n:
        if col == 0:
            matched = _match_line_comment(lines[i], i, allowed_leaders)
            if matched is not None:
                base_ws, leader, _ = matched
                run_start = i
                entry_lines: list[tuple[int, BodyLine]] = []
                while i < n:
                    nxt = _match_line_comment(lines[i], i, allowed_leaders)
                    if nxt is None or nxt[0] != base_ws or nxt[1] != leader:
                        break
                    after = nxt[2]
                    if after.startswith((" ", "\t")):
                        after = after[1:]
                    entry_lines.append((i, _entry_from(after)))
                    i += 1
                if target_line is None or run_start <= target_line < i:
                    paragraphs.extend(
                        _section_paragraphs_for_line(entry_lines, target_line)
                    )
                continue
        found = _scan_code_comment(
            lines[i], col, allow_slashes=allow_slashes, allow_hash=allow_hash
        )
        if found is None:
            i += 1
            col = 0
            continue
        at, opener, closer = found
        if not closer:
            text = lines[i][at + len(opener) :].strip()
            if text and (target_line is None or target_line == i):
                paragraphs.append(text)
            i += 1
            col = 0
            continue
        sub_paragraphs, next_i, next_col = _collect_delimited_comment(
            lines, i, at, opener, closer, target_line=target_line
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
    line: str,
    start: int,
    *,
    allow_slashes: bool = True,
    allow_hash: bool = False,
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
        if allow_hash and ch == "#" and (i == 0 or line[i - 1].isspace()):
            return None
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
    lines: list[str],
    start_line: int,
    col: int,
    opener: str,
    closer: str,
    *,
    target_line: int | None = None,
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
        keep = bool(inner) and (target_line is None or target_line == start_line)
        return ([inner] if keep else []), start_line, close_col + len(closer)

    entry_lines: list[tuple[int, BodyLine]] = []
    head = line[col + open_len :]
    if head.startswith((" ", "\t")):
        head = head[1:]
    head_entry = _entry_from(head)
    inline_head = bool(head_entry.raw.strip())
    if inline_head:
        entry_lines.append((start_line, head_entry))

    end_line = len(lines)
    end_col = 0
    for j in range(start_line + 1, len(lines)):
        cur = lines[j]
        close_col = cur.find(closer)
        if close_col != -1:
            entry = _delimited_interior_entry(cur[:close_col], opener, base_indent)
            if entry.raw.strip():
                entry_lines.append((j, entry))
            end_line = j
            end_col = close_col + len(closer)
            break
        entry_lines.append((j, _delimited_interior_entry(cur, opener, base_indent)))
    in_span = target_line is None or start_line <= target_line <= min(
        end_line, len(lines) - 1
    )
    kept = (
        _section_paragraphs_for_line(
            entry_lines,
            target_line,
            allow_first_hanging=inline_head,
            whole_if_absent=True,
        )
        if in_span
        else []
    )
    return kept, end_line, end_col


def _delimited_interior_entry(segment: str, opener: str, base_indent: int) -> BodyLine:
    """One interior or closing slice of a delimited comment."""
    if opener == "/*":
        star = _DELIMITED_STAR.match(segment)
        if star is not None:
            return _entry_from(segment[star.end() :])
    return _entry_from(segment, base_indent)
