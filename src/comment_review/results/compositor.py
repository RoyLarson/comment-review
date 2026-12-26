"""Sets a page as text, in memory, top to bottom.

!! A compositor sets type. Two roles, two sets of rules:
the galley rules on what a paragraph should say, and this puts the page
together.

!! It sets from the reading order of the cues and knows no line numbers. A page
is its places in sequence; `Cues.reading` is that sequence, recorded by the walk
that emitted them. ! A paragraph's stored line numbers are not a position this
step may trust: a paragraph that grows moves every line below it.

!! Nothing here touches the filesystem. `set_page()` emits the whole page as
text in memory, and `flows.proof_setter` writes it through
`machine.repo.write_raw` into a file of its own so a reviewer or the author can
compare it against the original.

!! And the round trip is a test.
For a supplied, unchanged page, `set_page(page) == page.text`, byte for byte,
except where it normalises a comment between a declaration and the docstring
inside it (see `_set`).
! The code proof answers a different question: `reading.proof`, asked by
`flows.prove_unchanged`, says whether the executable code survived an edit,
not whether the model of a page is lossless.

`spans` reports the lines each place holding prose was set on, which
`flows.proof_setter._reread` reads the draft back against.

Every place has an anchor; only a `c` place's anchor is part of what is set:

    a `c` place    is set as its line of code with its prose beside it, the
                   two concatenated. A comment opened there can close on a
                   later line, which is set verbatim because no code sits on
                   it.
    `a`, `b`, `f`  are set as their prose alone. An empty one sets no line.

! The line ending is a fact about the file, not about its paragraphs, and it is
read from `page.newline`, which the read decided before the page was built.
The two other facts no paragraph holds come from `page.text`: whether the file
has text at all, and whether it ends on a line break. Nothing here guesses a
line ending from paragraph text or from `page.text`.
"""

from collections.abc import Mapping, Sequence
from typing import Protocol

from comment_review import constants, exceptions
from comment_review.reading.addresser import COVERS, GAP, ON, Cues, cue_of
from comment_review.reading.paragraph import Paragraph
from comment_review.reading.series import Kind


class CompositorPage(Protocol):
    """The page attributes read when setting text and computing spans."""

    @property
    def path(self) -> str:
        """The repository-relative path of the page."""
        ...

    @property
    def text(self) -> str:
        """The page's original text."""
        ...

    @property
    def newline(self) -> str:
        """The decided line ending for the page."""
        ...

    @property
    def leading(self) -> Mapping[str, str]:
        """Mapping from a preceding cue to the leading run symbol after it."""
        ...

    @property
    def paragraphs(self) -> Sequence[Paragraph]:
        """The paragraphs carried by the page."""
        ...

    @property
    def cues(self) -> Cues:
        """The page's cue table and reading order."""
        ...


def _held(page: CompositorPage) -> dict[str, list[str]]:
    """The lines each place holds, by cue -- and each `d` by its symbol.

    ! Empty places hold none.

    !! Leading is keyed by its symbol because it has no address. It is not a
    place -- see `addresser.SERIES` -- so it never appears in the reading order
    and is reached only through `page.leading`, which names it by that symbol.
    """
    out: dict[str, list[str]] = {}
    for paragraph in page.paragraphs:
        # !! Asked, not split. `galley.reset` keys a place by `cue_of`, so this
        # does too: `cue_of("b3")` answers `""`, because an address is `path@cue`
        # and a bare cue is not one, where `"b3".split("@")[-1]` answers `"b3"`.
        # !! Branched on the address, not on the blank that came back. A `d` is
        # walked but has no address, so it is keyed by its symbol and never passed
        # through the address reader.
        cue = cue_of(paragraph.address).cue if paragraph.address else paragraph.symbol
        if cue:
            out[cue] = list(paragraph.raw_lines)
    return out


def set_page(page: CompositorPage, newline: str | None = None) -> str:
    """This page, set as the text of a file -- see `_set`."""
    return _set(page, newline)[0]


def spans(page: CompositorPage) -> dict[str, tuple[int, int]]:
    """The lines each place holding prose is set on, by cue, first and last.

    Both ends are inclusive and count from 1. A place that sets no prose has no
    entry. These say where the text was written and nothing about what a reader
    finds there, which is `flows.proof_setter._reread`'s question.
    """
    return _set(page, None)[1]


def _set(
    page: CompositorPage, newline: str | None
) -> tuple[str, dict[str, tuple[int, int]]]:
    """This page as text, with the lines each place holding prose is set on.

    !! It walks the reading order and asks each place what it holds. That is the
    whole algorithm, and it is why an edit needs no arithmetic: a paragraph that
    grows from one line to four just hands back four lines, and every place after
    it is set where it always was -- next.

    !! The series order is fixed and an `a` comes before the `b` below its
    declaration, which is lossy on one shape. A comment between a declaration and
    the docstring inside it comes back below that docstring, and no line is lost
    or invented. `flows.proof_setter._reread` expects the file's order, so an
    alteration on such a page is refused.

    Args:
        page: the page to set. Its cues states the order.
        newline: the ending each line takes. `None` uses `page.newline`, the
            ending decided when the file was read.

    Returns:
        `(the file's text, cue -> (first line, last line))`.

    Raises:
        Refused: the page has no places over a file with text -- its source
            was never read, and setting it would empty the file.
    """
    ending = newline if newline is not None else page.newline
    held = _held(page)
    mark = constants.mark_of(page.text)
    if mark:
        _take_mark(page, held)
    out: list[str] = []
    lines_of: dict[str, tuple[int, int]] = {}
    # !! Leading is set between two places, not at one. It is an edge -- see
    # `page.leading` -- so the walk hands over a sequence of places and the
    # space between each adjacent pair is looked up as it is reached. An absent
    # key means those two places sit against each other.
    #
    # A run above everything is keyed under `f0`, the first place `cue` emits,
    # while `f0` holds no lines. Above a filled `f0`, and for a `Cues` with no
    # places, it is keyed under `""`, which is `previous` at the first place --
    # see `tie_leading`. An edge belongs to the place before it, which is what
    # it is keyed by. When a
    # paragraph goes away the place before it keeps its leading and the dropped
    # place's is not set; no key changes.
    #
    # The lookup is the base rule, and each direction adds one check to it. Drop
    # `P` between X and Y: `P` sets nothing but still becomes `previous`, and
    # because it is in `vacated` the edge it owned is not set -- so what
    # separates X from Y is X's own edge, set before `P`. Add `N` between X and
    # Y: X's edge is set before `N`, and where X owns none and `N` is a `b`
    # before any non-matter place has set lines, `adding_a_gap` supplies one
    # (while a closing `b` beyond the last code line takes a trailing blank);
    # `N` owns no edge, so it sits directly against Y.
    #
    # ! That is the shape real code has: a `b` holding prose sits straight on the
    # code it documents, so a new comment set with no leading before its `c` is
    # the common case, not a compromise.
    #
    # The survivor needs no new key, which is why this is a lookup and not a
    # rewrite. Dropping `P` between X and Y leaves X's edge keyed on X, and this
    # loop sets it where it always was -- the new adjacency, reached without
    # computing anything, because the key that finds it never mentioned `P`.
    edges = page.leading
    # !! Which places were empty when the page was read. `galley.reset` fills
    # `raw_lines` and leaves the kind saying absence, so a place holding prose
    # under an absent kind is one an `add` just filled -- which is the only case
    # the leading rule below may fire on.
    #
    # ! The edge alone does not say it. Keying the rule on "no leading was looked
    # up" would fire on a modify and on an unedited compose too, because a `b`
    # sitting flush against its code owns no leading either.
    absent = {
        cue_of(b.address).cue
        for b in page.paragraphs
        if b.address and Kind.occupies_no_lines(b.kind)
    }
    # Which places once held prose and hold none now -- the mirror of
    # `absent` above, for the drop side of the leading rule. `galley.reset`
    # empties the paragraph and leaves its `d` alone, so a place whose kind
    # still says prose belongs and whose `raw_lines` are empty is one a
    # `drop` just vacated -- which is the only case the rule below may fire
    # on.
    #
    # `ON` is excluded. A `c` sets its line of code whether or not
    # anything sits beside it, so a comment leaving that line vacates
    # nothing the code itself did not already occupy --
    # `test_a_dropped_c_does_not_lose_the_blank_below_its_code` holds it.
    vacated = {
        cue_of(b.address).cue
        for b in page.paragraphs
        if b.address
        and not cue_of(b.address).cue.startswith(ON)
        and not Kind.occupies_no_lines(b.kind)
        and not b.raw_lines
    }
    reading = list(page.cues.reading)
    last_code = max((i for i, c in enumerate(reading) if c.startswith(ON)), default=-1)
    previous = ""
    closing_gap = False
    before_body = True
    # Where in `out` the leading set since the last line a place set begins,
    # or None when none has been; and whether a vacated place has been passed
    # since it began. Leading that only a vacated place kept from the head or
    # the foot of the file is not set.
    pending: int | None = None
    vacated_since = False
    for at, cue in enumerate(reading):
        prose = held.get(cue, [])
        # ! Asked of the cue directly. `series_of` reads a paragraph's address
        # and returns its cue's first character, so building one here to take
        # that character back off is the same test twice -- and it is spelled the
        # direct way in `binder/page.py` too.
        beside_code = cue.startswith(ON)
        # ! The edge is looked up before the place is set, so it lands between
        # what came before and what comes next. A place that sets nothing
        # contributes no lines, so the space still falls exactly where it did.
        #
        # !! A place is inviolable -- it never disappears. An emptied place still
        # holds its position; whether it still owns the space below it is what
        # `vacated` answers.
        #
        # And the call is this loop's: a fence is a property of the page being
        # laid out, so it is asked here and not by the edit that touched the
        # place. The question is the place's state -- a kind that says prose
        # belongs, and no lines held -- which is what `vacated` reads.
        edge = [] if previous in vacated else held.get(edges.get(previous, ""), [])
        if edge and pending is None:
            pending = len(out)
        out.extend(edge)
        # !! A `b` added before any non-matter place has set lines takes a
        # leading blank when no edge already separates it from the head: front
        # matter and the first gap both sit above the module docstring and the
        # first statement, so a comment set at line 1 or flush under an `f0`
        # re-reads as front matter and the `b` loses its address -- see
        # `Kind.MATTER`. Once any `a`, `b`, or `c` place sets lines, no later
        # `b` can re-read as front matter, so interior gaps sit without a
        # leading blank.
        #
        # ! A `b0` added to a file with no front matter or module docstring
        # opens with a blank line, which a formatter such as ruff or black
        # removes. Suppressing it there leaves `b0` re-reading as `f0` -- the
        # defect this rule exists to close.
        adding_a_gap = bool(prose) and cue.startswith(GAP) and cue in absent
        if adding_a_gap and pending is None and before_body:
            out.append("")
        # !! And at the foot it goes on the other side -- the head's rule in
        # reverse. Matter is the run that starts on line 1 or ends on the last
        # one, so what pushes a gap out of it is a blank before at the head and a
        # blank after at the foot.
        # ! `...return y\n# ADDED\n` and
        # `...return y\n\n# ADDED\n` both re-read at `f1`;
        # `...return y\n# ADDED\n\n` re-reads at the closing gap, so a leading
        # before the closing gap moves nothing.
        #
        # ! Owed until the prose is set, which is why it is held rather than
        # written here -- the blank belongs below the paragraph.
        trailing = adding_a_gap and at > last_code and not edges.get(cue)

        # !! Every place advances `previous`, including one that sets nothing, and
        # that is what makes this walk exact. An empty place is still a place --
        # it is a position an instruction can cite -- so skipping it here would
        # make this list disagree with the one `tie_leading` walks.
        previous = cue
        if cue in vacated and pending is not None:
            vacated_since = True
        # ! A `c` is never empty in this sense -- it sets its line of code
        # whether or not anything sits beside it.
        if not prose and not beside_code:
            continue
        if not cue.startswith(COVERS):
            before_body = False
        if pending == 0 and vacated_since:
            del out[:]
        pending, vacated_since = None, False
        closing_gap = False
        if prose:
            lines_of[cue] = (len(out) + 1, len(out) + len(prose))
        if beside_code:
            # A `c`'s first line is the code and the room together; a comment
            # opened in that room and closed on a later line owns those lines
            # outright, because no code is on them.
            code = page.cues.anchor_of(cue)
            # Only the code on line 1 carries the mark.
            if mark and page.cues.anchor_line(cue) == 1:
                code = constants.without_mark(code)
            out.append(f"{code}{prose[0] if prose else ''}")
            out.extend(prose[1:])
            continue
        out.extend(prose)
        if trailing:
            out.append("")
            closing_gap = True
    # ! The closing edge. A file ending in blank lines has leading below its last
    # place, which the loop cannot reach -- it sets the space before each place,
    # so the last place's own edge is still owed when the walk runs out.
    if previous in vacated or (pending is not None and vacated_since):
        del out[len(out) if pending is None else pending :]
    else:
        out.extend(held.get(edges.get(previous, ""), []))
    if not page.cues.reading and page.text:
        # !! A page with no places over a file with text is not an empty page --
        # it is a page that was never built, and setting it would empty the file.
        # `page_for` returns a `ReadFailure` rather than a page when a reader
        # refuses the source, so a page reaching here with no `reading` was built
        # some other way, and every line of its file is unaccounted for.
        #
        # ! Refusing is the only safe answer. `flows.proof_setter` writes what
        # this returns, and an empty draft approved by anyone not reading the
        # diff is a deleted file.
        raise exceptions.Refused(
            f"{page.path}: the page has no places -- its source was never read"
        )
    if not out:
        # !! An empty page is empty text, plus the mark -- and returning
        # `page.text` here is how this whole instrument would come to lie. A model
        # that had lost every line would set the original file back and the
        # identity would pass over the top of it. The mark is the file's encoding,
        # not a line of it, so it is all that remains.
        return mark, lines_of
    out[0] = mark + out[0]
    # A closing-gap insertion, or text ending in a blank, needs a physical blank
    # below its prose, whether or not the file ended on a line break. A file
    # that was empty has no ending of its own, and its last line takes one.
    held_blank = not out[-1]
    was_empty = not page.text[len(mark) :]
    ended = page.text.endswith(("\n", "\r"))
    tail = ending if closing_gap or held_blank or was_empty or ended else ""
    return ending.join(out) + tail, lines_of


def _take_mark(page: CompositorPage, held: dict[str, list[str]]) -> None:
    """Remove the byte-order mark from the paragraph that starts on line 1.

    A paragraph or code line carries the mark as line 1 had it, and `_set` sets
    the mark once, ahead of the first line it writes. Only line 1 owns the mark:
    a paragraph starting later, or a code line other than line 1, keeps any
    mark it holds, since that is text inside a literal.
    """
    for paragraph in page.paragraphs:
        if paragraph.start == 1:
            # Keyed as `_held` keys it: a leading run has no address.
            cue = (
                cue_of(paragraph.address).cue if paragraph.address else paragraph.symbol
            )
            lines = held.get(cue)
            if lines:
                lines[0] = constants.without_mark(lines[0])
