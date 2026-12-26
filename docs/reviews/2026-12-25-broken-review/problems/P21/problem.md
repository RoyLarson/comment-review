# P21

- ID: P21
- Run record: [run-record.md](../../run-record.md)
- Statement: `_unify_wraps` hardcodes `_WRAP_WIDTH = 88` in `_rep_key` divorced from Stage 1's target-repository style-sheet `width` / `observed comment wrap` and Stage 6's `cap`.
- Consequence: In 72- or 79-column repositories, `_rep_key` selects an 86-column style-sheet violation (fewer lines under `<= 88`) over a wrap-equivalent 79-column compliant proposal, forcing extra Stage 5 `disposition --ruling recast` turns (and human approvals on `f` places); in `> 88`-column repositories (e.g. 100 columns with `cap = 2`), `_rep_key` rejects valid 96-column 2-line wraps in favor of 3-line wraps that needlessly trigger Stage 6 compaction.
- Primary locations: src/comment_review/desk/evaluate/passes.py:519; src/comment_review/desk/evaluate/passes.py:785-790; src/plugin/skills/comment-review/SKILL.md:186-213; src/plugin/skills/comment-review/SKILL.md:593-599; src/plugin/skills/comment-review/references/compact.md:32-33
- Parts:
  - W9 (rank 9; category: behavioral, secondary: domain-model; introduced), sites src/comment_review/desk/evaluate/passes.py:519; src/comment_review/desk/evaluate/passes.py:785-790; src/plugin/skills/comment-review/SKILL.md:186-213; src/plugin/skills/comment-review/SKILL.md:593-599; src/plugin/skills/comment-review/references/compact.md:32-33 | Stage 5's style-sheet sweep (`SKILL.md:593-599`) repairs over-width winners manually when followed, at the cost of extra LLM `disposition` turns caused by `_rep_key` discarding an already-compliant side, and does not avoid unnecessary Stage 6 compaction in `> 88`-column repos.
  - I2 (rank 2; category: implementation, secondary: behavioral, contract; introduced), sites src/comment_review/desk/evaluate/passes.py:519; src/comment_review/desk/evaluate/passes.py:785-790 | `_rep_key` chooses only among already-proposed wraps and Stage 5 sweeps width, but picking an 85-column side over a wrap-equivalent 78-column side in a 79-column repo creates an avoidable Stage 5 recast.
  - N16 (unranked isolated in raw `names`, promoted to structural in collation) | `_WRAP_WIDTH = 88` (`desk/evaluate/passes.py:519`) is the hardcoded policy constant driving `W9` and `I2` across Stages 1, 5, and 6.
- Sound contrasts: none
- Outcome: unchosen
