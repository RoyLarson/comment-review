"""Explicit installed paragraph readers and language grammar validation."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Protocol, TypeAlias

from comment_review.reading.definitions import LanguageDefinition
from comment_review.reading.diagnostics import ReadDiagnostic, ReadFailure, ReadStage
from comment_review.reading.language import INSTALLED_REGISTRY
from comment_review.reading.python import read_python
from comment_review.reading.python.definition import validate_python
from comment_review.reading.python.docstring import scan_python_paragraph
from comment_review.reading.python.records import PythonRead
from comment_review.reading.registry import LanguageRegistry
from comment_review.reading.rust import read_rust
from comment_review.reading.rust.definition import validate_rust
from comment_review.reading.rust.records import RustRead
from comment_review.reading.rust.scanner import scan_rust_paragraph
from comment_review.reading.series import Series
from comment_review.reading.source import CommentSpan

if TYPE_CHECKING:
    from comment_review.reading.comment import Comment

ParagraphScan: TypeAlias = "Comment | tuple[CommentSpan, ...] | None"


class ParagraphScanner(Protocol):
    """Callable signature for scanning one paragraph's raw text."""

    def __call__(
        self, raw_text: str, series: Series | None, newline: str = "\n"
    ) -> ParagraphScan:
        """Scan `raw_text` at `series` using decided `newline`."""
        ...


class SourceReader(Protocol):
    """Callable signature for an installed language reader."""

    def __call__(
        self,
        path: Path,
        text: str,
        definition: LanguageDefinition,
        newline: str = "\n",
    ) -> PythonRead | RustRead | ReadFailure:
        """Read `text` for `path` using `definition` and decided `newline`."""
        ...


@dataclass(frozen=True)
class ReaderBinding:
    """Installed callables and metadata independent of the source being read."""

    reader: str
    capabilities: tuple[str, ...]
    read: SourceReader
    validate: Callable[[LanguageDefinition], ReadFailure | None]
    scan_paragraph: Callable[[LanguageDefinition], ParagraphScanner] | None = None

    def __post_init__(self) -> None:
        """Require an explicit identity, unique capabilities and callable operations."""
        if not isinstance(self.reader, str) or not self.reader:
            raise ValueError("reader must be a nonempty string")
        if (
            not isinstance(self.capabilities, tuple)
            or any(not isinstance(value, str) for value in self.capabilities)
            or len(set(self.capabilities)) != len(self.capabilities)
        ):
            raise ValueError("capabilities must be a tuple of unique strings")
        for field in ("read", "validate"):
            if not callable(getattr(self, field)):
                raise ValueError(f"{field} must be callable")
        if self.scan_paragraph is not None and not callable(self.scan_paragraph):
            raise ValueError("scan_paragraph must be callable")


def bind_reader(
    definition: LanguageDefinition, bindings: Mapping[str, ReaderBinding]
) -> ReaderBinding | ReadFailure:
    """Select an installed reader and validate its language rules before reading."""
    binding = bindings.get(definition.reader)
    if (
        binding is None
        or binding.reader != definition.reader
        or not set(definition.capabilities).issubset(binding.capabilities)
    ):
        return ReadFailure(
            (
                ReadDiagnostic(
                    ReadStage.SELECT,
                    "unavailable-reader",
                    f"Reader {definition.reader!r} is unavailable "
                    "for the claimed capabilities",
                ),
            )
        )
    failure = binding.validate(definition)
    return failure if failure is not None else binding


def read_source(
    path: Path,
    text: str,
    *,
    registry: LanguageRegistry = INSTALLED_REGISTRY,
    newline: str = "\n",
) -> PythonRead | RustRead | ReadFailure:
    """Return the selected reader's admitted records before paragraph decoration."""
    selected = reader_for(path, registry)
    if isinstance(selected, ReadFailure):
        return selected
    if selected is None:
        return ReadFailure(
            (
                ReadDiagnostic(
                    ReadStage.SELECT,
                    "unsupported-language",
                    "No installed code reader for this suffix",
                ),
            )
        )
    definition, binding = selected
    return binding.read(path, text, definition, newline)


def _read_python(
    path: Path, text: str, definition: LanguageDefinition, newline: str = "\n"
) -> PythonRead | ReadFailure:
    """Bind canonical Python recognition without paragraph rediscovery."""
    return read_python(text, definition, newline=newline)


def _read_rust(
    path: Path, text: str, definition: LanguageDefinition, newline: str = "\n"
) -> RustRead | ReadFailure:
    """Bind Rust recognition without paragraph rediscovery."""
    return read_rust(text, definition)


INSTALLED_BINDINGS = MappingProxyType(
    {
        "rust-lexical": ReaderBinding(
            "rust-lexical",
            (
                "comments",
                "strings",
                "declarations",
                "documentation",
                "protected-directives",
                "lexical",
            ),
            _read_rust,
            validate_rust,
            scan_rust_paragraph,
        ),
        "python-lexical": ReaderBinding(
            "python-lexical",
            (
                "comments",
                "strings",
                "declarations",
                "documentation",
                "protected-directives",
                "lexical",
            ),
            _read_python,
            validate_python,
            scan_python_paragraph,
        ),
    }
)


def reader_for(
    path: Path,
    registry: LanguageRegistry = INSTALLED_REGISTRY,
) -> tuple[LanguageDefinition, ReaderBinding] | ReadFailure | None:
    """Select installed code grammar and validate its binding without reading source."""
    definition = registry.for_path(path)
    if definition is None:
        return None
    binding = bind_reader(definition, INSTALLED_BINDINGS)
    if isinstance(binding, ReadFailure):
        return binding
    return definition, binding


def supported_definitions(
    registry: LanguageRegistry = INSTALLED_REGISTRY,
) -> tuple[LanguageDefinition, ...]:
    """Installed coverage whose implementations accept their declared grammar."""
    return tuple(
        definition
        for definition in registry.definitions
        if not isinstance(bind_reader(definition, INSTALLED_BINDINGS), ReadFailure)
    )
