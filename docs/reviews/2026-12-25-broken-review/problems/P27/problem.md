# P27

- ID: P27
- Run record: [run-record.md](../../run-record.md)
- Statement: `anchor` names both a verbatim line of code (`Paragraph.anchor`, `Mark.anchor`) and a backticked declaration symbol name (`AddMark` `claim.anchor` / `mark --anchor`), causing `reviewer-brief.md` to contradict itself and `synthesize_chief_copy` to emit `` `def` ``.
- Consequence: Reviewers reading `reviewer-brief.md:239` vs `reviewer-brief.md:280-281` receive contradictory instructions on whether `mark --anchor` takes a backticked declaration identifier (`` `compute_rates` ``) or a backticked line of code (`` `def compute_rates(plan):` ``), while `flows/chief_copy.py:_anchor_token` splits `place.anchor` on whitespace and stamps keyword tokens such as `` `def` ``, `` `class` ``, or `` `pub` `` into `claim.anchor` on `<stage>_chief.json`.
- Primary locations: src/comment_review/references/vocabulary.toml:20; src/comment_review/reading/paragraph.py:72-74; src/comment_review/desk/proof/mark.py:124-130; src/comment_review/desk/proof/mark.py:146; src/comment_review/desk/proof/mark.py:539-570; src/comment_review/commands/mark.py:26-27; src/comment_review/commands/mark.py:131-132; src/comment_review/flows/chief_copy.py:111-117; src/comment_review/flows/chief_copy.py:750-760; docs/the-mark.md:36; docs/the-mark.md:118-119; docs/the-mark.md:229; src/plugin/skills/comment-review/references/reviewer-brief.md:239; src/plugin/skills/comment-review/references/reviewer-brief.md:278-281
- Parts:
  - N7 (rank 7; category: contract, secondary: terminology; introduced) | Although `ANCHOR_NAME = re.compile(r"`[^`\s][^`]*`")` (`desk/proof/mark.py:127`) accepts multi-word backticked strings without a leading space, `vocabulary.toml:20` and `reading/paragraph.py:72-74` explicitly forbid calling a symbol name an `anchor`, contradicting `ANCHOR_EXAMPLE = "`compute_rates`"` and `reviewer-brief.md:239`, while checker read of `flows/chief_copy.py:111-117, 750-760` confirmed `_anchor_token` emits `cleaned.split()[0]` (e.g. `` `def` ``).
- Sound contrasts: none
- Outcome: unchosen
