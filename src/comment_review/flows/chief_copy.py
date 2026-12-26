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
from comment_review.differences import (
    DEFAULT_WRAP_WIDTH,
    CannotCompose,
    compose_comment,
)
from comment_review.flows.bus import unclosed
from comment_review.flows.reading_context import admit_proof
from comment_review.flows.transcribe import CannotAdmit, CannotTranscribe
from comment_review.flows.verify import admit
from comment_review.reading.addresser import cue_of, flatten
from comment_review.reading.prose import project_comment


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
    *,
    extra_places: tuple[Place, ...] = (),
    fallback_sources: tuple[Source, ...] = (),
) -> tuple[Source, ...]:
    """Collect sources from ruling, filed marks, and turn answers, or refuse."""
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
    fallback = _dedupe_sources(list(fallback_sources))
    if fallback:
        return fallback
    raise CannotTranscribe(
        (f"{place.address}: copy-chief mark has no cited sources -- rule with --cite",)
    )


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
    *,
    raw_text: str | None = None,
    old_piece: str | None = None,
) -> PatchMark | DropMark:
    """Build a `PatchMark` or `DropMark` replacing `base[lo:hi]` with `replacement`."""
    quoted = base[lo:hi] if old_piece is None else old_piece
    shown = base if raw_text is None else raw_text
    changed = base[:lo] + replacement + base[hi:]
    if replacement:
        return PatchMark(
            address=place.address,
            anchor=place.anchor,
            raw_text=shown,
            reason=reason,
            sources=sources,
            from_=quoted,
            to=replacement,
            change=changed,
        )
    return DropMark(
        address=place.address,
        anchor=place.anchor,
        raw_text=shown,
        reason=reason,
        sources=sources,
        drop=quoted,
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
    *,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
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
            composed = compose_comment(
                dest_place.address,
                dest_place.anchor,
                base_d,
                sides,
                wrap_width=wrap_width,
            )
            if _norm_eol(composed) != _norm_eol(text_d):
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


def _norm_eol(text: str) -> str:
    """Normalize CRLF/CR line breaks to LF to match `differences.compose`."""
    return constants.LINE_BREAK.sub("\n", text)


def _lf_to_raw_offsets(text: str) -> list[int]:
    """Map each offset in `_norm_eol(text)` (including end) to its offset in `text`."""
    offsets: list[int] = []
    idx = 0
    while idx < len(text):
        offsets.append(idx)
        idx += 2 if text[idx : idx + 2] == "\r\n" else 1
    offsets.append(len(text))
    return offsets


def _move_complement(base_o: str, rem_text: str) -> str | None:
    """Complement text keeping only the terminated LF tokens `MoveMark` deleted."""
    b_lf = _norm_eol(base_o)
    r_lf = _norm_eol(rem_text)
    terminated = not b_lf or b_lf.endswith("\n")
    b_t = b_lf if terminated else b_lf + "\n"
    r_t = r_lf if terminated else (r_lf + "\n" if r_lf else "")
    base_lines = b_t.splitlines(True)
    side_lines = r_t.splitlines(True)
    base_tokens = _TOKEN.findall(b_t)
    starts = [0]
    for line in base_lines:
        starts.append(starts[-1] + len(_TOKEN.findall(line)))
    kept: list[str] = []
    for tag, i1, i2, j1, j2 in SequenceMatcher(
        None, base_lines, side_lines, autojunk=False
    ).get_opcodes():
        if tag == "equal":
            continue
        at = starts[i1]
        if tag == "delete":
            kept.extend(base_tokens[at : starts[i2]])
            continue
        if tag != "replace":
            continue
        side_tokens = _TOKEN.findall("".join(side_lines[j1:j2]))
        for w_tag, a1, a2, _b1, _b2 in SequenceMatcher(
            None, base_tokens[at : starts[i2]], side_tokens, autojunk=False
        ).get_opcodes():
            if w_tag == "delete":
                kept.extend(base_tokens[at + a1 : at + a2])
    complement = "".join(kept)
    if not terminated:
        complement = complement.removesuffix("\n")
    return complement if complement else None


def _wrap_complement(address: str, anchor: str, base_o: str, complement: str) -> str:
    """Wrap raw-token `complement` in `base_o`'s comment envelope when unparsed."""
    if not complement or project_comment(address, anchor, complement).valid_comment:
        return complement
    base_proj = project_comment(address, anchor, base_o)
    if (
        not base_proj.valid_comment
        or not base_proj.can_splice
        or not base_proj.fragments
    ):
        return complement
    layout = base_proj.fragments[0]
    if layout.delimiter.kind == "line":
        lines = constants.text_lines(complement)
        prefix = layout.continuation
        wrapped = "\n".join(
            line
            if line.lstrip(" \t").startswith(layout.delimiter.opener)
            else f"{prefix}{line}"
            for line in lines
        )
        return wrapped + ("\n" if complement.endswith(("\n", "\r")) else "")
    if layout.delimiter.kind in ("delimited", "literal"):
        margin = (
            layout.continuation.strip() if layout.delimiter.kind == "delimited" else ""
        )
        lines = constants.text_lines(complement)
        if margin:
            margin_re = re.compile(r"^[ \t]*" + re.escape(margin) + r"(?:[ \t]+|$)")
            cleaned = [
                stripped
                for line in lines
                if (stripped := margin_re.sub("", line).strip())
            ]
        else:
            cleaned = [line for line in lines if line.strip()]
        if not cleaned:
            return ""
        open_sep = layout.opener_sep or (
            " " if layout.delimiter.kind == "delimited" else ""
        )
        close_sep = layout.closer_sep or (
            " " if layout.delimiter.kind == "delimited" else ""
        )
        body = (
            cleaned[0]
            if len(cleaned) == 1
            else f"\n{layout.continuation}".join(cleaned)
        )
        return f"{layout.opener_raw}{open_sep}{body}{close_sep}{layout.closer_raw}"
    return complement


def _vacate_and_append_origin_marks(
    origin_place: Place,
    rem_text: str,
    text_o: str,
    reason: str,
    sources: tuple[Source, ...],
    *,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
) -> list[PatchMark | DropMark] | None:
    """Vacate `base_o` beside `MoveMark` and append `text_o` at its end boundary."""
    base_o = origin_place.base
    if not base_o:
        return None
    base_o_lf = _norm_eol(base_o)
    text_o_lf = _norm_eol(text_o)
    marks: list[PatchMark | DropMark] = []
    if rem_text:
        complement = _move_complement(base_o, rem_text)
        if complement is None:
            return None
        complement = _wrap_complement(
            origin_place.address, origin_place.anchor, base_o, complement
        )
        try:
            composed = compose_comment(
                origin_place.address,
                origin_place.anchor,
                base_o,
                {"0": rem_text, "1": complement},
                wrap_width=wrap_width,
            )
            if _norm_eol(composed) != "":
                return None
        except CannotCompose:
            return None
        marks.append(
            DropMark(
                address=origin_place.address,
                anchor=origin_place.anchor,
                raw_text=base_o,
                reason=reason,
                sources=sources,
                drop=base_o,
                change=complement,
            )
        )
    if not text_o_lf:
        if not marks:
            return None
        sides = {
            "0": rem_text,
            **{str(idx + 1): m.change for idx, m in enumerate(marks)},
        }
        try:
            composed = compose_comment(
                origin_place.address,
                origin_place.anchor,
                base_o,
                sides,
                wrap_width=wrap_width,
            )
            if _norm_eol(composed) != text_o_lf:
                return None
        except CannotCompose:
            return None
        return marks
    sep = "" if base_o_lf.endswith("\n") else "\n"
    candidates = [f"{base_o_lf}{sep}{text_o_lf}"]
    if sep:
        candidates.append(f"{base_o_lf}{text_o_lf}")
    pos = base_o_lf.find("\n")
    while pos != -1:
        candidates.append(f"{base_o_lf[:pos]}{text_o_lf}{base_o_lf[pos:]}")
        pos = base_o_lf.find("\n", pos + 1)
    for appended in dict.fromkeys(candidates):
        patch = PatchMark(
            address=origin_place.address,
            anchor=origin_place.anchor,
            raw_text=base_o,
            reason=reason,
            sources=sources,
            from_=base_o,
            to=appended,
            change=appended,
        )
        candidate_marks = [*marks, patch]
        sides = {
            "0": rem_text,
            **{str(idx + 1): m.change for idx, m in enumerate(candidate_marks)},
        }
        try:
            composed = compose_comment(
                origin_place.address,
                origin_place.anchor,
                base_o,
                sides,
                wrap_width=wrap_width,
            )
            if _norm_eol(composed) == text_o_lf:
                return candidate_marks
        except CannotCompose:
            continue
    return None


def _narrow_move_clauses(change: str, text_d: str) -> list[str]:
    """Candidate whole lines of `change` retained in `text_d`, longest first."""
    candidates: list[str] = []
    seen: set[str] = set()
    for line in change.splitlines():
        piece = line.strip()
        if piece and piece not in seen and first_word_dropped(piece, text_d) is None:
            seen.add(piece)
            candidates.append(piece)
    candidates.sort(key=len, reverse=True)
    return candidates


def _origin_edit_marks(
    origin_place: Place,
    rem_text: str,
    text_o: str,
    reason: str,
    sources: tuple[Source, ...],
    *,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
) -> list[PatchMark | DropMark] | None:
    """Build composable origin marks turning `rem_text` into `text_o` over `base_o`."""
    base_o = origin_place.base
    base_o_lf = _norm_eol(base_o)
    rem_lf = _norm_eol(rem_text)
    text_o_lf = _norm_eol(text_o)
    if not rem_lf or not text_o_lf:
        return _vacate_and_append_origin_marks(
            origin_place, rem_text, text_o, reason, sources, wrap_width=wrap_width
        )
    mapped = _rem_map(base_o_lf, rem_lf)
    if mapped is None:
        return _vacate_and_append_origin_marks(
            origin_place, rem_text, text_o, reason, sources, wrap_width=wrap_width
        )
    rem_to_base, forbidden = mapped
    lf_to_raw = _lf_to_raw_offsets(base_o)
    rem_toks, rem_off = _tokens(rem_lf)
    text_toks, text_off = _tokens(text_o_lf)
    marks: list[PatchMark | DropMark] = []
    for tag, tr1, tr2, tt1, tt2 in SequenceMatcher(
        None, rem_toks, text_toks, autojunk=False
    ).get_opcodes():
        if tag == "equal":
            continue
        r1, r2 = rem_off[tr1], rem_off[tr2]
        t1, t2 = text_off[tt1], text_off[tt2]
        if r1 == r2:
            if r1 < len(rem_lf):
                i1 = i2 = rem_to_base[r1]
            else:
                i1 = i2 = rem_to_base[r1 - 1] + 1
        else:
            i1 = rem_to_base[r1]
            i2 = rem_to_base[r2 - 1] + 1
            if i2 - i1 != r2 - r1 or _overlaps(i1, i2, forbidden):
                return _vacate_and_append_origin_marks(
                    origin_place,
                    rem_text,
                    text_o,
                    reason,
                    sources,
                    wrap_width=wrap_width,
                )
        min_i, max_i = _segment_bounds(i1, i2, len(base_o_lf), forbidden)
        widened = _widen_to_unique(
            base_o_lf,
            text_o_lf,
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
                origin_place,
                rem_text,
                text_o,
                reason,
                sources,
                wrap_width=wrap_width,
            )
        lo, hi, tlo, thi = widened
        quoted = base_o[lf_to_raw[lo] : lf_to_raw[hi]]
        if base_o.count(quoted) != 1:
            return _vacate_and_append_origin_marks(
                origin_place,
                rem_text,
                text_o,
                reason,
                sources,
                wrap_width=wrap_width,
            )
        marks.append(
            _edit_mark(
                origin_place,
                base_o_lf,
                lo,
                hi,
                text_o_lf[tlo:thi],
                reason,
                sources,
                raw_text=base_o,
                old_piece=quoted,
            )
        )
    if not marks:
        return None
    sides = {"0": rem_text, **{str(idx + 1): m.change for idx, m in enumerate(marks)}}
    try:
        composed = compose_comment(
            origin_place.address,
            origin_place.anchor,
            base_o,
            sides,
            wrap_width=wrap_width,
        )
        if _norm_eol(composed) == text_o_lf:
            return marks
    except CannotCompose:
        pass
    return _vacate_and_append_origin_marks(
        origin_place, rem_text, text_o, reason, sources, wrap_width=wrap_width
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
    *,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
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
            wrap_width=wrap_width,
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
            dest_place,
            mover_mark,
            text_d,
            dest_reason,
            dest_sources,
            wrap_width=wrap_width,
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
    *,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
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
    dest_flat = cue_of(move.destination).path
    sources = _sources_for(origin_place, extra_places=(dest_place,))
    reason = _reason_for(origin_place, "moved")
    dest_reason = _reason_for(dest_place, reason)
    dest_sources = _sources_for(dest_place, extra_places=(origin_place,))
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
        wrap_width=wrap_width,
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
            wrap_width=wrap_width,
        )
        if attempt is not None:
            return attempt
    return [], {}, set(), set()


def _mark_for_place(
    place: Place, *, fallback_sources: tuple[Source, ...] = ()
) -> Mark | None:
    """Build the single `Mark` representing a non-move `place`, or None if blank."""
    if not place.changed:
        if place.base == "":
            return None
        return CleanMark(
            address=place.address,
            anchor=place.anchor,
            raw_text=place.base,
            reason=_reason_for(place, "unchanged"),
            sources=_sources_for(place, fallback_sources=fallback_sources),
        )
    text = place.text if place.text is not None else place.base
    reason = _reason_for(place, "settled")
    sources = _sources_for(place)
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
            move, by_address, wrap_width=proof.wrap_width
        )
        origin_flat = cue_of(move.origin).path
        marks_by_flat.setdefault(origin_flat, []).extend(emitted)
        for flat, extra in extra_by_flat.items():
            marks_by_flat.setdefault(flat, []).extend(extra)
        covered.update(origins)
        covered.update(dests)

    withdrawn_keys = {
        (move.origin, move.destination)
        for move in moves.values()
        if move.placement is Placement.WITHDRAWN
    }
    withdrawn_sources: dict[str, list[Source]] = {}
    if withdrawn_keys:
        for copy in proof.edit_copies:
            for sheet in copy.sheets:
                for mark in sheet.marks:
                    if (
                        isinstance(mark, MoveMark)
                        and (mark.address, mark.to) in withdrawn_keys
                        and mark.sources
                    ):
                        withdrawn_sources.setdefault(mark.address, []).extend(
                            mark.sources
                        )
                        withdrawn_sources.setdefault(mark.to, []).extend(mark.sources)

    for place in proof.places:
        if place.address in covered:
            continue
        flat = cue_of(place.address).path
        rel = rel_by_flat.get(flat)
        if rel is None:
            raise CannotTranscribe(
                (f"{CHIEF} {place.address}: page missing from proof readings",)
            )
        mark = _mark_for_place(
            place, fallback_sources=tuple(withdrawn_sources.get(place.address, ()))
        )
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
        wrap_width=proof.wrap_width,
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
        if _norm_eol(got) != _norm_eol(expected):
            mismatches.append(
                f"{CHIEF} {place.address}: synthesized text {got!r} disagrees"
                f" with decided text {expected!r}"
            )
    if mismatches:
        raise CannotTranscribe(tuple(mismatches))
