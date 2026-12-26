# P5 Solution Candidates (`P5-agent-2`)

## Stepping back: Impossible by design

P5 happens because `Place` and `Move` on `MasterProof` overload one mutable set of fields (`Place.state`, `Place.text`, `Place.filed`, `Move.placement`) to represent both:
1. **What the editorial roles filed and converged to at the end of turns**, and
2. **What a partial set of copy-chief dispositions produced after `Fold`**.

On Call 1 of incremental `disposition`, `decide_ends` (`src/comment_review/desk/evaluate/move.py:256-277`) destructively deletes untaken or withdrawn `MoveMark` entries from `Place.filed`, `_ruled` (`move.py:215-241`) overwrites `Move.placement` with `Placement.AGREED` or `Placement.WITHDRAWN` (which `placement_pass` at `move.py:130-131` then treats as irreversibly `FINAL`), and `dispositions_pass` (`src/comment_review/desk/evaluate/passes.py:427-466`) overwrites `Place.state` with `State.STANDS` and `Place.text` with chief prose. Call 2's pre-checks in `_on_dispositions` (`src/comment_review/flows/bus.py:462-500`) then inspect those serialized post-disposition values as if the roles had produced them, while line 559 checks `corrections_in_rulings` only on `applied` (the current invocation's single ruling) and `commands/disposition.py:182-192` skips `DispositionsWritten` entirely when `not args.address` and `not unclosed(proof)`.

**What makes P5 impossible by design**:
Once turns end, the editorial roles' record $R$ (every mark filed in Stage 4, every turn answer on places and moves, and the resulting role outcomes) is **immutable** -- `disposition` has no write path to it. Copy-chief rulings are a separate, keyed, replaceable overlay map $D$ (`slot_key -> Disposition`). Every `disposition` invocation updates only $D_{k} = \text{update}(D_{k-1}, \text{ruling})$ and computes the stage state as a pure function $\text{evaluate}(R, D_k)$, checking every invariant -- move openness, place carry-forward vs role-decided state, no-op recast against role-decided text, agreed-move end constraints, and `f`-place human approvals -- against $(R, D_k)$ as a whole. Because $R$ is never mutated and $\text{evaluate}(R, D_k)$ never reads $\text{evaluate}(R, D_{k-1})$, earlier chief rulings can never masquerade as role decisions, untaken role filings can never be stripped, ruling admissibility is history- and order-independent, and no earlier `f`-place ruling can be skipped on a later fold.

### Approaches explored and dropped

1. **Boolean provenance flags (`ruled_by_chief: bool`) on mutated post-fold `Place` / `Move` records (dropped)**: Even if `_on_dispositions` knew an earlier call ruled a place, `decide_ends` has already stripped untaken/withdrawn `MoveMark`s from `Place.filed`, and an earlier `RecastRuling` on a role-decided place has already overwritten the role-decided `Place.text` needed for both distinguishing carry-forward vs role-decided admissibility and checking `"nothing to recast -- the prose is the text the roles decided"`.
2. **Validating place rulings against a pure zero-dispositions fold that ignores prior committed `move.disposition`s (dropped)**: When an undecided move's placement was ruled in Call 1 (`ruling1.json`), a zero-dispositions fold leaves that move `UNDECIDED` and `hold_ends` (`move.py:389-411`) resets both ends to `State.TO_COME`, falsely refusing Call 2's end-wording ruling with `"an end of an undecided move"`. Place rulings must be evaluated against role marks/answers *under active committed move placements* (Passes 1-7 before `dispositions_pass`).
3. **Allowing a new move-placement ruling and an end-wording ruling for that move in the same `DispositionsWritten` message (dropped)**: `docs/the-turn.md:337-355` (`Process: #195, #200, #201`) and `tests/test_bus.py:1318-1338` (`test_a_ruling_at_an_end_of_an_undecided_move_is_refused`) require an undecided move's placement to commit first so its carried-forward ends can be read before ruling end words. Evaluating place admissibility under *prior committed* move dispositions preserves this refusal while allowing any subsequent call to rule or revise either the ends or the move placement.

---

## Candidate 1 (Best Possible End Result): Immutable `Place.filed` + Separated Role-Phase / Chief-Ledger Evaluation in `desk`

### How it works and how it changes the machinery

This candidate removes destructive filing mutation and single-field state conflation from `desk` so the domain model directly matches the two-layer architecture (`DP3`, `DP4.1`, `DP4.2`, `DP5`, `DP9`):

1. **Make `Place.filed` immutable and derive `Place.active_filed` (`src/comment_review/desk/proof/place.py`, `src/comment_review/desk/evaluate/move.py`, `src/comment_review/desk/evaluate/passes.py`)**:
   - Change `Place.filed` to an immutable `tuple[Filed, ...]` holding every mark any role filed touching that address in Stage 4 (`flows/places.py:places_of`). Nothing in `desk` or `flows` ever deletes entries from `Place.filed`.
   - Add derived transient/fold attribute `Place.active_filed: tuple[Filed, ...]` (initialized to `Place.filed` at fold start). `decide_ends` (`desk/evaluate/move.py:256-277`) filters `end.active_filed` instead of mutating `end.filed`.
   - `marks_pass`, `_by_role`, `_anchor_reasons`, and `_settled_single_side` in `desk/evaluate/passes.py` (plus `flows/chief_copy.py` and `flows/proof_views.py:72`) read `place.active_filed`, while `moves_in` (`desk/evaluate/move.py:55-69`) reads `place.filed` -- guaranteeing every mover that filed a move in Stage 4 remains discoverable across any chain of `ruling<k>.json` saves without scanning back into `edit_copies`.

2. **Separate role move placement from chief placement ruling (`src/comment_review/desk/evaluate/move.py`, `src/comment_review/desk/proof/move.py`)**:
   - Split `placement_pass` (`move.py:78-201`) into:
     - `role_placement_pass(move, places, turn, *, downstream_readers=False) -> Move`: derives `move.movers`, `move.owed`, `move.reasons`, and `move.role_placement` (or pre-ruling `move.placement`) purely from `move.filed`, `_deferring_on` (over `end.filed`), and `move.answers` up to `turn`. It never reads `move.disposition` and only preserves a pre-set `FINAL` placement when `move.disposition is None and not move.answers` (for synthetic unit-test stubs such as `tests/test_move.py:284`).
     - `apply_move_disposition(move)` (`_ruled`, `move.py:215-241`): overlays `move.disposition` onto `role_placement_pass`'s result when `move.disposition is not None`.

3. **Persist chief rulings as an explicit replaceable `dispositions` ledger on `MasterProof` and decompose `decide` at its natural pass boundary (`src/comment_review/desk/proof/master_proof.py`, `src/comment_review/desk/evaluate/passes.py`, `src/comment_review/desk/work/fold.py`)**:
   - `MasterProof` carries the active chief ledger (`dispositions: Mapping[str, Disposition]`, keyed by `place.address` or `move.key`, serialized as `"dispositions"` and backward-compatibly populated from `place.disposition` / `move.disposition` when deserializing older proofs, while still stamping `place.disposition` and `move.disposition` onto folded `places` / `moves` so downstream readers see one consistent shape).
   - Factor `passes.py:decide` (`lines 468-517`) into its three existing logical stages without duplicating pass logic:
     1. `decide_role_moves(places, moves, turn, *, downstream_readers=False)`: runs `role_placement_pass` on every move with zero chief dispositions.
     2. `decide_before_place_dispositions(places, moves, turn, *, downstream_readers=False)`: runs Passes 1-7 (`role_placement_pass` + `apply_move_disposition`, `decide_ends` onto `active_filed`, `marks_pass`, `answers_pass` for `1..turn`, `keep_movers`, `cover_ends`, `hold_ends`) with `place.disposition` withheld -- yielding each place's exact pre-place-disposition `state`, `text`, `sides`, `owed`, and `question` under the active move placements.
     3. `decide_place_dispositions(places, moves)`: runs Passes 8-9 (`dispositions_pass` and `keep_ends`).
     `decide(...)` simply runs (2) then (3).

4. **Consolidate row-specific disposition rules into `DISPOSITIONS` and `Disposition` (`src/comment_review/desk/dispositions/table.py`, `src/comment_review/desk/proof/disposition.py`)**:
   - Add `checks_sources: ClassVar[bool] = False` (set `True` on `RecastRuling`) and `matter_prose() -> str | None` on `Disposition` (`None` on `TakenInRuling`, `self.prose` on `RecastRuling`), and add `reads: Callable[[Disposition, Place], tuple[str, ...]]` on `DispositionRow` in `desk/dispositions/table.py` (matching `Row.reads` in `desk/marks/table.py`).
   - `"recast"`'s `DispositionRow.reads` owns the decided-place no-op check: when `place.state in DECIDED` and `disposition.prose == (place.base if place.text is None else place.text)`, return `("nothing to recast -- the prose is the text the roles decided",)`.
   - Removes `isinstance(disposition, RecastRuling)` branches from both `flows/bus.py:489, 500` and `flows/human.py:182` (`DP3`, `A9`).

5. **Order-independent ledger update and full-ledger `f`-place verification (`src/comment_review/flows/bus.py`, `src/comment_review/commands/disposition.py`, `src/plugin/skills/comment-review/SKILL.md`)**:
   - In `_on_dispositions` (`flows/bus.py:413-580`):
     1. Start from fresh clones of `proof.places` and `proof.moves`, extracting `prior_move_dispositions` and `prior_place_dispositions` from `proof`.
     2. Compute `role_moves` via `decide_role_moves` (zero chief dispositions) and `pre_places` via `decide_before_place_dispositions` under `prior_move_dispositions` (and zero `place_dispositions`).
     3. Validate incoming `message.dispositions` (`read_disposition`, single-message `slot in ruled`):
        - Move ruling (`disposition.to != ""`): check `role_move is not None and is_open(role_move)` against `role_moves` (not serialized `proof.moves`!). Set `next_move_dispositions[key] = disposition`. If `prior_move_disp` existed on `key` and `prior_move_disp.taken_side != disposition.taken_side`, drop stale `next_place_dispositions` at `role_move.origin` and `role_move.destination` (unless re-ruled in the current message).
        - Place ruling (`disposition.to == ""`): check against `pre_place = pre_places.get(disposition.address)` (`State.TO_COME`, `row.can_close`, `disposition.checks_sources`, `row.reads(disposition, pre_place)`), then set `next_place_dispositions[disposition.address] = disposition`.
     4. If `not message.dispositions`: re-evaluate `pre_places` / `pre_moves` under `next_move_dispositions` and report every unruled open move and unruled `CARRIED` place.
     5. Run `corrections_in_rulings(list(next_place_dispositions.values()), message.human)` across **all active place dispositions** in `next_place_dispositions`.
     6. Roll back on any `problems` or `asks`; otherwise run `Fold` from un-disposed places/moves stamped with `next_move_dispositions` and `next_place_dispositions`, committing the updated ledger and folded projections.
   - In `commands/disposition.py:182-193`: when `not args.address`, always run `out, result = handle(DispositionsWritten(proof, [], human, root=root))` before `write_chief_copy`.

### Rules, thresholds, special cases, and owner decisions

- **Rules added**:
  1. **Dependent move-end disposition clearing** when `taken_side` changes on an incremental move placement ruling.
  2. **Pre-existing `State.REFUSED` preservation**.
- **Thresholds added**: None.
- **Owner decisions**:
  1. Optional `--clear` flag on `commands/disposition.py` for removing an earlier incremental `recast` on a role-decided place.
  2. Whether to serialize top-level `"dispositions"` alongside per-place/per-move `"disposition"` entries on `MasterProof`.

### What happens with the next case nobody has seen

- **Absorbed by design**: Arbitrary chains of revisions, two moves landing at the same destination, three-mover contests, and `f`-place recasts followed by unrelated rulings or `--out`-only closes.

---

## Candidate 2: Canonical Two-Phase Re-derivation over Unchanged `MasterProof` & `Place` Shapes (Zero Wire or Downstream Change)

### How it works and how it changes the machinery

1. **Rehydrate stripped `MoveMark` filings from `MasterProof.edit_copies` at `_on_dispositions` entry (`src/comment_review/flows/places.py` / `src/comment_review/flows/bus.py`)**:
   - Add `rehydrate_move_filings(proof: MasterProof, places: dict[str, Place]) -> None` walking `(c, s, m)` across `proof.edit_copies` for `MoveMark` instances and re-inserting any missing `Filed(copy.role, mark, touch, (c, s, m))` entries onto `places[address].filed` in canonical `(c, s, m)` order.
2. **Unfreeze chief-ruled moves in `placement_pass` (`src/comment_review/desk/evaluate/move.py:130-131`)**:
   - Change `if move.placement in FINAL: return move` to `if move.placement in FINAL and move.disposition is None: return move`.
3. **Decompose `passes.py:decide`, move `RecastRuling` row checks into `DISPOSITIONS` / `Disposition`, validate against pre-disposition phases, and check all active `f`-place rulings**:
   - Identical to Candidate 1 Steps 3-5, while keeping `MasterProof`, `Place.filed`, `flows/chief_copy.py`, and `flows/proof_views.py` unchanged on wire and at rest.

---

## Notes on interactions with other chosen problems

- **Interaction with `P1` (`flows/chief_copy.py`)**: Under Candidate 1, `chief_copy.py` reads `place.active_filed`; under Candidate 2, `chief_copy.py` is untouched.
- **Interaction with `P4` (`flows/human.py`, `commands/human.py`)**: Both candidates pass all active chief rulings to `corrections_in_rulings`.
- **Interaction with `P13` (`flows/proof_views.py`)**: Under Candidate 1, `proof_views.py:72` reads `place.active_filed`.
- **Interaction with `P19` and `P22` (`src/comment_review/desk/evaluate/passes.py`)**: Line-disjoint from `composed_side` and `_wrap_key`/`_unify_wraps`.
