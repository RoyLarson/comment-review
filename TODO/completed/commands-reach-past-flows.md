# Commands import only flows and the leaves

```
Status:   closed
Progress: 2 of 2 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-11-10 (review of the collate command move, 2026-11-10)
```

## Objective

Commands import only flows and the leaves.

## Tasks

- [x] T1 | Routed all non-flow/non-leaf imports out of commands/ through flows/ | 8b858be5 | Route
      the desk, binder, results, docket and concordance imports in commands/
      through flows
- [x] T2 | Enforced commands area boundary in tests/test_areas.py with witness test | 8b858be5 | Extend
      tests/test_areas.py to refuse a commands import outside flows and the
      leaves
        > 2026-11-23 comment-review 2026-11-23: gate misses commands/mark.py machine
