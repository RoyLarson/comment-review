# Solution Agent Report -- P5 (`P5-agent-3`)

## Impossible by Design & Dropped Directions

### What makes P5 impossible by design
P5 exists because `MasterProof` uses a single set of mutable fields (`Place.state`, `Place.text`, `Place.sides`, `Place.filed`, and `Move.placement`) as both:
1. the **editorial-role outcome** produced by `collate` and `turn`, and
2. the **post-disposition folded result** produced after applying copy-chief rulings.

When `decide` runs on incremental call $k$, `dispositions_pass` overwrites `Place.state` with `State.STANDS` and `Place.text` with the chief's text, `_ruled` overwrites `Move.placement` with `Placement.AGREED` or `Placement.WITHDRAWN` (which `placement_pass` then treats as sticky via `if move.placement in FINAL: return move`), and `decide_ends` destructively deletes untaken or withdrawn `MoveMark` entries from `Place.filed` (which is why `if move.placement in FINAL: return move` was added in the first place -- without `MoveMark`s in `Place.filed`, replaying a mover's turn `withdraw` in `placement_pass` would have failed with `"only the role that filed a move withdraws it"`). Meanwhile, `_on_dispositions` pre-validates only the newly arriving ruling against those serialized post-disposition fields and passes only the current call's `applied` list to `corrections_in_rulings`.

The problem becomes **impossible by design** when:
1. **Editorial facts are immutable inputs** (every role's filed marks and every turn's answers are never overwritten or pruned by chief rulings),
2. **Chief rulings are an upsertable map keyed by slot** (`move_key -> Disposition`, `address -> Disposition`), and
3. **Stage evaluation is a pure, idempotent two-phase function** `decide(editorial_facts, active_dispositions)`: Phase 1 reduces `(role_filings, turn_answers) -> editorial_outcome`, and Phase 2 validates and reduces `active_dispositions` (plus full-set `f`-place matter approvals) strictly over Phase 1's `editorial_outcome`. Under a pure function of `(editorial_facts, active_dispositions)`, intermediate snapshot history cannot leak into admissibility or outcome: applying `[R1]`, `[R2]`, `[R1']` across three CLI invocations is mathematically identical to applying `[R1', R2]` on the post-turn proof.

### Explored and dropped approaches
- **External chief-rulings ledger file (`--rulings` / `--dispositions` sidecar leaving `MasterProof` untouched until close)**: Dropped. `Process: #434` and `tests/gates/test_shipped_no_backdoors.py` prohibit raw ruling-container flags on `disposition`, and `SKILL.md:608-628` + `commands/disposition.py` require chaining unclosed `MasterProof` snapshots via `--proof P_k.json --proof-out P_{k+1}.json` (Criterion 5).
- **Caller-only pre-pass in `flows/bus.py:_on_dispositions` (re-running `marks_pass` + `answers_pass` before checking rulings without changing `Place.filed` pruning or `placement_pass`)**: Dropped. Once Call 1 saves `ruling1.json`, `decide_ends` (`desk/evaluate/move.py:271-276`) has already deleted untaken or withdrawn `MoveMark`s from `Place.filed` and `placement_pass` (`move.py:130-131`) refuses to re-derive `FINAL` placements, so a `flows/bus.py`-only pre-pass still loses rival/withdrawn movers and cannot revise or withdraw an earlier move placement (Criteria 1, 3).

---

## Candidate 1 [Best possible end result]: Pure Two-Phase Stage Reducer with Immutable `Place.filed`, Computed `standing_filings`, and Table-Owned `DISPOSITIONS` Rules

### How it works and how it changes the machinery
1. **Make `Place.filed` immutable (`tuple[Filed, ...]`) and replace `decide_ends` list deletion with `standing_filings(place, moves)`** (`src/comment_review/desk/proof/place.py`, `src/comment_review/desk/evaluate/move.py`):
   - `Place.filed` means what its name says: every mark filed at that place by the editorial roles (`places_of`), never mutated in place by `decide_ends`. On `MasterProof` JSON wire, `"filed"` keeps its existing `{copy, sheet, mark, touch}` pointer format and now always retains every mover's `MoveMark` across turns and incremental `disposition` saves without adding new wire fields.
   - Replace `decide_ends(move, places)`'s destructive `end.filed = [...]` assignment (`desk/evaluate/move.py:256-277`) with a pure helper `standing_filings(place, moves) -> tuple[Filed, ...]` (or transient derived field `place.standing` populated during `decide`), containing all non-move filings plus `MoveMark` filings whose `Move` is either undecided or `Placement.AGREED` with `one.role in move.movers`.
   - Delete `if move.placement in FINAL: return move` in `placement_pass` (`desk/evaluate/move.py:130-131`). Because `moves_in` (`move.py:34-75`) scans `place.filed` and always recovers every originally filed `MoveMark`, `placement_pass` cleanly replays `move.answers` up to `turn` on every turn and every `disposition` call.

2. **Split `decide` (`src/comment_review/desk/evaluate/passes.py`) into two explicit phases**:
   - **Phase 1 -- `decide_roles(places, moves, turn, *, downstream_readers)`**:
     - Runs `placement_pass` on every move *without* applying `move.disposition` (computing each move's `role_placement` and `role_movers`).
     - Evaluates `marks_pass` (reading `standing_filings` under role-decided moves) and `answers_pass` for `1..turn`, followed by `keep_movers` and `hold_ends` (holding ends `State.TO_COME` for moves whose `role_placement` is not `FINAL`).
     - Captures each move's editorial outcome `(role_placement, role_movers)` and each place's editorial outcome `(role_state, role_text, role_sides, role_owed, role_question)`.
   - **Phase 2 -- `decide_dispositions(places, moves, turn, *, downstream_readers)`**:
     - **Step 2a (Move placement dispositions)**: For each move carrying `move.disposition`, validates admissibility against `role_placement` (`role_placement in UNDECIDED`; if the roles themselves already settled the move as `AGREED` or `WITHDRAWN`, sets `Placement.REFUSED` / `"not an open move"`), then applies `_ruled(move, move.disposition)` over `role_movers`. For moves finalized by `move.disposition`, re-evaluates their endpoints (`marks_pass` over updated `standing_filings`, `answers_pass(1..turn)`, `keep_movers`, `cover_ends`, `hold_ends`). The resulting state on every place is its exact **pre-place-disposition state** `(pre_state, pre_text, pre_sides)` -- reflecting editorial turns plus active move placements, and zero place dispositions.
     - **Step 2b (Place dispositions via `DISPOSITIONS`)**: Consolidates row-specific disposition validation into `DispositionRow` (`src/comment_review/desk/dispositions/table.py`), eliminating caller-side `isinstance(disposition, RecastRuling)` branches in `flows/bus.py` (`DP3` / `A9`):
       - `DispositionRow` declares `closes: frozenset[State]`, `sets`, `needs_sources: bool` (`False` for `taken_in`, `True` for `recast`), and `reads(disposition, base, pre_state, pre_text) -> tuple[str, ...]` (owning `recast`'s no-op check: when `pre_state in DECIDED` and `disposition.prose == (base if pre_text is None else pre_text)`, refuses `"nothing to recast -- the prose is the text the roles decided"`).
       - Validates each active `place.disposition` against `(pre_state, pre_text, pre_sides)` -- refusing `State.TO_COME` (`"an end of an undecided move..."`), states outside `row.closes` (`"not carried forward"` + `" -- a place the roles decided takes only a recast"` when `pre_state in DECIDED`), row `reads(...)` errors, and invalid `taken_side`s -- then sets `State.STANDS` and `place.text`.
     - **Step 2c (Agreed-move end integrity)**: Runs `keep_ends(move, places)` across all `Placement.AGREED` moves, refusing any end disposition that restores `end.base`.

3. **Upsert active dispositions, preserve same-message `to-come` ordering, and clear invalidated move-end rulings in `flows/bus.py:_on_dispositions`**:
   - Start with `active_moves = {m.key: m.disposition for m in moves.values() if m.disposition is not None}` and `active_places = {p.address: p.disposition for p in places.values() if p.disposition is not None}` from `message.proof`.
   - Enforce single-message duplicate-slot refusal via `ruled: set[str] = set()` over `message.dispositions` (`"ruled more than once in this message"`).
   - Check same-message `to-come` ordering: before applying any *new or changed* move placement ruling from `message.dispositions`, any place ruling *newly supplied in `message.dispositions`* whose place is `State.TO_COME` under the *prior* active move placements (or touches a move whose placement is being changed in the same message) is refused with `"an end of an undecided move -- rule the move's placement, and this end's words once it is placed"`.
   - Upsert each parsed ruling into `active_moves` or `active_places`. When a move placement ruling at `key` changes `taken_side` relative to `message.proof`'s prior `move.disposition`, clear any prior saved `active_places` entries at `move.origin` and `move.destination` (since those end rulings were conditioned on the superseded placement).
   - Check `DISPOSITIONS[disp.name].needs_sources` (`cited_problems` when `disp.sources` is non-empty; `_has_contributing_sources` over pre-place-disposition `standing_filings` + `place.answers` when `disp.sources` is empty).

4. **Check `corrections_in_rulings` across all active rulings on every `disposition` invocation** (`src/comment_review/flows/bus.py:559`, `src/comment_review/commands/disposition.py:182-192`):
   - Pass all active place dispositions (`[p.disposition for p in sorted_places if p.disposition is not None]`) to `corrections_in_rulings(..., message.human)` rather than only per-call `applied`.
   - In `commands/disposition.py:182-192` (the no-`--address` `--proof CLOSED.json --out CHIEF.json` path), route unconditionally through `handle(DispositionsWritten(proof, [], human, root=root))` before calling `write_chief_copy`, closing the bypass where an already-closed proof containing an unapproved/declined `f`-place `RecastRuling` could emit `EditCopy(role="copy-chief")` without `--human`.

5. **What else changes beyond `flows/bus.py` and `desk/evaluate/` to make this possible**:
   - Downstream readers of `place.filed` that want only surviving post-placement filings (`src/comment_review/flows/chief_copy.py:77, 105, 121, 810-812` and `src/comment_review/flows/proof_views.py:72`) read `standing_filings(place, moves)`.
   - Existing unit tests asserting that `decide_ends` mutates `end.filed` in place update to assert `standing_filings(end, moves)` (or `end.standing`).

### Rules, thresholds, special cases added, and owner decisions left
- **Rules added**:
  - *Causal move-end invalidation rule*: Revising a move's placement ruling to a different `taken_side` clears any previously saved end-wording dispositions on that move's `origin` and `destination`, returning those ends to whatever state the new placement produces (`STANDS`, `AGREED`, or carried forward to `copy-chief`).
- **Thresholds and special cases added**: None (removes the `move.placement in FINAL` special-case short-circuit in `placement_pass` and removes the `isinstance(disposition, RecastRuling)` special cases in `flows/bus.py`).
- **Decisions left for the project owner**:
  1. *Dependent end dispositions when a move's placement changes*: Should revising a move's placement automatically clear prior end dispositions on `origin` and `destination` (recommended), or refuse until an explicit end-clearing flag is used?
  2. *Clearing a `recast` on a role-decided place*: Resume from the previous `ruling<k-1>.json` file, or add an explicit `disposition --withdraw` flag?

### What happens with the next case nobody has seen
- **Two undecided moves sharing an endpoint (`b1 -> b3` and `b2 -> b3`), where one move is placed, then the other is placed, `b3` is ruled, and later only the second move is withdrawn**: Absorbed automatically without a new rule.
- **Chief applies an `f`-place `recast` in Call 1, then replaces it in Call 2 with `taken_in`**: Absorbed automatically.
- **Any future third disposition row added to `DISPOSITIONS`**: Absorbed by `DispositionRow`.

---

## Candidate 2: Two-Phase Stage Reducer with `MasterProof.edit_copies` Filing Re-Hydration (Preserving Post-Fold `Place.filed` Pruning Compatibility)

Re-hydrates initial role filings from `MasterProof.edit_copies` at the start of every `MasterProof` fold while keeping `decide_ends` pruning `Place.filed` on folded output.

---

## Candidate 3: Explicit Persisted Editorial Baseline + Chief Disposition Ledger on `MasterProof`

Persists chief rulings in an explicit top-level `MasterProof.dispositions` map alongside `editorial_places` / `editorial_moves` baseline fields.

---

## Notes for the Coordinator

1. **Interaction with `P1` (`flows/chief_copy.py` and Stage 5 closing boundary)**: Under Candidate 1, `chief_copy.py` reads `standing_filings(place, moves)` rather than raw `place.filed`.
2. **Interaction with `P4` (`flows/human.py` and `human.toml` approvals)**: Passing all active place dispositions rather than per-call `applied` composes directly with `P4`.
3. **Interaction with `P19` and `P22` (`desk/evaluate/passes.py` wrap equivalence and composition)**: Any parameter added to `Fold` / `decide` by `P19` or `P22` should be forwarded identically into both Phase 1 (`decide_roles`) and Phase 2a.
4. **Additional bypass confirmed in `src/comment_review/commands/disposition.py:182-192`**: Routing no-`--address` invocations through `DispositionsWritten` closes the `corrections_in_rulings` bypass on already-closed proofs.
