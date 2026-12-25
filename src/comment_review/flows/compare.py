"""Compare two directory trees at both text and address granularity."""

from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

from comment_review.binder.binder import bind
from comment_review.differences import unified
from comment_review.flows.page_for import page_of
from comment_review.flows.read_diagnostics import format_failure
from comment_review.flows.reading_context import context_for
from comment_review.flows.source import source_of
from comment_review.machine.repo import walk_files
from comment_review.reading.diagnostics import ReadFailure
from comment_review.reading.language import INSTALLED_REGISTRY


class CompareResult(NamedTuple):
    """Unified diffs, changed addresses, and skipped-page notices."""

    diffs: tuple[str, ...]
    changed_addresses: tuple[str, ...]
    skipped: tuple[str, ...]


def compare_trees(
    original: Path, revise: Path, paths: Sequence[str] = ()
) -> CompareResult:
    """Compare `original` against `revise` for `paths` or every page under `revise`."""
    # With no paths, compare the pages the revise holds. A revise holds only
    # the pages its docket schedules, so no other page is the revise's to
    # compare. Explicit paths resolve against `original`, and one outside
    # `original` or missing from the revise is named in `skipped`.
    original_root = original.resolve()
    diffs: list[str] = []
    changed_addresses: list[str] = []
    skipped: list[str] = []
    if paths:
        rels: list[str] = []
        for raw in paths:
            p = Path(raw)
            try:
                rels.append(
                    (p if p.is_absolute() else original_root / p)
                    .resolve()
                    .relative_to(original_root)
                    .as_posix()
                )
            except ValueError:
                skipped.append(f"{raw}: outside --original")
    else:
        rels = _every_page(revise)
    for rel in rels:
        context = context_for(original / rel)
        before_source = source_of(original / rel)
        after_source = source_of(revise / rel)
        if isinstance(before_source, ReadFailure):
            skipped.append(format_failure(before_source, path=rel))
            continue
        if isinstance(after_source, ReadFailure):
            skipped.append(format_failure(after_source, path=rel))
            continue
        if isinstance(context, ReadFailure):
            before_page = after_page = context
        else:
            before_page = page_of(
                original / rel, rel=rel, source=before_source, reading_context=context
            )
            after_page = (
                before_page
                if before_source.text == after_source.text
                else page_of(
                    revise / rel,
                    rel=rel,
                    source=after_source,
                    reading_context=context,
                )
            )
        if before_source.text != after_source.text:
            diffs.append("".join(unified(before_source.text, after_source.text, rel)))
        if isinstance(before_page, ReadFailure):
            skipped.append(
                f"{format_failure(before_page, path=rel)} (addresses not compared)"
            )
            continue
        if isinstance(after_page, ReadFailure):
            skipped.append(
                f"{format_failure(after_page, path=rel)} (addresses not compared)"
            )
            continue
        if before_source.text == after_source.text:
            continue
        before_binder = bind([before_page], read_from={"root": str(original)})
        after_binder = bind([after_page], read_from={"root": str(revise)})
        before_rows = {b.address: b.raw_text for b in before_binder.paragraphs}
        after_rows = {b.address: b.raw_text for b in after_binder.paragraphs}
        # The union of both sides: `bind` here carries no `absent=True`, so a
        # `drop` that empties a place removes its row entirely, and that address
        # is present in the original and gone from the revise.
        changed_addresses.extend(
            address
            for address in sorted(before_rows | after_rows)
            if before_rows.get(address) != after_rows.get(address)
        )
    return CompareResult(tuple(diffs), tuple(changed_addresses), tuple(skipped))


def _every_page(root: Path) -> list[str]:
    """Every page's path under `root`, posix-relative."""
    resolved_root = root.resolve()
    rels = []
    for path in walk_files(root):
        if INSTALLED_REGISTRY.for_path(path) is None:
            continue
        rels.append(path.resolve().relative_to(resolved_root).as_posix())
    return sorted(rels)
