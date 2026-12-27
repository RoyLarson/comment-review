"""Scan Python paragraph comments and string-literal docstrings."""

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from comment_review import constants
from comment_review.reading.comment import (
    Docstring,
    Fragment,
    split_base_indent,
)
from comment_review.reading.definitions import LanguageDefinition
from comment_review.reading.diagnostics import ReadFailure
from comment_review.reading.python.documentation import decode_escape
from comment_review.reading.python.records import PythonScan, PythonToken
from comment_review.reading.python.scanner import paragraph_scanner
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

_NON_CODE_TOKENS = frozenset({"comment", "newline"})


@dataclass(frozen=True)
class _Rules:
    """Unpacked Python literal, documentation, and layout rules."""

    decoding: Mapping[str, object]
    raw_prefixes: frozenset[str]
    allowed_prefixes: frozenset[str]
    short_quotes: tuple[str, ...]
    triple_quotes: tuple[str, ...]
    escape: str
    case_insensitive_prefixes: bool
    paren_closer: str
    statement_separator: str

    @classmethod
    def from_definition(cls, definition: LanguageDefinition) -> "_Rules":
        literals = cast(Mapping[str, object], definition.rules["literals"])
        documentation = cast(Mapping[str, object], definition.rules["documentation"])
        layout = cast(Mapping[str, object], definition.rules["layout"])
        prefixes = cast(Mapping[str, tuple[str, ...]], literals["prefixes"])
        groups = cast(tuple[str, ...], documentation["literal_groups"])
        return cls(
            decoding=cast(Mapping[str, object], literals["decoding"]),
            raw_prefixes=frozenset(prefixes["raw"]),
            allowed_prefixes=frozenset(
                prefix for group in groups for prefix in prefixes[group]
            ),
            short_quotes=cast(tuple[str, ...], literals["short_quotes"]),
            triple_quotes=cast(tuple[str, ...], literals["triple_quotes"]),
            escape=cast(str, literals["escape_marker"]),
            case_insensitive_prefixes=cast(bool, literals["case_insensitive_prefixes"]),
            paren_closer=dict(
                cast(tuple[tuple[str, str], ...], layout["implicit_pairs"])
            )["("],
            statement_separator=cast(str, layout["statement_separator"]),
        )


def _leading_offset(raw_text: str) -> tuple[int, str]:
    """Return `(source_offset, horizontal_indent)` past leading blank lines."""
    scan_start = 0
    while scan_start < len(raw_text):
        line_end = raw_text.find("\n", scan_start)
        if line_end < 0:
            break
        if raw_text[scan_start:line_end].strip(" \t\r"):
            break
        scan_start = line_end + 1
    line_tail = raw_text[scan_start:]
    ws_len = len(line_tail) - len(line_tail.lstrip(" \t"))
    return scan_start + ws_len, line_tail[:ws_len]


def _string_parts(
    source: str, token: PythonToken, rules: _Rules
) -> tuple[str, str, bool, int, int]:
    """Return `(opener, quote, is_raw, body_start, body_end)` for a string token."""
    quote_start = next(
        at
        for at in range(token.span.start, token.span.end)
        if source[at] in rules.short_quotes
    )
    prefix = source[token.span.start : quote_start]
    if rules.case_insensitive_prefixes:
        prefix = prefix.lower()
    quote = next(
        (one for one in rules.triple_quotes if source.startswith(one, quote_start)),
        source[quote_start],
    )
    opener = source[token.span.start : quote_start + len(quote)]
    body_start = quote_start + len(quote)
    body_end = token.span.end - len(quote)
    return opener, quote, prefix in rules.raw_prefixes, body_start, body_end


def scan_python_paragraph(definition: LanguageDefinition) -> "ParagraphScanner":
    """Build a paragraph scanner for Python comments and docstrings."""
    scanner = paragraph_scanner(definition)
    rules = _Rules.from_definition(definition) if scanner is not None else None

    def reread(
        raw: str, _definition: LanguageDefinition, newline: str
    ) -> Docstring | None:
        del _definition
        if scanner is None or rules is None:
            return None
        return _reread_with(raw, scanner, rules, definition, reread, newline=newline)

    def scan_paragraph(
        raw_text: str, series: Series | None, newline: str = "\n"
    ) -> Docstring | tuple[CommentSpan, ...] | None:
        if scanner is None or rules is None:
            return None
        source_offset, indent = _leading_offset(raw_text)
        source = raw_text[source_offset:]
        scan = scanner(source)
        if isinstance(scan, ReadFailure):
            return None
        if series is not Series.DECLARED:
            if all(token.kind in _NON_CODE_TOKENS for token in scan.tokens):
                return ()
            return None
        expression = _expression(source, scan.tokens, rules)
        if expression is None:
            if all(token.kind in _NON_CODE_TOKENS for token in scan.tokens):
                return ()
            return None
        strings, last = expression
        if len(strings) < 2 and not source.startswith("("):
            token = strings[0]
            op, close, is_raw, body_start, body_end = _string_parts(
                source, token, rules
            )
            can_splice = is_raw or (rules.escape not in source[body_start:body_end])
            return (
                CommentSpan(
                    start=source_offset + token.span.start,
                    end=source_offset + token.span.end,
                    opener=op,
                    closer=close,
                    suffix_separator=";",
                    literal_indent_suffix=True,
                    can_splice=can_splice,
                ),
            )
        return _build_docstring(
            raw_text,
            source_offset,
            indent,
            source,
            strings,
            last,
            rules,
            definition,
            reread,
            newline=newline,
        )

    return scan_paragraph


def _reread_with(
    raw: str,
    scanner: Callable[[str], PythonScan | ReadFailure],
    rules: _Rules,
    definition: LanguageDefinition,
    reread: Callable[[str, LanguageDefinition, str], Docstring | None],
    *,
    newline: str = "\n",
) -> Docstring | None:
    """Re-read an edited concatenated or parenthesised docstring expression."""
    source_offset, indent = _leading_offset(raw)
    source = raw[source_offset:]
    scan = scanner(source)
    if isinstance(scan, ReadFailure):
        return None
    expression = _expression(source, scan.tokens, rules)
    if expression is None:
        return None
    strings, last = expression
    if len(strings) < 2 and not source.startswith("("):
        return None
    return _build_docstring(
        raw,
        source_offset,
        indent,
        source,
        strings,
        last,
        rules,
        definition,
        reread,
        newline=newline,
    )


def _decoded_body_lines(decoded: str, base_indent: int) -> tuple[BodyLine, ...]:
    """Build uncollapsed `BodyLine` records from a decoded docstring body."""
    lines = constants.text_lines(decoded)
    out: list[BodyLine] = []
    for index, line in enumerate(lines):
        if index == 0:
            out.append(body_line(line))
        else:
            raw_prefix, body, rel = split_base_indent(line, base_indent)
            out.append(BodyLine(indent=rel, raw=body, raw_prefix=raw_prefix))
    return tuple(out)


def _build_docstring(
    raw: str,
    source_offset: int,
    indent: str,
    source: str,
    strings: list[PythonToken],
    last: int,
    rules: _Rules,
    definition: LanguageDefinition,
    reread: Callable[[str, LanguageDefinition, str], Docstring | None],
    *,
    newline: str = "\n",
) -> Docstring | None:
    """Decode a concatenated or parenthesised Python docstring expression."""
    decoded = ""
    spans: list[tuple[int, int]] = []
    openers: list[str] = []
    first_close = ""
    used_escape = False
    for index, token in enumerate(strings):
        opener, quote, raw_literal, at, end = _string_parts(source, token, rules)
        openers.append(opener)
        if index == 0:
            first_close = quote
        while at < end:
            if source[at] in "\r\n":
                following = at + (2 if source.startswith("\r\n", at, end) else 1)
                chars = "\n"
            elif not raw_literal and source.startswith(rules.escape, at):
                result = decode_escape(source, at, end, rules.escape, rules.decoding)
                if isinstance(result, ReadFailure):
                    return None
                chars, following = result
                used_escape = True
            else:
                following = at + 1
                chars = source[at]
            decoded += chars
            spans.extend([(source_offset + at, source_offset + following)] * len(chars))
            at = following
    prose = ""
    payloads = []
    for match in re.finditer(r"\s+|\S", decoded):
        if match.group().isspace():
            if not prose or match.end() == len(decoded):
                continue
            prose += " "
        else:
            prose += match.group()
        payloads.append(tuple(spans[match.start() : match.end()]))
    tail = source[last:].rstrip("\r\n")
    ending = re.search(r"[\r\n]*$", raw)
    suffix = ""
    if tail.strip():
        tail = tail.lstrip(" \t")
        if tail.startswith(";"):
            tail = tail[1:].lstrip(" \t")
        suffix = newline if re.search(r"[\r\n]", source[:last]) else ""
        suffix += indent + tail + (ending.group() if ending else "")
    first_start = strings[0].span.start
    first_line_start = source.rfind("\n", 0, first_start) + 1
    if first_line_start == 0:
        base_indent = indent_width(indent)
    else:
        base_indent = indent_width(source[first_line_start:first_start])
    delimiter = Delimiter(
        kind="literal",
        opener=openers[0],
        closer=first_close,
        parenthesised=source.startswith("("),
        quotes=tuple(dict.fromkeys(openers)),
    )
    body_lines = _decoded_body_lines(decoded, base_indent)
    fragment = Fragment(
        raw,
        prose,
        (prose,),
        "",
        suffix=suffix,
        newline=newline,
        delimiter=delimiter,
        body_lines=body_lines,
        allow_first_hanging=True,
        opener_raw=indent + openers[0],
        closer_raw=first_close,
        can_splice=(len(strings) == 1 and not used_escape),
    )
    return Docstring(
        raw,
        (fragment,),
        tuple(payloads),
        suffix,
        definition,
        newline,
        _reread=reread,
    )


def _expression(
    source: str, tokens: tuple[PythonToken, ...], rules: _Rules
) -> tuple[list[PythonToken], int] | None:
    """The first statement's string literals and where the expression ends.

    None where the statement holds anything but documentation literals and
    the parentheses around them, or where non-comment code appears after the
    expression on a subsequent line without a same-line statement separator.
    """
    strings: list[PythonToken] = []
    depth = 0
    joined = closed = False
    end = 0
    follower: PythonToken | None = None
    follower_index = len(tokens)
    for index, token in enumerate(tokens):
        spelling = source[token.span.start : token.span.end]
        if closed:
            follower = token
            follower_index = index
            break
        if token.kind == "boundary" and spelling == "(" and not strings:
            depth += 1
            end = token.span.end
        elif token.kind == "string":
            quote = next(
                at for at, char in enumerate(spelling) if char in rules.short_quotes
            )
            prefix = spelling[:quote]
            if rules.case_insensitive_prefixes:
                prefix = prefix.lower()
            if prefix not in rules.allowed_prefixes:
                return None
            strings.append(token)
            end = token.span.end
        elif token.kind == "continuation":
            joined = True
        elif token.kind == "newline" and (depth or joined):
            joined = False
        elif token.kind == "comment" and depth:
            pass
        elif (
            token.kind == "boundary"
            and spelling == rules.paren_closer
            and depth
            and strings
        ):
            depth -= 1
            end = token.span.end
            closed = not depth
        else:
            follower = token
            follower_index = index
            break
    if depth or not strings:
        return None
    if follower is not None:
        if source[follower.span.start : follower.span.end] == rules.statement_separator:
            return strings, end
        if follower.kind not in _NON_CODE_TOKENS:
            return None
        if any(token.kind not in _NON_CODE_TOKENS for token in tokens[follower_index:]):
            return None
    return strings, end
