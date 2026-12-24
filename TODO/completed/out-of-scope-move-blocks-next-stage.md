# A move into an out-of-scope file blocks the next stage from opening

```
Status:   closed
Progress: 2 of 2 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-12-12 (broken (comment-review run, 2026-12-12))
```

## Objective

A later stage refuses to open when an earlier stage moved prose into a file
outside the run's scope.

Observed 2026-12-12. Stage 4a took in a `move` whose destination was a page in a
file the run's scope did not name (`a/builders/week.py@c250 ->
a/goals/strength.py@c114`). `stage close --stage 4a` accepted the closed proof.
`stage open --stage 4c` then refused with `stage '4c': block-context: no
dispatch covers -- ['a/goals/strength.py']` (raised by `flows.fan_out.partition`
as `UncoveredPage`): the 4c gather of the stage root sees the new page, but the
jacket's 4c dispatches were dealt from the original binder and name no path that
matches it. `topology --build --run` then refuses to re-deal because "stage 4a
has opened, so its topology is fixed", so the run cannot continue through the
commands. The only way on was hand-editing `jacket.json` to add the path to one
4c dispatch per role.

A cross-file move is legal (`docs/the-mark.md`; collator-defects.md T3), and a
move's destination is not required to be in scope. Rejecting the next stage for
it is Broken: the tool refuses a state its own rules produce.

Expected: a page a decided move brought into a later stage's tree is dealt to
that stage (for example, to the dispatch holding the move's origin page, or by
re-dealing the unopened stages' rows), without any refusal and without hand
edits.

## Tasks

- [x] T1 | write_dealt/dealt/partition deal decided unscoped move arrivals onto lightest shards | cfaa70a80fee6854eb21293006e885bac4df5fd3 | Deal
      a page a decided move brings into scope to the later stages' dispatches
- [x] T2 | pytest tests/test_stage.py -k unscoped_move passed (47 passed across narrow suite) | cfaa70a80fee6854eb21293006e885bac4df5fd3 | Test
      a cross-file move to an unscoped file through stage open of 4c
