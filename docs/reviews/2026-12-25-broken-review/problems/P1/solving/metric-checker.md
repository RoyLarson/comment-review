# Metric Check for P1

- Problem: `P1` -- `EditCopy(role="copy-chief")` forces post-merge Stage 5 decisions back through pre-merge single-role `Mark` constraints, dropping or narrowing edited `MoveMark`s, erasing multi-role `.diff3` views, and skipping wire deserialization.
- Run record: `docs/reviews/2026-12-25-broken-review/run-record.md`
- Problem record: `docs/reviews/2026-12-25-broken-review/problems\P1\solving\problem-record.md`
- Checked criteria source: `docs/reviews/2026-12-25-broken-review/problems\P1\solving\metric-writer.md`

## Problem Unity, Split, and Restatement Check

- **Split**: None. All six parts (`C3`, `C4`, `W2`, `A1`, `D1`, `I1`) share one design cause: Stage 5 closes by reverse-compiling post-fold `MasterProof` decisions (converged multi-role compositions, agreed two-end `Move`s with concurrent edits/re-wraps/recasts, additions, and style-sheet `recast`s) into pre-fold single-reviewer `EditCopy(role="copy-chief")` `Mark`s in `src/comment_review/flows/chief_copy.py`, and downstream stages reconstruct outcomes by deserializing and re-folding that single-role `EditCopy`. Moving-snippet narrowing/dropping (`C3`, `W2`, `A1`, `D1`, `I1`), multi-role `.diff3` erasure (`D1`, `I1`), in-memory `Mark` construction bypassing `Mark.read` wire checks that reject post-merge edits/recasts (`C4`, `W2`, `A1`, `D1`, `I1`), and repeated `admit` + 9-pass `Fold` re-execution across stage hops (`A1`, `I1`) are four consequences of that same boundary representation mismatch; solving one part in isolation (for example, adding `EditCopy.deserialize` inside `_verify_round_trip` without addressing the pre-merge `Mark` constraints) would either turn valid Stage 5 recasts/whitespace splits into `CannotTranscribe` refusals or leave the remaining representation defects in place.
- **Restatement**: None (`problems/P1/problem.md` unchanged). `P1`'s current `Statement` and `Consequence` match what `C3`, `C4`, `W2`, `A1`, `D1`, and `I1` establish in the code (`src/comment_review/flows/chief_copy.py:147-914`, `src/comment_review/flows/proof_views.py:70-82, 184-212`, `src/comment_review/flows/transcribe.py:196-206, 262`, `src/comment_review/flows/lost.py:102-138`, `src/comment_review/flows/stage.py:332, 790, 832, 858, 1140`).
- **Not-yet-understood**: No (all seven criteria pass).

## Per-Criterion Check

### Criterion 1: Lossless agreed-move provenance, attribution, and two-end atomicity under concurrent edits
- **Test 1 (Checkable against a proposed design)**: **Pass**. A reader can trace an agreed move (`Placement.AGREED`) with concurrent edits, re-wraps, or recasts at either end (and multi-mover `move.disposition`, `origin_place.disposition`, or `dest_place.disposition`) across Stage 5 closure into Stage 7a `lost --jacket` and Stage 7b `proof --jacket --only` and verify whether origin-to-destination move identity, mover/`sources` attribution, both ends' decided text, destination sentence survival (`Process: #425`, `#426`), and two-end `--only` atomicity (`Process: #56`, `#192`, `#283`; `docs/the-mark.md:183-206`) hold.
- **Test 2 (Describes the result, not a solution's shape)**: **Pass**. States the required end-to-end semantic invariants for agreed moves without prescribing any container schema, mark split, or design pattern.
- **Evidence check**: **Pass**. Supported by `C3`, `W2`, `A1`, `D1`, and `I1` (`src/comment_review/flows/chief_copy.py:236-331, 480-491, 662-720, 848-862`; `src/comment_review/flows/lost.py:102-138`; `src/comment_review/flows/transcribe.py:196-206`; `docs/the-mark.md:183-214`).
- **Verdict**: **Keep**.

### Criterion 2: Multi-role `.diff3` comparison views preserved in set proofs
- **Test 1 (Checkable against a proposed design)**: **Pass**. A reader can trace a `State.COMPOSED` multi-role paragraph closed at Stage 5 through `stage close` (`proof_<stage>/`), subsequent `stage open` (`root<stage>/`), and Stage 7a/7b `proof --jacket` (`proof/`) and check whether `<rel>.diff3` files (`||||||| base` beside each contributing role's side) are emitted.
- **Test 2 (Describes the result, not a solution's shape)**: **Pass**. States the required comparison-view output (`Process: #429`, `#438`; `src/plugin/skills/comment-review/SKILL.md:678-679`) without prescribing how contributing role sides cross the Stage 5 boundary.
- **Evidence check**: **Pass**. Supported by `D1` and `I1` (`src/comment_review/flows/chief_copy.py:722-782`; `src/comment_review/flows/proof_views.py:6-7, 70-82, 184-212`; executed check over a two-role composed paragraph producing `.diff` and zero `.diff3` files).
- **Verdict**: **Keep**.

### Criterion 3: Producer/consumer wire equivalence across Stage 5 closure and `stage close`
- **Test 1 (Checkable against a proposed design)**: **Pass**. A reader can check whether Stage 5 closing commands (`collate`, `turn`, `disposition`) and `stage close` / downstream readers share equivalent wire deserialization and admission semantics across all inputs -- including whitespace-only changes, lines matching `place.anchor`, and newly added comments -- so no closing artifact emitted at exit `0` can be refused downstream on wire deserialization or admission.
- **Test 2 (Describes the result, not a solution's shape)**: **Pass**. States the producer/consumer wire equivalence invariant without prescribing where wire validation runs or which wire schema crosses the boundary.
- **Evidence check**: **Pass**. Supported by `C4`, `W2`, `A1`, `D1`, and `I1` (`src/comment_review/flows/chief_copy.py:162, 202, 750-760, 885-914`; `src/comment_review/desk/proof/mark.py:319-328, 350-360`; `src/comment_review/flows/stage.py:832-834`).
- **Verdict**: **Keep**.

### Criterion 4: Native boundary representability without silent semantic degradation
- **Test 1 (Checkable against a proposed design)**: **Pass**. A reader can evaluate every valid closed Stage 5 outcome class (single-role edits, multi-role compositions, agreed moves with concurrent truth-fixes, re-wraps, or recasts at either end, additions, deletions, and style-sheet recasts) against a proposed boundary contract to check that none falls back silently to weaker semantics (unlinked drops/adds or narrowed move snippets) or relies solely on a net-text post-hoc check that passes when move identity or multi-role provenance is lost.
- **Test 2 (Describes the result, not a solution's shape)**: **Pass**. States representational completeness and absence of silent degradation across the Stage 5 -> downstream boundary without naming a container type, mark structure, or design pattern.
- **Evidence check**: **Pass**. Supported by `W2` (`_verify_round_trip` counterevidence at `src/comment_review/flows/chief_copy.py:897-912`), `A1`, `D1`, and `I1`.
- **Verdict**: **Keep**.

### Criterion 5: Removal of heuristic inverse-compilation and dummy-claim fabrication
- **Test 1 (Checkable against a proposed design)**: **Pass**. A reader can inspect a proposed design's Stage 5 closure path and check whether it eliminates cascading heuristic repair passes, substring-widening and trial-`compose` search loops, line-by-line move shrinking, and fabricated placeholder claims (`src/comment_review/flows/chief_copy.py`), and whether changes to fold/turn/disposition rules require new inverse-solver branches.
- **Test 2 (Describes the result, not a solution's shape)**: **Pass**. Measures how much problem-causing inverse-solver machinery a solution removes (directly reflecting `A1`, `D1`, and `I1`) while leaving open what positive boundary representation replaces it (for example, post-fold settlement records, an updated `EditCopy` / `Mark` model, or another sealed Stage 5 closing representation).
- **Evidence check**: **Pass**. Supported by `A1`, `D1`, and `I1` (`src/comment_review/flows/chief_copy.py:111-117, 147-221, 236-331, 364-782`).
- **Verdict**: **Keep**.

### Criterion 6: Elimination of redundant cross-stage fold convergence re-execution
- **Test 1 (Checkable against a proposed design)**: **Pass**. A reader can trace `stage close`, `stage open` for subsequent stages, `proof --jacket`, and `lost --jacket` in a proposed design and verify whether consuming an already-closed stage avoids repeatedly re-running multi-role claim verification (`flows.verify.admit`) and the 9-pass `Fold` convergence reducer across stage hops.
- **Test 2 (Describes the result, not a solution's shape)**: **Pass**. States the operational result of consuming closed-stage decisions without prescribing how decided outcomes are carried or persisted across stages.
- **Evidence check**: **Pass**. Supported by `P1` Consequence, `A1` (`Q-A3`), and `I1` (`src/comment_review/flows/transcribe.py:262`; `src/comment_review/flows/stage.py:332, 790, 858, 1140`, where `admit` + `Fold` run up to 8 times on `4a_chief.json` in a `4a -> 4c -> 6` run; `lost --jacket` currently reads `closed_copies` via `decode_copy` without `Fold` and likewise must not run `admit` + `Fold`).
- **Verdict**: **Keep**.

### Criterion 7: Fit with governing pipeline invariants, anti-subversion boundaries, and owner decisions
- **Test 1 (Checkable against a proposed design)**: **Pass**. A reader can check each governing invariant against a proposed design: (1) zero agent-authored raw structured containers or raw-container CLI backdoors (`Process: #30`, `#434`, `#441` gates 2, 3, 7); (2) open `MasterProof` fold state kept sealed inside Stage 5 behind a single CLI-verified stage-closing boundary (`Process: #435`, `#441` gate 1); (3) attributed `sources` preserved on closed stage records and `<repo>` (`ORIGINAL ROOT`) kept byte-for-byte untouched until Proofreader (`Stage 8`) review and code-preservation verification succeed (`Process: #435`, `#438`, `#443`); and (4) explicit surfacing of any owner decision required to reopen or supersede active rulings (`docs/the-mark.md:132-181`, `Process: #435`) rather than silently bypassing existing gates.
- **Test 2 (Describes the result, not a solution's shape)**: **Pass**. Captures project boundary invariants and explicit owner-decision accounting without locking solution agents into or out of designs that supersede `docs/the-mark.md:132-181` or `Process: #435` via an explicit owner decision.
- **Evidence check**: **Pass**. Supported by `run-record.md:3, 7-11`, `A1`, `D1`, `I1`, `docs/decision-log.md:7896-8072` (`#434`, `#435`, `#438`, `#441`, `#443`), `docs/the-mark.md:132-181`, and `tests/test_chief_copy.py:90-103`.
- **Verdict**: **Keep**.

## Passing Criteria for P1

### 1. Lossless agreed-move provenance, attribution, and two-end atomicity under concurrent edits
Every agreed move (`Placement.AGREED`) preserves its full origin-to-destination link, selected mover and `sources` attribution (honoring `move.disposition`, `origin_place.disposition`, and `dest_place.disposition`), and decided text at both ends across Stage 5 closure into all downstream stages, regardless of whether moved or surrounding words are edited, re-wrapped, or recast at either end during composition, turns, or chief disposition:
- Stage 7a `lost --jacket` accounts for the relocated sentences at their destination rather than reporting them as lost from the origin (`Process: #425`, `#426`).
- Stage 7b `proof --jacket --only` enforces two-end move atomicity, refusing any selection that includes one end of an agreed move without the other (`Process: #56`, `#192`, `#283`; `docs/the-mark.md:183-206`).

### 2. Multi-role `.diff3` comparison views preserved in set proofs
Multi-role composed paragraphs (`State.COMPOSED`) closed at Stage 5 retain the contributing role sides needed for downstream set-proof generation (`proof_<stage>/`, `root<stage>/`, and `proof/`) to emit `<rel>.diff3` comparison files (`||||||| base` beside each contributing role's side), rather than collapsing multi-role compositions into a single synthetic side that suppresses `.diff3` output (`Process: #429`, `#438`).

### 3. Producer/consumer wire equivalence across Stage 5 closure and `stage close`
No Stage 5 closing command (`collate`, `turn`, `disposition`) can emit a closing artifact and exit `0` that `stage close` or downstream readers subsequently refuse on wire deserialization or admission -- including when decided paragraphs or edits contain whitespace-only changes, lines matching `place.anchor`, or newly added comments (`C4`, `W2`, `A1`, `D1`, `I1`).

### 4. Native boundary representability without silent semantic degradation
Every valid closed Stage 5 outcome -- single-role edits, multi-role compositions, agreed moves with concurrent truth-fixes, re-wraps, or recasts at either end, additions, deletions, and style-sheet recasts -- is representable across the Stage 5 -> downstream boundary without silent fallback to weaker semantics (such as unlinked drops and adds or narrowed move snippets) and without relying on a net-text-only post-hoc check that passes when move identity or multi-role provenance is lost (`W2`, `A1`, `D1`, `I1`).

### 5. Removal of heuristic inverse-compilation and dummy-claim fabrication
Producing the Stage 5 closing artifact requires no cascading heuristic repair passes, token-widening and trial-composition search loops, line-by-line move shrinking, or fabricated placeholder claims (such as synthetic backticked anchor keywords) to reconstruct outcomes that Stage 5 has already decided, removing the inverse-solver machinery in `src/comment_review/flows/chief_copy.py` and requiring no new inverse-solver branches when fold, turn, or disposition rules change (`A1`, `D1`, `I1`).

### 6. Elimination of redundant cross-stage fold convergence re-execution
Downstream consumers of a closed stage (`stage close`, `stage open` for subsequent stages, `proof --jacket`, and `lost --jacket`) consume the stage's decided outcomes without re-running multi-role claim verification and the 9-pass `Fold` convergence reducer repeatedly across every stage hop (`A1`, `I1`).

### 7. Fit with governing pipeline invariants, anti-subversion boundaries, and owner decisions
The design preserves the project's governing requirements across Stages 5--8 and explicitly accounts for any owner decision it requires:
- Agents author no raw structured containers and gain no raw-container CLI backdoors (`Process: #30`, `#434`, `#441` gates 2, 3, 7).
- Open `MasterProof` fold state stays sealed inside Stage 5 behind a single CLI-verified stage-closing boundary into write-end transcription (`Process: #435`, `#441` gate 1).
- Closed stage records carry attributed `sources` (`Process: #435`), and `<repo>` (`ORIGINAL ROOT`) remains byte-for-byte untouched until Proofreader (`Stage 8`) review and code-preservation verification succeed (`Process: #438`, `#443`).
- Any change that reopens or supersedes an active project ruling -- such as provisional single-`Mark` `move` (`docs/the-mark.md:132-181`) or `EditCopy(role="copy-chief")` single-role `Mark` encoding (`Process: #435`) -- is surfaced explicitly as an owner decision rather than silently bypassing existing gates.
