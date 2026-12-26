# One reader builder from each language's definition

```
Status:   open
Progress: 7 of 16 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-10-27 (Roy, 2026-10-27, decision-log #244)
```

## Objective

**One reader builder puts a language's reader together from its definition**
(decision-log #244).

Definitions stay per language; the machinery is shared. Today three readers each
carry their own: the lexical reader (`reading/lexer.py`), `reading/python/` and
`reading/rust/`. Shared already: the matter rule (`reading/matter.py`),
`Paragraph`, the page, the addresser and the compositor. Written once or three
times instead of once for all:

- cut by place, one paragraph per `a`/`c`/`f` (#242, #243): lexer only
- annotations as one unit (#238): lexer only (lexer-and-language-findings T51)
- which run documents which declaration: lexer `document_declarations`, Python `owner_at`,
  Rust records
- the unchanged-code proof: `stripped.py`, `python/preservation.py`, `rust/preservation.py`

Done when a rule of that kind is stated in one module and every installed
language reads through it, and Python and Rust are definitions plus the parts
only they need.

## Tasks

- [-] T1 | SUPERSEDED by T13: lexer.py was deleted in e2b34a22; no shared cut by place exists | 22c3a0abcbc86509c74296319ce5b719a43338ca | Move
      the cut by place out of lexer.py into one step every reader passes
        > 2026-10-30 A3: take _partner with the cut; A6: lexer.py is 1763 lines
        > 2026-10-30 file_matter runs twice while docs are decided after the cut
- [ ] T2 | Write the design for the reader builder and its shared parts
- [-] T3 | Superseded by #259: its language or reader left the system | e2b34a22ad36b0919b9d01cfd05bb74e80e76db9 | Build
      the lexical reader through the builder
- [ ] T4 | Rebuild the Python reader as a definition plus its own parts
- [ ] T5 | Rebuild the Rust reader as a definition plus its own parts
- [-] T6 | SUPERSEDED by T14: stripped.py was deleted in e2b34a22; two proofs remain, not three | 22c3a0abcbc86509c74296319ce5b719a43338ca | Replace
      the three unchanged-code proofs with one
- [ ] T7 | Remove the reader's anchor text once the page places paragraphs
        > 2026-10-30 Page overwrites it at page.py:780; only use is the EOF flag :763
- [x] T8 | CodeLine.joins removed; T51 derives a unit from DocPlace.at | e0da1c3a2a39e797c69ae351e76d296d5156ad5f | Remove
      CodeLine.joins once a unit has one statement
        > 2026-10-30 Derive it from DocPlace.at; Rust units land then (T51)
- [-] T9 | Widened by #285 into T11 | 5ca5f8f1 | Mark an empty `b` inside a unit
      unassignable (#257)
- [-] T10 | Widened by #285 into T12 | 5ca5f8f1 | Resolve an unassignable `b` to
      its unit's assignable `b` (#257)
- [ ] T11 | Map every place on Cues to the address it is written at (#285)
        > 2026-11-07 Unit b -> unit's b; string b -> b above; string c -> closing c
        > 2026-11-07 Most map to themselves; built at read, held on Cues (#285)
        > 2026-11-07 Unit a: every line of the unit maps to the unit's a (#285)
- [ ] T12 | Resolve the lookup to the mapped address (#285)
        > 2026-11-07 Check: find at b2 inside a decorator unit answers the unit's b
        > 2026-11-07 Check: b and c inside a multi-line string answer per T11
        > 2026-11-07 Check: Rust a at pub struct S under #[derive] answers the unit's a
- [ ] T13 | Add one cut-by-place step that every reader passes
        > 2026-11-22 Check: both readers call it; held_twice is no longer the stopgap
- [ ] T14 | Merge reading/python/preservation.py with
      reading/rust/preservation.py into one proof
        > 2026-11-22 Check: one unchanged-code proof serves both readers
- [ ] T15 | Read a Rust `///` doc set under an attribute above a fn as the fn's
      `a` place, where rustc attaches it
        > 2026-11-22 Check: #[inline], /// d, fn g() gathers /// d at a1, not b1
- [x] T16 | Moved Python docstring scanning into reading/python/docstring.py; re-export only | d225816d | Move
      reading/docstring.py, a Python-only reader, into reading/python/
        > 2026-11-23 reading/ is language-neutral, comment-review 2026-11-23
        > 2026-12-25 2026-12-25 broken review P19 (#456): Python docstring scan
