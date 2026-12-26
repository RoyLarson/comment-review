# P16

- ID: P16
- Run record: [run-record.md](../../run-record.md)
- Statement: Turn-answer loading and `ROLE=PATH` shard-overlap merging are duplicated across four callers with diverging unasked-role and untouched-slot behavior because `flows/proof_io.py:load_answers` loads `human.toml` instead of turn `Answer`s.
- Consequence: `commands/turn.py`, `commands/human.py`, `commands/check.py`, and `flows/diff_mark.py` independently parse turn-answer envelopes (`load_value` + `returned_slots_of`), `turn.py` and `human.py` duplicate a 30-line `ROLE=PATH` shard-overlap loop that reports unasked roles differently and counts untouched (`"instruction": null`) slots as answered overlaps across shards, and any envelope or sharding change requires coordinated edits across up to four modules.
- Primary locations: src/comment_review/flows/proof_io.py:8; src/comment_review/flows/proof_io.py:166-177; src/comment_review/desk/proof/answer.py:402-442; src/comment_review/commands/turn.py:116-145; src/comment_review/commands/human.py:184-244; src/comment_review/commands/check.py:189-219; src/comment_review/flows/diff_mark.py:138-151
- Parts:
  - A8 (rank 8; category: architectural, secondary: implementation, behavioral; introduced), sites src/comment_review/commands/turn.py:116-145; src/comment_review/commands/human.py:192-224 | Checker read of `commands/turn.py:116-145` and `commands/human.py:192-224` confirmed both CLI modules duplicate `ROLE=PATH` parsing, `load_value`, `returned_slots_of`, and `slot_key` overlap tracking outside `flows/`.
  - I5 (rank 5; category: implementation, secondary: terminology; introduced), sites src/comment_review/flows/proof_io.py:8; src/comment_review/flows/proof_io.py:166-177; src/comment_review/desk/proof/answer.py:402-442; src/comment_review/flows/human.py:254-307; src/comment_review/commands/turn.py:116-145; src/comment_review/commands/human.py:184-244; src/comment_review/commands/check.py:189-219; src/comment_review/flows/diff_mark.py:138-151 | `commands/turn.py:23-25` deliberately derives sent slots from `MasterProof` instead of `--sent`, which explains why `turn` skips `load_batch`, not why `ROLE=PATH` parsing, `load_value`, `returned_slots_of`, and `slot_key` overlap checks (including counting untouched `instruction: None` entries) are duplicated across callers.
- Sound contrasts: none
- Outcome: unchosen
