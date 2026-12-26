# Separate copy-chief subagent and align skill prompts with 0.2.4 CLI

```
Status:   closed
Progress: 18 of 18 tasks closed
Owner:    agents
Requires-Roy: false
Raised:   2026-12-25 (2026-12-25 broken review
          (docs/reviews/2026-12-25-broken-review/report.md))
```

## Objective

Sequenced `agents`-lane updates for `0.2.4` from the 2026-12-25 broken review
([report.md](../docs/reviews/2026-12-25-broken-review/report.md), `P7`, `P8`,
`P9`, `P11`, `P12`, `P13`, `P14`, `P21`, `P27`, `P28`, `P29`, `P30`; isolated
`W10`, `A13`/`N14`), to land and be verified after the `0.2.4` `backend` and
`systems` repairs prove effectiveness unchanged (`AGENTS.md`, two-lane
attribution):

1. Separate `copy-chief` into its own dispatched subagent
   (`src/plugin/agents/comment-review-copy-chief.md`) and keep `SKILL.md`
   `task-agent` strictly to routing paperwork (`Vocabulary: #41`).
2. Align stage packets and invocations with `MANUSCRIPT ROOT`, `SCRATCH DIR` vs
   `<FREEFORM DIR>/files/`, `<bundle>/pages` and `<bundle>/views`, `--turns`,
   `stage open --wrap-width`, and `6=compact` without `add` (`Vocabulary: #40,
   #41`; `Process: #446, #456`).
3. Update Stage 5, 6, 7a, 7b, and 8 instructions for `HumanLedger` prompts,
   `move`-only `f` rescue, full-scope style-sheet sweeps, pre-close
   `proof_<stage>` inspection, unlocked stage reopen on pre-7a Proofreader
   defects, git stash worktree setup without `manuscript/` clobbering (`P11`), CLI
   freeform and worktree cleanup commands, natural-language `--only` lookup,
   Stage 1 history-home offers, and isolated wording fixes in
   `comment-review-module-context.md` and `references/reviewer-brief.md`
   (`Process: #447-#455`).

## Tasks

- [x] T1 | Created dedicated src/plugin/agents/comment-review-copy-chief.md owning Stage 5/6 disposition rulings, pre-close sweeps, and freeform adjudication | da3f4dcb | Create
      dedicated comment-review-copy-chief subagent file
        > 2026-12-25 Check: agents/comment-review-copy-chief.md passes gates (#41)
- [x] T2 | Scoped SKILL.md strictly to managing-editor routing paperwork and enforced TASK_AGENT_FORBIDDEN across TASK_AGENT_FILES | da3f4dcb | Scope
      SKILL.md task-agent role strictly to routing paperwork
        > 2026-12-25 Check: SKILL.md dispatches copy-chief for Stage 5 rulings (#41)
- [x] T3 | Renamed ORIGINAL ROOT to MANUSCRIPT ROOT across plugin and banned in gate | 7927850e | Rename
      ORIGINAL ROOT packet key to MANUSCRIPT ROOT in plugin
        > 2026-12-25 Check: git grep ORIGINAL ROOT -- src/plugin/ returns none (P29)
- [x] T4 | Separated SCRATCH DIR from FREEFORM DIR/files and repointed bundle pages/views | 7927850e | Separate
      SCRATCH DIR from FREEFORM DIR/files in stage packets
        > 2026-12-25 Check: packets hand <bundle>/pages plus SCRATCH DIR (P13, P14)
- [x] T5 | Added --turns invocation flag and turn cap rules in SKILL.md | 7927850e | Add
      --turns invocation flag to SKILL.md turn cap rules
        > 2026-12-25 Check: SKILL.md defaults to 1-2 turns unless --turns set (#446)
- [x] T6 | Forwarded Stage 1 effective comment wrap width to stage open --wrap-width | 7927850e | Pass
      Stage 1 comment wrap width to stage open --wrap-width
        > 2026-12-25 Check: SKILL.md forwards measured wrap width to stage open (P21)
- [x] T7 | Updated Stage 5 prose for HumanLedger, ownership-context f-moves, style sweep | 554a0dc9 | Update
      Stage 5 prose for HumanLedger, f-moves, style sweep
        > 2026-12-25 Check: SKILL.md matches 3-table human.toml plus full sweep (P4)
- [-] T8 | Reissued as T18 without ruling-triggering keyword | 19c952ee | Update
      Stage 5 ruling plus withdrawal terminology in SKILL.md
        > 2026-12-25 Check: SKILL.md distinguishes --ruling, --clear, withdraw (P28)
- [x] T9 | Set Stage 6 topology to 6=compact without add instruction | 554a0dc9 | Set
      Stage 6 topology to 6=compact without add instruction
        > 2026-12-25 Check: SKILL.md builds 6=compact plus copy-chief review (P7, P8)
- [x] T10 | Unified command and root placeholders in references/compact.md | 554a0dc9 | Unify
      command plus root placeholders in references/compact.md
        > 2026-12-25 Check: compact.md drops <script> plus <proof pages root> (A13)
- [x] T11 | Routed pre-7a Proofreader set-page and freeform repairs via stage reopen | 6c679595 | Route
      pre-7a Proofreader code-page repairs via stage reopen
        > 2026-12-25 Check: SKILL.md amends stage via copy-chief plus replay (#447)
- [x] T12 | Removed manuscript/ overlay from Stage 7b build and 7a freeform-build | 6c679595 | Remove
      manuscript overlay from Stage 7b stash worktree step
        > 2026-12-25 Check: write.md Step 2 keeps mid-run out-of-scope edits (P11)
- [x] T13 | Wired freeform sweep/mark/decide and stage cleanup; emptied DEV_ONLY | 6c679595 | Wire
      Stage 7a plus 7b to CLI freeform plus worktree commands
        > 2026-12-25 Check: freeform.md plus write.md use CLI writers/cleanup (P9, P12)
- [x] T14 | Resolved plain-language --only selections via chief JSON sheets[].places | 6c679595 | Resolve
      natural-language Stage 7a exclusions via chief JSON
        > 2026-12-25 Check: SKILL.md maps author hunk exclusions via chief JSON (#454)
- [x] T15 | Surfaced Stage 1 history-home append option in Stage 7a and 7b | 6c679595 | Surface
      Stage 1 history-home append option in Stage 7a
        > 2026-12-25 Check: Stage 7a offers appending dropped history to home (#452)
- [x] T16 | Rewrote add-with-destination wording in comment-review-module-context.md | 540d5a0c | Rewrite
      add-with-destination wording in module-context.md
        > 2026-12-25 Check: comment-review-module-context.md:101 drops add --to (W10)
- [x] T17 | Aligned --anchor, path@cue and exact-line --cite, and --change in reviewer-brief | 540d5a0c | Update
      mark --anchor symbol guidance in reviewer-brief.md
        > 2026-12-25 Check: reviewer-brief.md states --anchor takes symbol name (P27)
- [x] T18 | Distinguished mark --withdraw, diff_mark --clear/withdraw, and disposition | 554a0dc9 | Update
      Stage 5 disposition plus withdrawal terms in SKILL.md
        > 2026-12-25 Check: SKILL.md distinguishes disposition, --clear, withdraw (P28)
