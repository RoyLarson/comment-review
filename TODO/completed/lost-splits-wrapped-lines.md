# Lost splits wrapped comment lines instead of joined sentences

```
Status:   closed
Progress: 2 of 2 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-12-24 (deployability review 2026-12-24)
```

## Objective

`flows/lost.py` currently splits paragraphs at every raw fragment line break
(`_fragment_lines`) and splits freeform files with `source.text.splitlines()`,
leaving comment leaders (`//`, `#`, `/*`, `--`) and raw code lines in the
comparison text. Re-wrapping a multi-line comment shifts line boundaries and
embeds comment leaders between words on freeform files, producing false lost-
sentence rows at Stage 7a and emitting wrapped line fragments instead of whole
sentences when a paragraph is dropped (`decision-log.md Process: #420`).

Join wrapped prose lines within paragraph and section-heading boundaries on
reader-backed pages and strip comment leaders from freeform comment runs before
sentence splitting and survival matching.

## Tasks

- [x] T1 | Folded wrapped paragraph prose within structural boundaries in flows/lost.py | 2af667267cc5aed6f807d839bc09f9d4a00768e0 | Fold
      wrapped paragraph prose before sentence splitting in flows/lost.py
        > 2026-12-24 Check: re-wrapping a Python docstring reports 0 lost sentences
- [x] T2 | Stripped suffix-scoped freeform comment leaders before sentence matching | 2af667267cc5aed6f807d839bc09f9d4a00768e0 | Strip
      comment leaders from freeform runs before matching in flows/lost.py
        > 2026-12-24 Check: re-wrapping a freeform // comment reports 0 lost sentences
