"""The three passes over a place, run after each move's placement is decided.

`decide` runs them in that order for `desk.work.fold`. `proposing` and
`composed_side` make one role's marks at a place into one side, which
`flows.fill` also asks, so `mark` refuses what the fold would.
"""

from typing import assert_never

from comment_review.desk.answers.table import (
    ANSWERS,
    SideAnswerRow,
    SideEffect,
    adopted_side,
    asks_human,
    replacement_text,
)
from comment_review.desk.dispositions.table import DISPOSITIONS
from comment_review.desk.evaluate.move import (
    cover_ends,
    decide_ends,
    hold_ends,
    keep_ends,
    keep_movers,
    note_prior_stage,
    placement_pass,
)
from comment_review.desk.marks.table import INSTRUCTIONS, Stance
from comment_review.desk.proof.answer import Answer, Question
from comment_review.desk.proof.disposition import CHIEF, ORIGINAL
from comment_review.desk.proof.mark import Touch, filled
from comment_review.desk.proof.move import Move
from comment_review.desk.proof.place import Filed, Place
from comment_review.desk.proof.state import CARRIED, State
from comment_review.differences import (
    DEFAULT_WRAP_WIDTH,
    CannotCompose,
    compose_comment,
    unify_wraps,
)
from comment_review.reading.addresser import is_matter
from comment_review.reading.prose import wrap_key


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
    role: str,
    filed: list[Filed],
    base: str,
    *,
    address: str = "",
    anchor: str = "",
    wrap_width: int = DEFAULT_WRAP_WIDTH,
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
        address: place address used for comment projection (`""` falls back to
            `filed[0].mark.address` when its touch is `OWN`).
        anchor: anchor line text paired with `address` (`""` falls back like
            `address`).
        wrap_width: column wrap width for wrap-aware comment composition.

    Returns:
        `(the text, [])`, the text being whatever the row sets where one mark
        was filed and the composition where several were. Or
        `(None, [one "<role>: <why>" reason])` where they will not compose.
    """
    if len(filed) == 1:
        one = filed[0]
        return INSTRUCTIONS[one.mark.instruction].sets(one.mark, one.touch, base), []
    if not address:
        own = next((one for one in filed if one.touch is Touch.OWN), None)
        if own is not None:
            address = own.mark.address
            anchor = anchor or own.mark.anchor
    # Keyed by position, not by what `_named` calls the mark: two of a role's
    # corrections at one address are named the same, and one key would drop
    # one of them into the other and compose a pair with itself.
    texts: dict[str, str] = {}
    for i, one in enumerate(filed):
        text = INSTRUCTIONS[one.mark.instruction].sets(one.mark, one.touch, base)
        texts[f"{i} {_named(one)}"] = base if text is None else text
    try:
        return (
            compose_comment(address, anchor, base, texts, wrap_width=wrap_width),
            [],
        )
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


def sides_of(
    place: Place, *, wrap_width: int = DEFAULT_WRAP_WIDTH
) -> tuple[dict[str, str | None], tuple[str, ...]]:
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
        text, why = composed_side(
            role,
            here,
            place.base,
            address=place.address,
            anchor=place.anchor,
            wrap_width=wrap_width,
        )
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


def _authored_sides(
    place: Place,
    through_turn: int,
    *,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
) -> dict[str, str]:
    """Role -> side authored by marks or non-accepting answers through `through_turn`.

    `SideEffect.ACCEPTS` adopts composed text rather than authoring a proposal,
    so it is ignored here.
    """
    proposals, why = sides_of(place, wrap_width=wrap_width)
    if why:
        return {}
    authored = {
        role: text if text is not None else place.base
        for role, text in proposals.items()
    }
    for at in sorted(t for t in place.answers if t <= through_turn):
        prior = dict(authored)
        for role, answer in place.answers[at].items():
            row = ANSWERS.get((answer.question, answer.name))
            if not isinstance(row, SideAnswerRow):
                continue
            effect = row.effect(answer)
            if effect in (SideEffect.REMOVES, SideEffect.DEFERS):
                authored.pop(role, None)
            elif effect is SideEffect.REPLACES:
                change = replacement_text(answer)
                if change is not None:
                    authored[role] = change
            elif effect is SideEffect.ADOPTS:
                side = adopted_side(answer)
                if side in prior:
                    authored[role] = prior[side]
    return authored


def _turn_stances(place: Place, turn: int) -> tuple[set[str], set[str]]:
    """The roles deferring or withdrawn at this place through `turn`."""
    deferring = _deferring(place)
    withdrawn: set[str] = set()
    for at in sorted(t for t in place.answers if t <= turn):
        for role, answer in place.answers[at].items():
            row = ANSWERS.get((answer.question, answer.name))
            if not isinstance(row, SideAnswerRow):
                continue
            effect = row.effect(answer)
            if effect is SideEffect.DEFERS:
                deferring.add(role)
                withdrawn.discard(role)
            elif effect is SideEffect.REMOVES:
                withdrawn.add(role)
                deferring.discard(role)
            elif effect in (
                SideEffect.KEEPS,
                SideEffect.REPLACES,
                SideEffect.ACCEPTS,
                SideEffect.ADOPTS,
            ):
                deferring.discard(role)
                withdrawn.discard(role)
    return deferring, withdrawn


def owed_a_say(
    place: Place,
    text: str,
    sides: dict[str, str],
    turn: int = 0,
) -> tuple[str, ...]:
    """The roles that have not accepted `text`, whose say it still owes.

    A place is decided on a text only when every role that read it has proposed
    that text, accepted it, deferred, or withdrawn through `turn`.

    Args:
        place: the place being decided, carrying its readers, what was filed
            and every turn's answers.
        text: the one text the sides have come to.
        sides: role -> the text that role proposes, as the pass holds them.
        turn: the turn being decided. Only answers up to it count: the marks
            pass decides the place as it stood before any turn.

    Returns:
        The roles owed a say, sorted, so two runs name them in one order.
        Empty where the text may be decided.
    """
    filed_by = _by_role(place)
    deferring, withdrawn = _turn_stances(place, turn)
    target_key: tuple[object, ...] | None = None
    out = []
    for role in set(place.readers) | set(filed_by):
        if role in deferring or role in withdrawn:
            continue
        if role in sides:
            if sides[role] == text:
                continue
            if target_key is None:
                target_key = wrap_key(place.address, place.anchor, text)
            if _same_text(place, sides[role], text, target_key=target_key):
                continue
        out.append(role)
    return tuple(sorted(out))


def _heard_by_another(place: Place, sides: dict[str, str], turn: int = 0) -> bool:
    """Whether a role other than the ones holding `sides` holds a view here.

    A role that read it or filed at it counts unless it defers or withdrew
    through `turn`.
    """
    readers = set(place.readers) | set(_by_role(place))
    deferring, withdrawn = _turn_stances(place, turn)
    return bool(readers - set(sides) - deferring - withdrawn)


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


def marks_pass(
    place: Place,
    *,
    downstream_readers: bool = False,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
) -> Place:
    """The place's state from the marks filed there, and what to advise on them.

    The notes are collected first and kept whatever the state turns out to
    be: a note is something the chief is told, never a reason a place came
    to one state rather than another.
    Collected here rather than once per fold so that re-evaluating a place
    from its own record derives them again with everything else.

    Args:
        place: the place to evaluate.
        downstream_readers: when True, a lone non-drop change settles as stands.
        wrap_width: column wrap width for wrap-aware comment composition.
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
    proposals, why = sides_of(place, wrap_width=wrap_width)
    if why:
        return _set(place, State.REFUSED, reasons=why)
    sides = {
        role: text if text is not None else place.base
        for role, text in proposals.items()
    }
    return _from_sides(
        place,
        sides,
        downstream_readers=downstream_readers,
        wrap_width=wrap_width,
    )


def answers_pass(
    place: Place,
    turn: int,
    *,
    downstream_readers: bool = False,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
) -> Place:
    """Narrow a carried-forward place by the roles' answers at `turn`.

    A human-query answer refuses the place before any side is reduced.
    Other answers apply only to carried-forward places.

    Every admitted side effect has a case. A deferral removes the role's
    side while keeping its answer; unrelated readers still owe acceptance.

    Args:
        place: the place, carrying what the marks pass left and the answers.
        turn: which turn's answers to apply.
        downstream_readers: when True, a lone non-drop change settles as stands.
        wrap_width: column wrap width for wrap-aware comment composition.
    """
    human = tuple(
        f"{role}: human query must be replaced before folding: {answer.reason}"
        for at, answers in place.answers.items()
        if at <= turn
        for role, answer in answers.items()
        if asks_human(answer)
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
    prior_text = place.text
    was_escalation = place.question is Question.ESCALATION
    was_composition = place.question is Question.COMPOSITION
    sides = dict(place.sides)
    resolved: list[tuple[str, Answer, SideEffect]] = []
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
        resolved.append((role, answer, effect))
    authored_prior = (
        _authored_sides(place, turn - 1, wrap_width=wrap_width)
        if was_composition
        else prior_sides
    )
    next_composed = (
        (dict(place.composed_sides) if place.composed_sides else dict(authored_prior))
        if was_composition
        else {}
    )
    proposer_dropped = was_composition and any(
        role in authored_prior and effect in (SideEffect.REMOVES, SideEffect.DEFERS)
        for role, _answer, effect in resolved
    )
    bystander_accepts: set[str] = set()
    if proposer_dropped:
        sides = dict(authored_prior)
        next_composed = dict(authored_prior)
        prior_bystanders = set(prior_sides) - set(authored_prior)
        bystander_accepts.update(prior_bystanders - set(turn_answers))
    for role, answer, effect in resolved:
        match effect:
            case SideEffect.KEEPS:
                pass
            case SideEffect.REMOVES:
                if role not in authored_prior:
                    return _set(
                        place,
                        State.REFUSED,
                        reasons=(
                            f"{role}: only a role holding a side here can withdraw it",
                        ),
                    )
                sides.pop(role, None)
                next_composed.pop(role, None)
            case SideEffect.DEFERS:
                sides.pop(role, None)
                next_composed.pop(role, None)
            case SideEffect.REPLACES:
                change = replacement_text(answer)
                if change is None:
                    return _set(
                        place,
                        State.REFUSED,
                        reasons=(f"{role}: replacement requires a rewrite",),
                    )
                sides[role] = change
                if was_composition:
                    next_composed[role] = change
            case SideEffect.ACCEPTS:
                if prior_text is None:
                    return _set(
                        place,
                        State.REFUSED,
                        reasons=(f"{role}: acceptance requires composed text",),
                    )
                if proposer_dropped:
                    if role in authored_prior:
                        sides[role] = authored_prior[role]
                    else:
                        bystander_accepts.add(role)
                else:
                    sides[role] = prior_text
            case SideEffect.ADOPTS:
                side = adopted_side(answer)
                if not filled(side):
                    return _set(
                        place,
                        State.REFUSED,
                        reasons=(f"{role}: adoption requires a side to adopt",),
                    )
                if side not in prior_sides:
                    return _set(
                        place,
                        State.REFUSED,
                        reasons=(f"{role}: {side!r} proposed no side here",),
                    )
                sides[role] = prior_sides[side]
                if was_composition:
                    next_composed[role] = prior_sides[side]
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
    if (
        not sides
        and was_escalation
        and any(text != place.base for text in prior_sides.values())
    ):
        return _set(
            place,
            State.CONTESTED,
            sides=prior_sides,
            question=Question.ESCALATION,
            owed=(),
        )
    return _from_sides(
        place,
        sides,
        turn,
        downstream_readers=downstream_readers,
        wrap_width=wrap_width,
        bystander_accepts=frozenset(bystander_accepts),
        composed_sides=_kept_composed(next_composed),
    )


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


def decide_roles(
    places: dict[str, Place],
    moves: "dict[str, Move] | None" = None,
    turn: int = 0,
    *,
    downstream_readers: bool = False,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
) -> dict[str, Place]:
    """Evaluate moves and places from marks and turn answers only."""
    moves = {} if moves is None else moves
    for move in moves.values():
        placement_pass(move, places, turn, downstream_readers=downstream_readers)
        decide_ends(move, places)
    for place in places.values():
        marks_pass(
            place,
            downstream_readers=downstream_readers,
            wrap_width=wrap_width,
        )
        for t in range(1, turn + 1):
            answers_pass(
                place,
                t,
                downstream_readers=downstream_readers,
                wrap_width=wrap_width,
            )
    for move in moves.values():
        keep_movers(move, places, turn)
        cover_ends(move, places)
        hold_ends(move, places)
    return places


def decide_dispositions(
    places: dict[str, Place],
    moves: "dict[str, Move] | None" = None,
    turn: int = 0,
    *,
    downstream_readers: bool = False,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
) -> dict[str, Place]:
    """Apply chief move and place dispositions over post-role-turn state."""
    moves = {} if moves is None else moves
    if any(move.disposition is not None for move in moves.values()):
        decide_roles(
            places,
            moves,
            turn,
            downstream_readers=downstream_readers,
            wrap_width=wrap_width,
        )
    for place in places.values():
        dispositions_pass(place)
    for move in moves.values():
        keep_ends(move, places)
    return places


def decide(
    places: dict[str, Place],
    moves: "dict[str, Move] | None" = None,
    turn: int = 0,
    *,
    downstream_readers: bool = False,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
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
        wrap_width: column wrap width for wrap-aware comment composition.

    Returns:
        `places`, decided.
    """
    moves = {} if moves is None else moves
    if not any(move.disposition is not None for move in moves.values()):
        decide_roles(
            places,
            moves,
            turn,
            downstream_readers=downstream_readers,
            wrap_width=wrap_width,
        )
    decide_dispositions(
        places,
        moves,
        turn,
        downstream_readers=downstream_readers,
        wrap_width=wrap_width,
    )
    return places


def _same_text(
    place: Place,
    first: str,
    second: str,
    *,
    target_key: tuple[object, ...] | None = None,
) -> bool:
    """Whether two texts match directly or share the same wrap key."""
    if first == second:
        return True
    key = (
        wrap_key(place.address, place.anchor, second)
        if target_key is None
        else target_key
    )
    return wrap_key(place.address, place.anchor, first) == key


def _reconcile_bystanders(
    place: Place,
    target: str,
    sides: dict[str, str],
    bystander_accepts: frozenset[str],
    prior_text: str | None,
) -> None:
    """Record bystander acceptances only when `target` matches `prior_text`."""
    if (
        bystander_accepts
        and prior_text is not None
        and _same_text(place, target, prior_text)
    ):
        for role in bystander_accepts:
            sides[role] = target


def _kept_composed(sides: dict[str, str] | None) -> dict[str, str]:
    """Return a copy of `sides` only when two or more distinct texts remain."""
    if not sides or len(sides) < 2 or len(set(sides.values())) < 2:
        return {}
    return dict(sides)


def _hold_prior_stage(place: Place, text: str, sides: dict[str, str]) -> Place:
    """Hold a downstream edit to a previously settled place for `copy-chief`."""
    note_prior_stage(place)
    return _set(
        place,
        State.CONTESTED,
        text=text,
        sides=sides,
        question=Question.ESCALATION,
        owed=(),
    )


def _settled_single_side(
    place: Place,
    text: str,
    sides: dict[str, str],
    turn: int,
    *,
    downstream_readers: bool = False,
    from_escalation: bool = False,
    composed_sides: dict[str, str] | None = None,
) -> Place:
    """Place state when every proposing role holds the same text `text`."""
    if from_escalation and len(sides) >= 2:
        if place.prior_stage and text != place.base and place.disposition is None:
            return _hold_prior_stage(place, text, sides)
        return _set(
            place,
            State.AGREED,
            text=text,
            sides=sides,
            composed_sides=composed_sides,
        )
    owed = owed_a_say(place, text, sides, turn)
    if owed:
        return _set(
            place,
            State.COMPOSED,
            text=text,
            sides=sides,
            question=Question.COMPOSITION,
            owed=owed,
            composed_sides=composed_sides,
        )
    if place.prior_stage and text != place.base and place.disposition is None:
        return _hold_prior_stage(place, text, sides)
    if (
        len(sides) == 1
        and text != place.base
        and not _heard_by_another(place, sides, turn)
    ):
        whole_drop = text == "" and not any(
            INSTRUCTIONS[one.mark.instruction].is_move and one.touch is Touch.ORIGIN
            for one in proposing(place.filed)
        )
        if downstream_readers and not whole_drop and not is_matter(place.address):
            return _set(
                place,
                State.STANDS,
                text=text,
                sides=sides,
                composed_sides=composed_sides,
            )
        # A change no role but its proposer read (or a whole-paragraph drop)
        # is put to the chief, and no role is owed a turn for it.
        return _set(
            place,
            State.COMPOSED,
            text=text,
            sides=sides,
            question=Question.COMPOSITION,
            composed_sides=composed_sides,
        )
    state = State.STANDS if len(sides) == 1 else State.AGREED
    # !! The sides are kept. They are what the roles proposed, which is a
    # fact about the marks and not about the state the place came to, and
    # the fold's report names the roles holding the text that stands.
    return _set(place, state, text=text, sides=sides, composed_sides=composed_sides)


def _from_sides(
    place: Place,
    sides: dict[str, str],
    turn: int = 0,
    *,
    downstream_readers: bool = False,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
    bystander_accepts: frozenset[str] = frozenset(),
    composed_sides: dict[str, str] | None = None,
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
    from_escalation = place.question is Question.ESCALATION
    prior_text = place.text
    if not sides:
        return _set(place, State.STANDS)
    sides = unify_wraps(place.address, place.anchor, sides, wrap_width=wrap_width)
    distinct = set(sides.values())
    if len(distinct) == 1:
        text = next(iter(distinct))
        _reconcile_bystanders(place, text, sides, bystander_accepts, prior_text)
        kept = _kept_composed(composed_sides) or None
        return _settled_single_side(
            place,
            text,
            sides,
            turn,
            downstream_readers=downstream_readers,
            from_escalation=from_escalation,
            composed_sides=kept,
        )
    try:
        composed = compose_comment(
            place.address,
            place.anchor,
            place.base,
            sides,
            wrap_width=wrap_width,
        )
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
    _reconcile_bystanders(place, composed, sides, bystander_accepts, prior_text)
    kept = _kept_composed(composed_sides) or dict(sides)
    return _set(
        place,
        State.COMPOSED,
        text=composed,
        sides=sides,
        question=Question.COMPOSITION,
        owed=owed_a_say(place, composed, sides, turn),
        composed_sides=kept,
    )


def _set(
    place: Place,
    state: State,
    text=None,
    sides=None,
    reasons=(),
    question=None,
    owed=(),
    composed_sides=None,
) -> Place:
    place.state = state
    place.text = text
    place.sides = sides or {}
    place.composed_sides = dict(composed_sides) if composed_sides else {}
    place.reasons = reasons
    place.owed = owed
    place.question = question
    return place
