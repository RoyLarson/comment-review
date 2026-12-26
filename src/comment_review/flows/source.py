"""Source acquisition outcomes for filesystem reads."""

from pathlib import Path

from comment_review.machine.repo import Source as FileSource
from comment_review.machine.repo import (
    line_ending_of,
    read_source_checked,
    sha_of,
)
from comment_review.reading.diagnostics import ReadDiagnostic, ReadFailure, ReadStage


def _decode_failure(error: UnicodeDecodeError) -> ReadFailure:
    """Retain a decoding reason and an in-bounds byte location when available."""
    offset = error.start if 0 <= error.start < len(error.object) else None
    return ReadFailure(
        (
            ReadDiagnostic(
                ReadStage.DECODE, "invalid-utf8", str(error), byte_offset=offset
            ),
        )
    )


def _acquire_failure(error: OSError) -> ReadFailure:
    """Keep the acquisition reason in a stage-specific diagnostic."""
    message = str(error) or type(error).__name__
    return ReadFailure((ReadDiagnostic(ReadStage.ACQUIRE, "io-error", message),))


def _refusal_failure(refusal: str) -> ReadFailure:
    """Turn a line-ending refusal code into a decode failure."""
    if refusal == "lone-cr":
        message = "the text holds a CR that no LF follows"
        return ReadFailure((ReadDiagnostic(ReadStage.DECODE, "lone-cr", message),))
    message = (
        "the text mixes CRLF and LF and git applies no eol conversion to this path"
    )
    return ReadFailure(
        (ReadDiagnostic(ReadStage.DECODE, "mixed-line-endings", message),)
    )


def source_from_text(text: str, path: Path | None = None) -> FileSource | ReadFailure:
    """Identify `text` with its decided line ending, or report a decode failure."""
    ending, refusal = line_ending_of(text, path)
    if ending is None:
        return _refusal_failure(refusal or "mixed-line-endings")
    return FileSource(text, sha_of(text), ending)


def source_of(path: Path) -> FileSource | ReadFailure:
    """Read a filesystem source or report an expected acquisition/decode failure."""
    try:
        source, refusal = read_source_checked(path)
    except UnicodeDecodeError as error:
        return _decode_failure(error)
    except OSError as error:
        return _acquire_failure(error)
    if refusal is not None:
        return _refusal_failure(refusal)
    return source
