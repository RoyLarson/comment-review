"""Synthesize the copy chief's final `EditCopy` from a closed `MasterProof`.

`synthesize_chief_copy(proof, root)` verifies page identities and confirms the
proof has zero undecided places and zero open moves, maps each decided place
and agreed move onto valid `Mark` instances under `role="copy-chief"`, and
verifies via `flows.verify.admit` that folding the synthesized copy reproduces
the proof's decided text at every place.
"""

import re
from collections.abc import Sequence
from copy import deepcopy
from difflib import SequenceMatcher
from pathlib import Path

from comment_review import constants
from comment_review.desk.evaluate.move import moves_in
from comment_review.desk.marks.rules import first_word_dropped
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
from comment_review.differences import CannotCompose, compose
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


def _overlaps(start: int, end: int, forbidden: Sequence[tuple[int, int]]) -> bool:
    """Whether `[start, end)` overlaps any span in `forbidden`."""
    return any(start < f_end and f_start < end for f_start, f_end in forbidden)


def _widen_to_unique(
    base: str,
    target: str,
    i1: int,
    i2: int,
    j1: int,
    j2: int,
    *,
    forbidden: Sequence[tuple[int, int]] = (),
    min_i: int = 0,
    max_i: int | None = None,
) -> tuple[int, int, int, int] | None:
    """Widen `[i1:i2]` outward on matching chars until `base[i1:i2]` occurs once."""
    upper = len(base) if max_i is None else max_i
    lo, hi, tlo, thi = i1, i2, j1, j2
    while lo == hi or base.count(base[lo:hi]) != 1:
        can_left = (
            lo > min_i
            and tlo > 0
            and base[lo - 1] == target[tlo - 1]
            and not _overlaps(lo - 1, hi, forbidden)
        )
        can_right = (
            hi < upper
            and thi < len(target)
            and base[hi] == target[thi]
            and not _overlaps(lo, hi + 1, forbidden)
        )
        if can_left:
            lo -= 1
            tlo -= 1
        elif can_right:
            hi += 1
            thi += 1
        else:
            return None
    return lo, hi, tlo, thi


def _edit_mark(
    place: Place,
    base: str,
    lo: int,
    hi: int,
    replacement: str,
    reason: str,
    sources: tuple[Source, ...],
) -> PatchMark | DropMark:
    """Build a `PatchMark` or `DropMark` replacing `base[lo:hi]` with `replacement`."""
    old_piece = base[lo:hi]
    changed = base[:lo] + replacement + base[hi:]
    if replacement:
        return PatchMark(
            address=place.address,
            anchor=place.anchor,
            raw_text=base,
            reason=reason,
            sources=sources,
            from_=old_piece,
            to=replacement,
            change=changed,
        )
    return DropMark(
        address=place.address,
        anchor=place.anchor,
        raw_text=base,
        reason=reason,
        sources=sources,
        drop=old_piece,
        change=changed,
    )


_TOKEN = re.compile(r"\r\n|\r|\n|[^\S\r\n]+|\w+|[^\s\w]")


def _tokens(text: str) -> tuple[list[str], list[int]]:
    """Split `text` into word/whitespace/punctuation tokens and char offsets."""
    toks = _TOKEN.findall(text)
    offsets = [0]
    for tok in toks:
        offsets.append(offsets[-1] + len(tok))
    return toks, offsets


def _split_dest_edit(
    dest_place: Place,
    mover_mark: MoveMark,
    text_d: str,
    reason: str,
    sources: tuple[Source, ...],
) -> tuple[str, list[PatchMark | DropMark]] | None:
    """Keep `base_d` words intact in `MoveMark.raw_text` via composable patches."""
    base_d = dest_place.base
    move_base = mover_mark.raw_text
    mapped = _rem_map(move_base, base_d)
    if mapped is None:
        return None
    base_to_move, inserted = mapped
    move_to_base = {m_idx: b_idx for b_idx, m_idx in enumerate(base_to_move)}
    move_toks, move_off = _tokens(move_base)
    text_toks, text_off = _tokens(text_d)
    move_parts: list[str] = []
    marks: list[PatchMark | DropMark] = []
    # Keep edits touching inserted/moved text inside `move_raw`; turn edits
    # strictly inside `base_d` into composable patches against `base_d`.
    for tag, ti1, ti2, tj1, tj2 in SequenceMatcher(
        None, move_toks, text_toks, autojunk=False
    ).get_opcodes():
        m1, m2 = move_off[ti1], move_off[ti2]
        j1, j2 = text_off[tj1], text_off[tj2]
        if tag == "equal":
            move_parts.append(move_base[m1:m2])
            continue
        if tag == "insert":
            move_parts.append(text_d[j1:j2])
            continue
        b1 = move_to_base.get(m1)
        b2 = move_to_base.get(m2 - 1)
        if (
            b1 is None
            or b2 is None
            or (b2 - b1) != (m2 - m1 - 1)
            or _overlaps(m1, m2, inserted)
        ):
            move_parts.append(text_d[j1:j2])
            continue
        i1, i2 = b1, b2 + 1
        move_parts.append(move_base[m1:m2])
        widened = _widen_to_unique(base_d, text_d, i1, i2, j1, j2)
        if widened is None:
            return None
        lo, hi, tlo, thi = widened
        marks.append(
            _edit_mark(dest_place, base_d, lo, hi, text_d[tlo:thi], reason, sources)
        )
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
    if marks:
        sides = {
            "0": move_raw,
            **{str(idx + 1): m.change for idx, m in enumerate(marks)},
        }
        try:
            if compose(base_d, sides) != text_d:
                return None
        except CannotCompose:
            return None
    return move_raw, marks


def _rem_map(
    base_o: str, rem_text: str
) -> tuple[list[int], list[tuple[int, int]]] | None:
    """Map each `rem_text` index into `base_o` and list removed spans."""
    if not rem_text:
        return None
    rem_to_base: list[int] = [-1] * len(rem_text)
    forbidden: list[tuple[int, int]] = []
    for tag, bi1, bi2, ri1, ri2 in SequenceMatcher(
        None, base_o, rem_text, autojunk=False
    ).get_opcodes():
        if tag == "equal":
            for offset in range(ri2 - ri1):
                rem_to_base[ri1 + offset] = bi1 + offset
        elif tag == "delete":
            forbidden.append((bi1, bi2))
        else:
            return None
    return rem_to_base, forbidden


def _segment_bounds(
    lo: int, hi: int, base_len: int, forbidden: Sequence[tuple[int, int]]
) -> tuple[int, int]:
    """Contiguous span in `[0, base_len]` holding `[lo, hi]` off `forbidden`."""
    min_i = 0
    max_i = base_len
    for f_start, f_end in forbidden:
        if f_end <= lo:
            min_i = max(min_i, f_end)
        elif f_start >= hi:
            max_i = min(max_i, f_start)
    return min_i, max_i


def _vacate_and_append_origin_marks(
    origin_place: Place,
    rem_text: str,
    text_o: str,
    reason: str,
    sources: tuple[Source, ...],
) -> list[PatchMark | DropMark] | None:
    """Vacate `base_o` beside `MoveMark` and append `text_o` at its end boundary."""
    base_o = origin_place.base
    if not base_o or not text_o:
        return None
    marks: list[PatchMark | DropMark] = []
    if rem_text:
        mapped = _rem_map(base_o, rem_text)
        if mapped is None:
            return None
        _, forbidden = mapped
        pos = 0
        for f_start, f_end in sorted(forbidden):
            if pos < f_start:
                seg = base_o[pos:f_start]
                if base_o.count(seg) != 1:
                    return None
                marks.append(
                    DropMark(
                        address=origin_place.address,
                        anchor=origin_place.anchor,
                        raw_text=base_o,
                        reason=reason,
                        sources=sources,
                        drop=seg,
                        change=base_o[:pos] + base_o[f_start:],
                    )
                )
            pos = max(pos, f_end)
        if pos < len(base_o):
            seg = base_o[pos:]
            if base_o.count(seg) != 1:
                return None
            marks.append(
                DropMark(
                    address=origin_place.address,
                    anchor=origin_place.anchor,
                    raw_text=base_o,
                    reason=reason,
                    sources=sources,
                    drop=seg,
                    change=base_o[:pos],
                )
            )
    sep = "" if base_o.endswith(("\n", "\r")) else "\n"
    appended = f"{base_o}{sep}{text_o}"
    marks.append(
        PatchMark(
            address=origin_place.address,
            anchor=origin_place.anchor,
            raw_text=base_o,
            reason=reason,
            sources=sources,
            from_=base_o,
            to=appended,
            change=appended,
        )
    )
    sides = {"0": rem_text, **{str(idx + 1): m.change for idx, m in enumerate(marks)}}
    try:
        if compose(base_o, sides) != text_o:
            return None
    except CannotCompose:
        return None
    return marks


def _narrow_move_clauses(change: str, text_d: str) -> list[str]:
    """Candidate clauses of `change` retained in `text_d`, longest first."""
    candidates: list[str] = []
    seen: set[str] = set()
    for line in change.splitlines():
        piece = line.strip()
        if piece and piece not in seen and first_word_dropped(piece, text_d) is None:
            seen.add(piece)
            candidates.append(piece)
    for token in _TOKEN.findall(change):
        if (
            token.strip()
            and any(ch.isalnum() for ch in token)
            and token not in seen
            and first_word_dropped(token, text_d) is None
        ):
            seen.add(token)
            candidates.append(token)
    candidates.sort(key=len, reverse=True)
    return candidates


def _origin_edit_marks(
    origin_place: Place,
    rem_text: str,
    text_o: str,
    reason: str,
    sources: tuple[Source, ...],
) -> list[PatchMark | DropMark] | None:
    """Build composable origin marks turning `rem_text` into `text_o` over `base_o`."""
    base_o = origin_place.base
    if not rem_text:
        return _vacate_and_append_origin_marks(
            origin_place, rem_text, text_o, reason, sources
        )
    mapped = _rem_map(base_o, rem_text)
    if mapped is None:
        return None
    rem_to_base, forbidden = mapped
    marks: list[PatchMark | DropMark] = []
    for tag, r1, r2, t1, t2 in SequenceMatcher(
        None, rem_text, text_o, autojunk=False
    ).get_opcodes():
        if tag == "equal":
            continue
        if r1 == r2:
            if r1 < len(rem_text):
                i1 = i2 = rem_to_base[r1]
            else:
                i1 = i2 = rem_to_base[r1 - 1] + 1
        else:
            i1 = rem_to_base[r1]
            i2 = rem_to_base[r2 - 1] + 1
            if i2 - i1 != r2 - r1 or _overlaps(i1, i2, forbidden):
                return _vacate_and_append_origin_marks(
                    origin_place, rem_text, text_o, reason, sources
                )
        min_i, max_i = _segment_bounds(i1, i2, len(base_o), forbidden)
        widened = _widen_to_unique(
            base_o,
            text_o,
            i1,
            i2,
            t1,
            t2,
            forbidden=forbidden,
            min_i=min_i,
            max_i=max_i,
        )
        if widened is None:
            return _vacate_and_append_origin_marks(
                origin_place, rem_text, text_o, reason, sources
            )
        lo, hi, tlo, thi = widened
        marks.append(
            _edit_mark(origin_place, base_o, lo, hi, text_o[tlo:thi], reason, sources)
        )
    if not marks:
        return None
    sides = {"0": rem_text, **{str(idx + 1): m.change for idx, m in enumerate(marks)}}
    try:
        if compose(base_o, sides) == text_o:
            return marks
    except CannotCompose:
        pass
    return _vacate_and_append_origin_marks(
        origin_place, rem_text, text_o, reason, sources
    )


def _try_move_marks(
    mover_mark: MoveMark,
    move: Move,
    origin_place: Place,
    dest_place: Place,
    text_o: str,
    text_d: str,
    reason: str,
    sources: tuple[Source, ...],
    dest_reason: str,
    dest_sources: tuple[Source, ...],
    root_dest_flat: str,
) -> tuple[list[Mark], dict[str, list[Mark]], set[str], set[str]] | None:
    """Attempt to emit `mover_mark` with composable origin and destination marks."""
    rem = INSTRUCTIONS[mover_mark.instruction].sets(
        mover_mark, Touch.ORIGIN, origin_place.base
    )
    if rem is None:
        return None
    origin_marks: list[PatchMark | DropMark] = []
    if rem != text_o:
        built_origin = _origin_edit_marks(
            origin_place,
            rem,
            text_o,
            _reason_for(origin_place, "updated origin"),
            sources,
        )
        if built_origin is None:
            return None
        origin_marks = built_origin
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
    extra_by_flat: dict[str, list[Mark]] = {}
    if not INSTRUCTIONS[mover_mark.instruction].reads(
        candidate, Touch.DESTINATION, dest_place.base
    ):
        move_mark = candidate
    else:
        split = _split_dest_edit(
            dest_place, mover_mark, text_d, dest_reason, dest_sources
        )
        if split is None:
            return None
        move_raw, dest_marks = split
        move_mark = MoveMark(
            address=move.origin,
            anchor=origin_place.anchor,
            raw_text=move_raw,
            reason=reason,
            sources=sources,
            from_=mover_mark.from_,
            to=move.destination,
            change=mover_mark.change,
        )
        extra_by_flat.setdefault(root_dest_flat, []).extend(dest_marks)
    return [move_mark, *origin_marks], extra_by_flat, {move.origin}, {move.destination}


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
    if move.disposition is not None and move.disposition.side in move.movers:
        mover_mark = move.movers[move.disposition.side]
    elif (
        origin_place.disposition is not None
        and origin_place.disposition.side in move.movers
    ):
        mover_mark = move.movers[origin_place.disposition.side]
    else:
        mover_mark = move.movers[sorted(move.movers)[0]]
    origin_rel = rel_by_flat[cue_of(move.origin).path]
    dest_flat = cue_of(move.destination).path
    sources = _sources_for(origin_place, root, origin_rel, extra_places=(dest_place,))
    reason = _reason_for(origin_place, "moved")
    dest_reason = _reason_for(dest_place, reason)
    dest_sources = _sources_for(
        dest_place, root, rel_by_flat[dest_flat], extra_places=(origin_place,)
    )
    text_o = origin_place.text if origin_place.text is not None else origin_place.base
    text_d = dest_place.text if dest_place.text is not None else dest_place.base
    direct = _try_move_marks(
        mover_mark,
        move,
        origin_place,
        dest_place,
        text_o,
        text_d,
        reason,
        sources,
        dest_reason,
        dest_sources,
        dest_flat,
    )
    if direct is not None:
        return direct
    for clause in _narrow_move_clauses(mover_mark.change, text_d):
        narrowed = MoveMark(
            address=mover_mark.address,
            anchor=mover_mark.anchor,
            raw_text=mover_mark.raw_text,
            reason=mover_mark.reason,
            sources=mover_mark.sources,
            from_=mover_mark.from_,
            to=mover_mark.to,
            change=clause,
        )
        attempt = _try_move_marks(
            narrowed,
            move,
            origin_place,
            dest_place,
            text_o,
            text_d,
            reason,
            sources,
            dest_reason,
            dest_sources,
            dest_flat,
        )
        if attempt is not None:
            return attempt
    return [], {}, set(), set()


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
