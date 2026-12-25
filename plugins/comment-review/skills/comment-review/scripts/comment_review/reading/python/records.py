"""Immutable Python reader stages with character spans and explicit references."""

import ast
import warnings
from bisect import bisect_right
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path
from typing import Self, final

from comment_review import constants, exceptions
from comment_review.reading.diagnostics import ReadDiagnostic, ReadFailure, ReadStage
from comment_review.reading.paragraph import Paragraph
from comment_review.reading.proof import UNIDENTIFIED_OWNER, PreservationResult
from comment_review.reading.source import (
    CodeLine,
    RegionKind,
    SourceDeclaration,
    SourceRegion,
    SourceSpan,
    SourceStructure,
)

#: What `compile` raises for a source it will not parse.
_COMPILE_ERRORS = exceptions.PARSE_ERRORS + (RecursionError, MemoryError)


def _line_indent(text: str, position: int) -> int:
    """Leading indentation column of the physical line holding `position`."""
    start = max(text.rfind("\n", 0, position), text.rfind("\r", 0, position)) + 1
    if start == 0 and text.startswith(constants.BYTE_ORDER_MARK):
        start = 1
    indent = 0
    while start < len(text) and text[start] in " \t\f":
        char = text[start]
        if char == "\t":
            indent = (indent // 8 + 1) * 8
        elif char == "\f":
            indent = 0
        else:
            indent += 1
        start += 1
    return indent


def _has_body(source: SourceStructure, declaration: SourceDeclaration) -> bool:
    """Whether a statement follows `declaration.header` inside its suite."""
    regions = source.regions
    starts = [region.span.start for region in regions]
    index = bisect_right(starts, declaration.header.end) - 1
    index = max(index, 0)
    text = source.text
    header_indent = _line_indent(text, declaration.header.start)
    for region in regions[index:]:
        if region.span.end <= declaration.header.end:
            continue
        if region.kind not in (RegionKind.CODE, RegionKind.LITERAL):
            continue
        start = max(region.span.start, declaration.header.end)
        chunk = text[start : region.span.end]
        stripped = chunk.lstrip(" \t\f")
        offset = start + (len(chunk) - len(stripped))
        if not stripped or stripped == "\\":
            continue
        between = text[declaration.header.end : offset]
        if "\n" not in between and "\r" not in between:
            return True
        return _line_indent(text, offset) > header_indent
    return False


def _emptied_declaration(before: "PythonRead", after: "PythonRead") -> int | None:
    """Index of a declaration whose docstring was dropped, leaving an empty body."""
    before_owners = {
        owner.declaration
        for owner in before.source.documentation
        if owner.declaration is not None
    }
    after_owners = {
        owner.declaration
        for owner in after.source.documentation
        if owner.declaration is not None
    }
    for index in sorted(before_owners - after_owners):
        if index < len(before.source.declarations) and index < len(
            after.source.declarations
        ):
            if _has_body(before.source, before.source.declarations[index]) and not (
                _has_body(after.source, after.source.declarations[index])
            ):
                return index
    return None


def _parse_error(text: str) -> str | None:
    """Why this interpreter's parser refuses `text`, or None where it takes it.

    Parsing stops at the tree, so `return` outside a function parses: a check
    the compiler makes after the parser says nothing about a drop.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            compile(
                constants.without_mark(text),
                "draft",
                "exec",
                ast.PyCF_ONLY_AST,
                dont_inherit=True,
            )
        except _COMPILE_ERRORS as err:
            return str(err)
    return None


def _index(value: object, name: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")


def _optional_index(value: object, name: str) -> None:
    if value is not None:
        _index(value, name)


def _name(value: object, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonblank string")


def _span(value: object, name: str) -> None:
    if not isinstance(value, SourceSpan):
        raise ValueError(f"{name} must be a SourceSpan")


def _tuple(value: object, record_type: type, name: str) -> None:
    if not isinstance(value, tuple) or any(
        not isinstance(item, record_type) for item in value
    ):
        raise ValueError(f"{name} must be a tuple of {record_type.__name__}")


def _indices(value: tuple[int, ...], name: str) -> None:
    _tuple(value, int, name)
    previous = -1
    for item in value:
        _index(item, name)
        if item <= previous:
            raise ValueError(f"{name} must be unique and in increasing order")
        previous = item


def _contains(outer: SourceSpan, inner: SourceSpan) -> bool:
    return outer.start <= inner.start <= inner.end <= outer.end


def _ordered(spans: tuple[SourceSpan, ...], end: int, name: str) -> None:
    boundary = 0
    for span in spans:
        if span.start < boundary or span.end > end:
            raise ValueError(f"{name} must be ordered, nonoverlapping and in bounds")
        boundary = span.end


@dataclass(frozen=True)
class PythonToken:
    """A significant token classified by the scanner."""

    kind: str
    span: SourceSpan

    def __post_init__(self) -> None:
        """Require a kind and a character span without assigning grammar."""
        _name(self.kind, "token kind")
        _span(self.span, "token span")
        if self.span.start == self.span.end:
            raise ValueError("token span must be nonempty")


@dataclass(frozen=True)
class ProtectedSource:
    """Observable source with an optional attachment to another source span."""

    span: SourceSpan
    kind: str
    attachment: SourceSpan | None

    def __post_init__(self) -> None:
        """Validate local fields while allowing nested protection."""
        _span(self.span, "protected span")
        _name(self.kind, "protected kind")
        if self.attachment is not None:
            _span(self.attachment, "protected attachment")


def _scan_records(
    end: int,
    regions: tuple[SourceRegion, ...],
    tokens: tuple[PythonToken, ...],
    protected: tuple[ProtectedSource, ...],
) -> None:
    _tuple(regions, SourceRegion, "regions")
    _tuple(tokens, PythonToken, "tokens")
    _tuple(protected, ProtectedSource, "protected")
    _ordered(tuple(region.span for region in regions), end, "regions")
    _ordered(tuple(token.span for token in tokens), end, "tokens")
    for item in protected:
        if item.span.end > end or (
            item.attachment is not None and item.attachment.end > end
        ):
            raise ValueError("protected span or attachment is outside source")


@dataclass(frozen=True)
class PythonScan:
    """Exact source and the scanner's complete region partition."""

    text: str
    regions: tuple[SourceRegion, ...]
    tokens: tuple[PythonToken, ...]
    protected: tuple[ProtectedSource, ...]

    def __post_init__(self) -> None:
        """Require a complete partition and source-bounded scanner records."""
        if not isinstance(self.text, str):
            raise ValueError("scan text must be a string")
        _scan_records(len(self.text), self.regions, self.tokens, self.protected)
        boundary = 0
        for region in self.regions:
            if region.span.start != boundary:
                raise ValueError("regions must completely partition source")
            boundary = region.span.end
        if boundary != len(self.text):
            raise ValueError("regions must completely partition source")


@dataclass(frozen=True)
class InterpolationScan:
    """Scanner records for a fragment ending at an absolute source offset."""

    end: int
    regions: tuple[SourceRegion, ...]
    tokens: tuple[PythonToken, ...]
    protected: tuple[ProtectedSource, ...]

    def __post_init__(self) -> None:
        """Validate fragment bounds without requiring a global partition."""
        _index(self.end, "fragment end")
        _scan_records(self.end, self.regions, self.tokens, self.protected)


@dataclass(frozen=True)
class LogicalLine:
    """A logical source line and its ordered significant token indices."""

    span: SourceSpan
    tokens: tuple[int, ...]
    indent: int

    def __post_init__(self) -> None:
        """Require a source span, ordered indices, and nonnegative indentation."""
        _span(self.span, "logical line span")
        _indices(self.tokens, "logical line tokens")
        _index(self.indent, "indent")


@dataclass(frozen=True)
class PythonPlacement:
    """Transient source boundaries and declaration positions for classification."""

    lines: tuple[LogicalLine, ...]
    declarations: tuple[SourceDeclaration, ...]
    insertions: tuple[int, ...]

    def __post_init__(self) -> None:
        """Require source records and one insertion per declaration."""
        _tuple(self.lines, LogicalLine, "lines")
        _tuple(self.declarations, SourceDeclaration, "declarations")
        _tuple(self.insertions, int, "insertions")
        if len(self.insertions) != len(self.declarations):
            raise ValueError("insertions must match declarations")
        for insertion in self.insertions:
            _index(insertion, "insertion")


@dataclass(frozen=True)
class DocumentationExpression:
    """A documentation statement with ordered literal component token spans."""

    statement: SourceSpan
    components: tuple[SourceSpan, ...]
    declaration: int | None

    def __post_init__(self) -> None:
        """Require literal spans inside the statement and an optional owner index."""
        _span(self.statement, "documentation statement")
        _tuple(self.components, SourceSpan, "documentation components")
        _optional_index(self.declaration, "documentation declaration")
        if not self.components:
            raise ValueError("documentation expression requires literal components")
        _ordered(self.components, self.statement.end, "documentation components")
        if any(
            not _contains(self.statement, span) or span.start == span.end
            for span in self.components
        ):
            raise ValueError("literal components must be nonempty and inside statement")


@final
@dataclass(frozen=True)
class PythonRead:
    """A complete Python read reusing the exact source structure."""

    source: SourceStructure
    #: The documentation expressions whose every literal decodes, one per
    #: documentation owner, in order.
    payloads: tuple[DocumentationExpression, ...]
    protected: tuple[ProtectedSource, ...]

    def __post_init__(self) -> None:
        """Check source bounds and documentation owners."""
        if not isinstance(self.source, SourceStructure):
            raise ValueError("read source must be a SourceStructure")
        _tuple(self.protected, ProtectedSource, "protected")
        end = len(self.source.text)
        for item in self.protected:
            if item.span.end > end or (
                item.attachment is not None and item.attachment.end > end
            ):
                raise ValueError("protected span or attachment is outside source")
        _tuple(self.payloads, DocumentationExpression, "payloads")
        if len(self.payloads) != len(self.source.documentation):
            raise ValueError("payloads must match source documentation owners")
        for expression, owner in zip(
            self.payloads, self.source.documentation, strict=True
        ):
            section = self.source.sections[owner.section]
            if (
                expression.declaration != owner.declaration
                or expression.statement != section.span
            ):
                raise ValueError(
                    "payload statement and owner must match source documentation"
                )

    @property
    def proof(self) -> str:
        """The comparison's name, as a proof report prints it."""
        return "lexical"

    @property
    def warnings(self) -> tuple[ReadDiagnostic, ...]:
        """The read's warnings: a Python read reports none."""
        return ()

    def paragraphs(self, path: Path) -> list[Paragraph] | ReadFailure:
        """Every retained section of this read as a page paragraph."""
        # Imported here because `projection` reads this module's records.
        from comment_review.reading.python.projection import paragraphs_for

        return paragraphs_for(path, self)

    def code_lines(self) -> list[CodeLine]:
        """Each code line, with a docstring's place on its declaring line."""
        from comment_review.reading.python.projection import code_lines_for

        return code_lines_for(self)

    def owner_at(self, declares_line: int | None) -> tuple[int | None, ...]:
        """The declaration documented from this anchor line; None for the module.

        Empty unless exactly one declaration is anchored on that line.
        """
        if declares_line is None:
            return (None,)
        owners = tuple(
            index
            for index, declaration in enumerate(self.source.declarations)
            if self.source.declaring_line(declaration) == declares_line
        )
        return owners if len(owners) == 1 else ()

    def preserved(
        self,
        after: Self,
        *,
        documented: Collection[tuple[int | None, int | None]] | None = None,
        allow_interpreter_change: bool = False,
    ) -> PreservationResult:
        """Whether `after` holds this read's executable source unchanged.

        A docstring is code in Python, so each approved alteration must name the
        same single declaration on both sides before its docstring is set aside.

        A draft this interpreter cannot parse is refused when it can parse this
        read's source. When the interpreter cannot parse this read's source
        (such as newer Python syntax), a declaration whose removed docstring
        leaves an empty suite is still refused.
        """
        # Imported here because `preservation` reads this module's records.
        from comment_review.reading.python.preservation import compare_preservation

        owners: set[int | None] = set()
        if documented is None:
            owners = {None, *range(len(self.source.declarations))}
        for was, now in documented or ():
            before_owner, after_owner = self.owner_at(was), after.owner_at(now)
            if not before_owner or before_owner != after_owner:
                return PreservationResult(
                    False,
                    (
                        ReadDiagnostic(
                            ReadStage.PLACE,
                            UNIDENTIFIED_OWNER,
                            "an approved docstring's declaration is not identified",
                        ),
                    ),
                )
            owners.add(before_owner[0])
        result = compare_preservation(
            self,
            after,
            allowed_documentation_owners=owners,
            allow_interpreter_change=allow_interpreter_change,
        )
        if result.unchanged:
            if _parse_error(self.source.text) is None:
                error = _parse_error(after.source.text)
                if error is not None:
                    return PreservationResult(
                        False,
                        (
                            ReadDiagnostic(
                                ReadStage.PLACE,
                                "draft-does-not-parse",
                                f"the page parses and this does not: {error}",
                            ),
                        ),
                    )
            elif _emptied_declaration(self, after) is not None:
                return PreservationResult(
                    False,
                    (
                        ReadDiagnostic(
                            ReadStage.PLACE,
                            "draft-does-not-parse",
                            "the draft empties a declaration body",
                        ),
                    ),
                )
        return result
