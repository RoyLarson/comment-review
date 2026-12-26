# P22

- ID: P22
- Run record: [run-record.md](../../run-record.md)
- Statement: Wrap-equivalence unification (`_unify_wraps`) runs only on whole-paragraph-identical cross-role sides in `_from_sides`, leaving single-role `composed_side`, `--append` turn answers, and mixed wrap-plus-word edits un-unified before `compose`.
- Consequence: Two marks filed by one role (`composed_side`), two `--append` turn rewrites (`flows/answers.py:_one_answer`), or two roles where Role A edits sentence 1 and re-wraps untouched sentence 2 while Role B edits sentence 3 bypass `_unify_wraps` and hit line/token conflicts in `differences.compose` despite compatible word edits.
- Primary locations: src/comment_review/desk/evaluate/passes.py:79-115; src/comment_review/desk/evaluate/passes.py:793-807; src/comment_review/desk/evaluate/passes.py:870-882; src/comment_review/flows/answers.py:330-339
- Parts:
  - W9 (rank 9; category: behavioral, secondary: domain-model; introduced), sites src/comment_review/desk/evaluate/passes.py:114; src/comment_review/desk/evaluate/passes.py:793-807; src/comment_review/desk/evaluate/passes.py:870; src/comment_review/flows/answers.py:336 | Checker read of `passes.py:114, 793-807, 870` and `flows/answers.py:336` confirmed `_unify_wraps` is invoked only in `_from_sides`, not before `compose` in `composed_side` or `_one_answer`.
  - I2 (rank 2; category: implementation, secondary: behavioral, contract; introduced), sites src/comment_review/desk/evaluate/passes.py:79-115; src/comment_review/desk/evaluate/passes.py:793-807; src/comment_review/desk/evaluate/passes.py:870-882; src/comment_review/flows/answers.py:330-339 | Within a single role (`composed_side` and `--append`), multiple `patch`/`move` marks often edit distinct substrings, yet `_unify_wraps` also unifies only whole-paragraph-identical `_wrap_key` sides, failing to compose when one role re-wraps an untouched sentence while another edits an adjacent sentence.
- Sound contrasts: none
- Outcome: recommended
