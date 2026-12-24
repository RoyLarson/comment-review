# One line ending per file

```
Status:   closed
Progress: 9 of 9 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-10-25 (decision-log Process #220, #221)
```

## Objective

A file's line ending is decided once, in `machine/`, when the file is read, and
every function that writes a line break is handed that ending through the flows
(`decision-log.md Process: #220`, `#221`).

Four rules decide it today, each in its own module:

- `results/compositor.line_endings`: CRLF if the file holds any CRLF.
- `results/prove_unchanged.dominant_ending`: the majority ending, compared against an
  untouched sibling file rather than the file's own pre-edit read.
- `reading/python/line_breaks._newline`: the file's first ending.
- the paragraph-local rewraps in `reading/comment.py`, `reading/lexer.py` and
  `reading/docstring.py`, which guess from the paragraph's own text.

The rule, as ruled:

- a file that uses one ending keeps it;
- a file holding a lone CR is refused at the gather, as unreadable;
- a file that mixes CRLF and LF takes the ending git checks that path out with, from its
  attributes, then `core.eol` and `core.autocrlf`; where git applies no conversion to the
  path, the file is refused;
- a file with no line break takes LF.

Measured 2026-10-25: no file in the corpora, the cargo registry or this tree
holds a lone CR or mixes endings, so both refusals are guards on inputs no
current corpus supplies.

## Tasks

- [x] T1 | machine/repo.py line_ending_of decides file line ending once; pytest tests/test_source_io.py passed | 699b4e1f8479e4d0ce6e862cbab201d448c718b1 | Answer
      each file's line ending from one function in machine/
        > 2026-10-25 Check: a test per case (one, lone CR, mixed, none) fails first
- [x] T2 | Gather, proof and prove_unchanged refuse a lone-CR file as decode/lone-cr; a draft with a lone CR is unprovable; suite 6335 passed | d506ea66c3357750b4bcf27375d4716a7d32abca | Refuse
      a file holding a lone CR at the gather
        > 2026-10-25 Check: a lone-CR fixture makes gather exit nonzero, naming it
        > 2026-10-31 Code review: `# x<CR>touch PWNED` proves with a c0 edit
        > 2026-10-31 Code review: `# x<CR>touch PWNED` proves with a c0 edit
- [x] T3 | Page.newline threads through readers, comment_form, and compositor; CRLF edits set back CRLF | 699b4e1f8479e4d0ce6e862cbab201d448c718b1 | Write
      every line break with the ending decided at the read
        > 2026-10-25 Check: a CRLF page sets back CRLF on drop, move, patch, docstring
- [x] T4 | prove_unchanged compares draft line ending against pre-edit read; sibling endings ignored | 699b4e1f8479e4d0ce6e862cbab201d448c718b1 | Check
      a written file's ending against its own pre-edit read
        > 2026-10-25 Check: CRLF file beside an LF sibling: kept proves, LF fails
- [-] T5 | SUPERSEDED by T6: reworded, the label read as a ruling owed | 74a033c2 | Remove
      every line-ending rule outside machine/
        > 2026-10-25 Check: no "\r\n"-vs-"\n" choice in src/ outside machine/
- [x] T6 | Deleted compositor.line_endings, line_breaks._newline, and paragraph-local guesses; 0 guesses outside machine/ | 699b4e1f8479e4d0ce6e862cbab201d448c718b1 | Delete
      each line-ending guess made outside machine/
        > 2026-10-25 Check: no "\r\n"-vs-"\n" choice in src/ outside machine/
        > 2026-11-22 Removing dominant_ending empties results/prove_unchanged.py too
- [-] T7 | Moot: #104 rules the sibling lookup goes, #276 restates it; work is lexical-code-identity T17 plus this T4 | b7427eb3 | Decide
      what `prove_unchanged` does with a file whose ending already differs from
      its siblings
        > 2026-11-08 Outside run: 22 false FAILs on all-LF files in a CRLF repo
- [x] T8 | compare writes raw UTF-8 diff preserving page line endings; git apply --check passes on CRLF | 699b4e1f8479e4d0ce6e862cbab201d448c718b1 | Write
      taken_in's diff with the page's own line endings at
      commands/taken_in.py:109
        > 2026-11-22 Check (M36): git apply --check takes a CRLF page's diff on Windows
- [x] T9 | differences.compose normalizes LINE_BREAK before tokenizing and sets target newline | 699b4e1f8479e4d0ce6e862cbab201d448c718b1 | Stop
      composition setting LF text into a CRLF page
        > 2026-11-23 A composed paragraph held a sentence twice, one LF, one CRLF
        > 2026-11-23 Seen: reading/comment.py, flows/proof_io.py, desk/marks/table.py
