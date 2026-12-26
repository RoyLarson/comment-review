# P7

- ID: P7
- Run record: [run-record.md](../../run-record.md)
- Statement: Topology `Stage.series`, `Stage.cap`, and `Stage.admits` constraints act only as initial slot-seeding or Stage 4 mark filters, leaving unseeded `mark` placements and Stage 5 turn answers unguarded.
- Consequence: Roles on restricted stages (such as Stage 6 compaction, limited to over-cap `b` and `c` places) can place marks via `mark` on undealt series (such as `a*` docstrings) or under-cap places without `fill` or `verify.admit` refusing them, and Stage 5 turn answers can introduce instructions (such as `correct`) forbidden by `stage.admits` that `synthesize_chief_copy` then stamps onto `<stage>_chief.json` with `admits=()`.
- Primary locations: src/comment_review/flows/fill.py:480-486; src/comment_review/flows/verify.py:502-512; src/comment_review/flows/verify.py:643-648; src/comment_review/flows/verify.py:707-747; src/comment_review/flows/bus.py:347-366; src/comment_review/flows/chief_copy.py:119-128; src/comment_review/flows/chief_copy.py:878
- Parts:
  - D5 (rank 5; category: contract, secondary: domain-model, terminology; introduced), sites src/comment_review/flows/fill.py:480-486; src/comment_review/flows/verify.py:502-512; src/comment_review/flows/verify.py:643-648; src/comment_review/flows/verify.py:707-747; src/comment_review/flows/bus.py:347-366; src/comment_review/flows/chief_copy.py:119-128; src/comment_review/flows/chief_copy.py:878 | Stage 4 legitimately needs `fill.py:483` (`place_on_the_page`) to file `add`/`move` into empty intervals and `f*`, which requires distinguishing empty places within allowed series when `cap == 0` from places excluded by `stage.series` or `stage.cap` (checker read of `flows/verify.py:643-648` and `docs/the-turn.md:541-546` confirmed `admit` checks `deals` only for missing required places, and checker read of `flows/bus.py:347-366` confirmed `_on_answers` never checks `stage.admits`).
- Sound contrasts: none
- Outcome: unchosen
