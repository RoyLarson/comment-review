# P11

- ID: P11
- Run record: [run-record.md](../../run-record.md)
- Statement: Stage 7b local validation overlays run-start `<run-dir>/manuscript/` onto a live `git stash create` worktree, clobbering allowed mid-run out-of-scope edits.
- Consequence: Whenever an out-of-scope file that was dirty, CRLF-divergent, untracked, or deleted at run start is edited or restored during the run (as explicitly permitted by `Process: #443` / `5742c5c3`), Stage 7b Step 2's manual `manuscript/` and `manuscript-deleted.json` overlay overwrites or deletes it in `<run-dir>/build` with stale Stage-4a bytes while omitting new mid-run untracked files, validating compilation and doctests against a corrupted hybrid working tree.
- Primary locations: src/plugin/skills/comment-review/references/write.md:83-98; src/plugin/skills/comment-review/SKILL.md:281-291; src/plugin/skills/comment-review/SKILL.md:729-757; src/comment_review/flows/jacket.py:377-482
- Parts:
  - W7 (rank 7; category: behavioral, secondary: contract; introduced) | `git stash create` at Stage 7b does not protect dirty tracked files because `snapshot_manuscript` (`flows/jacket.py:377-482`) captured every file differing from `jacket.ref` at Stage 4a and Step 2 (`references/write.md:88-94`, verified by checker read) overlays `<run-dir>/manuscript/` after checking out the Stage 7b `git stash create` commit.
  - A2 (rank 2; category: architectural, secondary: behavioral, contract; introduced), sites src/plugin/skills/comment-review/SKILL.md:281-291; src/plugin/skills/comment-review/SKILL.md:729-757; src/plugin/skills/comment-review/references/write.md:83-98; src/comment_review/flows/jacket.py:377-482 | Re-implementing manuscript worktree reconstruction in prompt prose (`write.md:88-95` vs `SKILL.md:731-735` and `flows/stage.py:323, 1001-1005`) caused Step 2 to treat `<run-dir>/manuscript/` as containing only untracked files when `snapshot_manuscript` also snapshots all run-start dirty tracked files.
- Sound contrasts: W14
- Outcome: unchosen
