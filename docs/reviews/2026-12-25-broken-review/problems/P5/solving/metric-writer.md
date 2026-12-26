# Criteria for P5

Problem: Incremental single-ruling `disposition` persists and validates against post-disposition `MasterProof` state instead of evaluating accumulated rulings over pre-disposition role state.

## Criteria

1. **Editorial-role outcome and chief rulings remain distinct across incremental steps**
   Applying an incremental copy-chief ruling never overwrites or discards what the editorial roles filed and left at the end of turns -- including every mover's `MoveMark` filing, role-proposed sides, role-decided paragraph text, and whether each place or move was decided by the roles or carried forward to the copy chief. On any intermediate state before stage close, an earlier chief ruling cannot be mistaken for a role decision and untaken role filings cannot be lost.

2. **Place rulings are revisable and order-independent before stage close**
   Across any sequence of incremental `disposition` calls before stage close, the admissibility and effect of ruling or revising a place depend solely on what the editorial roles left after turns (together with any active move placement touching that place) and the resulting active chief rulings, never on the order in which rulings were applied or whether an earlier call already ruled that place:
   - Any place the roles left carried forward can be re-ruled to any valid `taken_in` side (a proposing role or `original`) or `recast`, replacing an earlier incremental `taken_in` or `recast`.
   - Any place the roles decided remains restricted to `recast`, and the no-op recast refusal (`"nothing to recast -- the prose is the text the roles decided"`) compares against the text the roles decided rather than an earlier incremental `recast` (never accepting a `RecastRuling` that merely restores the roles' decided text).

3. **Two-step move-placement and end-wording rulings remain revisable**
   Ruling an undecided move's placement in an incremental `disposition` step transitions its ends out of `to-come` so subsequent calls can inspect and rule any carried-forward end words (`docs/the-turn.md:337-355`, `SKILL.md:562-569, 624-628`), while a subsequent `disposition` call before stage close can still revise that move's placement -- switching to another mover that filed the move or withdrawing the move via `original` -- with both ends' filings, carry-forward states, and agreed-move end constraints reflecting the active placement ruling rather than a superseded one.

4. **All active `f`-place chief edits require affirmative human approval through stage close**
   Every `disposition` fold checks `f`-place matter-approval requirements across the full set of active chief rulings on the proof, not only the ruling supplied in the current invocation. No subsequent `disposition` call -- whether `--human` is omitted or `human.toml` leaves an earlier `f`-place ruling unanswered or declined -- can commit, close the proof, or emit `EditCopy(role="copy-chief")` while any active chief ruling from the current or an earlier incremental call lacks affirmative human approval.

5. **Single authoritative evaluation of ruling admissibility**
   Whether a chief ruling is admissible at a place or on a move -- which states it may close, whether its named side or mover exists, and whether a `recast` changes the decided text -- is determined from one authoritative source of truth consistent with `docs/the-turn.md:141-160`, removing duplicated pre-fold vs. fold admissibility checks that can disagree across incremental calls and avoiding caller-side special-casing of individual ruling subtypes.

6. **Preserves 0.2.4's CLI-only Stage 5 workflow, rollback atomicity, and write-end handoff**
   Copy-chief rulings and revisions execute exclusively through `comment-review.py disposition` CLI flags and raw-text `@path` inputs without reintroducing raw JSON/TOML container inputs (`Process: #434`); refused rulings or pending human approvals roll the invocation back without mutating prior saved state; unclosed steps withhold `--out` and report remaining carried-forward places and undecided moves put to `copy-chief`; closing the stage emits a valid `EditCopy(role="copy-chief")` admitted by `stage close --chief` (`Process: #435`, `#438`); and `to-come` move-end protection, the prohibition on restoring pre-move base text at one end of an agreed move, and single-message duplicate-slot refusal all continue to hold.

## Notes

- Boundary with sibling problems citing shared raw findings: `W3` items 1-3 (`commands/human.py` / `flows/human.py`, including `C2` rejecting `--recast-prose ""` on empty `f`-place recasts) and `A9` items 1 and 3 (`flows/diff_mark.py` / `AgreeAnswer` and `tests/gates/test_tables_name_the_rows.py`'s regex blind spot for subclass checks such as `RecastRuling`) have distinct causes outside P5's `flows/bus.py` / `desk/evaluate` scope; Criterion 4 and Criterion 5 stay scoped to P5's sites (`flows/bus.py:427-571`, `desk/evaluate/{passes,move}.py`, `commands/disposition.py`).
