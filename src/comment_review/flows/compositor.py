"""Acquire, admit, and set one held source snapshot."""

from dataclasses import dataclass
from pathlib import Path

from comment_review import exceptions
from comment_review.flows.page_for import page_of
from comment_review.flows.read_diagnostics import LocatedReadFailure
from comment_review.flows.reading_context import context_for
from comment_review.flows.source import source_of
from comment_review.reading.context import ReadingContext
from comment_review.reading.diagnostics import ReadDiagnostic, ReadFailure, ReadStage
from comment_review.results import compositor


@dataclass(frozen=True)
class RoundTrip:
    """The exact input and the text set from its page."""

    original: str
    rendered: str
    reading_context: ReadingContext | None = None


def round_trip(path: Path) -> RoundTrip | ReadFailure:
    """Set one snapshot, retaining known context for expected refusals."""
    context = context_for(path)
    if isinstance(context, ReadFailure):
        return LocatedReadFailure(context.diagnostics, path.as_posix(), None, None)
    source = source_of(path)
    if isinstance(source, ReadFailure):
        return LocatedReadFailure(source.diagnostics, path.as_posix(), None, None)
    page = page_of(path, source=source, reading_context=context)
    if isinstance(page, ReadFailure):
        return page
    try:
        rendered = compositor.set_page(page)
    except exceptions.Refused as error:
        return LocatedReadFailure(
            (ReadDiagnostic(ReadStage.PLACE, "unsupported-placement", str(error)),),
            path.as_posix(),
            page.reading.language,
            source.text,
        )
    return RoundTrip(source.text, rendered, context)


def classify(result: RoundTrip) -> tuple[str, str | None]:
    """Classify one round trip as `lossy`, `identical`, or `moved` with detail."""
    gone = compositor.lossless(result.original, result.rendered)
    if gone is not None:
        return "lossy", gone
    why = compositor.identity(result.original, result.rendered)
    if why is None:
        return "identical", None
    return "moved", why
