# Keep the task agent out of code and reviewer outputs

```
Status:   open
Progress: 0 of 8 tasks closed
Owner:    agents
Requires-Roy: false
Raised:   2026-12-25 (live run observation (2026-12-25))
```

## Objective

During a live run in an external repository, the task agent proactively
attempted to fix executable code and directly modified reviewer response files
instead of routing refusals back to the owning role or ruling solely through
copy-chief artifacts. Editing executable code triggers SHA and `prove_unchanged`
refusals, while modifying a role's edit copy, turn answers, or freeform outputs
corrupts attribution and confuses subsequent turns.

`src/plugin/skills/comment-review/SKILL.md` spreads the task agent's constraints
across 749 lines without an upfront summary of:

1. the fixed stage execution order from stage 1 through stage 8;
2. the exact places where the task agent provides input (`human.toml`,
   `dispositions.json`, freeform drafts and `decided_<stage>.json`, the stage
   7a presentation, and the stage 7b write of accepted drafts and style sheet);
3. what the task agent leaves untouched (executable code at every stage, the
   working tree and `<stage-root>` before stage 7b, and every dispatched
   agent's edit copy, turn answers file, and freeform outputs).

## Tasks

- [ ] T1 | State the fixed stage order in SKILL.md upfront
        > 2026-12-25 Check: SKILL.md states the stage sequence before stage procedures
- [ ] T2 | State where the task agent provides input in SKILL.md upfront
        > 2026-12-25 Check: SKILL.md lists the artifacts the task agent writes
- [ ] T3 | State in SKILL.md that executable code is left untouched
        > 2026-12-25 Check: SKILL.md forbids editing executable code at any stage
- [ ] T4 | State in SKILL.md that dispatched agent outputs are left untouched
        > 2026-12-25 Check: SKILL.md routes role-file repairs back to the owning role
- [ ] T5 | Update SKILL.md Stages 5-7a to use the copy-chief edit_copy CLI
        > 2026-12-25 Check: SKILL.md uses the chief copy CLI without dispositions.json
- [ ] T6 | Scope an unmodified branch with no upstream against default branch
        > 2026-12-25 Check: SKILL.md Stage 1 diffs default branch when upstream lacks
- [ ] T7 | Hand ORIGINAL ROOT with PROOF ROOT in dispatched reviewer packets
        > 2026-12-25 Check: SKILL.md passes ORIGINAL ROOT plus PROOF ROOT without MASTER
- [ ] T8 | Hand Stage 7a authors direct git diff --no-index commands
        > 2026-12-25 Check: SKILL.md drops grouped summary for git diff --no-index
