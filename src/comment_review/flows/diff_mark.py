"""Diff mark -- inspect turn batch slots and file validated turn answers.

    matching_slots(slots, address, to)  -> slots matching the filter
    format_slot(slot)                   -> human-readable slot view
    file_answer(...)                    -> validate and write `{role: [entries]}`
    clear_answer(...)                   -> remove entries at a slot key

Every answer is written strictly inside `{role: [entries]}`, preserving the
batch's slot order. Filing validates the entry (including `--cite` completion
via `flows.fill.quoted_sources`, stray claim flags, escalation `--side`
membership, and composition on `--append`) against the target slot in `--sent`
before writing, leaving the output file untouched on any refusal.
"""

from collections.abc import Mapping
from pathlib import Path

from comment_review.desk.answers.table import ANSWERS
from comment_review.desk.collator import Cache
from comment_review.desk.proof.answer import Question
from comment_review.desk.proof.mark import filled
from comment_review.desk.proof.move import key_of
from comment_review.flows.answers import (
    answers_of,
    load_turn_answer_shards,
    slot_admits_problem,
    slot_key,
)
from comment_review.flows.fill import quoted_sources
from comment_review.flows.on_the_page import PageCache
from comment_review.flows.on_the_page import cue_lookup as make_cue_lookup
from comment_review.flows.proof_io import repo_root_of, save_json
from comment_review.reading.addresser import is_matter

#: Every known answer instruction name, sorted for argparse choices.
ANSWER_NAMES: tuple[str, ...] = tuple(sorted({name for _, name in ANSWERS}))

#: Every claim key any answer type reads, exposed as CLI flags.
CLAIM_FLAGS: tuple[str, ...] = ("side", "shape", "attempted", "settles")


def matching_slots(
    slots: list, address: str | None = None, to: str | None = None
) -> list[dict]:
    """Return dict slots matching `address` and `to` when supplied."""
    out: list[dict] = []
    for slot in slots:
        if not isinstance(slot, dict) or not slot.get("address"):
            continue
        if address is not None and slot.get("address") != address:
            continue
        if to is not None and slot.get("to", "") != to:
            continue
        out.append(slot)
    return out


def format_slot(slot: dict) -> str:
    """Render one sent batch slot for `--show`."""
    address = str(slot.get("address") or "")
    to = str(slot.get("to") or "")
    header = f"slot: {address} -> {to}" if to else f"slot: {address}"
    lines = [header, f"question: {slot.get('question', '')}"]
    anchor = slot.get("anchor")
    if anchor:
        lines.append(f"anchor: {anchor}")
    if to:
        lines.append(f"to: {to}")
        lines.append("movers:")
        for mover in slot.get("movers") or ():
            if not isinstance(mover, dict):
                continue
            lines.append(f"  {mover.get('role', '')}:")
            snippet = str(mover.get("snippet") or "")
            lines.append(f"    snippet: {snippet!r}")
            raw = str(mover.get("raw_text") or "")
            lines.append(f"    raw_text: {raw!r}")
        return "\n".join(lines)
    question = str(slot.get("question") or "")
    sides = slot.get("sides")
    if isinstance(sides, dict) and sides:
        lines.append(f"sides: {', '.join(sorted(sides))}")
    rendered = slot.get("diff3")
    diff3_text = rendered if isinstance(rendered, str) and rendered else ""
    if question == str(Question.COMPOSITION) or not diff3_text:
        lines.append("raw_text:")
        lines.append(str(slot.get("raw_text") or ""))
    if diff3_text:
        lines.append("diff3:")
        lines.append(diff3_text.rstrip("\n"))
    return "\n".join(lines)


def _build_entry(
    slot: dict,
    address: str,
    to: str,
    instruction: str,
    claim_values: Mapping[str, str | None],
    *,
    reason: str | None,
    change: str | None,
    sources: list[dict] | None,
) -> tuple[dict | None, list[str]]:
    """Build one answer entry for `slot`, refusing flags the row does not take."""
    try:
        question = Question(str(slot.get("question")))
    except ValueError:
        return None, [f"{address}: unknown slot question {slot.get('question')!r}"]
    row = ANSWERS.get((question, instruction))
    if row is None:
        return None, [f"{instruction} is not an answer to {question}"]
    admits_why = slot_admits_problem(address, slot, instruction)
    if admits_why:
        return None, admits_why
    if question is not Question.PLACEMENT and to:
        return None, [f"{instruction} ({question}) takes no --to"]
    allowed_keys = row.claim_keys
    given = {key: value for key, value in claim_values.items() if value is not None}
    stray = sorted(set(given) - set(allowed_keys))
    if stray:
        flags = ", ".join(f"--{key}" for key in stray)
        detail = (
            f"its claim is {', '.join('--' + key for key in allowed_keys)}"
            if allowed_keys
            else "it carries no claim"
        )
        return None, [f"{instruction} ({question}) carries no {flags} -- {detail}"]
    if change is not None and not row.owes_change:
        return None, [f"{instruction} ({question}) takes no --change"]
    if not row.admitted_on_matter and is_matter(address):
        return None, [f"{address}: {instruction} is not admitted on an f place"]
    entry: dict = {"address": address, "instruction": instruction}
    if to:
        entry["to"] = to
    if slot.get("anchor"):
        entry["anchor"] = slot["anchor"]
    if given:
        entry["claim"] = given
    if reason is not None:
        entry["reason"] = reason
    if change is not None:
        entry["change"] = change
    if sources is not None:
        entry["sources"] = sources
    return entry, []


def _load_existing(
    answers_path: Path, role: str
) -> tuple[list | None, list[str], list[str]]:
    """Load existing entries strictly; return `(entries, broken, unreadable)`."""
    if not answers_path.exists():
        return [], [], []
    by_role, unreadable, broken = load_turn_answer_shards([(role, answers_path)])
    if unreadable:
        return None, [], unreadable
    if broken:
        return None, [one.message for one in broken], []
    return by_role.get(role, []), [], []


def _ordered_entries(entries: list, slots: list) -> list[dict]:
    """Order entries by the sent batch's slot order, preserving append order."""
    order = {
        slot_key(slot): idx
        for idx, slot in enumerate(slots)
        if isinstance(slot, dict) and slot.get("address")
    }
    grouped: dict[str, list[dict]] = {}
    extras: list[dict] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        key = slot_key(entry)
        if key in order:
            grouped.setdefault(key, []).append(entry)
        else:
            extras.append(entry)
    ordered: list[dict] = []
    for key in sorted(grouped, key=lambda item: order[item]):
        ordered.extend(grouped[key])
    ordered.extend(extras)
    return ordered


def _progress(entries: list[dict], sent_keys: set[str]) -> tuple[int, int, int]:
    """Return `(answered, total, remaining)` for `sent_keys`."""
    answered_keys = {
        slot_key(entry)
        for entry in entries
        if filled(entry.get("instruction")) and slot_key(entry) in sent_keys
    }
    total = len(sent_keys)
    return len(answered_keys), total, total - len(answered_keys)


def _never_sent(address: str) -> str:
    """Refusal wording for an address outside the sent slot."""
    return "never sent to this role"


def file_answer(
    *,
    slots: list,
    answers_path: Path,
    role: str,
    address: str,
    to: str,
    instruction: str,
    claim_values: Mapping[str, str | None],
    reason: str | None = None,
    change: str | None = None,
    sources: list[dict] | None = None,
    repo: str | None = None,
    append: bool = False,
) -> tuple[str | None, list[str], list[str]]:
    """Validate and place one answer entry into `answers_path`.

    Returns:
        `(confirmation, broken, unreadable)`. On any problem, `answers_path`
        is left untouched.
    """
    sent_map = {
        slot_key(slot): slot
        for slot in slots
        if isinstance(slot, dict) and slot.get("address")
    }
    target_key = key_of(address, to) if to else address
    if target_key not in sent_map:
        return None, [f"{role} {target_key}: never sent to this role"], []
    slot = sent_map[target_key]
    existing, broken, unreadable = _load_existing(answers_path, role)
    if existing is None:
        return None, broken, unreadable
    entry, why = _build_entry(
        slot,
        address,
        to,
        instruction,
        claim_values,
        reason=reason,
        change=change,
        sources=sources,
    )
    if entry is None:
        return None, why, []
    root = repo_root_of(repo, (slot.get("read_from"),)) or Path(".")
    cache: Cache = {}
    pages: PageCache = {}
    lookup = make_cue_lookup([], root, pages)
    if "sources" in entry:
        quoted, why = quoted_sources(
            root, entry["sources"], cache=cache, cue_lookup=lookup
        )
        if why:
            return None, why, []
        entry["sources"] = quoted
    same_slot = [e for e in existing if slot_key(e) == target_key]
    others = [e for e in existing if slot_key(e) != target_key]
    candidate_for_slot = [*same_slot, entry] if append else [entry]
    _ans, problems = answers_of(
        role,
        {target_key: slot},
        candidate_for_slot,
        _never_sent,
        root,
        cache,
        lookup,
    )
    if problems:
        return (
            None,
            [f"{one.role} {one.address}: {one.message}" for one in problems],
            [],
        )
    ordered = _ordered_entries([*others, *candidate_for_slot], slots)
    save_json(answers_path, {role: ordered})
    answered, total, remaining = _progress(ordered, set(sent_map))
    return (
        f"{target_key}: {instruction} placed in {answers_path}"
        f" ({answered}/{total} answered, {remaining} remaining)",
        [],
        [],
    )


def clear_answer(
    *,
    slots: list,
    answers_path: Path,
    role: str,
    address: str,
    to: str,
) -> tuple[str | None, list[str], list[str]]:
    """Remove previously placed entries at `address` / `to` from `answers_path`.

    Returns:
        `(confirmation, broken, unreadable)`. On any problem, `answers_path`
        is left untouched.
    """
    sent_keys = {
        slot_key(slot)
        for slot in slots
        if isinstance(slot, dict) and slot.get("address")
    }
    target_key = key_of(address, to) if to else address
    if not answers_path.exists():
        return (
            None,
            [f"{target_key}: no answer placed for {role} in {answers_path}"],
            [],
        )
    existing, broken, unreadable = _load_existing(answers_path, role)
    if existing is None:
        return None, broken, unreadable
    remaining_entries = [e for e in existing if slot_key(e) != target_key]
    if len(remaining_entries) == len(existing):
        return (
            None,
            [f"{target_key}: no answer placed for {role} in {answers_path}"],
            [],
        )
    ordered = _ordered_entries(remaining_entries, slots)
    save_json(answers_path, {role: ordered})
    answered, total, remaining = _progress(ordered, sent_keys)
    return (
        f"{target_key}: cleared from {answers_path}"
        f" ({answered}/{total} answered, {remaining} remaining)",
        [],
        [],
    )
