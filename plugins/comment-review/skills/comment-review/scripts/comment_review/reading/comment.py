"""A paragraph's comment form: read from its raw text, and restored to it.

`comment_form` and `comment_at` parse a comment's markers and fragments for
`Paragraph.text` and `desk.marks.rules`; `Comment`, `Docstring`, and `Fragment`
hold what they found and take prose out of that form.

Language-specific paragraph scanning dispatches through `ReaderBinding` in
`reading.readers`.
"""

import re
import textwrap
from bisect import bisect_left
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cache
from itertools import pairwise
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from comment_review import constants
from comment_review.reading.addresser import cue_of
from comment_review.reading.definitions import LanguageDefinition
from comment_review.reading.diagnostics import ReadFailure
from comment_review.reading.language import line_comment_marker
from comment_review.reading.series import Series
from comment_review.reading.source import (
    BodyLine,
    CommentSpan,
    Delimiter,
    body_line,
    indent_width,
)

if TYPE_CHECKING:
    from comment_review.reading.readers import ParagraphScanner


def split_base_indent(line: str, base_indent: int) -> tuple[str, str, int]:
    """Split leading whitespace up to `base_indent` columns (4-space tabs).

    Returns `(raw_prefix, raw, relative_indent)` without clamping negative
    outdents. When a tab crosses `base_indent`, it stays in `raw` so
    `raw_prefix + raw` reconstructs `line`.
    """
    if not line.strip():
        return "", line, 0
    ws_len = len(line) - len(line.lstrip(" \t"))
    ws = line[:ws_len]
    rel = indent_width(ws) - base_indent
    if rel < 0 or base_indent <= 0:
        return "", line, rel
    col = 0
    cut = 0
    while cut < ws_len:
        step = 4 - (col % 4) if ws[cut] == "\t" else 1
        if col + step > base_indent:
            break
        col += step
        cut += 1
    return line[:cut], line[cut:], rel


@dataclass(frozen=True)
class Fragment:
    """Prose inside one comment form, with its original markers and layout."""

    raw_text: str
    text: str
    paragraphs: tuple[str, ...]
    rest: str
    ending: str = ""
    anchor_width: int = 0
    positions: tuple[int, ...] = ()
    suffix: str = ""
    newline: str = "\n"
    delimiter: Delimiter = field(default_factory=Delimiter)
    body_lines: tuple[BodyLine, ...] = ()
    allow_first_hanging: bool = False
    opener_raw: str = ""
    closer_raw: str = ""
    can_splice: bool = True

    def cut(self, start: int, end: int) -> str | None:
        """This fragment's raw text with its prose `[start, end)` taken out.

        Only the lines holding the removed prose are rewritten. Each run of them
        between blank lines is set again from its first line's lead, its second
        line's lead for any line after, and its last line's trail, at the
        paragraph's own width; every other line is kept byte for byte. A run
        left with no prose goes, with the blank line it would strand. None where the
        prose cannot be mapped back onto the raw text, where an emptied first
        line's opener has no prose below to come up onto it, or where an emptied
        line's closer has no line above to move onto.
        """
        text, at, raw = self.text, self.positions, self.raw_text
        if len(at) != len(text):
            return None
        marks = [i for i in range(start, end) if not text[i].isspace()]
        if not marks:
            return raw
        lo, hi = at[marks[0]], at[marks[-1]] + 1
        lines = raw.split("\n")
        bounds, offset = [], 0
        for line in lines:
            bounds.append((offset, offset + len(line)))
            offset += len(line) + 1
        first = raw.count("\n", 0, lo)
        last = raw.count("\n", 0, hi - 1)
        cr = "\r" if self.newline == "\r\n" else ""
        width = max(
            [
                len(lines[0].rstrip("\r")) + self.anchor_width,
                *(len(line.rstrip("\r")) for line in lines[1:]),
            ]
        )

        def prose_on(n: int) -> list[int]:
            begin, finish = bounds[n]
            return [
                i
                for i in range(bisect_left(at, begin), bisect_left(at, finish))
                if not text[i].isspace()
            ]

        out = lines[:first]
        # Whether each line of `out` holds prose, and where an emptied run went.
        held = [bool(prose_on(k)) for k in range(first)]
        emptied: list[int] = []
        run: list[int] = []
        n = first
        while n <= last + 1:
            if n <= last and prose_on(n):
                run.append(n)
                n += 1
                continue
            if run:
                wrapped, lead, trail = self._set_run(
                    run, lines, bounds, prose_on, start, end, width
                )
                trail = trail.removesuffix("\r")
                if not wrapped and run[0] == 0 and lead.strip() != self.rest.strip():
                    # The opener stood on the emptied line: the next line holding
                    # prose comes up onto it, and the blank lines between go.
                    below = range(run[-1] + 1, len(lines))
                    up = next((k for k in below if prose_on(k)), None)
                    if up is None:
                        return None
                    wrapped, _, _ = self._set_run(
                        [*run, up], lines, bounds, prose_on, start, end, width
                    )
                    out.extend(wrapped)
                    held += [True] * len(wrapped)
                    run = []
                    n, last = up + 1, max(last, up)
                    continue
                setting = bool(wrapped)
                if not wrapped and trail.strip():
                    # Trailing blank separator lines above a closing line are
                    # stranded once the run holding the closer empties.
                    marker = self.rest.strip()
                    while out and not held[-1] and out[-1].strip() == marker:
                        out.pop()
                        held.pop()
                    emptied = [site for site in emptied if site < len(out)]
                    if not (out and out[-1].strip()):
                        return None
                    # A closer on an emptied line moves up onto the line above,
                    # or stands on a line of its own where that line has no room.
                    tail_cr = cr if run[-1] < len(lines) - 1 else ""
                    joined = out[-1].rstrip() + trail
                    if len(joined.rstrip()) <= width:
                        out[-1] = joined + tail_cr
                    else:
                        wrapped = [lead + trail.lstrip() + tail_cr]
                elif not wrapped:
                    emptied.append(len(out))
                out.extend(wrapped)
                held += [setting] * len(wrapped)
                run = []
            if n <= last:
                out.append(lines[n])
                held.append(bool(prose_on(n)))
            n += 1
        out.extend(lines[last + 1 :])
        held += [bool(prose_on(k)) for k in range(last + 1, len(lines))]
        return "\n".join(self._without_stray_separators(out, held, emptied))

    def _without_stray_separators(
        self, out: list[str], held: list[bool], emptied: list[int]
    ) -> list[str]:
        """`out` without the blank line an emptied run left stranded.

        A blank line is a line holding no prose and nothing but the
        comment's own continuation marker. Where a run went, the blank above
        it goes when another blank or no more prose follows, and the blank
        below it goes when no prose stands above.
        """
        out, held = list(out), list(held)
        marker = self.rest.strip()

        def blank(i: int) -> bool:
            return 0 <= i < len(out) and not held[i] and out[i].strip() == marker

        for site in reversed(emptied):
            if blank(site - 1) and (blank(site) or not any(held[site:])):
                del out[site - 1], held[site - 1]
            elif blank(site) and not any(held[:site]):
                del out[site], held[site]
        return out

    def _set_run(
        self, run, lines, bounds, prose_on, start, end, width
    ) -> tuple[list[str], str, str]:
        """One run of touched lines set again, with its lead and its trail.

        The lines are `[]` where the run keeps no prose.
        """
        text, at, raw = self.text, self.positions, self.raw_text
        b0, b1 = prose_on(run[0])[0], prose_on(run[-1])[-1]
        kept_indices = [
            i
            for i in range(b0, b1 + 1)
            if not text[i].isspace() and not (start <= i < end)
        ]
        lead = lines[run[0]][: at[b0] - bounds[run[0]][0]]
        tail_line = run[-1]
        trail = lines[tail_line][at[b1] + 1 - bounds[tail_line][0] :].removesuffix("\r")
        cr = "\r" if self.newline == "\r\n" else ""
        tail_cr = cr if tail_line < len(lines) - 1 else ""
        if not kept_indices:
            return [], lead, trail + tail_cr
        parts = [text[kept_indices[0]]]
        for prev_i, cur_i in pairwise(kept_indices):
            if cur_i > prev_i + 1:
                deleted = [
                    k
                    for k in range(prev_i + 1, cur_i)
                    if start <= k < end and not text[k].isspace()
                ]
                if not deleted:
                    gap = raw[at[prev_i] + 1 : at[cur_i]]
                    parts.append(" " if constants.LINE_BREAK.search(gap) else gap)
                else:
                    left_gap = raw[at[prev_i] + 1 : at[deleted[0]]]
                    right_gap = raw[at[deleted[-1]] + 1 : at[cur_i]]
                    if left_gap and not constants.LINE_BREAK.search(left_gap):
                        parts.append(left_gap)
                    elif right_gap and not constants.LINE_BREAK.search(right_gap):
                        parts.append(right_gap)
                    elif constants.LINE_BREAK.search(
                        left_gap
                    ) or constants.LINE_BREAK.search(right_gap):
                        parts.append(" ")
            parts.append(text[cur_i])
        kept = "".join(parts)
        if len(run) > 1:
            follow = lines[run[1]][: at[prose_on(run[1])[0]] - bounds[run[1]][0]]
        elif run[0] == 0:
            follow = self.rest
        else:
            follow = lead
        padding = " " * self.anchor_width if run[0] == 0 else ""
        wrapped = textwrap.wrap(
            kept,
            width=max(width - len(trail), len(lead) + 1, len(follow) + 1),
            initial_indent=padding + lead,
            subsequent_indent=follow,
            expand_tabs=False,
            replace_whitespace=False,
            break_long_words=False,
            break_on_hyphens=False,
        ) or [padding + lead + kept]
        if padding:
            wrapped[0] = wrapped[0][len(padding) :]
        wrapped = [*(line + cr for line in wrapped[:-1]), wrapped[-1] + trail + tail_cr]
        return wrapped, lead, trail + tail_cr


@dataclass(frozen=True)
class Comment:
    """The addressed paragraph's comment fragments in their original order."""

    raw_text: str
    fragments: tuple[Fragment, ...]
    #: Reading context for re-reading edited text; omitted from value equality.
    _grammar: "_Grammar | None" = field(
        default=None, kw_only=True, compare=False, repr=False
    )
    _series: Series | None = field(
        default=None, kw_only=True, compare=False, repr=False
    )
    _anchor: str = field(default="", kw_only=True, compare=False, repr=False)
    _newline: str = field(default="\n", kw_only=True, compare=False, repr=False)

    @property
    def text(self) -> str:
        """The fragments' prose joined in paragraph order."""
        return " ".join(part.text for part in self.fragments if part.text)

    def without_once(self, snippet: str) -> str | None:
        """The raw text with the one whole-word prose match of `snippet` removed.

        A match that continues a word at either end does not count. None where
        there is not exactly one, or where the match cannot be taken out of the
        raw text.
        """
        if not snippet:
            return None
        matches = list(re.finditer(r"(?=" + re.escape(snippet) + r")", self.text))
        matches = [
            found
            for found in matches
            if not (
                snippet[0].isalnum()
                and found.start() > 0
                and self.text[found.start() - 1].isalnum()
            )
            and not (
                snippet[-1].isalnum()
                and found.start() + len(snippet) < len(self.text)
                and self.text[found.start() + len(snippet)].isalnum()
            )
        ]
        if len(matches) != 1:
            return None
        start = matches[0].start()
        end = start + len(snippet)
        return self._without_range(start, end)

    def without_raw(self, start: int, end: int) -> str | None:
        """The raw text with the prose in a raw-text range removed, or None.

        Only the lines that held the removed prose are set again; see
        `Fragment.cut`.
        """
        selected = []
        raw_offset = prose_offset = 0
        for part in self.fragments:
            selected.extend(
                prose_offset + at
                for at, position in enumerate(part.positions)
                if start <= raw_offset + position < end
            )
            raw_offset += len(part.raw_text)
            if part.text:
                prose_offset += len(part.text) + 1
        if not selected:
            return self.raw_text
        return self._without_range(selected[0], selected[-1] + 1)

    def _without_range(self, start: int, end: int) -> str | None:
        rendered = []
        offset = 0
        # The space an emptied comment stood on, owed to the next comment on its
        # line.
        carried = ""
        for at, part in enumerate(self.fragments):
            # The comment ends its line: a line break follows it, or nothing.
            ends_line = at == len(self.fragments) - 1 or part.raw_text.endswith(
                ("\n", "\r")
            )
            begun = offset
            remaining = False
            for paragraph in part.paragraphs:
                before = max(0, min(len(paragraph), start - offset))
                after = max(0, min(len(paragraph), end - offset))
                remaining |= bool((paragraph[:before] + paragraph[after:]).strip())
                offset += len(paragraph) + 1
            local = (max(0, start - begun), max(0, min(len(part.text), end - begun)))
            if not remaining:
                text = part.suffix
            elif local[0] < local[1]:
                text = part.cut(*local)
                if text is None:
                    return None
            else:
                text = part.raw_text
            previous = rendered[-1] if rendered else ""
            shares_line = bool(previous) and not previous.endswith(("\n", "\r"))
            if not text and shares_line and ends_line:
                # The comment shared its line with the one before it and ended
                # the line, so the line stays and keeps its end; only the space
                # before the removed comment goes.
                rendered[-1] = rendered[-1].rstrip(" \t")
                text = part.ending
            elif not text and not shares_line and not ends_line:
                # The comment shared its line with the one after it, which takes
                # the indent or the space after code the removed one stood on.
                leading = part.raw_text[
                    : len(part.raw_text) - len(part.raw_text.lstrip(" \t"))
                ]
                carried = carried or leading
            elif text and carried:
                text = carried + text
                carried = ""
            if ends_line:
                carried = ""
            # An emptied comment leaves at most its suffix or its line ending, so
            # `rendered[-1]` is always the last text kept, and it ends in a line
            # break unless its line is open.
            if text:
                rendered.append(text)
        found = re.search(r"[\r\n]+$", self.raw_text)
        ending = found.group(0) if found else ""
        result = "".join(rendered).rstrip("\r\n") + (ending if rendered else "")
        if not self._reread_matches(result, start, end):
            return None
        return result

    def _reread_matches(self, result: str, start: int, end: int) -> bool:
        """Whether re-reading `result` keeps the expected prose and comment openers."""
        expected = re.sub(r"\s+", " ", self.text[:start] + self.text[end:]).strip()
        if not expected or self._grammar is None:
            return True
        grammar = self._grammar
        if grammar.scanner is not None:
            orig_spans = grammar.scanner(self.raw_text, self._series, self._newline)
            new_spans = grammar.scanner(result, self._series, self._newline)
            if (
                orig_spans is not None
                and not isinstance(orig_spans, Comment)
                and orig_spans
            ):
                if new_spans is None or isinstance(new_spans, Comment) or not new_spans:
                    return False
                allowed = {(span.opener, span.closer) for span in orig_spans}
                if any((span.opener, span.closer) not in allowed for span in new_spans):
                    return False
                if _all_nonspace_inside(
                    self.raw_text, orig_spans
                ) and not _all_nonspace_inside(result, new_spans):
                    return False
            elif orig_spans is not None and new_spans is None:
                return False
            if isinstance(new_spans, Comment):
                reread = new_spans
            else:
                reread = _scanned_form(
                    grammar,
                    self._series,
                    result,
                    self._anchor,
                    new_spans,
                    newline=self._newline,
                )
        else:
            reread = Comment(
                result,
                (
                    _comment_fragment(
                        grammar,
                        self._series,
                        result,
                        self._anchor,
                        newline=self._newline,
                    ),
                ),
            )
        return re.sub(r"\s+", " ", reread.text).strip() == expected


@dataclass(frozen=True)
class Docstring(Comment):
    """One docstring's prose mapped to payload spans inside its literals."""

    spans: tuple[tuple[tuple[int, int], ...], ...]
    suffix: str
    #: The grammar an edit is re-read with; not part of the docstring's value.
    definition: LanguageDefinition = field(compare=False, repr=False)
    #: The decided line ending used when rebuilding a trailing suffix.
    newline: str = field(default="\n", compare=False, repr=False)
    #: Callback to re-read an edited expression in its language reader.
    _reread: Callable[[str, LanguageDefinition, str], "Docstring | None"] | None = (
        field(default=None, kw_only=True, compare=False, repr=False)
    )

    def _without_range(self, start: int, end: int) -> str | None:
        remaining = self.text[:start] + self.text[end:]
        if not remaining.strip():
            return self.suffix
        if self._reread is None:
            return None
        deleted = {
            at
            for spans in self.spans[start:end]
            for left, right in spans
            for at in range(left, right)
        }
        changed = "".join(c for at, c in enumerate(self.raw_text) if at not in deleted)
        reread = self._reread(changed, self.definition, self.newline)
        if reread is None or reread.text != re.sub(r"\s+", " ", remaining).strip():
            return None
        return changed

    def without_raw(self, start: int, end: int) -> str | None:
        """Remove prose in a raw range.

        Preserve literal boundaries while prose remains. Remove an emptied
        expression, or return None if the edit cannot be set.
        """
        selected = [
            at
            for at, spans in enumerate(self.spans)
            if any(left < end and start < right for left, right in spans)
        ]
        if not selected:
            return self.raw_text
        return self._without_range(selected[0], selected[-1] + 1)


def _all_nonspace_inside(text: str, spans: tuple[CommentSpan, ...]) -> bool:
    """Whether every non-whitespace character of `text` lies inside `spans`."""
    covered = [False] * len(text)
    for span in spans:
        for index in range(max(0, span.start), min(len(text), span.end)):
            covered[index] = True
    return all(char.isspace() or covered[i] for i, char in enumerate(text))


def _physical_lines(text: str) -> list[str]:
    """`text` split with line endings kept, on `constants.LINE_BREAK` only."""
    lines: list[str] = []
    start = 0
    for match in constants.LINE_BREAK.finditer(text):
        lines.append(text[start : match.end()])
        start = match.end()
    if start < len(text):
        lines.append(text[start:])
    return lines


def _join(lines: list[str]) -> str:
    """Prose lines, their markers already cut, as ONE normalised string.

    Prose wraps, so a claim-bearing phrase in a real file often straddles a
    line break. Matching line-by-line reports the fragment instead of the claim.
    """
    return re.sub(r"\s+", " ", " ".join(ln.strip() for ln in lines)).strip()


class _Grammar(NamedTuple):
    """What a path's language says about its comments, resolved once per suffix."""

    #: The installed definition, or None for a path no language covers.
    definition: LanguageDefinition | None
    #: The marker that opens a line comment, or "" where the definition has none.
    marker: str
    #: The reader's paragraph scanner, or None where the reader offers none.
    scanner: "ParagraphScanner | None"


@cache
def _grammar_for(suffix: str) -> _Grammar:
    """The comment grammar of the installed language a suffix selects.

    Selection is by suffix alone, and the installed registry does not change
    while the process runs, so each suffix is resolved once.
    """
    from comment_review.reading.readers import reader_for

    path = Path(f"m{suffix}")
    selected = reader_for(path)
    if selected is None or isinstance(selected, ReadFailure):
        return _Grammar(None, "", None)
    definition, binding = selected
    scanner = (
        binding.scan_paragraph(definition)
        if binding.scan_paragraph is not None
        else None
    )
    return _Grammar(definition, line_comment_marker(path), scanner)


def comment_at(
    address: str, raw_text: str, *, anchor: str = "", newline: str = "\n"
) -> Comment:
    """The assigned form and prose carried by this address's raw text."""
    named = cue_of(address)
    return comment_form(
        Path(named.path), Series.of(named.cue), raw_text, anchor, newline=newline
    )


def comment_form(
    path: Path,
    series: Series | None,
    raw_text: str,
    anchor: str = "",
    *,
    newline: str = "\n",
) -> Comment:
    """The assigned paragraph's prose and the form its raw text carries.

    A byte-order mark opening the raw text is the file's encoding, and the form
    is read without it. `newline` is the caller's decided line ending; nothing
    here infers one from `raw_text`.
    """
    raw_text = constants.without_mark(raw_text)
    grammar = _grammar_for(path.suffix.lower())
    if grammar.scanner is not None:
        scanned = grammar.scanner(raw_text, series, newline)
        if isinstance(scanned, Comment):
            return scanned
        return _scanned_form(
            grammar, series, raw_text, anchor, scanned, newline=newline
        )
    return Comment(
        raw_text,
        (_comment_fragment(grammar, series, raw_text, anchor, newline=newline),),
        _grammar=grammar,
        _series=series,
        _anchor=anchor,
        _newline=newline,
    )


def _shift_span(span: CommentSpan, delta: int) -> CommentSpan:
    """Return `span` shifted by `delta`, keeping all metadata."""
    return CommentSpan(
        span.start + delta,
        span.end + delta,
        span.opener,
        span.closer,
        margin=span.margin,
        suffix_separator=span.suffix_separator,
        literal_indent_suffix=span.literal_indent_suffix,
        can_splice=span.can_splice,
    )


@cache
def _margin_prefix_re(margin: str) -> re.Pattern[str]:
    return re.compile(r"^(\s*" + re.escape(margin) + r"(?:[ \t]+|$)|\s*)")


@cache
def _margin_strip_re(margin: str) -> re.Pattern[str]:
    return re.compile(r"^\s*" + re.escape(margin) + r"(?:[ \t]|$)")


@cache
def _marker_rest_re(marker: str) -> re.Pattern[str]:
    return re.compile(r"^\s*" + re.escape(marker) + r"[ \t]*")


def _scanned_form(
    grammar: _Grammar,
    series: Series | None,
    raw_text: str,
    anchor: str,
    found: tuple[CommentSpan, ...] | None,
    *,
    newline: str = "\n",
) -> Comment:
    """The paragraph cut into fragments at the comments its reader scanned.

    A delimited comment, and a line comment of another form than the one
    before it, starts a fragment: at its line's start when it opens the line,
    or where it opens when something precedes it there. Line comments of one
    form run on as one fragment. Text before the first comment, such as a
    shebang the matter holds, is a fragment of its own with no markers. When
    the scanner returns None, the text is marked unparsed and non-spliceable.
    """
    if not found:
        return Comment(
            raw_text,
            (
                _comment_fragment(
                    grammar,
                    series,
                    raw_text,
                    anchor,
                    newline=newline,
                    unparsed=(found is None),
                ),
            ),
            _grammar=grammar,
            _series=series,
            _anchor=anchor,
            _newline=newline,
        )
    leading: list[Fragment] = []
    line_start = raw_text.rfind("\n", 0, found[0].start) + 1
    if raw_text[: found[0].start].strip() or line_start > 0:
        opens_line = not raw_text[line_start : found[0].start].strip()
        cut = line_start if opens_line else found[0].start
        leading.append(
            _comment_fragment(grammar, series, raw_text[:cut], anchor, newline=newline)
        )
        raw_text, whole = raw_text[cut:], raw_text
        found = tuple(_shift_span(c, -cut) for c in found)
        anchor = ""
    else:
        whole = raw_text
    cuts = [0]
    opening: list[CommentSpan] = []
    for comment in found:
        if opening:
            previous = opening[-1]
            if not comment.closer and not previous.closer:
                if comment.opener == previous.opener:
                    continue
            line_start = raw_text.rfind("\n", 0, comment.start) + 1
            opens_line = not raw_text[line_start : comment.start].strip()
            cuts.append(line_start if opens_line else comment.start)
        opening.append(comment)
    cuts.append(len(raw_text))
    parts = []
    for n, comment in enumerate(opening):
        start = cuts[n]
        close_at = comment.end - len(comment.closer) - start if comment.closer else -1
        shifted = CommentSpan(
            comment.start - start,
            close_at,
            comment.opener,
            comment.closer,
            margin=comment.margin,
            suffix_separator=comment.suffix_separator,
            literal_indent_suffix=comment.literal_indent_suffix,
            can_splice=comment.can_splice,
        )
        parts.append(
            _comment_fragment(
                grammar,
                series,
                raw_text[start : cuts[n + 1]],
                anchor if n == 0 else "",
                span=shifted,
                newline=newline,
            )
        )
    return Comment(
        whole,
        (*leading, *parts),
        _grammar=grammar,
        _series=series,
        _anchor=anchor,
        _newline=newline,
    )


def _is_shebang_line(index: int, line: str) -> bool:
    """Whether `line` is a line-0 `#!` shebang directive."""
    return index == 0 and line.lstrip(" \t").startswith("#!")


def _uniform_colon_marker(marker: str, lines: list[str]) -> str:
    """Promote `#` to `#:` when every non-blank non-shebang line uses `#:`."""
    if marker != "#":
        return marker
    extended = f"{marker}:"
    candidates = [
        line.lstrip()
        for index, line in enumerate(lines)
        if line.strip() and not _is_shebang_line(index, line)
    ]
    if candidates and all(line.startswith(extended) for line in candidates):
        return extended
    return marker


def _comment_fragment(
    grammar: _Grammar,
    series: Series | None,
    raw_text: str,
    anchor: str,
    span: CommentSpan | None = None,
    *,
    newline: str = "\n",
    unparsed: bool = False,
) -> Fragment:
    """One comment's prose, markers, delimiter metadata, and body lines.

    `span` carries the reader-scanned opener, closer, closer offset (stored in
    `span.end`, or -1 for a line comment), interior margin character, and
    suffix rules. When `span` is omitted, the language's line-comment marker
    applies unless `unparsed` is True.
    """
    physical = _physical_lines(raw_text)
    while physical and not physical[-1].strip():
        physical.pop()
    content = "".join(physical).rstrip("\r\n")
    ending = raw_text[len(content) :]
    lines = constants.text_lines(content)
    if not lines:
        return Fragment(
            raw_text,
            "",
            (),
            "",
            ending=ending,
            newline=newline,
            delimiter=Delimiter(kind="unparsed" if unparsed else "plain"),
            can_splice=not unparsed,
        )
    if unparsed:
        body_lines = tuple(
            body_line(line, is_shebang=_is_shebang_line(index, line))
            for index, line in enumerate(lines)
        )
        sections = re.split(r"\n\s*\n", "\n".join(lines))
        paragraphs = tuple(
            _join(section.split("\n")) for section in sections if section.strip()
        )
        return Fragment(
            raw_text,
            " ".join(paragraphs),
            paragraphs,
            "",
            ending=ending,
            anchor_width=len(anchor) if series is Series.ON else 0,
            suffix="",
            newline=newline,
            delimiter=Delimiter(kind="unparsed"),
            body_lines=body_lines,
            can_splice=False,
        )
    starts = []
    offset = 0
    for line in _physical_lines(content):
        starts.append(offset)
        offset += len(line)
    indent = lines[0][: len(lines[0]) - len(lines[0].lstrip())]
    base_indent = indent_width(indent)
    body = list(lines)
    rest = indent
    last = ""
    opener_alone = False
    suffix = ""
    opener_raw = ""
    closer_raw = ""
    allow_first_hanging = False
    body_lines: list[BodyLine] = []
    if span is not None and span.closer:
        op, close = span.opener, span.closer
        margin = span.margin
        line0_lead = indent + op
        # Advance starts[0] before computing closing so single-line spans strip closer.
        body[0] = body[0][len(line0_lead) :]
        starts[0] += len(line0_lead)
        close_line = next(
            (i for i in range(len(starts) - 1, -1, -1) if span.end >= starts[i]),
            -1,
        )
        trailing_lines: list[str] = []
        if close_line >= 0:
            closing = span.end - starts[close_line]
            if 0 <= closing <= len(body[close_line]):
                last = body[close_line][closing:]
                body[close_line] = body[close_line][:closing]
                closer_raw = close
                trailing_lines = body[close_line + 1 :]
                body = body[: close_line + 1]
                starts = starts[: close_line + 1]
                after = last[len(close) :]
                if after.strip():
                    suffix_indent = (
                        indent
                        if span.literal_indent_suffix
                        else lines[close_line][
                            : len(lines[close_line]) - len(lines[close_line].lstrip())
                        ]
                    )
                    if span.suffix_separator:
                        after = after.lstrip(" \t")
                        if after.startswith(span.suffix_separator):
                            after = after[len(span.suffix_separator) :].lstrip(" \t")
                    suffix = newline if close_line > 0 else ""
                    suffix += suffix_indent + after
                if trailing_lines:
                    suffix += newline + newline.join(trailing_lines)
                if suffix:
                    suffix += ending
        line0_prefix = line0_lead
        if margin and body[0].strip() and body[0].startswith((" ", "\t")):
            line0_prefix += body[0][0]
            body[0] = body[0][1:]
            starts[0] += 1
        if not body[0].strip():
            opener_alone = True
            opener_raw = lines[0]
            body.pop(0)
            starts.pop(0)
        else:
            opener_raw = line0_lead
        if body and not body[-1].strip() and last:
            body.pop()
            starts.pop()
        rest = indent
        if body:
            sample = body[0] if opener_alone else next(iter(body[1:]), "")
            found = (
                _margin_prefix_re(margin).match(sample)
                if margin
                else re.match(r"^\s*", sample)
            )
            if found is not None:
                rest = found.group(0) or indent
        margin_re = _margin_strip_re(margin) if margin else None
        for n, line in enumerate(body):
            if n == 0 and not opener_alone:
                body_lines.append(body_line(line, raw_prefix=line0_prefix))
                continue
            if margin_re is not None:
                found = margin_re.match(line)
                if found is not None:
                    stripped_part = line[found.end() :]
                    body_lines.append(
                        body_line(stripped_part, raw_prefix=line[: found.end()])
                    )
                    body[n] = stripped_part
                    starts[n] += found.end()
                    continue
            rp, raw_part, rel = split_base_indent(line, base_indent)
            body_lines.append(BodyLine(indent=rel, raw=raw_part, raw_prefix=rp))
        allow_first_hanging = not opener_alone
        delim_kind = "literal" if span.literal_indent_suffix else "delimited"
        quotes = (op,) if delim_kind == "literal" else ()
        delimiter = Delimiter(
            kind=delim_kind,
            opener=op,
            closer=close,
            parenthesised=False,
            quotes=quotes,
        )
    else:
        raw_marker = span.opener if span is not None else grammar.marker
        marker = _uniform_colon_marker(raw_marker, lines)
        first_content = (
            next(
                (
                    (index, line)
                    for index, line in enumerate(lines)
                    if not _is_shebang_line(index, line)
                    and line.lstrip().startswith(marker)
                ),
                None,
            )
            if marker
            else None
        )
        if first_content is not None:
            first_index, first_line = first_content
            first_indent = first_line[: len(first_line) - len(first_line.lstrip())]
            lead = first_indent + marker
            following = first_line[len(lead) :]
            rest = lead + following[: len(following) - len(following.lstrip())]
            rest_re = _marker_rest_re(marker)
            for line in lines[first_index + 1 :]:
                found = rest_re.match(line)
                if found is not None and line[found.end() :].strip():
                    rest = found.group(0)
                    break
            body = []
            for n, line in enumerate(lines):
                if _is_shebang_line(n, line):
                    body.append(line)
                    body_lines.append(
                        BodyLine(indent=0, raw=line, is_shebang=True, raw_prefix="")
                    )
                    continue
                stripped = line.lstrip()
                if stripped.startswith(marker):
                    ws_count = len(line) - len(stripped)
                    after_marker = stripped[len(marker) :]
                    opt_ws = 1 if after_marker.startswith((" ", "\t")) else 0
                    raw_part = after_marker[opt_ws:]
                    body.append(after_marker)
                    starts[n] += ws_count + len(marker)
                    body_lines.append(
                        body_line(
                            raw_part,
                            raw_prefix=line[: ws_count + len(marker) + opt_ws],
                        )
                    )
                else:
                    body.append(line)
                    body_lines.append(body_line(line))
            delimiter = Delimiter(kind="line", opener=marker, closer="")
        else:
            for n, line in enumerate(lines):
                body_lines.append(body_line(line, is_shebang=_is_shebang_line(n, line)))
            delimiter = Delimiter(kind="plain")
    sections = re.split(r"\n\s*\n", "\n".join(body))
    paragraphs = tuple(
        _join(section.split("\n")) for section in sections if section.strip()
    )
    positions = []
    whitespace = None
    for line, at in zip(body, starts, strict=True):
        for n, char in enumerate(line):
            if char.isspace():
                if positions and whitespace is None:
                    whitespace = at + n
            else:
                if whitespace is not None:
                    positions.append(whitespace)
                    whitespace = None
                positions.append(at + n)
        if positions and whitespace is None:
            whitespace = at + len(line)
    return Fragment(
        raw_text,
        " ".join(paragraphs),
        paragraphs,
        rest,
        ending,
        len(anchor) if series is Series.ON else 0,
        tuple(positions),
        suffix,
        newline,
        delimiter=delimiter,
        body_lines=tuple(body_lines),
        allow_first_hanging=allow_first_hanging,
        opener_raw=opener_raw,
        closer_raw=closer_raw,
        can_splice=(span.can_splice if span is not None else True),
    )
