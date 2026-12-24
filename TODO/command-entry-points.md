# The commands keep entry points of their own beside __main__

```
Status:   open
Progress: 0 of 3 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-11-08 (comment-review run over src/ since beta.7, 2026-11-08, 8198f716)
```

## Objective

The commands keep entry points of their own beside __main__.

## Tasks

- [ ] T1 | Delete the `if __name__ == "__main__"` blocks in check, collate,
      disposition, mark and turn
- [ ] T2 | Delete `commands/topology.py`'s own `utf8_console()` call
        > 2026-11-23 comment-review 2026-11-23: repeats __main__.main's call
- [ ] T3 | Refuse Python below 3.11 at entry in src/comment-review.py
        > 2026-12-24 Check: version < (3, 11) exits 2 naming Python 3.11
