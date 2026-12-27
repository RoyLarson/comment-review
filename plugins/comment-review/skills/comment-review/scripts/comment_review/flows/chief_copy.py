"""Project a closed `MasterProof` forward into a post-fold `ChiefCopy`.

`synthesize_chief_copy(proof, root)` verifies page identities and confirms the
proof has zero undecided places and zero undecided moves, projects each decided
place into a `ChiefPlace` and each agreed move into a `ChiefMove`, and checks
both `ChiefCopy.deserialize` and `transcribe_chief` before returning.
"""

from copy import deepcopy
from pathlib import Path

from comment_review.desk.dispositions.table import DISPOSITIONS
from comment_review.desk.evaluate.move import moves_in
from comment_review.desk.proof.chief_copy import (
    CHIEF_COPY_FORMAT,
    ChiefCopy,
    ChiefMove,
    ChiefPlace,
    ChiefSheet,
    PlaceOutcome,
)
from comment_review.desk.proof.disposition import CHIEF, ORIGINAL
from comment_review.desk.proof.master_proof import MasterProof
from comment_review.desk.proof.move import Move, Placement
from comment_review.desk.proof.place import Place
from comment_review.desk.proof.source import Source as EvidenceSource
from comment_review.desk.proof.state import DECIDED, State
from comment_review.flows.bus import unclosed
from comment_review.flows.reading_context import admit_proof
from comment_review.flows.transcribe import (
    CannotAdmit,
    CannotTranscribe,
    transcribe_chief,
)
from comment_review.reading.addresser import cue_of, unflatten
from comment_review.reading.context import Imprint


def _dedupe_sources(items: list[EvidenceSource]) -> tuple[EvidenceSource, ...]:
    """Deduplicate sources preserving first-seen order."""
    seen: set[tuple[str, str, str]] = set()
    out: list[EvidenceSource] = []
    for item in items:
        key = (
            str(item.get("cite", "")),
            str(item.get("verbatim", "")),
            str(item.get("ran", "")),
        )
        if key in seen:
            continue
        seen.add(key)
        copy_item: EvidenceSource = {
            "cite": item["cite"],
            "verbatim": item["verbatim"],
        }
        if "ran" in item:
            copy_item["ran"] = item["ran"]
        out.append(copy_item)
    return tuple(out)


def _sources_for(
    place: Place,
    outcome: PlaceOutcome,
    *,
    allow_empty: bool = False,
) -> tuple[EvidenceSource, ...]:
    """Collect sources from ruling, filed marks, and turn answers."""
    collected: list[EvidenceSource] = []
    if place.disposition is not None:
        row = DISPOSITIONS[place.disposition.name]
        collected.extend(row.sources_of(place.disposition))
    for one in place.filed:
        collected.extend(one.mark.sources)
    for turn in sorted(place.answers):
        by_role = place.answers[turn]
        for role in sorted(by_role):
            collected.extend(getattr(by_role[role], "sources", ()))
    deduped = _dedupe_sources(collected)
    if deduped or outcome is PlaceOutcome.STANDS or allow_empty:
        return deduped
    raise CannotTranscribe(
        (f"{place.address}: chief copy place has no cited sources -- rule with --cite",)
    )


def _role_reason(place: Place, role: str) -> str:
    """Return `role`'s latest non-empty answer or mark reason at `place`."""
    for turn in sorted(place.answers, reverse=True):
        answer = place.answers[turn].get(role)
        reason = getattr(answer, "reason", "")
        if isinstance(reason, str) and reason.strip():
            return reason
    for one in place.filed:
        if one.role == role and one.mark.reason.strip():
            return one.mark.reason
    return ""


def _latest_reason(place: Place) -> str:
    """Pick the latest non-empty reason from answers or filed marks on `place`."""
    for turn in sorted(place.answers, reverse=True):
        by_role = place.answers[turn]
        for role in sorted(by_role):
            reason = getattr(by_role[role], "reason", "")
            if isinstance(reason, str) and reason.strip():
                return reason
    for one in place.filed:
        if one.mark.reason.strip():
            return one.mark.reason
    return ""


def _combined_reason(chief_reason: str, role_reason: str) -> str:
    """Preserve both the taken role's reason and any distinct chief reason."""
    if role_reason and chief_reason and role_reason != chief_reason:
        return f"{chief_reason}: {role_reason}"
    return role_reason or chief_reason


def _roles_and_reason(place: Place) -> tuple[tuple[str, ...], str]:
    """Derive surviving roles and reason for a settled `place`."""
    if place.disposition is not None:
        taken = place.disposition.taken_side
        if taken in ("", ORIGINAL, CHIEF):
            return (CHIEF,), place.disposition.reason
        return (taken,), _combined_reason(
            place.disposition.reason, _role_reason(place, taken)
        )
    roles = (
        tuple(sorted(place.sides))
        if place.sides
        else tuple(sorted({one.role for one in place.filed}))
    )
    return roles, _latest_reason(place)


def _place_outcome(place: Place) -> tuple[str, PlaceOutcome]:
    """Derive `(final_text, outcome)` for a place projected onto a `ChiefCopy`."""
    final_text = place.base if place.text is None else place.text
    if final_text == place.base:
        return final_text, PlaceOutcome.STANDS
    if final_text == "":
        return final_text, PlaceOutcome.DELETED
    return final_text, PlaceOutcome.SET


def _chief_place(place: Place) -> ChiefPlace:
    """Project one closed `Place` into a post-fold `ChiefPlace`."""
    final_text, outcome = _place_outcome(place)
    roles, reason = _roles_and_reason(place)
    sources = _sources_for(place, outcome)
    composed = dict(place.composed_sides) if len(place.composed_sides) >= 2 else {}
    return ChiefPlace(
        address=place.address,
        anchor=place.anchor,
        outcome=outcome,
        base=place.base,
        text=final_text,
        roles=roles,
        reason=reason,
        sources=sources,
        composed_sides=composed,
    )


def _chief_moves(proof: MasterProof) -> tuple[ChiefMove, ...]:
    """Project agreed moves from `proof`, emitting one entry per distinct snippet."""
    places = {place.address: place for place in proof.places}
    recorded: dict[str, Move] = {move.key: deepcopy(move) for move in proof.moves}
    hydrated = moves_in(places, recorded)
    out: list[ChiefMove] = []
    for key in sorted(hydrated):
        move = hydrated[key]
        if move.placement is not Placement.AGREED:
            continue
        if not move.filed:
            raise CannotTranscribe(
                (f"{key}: agreed move has no surviving mover mark on proof",)
            )
        origin_place = places.get(move.origin)
        if move.disposition is not None and move.disposition.taken_side in move.filed:
            roles = (move.disposition.taken_side,)
        elif (
            origin_place is not None
            and origin_place.disposition is not None
            and origin_place.disposition.taken_side in move.filed
        ):
            roles = (origin_place.disposition.taken_side,)
        else:
            roles = tuple(sorted(move.filed))
        by_snippet: dict[str, list[str]] = {}
        for role in roles:
            by_snippet.setdefault(move.filed[role].change, []).append(role)
        for snippet, group_roles in by_snippet.items():
            mark = move.filed[group_roles[0]]
            reason = (
                _combined_reason(move.disposition.reason, mark.reason)
                if move.disposition is not None
                else mark.reason
            )
            out.append(
                ChiefMove(
                    origin=move.origin,
                    destination=move.destination,
                    snippet=snippet,
                    roles=tuple(group_roles),
                    reason=reason,
                )
            )
    return tuple(out)


def _preview_chief_place(place: Place) -> ChiefPlace:
    """Project one `Place` for a pre-close `proof_<stage>` preview."""
    if place.state in DECIDED or (
        place.state is State.COMPOSED and place.text is not None
    ):
        final_text, outcome = _place_outcome(place)
        if len(place.composed_sides) >= 2:
            composed = dict(place.composed_sides)
        elif place.state is State.COMPOSED and len(place.sides) >= 2:
            composed = dict(place.sides)
        else:
            composed = {}
    elif place.state is State.CONTESTED:
        final_text = place.base
        outcome = PlaceOutcome.STANDS
        candidate = place.sides if len(place.sides) >= 2 else place.composed_sides
        composed = (
            dict(candidate)
            if len(candidate) >= 2 and len(set(candidate.values())) >= 2
            else {}
        )
    else:
        final_text = place.base
        outcome = PlaceOutcome.STANDS
        composed = {}
    roles, reason = _roles_and_reason(place)
    if not roles:
        roles = (CHIEF,)
    return ChiefPlace(
        address=place.address,
        anchor=place.anchor,
        outcome=outcome,
        base=place.base,
        text=final_text,
        roles=roles,
        reason=reason,
        sources=_sources_for(place, outcome, allow_empty=True),
        composed_sides=composed,
    )


def _admitted_imprints(proof: MasterProof) -> dict[str, Imprint]:
    """Admit `proof` page identities and require nonempty sha and reading."""
    imprints, bad_readings = admit_proof(proof)
    if bad_readings:
        raise CannotAdmit(tuple(one.text for one in bad_readings))
    missing_meta = [
        f"{path}: admitted proof metadata lacks sha or reading; regather"
        for path, imprint in sorted(imprints.items())
        if not imprint.sha.strip() or imprint.reading is None
    ]
    if missing_meta:
        raise CannotAdmit(tuple(missing_meta))
    for copy in proof.edit_copies:
        for sheet in copy.sheets:
            if sheet.path not in imprints:
                raise CannotAdmit(
                    (f"{sheet.path}: sheet is absent from admitted metadata; regather",)
                )
    return imprints


def _build_sheets(
    proof: MasterProof,
    imprints: dict[str, Imprint],
    project_place,
) -> tuple[ChiefSheet, ...]:
    """Build sorted `ChiefSheet` entries from `proof` using `project_place`."""
    known_paths = sorted(imprints)
    places_by_path: dict[str, list[ChiefPlace]] = {path: [] for path in known_paths}
    for place in sorted(proof.places, key=lambda one: one.address):
        rel = unflatten(cue_of(place.address).path, known_paths)
        if rel is None:
            raise CannotAdmit(
                (f"{place.address}: page is absent from proof metadata; regather",)
            )
        places_by_path[rel].append(project_place(place))
    return tuple(
        ChiefSheet(
            path=path,
            sha=imprints[path].sha,
            places=tuple(
                sorted(
                    places_by_path[path],
                    key=lambda one: (cue_of(one.address).cue, one.address),
                )
            ),
            reading=imprints[path].reading,
        )
        for path in known_paths
    )


def preview_chief_copy(proof: MasterProof) -> ChiefCopy:
    """Build an in-memory preview `ChiefCopy` from a pre-close `MasterProof`.

    Applies decided places and non-`to-come` composed places onto draft pages
    while leaving contested and `to-come` places at their base text. Contested
    and multi-role composed/agreed places retain their side texts for `.diff3`
    rendering.
    """
    imprints = _admitted_imprints(proof)
    sheets = _build_sheets(proof, imprints, _preview_chief_place)
    return ChiefCopy(
        format=CHIEF_COPY_FORMAT,
        stage=proof.stage,
        dispatched=proof.dispatched,
        sheets=sheets,
        moves=(),
        wrap_width=proof.wrap_width,
    )


def synthesize_chief_copy(proof: MasterProof, root: Path) -> ChiefCopy:
    """Build and wire-validate a post-fold `ChiefCopy` from a closed `MasterProof`.

    Verifies page identities first, refuses any unclosed place or undecided
    move, projects settled places and agreed moves forward without reconstructing
    marks, and confirms both `ChiefCopy.deserialize` and `transcribe_chief`.
    """
    imprints = _admitted_imprints(proof)
    remaining = unclosed(proof)
    if remaining:
        raise CannotTranscribe(tuple(remaining))

    known_paths = sorted(imprints)
    moves = _chief_moves(proof)
    for move in moves:
        for endpoint in (move.origin, move.destination):
            flat = cue_of(endpoint).path
            if unflatten(flat, known_paths) is None:
                raise CannotAdmit(
                    (f"{endpoint}: move endpoint page is absent from proof; regather",)
                )
    sheets = _build_sheets(proof, imprints, _chief_place)
    chief = ChiefCopy(
        format=CHIEF_COPY_FORMAT,
        stage=proof.stage,
        dispatched=proof.dispatched,
        sheets=sheets,
        moves=moves,
        wrap_width=proof.wrap_width,
    )
    back, problems = ChiefCopy.deserialize(f"chief({proof.stage})", chief.serialize())
    if back is None or problems:
        raise CannotTranscribe(tuple(problems))
    transcribe_chief(back, root)
    return back
