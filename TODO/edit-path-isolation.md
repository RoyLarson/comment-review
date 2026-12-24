# Isolate the edit path from comment reading

```
Status:   open
Progress: 6 of 7 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-10-25 (decision-log.md Process: #227)
```

## Objective

`comment_form` (reading/lexer.py) and the `Comment` / `Fragment` types
(reading/comment.py) do two jobs. Reading: split a paragraph's raw text into
prose and markup, which is what `Paragraph.text` and a role's claim matching
read (decision-log.md Process: #227). Setting: `Fragment.wrap` re-wraps new
prose into the original markers and width, which is compositor work the desk
reaches into `reading` for (desk/marks/rules.py, desk/marks/table.py).

The edit path is isolated when the reading half lives with reading and the
setting half lives with whoever sets a page, and the desk asks each for only the
half it needs. `comment_form` also sits in lexer.py while it dispatches on
language through every reader's comment scanner.

## Tasks

- [-] T1 | SUPERSEDED by T3: Fragment.wrap was deleted in 862cb59d; Fragment.cut/_set_run now re-set lines | 22c3a0abcbc86509c74296319ce5b719a43338ca | Move
      Fragment.wrap and its layout fields out of reading
        > 2026-10-25 Check: desk imports no setting code from comment_review.reading
- [x] T2 | comment_form lives in reading/comment.py | e2b34a22ad36b0919b9d01cfd05bb74e80e76db9 | Move
      comment_form out of lexer.py into its own reading module
        > 2026-10-25 Check: no def comment_form in reading/lexer.py
- [ ] T3 | Move Fragment.cut's line re-setting out of reading/comment.py
        > 2026-11-22 Check: desk imports no setting code from comment_review.reading
- [x] T4 | Comment._reread_matches refuses marker fusion such as Rust //x /y -> ///y; pytest tests/test_comment.py passed | 7c077255707577e032d155a5a3dfe8511c301abd | Re-read
      the text Fragment cut/_set_run set at reading/comment.py:211, refusing
      prose fused to a marker
        > 2026-11-22 Check (M14): Rust '//x /y' drop 'x' is refused, not '///y'
- [x] T5 | Fragment.cut pops stranded blank separator lines above an emptied closing run; 2-paragraph docstring drops set | 7c077255707577e032d155a5a3dfe8511c301abd | Fix
      reading/comment.py:129 Fragment.cut refusing a drop of a docstring's last
      paragraph after a blank line
        > 2026-11-22 Check (M77): drop 'Drop me.' from a 2-paragraph docstring is set
- [x] T6 | Fragment._set_run preserves original intra-line space characters including NBSP and tabs | 7c077255707577e032d155a5a3dfe8511c301abd | Make
      reading/comment.py:336 _set_run rebuild a touched line with its original
      space characters
        > 2026-11-22 Check (M79): a derived drop keeps a no-break space
- [x] T7 | _comment_fragment splits lines only on constants.LINE_BREAK, preserving form feeds without stray markers | 7c077255707577e032d155a5a3dfe8511c301abd | Split
      comment lines on line breaks only, not str.splitlines(), in
      reading/comment.py:475 _comment_fragment
        > 2026-11-22 Check (M80): drop 'note here' after a form feed writes no '#' alone
