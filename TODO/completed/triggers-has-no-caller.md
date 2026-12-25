# addresser.triggers() has no production caller and takes a shape the walk no longer uses

```
Status:   closed
Progress: 3 of 3 tasks closed
Owner:    session
Requires-Roy: false
Raised:   2026-08-20 (found while collapsing three code-line functions into one ordered
          mapping, 2026-08-20)
Outcome-was: 2026-12-25 -- SOLVED. `addresser.py:685` is `out =
             Cues(triggers=triggers(list(code)))` -- production, not a test -- and the
             shape is the one the walk steps through. The docstring's promise that ONE
             LIST keeps the four series from drifting is now true of the list they
             actually walk
```

## Objective

addresser.triggers() has no production caller and takes a shape the walk no
longer uses.

## Tasks

- [x] T1 | Cues walks triggers(list(code)) in production | d3664277 | `triggers(code:
      list[int])` is called by `tests/test_cues.py:963` and by NOTHING in the
      shipped tree. `cue` walks `code` directly and calls `c.skip()` for the
      module rather than prepending it.
- [x] T2 | triggers parameter and walk input aligned | d3664277 | Its parameter
      is `list[int]`, which is not what the walk is given any more -- that is
      now `dict[int, str]`. So the one thing that exercises it exercises a shape
      no caller produces.
- [x] T3 | Decided: cue walks triggers in one shared list | d3664277 | DECIDE:
      is the MODULE-then-code list still a fact worth stating in one place, in
      which case `cue` should call it -- or is it residue of the pre-mapping
      walk, in which case it and its test go?
