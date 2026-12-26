# Fix ideas for P19

- C1 | In `src/comment_review/desk/evaluate/passes.py:_delimited_body`, slice `body[-1][:closing]` (and compute `last`) before slicing `body[0][len(indent + op):]`.
- W9 | Fix `C1`'s single-line `*/` slice order in `_delimited_body` (or delegate delimiter stripping to `reading.comment`).
- A5 | Extend `reading.comment` (`Fragment` / `comment_form`) to expose each fragment's parsed delimiter key and marker-stripped body lines directly (and move optional `comment_scanner` dispatch onto `ReaderBinding` in `reading/readers.py`), deleting `_scanned_delimiter`, `_literal_delimiter`, `_delimited_body` (`C1`), `_line_comment_body`, and the `"rust-lexical"` import/branch from `desk/evaluate/passes.py`.
- I3 | Extract language-scanner lookup out of `reading/comment.py` and `desk/evaluate/passes.py` onto `ReaderBinding` (`reading/readers.py`), reuse `Comment` / `Fragment` delimiter stripping from `reading/comment.py` instead of re-stripping raw text in `passes.py` (eliminating `C1` at its root), and unify structural prose-run / fence / doctest / list folding in `reading/prose.py` so `_wrap_key` and `lost` share one paragraph-folding implementation.
