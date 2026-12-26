# P1 Solution Candidates (`P1-agent-1`)

## Impossible by design -- stepping back from the current shape

Every symptom in `P1` -- dropped or line-shrunk agreed `Move`s when moved words are edited or re-wrapped (`C3`, `W2`), missing multi-role `.diff3` comparison views in set proofs (`D1`, `I1`), Stage 5 closing commands exiting `0` on artifacts that `stage close` rejects on wire deserialization (`C4`), 750+ lines of heuristic token-diff / quote-widening / trial-composition / dummy-anchor inverse solvers in `flows/chief_copy.py`, and up to 8 redundant `admit` + 9-pass `Fold` re-executions per closed stage (`A1`, `I1`) -- stems from one category conflation:

`EditCopy` and `Mark` (`docs/the-mark.md`) model a **pre-merge, single-reviewer surgical proposal** against `place.base`, whose invariants exist to verify what one reviewer claimed (`claim_verbatim_problems` requiring `base.count(quoted) == 1`, `AddMark` requiring a backticked declaration token in `claim.anchor`, and `_move_reads` forbidding any dropped word of `dest.base` or `mark.change` so a reviewer cannot silently drop or invent sentences in transit). Stage 5 (`Fold` -> closed `MasterProof`, sound contrast `I17`) produces a **post-merge, multi-role editorial settlement** where compatible proposals across roles have already composed, agreed moves have had words updated or re-wrapped at either end on turns or chief recasts (`Process: #205`, `#283`), and every place already holds its decided text (`sound contrast D13` on the write side).

`P1` becomes **impossible by design** when:
1. **Stage 5 closes by forward projection, never inverse compilation**: the Stage 5 closing boundary records the already-decided per-place outcomes, contributing multi-role composition sides, and agreed move links/snippets directly, rather than inverting `(base, text)` deltas back into single-reviewer substring claims.
2. **Entry doors and wire deserialization share one replacement-paragraph invariant**: `Mark.read`, `Rewrite.read` (turn answers), `RecastRuling` (chief recasts), and the Stage 5 closing container enforce the same paragraph well-formedness rules (`""` allowed only where whole-paragraph deletion is legal; whitespace-only strings refused as `constants.EMPTY_PATCH`; lines matching `anchor` refused consistently), and Stage 5 closing commands round-trip through the consumer's exact wire deserializer before writing to disk.
3. **Downstream stages transcribe settled outcomes directly without re-folding**: `stage close`, `stage open`, `proof --jacket [--only]`, and `lost --jacket` project settled places and agreed moves into `(Docket, StageView)` in `O(places)` without re-running `verify_report` citation I/O or the 9-pass `Fold` reducer.

### Approaches explored and dropped

- **Patching `flows/chief_copy.py`'s inverse solver + adding wire round-trip check**: Dropped. Adding `EditCopy.deserialize` in `_verify_round_trip` would turn silent `stage close` failures into Stage 5 `CannotTranscribe` crashes without making edited single-line moves representable under `_move_reads`, still collapses multi-role compositions under one `role="copy-chief"` (erasing role names from `.diff3` or clashing with chief style-sheet recasts in `composed_side`), keeps dummy `_anchor_token` fabrication, and still re-runs `admit` + `Fold` at every stage hop (failing Criteria 1, 2, 4, 5, 6).
- **Reopening `docs/the-mark.md` (`DP8`) or stuffing bimodal settled/unsettled modes onto `EditCopy`**: Dropped. Relaxing `_move_reads`, `quotes_original`, or `AddMark.needs_anchor` on `Mark` weakens Stage 4 anti-hallucination verification on reviewer copies, while keeping those checks on `Mark` forces dummy-claim fabrication (`"`b0`"`, `from_=place.base`) at Stage 5 close. Conversely, branching `if copy.role == "copy-chief":` across `EditCopy`, `Sheet`, and `transcribe_copy` to hold non-`Mark` settled entries turns `EditCopy` into a disguised two-type union violating Single Responsibility.

---

## Candidate 1 (Best Possible End Result): Dedicated Post-Fold Stage Settlement Container (`FairCopy`) with Direct `O(places)` Transcription

### How it works and how it changes the machinery

In publishing's register (`AGENTS.md`, `docs/vocabulary.md`, `TODO/completed/nothing-makes-the-fair-copy.md:118-120`), Stage 4 reviewers mark their **`EditCopy`**; Stage 5 collates and rules on the **`MasterProof`**; and Stage 5 closes by emitting the stage's **`FairCopy`** -- the clean, settled copy of record from which downstream stages set type, render comparison views, enforce partial-approval move atomicity, and check `lost` sentences.

1. **Shared replacement-paragraph invariant across all desk inputs (`src/comment_review/desk/proof/{mark,answer,disposition}.py`, `src/comment_review/flows/bus.py`)** (`DP3`):
   - Extract `_change_problems` in `desk/proof/mark.py:876-914` into a shared helper `replacement_problems(where, label, text, anchor, *, may_empty: bool) -> list[str]` in `desk/proof/mark.py`.
   - Call `replacement_problems(..., may_empty=cls.may_empty)` in `Mark.read` (unchanged behavior), `replacement_problems(..., may_empty=False)` in `Answer.read` when `cls.owes_change` (`Rewrite` already carries `anchor` on `desk/proof/answer.py:166`, closing the turn anchor-line gap), `replacement_problems(..., anchor="", may_empty=True)` in `RecastRuling._read_own` (`desk/proof/disposition.py:185`, refusing whitespace-only `--prose "   "` as `constants.EMPTY_PATCH` while preserving `--prose ""` for whole-paragraph deletion), and `replacement_problems(..., anchor=place.anchor, may_empty=True)` in `flows/bus.py:_on_dispositions` (where `place.anchor` is in hand).

2. **Multi-role composition provenance recorded during forward `Fold` (`src/comment_review/desk/proof/place.py`, `src/comment_review/desk/evaluate/passes.py`)** (`DP5`, `DP6`):
   - Add `composed_sides: dict[str, str] = field(default_factory=dict)` to `Place` (`place.py`, serialized/deserialized alongside `sides`, defaulting to `{}`).
   - Reset `place.composed_sides = {}` at the start of `marks_pass` (`passes.py:280`) so every `Fold` derives it fresh.
   - In `_from_sides` (`passes.py:880-900`), whenever `len(distinct) >= 2` and `composed = compose(place.base, sides)` succeeds, set `place.composed_sides = dict(sides)` (recording `{role: pre_composition_side_text}` for each contributing role). Also, when `len(sides) == 1` and a single role composed 2+ distinct proposing marks of its own via `composed_side` (`passes.py:109-114`), record `{f"{i + 1}:{one.mark.instruction}": mark_text}` so single-role multi-mark stage compositions retain their `.diff3` breakdown too.
   - In `_settled_single_side` (`passes.py:809-849`), preserve `place.composed_sides` when `place.composed_sides and text == place.text` (i.e., when owed readers subsequently answer `clean` to accept the composition or defer via `query`, transitioning `State.COMPOSED -> State.AGREED`), and clear `place.composed_sides = {}` if turns escalate (`State.CONTESTED`) or converge on a different uncomposed single side.
   - In `dispositions_pass` (`passes.py:427-466`), `TakenInRuling` (picking one role's side or `original`) clears `place.composed_sides = {}`; `RecastRuling` with non-empty `prose` on an already-composed place (e.g., max-turns closure or Stage 5 style-sheet width `recast`) retains `place.composed_sides` so downstream `.diff3` views still display the contributing role sides beside `||||||| base` and `composed: <final_text>`.

3. **New post-fold domain container `FairCopy` (`src/comment_review/desk/proof/fair_copy.py`)** (`DP1`, `DP7`, `DP8`):
   - Lives in `desk/proof/` (zero imports from `binder`, `docket`, `results`, `machine`, or `flows`, preserving `tests/test_areas.py` with zero `KNOWN` additions).
   - Frozen dataclasses with strict `serialize()` and `deserialize(where, data) -> tuple[FairCopy | None, list[str]]`:
     - `SettledPlace(address: str, anchor: str, base: str, text: str | None, reason: str, sources: tuple[Source, ...], composed_sides: dict[str, str] = {})`.
     - `SettledMove(origin: str, destination: str, movers: tuple[str, ...], snippets: tuple[str, ...], reason: str, sources: tuple[Source, ...])`.
     - `SettledSheet(path: str, sha: str, reading: ReadingContext, places: tuple[SettledPlace, ...])`.
     - `FairCopy(stage: str, read_from: dict, sheets: tuple[SettledSheet, ...], moves: tuple[SettledMove, ...] = (), dispatched: tuple[str, ...] = (), role: str = CHIEF)`.

4. **Forward synthesis with wire round-trip verification (`src/comment_review/flows/chief_copy.py`, `src/comment_review/flows/proof_io.py`, `src/comment_review/commands/report.py`)**:
   - Delete all ~750 lines of heuristic inverse-compilation.
   - Replace with a ~130-line forward projector `synthesize_fair_copy(proof: MasterProof, root: Path) -> FairCopy` that runs `FairCopy.deserialize(proof.stage or CHIEF, wire)` before returning.
   - CLI flags (`collate --chief-out`, `turn --chief-out`, `disposition --out`, `stage close --chief`) remain unchanged.

5. **Direct `O(places)` write-end transcription without re-folding (`src/comment_review/flows/transcribe.py`, `src/comment_review/flows/proof_views.py`, `src/comment_review/flows/stage.py`, `src/comment_review/flows/lost.py`)**:
   - Keep `transcribe_copy(copy: EditCopy, repo: Path)` for Stage 4 single-role `proof --copy`.
   - Add `transcribe_fair_copy(fair: FairCopy, repo: Path, *, only: tuple[str, ...] | None = None) -> FairTranscription` running zero `admit()` calls, zero `verify_report()` citation reads, and zero `Fold` passes.

### Rules, thresholds, special cases, and owner decisions

- **Rules, thresholds, and special cases added**: Zero thresholds or heuristic repair loops added; removes ~750 lines of special-case inverse-compilation machinery.
- **Decisions left for the project owner**:
  1. Refining `Process: #435` from `EditCopy(role="copy-chief")` `Mark` rows to `FairCopy` (`SettledSheet` / `SettledPlace` / `SettledMove`) on `<stage>_chief.json`.
  2. Anchor-line exclusion on turn `Rewrite` and chief `RecastRuling`.

---

## Candidate 2: Direct Stage Closure on Sealed `MasterProof` Behind a Reader-Side `ClosedStage` `Protocol` (Retiring `<stage>_chief.json`)

Closes directly on `MasterProof` (`--proof-out`) and reads closed stages downstream through a narrow structural `typing.Protocol`.

---

## Notes on Interactions with Other Chosen Problems

- **Interaction with `P5`**: `Place.composed_sides` resets at the top of `marks_pass` and computes during `marks_pass` / `answers_pass` before `dispositions_pass`.
- **Interaction with `P4`**: Shared `replacement_problems(..., may_empty=True)` on `RecastRuling` allows `prose == ""` while rejecting whitespace-only `prose == "   "`.
- **Interaction with `P13`**: `_views_through_stage` builds `StageView`s directly from prior closed `FairCopy` files in memory without requiring `root<prev>` worktrees on disk.
- **Interaction with `P19` and `P22`**: Passes `SettledMove.snippets` verbatim to `flows/lost.py` with zero duplicate delimiter-stripping or wrap-folding code.
