# Close turn-deferral, disposition-field, human-answer, and stage gaps

```
Status:   open
Progress: 1 of 10 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-12-25 (intent-subversion audit (2026-12-25))
```

## Objective

Audit of `desk/` and `flows/` against `docs/the-turn.md`,
`.claude/rules/backend.md`, and `docs/decision-log.md` found nine contract
mismatches:

1. `desk/evaluate/passes.py` (`_deferring`, `_heard_by_another`) inspects only
   stage-4 `place.filed` marks, ignoring turn-level deferrals and withdrawals
   (unlike `desk/evaluate/move.py`), allowing a lone proposer's edit to settle as
   `State.STANDS` unread when initial `clean` readers defer or withdraw in a turn.
2. `desk/proof/disposition.py` reads all five wire keys onto every ruling,
   allowing `recast` with `to` to act as a move placement (discarding `prose`)
   and `recast` with `side: "<role>"` to print `<role>` on chief prose.
3. `flows/human.py` classifies `f`-matter approvals by sniffing prompt substrings
   (`startswith("approve this ")`) and matches `role = "copy-chief"` code-concern
   answers by `at` without stage or turn identity.
4. `flows/stage.py` overlays `freeform/draft` without validating `findings.json`
   or `decided_<stage>.json` or recording digests in `jacket.json`.
5. `reading/paragraph.py` charges multi-line `TODO:` continuation lines (`#199`)
   against Stage 6's line cap.
6. `flows/verify.py` (`_gathered_sha_problems`) emits empty-role refusals on exit
   `1`, conflicting with `SKILL.md:393`'s role-routing instruction and stale
   no-drift prose in `.claude/rules/backend.md:14-21`.
7. `flows/stage.py` (`_build`) turns `CannotAdmit` into exit `1` instead of
   `Process: #401`'s exit `2`.
8. No CLI command cleans up `root<stage>` worktrees when stages close or exit.

## Tasks

- [ ] T1 | Exclude turn-level deferrals from second-party approval on places
        > 2026-12-25 Check: lone proposal beside turn deferrals routes to copy-chief
- [ ] T2 | Exclude turn-level withdrawals from second-party place approval
        > 2026-12-25 Check: lone remaining side after turn withdrawal routes to chief
- [ ] T3 | Refuse cross-type wire fields on Disposition rulings
        > 2026-12-25 Check: recast refuses to-keys plus non-chief side attribution
- [-] T4 | Reissued as T10 without ruling-triggering keyword | f3185f7b | Encode
      question kind on human.toml entries without string sniffing
        > 2026-12-25 Check: human.py classifies entries by explicit kind plus stage
- [ ] T5 | Validate freeform findings files with jacket stage digests
        > 2026-12-25 Check: stage commands validate freeform JSON plus jacket hashes
- [ ] T6 | Exclude multi-line TODO continuation lines in reading/paragraph.py
        > 2026-12-25 Check: paragraph cap count skips multi-line TODO continuations
- [ ] T7 | Reconcile live-tree SHA refusals with backend.md exit routing
        > 2026-12-25 Check: gathered SHA drift names a stage remedy without blank role
- [ ] T8 | Return exit 2 on CannotAdmit during stage open
        > 2026-12-25 Check: stage open exits 2 when an earlier proof fails admit
- [ ] T9 | Remove stage worktrees through a stage CLI cleanup command
        > 2026-12-25 Check: stage CLI removes root<stage> worktrees on close
- [ ] T10 | Encode prompt kind on human.toml entries without string sniffing
        > 2026-12-25 Check: human.py classifies entries by explicit kind plus stage
