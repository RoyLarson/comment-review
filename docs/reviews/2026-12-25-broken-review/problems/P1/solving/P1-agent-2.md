# Solution Candidates for P1 (`P1-agent-2`)

## Step 1: Impossible by Design

P1 occurs because Stage 5's **post-merge multi-party decided state** (`MasterProof`: converged per-place final `text`, multi-role composed `sides`, and agreed two-end `Move` placements) is projected backward through a **pre-merge single-reviewer proposal language** (`EditCopy` holding single-role `Mark` rows) and then re-evaluated through the pre-merge single-reviewer verifier and 9-pass reducer (`flows.verify.admit` + `desk.work.fold.Fold`) at every downstream boundary (`_verify_round_trip`, `stage close`, `_views_through_stage`, `stage open`, and `proof --jacket`).

Under the pre-merge `Mark` algebra, this projection is not merely fragile -- it is **algebraically unsolvable** whenever a word inside a moved snippet is edited at the destination (by another role's `correct`/`patch`, a turn `Rewrite`, or a Stage 5 whole-paragraph/style-sheet `recast`):
1. `MoveMark` (`src/comment_review/desk/marks/table.py:86-97`) requires `first_word_dropped(mark.change, mark.raw_text) is None` (every word of the moved snippet must appear in `MoveMark.raw_text`).
2. Any companion `PatchMark` or `DropMark` filed at `dest_place` is verified by `claim_verbatim_problems` (`src/comment_review/desk/collator.py:73-117`) against `dest_place.base` on the page -- which does **not** contain the moved snippet's words (they came from `origin_place.base`, and `dest_place.base` may even be `""`).
3. Therefore, if word `w` left `origin` and was edited to `w'` at `destination`, **no combination of `[MoveMark, *PatchMark, *DropMark]` can pass `admit([chief], root)` while keeping `w` in `MoveMark.change` and producing `dest_place.text`**. Likewise, `EditCopy` has one top-level `role: str` and `Mark.FIELDS` is fixed at 8 single-role fields by `docs/the-mark.md` (`tests/gates/test_mark_shape.py:99-107`), leaving nowhere in a single `copy-chief` mark to preserve per-role composed `sides` (`{"block-context": ..., "function-context": ...}`) for `.diff3` views (`src/comment_review/flows/proof_views.py:70-82`).

**What makes P1 impossible by design:**
A closed stage crosses the Stage 5 -> write-end boundary in a representation whose native primitives **are** what Stage 5 decided -- `(1)` decided per-place paragraph state `(address, anchor, base, text, reason, sources)`, `(2)` contributing role `sides` on composed places, and `(3)` explicit two-end agreed `Move` links `(origin, destination, mover, moved_prose, reason, sources)` -- constructed once by direct forward projection, serialized through the exact wire deserializer that downstream commands call, and transcribed directly to `Docket` + `StageView` in $O(N)$ without ever inverting deltas into substring-quoting reviewer `Mark`s or re-running `admit` and `Fold`.

---

## Explored Approaches Dropped Before Final Candidates

1. **Patching the heuristic inverse solver in `flows/chief_copy.py` while keeping unmodified single-role `Mark` admission (`admit` + `Fold`)** -- **Dropped.**
   - As proved above, when a word of a moved snippet is edited at `destination` (especially into an empty destination `dest.base == ""`), `_move_reads` forbids dropping that word from `MoveMark.raw_text` and `claim_verbatim_problems` forbids any companion `PatchMark` at `destination` from quoting a word not in `dest.base`. No repair to `_split_dest_edit`, `_widen_to_unique`, or `_narrow_move_clauses` can make such a mark set pass `admit`. It also cannot carry multi-role attribution (`block-context` vs `function-context`) for `.diff3`, keeps 900 lines of inverse-solver heuristics, and still runs `admit` + `Fold` up to 8 times per stage.
2. **Opening `flows/transcribe.py` and `stage close` directly to `MasterProof` (`docket_of_proof`)** -- **Dropped.**
   - `MasterProof` carries open fold state (`edit_copies` for every role shard, turn `answers`, `owed`, `question`, un-pruned `moves`), violating `Process: #435` and failing `tests/test_chief_copy.py:90-103` (`test_transcribe_module_has_no_master_proof_reference`). Downstream stages (`stage close`, `stage open`, `proof --jacket`, `lost --jacket`) have no business reading open turn state or raw shard copies.
3. **Replacing single-`Mark` `move` with a two-part reviewer `Mark` (`TODO/move-is-a-composite-mark.md`) *alone*, while still validating `EditCopy(role="copy-chief")` through reviewer `admit` + `Fold`** -- **Dropped as a standalone fix.**
   - Even with a two-part reviewer `move` (`MoveLeaveMark` + `MoveLandMark`), reviewer admission (`TODO/move-is-a-composite-mark.md` T3--T5) enforces pure-deletion at origin, pure-addition at destination, and `deleted_at_origin == added_at_destination` so a single reviewer cannot smuggle un-cited rewrites inside a move. A Stage 5 move composed with a truth-fix or chief `recast` violates `deleted_at_origin == added_at_destination` unless post-fold closed stage records are distinguished from single-reviewer pre-fold proposals (though retiring provisional single-`Mark` `move` complements Candidate 1 as noted below).

---

## Surviving Candidates

### Candidate 1 [BEST POSSIBLE END RESULT]: Dedicated Closed-Stage Container (`ChiefCopy` / `FairCopy` in `desk/proof/`) + Direct Closed-Stage Transcription (`transcribe_chief`) alongside Role `EditCopy` (`transcribe_copy`)

#### How it works and how it changes the machinery

This candidate applies the project's editorial category rule (`AGENTS.md:169-174`; `docs/vocabulary.md:79-87`) and area-isolation architecture (`DP1`, `.claude/rules/design.md:28-59`), consolidating onto existing sound mechanisms (`DP4.1` `Fold`, `DP12.1` `Imprint` admission, `DP13.1` `revise.pull`, sound contrast `D13` `Docket`, sound contrast `I17` `Fold`):

1. **Separate the two domain jobs in `src/comment_review/desk/proof/`**:
   - **`EditCopy` (`desk/proof/edit_copy.py`) stays strictly a single reviewer's pre-fold copy**: seeded by `stage open`, mutated by `mark`, checked by `check`, folded by `collate`, and previewed by `proof --copy` via `transcribe_copy`. `Mark` (`desk/proof/mark.py`), `INSTRUCTIONS` (`desk/marks/table.py`), `docs/the-mark.md`, and `tests/gates/test_mark_shape.py` remain untouched.
   - **Add `ChiefCopy` (`src/comment_review/desk/proof/chief_copy.py`, wire file still `<stage>_chief.json`, `role == "copy-chief"`)**: the middle's closed-stage settlement record (in publishing, the copy chief's *fair copy*). It implements the `Imprinted` protocol (`flows/reading_context.py:21-38`: `.role`, `.sheets` each exposing `.path`, `.sha`, `.reading`) so `admit_pages` and `stage._load_original_baseline` (`flows/stage.py:422-423`) consume it with zero branching:
     - `ChiefCopy(stage: str, read_from: dict, dispatched: tuple[str, ...], sheets: tuple[ChiefSheet, ...], moves: tuple[AgreedMove, ...], role: str = CHIEF)`
     - `ChiefSheet(path: str, sha: str, reading: ReadingContext, places: tuple[DecidedPlace, ...])`
     - `DecidedPlace(address: str, anchor: str, base: str, text: str, reason: str, sources: tuple[Source, ...], sides: dict[str, str] = {})`
       - `text` is the decided raw paragraph (`""` when vacated/dropped; equal to `base` when unchanged; non-empty raw text otherwise). Keeping every place from `proof.places` on its sheet preserves `--only <stage>:<unchanged-seeded-place>` behavior (`docs/the-turn.md:378-379`).
       - `sides` holds `{side_label: raw_paragraph}` whenever 2+ distinct proposals composed to form the place's text (see item 2 below), and `{}` otherwise.
     - `AgreedMove(origin: str, destination: str, mover: str, moved: str, reason: str, sources: tuple[Source, ...])`
       - `moved` holds the full un-narrowed relocated prose (`mover_mark.change`), independent of how `origin`'s or `destination`'s `DecidedPlace.text` was concurrently edited, re-wrapped, or recast.
   - **`ChiefCopy.serialize()` / `ChiefCopy.deserialize(where, data)`**:
     - Validates `role == "copy-chief"`, `read_from_problem`, `stage`, `dispatched`, every `ChiefSheet` (`path`, `sha`, `context_from_wire`, duplicate-address rejection, `cue_of(place.address).path == flatten(sheet.path)`), every `DecidedPlace` (surrogate check; if `text != base`, non-empty `reason` and `_source_problems`; if `text != ""`, `filled(text)` rejecting whitespace-only `"   "` paragraphs; if anchor-line exclusion is retained across all prose inputs, `_change_problems` anchor check), and every `AgreedMove` (`origin` and `destination` valid distinct `path@cue` addresses present on `sheets`, `filled(mover)`, `filled(moved)`, `filled(reason)`, `_source_problems`).

2. **Preserve multi-role composed `sides` across Turn acceptance and Chief recasts (`src/comment_review/desk/evaluate/passes.py`, `src/comment_review/desk/proof/place.py`)**:
   - Inspection of `passes.py:390, 465, 871-900` and `desk/proof/state.py:32-35` revealed a critical lifecycle fact: `State.COMPOSED` is in `CARRIED`, never `DECIDED`. Before a stage closes, any multi-role `State.COMPOSED` place either transitions to `State.AGREED` in `answers_pass` via `CleanAnswer` (`SideEffect.ACCEPTS` at `passes.py:390`, which overwrites `sides[role] = place.text` so all entries in `place.sides` collapse to the composed string!) or transitions to `State.STANDS` in `dispositions_pass` (`passes.py:465`, which calls `_set(place, State.STANDS, text=text)` and wipes `place.sides` to `{}`!).
   - Fix in `passes.py` / `flows/chief_copy.py`: track `composed_sides: dict[str, str]` whenever `_from_sides` (`passes.py:880-900`) composes `len(distinct) >= 2` role sides (keeping `composed_sides` when `SideEffect.ACCEPTS` settles the place to `State.AGREED` or when a style-sheet `RecastRuling` refines the composed paragraph, and clearing `composed_sides` only when `TakenInRuling` picks a single side/`original` or a turn narrows to one uncomposed side; for a single-role multi-mark composition with `< 2` distinct role sides, populate `composed_sides` from `_mark_sides(place)` `{"1:patch": ..., "2:patch": ...}`). Copy `composed_sides` directly onto `DecidedPlace.sides`.

3. **Replace the 914-line inverse compiler in `src/comment_review/flows/chief_copy.py` with a ~120-line forward builder**:
   - Delete `_widen_to_unique`, `_edit_mark`, `_tokens`, `_split_dest_edit`, `_rem_map`, `_segment_bounds`, `_lf_to_raw_offsets`, `_move_complement`, `_vacate_and_append_origin_marks`, `_narrow_move_clauses`, `_origin_edit_marks`, `_try_move_marks`, `_marks_for_move`, `_anchor_token`, `_uses_correct`, and `_mark_for_place`.
   - `synthesize_chief_copy(proof: MasterProof, root: Path) -> ChiefCopy`:
     1. Checks `admit_proof(proof)`, `unclosed(proof)`, and recorded page `sha`s.
     2. Projects each `Place` in `proof.places` directly into `DecidedPlace` with `_reason_for`, `_sources_for` (verifying any `RecastRuling.sources` citations against `root` via `desk.collator.source_verification` if not already verified in `bus.py`), and `composed_sides`.
     3. Projects each `Placement.AGREED` `Move` into `AgreedMove`, selecting `mover` in priority order: `move.disposition.taken_side` -> `origin_place.disposition.taken_side` -> `dest_place.disposition.taken_side` -> mover matching turn `AgreeAnswer(to_side=...)` / end texts -> `sorted(move.movers)[0]`.
     4. **Enforces producer/consumer wire equivalence**: runs `wire = chief.serialize()`, `round_tripped, why = ChiefCopy.deserialize(f"{proof.stage or 'stage'}_chief.json", wire)`, and `transcribe_chief(round_tripped, root)` before returning! In addition, align paragraph raw-text checks (`whitespace-only` refusal and anchor-line check) on `Rewrite` (`flows/diff_mark.py` / `flows/bus.py:_on_answers`) and `RecastRuling` (`flows/bus.py:_on_dispositions`) so invalid prose is rejected on the spot with exit `1` rather than waiting for Stage 5 closure.

4. **Direct O(N) closed-stage transcription without `admit` or `Fold` (`src/comment_review/flows/transcribe.py`, `flows/stage.py`, `flows/proof_views.py`, `flows/lost.py`)**:
   - `flows/transcribe.py` keeps **zero references to `MasterProof`** (`test_transcribe_module_has_no_master_proof_reference` passes unchanged).
   - Keep `transcribe_copy(copy: EditCopy, repo: Path) -> CopyTranscription` for single-role `proof --copy` previews (dropping `only` from `transcribe_copy`, since `commands/proof.py:94-99` already rejects `--only` with `--copy`).
   - Add `transcribe_chief(copy: ChiefCopy, repo: Path, *, only: tuple[str, ...] | None = None) -> ChiefTranscription`:
     - Validates `only` against all `DecidedPlace.address` entries on `copy.sheets` and checks every `AgreedMove` in `copy.moves`: if `len(wanted & {move.origin, move.destination}) == 1`, raises `CannotApprove(f"{copy.role} {key_of(move.origin, move.destination)}: approve both ends of this move together")`.
     - Calls `admit_pages([copy])` to build `Imprint`s, loads touched `Page`s once from `repo` via `PageCache` (`page_named`), verifies each touched `DecidedPlace.base` matches the paragraph currently on `page` at `place.address` (and `page.sha == sheet.sha`), and constructs `Docket(schedules=...)` directly (`Alteration(cue=cue_of(p.address).cue, text=p.text or None, anchor=p.anchor)` for each changed approved place). **Zero `verify_report`, zero `claim_verbatim_problems`, zero 9-pass `Fold`!**
   - `flows/stage.py`:
     - `_close`, `_closed_copy`, `closed_copies`, `_build`, `_replayed`, `_check_declined_shas`, and `_declined_addresses` read `ChiefCopy` via `load_chief_copy` / `decode_chief_copy` and call `transcribe_chief`.
     - `_views_through_stage` (`flows/stage.py:767-796`) builds `StageView` directly in memory from each prior stage's sealed `ChiefCopy` without touching `prev_root` on disk or calling `transcribe_chief`!
   - `flows/proof_views.py`:
     - `StageView` stores `DecidedPlace`s (or `PlaceView(address, base, text, sides)`). `save_replay` writes `<rel>.diff3` whenever `len(place.sides) >= 2`, preserving `||||||| base` beside each contributing role's side (`======= block-context`, `======= function-context`) and `composed:\n<after>`.
   - `flows/lost.py`:
     - `_moves(copies: Sequence[ChiefCopy])` iterates `copy.moves` directly (`move.origin`, `move.destination`, `move.moved`), resolving paths through `[sheet.path for sheet in copy.sheets]`. Every sentence of `move.moved` is checked at `move.destination`, even when words in that sentence were edited or re-wrapped or the rest of the paragraph changed.

- **Reaching beyond P1 (optional follow-on made straightforward by this boundary)**: Once `ChiefCopy` decouples Stage 5 settlement from pre-fold `Mark`s, if the project owner later decides to work `TODO/move-is-a-composite-mark.md` for Stage 4 reviewer copies as well, changing `MoveMark` on `EditCopy` no longer touches `stage close`, `stage open`, `transcribe_chief`, `proof --jacket`, `proof_views.save_replay`, or `lost --jacket` at all.

#### Rules, thresholds, special cases added, and owner decisions left

- **Rules, thresholds, and special cases added**: **None** (and removes ~750 lines of heuristic rules/thresholds/special cases in `flows/chief_copy.py`, including `_TOKEN`, `_widen_to_unique`, `_rem_map`, `_move_complement`, newline-offset trial loops in `_vacate_and_append_origin_marks`, `_narrow_move_clauses` line-by-line shrinking, and `_anchor_token` backtick fabrication). Mover attribution uses one deterministic priority order (`move.disposition` -> `origin_place.disposition` -> `dest_place.disposition` -> turn side adoption -> `sorted(move.movers)[0]`).
- **Decisions left for the project owner (Roy)**:
  1. **Superseding `Process: #435`'s wire-schema clause**: `#435` specified closing Stage 5 on `EditCopy(role="copy-chief")` mapped onto the seven `Mark` subclasses so `transcribe_copy` was the sole entry into `Docket`. Candidate 1 preserves `#435`'s single CLI-produced closing artifact (`<stage>_chief.json`, `stage close --chief`), `MasterProof` isolation (`test_transcribe_module_has_no_master_proof_reference`), `sources` attribution, and zero `Docket` JSON backdoors, while replacing `Mark`-row encoding on `<stage>_chief.json` with `ChiefCopy` (`sheets[].places` + `moves`) and routing `proof --jacket` / `stage` through `transcribe_chief` (with `proof --copy` keeping `transcribe_copy`).
  2. **Naming in code and `vocabulary.toml`**:
     - Option A: Keep the external prose phrase `"copy chief's edit copy"` / `<stage>_chief.json` / `--chief` unchanged (zero `agents`-lane prompt/vocabulary churn) while naming the Python post-fold type `ChiefCopy`.
     - Option B: Name the post-fold artifact **`fair copy`** (`FairCopy`, `vocabulary.toml` + `SKILL.md`, matching the publishing term already cited in `docs/vocabulary.md:486`).
  3. **Docstring lines matching `place.anchor`**: Whether `Rewrite`, `RecastRuling`, and `ChiefCopy.deserialize` should all enforce `Mark.read`'s `line.strip() in anchored` refusal (uniform across `mark`, `diff-mark`/`turn`, `disposition`, and `stage close`), or relax `line.strip() in anchored` on indented docstring lines (where `proof_setter` already proves lexical code preservation).

#### What happens with the next case nobody has seen

- **Absorbed by design without new rules**:
  - Two roles file different `move`s out of the same origin paragraph to two different destinations, both agreed, while a third role `correct`s a remaining sentence at the origin and the chief `recast`s both destinations to 79-column style-sheet width -> `origin` and both `destination`s store their exact `DecidedPlace.text`, and `ChiefCopy.moves` records both `AgreedMove`s with their full `moved` snippets (`--only` enforces each pair atomically; `lost` tracks each snippet to its respective destination).
  - Three roles compose edits in Turn 0, one role files a `Rewrite` in Turn 1 that re-composes with the other two, all accept in Turn 2, and the chief re-wraps in `disposition` -> `DecidedPlace.sides` retains the three contributing role sides for `.diff3`, and `DecidedPlace.text` holds the chief-wrapped result.
  - Whitespace-only intra-paragraph fixes (`"  "` -> `" "`), newly added comments at anchors with no identifier tokens (`<module>`, `{`, `#`), or a third reader-backed language with custom block-comment delimiters (`/* ... */`) -> absorbed directly because `DecidedPlace` carries full raw paragraph `text` with zero substring-claim quoting or delimiter re-slicing.
  - Adding a new Stage 5 turn answer or chief disposition row in `desk/` -> `Fold` decides `place.text` and `move.placement`, and `synthesize_chief_copy` projects `(place, move)` unchanged with zero new inverse-solver branches.

---

### Candidate 2: Sealed Attributed `StageDocket` (Persisting Verified Stage Alterations, Agreed Moves, and Composed Sides Directly at Stage 5 Close)

#### How it works and how it changes the machinery

Instead of persisting a middle (`desk/proof/`) copy container at Stage 5 close and transcribing it into a `Docket` at `stage close`, `stage open`, and `proof --jacket`, this candidate extends sound contrast `D13` (`src/comment_review/docket/docket.py:50-151`) into a stage-sealed, source-attributed wire ledger produced **exclusively** by Stage 5 closing commands (`collate --chief-out`, `turn --chief-out`, `disposition --out`) and verified via `jacket.json`'s `sha256` seal (`DP10`):

1. **Extend `src/comment_review/docket/docket.py` (or add `StageDocket` wrapping `Docket`)**:
   - `Alteration(cue: str, text: str | None, anchor: str, base: str = "", reason: str = "", sources: tuple[Source, ...] = (), sides: dict[str, str] = {})`
   - `Schedule(path: str, sha: str, reading: ReadingContext, alterations: tuple[Alteration, ...], carried_cues: tuple[str, ...] = (), role: str = "")` (`carried_cues` records unchanged seeded cues on that page so `--only <stage>:<unchanged-addr>` is accepted as a no-op rather than refused).
   - `Relocation(origin: str, destination: str, mover: str, moved: str, reason: str, sources: tuple[Source, ...])`
   - `StageDocket(stage: str, read_from: dict, dispatched: tuple[str, ...], schedules: tuple[Schedule, ...], moves: tuple[Relocation, ...])` with `serialize()` and `deserialize()` (enforcing non-empty `sources` and `reason` on every alteration and relocation, non-whitespace-only `text`, and valid `ReadingContext`/`sha`).
   - **No `--from-docket` or `--to-docket` CLI flags are added anywhere**: `proof` still accepts only `--jacket` and `--copy`, preserving `Process: #434` and `#441` Gate 2 (`tests/gates/test_shipped_no_backdoors.py`).

2. **Stage 5 closure (`flows/chief_copy.py` -> `flows/close_stage_docket.py`)**:
   - Builds `StageDocket` directly from closed `MasterProof` (capturing `composed_sides` from `passes.py` before `CleanAnswer`/`dispositions_pass` flatten `place.sides`, and honoring `move.disposition` -> `origin_place.disposition` -> `dest_place.disposition` for `Relocation.mover`), verifies against `root` pages, and round-trips through `StageDocket.deserialize(..., stage_docket.serialize())` before writing `<stage>_chief.json`.
   - Deletes all 750+ lines of heuristic mark-inversion code in `flows/chief_copy.py`.

3. **Zero re-transcription across downstream hops (`flows/stage.py`, `flows/proof_views.py`, `flows/lost.py`)**:
   - `stage close`, `stage open` (`_build`), `_views_through_stage`, and `proof --jacket` (`replay`) deserialize `StageDocket`, filter `schedules` in memory when `only` is supplied (enforcing two-end `Relocation` atomicity against `stage_docket.moves` and `carried_cues`), and hand `Docket(schedules=...)` directly to `revise.pull` (`DP13.1`) without calling `flows/transcribe.py`, `admit`, or `Fold`.
   - `flows/transcribe.py` (`transcribe_copy`) remains solely for `proof --copy <role_edit_copy.json>` (and keeps zero references to `MasterProof`).
   - `proof_views.save_replay` renders `.diff` and `.diff3` directly from `Alteration.base`, `Alteration.text`, and `Alteration.sides`.
   - `flows/lost.py` reads `stage_docket.moves` (`Relocation.origin`, `destination`, `moved`).

#### Rules, thresholds, special cases added, and owner decisions left

- **Rules, thresholds, and special cases added**: **None** (deletes the `chief_copy.py` heuristic inverse solver). However, it widens `docket/`'s responsibility: `Alteration` and `Schedule` now carry editorial audit fields (`base`, `reason`, `sources`, `sides`, `carried_cues`, `moves`) that `proof_setter.run` and `galley.reset` never read (creating tension with `.claude/rules/design.md:62-67`, *"Follow the field to what finally consumes it"*).
- **Decisions left for the project owner (Roy)**:
  1. **Superseding `Process: #435` on `Docket` serialization and `transcribe_copy`**: `#435` explicitly deleted `Docket.serialize` / `Docket.deserialize` and made `transcribe_copy` the single door into `Docket`. Candidate 2 asks Roy to approve a CLI-sealed `StageDocket.serialize`/`deserialize` written only by Stage 5 commands (with zero `--from-docket`/`--to-docket` CLI flags), leaving `transcribe_copy` only for `proof --copy`.
  2. **Same uniform raw-paragraph rule decision** (`Rewrite` / `RecastRuling` anchor-line check) as Candidate 1.

#### What happens with the next case nobody has seen

- **Absorbed by design**: Edited/re-wrapped/recast multi-line or single-line agreed moves, multi-mover dispositions, multi-role compositions with `.diff3` views, whitespace-only intra-paragraph edits, and new Stage 5 dispositions/answers all project directly into `StageDocket` without inverse compilation or re-folding.
- **Where a future case strains the boundary**: If a future feature needs editorial provenance on unchanged places (e.g., recording *which* roles asserted `clean` or declined proposals per `TODO/no-mark-for-let-it-stand.md`), stuffing non-alteration editorial history into `docket/` further blurs the write-end (`docket`) with the middle (`desk`), whereas Candidate 1 keeps that in `desk/proof/ChiefCopy` and leaves `Docket` pure.

---

### Candidate 3: Extended `EditCopy(role="copy-chief")` with Post-Fold `moves` & `composed_sides` Fields and Chief-Mode Direct Transcription

#### How it works and how it changes the machinery

This candidate preserves **`EditCopy` as the single Python container class** across `mark`, `check`, `collate`, `stage close --chief`, `stage open`, `proof --copy`, `proof --jacket`, and `lost --jacket` (minimizing signature changes against `Process: #435`), while eliminating heuristic inverse compilation and `Fold` re-execution when `copy.role == "copy-chief"`:

1. **Extend `EditCopy` (`src/comment_review/desk/proof/edit_copy.py`) with two post-fold fields (empty on reviewer copies, populated only when `role == "copy-chief"`)**:
   - `agreed_moves: tuple[AgreedMove, ...] = ()` (`origin`, `destination`, `mover`, `moved`, `reason`, `sources`).
   - `composed_sides: dict[str, dict[str, str]] = field(default_factory=dict)` (`address -> {side_label: raw_paragraph}`, captured in `passes.py` before `CleanAnswer`/`dispositions_pass` overwrite `place.sides`).
   - `EditCopy.deserialize` rejects non-empty `agreed_moves` or `composed_sides` whenever `role != CHIEF`, so reviewer `EditCopy` files cannot carry or spoof them.

2. **Direct 1-mark-per-place `ChiefCopy` emission without inverse solving (`src/comment_review/flows/chief_copy.py`)**:
   - Delete all 700+ lines of move-splitting and token-widening heuristics (`_marks_for_move`, `_try_move_marks`, `_split_dest_edit`, `_origin_edit_marks`, `_vacate_and_append_origin_marks`, `_narrow_move_clauses`, `_widen_to_unique`).
   - Every place in `proof.places` (including agreed move origins and agreed move destinations!) emits **at most one direct whole-paragraph `Mark`** representing its net `(base -> text)` state (`CleanMark` if `text == base` and `base != ""`, `DropMark(drop=base, change="")` if `text == ""`, `AddMark` if `base == ""`, `CorrectMark(false=base, true=text, change=text)` or `PatchMark(from_=base, to=text, change=text)` otherwise), while `chief.agreed_moves` records every `Placement.AGREED` move with its un-narrowed `moved = mover_mark.change` and `mover` attribution!
   - Fix `Rewrite` and `RecastRuling` to enforce `_change_problems` up front so no anchor-matching or whitespace-only paragraph closes Stage 5; ensure `_anchor_token` guarantees a non-whitespace backticked token (`re.sub(r"\s+", "_", ...)` matching `ANCHOR_NAME`); AND run `EditCopy.deserialize("<stage>_chief.json", chief.serialize())` inside `synthesize_chief_copy` before returning!

3. **Chief-mode direct transcription in `src/comment_review/flows/transcribe.py`, `flows/proof_views.py`, and `flows/lost.py`**:
   - In `transcribe_copy(copy, repo, *, only=None)`:
     - When `copy.role != CHIEF`: runs existing reviewer `admit([copy], repo)` + `Fold` (`proof --copy`).
     - When `copy.role == CHIEF`: **skips `admit` and `Fold`**! Checks `only` against carried mark addresses and `copy.agreed_moves` (raising `CannotApprove` on one-end partial move selection), admits `Imprint`s via `admit_pages([copy])`, reads touched pages once via `PageCache` verifying `mark.raw_text` / `base` and `sheet.sha`, sets each changed place directly from `INSTRUCTIONS[mark.instruction].sets(...)` (1 mark per place, no composition needed!), and attaches `copy.composed_sides.get(address)` onto `Place` / `StageView`.
   - `flows/proof_views.py`: `_mark_sides(place)` checks `place.composed_sides` (if `len >= 2`) first, falling back to `proposing(place.filed)` for single-role `proof --copy`.
   - `flows/lost.py`: `_moves` reads `copy.agreed_moves` when present (falling back to `MoveMark` on legacy copies).

#### Rules, thresholds, special cases added, and owner decisions left

- **Rules, thresholds, and special cases added**:
  1. Adds a role-switched modal rule (`if copy.role == CHIEF:` vs `role != CHIEF`) in `EditCopy.deserialize` and `transcribe_copy`.
  2. Still fabricates whole-paragraph `claim` payloads on chief marks (`from_=place.base`, `named_anchor=f"`{token}`"`) solely to satisfy `Mark.read`'s reviewer claim schema (`test_mark_shape.py`), even though chief-mode transcription no longer runs `claim_verbatim_problems` or `_add_reads`.
- **Decisions left for the project owner (Roy)**:
  1. Approving adding optional `agreed_moves` and `composed_sides` wire keys to `EditCopy` for `role == "copy-chief"` (a smaller adjustment to `Process: #435` than Candidate 1, since the container remains `EditCopy` and `transcribe_copy` remains the single function signature).
  2. Same `Rewrite` / `RecastRuling` anchor-line check ruling as Candidate 1.

#### What happens with the next case nobody has seen

- **Absorbed**: Edited/recast moves, multi-role `.diff3` compositions, multi-mover attributions, and cross-stage replay performance (`0` post-close `Fold` runs) are absorbed cleanly because moves and composed sides live in `agreed_moves` / `composed_sides` rather than being reverse-compiled into `MoveMark` + companion `PatchMark`s.
- **Where a future case still requires special cases**: Because each chief place is still wrapped in a synthetic `AddMark` / `PatchMark` / `CorrectMark` subject to `Mark.read` (`tests/gates/test_mark_shape.py`), any future tightening of `Mark.read` for *reviewers* would immediately break `ChiefCopy` synthesis and require another `if role == CHIEF:` exemption or dummy-claim workaround. **Candidate 1 eliminates that structural coupling permanently**, which is why Candidate 1 is marked as the **best possible end result**.

---

## Notes for the Coordinator (Cross-Problem Interactions & Lifecycle Observation)

1. **Critical `passes.py` state observation affecting Criterion 2 (`State.COMPOSED` -> `DECIDED` transition)**:
   - `Criteria.md` Criterion 2 refers to *"Multi-role composed paragraphs (`State.COMPOSED`) closed at Stage 5"*. Note in `src/comment_review/desk/proof/state.py:32-35` and `src/comment_review/desk/evaluate/passes.py:390, 465` that `State.COMPOSED` is a `CARRIED` state (`unclosed(proof)` refuses any proof still holding `State.COMPOSED`). When a multi-role composed place closes, either `answers_pass` (`passes.py:390`, `SideEffect.ACCEPTS`) overwrites `sides[role] = place.text` and transitions `place.state` to `State.AGREED`, or `dispositions_pass` (`passes.py:465`) transitions `place.state` to `State.STANDS` and wipes `place.sides = {}`. Any implementation of P1 must capture the contributing pre-acceptance / pre-disposition composed `sides` during `decide` (before `SideEffect.ACCEPTS` or `dispositions_pass` flattens `place.sides`) rather than reading `place.sides` off a closed `MasterProof` expecting `place.state == State.COMPOSED`.
2. **Interaction with `P5` (Incremental `disposition` persisting post-disposition `MasterProof` state)**:
   - `P5` and `P1` touch the exact same `passes.py` (`dispositions_pass`) and `move.py` (`decide_ends`) transition boundary: preserving pre-disposition role-fold state (including composed `sides` and un-pruned `Move` filings before `decide_ends` mutates `Place.filed`) directly supports both `P5` (allowing incremental rulings to be revised) and `P1` (recording accurate multi-role composed `sides` and multi-mover `Move` attribution at stage close).
3. **Interaction with `P13` (Set-proof directory sidecars & cumulative bundle assembly)**:
   - `P1` and `P13` touch `flows/stage.py` (`_build`, `_views_through_stage`, `_close`, `_replay`), `flows/proof_views.py` (`save_replay`), and `flows/lost.py`. Under all three P1 candidates, `StageView` can be derived directly from the closed stage copy in memory without `_views_through_stage` reading `prev_root` on disk or re-running `transcribe`, simplifying `P13`'s unified cumulative set-proof builder (and eliminating `stage close`'s hidden requirement that earlier stages' `root<prev>` git worktrees remain on disk).
4. **Interaction with `P22` (`differences.diff3` missing trailing-newline normalization in `proof_views.py`)**:
   - Once `P1` restores multi-role `.diff3` records in `proof_views.save_replay` (`proof_views.py:64-68, 207-211`), `differences.diff3` will execute on unterminated `place.base` and `sides` strings for every multi-role composed set proof, hitting `P22` (`I2`, concatenated `======= <role>` / `>>>>>>> end` markers) unless `P22`'s line-termination normalization lands alongside or before `P1`'s `.diff3` verification tests.
5. **Interaction with `P4` (`HumanQuery` / `human.toml` multiplexing) and `P19` (`reading/comment.py` & `reading/prose.py` folding)**:
   - Separating closed-stage transcription (`transcribe_chief`, which never has pending human queries) from open single-copy transcription (`transcribe_copy`, which collects `pending: tuple[HumanQuery, ...]`) keeps `P4` decoupled from closed-stage replay; and recording the full un-narrowed `moved` snippet lets `flows/lost.py` consume `P19`'s unified `reading/comment.py` and `reading/prose.py` helpers cleanly.
