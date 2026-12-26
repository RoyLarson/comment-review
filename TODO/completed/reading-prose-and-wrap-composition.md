# Unify comment delimiter scanning, prose wrap folding, and wrap-aware merging

```
Status:   closed
Progress: 6 of 6 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-12-25 (2026-12-25 broken review
          (docs/reviews/2026-12-25-broken-review/report.md))
```

## Objective

The 2026-12-25 broken review
([report.md](../docs/reviews/2026-12-25-broken-review/report.md), `P19`, `P20`,
`P21`, `P22`; `C1`) found four coupled defects across comment delimiter parsing,
prose wrap folding, wrap-equivalence merging, and `diff3` rendering:

1. `reading/comment.py` and `desk/evaluate/passes.py` branch directly on
   `"rust-lexical"` and `reading.<lang>` internals while `passes.py` near-copies
   delimiter stripping (failing to strip `*/` on single-line delimited comments,
   `C1`) and structural section folding (`reading/prose.py`).
2. `_unify_wraps` runs only on whole-paragraph-identical cross-role sides in
   `_from_sides` at hardcoded `_WRAP_WIDTH = 88`, leaving single-role
   `composed_side`, `--append` turn answers, mixed word-plus-wrap edits, and
   non-88-column repositories un-unified before `differences.compose`.
3. `differences.diff3` omits line-break and final-newline handling on
   unterminated `Paragraph.raw_text` inputs, gluing conflict markers onto prose
   lines.

Bind `ReaderBinding.scan_paragraph` in `reading/`, share lazy two-level
`fold_sections` across `wrap_key` and `lost`, build `(semantic, raw)`
`CommentProjection` with `differences.unify_wraps` and `compose_comment` wired
across all merge sites using run-scoped `wrap_width`, and handle unterminated
and mixed-EOL inputs in `differences.diff3` (`Process: #456`).

## Tasks

- [x] T1 | ParagraphScanner bound on ReaderBinding for Python plus Rust; 653 focused pass | d225816d | Bind
      ReaderBinding.scan_paragraph in reading/source.py
        > 2026-12-25 Check: comment.py plus passes.py drop rust-lexical branches (P19)
- [x] T2 | One-pass fold_sections backs fragment_paragraphs, wrap_key, lost; passes.py deduplicated | d225816d | Consolidate
      structural wrap folding in reading/prose.py
        > 2026-12-25 Check: wrap_key plus lost share fold_sections plus quotes (P19)
- [x] T3 | differences.diff3 normalizes line breaks plus terminates final lines; _terminated deleted | cc108fb4 | Handle
      mixed line breaks plus final lines in differences.diff3
        > 2026-12-25 Check: unterminated raw_text separates diff3 markers (P20)
- [x] T4 | CommentProjection, rep_key, unify_wraps, compose_comment implemented; 552 focused pass | cc108fb4 | Build
      CommentProjection for wrap-aware 3-way comment merging
        > 2026-12-25 Check: mixed word edit plus soft-wrap shift composes (P22, C1)
- [x] T5 | Validated wrap_width threaded across Jacket, stage CLI, EditCopy, MasterProof, Slot | cc108fb4 | Thread
      run wrap_width across stage open, proofs, turn batches
        > 2026-12-25 Check: stage open --wrap-width 79 picks 79-col wrap donor (P21)
- [x] T6 | All merge sites wired to unify_wraps plus compose_comment; legacy helpers deleted | cc108fb4 | Wire
      unify_wraps plus compose_comment across all merge sites
        > 2026-12-25 Check: composed_side, _from_sides, _one_answer share merge (P22)
