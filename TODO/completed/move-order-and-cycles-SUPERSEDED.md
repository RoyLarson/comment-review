# Nothing orders the settled moves, and nothing refuses a cycle

```
Status:   closed
Progress: 3 of 3 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-08-30 (measured 2026-08-30 while specifying SP-1's resolution step; Roy:
          the moves have to be resolved to some sorted order because a double move can
          cause problems, and we cannot allow circles so it has to resolve from a DAG)
Outcome-was: 2026-12-25 -- Filed as its own file in error; the three tasks are
             collator-defects T12, T13, T14 -- the per-module TODO for desk/collator.py,
             which already absorbs single-defect files
```

## Objective

Nothing orders the settled moves, and nothing refuses a cycle.

## Tasks

- [-] T1 | Held by collator-defects.md T12 (finished) | 7996568c | Implement the
      topological order over the resolved moves, where an edge B to A means B's
      origin is A's destination so B vacates the address before A fills it.
      Verify: two independent moves emit in an order that does not depend on
      which role's copy was read first, and a move whose origin another move
      fills is emitted first.
- [-] T2 | Held by collator-defects.md T13 (finished) | 7996568c | Implement the
      cycle refusal. Verify: a set of moves forming a cycle is carried forward
      as a re-read naming the cycle, driven with a Reconciled built directly,
      since no cycle reaches the resolution step through reconcile today.
- [-] T3 | Held by collator-defects.md T14 (finished) | 7996568c | Implement the
      test that a chained move does not settle FOR A STATED REASON. Verify:
      giving move a quotes_original key makes the chain settle under today's
      grouping, and the DAG rule refuses it anyway -- so the protection does not
      rest on _sentence_key returning id(mark).
