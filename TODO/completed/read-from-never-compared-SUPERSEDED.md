# Nothing compares a returned edit_copy's read_from against the binder it was seeded from

```
Status:   closed
Progress: 2 of 2 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-08-30 (found 2026-08-30 while specifying SP-1; flows/marks.py:136-141
          names the gap itself and says the comparison belongs wherever the two meet --
          which is collate, once one exists)
Outcome-was: 2026-12-25 -- Filed as its own file in error; the check is a task on
             no-command-for-the-middle, which is the TODO for the command that performs
             it
```

## Objective

Nothing compares a returned edit_copy's read_from against the binder it was
seeded from.

## Tasks

- [-] T1 | Held by no-command-for-the-middle.md T6 (finished) | 7996568c | Implement
      the comparison where the binder and the returned copies first meet.
      Verify: a copy whose read_from names a different root or revise than the
      binder is reported by name, and one seeded from that binder passes.
- [-] T2 | Held by no-command-for-the-middle.md T6; flows/marks.py retired | 7996568c | Update
      the note at flows/marks.py:136-141 to name the function that makes the
      comparison. Verify: the comment no longer says only that it belongs
      wherever the two meet.
