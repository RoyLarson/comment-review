"""One role's answers to a turn, read against the slots that went out to it.

    batch_slots_of(batch, role)           -> the sent slots from a batch object
    returned_slots_of(loaded, role)       -> (entries, "") or (None, refusal)
    slot_key(entry)                       -> which slot an entry answers
    parse_role_path_specs(specs, flag)    -> ([(role, Path)], problems)
    load_turn_answer_shards(shards, ...)  -> (by_role, unreadable, broken)
    shard_batches(batch, edit_copies)     -> per-shard slot slices for fanned roles
    answers_of(role, sent, returned, unsent, root, cache)
                                          -> (slot key -> Answer, the problems)

`flows.bus` derives what a role was asked from the places the proof carries;
`commands/check.py` and `commands/human.py` read the same question off the
batch that went out. Each reads one role's file through `answers_of` with one
wording for refusals: `flows.bus` passes `allow_unsent_templates=False` and
refuses any unsent entry, whereas `commands/check.py` and `commands/human.py`
pass `allow_unsent_templates=True` so single-shard checks skip untouched
`{address, instruction: null}` template entries left from unedited slots in a
sharded copy.

The sent slot carries the question and the returned one never does: an
`Answer` belongs to one of three questions and a role writes none of them. A
returned entry contributes its answer fields alone; the question comes from
the typed `Slot` the bus builds from the proof, or from the serialized slot
`check --answers` reads from the batch.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol, cast

from comment_review.desk.answers.table import (
    ANSWERS,
    merge_rewrites,
    replacement_text,
)
from comment_review.desk.collator import CueLookup, LineReader, Problem, cited_problems
from comment_review.desk.marks.table import INSTRUCTIONS
from comment_review.desk.proof.answer import (
    Answer,
    Question,
    read_answer,
)
from comment_review.desk.proof.edit_copy import _admits_of
from comment_review.desk.proof.mark import MoveFiling, filled
from comment_review.desk.proof.move import key_of
from comment_review.desk.stages import Role, not_admitted
from comment_review.differences import (
    DEFAULT_WRAP_WIDTH,
    CannotCompose,
    compose_comment,
    wrap_width_problem,
)
from comment_review.flows.on_the_page import (
    PageCache,
)
from comment_review.flows.on_the_page import (
    cue_lookup as make_cue_lookup,
)
from comment_review.flows.proof_io import load_value
from comment_review.flows.source import Cache, line_reader
from comment_review.reading.addresser import cue_of, flatten, is_matter


class _SheetLike(Protocol):
    @property
    def path(self) -> str: ...


class _CopyLike(Protocol):
    @property
    def role(self) -> str: ...

    @property
    def sheets(self) -> Sequence[_SheetLike]: ...


@dataclass(frozen=True)
class Slot:
    """The question sent to a role and the context for reading its answer."""

    address: str
    anchor: str
    question: str
    raw_text: str = ""
    sides: dict[str, str] = field(default_factory=dict)
    to: str = ""
    movers: tuple[tuple[str, MoveFiling], ...] = ()
    diff3: str = ""
    wrap_width: int = DEFAULT_WRAP_WIDTH
    admits: tuple[str, ...] = ()

    @property
    def key(self) -> str:
        """The place address or the move's two-address key."""
        return key_of(self.address, self.to) if self.to else self.address

    def answer_context(self) -> dict:
        """The fields the answer reader and rewrite composer use."""
        context: dict = {"anchor": self.anchor, "question": self.question}
        if self.admits:
            context["admits"] = list(self.admits)
        if self.to:
            return context
        out = {
            **context,
            "raw_text": self.raw_text,
            "sides": dict(self.sides),
            "wrap_width": self.wrap_width,
        }
        if self.diff3:
            out["diff3"] = self.diff3
        return out

    def serialize(self, read_from: dict) -> dict:
        """Write the batch slot with its reading context and move proposals."""
        slot: dict = {"address": self.address}
        if self.to:
            slot["to"] = self.to
        slot.update(self.answer_context())
        if self.to:
            slot["movers"] = [
                {"role": role, "snippet": mark.change, "raw_text": mark.raw_text}
                for role, mark in self.movers
            ]
        return {**slot, "instruction": None, "read_from": dict(read_from)}


def slot_key(entry: dict) -> str:
    """Which slot an entry answers: its address, or its move where it names one.

    A placement is asked of a move, at its origin's address, so a role can be
    asked a placement and a composition at one address in one turn. The move
    slot carries `to`, and the two are told apart by it.
    """
    address = str(entry.get("address") or "")
    to = entry.get("to")
    return key_of(address, str(to)) if address and to else address


def batch_slots_of(batch: object, role: str) -> list:
    """Return the sent slots for `role` from a multi-role batch object."""
    if not isinstance(batch, dict):
        return []
    data: dict = batch
    slots = data.get(role)
    return list(slots) if isinstance(slots, list) else []


def returned_slots_of(loaded: object, role: str) -> tuple[list | None, str]:
    """Read a returned answers file strictly as `{role: [entries]}`."""
    if not isinstance(loaded, dict):
        return (
            None,
            f"answers for {role} must be a JSON object {{{role!r}: [...]}}",
        )
    data: dict = loaded
    if list(data) != [role]:
        keys = ", ".join(repr(k) for k in sorted(data)) or "none"
        return (
            None,
            f"answers for {role} must have the single key {role!r}, got {keys}",
        )
    entries = data[role]
    if not isinstance(entries, list):
        return None, f"answers for {role} must map {role!r} to a list of entries"
    if not all(isinstance(entry, dict) for entry in entries):
        return None, f"answers for {role} must contain only object entries"
    return list(entries), ""


def parse_role_path_specs(
    specs: Sequence[str], flag: str
) -> tuple[list[tuple[str, Path]], list[str]]:
    """Parse repeatable `ROLE=PATH` CLI arguments into `(role, Path)` pairs."""
    pairs: list[tuple[str, Path]] = []
    for spec in specs:
        role, sep, path = spec.partition("=")
        if not sep or not role or not path:
            return [], [f"{flag} wants ROLE=PATH, got {spec!r}"]
        pairs.append((role, Path(path)))
    return pairs, []


def load_turn_answer_shards(
    shards: Sequence[tuple[str, Path]],
    *,
    batch: Mapping[str, list] | None = None,
    sent_label: str = "",
) -> tuple[dict[str, list], list[str], list[Problem]]:
    """Load and merge per-role or per-shard `{role: [entries]}` JSON files.

    Untouched template slots (entries whose `instruction` is missing, null, or
    blank) are skipped during cross-shard duplicate-key detection so shards
    cloned from a shared template merge without false overlap while filled
    duplicate slots across shards are refused. `answers_of` still refuses any
    sent slot left unanswered across all merged entries.

    Returns:
        `(by_role, unreadable_reasons, broken_problems)`.
    """
    by_role: dict[str, list] = {}
    seen_filled: dict[str, dict[str, str]] = {}
    for role, path in shards:
        loaded, why = load_value(path)
        if why:
            return {}, why, []
        if batch is not None and not batch_slots_of(batch, role):
            return (
                {},
                [],
                [
                    Problem(
                        role,
                        "(the batch)",
                        f"{sent_label}: no slots were sent to {role}",
                    )
                ],
            )
        entries, err = returned_slots_of(loaded, role)
        if entries is None:
            return {}, [], [Problem(role, "(the batch)", f"{path}: {err}")]
        prior = seen_filled.setdefault(role, {})
        file_filled: dict[str, str] = {}
        for entry in entries:
            if not filled(entry.get("instruction")):
                continue
            key = slot_key(entry)
            if not key:
                continue
            file_filled[key] = str(path)
        overlap = sorted(file_filled.keys() & prior.keys())
        if overlap:
            return (
                {},
                [],
                [
                    Problem(role, key, f"answered in both {prior[key]} and {path}")
                    for key in overlap
                ],
            )
        prior.update(file_filled)
        by_role.setdefault(role, []).extend(entries)
    return by_role, [], []


def shard_batches(
    batch: Mapping[str, list[dict]], edit_copies: Sequence[_CopyLike]
) -> list[tuple[str, int, int, list[dict]]]:
    """Partition multi-shard roles' batch slots across their edit copies.

    Each fanned role's slots route to the shard holding the origin page, else
    the destination page for a move, else shard 1. Empty shards are omitted.
    """
    by_role: dict[str, list[_CopyLike]] = {}
    for copy in edit_copies:
        by_role.setdefault(copy.role, []).append(copy)
    out: list[tuple[str, int, int, list[dict]]] = []
    for role, slots in sorted(batch.items()):
        shards = by_role.get(role, ())
        if len(shards) <= 1:
            continue
        total = len(shards)
        sheet_sets = [{flatten(sheet.path) for sheet in copy.sheets} for copy in shards]
        routed: list[list[dict]] = [[] for _ in range(total)]
        for slot in slots:
            origin_path = cue_of(str(slot.get("address") or "")).path
            dest_path = cue_of(str(slot.get("to") or "")).path if slot.get("to") else ""
            target = next(
                (
                    i
                    for i, names in enumerate(sheet_sets)
                    if origin_path and origin_path in names
                ),
                next(
                    (
                        i
                        for i, names in enumerate(sheet_sets)
                        if dest_path and dest_path in names
                    ),
                    0,
                ),
            )
            routed[target].append(slot)
        for idx, shard_slots in enumerate(routed, 1):
            if shard_slots:
                out.append((role, idx, total, shard_slots))
    return out


def _placement_origin_and_to(key: str, slot: Slot | dict) -> tuple[str, str]:
    """Return `(origin, to)` for a `PLACEMENT` slot, or `('', '')` otherwise."""
    if isinstance(slot, Slot):
        return (
            (slot.address, slot.to)
            if slot.question == str(Question.PLACEMENT)
            else ("", "")
        )
    if str(slot.get("question") or "") != str(Question.PLACEMENT):
        return "", ""
    origin = str(slot.get("address") or "")
    to = str(slot.get("to") or "")
    if not origin and " -> " in key:
        origin, _, to = key.partition(" -> ")
    return origin, to


def _redirected_to_matter(
    role: str, entry: dict, sent: Mapping[str, Slot | dict]
) -> str:
    """Return the `f` destination when a non-ownership role redirects a move."""
    if role == Role.OWNERSHIP_CONTEXT:
        return ""
    entry_to = entry.get("to")
    origin = str(entry.get("address") or "")
    if not isinstance(entry_to, str) or not entry_to or not is_matter(entry_to):
        return ""
    for key, sent_slot in sent.items():
        slot_origin, slot_to = _placement_origin_and_to(key, sent_slot)
        if slot_origin == origin and slot_to != entry_to:
            return entry_to
    return ""


#: Answer payload keys indicating user-supplied content on a template slot.
_ANSWER_PAYLOAD_KEYS = ("reason", "change", "claim", "sources")


def _is_untouched_template(entry: dict) -> bool:
    """Whether `entry` is an unfilled template slot with no answer data."""
    if filled(entry.get("instruction")):
        return False
    return not any(
        entry.get(key) not in (None, "", [], {}) for key in _ANSWER_PAYLOAD_KEYS
    )


def answers_of(
    role: str,
    sent: Mapping[str, Slot | dict],
    returned: list,
    unsent: Callable[[str], str],
    root: Path,
    cache: Cache | None = None,
    cue_lookup: CueLookup | None = None,
    *,
    allow_unsent_templates: bool = False,
) -> tuple[dict[str, Answer], list[Problem]]:
    """One role's answers, paired to the slots it was sent, or the problems.

    Every sent slot contributes to exactly one of the two: an `Answer` at its
    address, or a `Problem`. An unanswered slot is refused by name and never
    read as a withdrawal -- the null answer must be written by a hand. A slot
    handed back as it was sent, carrying no instruction, is unanswered as surely
    as one never returned.

    A role may answer one slot several times. Each answer is read and its
    sources verified on its own; rewrites compose into one `correct` or `patch`
    by `differences.compose`, repeats of one other answer collapse, and the slot
    is refused, with no answer, where the answers contradict each other
    (`_one_answer`).

    Args:
        role: whose answers these are.
        sent: slot key -> the slot that went out there (`slot_key`),
            carrying `question` and, where the caller has one, `anchor`, and
            the `raw_text` and `sides` that several rewrites compose against.
        returned: the entries as they came back, through `returned_slots_of`.
        unsent: given an address outside `sent`, the reason an entry there is
            refused. Only the caller knows why the address is not this role's
            to answer, so only the caller can word it.
        root: the checkout each answer's `cite` is resolved against. An
            answer's evidence is verified as a mark's is, by the same checks.
        cache: path -> lines, shared across the roles of one turn so a file
            several answers cite is read once. Omit for a single-role check.
        cue_lookup: optional resolver for canonical `path@cue` citations.
        allow_unsent_templates: when True, skip unfilled template entries whose
            address is outside `sent` (for single-shard checks against a file
            cloned from a multi-shard batch).

    Returns:
        `(slot key -> Answer, the problems)`, the problems in slot order after
        the entries that named no slot.
    """
    answered: dict[str, list[tuple[int, dict]]] = {}
    problems: list[Problem] = []
    for i, entry in enumerate(returned, 1):
        if not isinstance(entry, dict):
            problems.append(Problem(role, "", f"answer {i} is not an object"))
            continue
        address = slot_key(entry)
        if not address:
            problems.append(Problem(role, "", f"answer {i} names no address"))
            continue
        if address not in sent:
            if allow_unsent_templates and _is_untouched_template(entry):
                continue
            redirected = _redirected_to_matter(role, entry, sent)
            if redirected:
                problems.append(
                    Problem(
                        role,
                        address,
                        f"only {Role.OWNERSHIP_CONTEXT} may redirect a placement to"
                        f" an f destination ({redirected})",
                    )
                )
            else:
                problems.append(Problem(role, address, unsent(address)))
            continue
        answered.setdefault(address, []).append((i, entry))

    active_cache: Cache = {} if cache is None else cache
    read_lines = line_reader(root, active_cache)
    page_cache: PageCache = {}
    active_cue_lookup = (
        cue_lookup if cue_lookup is not None else make_cue_lookup([], root, page_cache)
    )
    out: dict[str, Answer] = {}
    for address, sent_slot in sent.items():
        slot = sent_slot.answer_context() if isinstance(sent_slot, Slot) else sent_slot
        entries = [
            (i, entry)
            for i, entry in answered.get(address, [])
            if filled(entry.get("instruction"))
        ]
        if not entries:
            problems.append(Problem(role, address, "unanswered"))
            continue
        read: list[tuple[int, Answer]] = []
        refused: list[Problem] = []
        for i, entry in entries:
            answer, why = _read_one(address, slot, entry, read_lines, active_cue_lookup)
            if answer is None:
                refused += [Problem(role, address, one) for one in why]
            else:
                read.append((i, answer))
        if refused:
            problems += refused
            continue
        answer, contradiction = _one_answer(role, slot, read)
        if answer is None:
            problems.append(Problem(role, address, contradiction))
            continue
        out[address] = answer
    return out, problems


#: Sent-slot context keys echoed verbatim when a caller returns a filled slot.
_SLOT_CONTEXT_KEYS = frozenset({"raw_text", "sides", "diff3", "wrap_width", "admits"})


def _strip_echoed_slot(entry: dict, slot: dict) -> dict:
    """Drop echoed sent-slot metadata while keeping differing or unknown keys."""
    return {
        key: value
        for key, value in entry.items()
        if not (
            key in ("read_from", "movers")
            or (key in _SLOT_CONTEXT_KEYS and key in slot and value == slot[key])
        )
    }


def slot_admits_problem(
    address: str, slot: Mapping[str, object], instruction: str
) -> list[str]:
    """Refuse an instruction excluded by `slot['admits']` or a malformed list."""
    if "admits" not in slot or slot["admits"] is None:
        return []
    admits, why = _admits_of(address, slot["admits"])
    if why:
        return why
    if not admits or instruction not in INSTRUCTIONS:
        return []
    admits_why = not_admitted("", admits, instruction)
    return [f"{address}: {admits_why}"] if admits_why else []


def _read_one(
    address: str,
    slot: dict,
    entry: dict,
    read_lines: LineReader,
    cue_lookup: CueLookup | None = None,
) -> tuple[Answer | None, list[str]]:
    """One entry read against its slot and its sources verified, or the reasons.

    Each reason has the address taken off its front: the `Problem` it goes on
    carries the location in its own two fields.
    """
    slot_anchor = slot.get("anchor") or ""
    echoed_anchor = entry.get("anchor")
    if echoed_anchor not in (None, "") and echoed_anchor != slot_anchor:
        return (
            None,
            [
                f"anchor {echoed_anchor!r} does not match sent slot anchor"
                f" {slot_anchor!r}"
            ],
        )
    payload = _strip_echoed_slot(entry, slot)
    answer, why = read_answer(
        address,
        {
            **payload,
            "question": slot.get("question"),
            "anchor": slot_anchor,
        },
    )
    if answer is not None:
        why = list(
            cited_problems(address, answer.sources, read_lines, cue_lookup=cue_lookup)
        )
        why += slot_admits_problem(address, slot, answer.name)
        row = ANSWERS.get((answer.question, answer.name))
        if row is not None:
            why += row.slot_problems(address, answer, slot)
    return (None if why else answer), [one.removeprefix(f"{address}: ") for one in why]


def _one_answer(
    role: str, slot: dict, read: list[tuple[int, Answer]]
) -> tuple[Answer | None, str]:
    """Several answers a role gave at one slot, as the one answer they compose to.

    Rewrites compose against the text the role was asked about: at an
    escalation its own side, which a single rewrite there replaces, and
    otherwise the slot's `raw_text`. Repeats of one other answer with one
    claim collapse to the first. Anything else -- rewrites whose edits meet,
    two different answers beside each other, or repeats whose claims differ --
    is a contradiction, and nothing is answered.

    Returns:
        `(answer, "")`, or `(None, the contradiction)`.
    """
    if len(read) == 1:
        return read[0][1], ""
    names = sorted({answer.name for _, answer in read})
    rewrites: list[tuple[int, Answer, str]] = []
    for i, answer in read:
        text = replacement_text(answer)
        if text is not None:
            rewrites.append((i, answer, text))
    if len(rewrites) < len(read):
        if len(names) > 1:
            return None, f"{' and '.join(names)} contradict each other at one slot"
        # A repeat says the same thing only when its claim does; its reason
        # and sources may differ without changing the answer.
        claims = [answer.serialize()["claim"] for _, answer in read]
        if any(claim != claims[0] for claim in claims):
            return None, f"two {names[0]} answers at one slot say different things"
        return read[0][1], ""
    base = str(slot.get("raw_text") or "")
    if slot.get("question") == str(Question.ESCALATION):
        sides = slot.get("sides")
        if isinstance(sides, dict) and role in sides:
            base = str(sides[role])
    raw_width = slot.get("wrap_width", DEFAULT_WRAP_WIDTH)
    width_why = wrap_width_problem(raw_width)
    if width_why:
        return None, width_why
    wrap_width = cast(int, raw_width)
    first = rewrites[0][1]
    address = str(slot.get("address") or first.address)
    anchor = str(slot.get("anchor") or first.anchor)
    try:
        change = compose_comment(
            address,
            anchor,
            base,
            {f"answer {i}": text for i, _, text in rewrites},
            wrap_width=wrap_width,
        )
    except CannotCompose as refused:
        return None, f"the rewrites contradict each other: {refused}"
    cited = [source for _, one, _ in rewrites for source in one.sources]
    seen_sources: list = []
    for source in cited:
        if source not in seen_sources:
            seen_sources.append(source)
    return (
        merge_rewrites(
            names,
            address=first.address,
            anchor=first.anchor,
            question=first.question,
            reason="; ".join(one.reason for _, one, _ in rewrites),
            sources=tuple(seen_sources),
            change=change,
        ),
        "",
    )
