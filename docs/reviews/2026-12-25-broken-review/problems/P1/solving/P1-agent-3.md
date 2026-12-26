# Solution Candidates for P1 (`P1-agent-3`)

- Problem: `P1` -- `EditCopy(role="copy-chief")` forces post-merge Stage 5 decisions back through pre-merge single-role `Mark` constraints, dropping or narrowing edited `MoveMark`s, erasing multi-role `.diff3` views, and skipping wire deserialization.
- Agent label: `P1-agent-3`
- Suggested save path: `problems/P1/solving/P1-agent-3.md`

---

## Impossible by design

`P1` occurs because one pre-fold proposal schema -- `EditCopy` (`src/comment_review/desk/proof/edit_copy.py:23-55`) holding 8-field single-reviewer `Mark` rows (`src/comment_review/desk/proof/mark.py:133-644`, `src/comment_review/desk/marks/table.py:74-192`) -- is used to encode a post-fold multi-role stage settlement (`MasterProof` after `Fold`, turns, and `disposition`).

A reviewer `Mark` states one role's surgical claim against an untouched `base` paragraph: `PatchMark`, `CorrectMark`, and `DropMark` must quote a non-whitespace substring occurring uniquely in `place.base` (`desk/collator.py:73-118`); `AddMark` must carry a backticked identifier in `claim.anchor` (`mark.py:127, 561-570`) and retain every word of `base` and `change` (`table.py:116-121`); and provisional single-`Mark` `MoveMark` must subtract `change` verbatim from `origin.base` and retain every word of `dest.base` and `change` verbatim in `raw_text` (`table.py:74-97`). Stage 5 legitimately decides states outside that single-mark algebra: agreed two-end relocations (`Placement.AGREED`) with concurrent truth-fixes, re-wraps, or copy-chief recasts at either end; multi-role compositions (`State.COMPOSED` -> `State.AGREED`) with multiple contributing role sides; and whole-paragraph turn `Rewrite`s and chief `RecastRuling`s that carry no substring quote.

`P1` becomes impossible by design -- rather than guarded by `_verify_round_trip`'s net-text check -- when the Stage 5 closing artifact natively represents post-fold outcomes (decided per-place texts/deletions, explicit two-end agreed move records carrying the original moved snippet alongside independent origin and destination texts, preserved contributing role sides for composed paragraphs, and attributed citations), validates paragraph prose under one shared wire rule across all Stage 5 inputs and `deserialize()`, and projects directly into `Docket` and `StageView` without inverse-compiling into surgical substring claims or re-running multi-role `admit` + `Fold`.

---

## Explored and dropped approaches

1. **Patching `synthesize_chief_copy` heuristics and adding `EditCopy.deserialize` to `_verify_round_trip` (dropped)**:
   Calling `EditCopy.deserialize` inside `_verify_round_trip` and checking `dest_place.disposition` for mover selection would turn silent downstream `stage close` failures into Stage 5 `CannotTranscribe` refusals, rather than making valid Stage 5 outcomes representable. Whenever every word of a moved snippet is rewritten at the destination, `table.py:94-96` (`first_word_dropped(mark.change, mark.raw_text)`) rejects every non-empty `MoveMark.change`; single-role `EditCopy(role="copy-chief")` still has no per-mark role attribution for multi-role `.diff3` headers; the ~780-line heuristic solver remains; and `admit` + 9-pass `Fold` still re-runs up to 8 times per closed stage.
2. **Exposing `MasterProof` directly to `flows/transcribe.py`, `flows/stage.py`, and `flows/lost.py` (dropped)**:
   Reverting to `docket_of_proof` (`Process: #184`, `#313`) violates `Process: #435` and `#441` Gate 1 (`tests/test_chief_copy.py:90-103`), couples the write-end orchestration and Stage 7a `lost` to Stage 5's raw turn history, `owed` queues, and 1-based `(copy, sheet, mark)` pointer dereferencing, and still requires re-running `moves_in` pointer reconstruction because `Move.recorded()` (`desk/proof/move.py:92-100`) strips `filed` and `movers` on serialization.

---

## Candidate 1 [BEST POSSIBLE END RESULT]: Dedicated Post-Fold `ChiefCopy` Settlement Container and Direct Transcription

### How it works and how it changes the machinery

Separate pre-fold reviewer proposals (`EditCopy` -> `Sheet` -> `Mark`) from Stage 5's post-fold closing record by introducing a dedicated closed-stage container `ChiefCopy` in `src/comment_review/desk/proof/chief_copy.py`, emitted to `<stage>_chief.json` by `collate --chief-out`, `turn --chief-out`, and `disposition --out`, sealed in `jacket.json` by `stage close --chief`, and projected directly into `Docket` and `StageView` by `flows/transcribe.py`.

1. **Post-fold settlement schema (`src/comment_review/desk/proof/chief_copy.py`, new)**:
   - `PlaceOutcome(StrEnum)`: `STANDS`, `SET`, `DELETED` (eliminating `""` vs `None` ambiguity on the wire, matching `Alteration`'s explicit delete model in `src/comment_review/docket/docket.py:63-66`, sound contrast `D13`).
   - `ChiefPlace` (frozen dataclass): `address: str`, `anchor: str`, `base: str`, `outcome: PlaceOutcome`, `text: str | None` (`None` when `STANDS` or `DELETED`; non-empty raw paragraph string when `SET`), `roles: tuple[str, ...]` (contributing/deciding roles, or `("copy-chief",)` on a recast), `composed_sides: dict[str, str]` (`{role_or_mark_label: side_text}` with `>= 2` entries when the place was formed by composing multiple proposals, else `{}`), `reason: str`, `sources: tuple[Source, ...]`.
   - `ChiefSheet` (frozen dataclass): `path: str`, `sha: str`, `reading: ReadingContext`, `places: tuple[ChiefPlace, ...]` (satisfying `flows/reading_context.py:21-38`'s `Imprinted` `Protocol` directly).
   - `ChiefMove` (frozen dataclass): `origin: str`, `destination: str`, `mover: str`, `movers: tuple[str, ...]`, `snippet: str` (the agreed `mover_mark.change` prose), `reason: str`, `sources: tuple[Source, ...]`.
   - `ChiefCopy` (frozen dataclass): `role: str` (required to equal `CHIEF = "copy-chief"`), `stage: str`, `read_from: dict`, `dispatched: tuple[str, ...]`, `sheets: tuple[ChiefSheet, ...]`, `moves: tuple[ChiefMove, ...]`, with `serialize()` and `deserialize(where, data) -> tuple[ChiefCopy | None, list[str]]`.
   - `ChiefCopy.deserialize` validates header fields, `ReadingContext` and `sha` per sheet, `ChiefPlace` invariants (`outcome` vs `text`, shared `paragraph_problems` on `SET` text, non-empty `reason` and `sources` on every non-`STANDS` place, `len(composed_sides) >= 2` when non-empty), and `ChiefMove` invariants (`origin != destination`, both ends present in `sheets`, `mover in movers`, `filled(snippet)`, non-empty `reason` and `sources`).

2. **Preserving multi-role composition sides through turns and style-sheet recasts (`src/comment_review/desk/proof/place.py`, `src/comment_review/desk/evaluate/passes.py`)**:
   - In `passes.py:383-391`, when roles answer `"clean"` (`SideEffect.ACCEPTS`) in Turn 1+ to accept a multi-role `State.COMPOSED` text, `answers_pass` currently overwrites `sides[role] = place.text` so all `place.sides` collapse to identical strings (`State.AGREED`), and in `passes.py:465`, `dispositions_pass` clears `place.sides` to `{}` when the chief applies a style-sheet `recast` on a decided place.
   - Add `composed_sides: dict[str, str] = field(default_factory=dict)` on `Place` (serialized on `MasterProof`):
     - Track each proposing role's latest authored proposal (`marks_pass` via `sides_of(place)`, updated on `SideEffect.REPLACES` and `SideEffect.ADOPTS`, removed on `SideEffect.REMOVES | SideEffect.DEFERS`, and left uncollapsed by `SideEffect.ACCEPTS`).
     - Whenever `_from_sides` (`passes.py:880-900`) composes `>= 2` distinct role proposals via `compose(place.base, sides)`, record `place.composed_sides = dict(authored_sides)` (and when a single role composes `>= 2` proposing marks at one place with no cross-role composition, record `{f"{i + 1}:{one.mark.instruction}": side}`).
     - Preserve `place.composed_sides` when `SideEffect.ACCEPTS` settles the composition to `State.AGREED` or when a chief `RecastRuling` refines an already-composed place (e.g., Stage 5's style-sheet wrap sweep); clear `place.composed_sides` if the place enters `State.CONTESTED` or closes via `TakenInRuling` picking a single side or `original`.

3. **Unified paragraph-text wire validation across Stage 5 and `ChiefCopy` (`src/comment_review/desk/proof/{mark,answer,disposition}.py`, `src/comment_review/flows/bus.py`)**:
   - Extract `_change_problems` (`desk/proof/mark.py:876-914`) into a shared `paragraph_problems(where, label, text, anchor, *, may_empty: bool) -> list[str]` helper enforcing non-whitespace content (except `""` when `may_empty=True`) and refusing lines matching `anchor.strip()`.
   - Run `paragraph_problems` in `Mark.read` (`mark.py:326`), `Rewrite.read` (`answer.py:150`, using the answer's `anchor`), `bus._on_dispositions` (`bus.py:500`, validating `RecastRuling.prose` with `may_empty=True` against `place.anchor`, and refusing whitespace-only `"   "` in `RecastRuling.read`), and `ChiefCopy.deserialize`.
   - No paragraph text can enter Stage 5 (`mark`, `diff-mark`/`turn`, `disposition`) that `ChiefCopy.deserialize` would later refuse.

4. **Total projection in `src/comment_review/flows/chief_copy.py` (~780 lines deleted)**:
   - Delete `_widen_to_unique`, `_edit_mark`, `_tokens`, `_split_dest_edit`, `_rem_map`, `_segment_bounds`, `_lf_to_raw_offsets`, `_move_complement`, `_vacate_and_append_origin_marks`, `_narrow_move_clauses`, `_origin_edit_marks`, `_try_move_marks`, `_marks_for_move`, `_anchor_token`, `_uses_correct`, `_mark_for_place`, and `_verify_round_trip`.
   - `synthesize_chief_copy(proof: MasterProof, root: Path | None = None) -> ChiefCopy`:
     - Validates `admit_proof(proof)` and `unclosed(proof) == []`.
     - Projects each `Place` in `proof.places` directly to `ChiefPlace` (`STANDS` if not `place.changed`, `DELETED` if `place.text == ""`, `SET` with `text=place.text` otherwise; carrying `place.composed_sides`, `_reason_for`, and `_sources_for`).
     - Projects each `Placement.AGREED` move directly to `ChiefMove`, selecting `mover` by checking `move.disposition.taken_side`, then `origin_place.disposition.taken_side`, then `dest_place.disposition.taken_side` (each against `move.movers`), then matching mover side text or `sorted(move.movers)[0]`, while recording all `movers=tuple(sorted(move.movers))` and `snippet=mover_mark.change`.
     - Executes `round_tripped, problems = ChiefCopy.deserialize(proof.stage or CHIEF, chief.serialize())`, raising `CannotTranscribe(tuple(problems))` if `round_tripped is None`, and returns `round_tripped`.

5. **Direct single-door transcription without re-folding (`src/comment_review/flows/transcribe.py`, `proof_views.py`, `stage.py`, `lost.py`, `proof_io.py`)**:
   - `flows/transcribe.py` retains zero references to `MasterProof` (`test_transcribe_module_has_no_master_proof_reference` unchanged):
     - `transcribe_copy(copy: EditCopy, repo: Path)` stays for Stage 4 single-role `proof --copy` (`commands/proof.py:134`).
     - `transcribe_chief(chief: ChiefCopy, repo: Path, *, only: tuple[str, ...] | None = None) -> CopyTranscription`:
       1. Runs `admit_pages(("chief_copy: copy-chief", chief.sheets))` (`CannotAdmit` on identity conflict).
       2. When `only is not None`: verifies every address in `only` is carried on `chief.sheets` (allowing `STANDS` places as no-op approvals per `docs/the-turn.md:378-379`), and verifies every `move` in `chief.moves` satisfies `len(wanted.intersection((move.origin, move.destination))) in (0, 2)` -- raising `CannotApprove("copy-chief <origin> -> <dest>: approve both ends of this move together")` otherwise.
       3. Reads only touched pages from `repo` via `_pages_of` (`PageCache`) for readability and `page.cues.places` cue ordering -- executing **zero** `verify_report` citation re-reads and **zero** `Fold` passes.
       4. Emits `Docket` (`PlaceOutcome.DELETED -> Alteration(cue, None, anchor)`, `PlaceOutcome.SET -> Alteration(cue, place.text, anchor)`) and folded/decided view records carrying `composed_sides`.
   - `flows/proof_views.py`: `StageView` carries `(address, base, after, composed_sides)` directly; `save_replay` writes `<rel>.diff3` for every place with `len(composed_sides) >= 2` (`||||||| base` beside each contributing role's side, e.g. `======= block-context`, `======= function-context`).
   - `flows/stage.py`: `_closed_copy` and `_close` load `ChiefCopy` via `proof_io.decode_chief_copy`; `_build`, `_close`, and `_replayed` call `transcribe_chief`; `_views_through_stage` constructs prior `StageView`s directly from `prev_copy` without re-transcribing against `prev_root` on disk; `_check_declined_shas` and `_declined_addresses` inspect `sheet.places` directly.
   - `flows/lost.py`: `_moves(copies: Sequence[ChiefCopy])` iterates `copy.moves`, matching `move.snippet` from `origin` to `destination` regardless of edits, re-wraps, or recasts at either end.

### Rules, thresholds, special cases, and owner decisions

- **Rules, thresholds, and special cases added**:
  - **Zero** thresholds or heuristic fallback branches added; removes ~780 lines of heuristic inverse-compilation branches (`_widen_to_unique`, `_split_dest_edit`, `_vacate_and_append_origin_marks`, `_narrow_move_clauses`, `_anchor_token`).
  - Adds one structural domain rule on `Place` (`composed_sides` tracks pre-acceptance authored proposals across `SideEffect.ACCEPTS` and style-sheet `RecastRuling`s, clearing on `State.CONTESTED` or single-side `TakenInRuling`) and unifies `paragraph_problems` across `Mark.read`, `Rewrite.read`, `RecastRuling`, and `ChiefCopy.deserialize`.
- **Decisions left for the project owner**:
  1. **Superseding `Process: #435`'s single-role `Mark` wire encoding for `<stage>_chief.json`**: `Process: #435` (`docs/decision-log.md:7909-7928`) ruled that `<stage>_chief.json` is `EditCopy(role="copy-chief")` carrying standard `Mark` rows. Candidate 1 keeps `<stage>_chief.json` as the sole CLI-produced Stage 5 closing artifact, keeps `MasterProof` sealed behind Stage 5 (`test_transcribe_module_has_no_master_proof_reference`), keeps `Docket` purely in-memory, keeps mandatory `sources` attribution, and keeps every CLI flag unchanged, while replacing the internal JSON schema of `<stage>_chief.json` with post-fold `ChiefCopy` (`sheets[].places` + `moves`) and updating `tests/test_chief_copy.py` assertions that inspect `isinstance(..., PatchMark | MoveMark)` on the synthesized chief object.
  2. **Naming of the post-fold container in code and docs**: Whether the class and docs keep the name `ChiefCopy` / `"copy chief's edit copy"` (preserving existing CLI output `"<out>: the copy chief's edit copy"` and `vocabulary.toml:50,101-103`) or adopt a distinct editorial-register term in `docs/the-turn.md` and `vocabulary.toml`.
  3. **`.diff3` retention when a composed place is subsequently `recast` by the copy chief**: Candidate 1 preserves the roles' contributing `composed_sides` alongside `composed: <final recast text>` when the chief recasts an already-composed place (e.g. for style-sheet width), while omitting `.diff3` when the chief resolves an uncomposed `State.CONTESTED` conflict via `taken_in` or `recast`; the owner can choose if chief-recast compositions should also omit `.diff3` or label `copy-chief` separately.

### What happens with the next case nobody has seen

- **Absorbed by design**:
  - Single-line or multi-line agreed moves where *every* word of the moved snippet is rewritten at the destination AND the origin remainder is simultaneously rewritten or emptied AND `dest.base` is re-wrapped across comment leaders (`ChiefMove` records `(origin, destination, mover, snippet)` independently of `origin.text` and `dest.text`).
  - Fan-in moves (`a.py@b1 -> c.py@b1` and `b.py@b1 -> c.py@b1`), fan-out partial moves (`a.py@b1 -> b.py@b1` and `a.py@b1 -> c.py@b1`), and chained moves (`a.py@b1 -> b.py@b1` and `b.py@b1 -> c.py@b1`) within the same stage (`ChiefCopy.moves` carries each `ChiefMove` independently while each `ChiefPlace` carries its single folded text, and `--only` atomicity transitively couples connected move endpoints without composition collisions).
  - Paragraphs with repeated identical tokens/whitespace where no unique non-whitespace `claim.from` substring exists (`ChiefPlace` carries whole-paragraph `text`, needing no unique quote).
  - Multi-turn 3-role compositions where roles mix `patch` extensions and `"clean"` acceptances across turns (`composed_sides` retains each contributing role's last authored side).
- **Would require a future ruling (outside 0.2.4 scope)**:
  - External non-code move destinations (`docs/the-mark.md:329-340`, `Process: #173`), which are currently refused upstream at `mark` before Stage 5.

---

## Candidate 2: Single-Transaction Stage Closure (`stage close` Projects Closed `MasterProof` into Sealed `ChiefCopy`)

### How it works and how it changes the machinery

Uses Candidate 1's exact `ChiefCopy` domain container (`desk/proof/chief_copy.py`), `Place.composed_sides` tracking, shared `paragraph_problems`, and direct `transcribe_chief` pipeline, and additionally consolidates Stage 5 closure persistence (`DP4.2`) into `stage close`:

1. **Stage 5 commands advance only `MasterProof` and turn batches (`src/comment_review/commands/{collate,turn,disposition,report}.py`)**:
   - Remove `--chief-out` from `collate` and `turn`, remove `--out` from `disposition`, and delete `report.write_chief_copy`.
   - `collate`, `turn`, and `disposition` read and write only `MasterProof` (`--proof-out`) and turn batches (`--batch-out`), eliminating the two-file partial-write window and avoiding eager synthesis of `<stage>_chief.json` on `collate` exit `0` before Stage 5's mandatory whole-paragraph read and style-sheet `recast` sweep (`SKILL.md:584-604`).
2. **`stage close` owns projecting and sealing `ChiefCopy` (`src/comment_review/flows/stage.py`, `commands/stage.py`)**:
   - `stage close --jacket J --stage S --proof <closed_master_proof.json> [--repo .]` loads the closed `MasterProof`, verifies `proof.stage == S`, `proof.dispatched == entry.dispatched`, and `unclosed(proof) == []`, runs `synthesize_chief_copy(proof)` to produce `ChiefCopy`, writes `<run-dir>/<stage>_chief.json`, verifies `<run-dir>/proof_<stage>/` via `transcribe_chief` + `revise.pull`, and records `Closed(stored_path(chief_path), sha256)` in `jacket.json`.
   - Downstream `stage open`, `proof --jacket [--only]`, `lost --jacket`, and `proof_views.py` still read only the sealed `<run-dir>/<stage>_chief.json` (`ChiefCopy`), keeping `flows/transcribe.py` completely free of `MasterProof`.

### Rules, thresholds, special cases, and owner decisions

- **Rules, thresholds, and special cases added**:
  - Same zero-heuristic projection rules as Candidate 1, plus one lifecycle rule: `<stage>_chief.json` is produced once per stage, inside `stage close`, rather than eagerly on every exit-`0` fold command.
- **Decisions left for the project owner**:
  - All owner decisions from Candidate 1, **plus** superseding `Process: #434` item 3 and `Process: #435`'s CLI flag contract (`collate --chief-out`, `turn --chief-out`, `disposition --out`, `stage close --chief` -> `stage close --proof`), which crosses into the `agents` lane (`src/plugin/skills/comment-review/SKILL.md`) and `systems` lane (`scripts/smoke_middle.ps1`, `tests/gates/test_shipped_no_backdoors.py` / `test_skill_commands.py`) and requires `flows/stage.py` to import `MasterProof` at the `close_stage` entry point.

### What happens with the next case nobody has seen

- Absorbs the exact same unseen move, composition, and paragraph cases as Candidate 1, and additionally prevents any workflow bug where an agent passes a stale pre-recast `<stage>_chief.json` (written when `collate` exited `0`) to `stage close` after running post-collate style-sheet `disposition` recasts into `ruling<k>.json` without `--out`.
- Candidate 1 is marked ahead of Candidate 2 as the best end result because `Process: #435` deliberately excluded `MasterProof` from `flows/stage.py` (`stage close --chief`), and Candidate 1 achieves complete domain and wire fidelity within `backend` without cross-lane CLI flag churn across `SKILL.md` and `smoke_middle.ps1` (while stale chief-copy passage in Candidate 1 is trivial to prevent if desired by omitting `--chief-out` until closure).

---

## Candidate 3: Two-End Settled `Move` Marks and Sheet-Level Composition Metadata Inside `EditCopy`

### How it works and how it changes the machinery

Preserves `EditCopy` (`src/comment_review/desk/proof/edit_copy.py`) as the single container class across both Stage 4 reviewer copies and Stage 5 `<stage>_chief.json` (`Process: #435`), resolving the representation gap by reopening the provisional single-`Mark` `move` shape (`docs/the-mark.md:132-181`, `TODO/move-is-a-composite-mark.md` T59) and attaching post-fold metadata to `EditCopy` / `Sheet`:

1. **Dual-end text on `MoveMark` (or paired origin/destination move marks) (`docs/the-mark.md`, `src/comment_review/desk/proof/mark.py`, `desk/marks/table.py`, `tests/gates/test_mark_shape.py`)**:
   - Extend `MoveMark`'s `claim` keys from `("from", "to")` to carry the original moved snippet (`claim.snippet`, or keep `change` as moved snippet and carry explicit settled `origin_text` alongside destination `raw_text`) so a `MoveMark` on `EditCopy(role="copy-chief")` states both `origin_place.text` and `dest_place.text` directly while preserving the unedited `snippet` for `flows/lost.py` and `(from, to)` for `transcribe._scope_to_only`.
   - Exempt `copy.role == CHIEF` (or post-placement move marks carrying explicit end texts) from `_move_reads`'s `first_word_dropped(mark.change, mark.raw_text)` and `_without_once` checks so destination word edits and re-wraps never drop or narrow `MoveMark`.
2. **Whole-paragraph chief marks and sheet-level `composed_sides` (`desk/proof/sheet.py`, `flows/chief_copy.py`)**:
   - Delete the heuristic move/patch splitters in `flows/chief_copy.py`; emit one whole-paragraph `Mark` per changed non-move place and one two-end `MoveMark` per agreed move.
   - Add an optional `composed_sides: dict[str, dict[str, str]] = {}` map (`address -> {role: side_text}`) on `Sheet` (keeping `Mark.FIELDS` at 8 fields) so `proof_views.save_replay` renders multi-role `.diff3` views when `Sheet.composed_sides` has an entry for `place.address`.
3. **Wire round-trip and `copy.role == CHIEF` fast-path transcription (`flows/chief_copy.py`, `flows/transcribe.py`)**:
   - Share `paragraph_problems` across `Mark.read`, `Rewrite.read`, and `RecastRuling`, and call `EditCopy.deserialize(..., chief.serialize())` in `synthesize_chief_copy`.
   - In `flows/transcribe.py:transcribe_copy`, branch on `if copy.role == CHIEF:` to project `Sheet.marks` directly into `Docket` and `StageView` without re-running `verify_report` or the 9-pass `Fold` reducer.

### Rules, thresholds, special cases, and owner decisions

- **Rules, thresholds, and special cases added**:
  - Adds `copy.role == CHIEF` special-case branches in `_move_reads`, `claim_verbatim_problems` (for paragraphs whose `base` is whitespace-only or non-quotable), and `transcribe_copy`.
  - Retains synthetic dummy claims on `AddMark` (`named_anchor=f"`{_anchor_token(...)}`"` and `missing=reason`) to satisfy `Mark.read`'s 8-fieldreviewer `claim_all` rules.
- **Decisions left for the project owner**:
  - Reopening `docs/the-mark.md:105-181` (`move` claim keys and provisional single-`Mark` rules), updating `reviewer-brief.md` (`agents` lane) if `MoveMark.claim_all` changes for reviewers as well, and approving role-switched (`role == "copy-chief"`) validation exemptions on `EditCopy`.

### What happens with the next case nobody has seen

- Absorbs single-move concurrent edits/recasts and multi-role `.diff3` views, **except** when two agreed moves in the same stage land at the *same* destination place (`a.py@b1 -> c.py@b1` and `b.py@b1 -> c.py@b1`): two `MoveMark`s on `chief` both carrying `raw_text = dest_place.text` still collide or require a deduplication special case in the `copy.role == CHIEF` transcription branch, and any future reviewer-side `Mark.read` tightenings on `claim` keys immediately pressure `copy-chief` dummy-claim fabrication again. Because Candidate 3 turns `EditCopy` into two distinct schemas switched on `role == "copy-chief"`, Candidate 1's explicit type boundary is cleaner and requires fewer special cases.

---

## Notes for the coordinator (interactions with other chosen problems)

- **`P5` (`MasterProof` incremental `disposition` state)**: In Candidate 1 (and Candidate 2), tracking `Place.composed_sides` (derived from `Place.filed` + turn `answers` before `dispositions_pass`) aligns directly with `P5`'s separation of pre-disposition role-fold state from accumulated chief dispositions: re-deriving pre-disposition `Place` state and `Move` placement on each `disposition` fold ensures `Place.composed_sides` and `move.movers` are never destructively lost across chained `ruling<k>.json` saves.
- **`P13` (Set-proof bundle assembly and sidecars)**: In Candidate 1, `ChiefCopy` carries `base`, `text`, `composed_sides`, `path`, and `reading` directly on its `ChiefSheet`s, so `stage close` (`_views_through_stage` at `flows/stage.py:767-796`) and `replay` (`flows/stage.py:1134-1175`) can assemble cumulative `StageView`s and cumulative `documented` cues (`a*` docstrings and `f0` interpreter lines) across stages in one shared helper without requiring `root<prev>` directories to remain on disk.
- **`P22` (`differences.diff3` line-break normalization and wrap unification)**: Candidate 1 restores multi-role `composed_sides` to `proof_views.save_replay` (`flows/proof_views.py:207-211`), making `save_replay` actively exercise `differences.diff3` on multi-role Stage 5 compositions; `P22`'s `differences.diff3` unterminated-line / CRLF normalization directly governs how those restored `.diff3` blocks render on disk.
- **`P4` and `P19`**: No conflicting design constraints; Candidate 1 touches neither `human.toml` query matching (`P4`) nor per-language comment-delimiter / prose-run folding (`P19`), while restoring intact `ChiefMove.snippet` inputs to `flows/lost.py` where `P19`'s `reading/prose.py` runs.
