"""A PAGE: one file, its paragraphs in order among the code they sit with.

`page_for()` builds one. Every line of the file is classified -- this line is
code, this PART of a line is code, this line is comment, this line is docstring
-- and each line that is not code belongs to a PARAGRAPH, which is one unit of
prose, a run of leading, or the empty place where prose could go.

`page_for` builds it in steps: the cues are named, `empty_places` gives every
place no prose fills a paragraph of its own, `fill_the_gaps` divides each gap's
lines among its `b` places, and `tie_leading` keys each blank run by the place
it follows. Before the cues, `leading_between` makes every blank run no
paragraph holds a paragraph of its own; before the gaps are divided,
`held_twice` refuses a page where two paragraphs hold one address.

A page is all of the addresses in the file, which is what makes it a page and
not a list.
The read's `code_lines` hands `cue` its lines of code, each carrying the
documentation place it declares; `addresser` emits every place, filled or not, and
`attach` says which one a given paragraph sits in.

!! IT IS A FLAT LIST, AND THAT IS THE SHAPE OF THE THING. Paragraphs run down a
page and do not nest. An address is an ORDINAL over a linear sequence and cannot
express containment, so the two agree by construction rather than by compromise.

!! THE ADDRESSER only needs to know the type of Series (DECLARED, GAP, ON, LEAD,
COVERS): it imports no `Paragraph`. `attach` reads paragraphs, so it is a page
question and lives here.

`Page.serialize` writes a page as a binder carries it. `RedactedPage` is a page
with its text and its empty places struck out, and every page a binder reads
back is one.
"""

from collections.abc import Collection
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from itertools import pairwise
from pathlib import Path

from comment_review import constants
from comment_review.reading.addresser import (
    COVERS,
    DECLARED,
    GAP,
    LEAD,
    NO_ANCHOR,
    ON,
    Cues,
    address_for,
    cue,
    cue_of,
)
from comment_review.reading.context import ReadingContext
from comment_review.reading.context_io import context_from_wire, context_to_wire
from comment_review.reading.diagnostics import ReadDiagnostic, ReadFailure, ReadStage
from comment_review.reading.language import INSTALLED_REGISTRY
from comment_review.reading.paragraph import Paragraph
from comment_review.reading.proof import SourceRead
from comment_review.reading.readers import read_source
from comment_review.reading.registry import LanguageRegistry
from comment_review.reading.series import Kind, Series


@dataclass
class Page:
    r"""ONE FILE: its paragraphs in order, among the code they sit with.

    It carries what it was built from -- the text, the cues and the path.
    A consumer that needed one of them would otherwise re-derive it from the
    file, which is a chance to read a file the page no longer describes, or
    ask the caller to carry it alongside.

    ! A page IS its paragraphs in order, so it iterates and indexes as one. That
    is not a convenience: a reviewer reads a page top to bottom, and a consumer
    that wants the list is asking for the page.

    Attributes:
        path: as the REPO sees it. Every citation resolves against that root.
        text: the file, exactly as it reads. What a splice is checked against.
        sha: of the source the caller read, received with it and never derived
            here -- not of `text` where the read broke a docstring's shared line.
            The write chain compares it against the one the binder recorded, which
            is the only comparison that can fail -- a sha this module took for
            itself would be asking whether the text equals itself.
        paragraphs: in order down the page, prose and empty places alike.
        cues: EVERY place on the page, filled or not -- see
            `addresser.cue`. It is what makes an `add` citable.
        reading: how the file was read -- its language and reader, which a
            binder carries beside the sha.
        read: the record the reader made of the file. A proof compares two
            pages' reads to ask whether their code is the same.
        leading: the space below a place, keyed by the place it FOLLOWS --
            `f0 -> d0`. An absent key means nothing blank follows that place,
            which is what most boundaries do.
        newline: the single line ending decided for the file (`"\\r\\n"` or
            `"\\n"`), received from the read and never inferred here.
    """

    path: str
    text: str
    sha: str
    paragraphs: list[Paragraph]
    cues: Cues
    reading: ReadingContext
    read: SourceRead
    leading: dict[str, str] = dataclass_field(default_factory=dict)
    newline: str = "\n"

    def __iter__(self):
        """Down the page, in order."""
        return iter(self.paragraphs)

    def __len__(self) -> int:
        """How many paragraphs, prose and empty places alike."""
        return len(self.paragraphs)

    def __getitem__(self, i):
        """The nth paragraph down the page."""
        return self.paragraphs[i]

    def serialize(self) -> dict:
        """This page as a binder carries it: its path, its sha, its places.

        !! EVERY ADDRESSED PLACE, FILLED OR NOT. That is what separates a `Page`
        from a `RedactedPage` -- `bind`'s `absent=True`. A place with no address
        names nowhere, so it is carried by neither: leading is the only such
        place and a reviewer handed one would be asked to rule on blank lines.

        ! THE TEXT IS NOT WRITTEN. A binder is what an AGENT reads, and an agent
        gets the places; the compositor reads the file from disk. That is what
        makes everything read back a `RedactedPage` -- see there.
        """
        return {
            "path": self.path,
            "sha": self.sha,
            "reading": context_to_wire(self.reading),
            "rows": [_place(b) for b in self.paragraphs if b.address],
        }


def _place(paragraph: Paragraph) -> dict:
    """One place as an agent receives it: its cue, anchor, lines and text.

    `path` is not among them: the page states it once.
    """
    return {
        "cue": cue_of(paragraph.address).cue,
        "anchor": paragraph.anchor,
        "original_start": paragraph.original_start,
        "original_end": paragraph.original_end,
        "raw_text": "\n".join(paragraph.raw_lines),
    }


def _kind_of(series: "Series | None", raw_text: str) -> str:
    """This place's kind: its series, and whether prose fills it.

    !! BOTH HALVES. A `Definition` holds a PAIR -- `GAP = Definition("b",
    COMMENT, INTERVAL)` -- and taking `.present` unconditionally types every
    empty place as prose.

    Args:
        series: the cue's series, or None for a cue no series names.
        raw_text: the place's prose, as the wire carries it.

    Returns:
        The `present` kind when prose fills the place, the `absent` kind when
        nothing does, and "" when `series` is None. ! `d` HAS NO ABSENCE and
        falls back to its present -- a fence is never carried, so this cannot be
        reached through a binder, and answering "" would be a kind no series
        names.
    """
    if series is None:
        return ""
    if raw_text.strip():
        return series.value.present
    return series.value.absent or series.value.present


def _paragraph(place: dict, path: str) -> Paragraph:
    """One place read back into the `Paragraph` it was written from.

    !! A PARAGRAPH, NOT A REDACTED ONE. What a redaction removes is at the PAGE
    -- the source text, and the places holding no prose.

    ! THE THREE FIELDS THE WIRE DOES NOT CARRY ARE DERIVED, NOT INVENTED:

        kind     `_kind_of`: the series' present kind, or its absent one if empty
        start    the recorded `original_start` -- nothing moves between the
        end      gather and the read back, so the two are the same lines

    `text` is the paragraph's own derivation, made only when it is read.

    ! `start`/`end` FALL BACK TO 0 when the wire carries null line numbers,
    which is this type's own spelling for *occupies nothing* -- see
    `Paragraph.__post_init__`.
    """
    cue_text = str(place["cue"])
    raw_text = str(place["raw_text"])
    raw_lines = raw_text.split("\n") if raw_text else []
    series = Series.of(cue_text)
    start = place.get("original_start")
    end = place.get("original_end")
    return Paragraph(
        path=path,
        start=start if isinstance(start, int) else 0,
        end=end if isinstance(end, int) else 0,
        kind=_kind_of(series, raw_text),
        anchor=str(place.get("anchor", "")),
        address=address_for(path, cue_text),
        raw_lines=raw_lines,
        original_start=start if isinstance(start, int) else None,
        original_end=end if isinstance(end, int) else None,
    )


@dataclass(frozen=True)
class RedactedPage:
    """A page with its source struck out: what a binder carries and hands back.

    !! A redaction, not a parallel document. Both hold the same `Paragraph`s.
    Two things are removed and both are the page's:

        the source text     an agent reads places, not the file; the compositor
                            reads the file from disk and never the binder
        the empty places    a place where prose could go but does not

    !! And an empty place is still addressed, which is what makes the cut safe.
    The walk emits every place, so a reviewer that wants to `add` asks the
    addresser for the one it means -- `addresses find --file m.py --line N
    --series b` answers `m.py@b1` from the page, not from these rows. The place
    is citable without being carried.

    !! Everything read back is one of these, whatever was written. A `Page`
    serializes its text nowhere, so a binder off disk cannot rebuild one --
    and saying it could is the lie a redaction exists to prevent. What differs
    between the two on the way out is which places are emitted; on the way in,
    both are redacted, because the text is gone either way.

    Attributes:
        path: as the repo sees it, the same field a `Page` carries.
        sha: `Page.sha`, copied by `of` -- of the source the caller read, not of
            `Page.text` where the read broke a docstring's shared line. The
            write chain compares it against the file it is about to set, which
            is the only comparison that can fail.
        paragraphs: the places carried, in order down the page. Ordinary
            paragraphs -- see `_paragraph`.
        reading: how the file was read -- the same field a `Page` carries.
    """

    path: str
    sha: str
    paragraphs: list[Paragraph]
    reading: ReadingContext

    @classmethod
    def of(cls, page: Page) -> "RedactedPage":
        """This page with its text and its empty places struck out."""
        return cls(
            path=page.path,
            sha=page.sha,
            reading=page.reading,
            paragraphs=[
                b
                for b in page.paragraphs
                if b.address and not Kind.holds_no_prose(b.kind)
            ],
        )

    def serialize(self) -> dict:
        """This page as a binder carries it -- only the places it kept."""
        return {
            "path": self.path,
            "sha": self.sha,
            "reading": context_to_wire(self.reading),
            "rows": [_place(b) for b in self.paragraphs],
        }

    @classmethod
    def deserialize(
        cls, where: str, data: object
    ) -> "tuple[RedactedPage | None, list[str]]":
        """One page of a binder, checked, with its paragraphs rebuilt.

        ! EVERY BAD PLACE IS REPORTED, not the first: a page handed back with
        two malformed places is two things to fix.

        Returns:
            `(RedactedPage, [])` or `(None, [messages])`.
        """
        if not isinstance(data, dict):
            return None, [f"{where}: a JSON {type(data).__name__}, not a page"]
        checked: dict = data
        path = checked.get("path")
        if not isinstance(path, str) or not path.strip():
            return None, [f"{where}: a page needs the `path` of the file it holds"]
        raw = checked.get("rows", [])
        if not isinstance(raw, list):
            kind = type(raw).__name__
            return None, [f"{where}: {path}: `rows` is a JSON {kind}, not a list"]
        paragraphs: list[Paragraph] = []
        problems: list[str] = []
        for n, one in enumerate(raw):
            place, why = _checked_place(f"{where}: {path} row {n}", one)
            if place is None:
                problems += why
            else:
                paragraphs.append(_paragraph(place, path))
        if problems:
            return None, problems
        reading, why = context_from_wire(f"{where}: {path}", checked.get("reading"))
        if reading is None:
            return None, why
        # ! AN ABSENT OR NULL `sha` IS ADMITTED AS "". `.get("sha", "")` defaults
        # only when the key is ABSENT, so a `"sha": null` arrives PRESENT and
        # holding None, and `str(None)` is the four-character word "None".
        raw_sha = checked.get("sha")
        return (
            cls(
                path=path,
                sha=raw_sha if isinstance(raw_sha, str) else "",
                paragraphs=paragraphs,
                reading=reading,
            ),
            [],
        )


def _checked_place(where: str, data: object) -> tuple[dict | None, list[str]]:
    """One place off the wire, or every rule it breaks.

    !! THE `cue` IS WHAT MAKES A PLACE ADDRESSABLE, so one without it is refused
    rather than folded to `""`. `address_for(path, "")` answers `""`, which is a
    place that names nowhere reaching a reviewer as a question about nothing.
    """
    if not isinstance(data, dict):
        return None, [f"{where}: a JSON {type(data).__name__}, not a row"]
    checked: dict = data
    cue_text = checked.get("cue")
    if not isinstance(cue_text, str) or not cue_text.strip():
        return None, [f"{where}: a row needs the `cue` of the place it holds"]
    problems: list[str] = []
    for name in ("anchor", "raw_text"):
        if not isinstance(checked.get(name), str):
            problems.append(f"{where}: {cue_text} needs a `{name}` string")
    for name in ("original_start", "original_end"):
        # ! `bool` IS AN `int` IN PYTHON and is refused on purpose: a JSON
        # `true` in a line number is a malformed artifact, not a line.
        # ! `None` IS ADMITTED -- an EMPTY place stands on no lines, and a
        # `Page` written with `absent=True` carries exactly that.
        value = checked.get(name)
        wrong = not isinstance(value, int) or isinstance(value, bool)
        if value is not None and wrong:
            problems.append(
                f"{where}: {cue_text} needs an `{name}` line number or null"
            )
    if problems:
        return None, problems
    return checked, []


def attach(paragraph: dict, cues: "Cues") -> str:
    """Which place this paragraph occupies -- the cue, without the path.

    !! THE PARAGRAPH DOES NOT PRODUCE THE ADDRESS; IT IS TIED TO ONE. `cue`
    emitted every place before any prose was looked at, so this only asks which
    of them this prose is sitting in. Reversed -- a paragraph computing its own
    cue -- is how a place could exist only when prose happened to fill it.

    ! TWO FACTS DECIDE IT, and neither is inferred from the kind alone: a
    paragraph in the `c` SERIES sits beside code and takes that line's place,
    and everything else holds a gap and takes the `b` for it. A paragraph that
    documents something never reaches here: it is `Kind.DOCSTRING`, and
    `page_for` gives it the `a` of the line its `declares_line` names.

    Args:
        paragraph: `vars()` of one paragraph `page_for` is building.
        cues: `cue` over that paragraph's file.

    Returns:
        The cue, or "" when the paragraph states no position to tie it to.
    """
    if Series.of_kind(str(paragraph.get("kind", ""))) is Series.ON:
        start = paragraph.get("start")
        return cues.beside(start) if isinstance(start, int) else ""
    at = paragraph.get("original_start")
    return cues.above(at) if isinstance(at, int) else ""


def empty_places(
    text: str, cues: Cues, occupied: set[str]
) -> list[Paragraph] | ReadFailure:
    """A paragraph for every place `cue` emitted that no prose fills.

    ! `cue` already emitted every place and said where each sits. This asks
    only which of them prose is sitting in, and gives the rest a paragraph.

    An empty place adds no line to the text: an `undocumented` or `dark-matter`
    place stands on none, a `margin` on its own code line, and an `interval`
    provisionally on its gap's lines -- so emitting one cannot move a code line
    or renumber anything below it.

    Args:
        text: the page's source.
        cues: every place on the page.
        occupied: the cues that prose already sits in.

    Returns:
        The empty paragraphs, in no particular order -- the caller sorts --
        or a `ReadFailure` when a `c` has no line or a series has no branch.
    """
    lines = constants.text_lines(text)
    last = len(lines)
    out: list[Paragraph] = []
    for cue_name, anchor in cues.places.items():
        if cue_name in occupied:
            continue
        if cue_name.startswith(DECLARED):
            # ! A DECLARATION WITH NO DOCSTRING. It occupies NO LINE, because the
            # prose is not written yet.
            #
            # !! So its original lines are None, not `insert..insert-1`. Where
            # the prose would go is the `DocPlace` the reader hands to `cue`,
            # and is not this field's to say -- an empty slice standing in for
            # a position teaches a reader to take these numbers for one.
            out.append(
                Paragraph(
                    path="",
                    start=0,
                    end=0,
                    kind="undocumented",
                    anchor=anchor,
                    original_start=None,
                    original_end=None,
                    address=cue_name,
                )
            )
        elif cue_name.startswith(ON):
            n = cues.anchor_line(cue_name)
            if n is None:
                # !! A `c` ANSWERS TO A LINE OF CODE BY CONSTRUCTION. The `ON`
                # series emits at code triggers and never at the `<module>` or
                # `<eof>` sentinels, which are the only triggers with no line --
                # so None here is the cues disagreeing with the page that
                # built it, and not a shape any file can produce.
                # ! IT IS NAMED RATHER THAN SKIPPED. Continuing would drop a
                # place out of the reading order, which the compositor sets
                # from, so the file would come back missing a line and every
                # gate would still be green.
                return ReadFailure(
                    (
                        ReadDiagnostic(
                            ReadStage.PLACE,
                            "unsupported-placement",
                            f"{cue_name}: a `c` place whose anchor has no line",
                        ),
                    )
                )

            # ! The room BESIDE a line of code: whatever follows the statement,
            # which is nothing unless the line ends in whitespace. The code is
            # the ANCHOR, so storing it here too would put one fact in two
            # fields.
            out.append(
                Paragraph(
                    path="",
                    start=n,
                    end=n,
                    kind="margin",
                    raw_lines=[lines[n - 1][len(anchor) :]],
                    original_start=n,
                    original_end=n,
                    anchor=anchor,
                    address=cue_name,
                )
            )
        elif cue_name.startswith(COVERS):
            # !! THE FILE'S OWN PROSE, AND IT HOLDS NO LINE WHEN IT IS EMPTY.
            # A licence header or a shebang goes at the very top, bounded by
            # nothing on either side -- so there is no gap to measure and
            # nothing to divide.
            out.append(
                Paragraph(
                    path="",
                    start=0,
                    end=0,
                    kind="dark-matter",
                    original_start=None,
                    original_end=None,
                    anchor=anchor,
                    address=cue_name,
                )
            )
        elif not cue_name.startswith(GAP):
            return ReadFailure(
                (
                    ReadDiagnostic(
                        ReadStage.PLACE,
                        "unsupported-placement",
                        f"no rule for the series of {cue_name!r} -- every series in"
                        " `addresser.SERIES` needs a branch here",
                    ),
                )
            )
        else:
            previous, following = cues.gap_bounds(cue_name)
            low = previous + 1
            high = following - 1 if following else last
            # ! THE WHOLE GAP, PROVISIONALLY. `fill_the_gaps` runs after every
            # paragraph exists and is what divides a gap between the places in
            # it; deciding a share here would decide it against neighbours that
            # are still being built.
            out.append(
                Paragraph(
                    path="",
                    start=low if low <= high else 0,
                    end=high if low <= high else 0,
                    kind="interval",
                    # ! A CLOSED LIST OR None -- see `Paragraph`. `low > high`
                    # here says the gap holds no line of its own, which is not
                    # a range and is not written as one.
                    original_start=low if low <= high else None,
                    original_end=high if low <= high else None,
                    anchor=anchor,
                    address=cue_name,
                )
            )
    return out


def leading_between(
    paragraphs: list["Paragraph"], text: str, code: Collection[int]
) -> list["Paragraph"]:
    """Every blank run no paragraph holds, as LEADING -- see `Kind.LEADING`.

    !! ONE RULE FOR ALL READERS, and that is the point of it being a pass rather
    than a branch inside each.

    ! THE RULE IS SUBTRACTION, so it cannot disagree with either reader about
    what prose or code is: a blank line a paragraph already holds is INSIDE it
    and stays there, a line the reader gave as code is code whatever
    `str.strip` makes of it, and every other blank line is the space between
    two paragraphs.

    Args:
        paragraphs: what a reader produced, before any place is assigned.
        text: the file, read for which lines are blank.
        code: the numbers of the lines the reader gave as code.

    Returns:
        One paragraph per unheld blank run, in order.
    """
    lines = constants.text_lines(text)
    held = set(code)
    for b in paragraphs:
        if b.original_start:
            held.update(
                range(b.original_start, (b.original_end or b.original_start) + 1)
            )
    out: list[Paragraph] = []
    run: list[int] = []
    for n, line in enumerate(constants.scan_lines(text), 1):
        if not line.strip() and n not in held:
            run.append(n)
            continue
        if run:
            out.append(_leading(paragraphs, lines, run))
            run = []
    if run:
        out.append(_leading(paragraphs, lines, run))
    return out


def _leading(
    paragraphs: list["Paragraph"], lines: list[str], run: list[int]
) -> "Paragraph":
    """One blank run, as a paragraph. Its anchor is EMPTY on purpose.

    ! Every other series answers to a line of code. This answers to nothing, and
    its anchors are empty by design rather than by omission.

    !! A BLANK LINE IS NOT ALWAYS AN EMPTY ONE, which is why `lines` is passed
    rather than the count. A line holding a tab or three spaces is blank to
    `str.strip` and not blank on disk, and `raw_lines` keeps what is on disk.
    """
    return Paragraph(
        path=paragraphs[0].path if paragraphs else "",
        start=run[0],
        end=run[-1],
        kind=Kind.LEADING,
        raw_lines=[lines[n - 1] for n in run],
    )


def tie_leading(paragraphs: list[Paragraph], cues: Cues) -> dict[str, str]:
    """Tie each run of leading to the place it FOLLOWS.

    !! LEADING IS AN EDGE, AND AN EDGE BELONGS TO THE PLACE BEFORE IT -- so on a
    `drop` the live first key keeps its leading and the dropped one loses it.
    Every other series answers to a line of code and has a position in the
    walk's reading order; a run of blanks answers to neither, so it is filed
    under the place it comes after -- `f0 -> d0` reads as *the space below the
    file's matter*.

    !! ONE KEY, NOT A PAIR. A key naming the place AFTER the run goes stale on a
    drop: dropping `P` between X and Y leaves `(X, P)` alive and sets it between
    X and **Y**, so the stored pair would name a place it no longer separates.

    ! WHICH IS WHY `cue` DOES NOT EMIT ONE. `cue` runs before any prose
    is read and leading exists only where a read found a blank run, so the
    walk cannot know a `d` is there. An edge needs no position in `cue`'s
    list, so it does not have to.

    ! A RUN ABOVE EVERYTHING FOLLOWS THE FILE'S HEAD, and is tied under the first
    place `cue` emitted -- `f0`. Where that place holds lines the run is above
    it, and `f0`'s edge is the run below it, so the run is tied under `""`,
    the key before the first place. `""` also serves a `Cues` with no places.

    Args:
        paragraphs: every paragraph on the page, addressed.
        cues: `cue`'s places, to name what sits before each run.

    Returns:
        The edge map: the cue a run of leading follows -> its own cue. An
        absent key means that place is followed by no blank line.
    """
    edges: dict[str, str] = {}
    # ! The places that HOLD LINES, in the order they hold them -- the sequence
    # a run of leading falls between. Read from the original text, which is what
    # this pass is entitled to: it is establishing the edges ONCE, at build.
    set_places = sorted(
        (b for b in paragraphs if b.original_start and b.kind != Kind.LEADING),
        key=lambda b: b.original_start or 0,
    )
    ended_at = {
        b.address.split("@")[-1]: b.original_end or 0 for b in set_places if b.address
    }
    # !! THE HEAD OF THE FILE IS A PLACE, NOT AN ABSENCE: `cue` emits `f0` at
    # the MODULE on EVERY file, filled or not.
    head = cues.reading[0] if cues.reading else ""
    held_head = bool(set_places) and set_places[0].address.endswith(f"@{head}")
    for b in sorted(paragraphs, key=lambda b: b.original_start or 0):
        if b.kind != Kind.LEADING or not b.symbol:
            continue
        start = b.original_start or 0
        # !! IT IS THE LAST PLACE THAT HELD LINES, never merely the last place
        # SEEN. The last place seen below a docstring is the EMPTY gap under it,
        # and tying the space to that gap would set an `add` into it ABOVE the
        # blank line and away from the code it documents.
        before = "" if held_head else head
        for other in set_places:
            if (other.original_end or 0) >= start:
                continue
            if not before or (other.original_end or 0) >= (ended_at.get(before, -1)):
                before = other.address.split("@")[-1]
        edges[before] = b.symbol
    return edges


def _coalesce_split_comments(paragraphs: list[Paragraph]) -> list[Paragraph]:
    """Merge comment runs in one `b` gap when only docstrings and leading split them.

    A docstring inside a declaration emits no `b` trigger, so comments directly
    above and below it attach to the same `b` address. Combining them into one
    spanning `Paragraph` lets `held_twice` keep refusing genuine duplicate
    paragraphs while `fill_the_gaps` cuts the `b` to its non-contiguous free
    lines.
    """
    by_address: dict[str, list[Paragraph]] = {}
    for b in paragraphs:
        if (
            b.kind == Kind.COMMENT
            and b.address
            and cue_of(b.address).series == GAP
            and b.original_start is not None
            and b.original_end is not None
        ):
            by_address.setdefault(b.address, []).append(b)
    if not any(len(group) > 1 for group in by_address.values()):
        return paragraphs
    doc_lines = {
        n
        for p in paragraphs
        if p.kind == Kind.DOCSTRING
        and p.original_start is not None
        and p.original_end is not None
        for n in range(p.original_start, p.original_end + 1)
    }
    separator_lines = doc_lines | {
        n
        for p in paragraphs
        if p.kind == Kind.LEADING
        and p.original_start is not None
        and p.original_end is not None
        for n in range(p.original_start, p.original_end + 1)
    }
    dropped: set[int] = set()
    for group in by_address.values():
        if len(group) < 2:
            continue
        ordered = sorted(
            group, key=lambda p: (p.original_start or 0, p.original_end or 0)
        )
        can_merge = True
        for prev, nxt in pairwise(ordered):
            assert prev.original_end is not None and nxt.original_start is not None
            if prev.original_end >= nxt.original_start:
                can_merge = False
                break
            between = range(prev.original_end + 1, nxt.original_start)
            if not any(n in doc_lines for n in between) or not all(
                n in separator_lines for n in between
            ):
                can_merge = False
                break
        if not can_merge:
            continue
        first = ordered[0]
        first.start = min(p.start for p in ordered)
        first.end = max(p.end for p in ordered)
        first.original_start = min(
            p.original_start for p in ordered if p.original_start is not None
        )
        first.original_end = max(
            p.original_end for p in ordered if p.original_end is not None
        )
        for other in ordered[1:]:
            dropped.add(id(other))
    if not dropped:
        return paragraphs
    return [b for b in paragraphs if id(b) not in dropped]


def held_twice(paragraphs: list[Paragraph]) -> ReadFailure | None:
    """A `ReadFailure` naming the first address two paragraphs hold, or None.

    ! EACH `a`, `c` AND `f` PLACE HOLDS ONE PARAGRAPH, and each gap's `b` holds
    one. The compositor sets one paragraph per address, so a second paragraph at
    the same address would be dropped without a word -- and a paragraph a reader
    mis-cut can take code lines with it. An empty place counts: it is a
    paragraph, and it shares an address with no filled one.

    A leading run has no address and is not asked.
    """
    seen: dict[str, Paragraph] = {}
    for b in paragraphs:
        if not b.address:
            continue
        first = seen.setdefault(b.address, b)
        if first is b:
            continue
        return ReadFailure(
            (
                ReadDiagnostic(
                    ReadStage.PLACE,
                    "address-held-twice",
                    f"{b.address} is held by the paragraph on {_span_of(first)}"
                    f" and the paragraph on {_span_of(b)}",
                ),
            )
        )
    return None


def _span_of(paragraph: Paragraph) -> str:
    """The lines a paragraph stands on, as a diagnostic words them."""
    if paragraph.original_start is None or paragraph.original_end is None:
        return "no lines"
    return f"lines {paragraph.original_start}-{paragraph.original_end}"


def page_for(
    path: Path,
    text: str,
    rel: str | None = None,
    *,
    sha: str,
    reading: ReadingContext,
    newline: str = "\n",
    registry: LanguageRegistry = INSTALLED_REGISTRY,
) -> Page | ReadFailure:
    """Build one file's `Page`, or the `ReadFailure` that stopped it.

    Reads the file, addresses every paragraph and empty place, refuses the page
    when two paragraphs hold one address, divides the gaps and ties the leading.

    The page's `text` is the read's, which differs from the `text` passed in
    where a docstring shared its line with code; `sha` is stored as given, so it
    is of the source before that break.
    """
    result = read_source(path, text, registry=registry, newline=newline)
    if isinstance(result, ReadFailure):
        return result
    # The read may have broken a docstring's shared line; the page is that text.
    text = result.source.text
    got = result.paragraphs(path)
    if isinstance(got, ReadFailure):
        return got
    code_lines = result.code_lines()
    got.extend(leading_between(got, text, [line.line for line in code_lines]))
    edges: dict[str, str] = {}
    cues = cue(code_lines)
    here = rel if rel is not None else path.as_posix()
    files = cues.file_places()
    last_line = len(constants.text_lines(text))
    leads = iter(range(10**9))
    for b in sorted(got, key=lambda b: b.original_start or 0):
        if b.kind == Kind.LEADING:
            b.symbol = f"{LEAD}{next(leads)}"
            b.address = ""
            continue
        if b.kind == Kind.MATTER:
            # Back matter reaches the last line. Front matter opens line 1, or
            # sits above the module's docstring, below a blank opening line.
            opens = b.original_start == 1 or b.original_end != last_line
            place = files[0] if opens else files[-1]
        elif b.kind == Kind.DOCSTRING:
            # Documentation takes the `a` of the line its reader named; None is
            # the module's, at `a0`. A line that declares nothing is a reader bug.
            place = cues.documents(b.declares_line)
            if not place:
                return ReadFailure(
                    (
                        ReadDiagnostic(
                            ReadStage.PLACE,
                            "documentation-declares-nothing",
                            f"{here}:{b.start}: documentation names line"
                            f" {b.declares_line}, which declares nothing documentable",
                        ),
                    )
                )
        else:
            place = attach(vars(b), cues)
            if not place:
                # A paragraph the reader placed where the addresser has no
                # place is a reader bug; an empty address names nowhere.
                return ReadFailure(
                    (
                        ReadDiagnostic(
                            ReadStage.PLACE,
                            "paragraph-has-no-place",
                            f"{here}:{b.start}: a {b.kind} paragraph sits in no"
                            " place the addresser emitted",
                        ),
                    )
                )
        b.address = address_for(here, place)
        b.anchor = cues.anchor_of(place, b.anchor)
    occupied = {b.address.split("@")[-1] for b in got if "@" in b.address}
    empty_paragraphs = empty_places(text, cues, occupied)
    if isinstance(empty_paragraphs, ReadFailure):
        return empty_paragraphs
    for empty in empty_paragraphs:
        empty.address = address_for(here, empty.address)
        got.append(empty)
    got = _coalesce_split_comments(got)
    shared = held_twice(got)
    if shared is not None:
        return shared
    for b in got:
        place_name = b.address.split("@")[-1]
        b.anchor_line = cues.anchor_line(place_name) if place_name else None
        b.anchor_num = cues.anchor_num(place_name) if place_name else NO_ANCHOR
    fill_the_gaps(text, got, cues)
    edges = tie_leading(got, cues)

    where = rel if rel is not None else path.as_posix()
    for b in got:
        b.path = where
    return Page(
        path=rel if rel is not None else path.as_posix(),
        text=text,
        sha=sha,
        reading=reading,
        paragraphs=sorted(got, key=lambda b: (b.start, b.end)),
        cues=cues,
        read=result,
        leading=edges,
        newline=newline,
    )


def fill_the_gaps(text: str, paragraphs: list[Paragraph], cues: Cues) -> None:
    """Give every line of a gap to the paragraph it belongs to, blanks included.

    Every line of a gap is held by a paragraph. A paragraph addressed only
    by the lines its prose occupies leaves a blank line beside it belonging to
    nothing, and a reviewer asking which place holds one gets no answer at all.

    A paragraph runs to the next paragraph, or to the end of its gap. A blank
    line no prose holds is already a run of leading, which owns its lines
    exactly, so a `b` is given only the gap's lines no other paragraph holds.

    !! IT MOVES THE ORIGINAL RANGE WITH IT, and `raw_lines` with that. With the
    two ranges disagreeing, a blank line is addressed by a paragraph and covered
    by none, so the invariant holds on one range and not the other.

    ! THE OBJECTION IT OVERRIDES, kept because it is real: widening the original
    range lets a `change` swallow the blank line that separates a comment run
    from the code beneath it. Whether a blank still belongs is
    `compositor.set_page`'s question, which is why the lines must be MARKED even
    though writing them verbatim would be wrong.

    !! AN `a` IS NOT WIDENED. A declaration's documentation has none of that
    flexibility: its lines are the docstring's and a blank beside it belongs to
    the gap.

    Args:
        text: the page's source.
        paragraphs: every paragraph on the page, addressed; the `b`s are recut
            in place.
        cues: the page's places. A gap's edges are the code lines `cue`
            walked, read off its triggers, so the gaps divided here are the
            gaps `cue` addressed.
    """
    source = constants.text_lines(text)
    last = len(source)
    edges = [0, *(n for n in cues.triggers if isinstance(n, int)), last + 1]

    # !! EVERY OTHER SERIES OWNS ITS LINES EXACTLY, AND `b` TAKES WHAT IS LEFT.
    #
    # ! `f` IS IN THAT LIST BECAUSE IT IS A SERIES, not because it is front
    # matter. `b` owns every line that is not another series' lines, and that
    # rule stays true without a clause naming front matter only because front
    # matter has a series of its own -- otherwise it is the one paragraph whose
    # cue disagrees with the gap it sits in, and a licence header reads as an
    # `interval`.
    #
    # !! LEADING IS IN THAT LIST BY ITS SYMBOL, not by an address, because it
    # HAS none -- see `addresser.SERIES`. It owns its lines exactly for the same
    # reason an `a` does: a read found them and said which they are. ! Read
    # from `address` alone a `d` answers "", and the gap would take the blank
    # lines a run of leading already holds -- setting them TWICE.
    exact: set[int] = set()
    for b in paragraphs:
        series = (b.address.split("@")[-1] or b.symbol)[:1]
        # ! BOTH ENDS ARE TESTED because both are `int | None` and they are set
        # as a PAIR -- a paragraph that holds lines holds both, one that holds
        # none holds neither. Testing the start alone narrowed half the range
        # and left the other half to fail on `None + 1`.
        if series and series != GAP and b.original_start and b.original_end:
            exact.update(range(b.original_start, b.original_end + 1))

    def recut(b: Paragraph, mine: set[int] | None = None) -> None:
        """Give this paragraph its share of the gap, on both ranges.

        !! A `b` TAKES THE FREE LINES AND ONLY THOSE. When its free lines are
        not contiguous its span runs over the paragraph sitting inside it, so
        slicing the span whole would set that paragraph twice.
        """
        if b.end >= b.start >= 1:
            b.original_start, b.original_end = b.start, b.end
            # ! `raw_lines` is what `compositor.set_page` SETS, over exactly
            # this range.
            own = [n for n in range(b.start, b.end + 1) if mine is None or n in mine]
            b.raw_lines = [source[n - 1] for n in own]
        else:
            # ! NO LINE CARRIES THIS PLACE, and that is the whole
            # answer. Where prose would GO is not recorded: a record
            # names the PLACE and says what changes in it.
            b.original_start = b.original_end = None
            b.raw_lines = []

    for prev, nxt in pairwise(edges):
        lo, hi = prev + 1, min(nxt - 1, last)
        if lo > hi:
            continue
        free = [n for n in range(lo, hi + 1) if n not in exact]
        # ! ONLY THE `b`s SHARE IT. An `a` in this gap keeps the lines it has --
        # it has none of the flexibility a `b` has.
        here = sorted(
            (
                b
                for b in paragraphs
                if b.start >= 1
                and lo <= b.start <= hi
                and b.address.split("@")[-1][:1] == GAP
            ),
            key=lambda b: b.start,
        )
        if not here:
            continue
        if not free:
            # ! Every line here is spoken for, so each `b` holds NONE. `0/0` is
            # how the addressing range spells "occupies nothing" and `None` is
            # how the original lines do -- no line is in this place.
            for b in here:
                b.start, b.end = 0, 0
                recut(b)
            continue
        here[0].start = free[0]
        for a, nxt_b in zip(here, here[1:], strict=False):
            a.end = nxt_b.start - 1
        here[-1].end = free[-1]
        owned = set(free)
        for b in here:
            recut(b, owned)
