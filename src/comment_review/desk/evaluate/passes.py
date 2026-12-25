"""The three passes over a place, run after each move's placement is decided.

`decide` runs them in that order for `desk.work.fold`. `proposing` and
`composed_side` make one role's marks at a place into one side, which
`flows.fill` also asks, so `mark` refuses what the fold would.
"""

import re
from collections.abc import Callable
from pathlib import Path
from typing import assert_never

from comment_review import constants
from comment_review.desk.answers.table import (
    ANSWERS,
    SideAnswerRow,
    SideEffect,
    asks_human,
)
from comment_review.desk.dispositions.table import DISPOSITIONS
from comment_review.desk.evaluate.move import (
    cover_ends,
    decide_ends,
    hold_ends,
    keep_ends,
    keep_movers,
    placement_pass,
)
from comment_review.desk.marks.rules import comment_at
from comment_review.desk.marks.table import INSTRUCTIONS, Stance
from comment_review.desk.proof.answer import (
    AgreeAnswer,
    QueryAnswer,
    Question,
    Rewrite,
)
from comment_review.desk.proof.disposition import CHIEF, ORIGINAL
from comment_review.desk.proof.mark import MoveMark, Touch, filled
from comment_review.desk.proof.move import Move
from comment_review.desk.proof.place import Filed, Place
from comment_review.desk.proof.state import CARRIED, State
from comment_review.differences import CannotCompose, compose
from comment_review.reading.addresser import cue_of
from comment_review.reading.comment import CommentSpan, Fragment
from comment_review.reading.definitions import LanguageDefinition
from comment_review.reading.docstring import Docstring, first_literal
from comment_review.reading.language import (
    INSTALLED_REGISTRY,
    documents_in_literals,
    line_comment_marker,
)
from comment_review.reading.rust.scanner import comment_scanner
from comment_review.reading.series import Series


def proposing(filed: list[Filed]) -> list[Filed]:
    """Those of these marks whose row proposes text where they are filed.

    A `clean` and a `query` of any shape propose none: they stand beside a
    proposal and are read for their stance, never for a text.
    """
    return [
        one
        for one in filed
        if INSTRUCTIONS[one.mark.instruction].pairs(one.mark) is Stance.PROPOSES
    ]


def _named(one: Filed) -> str:
    """One mark as a reason names it -- its instruction and its own address.

    The address is the mark's own, not the place's: a mark reaching a place is
    not always addressed to it, since a move is filed at its destination under
    its origin's address, and a role fixing the pair has to find both.
    """
    return f"its {one.mark.instruction} at {one.mark.address}"


def composed_side(
    role: str, filed: list[Filed], base: str
) -> tuple[str | None, list[str]]:
    """The one text a role proposes at a place, from every mark it filed there.

    A role's own marks compose the way two roles' do. One proposing mark sets
    the side by itself. Two or more compose against the base, each keyed by the
    mark it came from. Equal edits apply once without discarding their filings;
    competing edits are refused back to the role rather than one of them
    silently standing.

    Args:
        role: whose marks these are, for the reason.
        filed: that role's proposing marks at one place, as `proposing`
            returns them. An empty list is not a caller's to pass -- a role
            with no proposal has no side.
        base: the paragraph the place was seeded with, which is what every
            side is measured against.

    Returns:
        `(the text, [])`, the text being whatever the row sets where one mark
        was filed and the composition where several were. Or
        `(None, [one "<role>: <why>" reason])` where they will not compose.
    """
    if len(filed) == 1:
        one = filed[0]
        return INSTRUCTIONS[one.mark.instruction].sets(one.mark, one.touch, base), []
    # Keyed by position, not by what `_named` calls the mark: two of a role's
    # corrections at one address are named the same, and one key would drop
    # one of them into the other and compose a pair with itself.
    texts: dict[str, str] = {}
    for i, one in enumerate(filed):
        text = INSTRUCTIONS[one.mark.instruction].sets(one.mark, one.touch, base)
        texts[f"{i} {_named(one)}"] = base if text is None else text
    try:
        return compose(base, texts), []
    except CannotCompose:
        # Marks whose rows set their own `raw_text` -- each a paragraph as it
        # will read -- are all wanted, so the role is asked for one paragraph
        # holding both rather than to give one up. Not at a move's origin,
        # where the text is a remainder rather than an arrival and there is no
        # paragraph holding both.
        whole = all(
            INSTRUCTIONS[one.mark.instruction].carries_raw_text
            and one.touch is not Touch.ORIGIN
            for one in filed
        )
        ask = (
            "restate the paragraph with both texts in each original mark's raw_text;"
            " keep each move's own change, from and to"
            if whole
            else "withdraw one"
        )
        return None, [
            f"{role}: its marks here edit the same words and do not compose"
            f" -- {', '.join(_named(one) for one in filed)}; {ask}"
        ]


def sides_of(place: Place) -> tuple[dict[str, str | None], tuple[str, ...]]:
    """Role -> the one text it proposes here, and what would not compose.

    One entry per role that filed a proposing mark, whatever number of them it
    filed: a role holds one position on a place, and `composed_side` is how
    several of its marks make one. A role that proposed nothing is absent,
    which is what keeps a `clean` from reading as a proposal of the base.

    Returns:
        `(role -> its text, the reasons)`. A text is None where the row sets
        nothing there; a role whose marks would not compose is left out and
        named in the reasons instead.
    """
    sides: dict[str, str | None] = {}
    reasons: list[str] = []
    for role, filed in _by_role(place).items():
        here = proposing(filed)
        if not here:
            continue
        text, why = composed_side(role, here, place.base)
        if why:
            reasons += why
        else:
            sides[role] = text
    return sides, tuple(reasons)


def _defers(filed: list[Filed]) -> bool:
    """Whether every one of one role's marks here declines to hold a view.

    The row says so itself: a deferring `query` takes the stance of that
    name, and it is the only mark that does. A `clean` abstains from
    proposing and still holds a view -- it read the paragraph and found
    nothing to report -- so a text it has not been shown owes it a say.

    Args:
        filed: one role's marks at one place, never empty.

    Returns:
        True where the role is not waited on for its say here.
    """
    return all(
        INSTRUCTIONS[one.mark.instruction].pairs(one.mark) is Stance.DEFERS
        for one in filed
    )


def _by_role(place: Place) -> dict[str, list[Filed]]:
    """One role's marks at one place, by role."""
    out: dict[str, list[Filed]] = {}
    for one in place.filed:
        out.setdefault(one.role, []).append(one)
    return out


def _deferring(place: Place | None) -> set[str]:
    """The roles that hold no view at this place, because all their marks defer."""
    if place is None:
        return set()
    return {role for role, filed in _by_role(place).items() if _defers(filed)}


def owed_a_say(
    place: Place,
    text: str,
    sides: dict[str, str],
    turn: int = 0,
) -> tuple[str, ...]:
    """The roles that have not accepted `text`, whose say it still owes.

    A place is decided on a text only when every role that read it has proposed
    that text or answered `clean` to it. A role is owed a say unless one of
    three things is true of it:

        it filed only a query   it defers, either shape
        its side is this text   it proposed it, or its answer replaced or
                                accepted its way to it
        it answered and holds   it was asked, and withdrew or abstained; it
        no side                 has had its say and holds no position now

    Args:
        place: the place being decided, carrying its readers, what was filed
            and every turn's answers.
        text: the one text the sides have come to.
        sides: role -> the text that role proposes, as the pass holds them.
        turn: the turn being decided. Only answers up to it count: the marks
            pass decides the place as it stood before any turn, and a role
            whose answer has not been applied yet has not had its say.

    Returns:
        The roles owed a say, sorted, so two runs name them in one order.
        Empty where the text may be decided.
    """
    filed_by = _by_role(place)
    answered = {
        role for at, by_role in place.answers.items() if at <= turn for role in by_role
    }
    deferring = _deferring(place)
    out = []
    for role in set(place.readers) | set(filed_by):
        if role in deferring:
            continue
        if sides.get(role) == text:
            continue
        if role not in sides and role in answered:
            continue
        out.append(role)
    return tuple(sorted(out))


def _heard_by_another(place: Place, sides: dict[str, str]) -> bool:
    """Whether a role other than the ones holding `sides` read this place.

    A role that read it or filed at it counts, whatever it said, unless every
    mark it filed here defers: it holds no view, so it was not a second party.
    """
    readers = set(place.readers) | set(_by_role(place))
    return bool(readers - set(sides) - _deferring(place))


def _anchor_reasons(place: Place) -> list[str]:
    """One reason per role whose mark at its own address disagrees on the anchor.

    A place carries one anchor, and the write end checks it against the page's.
    Where the marks filed at their own address carry different anchors, keeping
    any one of them discards the rest unchecked, so every role holding one is
    refused, each reason naming every role's anchor. A move filed at its
    destination is not counted: its anchor is its origin's.
    """
    own = sorted(
        (one for one in place.filed if one.mark.address == place.address),
        key=lambda one: (one.role, one.mark.anchor),
    )
    if len({one.mark.anchor for one in own}) < 2:
        return []
    held = ", ".join(dict.fromkeys(f"{one.role} {one.mark.anchor!r}" for one in own))
    return [
        f"{role}: the marks at {place.address} carry differing anchors -- {held}"
        for role in dict.fromkeys(one.role for one in own)
    ]


def marks_pass(place: Place, *, downstream_readers: bool = False) -> Place:
    """The place's state from the marks filed there, and what to advise on them.

    The notes are collected first and kept whatever the state turns out to
    be: a note is something the chief is told, never a reason a place came
    to one state rather than another.
    Collected here rather than once per fold so that re-evaluating a place
    from its own record derives them again with everything else.

    Args:
        place: the place to evaluate.
        downstream_readers: when True, a lone non-drop change settles as stands.
    """
    place.notes = tuple(
        f"{one.role}: {note}"
        for one in place.filed
        for note in INSTRUCTIONS[one.mark.instruction].notes(
            one.mark, one.touch, place.base
        )
    )
    reasons = _anchor_reasons(place)
    for one in place.filed:
        row = INSTRUCTIONS[one.mark.instruction]
        if row.pairs(one.mark) is Stance.UNSETTLABLE:
            reasons.append(
                f"{one.role}: human query must be replaced before folding: "
                f"{one.mark.reason}"
            )
        reasons += [
            f"{one.role}: {why}" for why in row.reads(one.mark, one.touch, place.base)
        ]
    if reasons:
        return _set(place, State.REFUSED, reasons=tuple(reasons))
    proposals, why = sides_of(place)
    if why:
        return _set(place, State.REFUSED, reasons=why)
    sides = {
        role: text if text is not None else place.base
        for role, text in proposals.items()
    }
    return _from_sides(place, sides, downstream_readers=downstream_readers)


def answers_pass(place: Place, turn: int, *, downstream_readers: bool = False) -> Place:
    """Narrow a carried-forward place by the roles' answers at `turn`.

    A human-query answer refuses the place before any side is reduced.
    Other answers apply only to carried-forward places.

    Every admitted side effect has a case. A deferral removes the role's
    side while keeping its answer; unrelated readers still owe acceptance.

    Args:
        place: the place, carrying what the marks pass left and the answers.
        turn: which turn's answers to apply.
        downstream_readers: when True, a lone non-drop change settles as stands.
    """
    human = tuple(
        f"{role}: human query must be replaced before folding: {answer.reason}"
        for at, answers in place.answers.items()
        if at <= turn
        for role, answer in answers.items()
        if isinstance(answer, QueryAnswer) and asks_human(answer)
    )
    if human:
        return _set(
            place, State.REFUSED, reasons=tuple(dict.fromkeys((*place.reasons, *human)))
        )
    if place.state not in CARRIED:
        return place
    turn_answers = place.answers.get(turn, {})
    if not turn_answers and not place.owed:
        return place
    prior_sides = dict(place.sides)
    sides = dict(place.sides)
    for role, answer in turn_answers.items():
        row = ANSWERS.get((answer.question, answer.name))
        if row is None:
            return _set(
                place,
                State.REFUSED,
                reasons=(
                    f"{role}: {answer.name} is not an answer to {answer.question}",
                ),
            )
        if not isinstance(row, SideAnswerRow) or answer.question is Question.PLACEMENT:
            return _set(place, State.REFUSED, reasons=(f"{role}: expected a side row",))
        effect = row.effect(answer)
        if not isinstance(effect, SideEffect):
            return _set(place, State.REFUSED, reasons=(f"{role}: invalid side effect",))
        match effect:
            case SideEffect.KEEPS:
                pass
            case SideEffect.REMOVES | SideEffect.DEFERS:
                sides.pop(role, None)
            case SideEffect.REPLACES:
                if not isinstance(answer, Rewrite):
                    return _set(
                        place,
                        State.REFUSED,
                        reasons=(f"{role}: replacement requires Rewrite",),
                    )
                sides[role] = answer.change
            case SideEffect.ACCEPTS:
                if place.text is None:
                    return _set(
                        place,
                        State.REFUSED,
                        reasons=(f"{role}: acceptance requires composed text",),
                    )
                sides[role] = place.text
            case SideEffect.ADOPTS:
                if not isinstance(answer, AgreeAnswer) or not filled(answer.side):
                    return _set(
                        place,
                        State.REFUSED,
                        reasons=(f"{role}: adoption requires AgreeAnswer with side",),
                    )
                if answer.side not in prior_sides:
                    return _set(
                        place,
                        State.REFUSED,
                        reasons=(f"{role}: {answer.side!r} proposed no side here",),
                    )
                sides[role] = prior_sides[answer.side]
            case SideEffect.HUMAN_QUERY:
                return _set(
                    place,
                    State.REFUSED,
                    reasons=(
                        f"{role}: human query must be replaced before folding: "
                        f"{answer.reason}",
                    ),
                )
            case _:
                assert_never(effect)
    if not sides and any(text != place.base for text in prior_sides.values()):
        return _set(
            place,
            State.CONTESTED,
            sides=prior_sides,
            question=Question.ESCALATION,
            owed=(),
        )
    return _from_sides(place, sides, turn, downstream_readers=downstream_readers)


def dispositions_pass(place: Place) -> Place:
    """Close a place on the chief's ruling, where its row closes the place's state.

    A ruling that names the chief's own side (`CHIEF`) where its row does not
    fix that side -- every row but `recast` -- is refused by name, rather than
    reaching `row.sets` and failing to find `copy-chief` among the roles'
    proposed `sides`.
    """
    if place.disposition is None:
        return place
    row = DISPOSITIONS[place.disposition.name]
    side = place.disposition.taken_side
    if not row.can_close(place.state):
        return _set(
            place,
            State.REFUSED,
            reasons=(
                *place.reasons,
                f"{CHIEF}: {place.disposition.name} cannot close a place "
                f"that is {place.state}",
            ),
        )
    if side == CHIEF and place.disposition.default_side != CHIEF:
        return _set(
            place,
            State.REFUSED,
            reasons=(
                f"{CHIEF}: {place.disposition.name} takes a role's side or the"
                f" original; the chief's own prose is a recast",
            ),
        )
    if side not in place.sides and side not in (ORIGINAL, CHIEF):
        return _set(
            place,
            State.REFUSED,
            reasons=(f"{CHIEF}: {side!r} proposed nothing here",),
        )
    text = row.sets(place.disposition, place.base, place.sides)
    return _set(place, State.STANDS, text=text)


def decide(
    places: dict[str, Place],
    moves: "dict[str, Move] | None" = None,
    turn: int = 0,
    *,
    downstream_readers: bool = False,
) -> dict[str, Place]:
    """Every move's placement, then every place, in the one order they run in.

    A move is a placement claim decided once for the pair before either end's
    words. So each move's placement pass runs first, with the chief's placement
    ruling where there is one, and a final one takes off the filings that no
    longer stand: an agreed move stays filed at both ends, and each end is then
    decided against it as an ordinary place. Then each place's marks and
    answers, as for any one-place mark; then each agreed move refuses an end
    its mover withdrew from alone; then each move the chief took in from
    its mover decides the ends it sets, and every move not yet final holds its
    two ends `to-come`; then the chief's dispositions, which a `to-come` end
    does not take, and an agreed move's end does not take where the ruling
    puts the end back as it was.

    Args:
        places: address -> place, each from its own record. Mutated.
        moves: key -> move, from `desk.evaluate.move.moves_in`. Mutated.
            None from the tests alone; `desk.work.fold.Fold.run` passes its dict.
        turn: the turn to decide at -- every answer up to it is applied.
        downstream_readers: when True, a lone non-drop change or lone move
            settles when a later non-compaction multi-role stage reads it.

    Returns:
        `places`, decided.
    """
    moves = {} if moves is None else moves
    for move in moves.values():
        placement_pass(move, places, turn, downstream_readers=downstream_readers)
        decide_ends(move, places)
    for place in places.values():
        marks_pass(place, downstream_readers=downstream_readers)
        for t in range(1, turn + 1):
            answers_pass(place, t, downstream_readers=downstream_readers)
    for move in moves.values():
        keep_movers(move, places, turn)
        cover_ends(move, places)
        hold_ends(move, places)
    for place in places.values():
        dispositions_pass(place)
    for move in moves.values():
        keep_ends(move, places)
    return places


_WRAP_WIDTH = 88
_LITERAL_OPEN = re.compile(r"(?i)[rub]*(\"\"\"|'''|\"|')")
_DOC_STAR = re.compile(r"^\s*\*(?:[ \t]+|$)")
_SECTION_SPLIT = re.compile(r"\n\s*\n")
_STRUCTURAL_START = re.compile(r"^(?:[-*+][ \t]|\d+[.)][ \t]|>>>|\.\.\.|```|~~~|\|)")
_NAME_ENTRY = re.compile(r"^[A-Za-z_][\w.]*(?:\s*\([^)]*\))?\s*:")
_FENCE = re.compile(r"^(`{3,}|~{3,})(.*)$")


def _starts_new_run(
    has_runs: bool,
    prev_stripped: str,
    prev_verbatim: bool,
    prev_name_indent: int | None,
    in_fence: str | None,
    in_doctest: bool,
    is_verbatim: bool,
    stripped: str,
    indent: int,
) -> bool:
    """Whether `stripped` opens a new structural prose run."""
    if not has_runs or prev_stripped.endswith(":"):
        return True
    if prev_verbatim or is_verbatim or in_fence is not None or in_doctest:
        return True
    if _STRUCTURAL_START.match(stripped):
        return True
    return (
        prev_name_indent is not None
        and indent <= prev_name_indent
        and _NAME_ENTRY.match(stripped) is not None
    )


def _next_fence(in_fence: str | None, fence_match: re.Match[str] | None) -> str | None:
    """Updated opening fence delimiter after inspecting one line."""
    if fence_match is None:
        return in_fence
    fence_seq, rest = fence_match.group(1), fence_match.group(2)
    match in_fence:
        case None:
            return None if fence_seq in rest else fence_seq
        case opener if (
            fence_seq[0] == opener[0]
            and len(fence_seq) >= len(opener)
            and not rest.strip()
        ):
            return None
        case _:
            return in_fence


def _section_runs(section: str) -> tuple[str, ...]:
    """Structural prose runs inside one non-blank comment section.

    Soft line breaks inside a prose run collapse with single spaces; verbatim
    lines (code fences, lines inside fences, `>>>` / `...` doctests and lines
    following a doctest in the same section, and `|` table rows) keep their
    indentation and internal spacing intact. Structural breaks (headers ending
    in `:`, bullets, numbered items, verbatim lines, and `name:` entries at
    `<=` the previous `name:` indent) start a new run so differing layouts
    never unify across them.
    """
    runs: list[tuple[bool, list[str]]] = []
    prev_stripped = ""
    prev_verbatim = False
    prev_name_indent: int | None = None
    in_fence: str | None = None
    in_doctest = False
    for line in section.split("\n"):
        if not line.strip():
            continue
        stripped = line.strip()
        indent = len(line) - len(line.lstrip(" \t"))
        fence_match = _FENCE.match(stripped)
        is_verbatim = (
            in_fence is not None
            or fence_match is not None
            or in_doctest
            or stripped.startswith((">>>", "..."))
            or stripped.startswith("|")
        )
        if _starts_new_run(
            bool(runs),
            prev_stripped,
            prev_verbatim,
            prev_name_indent,
            in_fence,
            in_doctest,
            is_verbatim,
            stripped,
            indent,
        ):
            text = line.rstrip("\r\n") if is_verbatim else stripped
            runs.append((is_verbatim, [text]))
            if not is_verbatim and _NAME_ENTRY.match(stripped):
                prev_name_indent = indent
        else:
            runs[-1][1].append(stripped)
        if stripped.startswith(">>>"):
            in_doctest = True
        in_fence = _next_fence(in_fence, fence_match)
        prev_stripped = stripped
        prev_verbatim = is_verbatim
    return tuple(
        "\n".join(lines) if verbatim else " ".join(" ".join(lines).split())
        for verbatim, lines in runs
    )


def _scanned_delimiter(
    scanner: Callable[[str], tuple[CommentSpan, ...] | None], raw: str
) -> tuple[tuple[str, int] | None, str]:
    """Delimited `(opener, end_at)` or line-comment marker from a language scanner."""
    spans = scanner(raw)
    if not spans:
        return None, ""
    first_span = spans[0]
    if not first_span.closer:
        return None, first_span.opener
    return (first_span.opener, first_span.end - len(first_span.closer)), ""


def _literal_delimiter(
    raw: str,
    indent: str,
    series: Series | None,
    definition: LanguageDefinition | None,
    in_literals: bool,
) -> tuple[str, int] | None:
    """Opening delimiter and closing offset for a literal-syntax comment."""
    if not in_literals or definition is None or series is not Series.DECLARED:
        return None
    stripped = raw.lstrip()
    if _LITERAL_OPEN.match(stripped) is None:
        return None
    spelling = first_literal(stripped, definition)
    if spelling is None:
        return None
    opening = _LITERAL_OPEN.match(spelling)
    if opening is None:
        return None
    op = opening.group(0)
    close = opening.group(1)
    return op, len(indent) + len(spelling) - len(close)


def _delimited_body(
    raw: str, lines: list[str], indent: str, op: str, end_at: int
) -> list[str]:
    """Body lines stripped of opening/closing delimiters and `/*` margin stars."""
    starts = [span[0] for span in constants.line_spans(raw)[: len(lines)]]
    body = list(lines)
    body[0] = body[0][len(indent + op) :]
    closing = end_at - starts[-1] if end_at >= 0 else -1
    last = body[-1][closing:] if closing >= 0 else ""
    if closing >= 0:
        body[-1] = body[-1][:closing]
    opener_alone = not body[0].strip()
    if opener_alone:
        body.pop(0)
    if body and not body[-1].strip() and last:
        body.pop()
    if not op.startswith("/*"):
        if not opener_alone and body:
            # Keep line 0's visual indent aligned with continuation lines.
            body[0] = indent + body[0]
        return body
    start_at = 0 if opener_alone else 1
    for n in range(start_at, len(body)):
        found = _DOC_STAR.match(body[n])
        if found is not None:
            body[n] = body[n][found.end() :]
    return body


def _line_comment_body(lines: list[str], line_marker: str) -> list[str]:
    """Lines stripped of `line_marker` and its leading whitespace."""
    width = len(line_marker)
    out: list[str] = []
    for line in lines:
        stripped = line.lstrip()
        out.append(stripped[width:] if stripped.startswith(line_marker) else line)
    return out


def _fragment_opener_and_body(
    part: Fragment,
    series: Series | None,
    definition: LanguageDefinition | None,
    marker: str,
    in_literals: bool,
    scanner: Callable[[str], tuple[CommentSpan, ...] | None] | None,
) -> tuple[object, list[str]]:
    """The delimiter opener and marker-stripped body lines of one fragment."""
    raw = part.raw_text
    lines = constants.text_lines(raw)
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        return "", []
    indent = lines[0][: len(lines[0]) - len(lines[0].lstrip())]
    if scanner is not None:
        delim, line_marker = _scanned_delimiter(scanner, raw)
    else:
        delim = _literal_delimiter(raw, indent, series, definition, in_literals)
        line_marker = marker
    if delim is not None:
        op, end_at = delim
        return op, _delimited_body(raw, lines, indent, op, end_at)
    if line_marker and lines[0].lstrip().startswith(line_marker):
        return line_marker, _line_comment_body(lines, line_marker)
    return "", list(lines)


def _docstring_fragment_opener(part: Fragment) -> tuple[object, ...]:
    """Delimiter key for one `Docstring` fragment, keeping paren and quote kind."""
    stripped = part.raw_text.lstrip()
    parenthesised = stripped.startswith("(")
    body = stripped.lstrip("(").lstrip() if parenthesised else stripped
    opening = _LITERAL_OPEN.match(body)
    quote = opening.group(0) if opening is not None else ""
    return ("docstring", parenthesised, quote)


def _wrap_key(address: str, anchor: str, text: str) -> tuple:
    """Wrap-equivalence key preserving structure, delimiters, indent, and prose."""
    comment = comment_at(address, text, anchor=anchor)
    if comment.text == "":
        return ("", "") if text == "" else ("", text)
    lines = constants.text_lines(text)
    first_line = lines[0] if lines else ""
    first_indent = first_line[: len(first_line) - len(first_line.lstrip(" \t"))]
    trailing_newline = text.endswith(("\n", "\r"))
    if isinstance(comment, Docstring):
        fragment_keys = tuple(
            (
                _docstring_fragment_opener(part),
                (comment.suffix, part.suffix),
                tuple(_section_runs(p) for p in part.paragraphs if p.strip()),
            )
            for part in comment.fragments
        )
        return (first_indent, trailing_newline, fragment_keys)
    named = cue_of(address)
    path = Path(named.path)
    series = Series.of(named.cue)
    definition = INSTALLED_REGISTRY.for_path(path)
    marker = line_comment_marker(path)
    in_literals = documents_in_literals(path)
    scanner = (
        comment_scanner(definition)
        if definition is not None and definition.reader == "rust-lexical"
        else None
    )
    fragment_keys = []
    for part in comment.fragments:
        opener, body = _fragment_opener_and_body(
            part, series, definition, marker, in_literals, scanner
        )
        sections = _SECTION_SPLIT.split("\n".join(body))
        section_keys = tuple(_section_runs(s) for s in sections if s.strip())
        fragment_keys.append((opener, part.suffix, section_keys))
    return (first_indent, trailing_newline, tuple(fragment_keys))


def _rep_key(text: str) -> tuple[bool, int, str]:
    """Order key preferring <=88-column wraps with fewer lines, then narrower width."""
    lines = constants.text_lines(text)
    max_width = max((len(line) for line in lines), default=0)
    too_wide = max_width > _WRAP_WIDTH
    return (too_wide, max_width if too_wide else len(lines), text)


def _unify_wraps(place: Place, sides: dict[str, str]) -> dict[str, str]:
    """Replace wrap-equivalent side texts with one deterministic representative."""
    if len(set(sides.values())) <= 1:
        return sides
    groups: dict[tuple, list[str]] = {}
    keys: dict[str, tuple] = {}
    for role, side in sides.items():
        key = _wrap_key(place.address, place.anchor, side)
        keys[role] = key
        groups.setdefault(key, []).append(side)
    representatives = {
        key: min(candidates, key=_rep_key) for key, candidates in groups.items()
    }
    return {role: representatives[keys[role]] for role in sides}


def _settled_single_side(
    place: Place,
    text: str,
    sides: dict[str, str],
    turn: int,
    *,
    downstream_readers: bool = False,
) -> Place:
    """Place state when every proposing role holds the same text `text`."""
    owed = owed_a_say(place, text, sides, turn)
    if owed:
        return _set(
            place,
            State.COMPOSED,
            text=text,
            sides=sides,
            question=Question.COMPOSITION,
            owed=owed,
        )
    if len(sides) == 1 and text != place.base and not _heard_by_another(place, sides):
        whole_drop = text == "" and not any(
            isinstance(one.mark, MoveMark) and one.touch is Touch.ORIGIN
            for one in proposing(place.filed)
        )
        if downstream_readers and not whole_drop:
            return _set(place, State.STANDS, text=text, sides=sides)
        # A change no role but its proposer read (or a whole-paragraph drop)
        # is put to the chief, and no role is owed a turn for it.
        return _set(
            place,
            State.COMPOSED,
            text=text,
            sides=sides,
            question=Question.COMPOSITION,
        )
    state = State.STANDS if len(sides) == 1 else State.AGREED
    # !! The sides are kept. They are what the roles proposed, which is a
    # fact about the marks and not about the state the place came to, and
    # the fold's report names the roles holding the text that stands.
    return _set(place, state, text=text, sides=sides)


def _from_sides(
    place: Place,
    sides: dict[str, str],
    turn: int = 0,
    *,
    downstream_readers: bool = False,
) -> Place:
    """The place's state from the one text its sides hold, or from their disagreement.

    A text every role owed a say has accepted is decided here; a text some have not
    seen is carried forward to exactly those roles, as a composition. A change
    no other role read is carried forward to nobody, which puts it to the
    chief (`desk.work.fold.put_to`), unless a later multi-role stage reads it
    and the change is not a whole-paragraph drop. It is the same question at the
    first fold and after a turn, so both reach it here rather than each keeping
    a rule of its own.
    """
    if not sides:
        return _set(place, State.STANDS)
    sides = _unify_wraps(place, sides)
    distinct = set(sides.values())
    if len(distinct) == 1:
        return _settled_single_side(
            place,
            next(iter(distinct)),
            sides,
            turn,
            downstream_readers=downstream_readers,
        )
    try:
        composed = compose(place.base, sides)
    except CannotCompose:
        return _set(
            place,
            State.CONTESTED,
            sides=sides,
            question=Question.ESCALATION,
            # The sides are who is asked: a place with no one text yet is put
            # to the roles that hold the texts, and the roles that have seen
            # none of them are owed their say once one text is left.
            owed=tuple(sorted(sides)),
        )
    return _set(
        place,
        State.COMPOSED,
        text=composed,
        sides=sides,
        question=Question.COMPOSITION,
        owed=owed_a_say(place, composed, sides, turn),
    )


def _set(
    place: Place,
    state: State,
    text=None,
    sides=None,
    reasons=(),
    question=None,
    owed=(),
) -> Place:
    place.state = state
    place.text = text
    place.sides = sides or {}
    place.reasons = reasons
    place.owed = owed
    place.question = question
    return place
