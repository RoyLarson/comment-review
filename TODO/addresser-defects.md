# reading/addresser.py answers a miss with a real position

```
Status:   open
Progress: 3 of 4 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-11-08 (comment-review run over src/ since beta.7, 2026-11-08, 8198f716)
```

## Objective

reading/addresser.py answers a miss with a real position.

## Tasks

- [x] T1 | Cues.anchor_num answers NO_ANCHOR (-1) on a miss instead of 0 | 7c077255707577e032d155a5a3dfe8511c301abd | Make
      `Cues.anchor_num` answer a miss with a value no cue holds, not 0
- [ ] T2 | Move `LEAD` to `binder/page.py`, its only reader
        > 2026-11-23 comment-review 2026-11-23: LEAD still read only by binder/page.py
- [x] T3 | Addresses holding a carriage return are refused by name across addresser, mark, verify, fill, and addresses | 7c077255707577e032d155a5a3dfe8511c301abd | Refuse
      an address holding a carriage return by name, which today reads as naming
      no place
- [x] T4 | page_for coalesces comments straddling an in-gap docstring while keeping b/c alignment and lossless set_page | 7c077255707577e032d155a5a3dfe8511c301abd | Fix
      reading/addresser.py:417 putting the comments directly around a docstring
      in one gap
        > 2026-11-22 Check (M78): '# one' / docstring / '# two' gathers, exit 0
