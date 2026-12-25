# Move embedded comment and prose lexing out of flows/lost.py

```
Status:   closed
Progress: 1 of 1 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-12-24 (simplify)
```

## Objective

`src/comment_review/flows/lost.py` (664 lines) embeds ~425 lines of hand-rolled
comment, delimiter, markdown, and paragraph-folding lexing (`lines 34-98` and
`235-660`), including regexes for Python string prefixes and C/Rust `/*` block
comments inside `_fragment_paragraphs` (`lines 317-393`).

That puts a second, unconfigured comment and prose grammar inside `flows/`
rather than `reading/`, where language definitions
(`references/languages/*.toml`) and the Python/Rust readers (`reading/python/`,
`reading/rust/`, `reading/comment.py`, `reading/paragraph.py`) own comment
structure. Move freeform comment/prose paragraph extraction and reader-backed
paragraph folding into `reading/` so `flows/lost.py` only matches removed
sentences against origin and move-destination prose.

## Tasks

- [x] T1 | Extracted freeform prose/comment lexing into reading/prose.py leaf | 430b07c3 | Extract
      freeform comment and prose paragraph lexing into reading/
        > 2026-12-24 Check: flows/lost.py matches sentences via reading/ with no regexes
