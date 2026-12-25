# The lexer emits a page kind, and its own docstring says it does not

```
Status:   closed
Progress: 5 of 5 tasks closed
Owner:    session
Requires-Roy: false
Raised:   2026-08-20 (the ownership-context sweep, 2026-08-20)
Done:     2026-08-20 — the lexer reports `declarations(text, lang)` -- (line, insert)
          per documentable declaration, module first -- and the page emits every `a`
          place in `empty_places` alongside the `b` and `c` ones. ! It also closed task
          4 of census-degrades-silently: the old generator skipped a node with an EMPTY
          BODY, so an empty `__init__.py` had no `a0`. It now carries three places --
          a0, b0 and b1 -- where it had none.
Outcome-was: 2026-12-25 -- SOLVED, and the last task CHECKED rather than assumed:
             `OCCUPIES_NOTHING` no longer appears in `lexer.py` at all, and `code_lines`
             appears only in four comment prose references, never as an import. The
             docstring's one-sibling claim holds
```

## Objective

The lexer emits a page kind, and its own docstring says it does not.

## Tasks

- [x] T1 | FINISHED | unknown | !! `lexer.py` emits `kind="undocumented"` at
      line 990 -- a PAGE kind -- twenty-two lines after its own docstring says
      'a reader emits comment, docstring, trailing-comment and unparsed;
      interval, margin and undocumented are the page's, because only a page
      knows where prose is MISSING'.
- [x] T2 | FINISHED | unknown | ! It is BOTH findings at once:
      `ownership-context` (`_undocumented` belongs to the page, which emits
      every other empty place in `empty_places`) and `block-context` (the
      docstring's claim is false of the code beneath it).
- [x] T3 | FINISHED | unknown | The fix is the cut already identified when
      `empty_places` was written: the LEXER reports which lines declare
      something documentable AND where its docstring would go, and the PAGE
      emits the `a` places from that. Today `documentable` is a `set[int]` of
      code-line indices, which cannot carry the insert line -- and a wrapped
      signature means `def_line + 1` is wrong.
- [x] T4 | FINISHED | unknown | ! Verify with the one-line `def f(): pass` case
      from `census-degrades- silently`: `body[0].lineno` is the `def` line, so
      the insert point is OUTSIDE the declaration. Both are the same missing
      fact.
- [x] T5 | Checked: OCCUPIES_NOTHING absent and code_lines never imported in lexer | d3664277 | !
      `lexer.py` also names `code_lines` and `OCCUPIES_NOTHING`, both defined in
      `page.py`, while its docstring says it imports no sibling. Those are
      cross- references and may be fine; check them once the kind is moved.
