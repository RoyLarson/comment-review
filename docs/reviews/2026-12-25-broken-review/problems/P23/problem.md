# P23

- ID: P23
- Run record: [run-record.md](../../run-record.md)
- Statement: `tests/test_areas.py` leaves `machine` and upward area imports unguarded on non-command areas, hiding direct disk I/O in `desk/collator.py` and `results/compositor.py`.
- Consequence: Both the middle (`desk.collator` calling `machine.repo.read_raw`) and the write end (`results.compositor` calling `machine.repo.write_raw` alongside its `KNOWN` `binder.page.Page` coupling) perform direct filesystem I/O outside `flows/`, preventing pure in-memory use without a filesystem root, while any new `machine`, `flows`, `commands`, or `concordance` import added inside `binder`, `desk`, `docket`, `results`, `reading`, or `concordance` passes `tests/test_areas.py` silently.
- Primary locations: tests/test_areas.py:9-19; tests/test_areas.py:49-69; src/comment_review/desk/collator.py:59; src/comment_review/desk/collator.py:162; src/comment_review/desk/collator.py:233; src/comment_review/results/compositor.py:47-48; src/comment_review/results/compositor.py:359
- Parts:
  - A6 (rank 6; category: architectural; introduced) | `results/compositor.py:349-351` routed disk writes through `machine.repo.write_raw` instead of `Path.write_bytes` and `test_areas.py:66-68` tracked `results/compositor.py -> binder.page` in `KNOWN`, but `.claude/rules/design.md:44` explicitly designates `flows` as the only area permitted to import `machine`; collator and checker reads of `tests/test_areas.py:49-204` confirmed `FORBIDDEN` omits `"machine"`, `"flows"`, `"commands"`, and `"concordance"` from `binder`, `desk`, `docket`, and `results` and omits `machine`, `reading`, and `concordance` as `FORBIDDEN` keys.
- Sound contrasts: A17
- Outcome: unchosen
