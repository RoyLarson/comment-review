# Expose human questions across edit copies

```
Status:   closed
Progress: 5 of 5 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-10-13 (user)
```

## Objective

Expose human questions across edit copies.

## Tasks

- [x] T1 | Collate lists every question from every edit copy and exits 5; Process #368 | 718944e14524f963b93cc5c8fcca2e7948fb0a67 | List
      human questions from multiple edit copies
        > 2026-10-13 Check: list questions with copy, role and address for task agents.
        > 2026-10-13 Reason: task agents need one list from returned edit copies.
- [x] T2 | Code-concern answers match by place across asking roles and copy-chief without consuming historical ordinary answers; pytest tests/test_human.py passed | 2189a9b9c95221c7af35984bed69625bd459c1bc | Make
      flows/human.py match a code concern's answer by place, not by role, per
      Process #269
- [x] T3 | corrections_to_matter asks Row.places; table.py exception removed; pytest tests/test_human.py passed | 2189a9b9c95221c7af35984bed69625bd459c1bc | Ask
      desk.marks.table Row.places where a mark writes in flows/human.py
        > 2026-11-23 corrections_to_matter reads mark.address, MoveMark.to itself
- [x] T4 | Matter approval questions embed 12-hex SHA-256 digest of proposed text; altered text invalidates prior approval | 2189a9b9c95221c7af35984bed69625bd459c1bc | Match
      approval of a matter correction to the text the author saw in
      flows/human.py
        > 2026-11-23 corrections_to_matter keys on mark reason; new text inherits OK
- [x] T5 | Non-affirmative answers on unwithdrawn matter changes emit Problem refusals across admit, bus, and check --answers | 2189a9b9c95221c7af35984bed69625bd459c1bc | Refuse
      an unwithdrawn matter edit whose human answer declines it
        > 2026-12-24 Check: answer = "no" in human.toml exits 1 until withdrawn
