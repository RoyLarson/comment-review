# The commands keep entry points of their own beside __main__

```
Status:   closed
Progress: 3 of 3 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-11-08 (comment-review run over src/ since beta.7, 2026-11-08, 8198f716)
```

## Objective

The commands keep entry points of their own beside __main__.

## Tasks

- [x] T1 | Deleted secondary __main__ guards in 5 commands; verified | 6fe8e55db2f2347a3f54e67633da17e8a62a087f | Delete
      the `if __name__ == "__main__"` blocks in check, collate, disposition,
      mark and turn
- [x] T2 | Removed duplicate utf8_console call in topology.py; verified | 6fe8e55db2f2347a3f54e67633da17e8a62a087f | Delete
      `commands/topology.py`'s own `utf8_console()` call
        > 2026-11-23 comment-review 2026-11-23: repeats __main__.main's call
- [x] T3 | Refused Python < 3.11 at entry in src/comment-review.py | 6fe8e55db2f2347a3f54e67633da17e8a62a087f | Refuse
      Python below 3.11 at entry in src/comment-review.py
        > 2026-12-24 Check: version < (3, 11) exits 2 naming Python 3.11
