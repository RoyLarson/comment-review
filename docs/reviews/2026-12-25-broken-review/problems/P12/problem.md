# P12

- ID: P12
- Run record: [run-record.md](../../run-record.md)
- Statement: Detached stage git worktrees (`root<stage>`) remain pinned across later stages' `_views_through_stage` calls and rely on manual LLM prompt commands for teardown.
- Consequence: Removing `root4c` after Stage `4c` closes causes `stage close --stage 6` to fail in `_views_through_stage` (`stage '4c''s root ... does not exist`), while any interrupted agent session, context abort, or skipped prompt cleanup branch leaks registered git worktrees in `<repo>/.git/worktrees/` pointing into external `<run-dir>` directories with no CLI teardown command.
- Primary locations: src/comment_review/flows/stage.py:34-35; src/comment_review/flows/stage.py:248-265; src/comment_review/flows/stage.py:669-671; src/comment_review/flows/stage.py:767-796; src/plugin/skills/comment-review/SKILL.md:429-433; src/plugin/skills/comment-review/references/write.md:41-42; src/plugin/skills/comment-review/references/write.md:84-86
- Parts:
  - W8 (rank 8; category: behavioral, secondary: architectural; introduced), sites src/comment_review/flows/stage.py:248-264; src/comment_review/flows/stage.py:785-791; src/plugin/skills/comment-review/SKILL.md:429-433; src/plugin/skills/comment-review/references/write.md:41-42; src/plugin/skills/comment-review/references/write.md:84-86 | Collator and checker reads of `flows/stage.py:785-791` confirmed `root<stage>` cannot be deleted inside that stage's `close_stage` today because `_views_through_stage` re-transcribes `prev_copy` against `prev_root` during later stages' `close_stage` calls.
  - A4 (rank 4; category: architectural, secondary: behavioral; introduced), sites src/comment_review/flows/stage.py:34-35; src/comment_review/flows/stage.py:248-265; src/comment_review/flows/stage.py:669-671; src/comment_review/flows/stage.py:767-796; src/plugin/skills/comment-review/SKILL.md:429-433; src/plugin/skills/comment-review/references/write.md:41-42; src/plugin/skills/comment-review/references/write.md:85-86 | Stage 4 reviewers and Stage 5 commands legitimately need `root<stage>` while `<stage>` is open, which explains keeping `root<stage>` past `open_stage`, not lacking a CLI teardown owner or keeping closed `root<prev>` worktrees alive solely for `_views_through_stage`.
- Sound contrasts: W14, A15, A16
- Outcome: unchosen
