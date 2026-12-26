# P28

- ID: P28
- Run record: [run-record.md](../../run-record.md)
- Statement: Action and response names (`instruction`, `answer`/`answers`, `ruling`/`disposition`) swap labels across mark, turn, copy-chief, and human wire/CLI/loader boundaries.
- Consequence: Turn `Answer` records serialize under `"instruction"` (defined in `vocabulary.toml:36` strictly as the 7 Stage 4 `Mark` instructions), copy-chief `Disposition` (`--ruling`) serializes under `"answer"` and emits invalid-discriminator diagnostics naming `` `answer` `` (`"`answer` must be one of recast, taken_in"`) while `SKILL.md:574-576` labels `taken_in` and `recast` as `"two answers"`, and `flows/proof_io.py:load_answers`, `flows/human.py:read_answers`, and `desk/proof/answer.py:read_answers` collide on `answers` across incompatible TOML and JSON schemas.
- Primary locations: src/comment_review/references/vocabulary.toml:36-37; src/comment_review/desk/proof/answer.py:75; src/comment_review/desk/proof/answer.py:105; src/comment_review/desk/proof/answer.py:402; src/comment_review/desk/proof/disposition.py:55-56; src/comment_review/desk/proof/disposition.py:86; src/comment_review/desk/proof/disposition.py:227-235; src/comment_review/flows/human.py:254; src/comment_review/flows/proof_io.py:166-176; src/plugin/skills/comment-review/SKILL.md:574-576
- Parts:
  - D11 (unranked isolated in raw `domain`, promoted to structural in collation) | Checker read of `src/comment_review/desk/proof/disposition.py:227-235` confirmed `read_disposition` naming `` `answer` `` instead of `--ruling` is a direct consequence of `Disposition` using `"answer"` as its wire discriminator (`N3`).
  - N3 (rank 3; category: contract, secondary: terminology; introduced) | Per-command `argparse` `choices` (`mark.py:118`, `diff_mark.py:84`, `disposition.py:74`) and `read_disposition` prevent runtime cross-admission of enum values, while leaving wire schemas, `SKILL.md:574-576` prose, error messages, and `load_answers`/`read_answers` callers cross-wired.
- Sound contrasts: none
- Outcome: unchosen
