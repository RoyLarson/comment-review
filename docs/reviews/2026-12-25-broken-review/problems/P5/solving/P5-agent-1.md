# Solution Candidates for P5 (`P5-agent-1`)

## Impossible by design

P5 happens because Stage 5 stores two distinct domain layers -- (1) what the editorial roles filed and converged to at the end of turns, and (2) what the copy chief ruled afterward -- inside a single mutable `(Place.state, Place.text, Place.filed, Move.placement)` projection on `MasterProof`, and then feeds that post-disposition output back in as the pre-disposition input of the next incremental `disposition` invocation.

P5 becomes **impossible by design** when:
1. **The post-turn editorial-role outcome is immutable** once turns end: no chief disposition ever mutates or prunes the roles' `Filed` entries (including untaken or withdrawn movers' `MoveMark`s), role-proposed `sides`, role-decided `text`, role `Place.state`, or role `Move.placement`.
2. **Copy-chief rulings are an idempotent overlay map** (`move_key -> Disposition`, `place_address -> Disposition`), and every `disposition` call evaluates **one pure function** `evaluate(immutable_role_baseline, active_dispositions, human_answers)` from scratch rather than stepping a mutated post-disposition snapshot forward or validating only the current CLI call's single-item delta (`applied`).

Under that architecture:
- An earlier chief `taken_in` or `recast` can never be mistaken for a role decision, because admissibility (`is_open(move)`, `DISPOSITIONS[name].can_close(state)`, and no-op `recast` comparison against the roles' decided text) reads the pre-place-disposition reduction of the immutable role baseline, where chief place rulings do not exist.
- Untaken or withdrawn `MoveMark` filings can never be lost on intermediate `ruling<k>.json` saves, because `decide_ends` filters only the derived working projection, never the stored role baseline.
- An earlier `f`-place `RecastRuling` can never bypass `human.toml` on a later `disposition` call, because `corrections_in_rulings` runs over the entire active disposition map on every fold.

*(Dropped approach: a caller-side pre-pass inside `flows/bus.py:_on_dispositions` that leaves `ruling<k>.json` overwriting `Place.state`/`Place.text`/`Move.placement` and pruning `Place.filed` on disk while trying to patch around `move.py:130` locally in `bus.py`. Dropped because intermediate saved proofs still lose untaken `MoveMark` pointers from `Place.filed`, still conflate role-decided text with earlier chief recasts on serialized `Place` records, and keep disposition-row admissibility duplicated in `flows/bus.py` outside `desk`.)*

---

## Candidate 1 (Best possible end result): Immutable Post-Turn Role Baseline on `MasterProof` + Table-Dispatched Two-Phase `desk` Reducer

### How it works and how it changes the machinery

1. **Freeze the post-turn role baseline on `MasterProof` (`src/comment_review/desk/proof/master_proof.py`)**
   - Add optional baseline fields `role_places: tuple[Place, ...] | None = None` and `role_moves: tuple[Move, ...] | None = None` to `MasterProof`, with properties:
     - `baseline_places -> tuple[Place, ...]`: returns `self.role_places if self.role_places is not None else self.places`.
     - `baseline_moves -> tuple[Move, ...]`: returns `self.role_moves if self.role_moves is not None else self.moves`.
   - When `_on_copies` (`collate`) or `_on_answers` (`turn`) commits, `role_places` and `role_moves` remain `None` (no chief rulings exist yet, so `places` and `moves` *are* the role baseline, and `proof0.json`..`proof<t>.json` add zero extra wire keys).
   - When `_on_dispositions` commits onto `ruling<k>.json`, `next_proof` preserves `role_places = proof.baseline_places` and `role_moves = proof.baseline_moves` (frozen from before the first chief ruling, with `disposition = None` on every baseline place and move and every mover's `Filed` pointer intact), while writing the folded post-disposition projection to `places` and `moves`.
   - `MasterProof.serialize()`, `MasterProof.deserialize()`, and `referenced_reading_problems()` include `role_places` and `role_moves` whenever non-`None` (using the existing `_places_in` and `_moves_in` helpers, so `Filed` pointers resolve against `edit_copies` with zero inline-mark duplication). Existing proofs without those keys deserialize cleanly with `None`.
   - Existing consumers of `MasterProof.places` and `MasterProof.moves` (`unclosed`, `counted`, `turn_of`, `synthesize_chief_copy`) continue reading the effective folded state unchanged, while intermediate `ruling<k>.json` files retain the complete pre-disposition role record alongside active rulings (Criterion 1).

2. **Split `decide` into its two domain phases and consolidate row rules into `DISPOSITIONS` (`src/comment_review/desk/evaluate/passes.py`, `src/comment_review/desk/evaluate/move.py`, `src/comment_review/desk/dispositions/table.py`, `src/comment_review/desk/proof/disposition.py`)**
   - Factor `desk/evaluate/passes.py:decide` into two composable public phases (matching `DP5`):
     - `decide_roles(places, moves=None, turn=0, *, downstream_readers=False) -> dict[str, Place]`: runs passes 1--7 (`placement_pass`, `decide_ends`, `marks_pass`, `answers_pass` for `1..turn`, `keep_movers`, `cover_ends`, `hold_ends`). Given a fresh clone of `(baseline_places, baseline_moves)` with active `move.disposition`s attached and `place.disposition = None`, `decide_roles` produces the exact pre-place-disposition state of every place (including placed move ends transitioned out of `State.TO_COME` and lone-move ends settled by `cover_ends`).
     - `decide_dispositions(places, moves=None) -> dict[str, Place]`: runs passes 8--9 (`dispositions_pass`, `keep_ends`).
     - `decide(...)` calls `decide_roles(...)` then `decide_dispositions(...)`, preserving all existing direct callers and tests (`Fold.run()`, `tests/test_passes.py`, `tests/test_move_ends_at_the_fold.py`).
   - Consolidate per-row disposition validation into `desk/dispositions/table.py` (`DispositionRow`) and `desk/proof/disposition.py` (`Disposition`), removing `isinstance(disposition, RecastRuling)` branches from `flows/bus.py` (`DP3`, `A9`):
     - Expose `sources` (`tuple[Source, ...]`, `()` on `Disposition`, `self.sources` on `RecastRuling`) and `matter_prose` (`str | None`, `None` on `Disposition`, `self.prose` on `RecastRuling`) polymorphically on `Disposition` (so both `flows/bus.py` and `flows/human.py:corrections_in_rulings` dispatch without subtype `isinstance`).
     - Add a row validation hook on `DispositionRow` (e.g., `reads(disposition, place_state, decided_text, *, has_contributing_sources) -> tuple[str, ...]`, paralleling `INSTRUCTIONS[...].reads`):
       - `"taken_in"` row: returns `()`.
       - `"recast"` row: checks `place_state in DECIDED and disposition.prose == decided_text` -> `("nothing to recast -- the prose is the text the roles decided",)`, and `not disposition.sources and not has_contributing_sources` -> `("recast needs --cite when this place has no contributing sources",)`.

3. **Evaluate the accumulated disposition map over the immutable role baseline in `flows/bus.py:_on_dispositions`**
   - Extract active rulings already saved on `message.proof`:
     - `move_rulings = {m.key: m.disposition for m in message.proof.moves if m.disposition is not None}`
     - `place_rulings = {p.address: p.disposition for p in message.proof.places if p.disposition is not None}`
   - Clone `base_places` and `base_moves` from `message.proof.baseline_places` and `message.proof.baseline_moves` (with `moves_in(base_places, base_moves)` populating all movers from the unpruned baseline `Filed` lists).
   - Parse `message.dispositions` via `read_disposition`, enforcing the single-message duplicate-slot check (`slot in ruled` -> `"ruled more than once in this message"`).
   - Process incoming move placement rulings (`disposition.to` non-empty) against `base_moves`:
     - Check `base_move is not None and is_open(base_move)` on `base_moves` (the post-turn role baseline). Moves the roles decided (`AGREED`/`WITHDRAWN` with `disposition=None`) are refused with `"not an open move"`; moves the roles left `OPEN` or `CONTESTED` remain revisable across any number of incremental calls (`taken_in --side <mover_1>` -> `taken_in --side <mover_2>` or `--side original`, Criterion 3).
     - **Dependent move-end reset**: when `key` already had a `prior = move_rulings.get(key)` and `prior.taken_side != disposition.taken_side`, remove `place_rulings.pop(base_move.origin, None)` and `place_rulings.pop(base_move.destination, None)` before applying incoming place rulings.
     - Store `move_rulings[key] = disposition`.
   - Derive pre-place-disposition states `pre_places`, `pre_moves` from a fresh clone of `(base_places, base_moves)`:
     - Attach `move.disposition = move_rulings.get(key)` onto `pre_moves`.
     - If `move_rulings` is non-empty, run `decide_roles(pre_places, pre_moves, turn=turn, downstream_readers=message.proof.downstream_readers)` so placed moves' ends leave `State.TO_COME` with active `MoveMark` filings (`decide_ends`) and lone-move end settlement (`cover_ends`) applied.
   - Validate incoming place rulings against `pre_places`:
     - Refuse `pre_place.state is State.TO_COME` (`"an end of an undecided move -- rule the move's placement, and this end's words once it is placed"`).
     - Check `row = DISPOSITIONS[disposition.name]` `row.can_close(pre_place.state)` against `pre_place.state`.
     - Run `row.reads(...)` against `pre_place` (`decided_text = pre_place.base if pre_place.text is None else pre_place.text`) and run `cited_problems` when `disposition.sources` is non-empty.
     - Store `place_rulings[disposition.address] = disposition`.
   - When `not message.dispositions`: check unruled open moves in `pre_moves` and unruled carried-forward places in `pre_places` lacking a ruling in `move_rulings` / `place_rulings`.
   - Run `corrections_in_rulings([place_rulings[a] for a in sorted(place_rulings)], message.human)` across **all active place rulings** on the proof (Criterion 4). Roll back without writing any file if `problems` or `asks` is non-empty (Criterion 5).
   - Attach `move_rulings` and `place_rulings` onto a fresh clone of `(base_places, base_moves)` and run `Fold(..., turn=turn, downstream_readers=...).run()`, committing `next_proof` with `role_places=message.proof.baseline_places` and `role_moves=message.proof.baseline_moves`.

4. **What else changes beyond `backend` if adopted in full**
   - In `src/plugin/skills/comment-review/SKILL.md:608-622` (`agents` lane): once Criterion 4 enforces `f`-place matter approvals across *all* active chief rulings through stage close, any subsequent `disposition` call on a stage that earlier approved an `f`-place chief `recast` must also pass `--human "<run-dir>/human.toml"` (matching `collate` and `turn`).

### Rules, thresholds, special cases, and project-owner decisions

- **Rules / special cases added**:
  - **Dependent move-end invalidation rule**: changing an existing `move.disposition` to a different `taken_side` clears prior `place.disposition` entries on `move.origin` and `move.destination` (unless re-supplied in the same message).
  - **Optional wire fields on intermediate/post-disposition `MasterProof`**: `role_places` and `role_moves` are omitted (`None`) on `collate`/`turn` proofs and written once chief dispositions commit.
  - Zero thresholds or heuristics added.
- **Decisions left for the project owner**:
  1. **Silent reset vs advisory notice when a move placement revision clears prior end rulings**.
  2. **Whether `disposition` should allow withdrawing a `recast` on a role-decided place in place** via an explicit `--withdraw` flag.

### What happens with the next case nobody has seen

- **Absorbed by design**:
  - Arbitrary multi-step re-ordering or oscillation of place rulings (`taken_in role_a` -> `recast` -> `taken_in original` -> `taken_in role_b`).
  - Multi-mover and shared-destination moves (`b1 -> b5` and `b3 -> b5` both targeting `b5`) where one move's placement is switched from `mover_1` to `mover_2` or `original` after `b5` was ruled.
  - Out-of-band edits to `human.toml` declining a previously approved `f`-place `recast` before the final `disposition` call.
- **Would need a ruling**:
  - Clearing a `recast` on a role-decided place back to the roles' decided text without going back to the prior proof file if `--withdraw` is not added.

---

## Candidate 2: Dual-Layer `Place` and `Move` Aggregates (Role Fields Retained Beside Effective Fold Fields, Single `places`/`moves` Tuple)

### How it works and how it changes the machinery

Instead of adding `role_places` and `role_moves` at the `MasterProof` container level, Candidate 2 keeps a single `places` tuple and a single `moves` tuple on `MasterProof` and stops `Place` and `Move` from overwriting their role-level inputs and outcomes in place (`role_filed`, `role_state`, `role_text`, `role_placement`).

---

## Candidate 3: Zero-Wire-Change On-Demand Re-Derivation from `MasterProof.edit_copies` and Turn `answers`

### How it works and how it changes the machinery

Candidate 3 keeps `MasterProof`, `Place`, and `Move` wire schemas completely unchanged and re-derives pre-disposition role state in memory on each `_on_dispositions` call from the immutable inputs `MasterProof` already stores (`edit_copies`, `Place.base`/`anchor`/`readers`/`answers`, and `Move.answers`).

---

## Why Candidate 1 is marked as the best possible end result

Candidate 1 solves the root domain-model cause (`D4`, `W4`, `C8`, `A9`, and `W3` item 4) directly rather than reconstructing destroyed state after the fact:
- What the editorial roles left at the end of turns (`role_places`, `role_moves`) and what the copy chief ruled (`places`, `moves` with dispositions folded) are explicitly distinct on every intermediate `ruling<k>.json` proof (Criterion 1).
- `Place` and `Move` stay single-purpose aggregates without double-booking every field, and `collate`/`turn` proofs pay zero serialization overhead (`role_places=None`, `role_moves=None`).
- Every incremental `disposition` invocation becomes a pure reduction of `(baseline, active_move_rulings, active_place_rulings, human_answers)` through `desk`'s two-phase `decide_roles` + `decide_dispositions` pipeline and `DISPOSITIONS` table, satisfying Criteria 1--5 with zero heuristic state reconstruction.

---

## Notes for the coordinator (interactions with other chosen problems and lanes)

1. **Interaction with `P4` (`flows/human.py`, `commands/human.py`) and `agents` lane (`SKILL.md:608-622`)**:
   - `P4` and `P5` share `W3`: `P5` fixes `flows/bus.py:559` so `corrections_in_rulings` checks all active chief rulings rather than only the current invocation's `applied` list.
2. **Interaction with `P1` (`flows/chief_copy.py`, Stage 5 closing boundary)**:
   - All three `P5` candidates preserve the post-disposition folded `places` and `moves` on committed `MasterProof`s, so `synthesize_chief_copy` continues to work unchanged.
3. **Interaction with `P19` and `P22` (`src/comment_review/desk/evaluate/passes.py`)**:
   - `P5` touches `dispositions_pass` and splits `decide` into `decide_roles` + `decide_dispositions` (`passes.py:427-517`), which is line-disjoint from `P19`/`P22`'s `composed_side`, `_wrap_key`, `_unify_wraps`, and `_from_sides` sites (`passes.py:79-136, 519-807, 870`).
4. **Scope boundary on `A9`**:
   - Candidate 1 resolves `A9`'s disposition-side table bypass (`isinstance(disposition, RecastRuling)` in `flows/bus.py` and `flows/human.py`) inside `desk/dispositions/table.py` and `desk/proof/disposition.py`.
