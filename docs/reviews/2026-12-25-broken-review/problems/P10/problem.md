# P10

- ID: P10
- Run record: [run-record.md](../../run-record.md)
- Statement: Checkout baseline enumeration and verification (`_verify_checkout_unchanged`, `_scoped_files`, `_load_original_baseline`) diverge from `gather`'s source-file admission and skip `stage open 4a` and `stage close`.
- Consequence: Any multi-stage directory-scoped review over a directory containing even one non-source file (`README.md`, `.toml`, `.json`, images) succeeds through Stage `4a` and fails unconditionally at `stage open --stage 4c` (and `proof --jacket`) with `<file>: added since the run started`; pre-built jacket fallbacks drop `freeform` baseline paths to `set()`; and `stage close` seals `jacket.json` and writes `proof_<stage>/` without checking `<repo>` against `original_binder.json` or enrolling out-of-scope move destinations via `_verify_unseen`.
- Primary locations: src/comment_review/flows/stage.py:244-247; src/comment_review/flows/stage.py:376-388; src/comment_review/flows/stage.py:411-424; src/comment_review/flows/stage.py:445-545; src/comment_review/flows/stage.py:819-904; src/comment_review/flows/gather.py:107-133
- Parts:
  - W1 (rank 1; category: behavioral, secondary: contract; introduced) | `SKILL.md:254-257` filters non-source suffixes only from default-scope `git diff --name-only` lists (not directory targets), and `tests/test_stage.py:337-390` populated `pkg/` exclusively with `.py` files, masking `_scoped_files`'s unfiltered `walk_files` (`flows/stage.py:376-388`) mismatch against `gather._walk`.
  - A2 (rank 2; category: architectural, secondary: behavioral, contract; introduced), sites src/comment_review/flows/stage.py:411-424; src/comment_review/flows/stage.py:469-486 | Collator and checker reads of `flows/stage.py:411-424` confirmed `_load_original_baseline`'s closed-copy fallback returns `set()` for `freeform`, skipping freeform drift verification at lines 469-486.
  - A4 (rank 4; category: architectural, secondary: behavioral; introduced), sites src/comment_review/flows/stage.py:244-247; src/comment_review/flows/stage.py:445-545; src/comment_review/flows/stage.py:819-904 | Collator and checker reads of `flows/stage.py:244-247, 819-904` confirmed `_close` runs neither `_verify_checkout_unchanged` nor `_verify_unseen` before drafting `proof_<name>/` and sealing `jacket.json`.
- Sound contrasts: W16
- Outcome: unchosen
