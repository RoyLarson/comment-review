# Close Rust imprimatur, literal-gap addressing, lost, and referrers gaps

```
Status:   open
Progress: 3 of 14 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-12-25 (intent-subversion audit (2026-12-25))
```

## Objective

Audit of `reading/`, `binder/`, and
`flows/{imprimatur,prove_unchanged,lost,referrers}.py` against
`docs/addressing.md`, `docs/parsing.md`, and `docs/decision-log.md` found twelve
gaps:

1. `RustRead.preserved` (`reading/rust/records.py:333-362`) ignores `documented`
   (`imprimatur.json`) and strips all `OUTER_DOC` / `INNER_DOC` regions, letting
   unapproved Rust `///` and `//!` additions or removals print `PROVEN`.
2. `reading/rust/preservation.py:37-38` checks only `len(after.unattached) >
   len(before.unattached)` rather than unattached span locations.
3. `imprimatur.json` stores bare `"f0"` and `a`-cues, letting a license-comment
   typo fix in `f0` authorize rewriting `#!` (`allow_interpreter_change = True`)
   and a docstring wording edit authorize deleting the docstring expression.
4. Whitespace-only lines inside multi-line Python and Rust string literals are
   omitted from `_code` and emitted as writable `b` `interval` addresses.
5. `_coalesce_split_comments` (`binder/page.py:660-732`) sets `b` paragraph
   `original_start..original_end` spans overlapping in-gap docstrings (`a`).
6. `flows/lost.py` uses bare `sentence in raw` substring checks, while
   `reading/prose.py:17` splits sentences on abbreviations (`e.g. `, `i.e. `).
7. `referrers` silently harvests zero symbols from Rust and freeform files (while
   reading and discarding their bytes), misses Python `from`-imports and type
   annotations in `_ID_CITATION`, and matches `a.py` inside `extra.py`.
8. `UNPROVABLE` branches in `prove_unchanged` / `proof_setter` are unreachable
   and `docs/addressing.md:203-204` / `reading/addresser.py:58-61` state retired
   `UNPROVABLE` triggers.

## Tasks

- [ ] T1 | Enforce imprimatur documented cues in RustRead.preserved
        > 2026-12-25 Check: unapproved Rust doc additions fail prove_unchanged
- [ ] T2 | Match unattached Rust doc comment spans beyond total count
        > 2026-12-25 Check: new unattached Rust doc fails despite fixing another
- [ ] T3 | Bind imprimatur f0 entries to approved interpreter-line edits
        > 2026-12-25 Check: license-only f0 edit still protects the shebang line
- [ ] T4 | Bind imprimatur a-cues to approved docstring presence changes
        > 2026-12-25 Check: wording-only a-place edit refuses docstring deletion
- [ ] T5 | Exclude blank lines inside multi-line string literals from b gaps
        > 2026-12-25 Check: addresses find emits no interval inside string literals
- [ ] T6 | Separate coalesced b line spans from in-gap docstring lines
        > 2026-12-25 Check: addresses resolve reports disjoint a versus b line ranges
- [ ] T7 | Match bounded sentences in flows/lost.py instead of substrings
        > 2026-12-25 Check: lost reports short dropped sentences despite substrings
- [ ] T8 | Handle common abbreviations in reading/prose.py sentence splits
        > 2026-12-25 Check: e.g. plus i.e. stay within one sentence in lost checks
- [ ] T9 | Report non-Python symbol-harvesting limits in referrers output
        > 2026-12-25 Check: referrers warns when target symbols are unharvested
- [ ] T10 | Match Python import statements in flows/referrers.py citations
        > 2026-12-25 Check: referrers finds from-imports plus type annotations
- [ ] T11 | Bound path token matches in flows/referrers.py fixed_buckets
        > 2026-12-25 Check: a.py no longer matches extra.py in referrers output
- [x] T12 | Retired unreachable UNPROVABLE branches across reading, flows, addressing.md | 17d364ed | Retire
      unreachable UNPROVABLE branches in prove_unchanged flows
        > 2026-12-25 Check: addressing.md plus prove_unchanged match reader outcomes
        > 2026-12-25 2026-12-25 broken review isolated N17 pair
- [x] T13 | Updated reading/addresser.py docstring for prove_unchanged outcomes | 70773901 | Update
      reading/addresser.py docstring for prove_unchanged
        > 2026-12-25 Check: addresser.py lists PROVEN, UNCHECKED, FAIL outcomes (N17)
- [x] T14 | Scoped reader-backed lost survival to paragraph cues and transitive moves | 17d364ed | Scope
      lost sentence survival to mark plus move destination cues
        > 2026-12-25 Check: lost reads mark plus move cues without git_ls_files (#452)
