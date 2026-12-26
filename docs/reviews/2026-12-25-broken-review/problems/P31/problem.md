# P31

- ID: P31
- Run record: [run-record.md](../../run-record.md)
- Statement: `is_open(move)` and `"open move"` / `"not an open move"` denote composite `UNDECIDED` (`Placement.OPEN | Placement.CONTESTED`) while `Placement.OPEN` denotes only uncontested pending moves.
- Consequence: Every reader of `is_open(move)` across `fold.py` and `flows/bus.py` must translate `is_open` to `move.placement in UNDECIDED` (`OPEN | CONTESTED`), and CLI diagnostics (`"not an open move"`, `"zero open moves"`) misstate the precondition when `CONTESTED` moves are equally accepted and contrasted against `"open"` on `PlacementCarried` stdout and exit codes (`3` vs `4`).
- Primary locations: src/comment_review/desk/proof/move.py:33-48; src/comment_review/desk/proof/move.py:164-171; src/comment_review/desk/work/fold.py:105; src/comment_review/flows/bus.py:296-301; src/comment_review/flows/bus.py:396-397; src/comment_review/flows/bus.py:465-466; src/comment_review/flows/chief_copy.py:4; docs/the-turn.md:362; docs/the-turn.md:481-482; docs/the-turn.md:498
- Parts:
  - N10 (rank 10; category: terminology, secondary: domain-model; introduced) | All 7 call sites of `is_open(move)` across `src/comment_review/` genuinely want `move.placement in UNDECIDED`, confirming runtime control flow is consistent and the predicate/diagnostic naming `is_open` / `"open move"` misrepresents `UNDECIDED`.
- Sound contrasts: none
- Outcome: unchosen
