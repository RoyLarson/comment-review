# P30

- ID: P30
- Run record: [run-record.md](../../run-record.md)
- Statement: `withdraw` / `withdrawn` vs `--clear` conflates local draft-entry deletion, non-retracting `Place` turn escalation, `Move` turn retraction, and copy-chief move rejection.
- Consequence: Reviewers switching between `mark` and `diff_mark` must remember that `mark --withdraw` deletes an unsubmitted JSON entry (spelled `diff_mark --clear` on turns) whereas `diff_mark --instruction withdraw` files a turn `WithdrawAnswer` with asymmetric semantics (keeping `prior_sides` alive and escalating `State.CONTESTED` to `copy-chief` when all `Place` proposers withdraw, while finalizing `Placement.WITHDRAWN` when all `Move` movers withdraw), and `Placement.WITHDRAWN` conflates mover withdrawal with chief rejection (`taken_in --side original`).
- Primary locations: src/comment_review/commands/mark.py:9-13; src/comment_review/commands/mark.py:121-125; src/comment_review/commands/diff_mark.py:78-85; src/comment_review/desk/proof/answer.py:215-220; src/comment_review/desk/evaluate/passes.py:416-423; src/comment_review/desk/evaluate/move.py:183-184; src/comment_review/desk/evaluate/move.py:227-228; src/plugin/skills/comment-review/SKILL.md:567
- Parts:
  - N9 (rank 9; category: terminology, secondary: domain-model; introduced) | `Move.serialize()` (`desk/proof/move.py:103-114`) serializes `move.disposition` alongside `move.placement`, allowing consumers that cross-check `disposition` to distinguish chief rejection from mover withdrawal while confirming `Placement.WITHDRAWN` itself conflates both paths.
- Sound contrasts: none
- Outcome: unchosen
