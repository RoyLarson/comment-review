# P18

- ID: P18
- Run record: [run-record.md](../../run-record.md)
- Statement: CLI commands route exit-`1` (`BROKEN`) and exit-`2` (`UNREADABLE`) diagnostics inconsistently across `stdout` and `stderr` and disagree on whether `EditCopy.deserialize` failures exit `1` or `2`.
- Consequence: `proof --copy` returns exit `2` (`UNREADABLE`, triggering Stage 4 `regather`/abort recovery) instead of exit `1` (`BROKEN`, role repairs malformed copy) on `parse_copy` (`EditCopy.deserialize`) failures (contradicting `check.py`, `collate.py`, and `human.py`), while callers capturing `stdout` or `stderr` receive exit-`1` and exit-`2` diagnostics on unpredictable streams across `proof`, `lost`, `gather`, `stage`, and `addresses`.
- Primary locations: src/comment_review/commands/report.py:131-136; src/comment_review/commands/proof.py:94-150; src/comment_review/commands/lost.py:45-61; src/comment_review/commands/gather.py:57-102; src/comment_review/commands/stage.py:72-77; src/comment_review/commands/addresses.py:57-71
- Parts:
  - I7 (rank 7; category: implementation, secondary: contract; introduced), sites src/comment_review/commands/report.py:131-136; src/comment_review/commands/proof.py:94-103; src/comment_review/commands/proof.py:121-150; src/comment_review/commands/lost.py:45-56; src/comment_review/commands/lost.py:59-61; src/comment_review/commands/gather.py:57-63; src/comment_review/commands/gather.py:99-102; src/comment_review/commands/stage.py:72-77; src/comment_review/commands/addresses.py:57-60; src/comment_review/commands/addresses.py:69-71 | While `commands/report.py:1-12` scopes exit codes `3..6` to fold commands and `0..2` to non-fold commands, checker read of `proof.py:95-149`, `lost.py:47-61`, `gather.py:58-102`, `stage.py:74-77`, and `addresses.py:58-71` confirmed exit-`2` errors route partly to `stdout` and partly to `stderr` within the same module and `parse_copy` exits `2` in `proof.py:146-149` vs `1` in `check.py`/`collate.py`/`human.py`.
- Sound contrasts: none
- Outcome: unchosen
