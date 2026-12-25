"""Synthesize the copy chief's final `EditCopy` from a closed `MasterProof`.

`synthesize_chief_copy(proof, root)` verifies page identities and confirms the
proof has zero undecided places and zero open moves, maps each decided place
and agreed move onto valid `Mark` instances under `role="copy-chief"`, and
verifies via `flows.verify.admit` that folding the synthesized copy reproduces
the proof's decided text at every place.
"""

from copy import deepcopy
from difflib import SequenceMatcher
from pathlib import Path

from comment_review import constants
from comment_review.desk.evaluate.move import moves_in
from comment_review.desk.marks.table import INSTRUCTIONS
from comment_review.desk.proof.disposition import CHIEF, RecastRuling
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.desk.proof.mark import (
    AddMark,
    CleanMark,
    CorrectMark,
    DropMark,
    Mark,
    MoveMark,
    PatchMark,
    Touch,
)
from comment_review.desk.proof.master_proof import MasterProof
from comment_review.desk.proof.move import Move, Placement
from comment_review.desk.proof.place import Place
from comment_review.desk.proof.sheet import Sheet
from comment_review.desk.proof.source import Source
from comment_review.exceptions import READ_ERRORS
from comment_review.flows.bus import unclosed
from comment_review.flows.reading_context import admit_proof
from comment_review.flows.transcribe import CannotAdmit, CannotTranscribe
from comment_review.flows.verify import admit
from comment_review.machine.repo import read_raw
from comment_review.reading.addresser import cue_of, flatten


def _first_line_source(root: Path, rel: str) -> Source:
    """Fallback `{cite, verbatim}` pointing at the first non-blank line of `rel`."""
    try:
        text = read_raw(root / rel)
    except READ_ERRORS as err:
        raise CannotTranscribe(
            (f"{CHIEF} {rel}: cannot read file to synthesize source: {err}",)
        ) from err
    for lineno, line in enumerate(constants.text_lines(text), 1):
        stripped = line.strip()
        if stripped:
            return {"cite": f"{rel}:{lineno}", "verbatim": stripped}
    raise CannotTranscribe(
        (f"{CHIEF} {rel}: cannot synthesize source from an empty file",)
    )


def _dedupe_sources(items: list[Source]) -> tuple[Source, ...]:
    """Deduplicate sources preserving first-seen order."""
    seen: set[tuple[str, str, str]] = set()
    out: list[Source] = []
    for item in items:
        key = (
            str(item.get("cite", "")),
            str(item.get("verbatim", "")),
            str(item.get("ran", "")),
        )
        if key in seen:
            continue
        seen.add(key)
        copy_item: Source = {"cite": item["cite"], "verbatim": item["verbatim"]}
        if "ran" in item:
            copy_item["ran"] = item["ran"]
        out.append(copy_item)
    return tuple(out)


def _sources_for(
    place: Place,
    root: Path,
    rel: str,
    *,
    extra_places: tuple[Place, ...] = (),
) -> tuple[Source, ...]:
    """Collect sources from ruling, filed marks, and turn answers, or fall back."""
    collected: list[Source] = []
    for target in (place, *extra_places):
        if isinstance(target.disposition, RecastRuling) and target.disposition.sources:
            collected.extend(target.disposition.sources)
    for target in (place, *extra_places):
        for one in target.filed:
            collected.extend(one.mark.sources)
        for turn in sorted(target.answers):
            by_role = target.answers[turn]
            for role in sorted(by_role):
                sources = getattr(by_role[role], "sources", ())
                collected.extend(sources)
    deduped = _dedupe_sources(collected)
    if deduped:
        return deduped
    return (_first_line_source(root, rel),)


def _reason_for(place: Place, default: str) -> str:
    """Pick the most authoritative non-empty reason recorded on `place`."""
    if place.disposition is not None and place.disposition.reason.strip():
        return place.disposition.reason
    for turn in sorted(place.answers, reverse=True):
        by_role = place.answers[turn]
        for role in sorted(by_role):
            reason = getattr(by_role[role], "reason", "")
            if isinstance(reason, str) and reason.strip():
                return reason
    for one in place.filed:
        if one.mark.reason.strip():
            return one.mark.reason
    return default


def _anchor_token(anchor: str, address: str) -> str:
    """Return a backtick-safe non-whitespace token for `AddMark.named_anchor`."""
    cleaned = anchor.replace("`", "").strip()
    if cleaned:
        return cleaned.split()[0]
    return cue_of(address).cue or "place"


def _uses_correct(place: Place) -> bool:
    """Whether any contributing filing or answer at `place` was `correct`."""
    if any(isinstance(one.mark, CorrectMark) for one in place.filed):
        return True
    return any(
        answer.name == "correct"
        for by_role in place.answers.values()
        for answer in by_role.values()
    )


def _page_tables(proof: MasterProof) -> tuple[list[str], dict[str, str]]:
    """Ordered page paths and flattened-path -> recorded sha map."""
    known: list[str] = list(proof.page_readings)
    shas = {flatten(path): sha for path, sha in proof.page_shas.items()}
    for copy in proof.edit_copies:
        for sheet in copy.sheets:
            if sheet.path not in known:
                known.append(sheet.path)
            shas[flatten(sheet.path)] = sheet.sha
    return known, shas


def _split_dest_edit(
    dest_place: Place,
    mover_mark: MoveMark,
    text_d: str,
    reason: str,
    sources: tuple[Source, ...],
) -> tuple[str, list[Mark]] | None:
    """Keep `base_d` words intact in `MoveMark.raw_text` via composable patches."""
    base_d = dest_place.base
    matcher = SequenceMatcher(None, base_d, text_d, autojunk=False)
    move_parts: list[str] = []
    edits: list[tuple[int, int, str]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            move_parts.append(base_d[i1:i2])
        elif tag == "insert":
            move_parts.append(text_d[j1:j2])
        else:
            move_parts.append(base_d[i1:i2])
            edits.append((i1, i2, text_d[j1:j2]))
    move_raw = "".join(move_parts)
    probe = MoveMark(
        address=mover_mark.address,
        anchor=mover_mark.anchor,
        raw_text=move_raw,
        reason=reason,
        sources=sources,
        from_=mover_mark.from_,
        to=mover_mark.to,
        change=mover_mark.change,
    )
    if INSTRUCTIONS[mover_mark.instruction].reads(probe, Touch.DESTINATION, base_d):
        return None
    marks: list[Mark] = []
    for i1, i2, replacement in edits:
        old_piece = base_d[i1:i2]
        if base_d.count(old_piece) != 1:
            return None
        changed = base_d[:i1] + replacement + base_d[i2:]
        marks.append(
            PatchMark(
                address=dest_place.address,
                anchor=dest_place.anchor,
                raw_text=base_d,
                reason=reason,
                sources=sources,
                from_=old_piece,
                to=replacement or old_piece,
                change=changed,
            )
            if replacement
            else DropMark(
                address=dest_place.address,
                anchor=dest_place.anchor,
                raw_text=base_d,
                reason=reason,
                sources=sources,
                drop=old_piece,
                change=changed,
            )
        )
    return move_raw, marks


def _marks_for_move(
    move: Move,
    by_address: dict[str, Place],
    root: Path,
    rel_by_flat: dict[str, str],
) -> tuple[list[Mark], dict[str, list[Mark]], set[str], set[str]]:
    """Build `MoveMark` and any composable origin/destination marks."""
    origin_place = by_address.get(move.origin)
    dest_place = by_address.get(move.destination)
    if origin_place is None or dest_place is None or not move.movers:
        return [], {}, set(), set()
    preferred = origin_place.disposition.side if origin_place.disposition else ""
    if preferred in move.movers:
        mover_mark = move.movers[preferred]
    else:
        mover_mark = move.movers[sorted(move.movers)[0]]
    origin_rel = rel_by_flat[cue_of(move.origin).path]
    sources = _sources_for(origin_place, root, origin_rel, extra_places=(dest_place,))
    reason = _reason_for(origin_place, "moved")
    text_o = origin_place.text if origin_place.text is not None else origin_place.base
    text_d = dest_place.text if dest_place.text is not None else dest_place.base
    rem = INSTRUCTIONS[mover_mark.instruction].sets(
        mover_mark, Touch.ORIGIN, origin_place.base
    )
    rem_text = "" if rem is None else rem
    candidate = MoveMark(
        address=move.origin,
        anchor=origin_place.anchor,
        raw_text=text_d,
        reason=reason,
        sources=sources,
        from_=mover_mark.from_,
        to=move.destination,
        change=mover_mark.change,
    )
    marks: list[Mark] = [candidate]
    extra_by_flat: dict[str, list[Mark]] = {}
    covered_origins: set[str] = {move.origin}
    covered_dests: set[str] = set()
    if not INSTRUCTIONS[mover_mark.instruction].reads(
        candidate, Touch.DESTINATION, dest_place.base
    ):
        covered_dests.add(move.destination)
    else:
        dest_reason = _reason_for(dest_place, reason)
        dest_sources = _sources_for(
            dest_place,
            root,
            rel_by_flat[cue_of(move.destination).path],
            extra_places=(origin_place,),
        )
        split = _split_dest_edit(
            dest_place, mover_mark, text_d, dest_reason, dest_sources
        )
        if split is not None:
            move_raw, dest_marks = split
            marks[0] = MoveMark(
                address=move.origin,
                anchor=origin_place.anchor,
                raw_text=move_raw,
                reason=reason,
                sources=sources,
                from_=mover_mark.from_,
                to=move.destination,
                change=mover_mark.change,
            )
            extra_by_flat.setdefault(cue_of(move.destination).path, []).extend(
                dest_marks
            )
            covered_dests.add(move.destination)
        else:
            marks[0] = MoveMark(
                address=move.origin,
                anchor=origin_place.anchor,
                raw_text=mover_mark.raw_text,
                reason=reason,
                sources=sources,
                from_=mover_mark.from_,
                to=move.destination,
                change=mover_mark.change,
            )
    if rem_text != text_o and rem_text and origin_place.base.count(rem_text) == 1:
        extra_reason = _reason_for(origin_place, "updated origin")
        if text_o == "":
            marks.append(
                DropMark(
                    address=move.origin,
                    anchor=origin_place.anchor,
                    raw_text=origin_place.base,
                    reason=extra_reason,
                    sources=sources,
                    drop=rem_text,
                    change=origin_place.base.replace(rem_text, "", 1),
                )
            )
        else:
            marks.append(
                PatchMark(
                    address=move.origin,
                    anchor=origin_place.anchor,
                    raw_text=origin_place.base,
                    reason=extra_reason,
                    sources=sources,
                    from_=rem_text,
                    to=text_o,
                    change=origin_place.base.replace(rem_text, text_o, 1),
                )
            )
    elif rem_text != text_o:
        covered_origins.discard(move.origin)
    return marks, extra_by_flat, covered_origins, covered_dests


def _mark_for_place(place: Place, root: Path, rel: str) -> Mark | None:
    """Build the single `Mark` representing a non-move `place`, or None if blank."""
    if not place.changed:
        if place.base == "":
            return None
        return CleanMark(
            address=place.address,
            anchor=place.anchor,
            raw_text=place.base,
            reason=_reason_for(place, "unchanged"),
            sources=_sources_for(place, root, rel),
        )
    text = place.text if place.text is not None else place.base
    reason = _reason_for(place, "settled")
    sources = _sources_for(place, root, rel)
    if place.base != "" and text == "":
        return DropMark(
            address=place.address,
            anchor=place.anchor,
            raw_text=place.base,
            reason=reason,
            sources=sources,
            drop=place.base,
            change="",
        )
    if place.base == "" and text != "":
        token = _anchor_token(place.anchor, place.address)
        return AddMark(
            address=place.address,
            anchor=place.anchor,
            raw_text=text,
            reason=reason,
            sources=sources,
            missing=reason,
            named_anchor=f"`{token}`",
            change=text,
        )
    if _uses_correct(place):
        return CorrectMark(
            address=place.address,
            anchor=place.anchor,
            raw_text=place.base,
            reason=reason,
            sources=sources,
            false=place.base,
            true=text,
            change=text,
        )
    return PatchMark(
        address=place.address,
        anchor=place.anchor,
        raw_text=place.base,
        reason=reason,
        sources=sources,
        from_=place.base,
        to=text,
        change=text,
    )


def synthesize_chief_copy(proof: MasterProof, root: Path) -> EditCopy:
    """Build and verify `EditCopy(role='copy-chief')` from a closed `MasterProof`.

    Raises:
        CannotAdmit: a page identity in `proof` will not admit.
        CannotTranscribe: `proof` is not closed, lacks a page sha, or the
            synthesized copy fails admission or disagrees with `proof`'s text.
    """
    _, problems = admit_proof(proof)
    if problems:
        raise CannotAdmit(tuple(one.text for one in problems))
    still_open = unclosed(proof)
    if still_open:
        raise CannotTranscribe(tuple(still_open))

    known, shas = _page_tables(proof)
    rel_by_flat = {flatten(path): path for path in known}
    missing_shas = [
        f"{CHIEF} {cue_of(place.address).path}: no recorded page sha; gather and"
        " collate this page again"
        for place in proof.places
        if place.changed and cue_of(place.address).path not in shas
    ]
    if missing_shas:
        raise CannotTranscribe(tuple(dict.fromkeys(missing_shas)))

    by_address = {place.address: place for place in proof.places}
    recorded_moves = {move.key: deepcopy(move) for move in proof.moves}
    moves = moves_in(by_address, recorded_moves)
    marks_by_flat: dict[str, list[Mark]] = {flatten(path): [] for path in known}
    covered: set[str] = set()

    for key in sorted(moves):
        move = moves[key]
        if move.placement is not Placement.AGREED:
            continue
        emitted, extra_by_flat, origins, dests = _marks_for_move(
            move, by_address, root, rel_by_flat
        )
        origin_flat = cue_of(move.origin).path
        marks_by_flat.setdefault(origin_flat, []).extend(emitted)
        for flat, extra in extra_by_flat.items():
            marks_by_flat.setdefault(flat, []).extend(extra)
        covered.update(origins)
        covered.update(dests)

    for place in proof.places:
        if place.address in covered:
            continue
        flat = cue_of(place.address).path
        rel = rel_by_flat.get(flat)
        if rel is None:
            raise CannotTranscribe(
                (f"{CHIEF} {place.address}: page missing from proof readings",)
            )
        mark = _mark_for_place(place, root, rel)
        if mark is not None:
            marks_by_flat.setdefault(flat, []).append(mark)

    sheets = tuple(
        Sheet(
            path=path,
            sha=shas[flatten(path)],
            marks=tuple(marks_by_flat.get(flatten(path), ())),
            reading=proof.page_readings[path],
        )
        for path in known
        if path in proof.page_readings and flatten(path) in shas
    )
    chief = EditCopy(
        role=CHIEF,
        read_from=dict(proof.read_from),
        sheets=sheets,
        stage=proof.stage,
        admits=(),
        dispatched=proof.dispatched,
    )
    _verify_round_trip(chief, proof, root)
    return chief


def _verify_round_trip(chief: EditCopy, proof: MasterProof, root: Path) -> None:
    """Confirm `admit([chief], root)` succeeds and reproduces every decided text."""
    admission = admit([chief], root)
    if admission.unadmitted:
        raise CannotAdmit(tuple(one.message for one in admission.unadmitted))
    if admission.problems or admission.fold is None:
        reasons = tuple(
            f"{one.role} {one.address or '(the copy)'}: {one.message}"
            for one in admission.problems
        )
        raise CannotTranscribe(reasons)
    mismatches: list[str] = []
    for place in proof.places:
        folded = admission.fold.decided.get(place.address)
        expected = place.text if place.text is not None else place.base
        if folded is None:
            if place.changed:
                mismatches.append(
                    f"{CHIEF} {place.address}: synthesized copy dropped changed place"
                )
            continue
        actual = folded.sides.get(CHIEF, folded.text)
        got = actual if actual is not None else folded.base
        if got != expected:
            mismatches.append(
                f"{CHIEF} {place.address}: synthesized text {got!r} disagrees"
                f" with decided text {expected!r}"
            )
    if mismatches:
        raise CannotTranscribe(tuple(mismatches))
