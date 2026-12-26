# Criteria for P1

- Problem: `P1` -- `EditCopy(role="copy-chief")` forces post-merge Stage 5 decisions back through pre-merge single-role `Mark` constraints, dropping or narrowing edited `MoveMark`s, erasing multi-role `.diff3` views, and skipping wire deserialization.
- Run record: `docs/reviews/2026-12-25-broken-review/run-record.md`
- Problem record: `docs/reviews/2026-12-25-broken-review/problems\P1\solving\problem-record.md`

## Criteria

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
