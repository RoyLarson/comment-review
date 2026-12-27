"""Read addressed pages once per caller-owned snapshot cache.

Each held result retains its acquired source. A recorded path is read under
its admitted imprint's reading and an extra path under the installed reader's;
a request supplying a different source is refused without replacing the
first reading.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

from comment_review.binder.page import Page
from comment_review.constants import can_escape
from comment_review.desk.collator import (
    CueLookup,
    ResolvedCue,
    address_path_escapes,
)
from comment_review.desk.proof.master_proof import MasterProof
from comment_review.flows.page_for import page_of
from comment_review.flows.reading_context import admit_proof, context_for
from comment_review.flows.source import source_of
from comment_review.machine.repo import Source as FileSource
from comment_review.reading.addresser import (
    SEPARATOR,
    address_for,
    cue_of,
    flatten,
    folded,
    holds_carriage_return,
    unflatten,
)
from comment_review.reading.context import Imprint
from comment_review.reading.diagnostics import ReadDiagnostic, ReadFailure, ReadStage


@dataclass(frozen=True)
class HeldPage:
    """One acquired snapshot and its retained read outcome."""

    source: FileSource | ReadFailure | None
    result: Page | ReadFailure
    _texts_by_cue: Mapping[str, str] = field(init=False, repr=False, compare=False)
    _lines_by_cue: Mapping[str, int] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        """Index the first paragraph raw text and line count by cue."""
        texts: dict[str, str] = {}
        lines: dict[str, int] = {}
        if isinstance(self.result, Page):
            for paragraph in self.result.paragraphs:
                if paragraph.address:
                    cue = cue_of(paragraph.address).cue
                    texts.setdefault(cue, paragraph.raw_text)
                    lines.setdefault(cue, paragraph.lines)
        object.__setattr__(self, "_texts_by_cue", texts)
        object.__setattr__(self, "_lines_by_cue", lines)

    def text_at(self, cue: str) -> str:
        """Return the raw text of the first paragraph at `cue`, or empty string."""
        return self._texts_by_cue.get(cue, "")

    def lines_at(self, cue: str) -> int:
        """Return the counted line length of the first paragraph at `cue`, or 0."""
        return self._lines_by_cue.get(cue, 0)


PageCache = dict[str, HeldPage]


def _refusal(code: str, message: str) -> ReadFailure:
    return ReadFailure((ReadDiagnostic(ReadStage.SELECT, code, message),))


class Held(NamedTuple):
    """What the page holds at one place.

    Attributes:
        text: the paragraph there, or "" where the place holds none.
        anchor: a line of code, or "" if absent.
    """

    text: str
    anchor: str


def real_path(name: str, paths: list[str]) -> str:
    """The real relative path a flattened page name names.

    `unflatten` answers from the paths in hand -- a binder's pages, or a
    copy's sheets. A page outside them, such as the file a move lands in that
    the run did not gather, is found by the plain substitution: the flattened
    form is invertible by construction, since `gather` refuses a path holding
    the separator.

    Args:
        name: the path half of an address.
        paths: the real paths the caller's input records.

    Returns:
        The real path. It is not checked against the checkout here.
    """
    return unflatten(name, paths) or name.replace(SEPARATOR, "/")


def printed_name(name: str, paths: list[str], root: Path) -> str:
    """A flattened page name as the binder or the checkout prints it.

    The binder's own spelling answers first: a name it holds exactly is
    returned as it is, and otherwise the one binder path that folds alike
    (`reading.addresser.folded`). A page the binder lacks is found in the
    checkout, one directory at a time, preferring an entry spelled exactly.

    Args:
        name: the path half of an address, as a role wrote it.
        paths: the binder's own page paths.
        root: the checkout a page outside the binder is looked for in.

    Returns:
        The flattened path as printed, or "" where neither the binder nor the
        checkout holds exactly one path that folds to `name`, or the path
        would land outside `root`.
    """
    printed = [flatten(p) for p in paths]
    if name in printed:
        return name
    want = folded(name)
    alike = {one for one in printed if folded(one) == want}
    if alike:
        return alike.pop() if len(alike) == 1 else ""
    real = name.strip().replace(SEPARATOR, "/")
    if not real or can_escape(real):
        return ""
    here, spelled = root, []
    for part in real.split("/"):
        try:
            entries = os.listdir(here)
        except OSError:
            return ""
        hits = (
            [part]
            if part in entries
            else [e for e in entries if folded(e) == folded(part)]
        )
        if len(hits) != 1:
            return ""
        spelled.append(hits[0])
        here = here / hits[0]
    return flatten("/".join(spelled))


def page_named(
    name: str,
    paths: list[str],
    root: Path,
    cache: PageCache,
    *,
    imprints: Mapping[str, Imprint] | None = None,
    source: FileSource | None = None,
) -> tuple[str, Page | ReadFailure]:
    """Return a real path and its page or retained expected failure.

    The caller owns a cache for one checkout snapshot, and a page is read once
    into it. A recorded path is read under the reading its admitted imprint
    holds (`flows.reading_context.admit_pages`), and a table that lacks one
    is refused. A path outside the records is read under the installed
    reader's reading. A supplied source is compared with the held source
    rather than reacquired. Unsafe paths never acquire source.
    """
    real = real_path(name, paths)
    previous = cache.get(real)
    if not real or can_escape(real):
        failure = _refusal("unsafe-page-path", no_page(real))
        if previous is None:
            cache[real] = HeldPage(None, failure)
        return real, cache[real].result
    if imprints is not None and real in paths and real not in imprints:
        return real, _refusal(
            "missing-reading-context",
            f"{real}: saved reading context is missing; regather",
        )
    if previous is not None:
        if source is not None and source != previous.source:
            return real, _refusal(
                "held-source-mismatch", "Supplied source differs from held snapshot"
            )
        return real, previous.result
    imprint = imprints.get(real) if imprints is not None else None
    reading = imprint.reading if imprint is not None else context_for(root / real)
    if isinstance(reading, ReadFailure):
        cache[real] = HeldPage(source, reading)
        return real, reading
    acquired = source_of(root / real) if source is None else source
    result = (
        acquired
        if isinstance(acquired, ReadFailure)
        else page_of(root / real, rel=real, source=acquired, reading_context=reading)
    )
    cache[real] = HeldPage(acquired, result)
    return real, result


def held_at(
    address: str,
    paths: list[str],
    root: Path,
    cache: PageCache,
    *,
    imprints: Mapping[str, Imprint] | None = None,
    source: FileSource | None = None,
) -> Held | ReadFailure:
    """Return text and anchor at an address, or an explicit read failure.

    Imprints are keyed by real path, as `page_named` reads them. A malformed
    address or absent place yields empty text and anchor; an unreadable page
    fails.
    """
    addr = cue_of(address)
    if not addr.path or not addr.cue:
        return Held("", "")
    _real, page = page_named(
        addr.path,
        paths,
        root,
        cache,
        imprints=imprints,
        source=source,
    )
    if isinstance(page, ReadFailure):
        return page
    return Held(cache[_real].text_at(addr.cue), page.cues.anchor_of(addr.cue))


def cue_lookup(
    paths: list[str],
    root: Path,
    cache: PageCache,
    *,
    imprints: Mapping[str, Imprint] | None = None,
    names: dict[str, str] | None = None,
    cues_by_path: dict[str, dict[str, str]] | None = None,
) -> CueLookup:
    """Return a resolver for canonical `path@cue` addresses backed by `cache`."""
    name_cache = {} if names is None else names
    cue_cache = {} if cues_by_path is None else cues_by_path

    def lookup(cite: str, /) -> tuple[ResolvedCue | None, str]:
        if holds_carriage_return(cite):
            return None, "it holds a carriage return"
        addr = cue_of(cite)
        if not addr.path or not addr.cue or ":" in addr.cue:
            return None, "it is not a `path@cue` address"
        if address_path_escapes(addr.path):
            return None, "it names a path outside the checkout"
        name = name_cache.get(addr.path)
        if name is None:
            name = printed_name(addr.path, paths, root) or addr.path
            name_cache[addr.path] = name
        real, page = page_named(name, paths, root, cache, imprints=imprints)
        if isinstance(page, ReadFailure):
            return None, no_page(real) + ": " + "; ".join(
                d.message for d in page.diagnostics
            )
        folded_cues = cue_cache.get(real)
        if folded_cues is None:
            folded_cues = {}
            for cue in page.cues.places:
                folded_cues.setdefault(folded(cue), cue)
            cue_cache[real] = folded_cues
        cue = folded_cues.get(folded(addr.cue), "")
        if not cue:
            return None, f"{real} carries no place {addr.cue!r}"
        printed = address_for(name, cue)
        if cite != printed:
            return (
                None,
                f"it is spelled otherwise than the page prints it, {printed!r}",
            )
        return ResolvedCue(cache[real].text_at(cue), page.cues.anchor_of(cue)), ""

    return lookup


def proof_cue_lookup(
    proof: MasterProof, root: Path | None
) -> tuple[CueLookup | None, list[str]]:
    """Return `(CueLookup, [])` from admitted `proof` imprints, or `(None, reasons)`."""
    imprints, why = admit_proof(proof)
    if why:
        return None, [one.text for one in why]
    if root is None:
        return None, []
    return cue_lookup(list(imprints), root, {}, imprints=imprints), []


def no_page(real: str) -> str:
    """The one sentence for a page this checkout cannot read, naming it."""
    return f"no page can be read at {real}"
