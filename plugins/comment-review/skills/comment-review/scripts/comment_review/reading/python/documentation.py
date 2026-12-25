"""Identify documentation expressions and decode their complete prose."""

from bisect import bisect_left
from collections.abc import Iterator, Mapping
from typing import cast
from unicodedata import lookup

from comment_review.reading.definitions import LanguageDefinition
from comment_review.reading.diagnostics import ReadDiagnostic, ReadFailure, ReadStage
from comment_review.reading.python.definition import validate_python
from comment_review.reading.python.records import (
    DocumentationExpression,
    LogicalLine,
    PythonPlacement,
    PythonScan,
    PythonToken,
)
from comment_review.reading.python.structure import outer_boundaries
from comment_review.reading.source import SourceSpan

_CONTROLS = dict(zip("abfnrtv", "\a\b\f\n\r\t\v", strict=True))
_WIDTH_KEYS = {
    "x": "hex_digits",
    "u": "unicode_short_digits",
    "U": "unicode_long_digits",
}


def documentation_in(
    scan: PythonScan, structure: PythonPlacement, definition: LanguageDefinition
) -> tuple[DocumentationExpression, ...] | ReadFailure:
    """Retain the first complete plain-string statement in each documentation body.

    Declaration indices and first positions come from preserved source placement.
    Component spans identify only literals; the statement also owns its closing
    tail: a trailing comment and, when the statement ends its logical line, the
    rest of the physical line -- blanks and a continuation marker.
    """
    failure = validate_python(definition)
    if failure is not None:
        return failure
    documentation = cast(Mapping[str, object], definition.rules["documentation"])
    literals = cast(Mapping[str, object], definition.rules["literals"])
    layout = cast(Mapping[str, object], definition.rules["layout"])
    owners = cast(tuple[str, ...], documentation["owners"])
    groups = cast(tuple[str, ...], documentation["literal_groups"])
    prefixes = cast(Mapping[str, tuple[str, ...]], literals["prefixes"])
    allowed = frozenset(prefix for group in groups for prefix in prefixes[group])
    quotes = cast(tuple[str, ...], literals["short_quotes"])
    pairs = dict(cast(tuple[tuple[str, str], ...], layout["implicit_pairs"]))
    separator = cast(str, layout["statement_separator"])
    case_insensitive = cast(bool, literals["case_insensitive_prefixes"])
    expressions: list[DocumentationExpression] = []
    # The scan's tokens are ordered, so the first at or after an offset is a
    # bisection over their starts.
    starts = [token.span.start for token in scan.tokens]
    for declaration, line, insertion in _bodies(scan, structure, owners):
        indices = tuple(
            index for index in line.tokens if scan.tokens[index].span.start >= insertion
        )
        stop = next(
            (
                index
                for index in outer_boundaries(scan, indices)
                if scan.text[
                    scan.tokens[index].span.start : scan.tokens[index].span.end
                ]
                == separator
            ),
            None,
        )
        if stop is not None:
            indices = tuple(index for index in indices if index <= stop)
        tokens = tuple(scan.tokens[index] for index in indices)
        components = _components(
            scan.text, tokens, allowed, quotes, pairs["("], separator, case_insensitive
        )
        if not components:
            continue
        end = tokens[-1].span.end
        trailing = next(
            (
                token
                for token in _tokens_from(scan, starts, end)
                if token.kind == "comment"
            ),
            None,
        )
        if trailing is not None and not scan.text[end : trailing.span.start].strip(
            " \t\f"
        ):
            end = trailing.span.end
        if stop is None or stop == line.tokens[-1]:
            end = _line_end(scan, starts, end)
        expressions.append(
            DocumentationExpression(
                SourceSpan(tokens[0].span.start, end), components, declaration
            )
        )
    return tuple(sorted(expressions, key=lambda expression: expression.statement.start))


def _line_end(scan: PythonScan, starts: list[int], end: int) -> int:
    """Where the physical line holding `end` ends, past blanks and continuation.

    Called only when the documentation ends its logical line, so the rest of
    the physical line is blanks and at most a continuation marker. `starts` is
    each token's start, in the scan's order.
    """
    newline = next(
        (
            token
            for token in _tokens_from(scan, starts, end)
            if token.kind != "continuation"
        ),
        None,
    )
    return len(scan.text) if newline is None else newline.span.start


def _tokens_from(
    scan: PythonScan, starts: list[int], offset: int
) -> Iterator[PythonToken]:
    """The scan's tokens in order, from the first that starts at or after `offset`."""
    for index in range(bisect_left(starts, offset), len(scan.tokens)):
        yield scan.tokens[index]


def _bodies(
    scan: PythonScan, structure: PythonPlacement, owners: tuple[str, ...]
) -> Iterator[tuple[int | None, LogicalLine, int]]:
    """Each owner whose body may open with documentation, and where it opens.

    Yields the declaration index, None for the module; the logical line the
    body's first statement is on; and that statement's first offset. The
    module's body is an unindented first line.
    """
    if "module" in owners and structure.lines and not structure.lines[0].indent:
        first = structure.lines[0]
        yield None, first, scan.tokens[first.tokens[0]].span.start
    for declaration, (header, insertion) in enumerate(
        zip(structure.declarations, structure.insertions, strict=True)
    ):
        if header.kind not in owners:
            continue
        header_line = next(
            line
            for line in structure.lines
            if line.span.start <= header.anchor < line.span.end
        )
        line = next(
            (
                line
                for line in structure.lines
                if any(
                    scan.tokens[index].span.start == insertion for index in line.tokens
                )
            ),
            None,
        )
        if line is None or (
            line is not header_line and line.indent <= header_line.indent
        ):
            continue
        yield declaration, line, insertion


def _components(
    text: str,
    tokens: tuple[PythonToken, ...],
    prefixes: frozenset[str],
    quotes: tuple[str, ...],
    closer: str,
    separator: str,
    case_insensitive: bool,
) -> tuple[SourceSpan, ...]:
    """Accept adjacent plain literals enclosed only by whole-expression parentheses."""
    spellings = [text[token.span.start : token.span.end] for token in tokens]
    start, end = 0, len(tokens)
    if end and tokens[end - 1].kind == "boundary" and spellings[end - 1] == separator:
        end -= 1
    while (
        end - start >= 2
        and tokens[start].kind == tokens[end - 1].kind == "boundary"
        and spellings[start] == "("
        and spellings[end - 1] == closer
    ):
        start += 1
        end -= 1
    components: list[SourceSpan] = []
    for token, spelling in zip(tokens[start:end], spellings[start:end], strict=True):
        if token.kind != "string":
            return ()
        quote = next((i for i, char in enumerate(spelling) if char in quotes), None)
        if quote is None:
            return ()
        prefix = spelling[:quote]
        if case_insensitive:
            prefix = prefix.lower()
        if prefix not in prefixes:
            return ()
        components.append(token.span)
    return tuple(components)


def decode_documentation(
    scan: PythonScan,
    expression: DocumentationExpression,
    definition: LanguageDefinition,
) -> DocumentationExpression | ReadFailure:
    """Admit the expression once every escape in its literals decodes.

    A raw literal preserves its escapes, so only the others are decoded; an
    escape the definition refuses is the `ReadFailure`.
    """
    failure = validate_python(definition)
    if failure is not None:
        return failure
    return _decode_validated(scan, expression, definition)


def _decode_validated(
    scan: PythonScan,
    expression: DocumentationExpression,
    definition: LanguageDefinition,
) -> DocumentationExpression | ReadFailure:
    """Decode `expression` assuming `definition` has already been validated."""
    literals = cast(Mapping[str, object], definition.rules["literals"])
    decoding = cast(Mapping[str, object], literals["decoding"])
    prefixes = cast(Mapping[str, tuple[str, ...]], literals["prefixes"])
    quotes = cast(tuple[str, ...], literals["short_quotes"])
    triples = cast(tuple[str, ...], literals["triple_quotes"])
    escape = cast(str, literals["escape_marker"])
    text = scan.text
    for component in expression.components:
        quote_start = next(
            index
            for index in range(component.start, component.end)
            if text[index] in quotes
        )
        prefix = text[component.start : quote_start]
        if literals["case_insensitive_prefixes"]:
            prefix = prefix.lower()
        quote = next(
            (quote for quote in triples if text.startswith(quote, quote_start)),
            text[quote_start],
        )
        if prefix in prefixes["raw"] and decoding["raw_escape"] == "preserve":
            continue
        start = quote_start + len(quote)
        end = component.end - len(quote)
        while start < end:
            if not text.startswith(escape, start):
                start += 1
                continue
            result = decode_escape(text, start, end, escape, decoding)
            if isinstance(result, ReadFailure):
                return result
            start = result[1]
    return expression


def _newline_end(text: str, start: int, end: int) -> int:
    return start + (2 if text.startswith("\r\n", start, end) else 1)


def decode_escape(
    text: str,
    start: int,
    end: int,
    marker: str,
    decoding: Mapping[str, object],
) -> tuple[str, int] | ReadFailure:
    """The characters the escape at `start` stands for, and the offset after it.

    `decoding` is the definition's `literals.decoding` table; an escape it
    refuses is a `ReadFailure`.
    """
    suffix = start + len(marker)
    if suffix == end:
        return _payload_failure("invalid-documentation-escape", start, end)
    char = text[suffix]
    if char in "\r\n" and decoding["escaped_newline"] == "remove":
        return "", _newline_end(text, suffix, end)
    if char in cast(tuple[str, ...], decoding["simple_escapes"]):
        return _CONTROLS.get(char, char), suffix + 1
    if char in "01234567":
        following = suffix + 1
        maximum = cast(int, decoding["octal_max_digits"])
        while (
            following < end
            and following - suffix < maximum
            and text[following] in "01234567"
        ):
            following += 1
        return chr(int(text[suffix:following], 8)), following
    if char in _WIDTH_KEYS:
        width = cast(int, decoding[_WIDTH_KEYS[char]])
        digits_start = suffix + 1
        following = min(digits_start + width, end)
        digits = text[digits_start:following]
        if len(digits) != width or any(
            digit not in "0123456789abcdefABCDEF" for digit in digits
        ):
            return _payload_failure("invalid-documentation-escape", start, following)
        value = int(digits, 16)
        if value > 0x10FFFF:
            return _payload_failure("invalid-documentation-escape", start, following)
        return chr(value), following
    if char == "N" and decoding["named_unicode"]:
        return _decode_name(text, start, suffix + 1, end)
    if decoding["unknown_escape"] == "preserve":
        return text[start : suffix + 1], suffix + 1
    return _payload_failure("invalid-documentation-escape", start, suffix + 1)


def _decode_name(
    text: str, start: int, opening: int, end: int
) -> tuple[str, int] | ReadFailure:
    if opening == end or text[opening] != "{":
        return _payload_failure("invalid-documentation-escape", start, opening)
    closing = text.find("}", opening + 1, end)
    if closing == -1:
        return _payload_failure("invalid-documentation-escape", start, end)
    if closing == opening + 1:
        return _payload_failure("invalid-documentation-escape", start, closing + 1)
    try:
        decoded = lookup(text[opening + 1 : closing])
    except KeyError:
        return _payload_failure("unknown-unicode-name", start, closing + 1)
    if len(decoded) != 1:
        return _payload_failure("unknown-unicode-name", start, closing + 1)
    return decoded, closing + 1


def _payload_failure(code: str, start: int, end: int) -> ReadFailure:
    return ReadFailure(
        (
            ReadDiagnostic(
                ReadStage.PLACE, code, code.replace("-", " "), SourceSpan(start, end)
            ),
        )
    )
