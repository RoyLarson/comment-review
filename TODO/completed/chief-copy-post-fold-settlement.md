# Settle Stage 5 outputs in post-fold ChiefCopy over frozen role baselines

```
Status:   closed
Progress: 12 of 12 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-12-25 (2026-12-25 broken review
          (docs/reviews/2026-12-25-broken-review/report.md))
```

## Objective

The 2026-12-25 broken review
([report.md](../docs/reviews/2026-12-25-broken-review/report.md), `P1`, `P2`,
`P5`, `P24`, `P25`, `P26`, `P27`; `C3`, `C4`, `C8`) showed that Stage 5 mutates
`MasterProof` in place across incremental `disposition` calls and then
reverse-compiles post-fold multi-role decisions back into pre-merge single-role
`EditCopy(role="copy-chief")` `Mark` records:

1. Incremental `disposition` calls overwrite `Place.state` and `Move.placement`
   on `ruling<k>.json`, refusing revisions to earlier `taken_in` or move
   rulings.
2. `flows/chief_copy.py` drops or narrows `MoveMark` provenance when moved
   prose is edited or re-wrapped at the destination, collapses multi-role
   compositions so `.diff3` views disappear, fabricates keyword tokens in
   `_anchor_token`, and skips wire paragraph checks that `stage close --chief`
   enforces (`paragraph_problems`).
3. `Closed.proof` in `jacket.json`, `MasterProof.returned`, and cross-stage
   reversal handling (`P24`, `P25`) remain split across pre-`#435` contracts.

Freeze pre-disposition `(role_places, role_moves)` on `MasterProof`, enforce
shared replacement-paragraph invariants across Stage 5 inputs, project closed
Stage 5 outcomes forward into a wire-validated `ChiefCopy` (`ChiefSheet`,
`ChiefPlace`, `ChiefMove`, `composed_sides`) transcribed directly into `Docket`
via `transcribe_chief`, rename `"closed": {"proof": ...}` to `"chief"`, and
route cross-stage re-edits of closed places to `copy-chief` (`Process: #448,
#450`; `Vocabulary: #40`).

## Tasks

- [x] T1 | Defined ChiefCopy, ChiefSheet, ChiefPlace, and ChiefMove in desk/proof/chief_copy.py | 5331550f | Define
      post-fold ChiefCopy container schema in desk/proof/
        > 2026-12-25 Check: ChiefCopy round-trips places, composed_sides, ChiefMove (P1)
- [x] T2 | Enforced shared paragraph_problems across Mark, Answer, RecastRuling, and ChiefPlace | 5331550f | Enforce
      shared paragraph_problems on Mark, Answer, RecastRuling
        > 2026-12-25 Check: anchor-line plus whitespace prose exits 1 (P1, P2, C4)
- [x] T3 | Tracked authored Place.composed_sides across turns, adoption, and recast clearing | 5331550f | Track
      authored Place.composed_sides across turns plus recasts
        > 2026-12-25 Check: composed place keeps authored sides; recast clears (P1)
- [x] T4 | Stored pre-disposition role_places and role_moves baselines on MasterProof | 5331550f | Store
      pre-disposition role_places plus role_moves on MasterProof
        > 2026-12-25 Check: chained disposition calls revise earlier rulings (P5, C8)
- [x] T5 | Moved RecastRuling source and no-op rules onto DispositionRow | 5331550f | Move
      RecastRuling source plus no-op rules onto DispositionRow
        > 2026-12-25 Check: flows/bus.py plus human.py drop RecastRuling branches (P5)
- [x] T6 | Routed no-address disposition --out through DispositionsWritten | 5331550f | Route
      no-address disposition --out through DispositionsWritten
        > 2026-12-25 Check: disposition --proof P --out chief.json runs handler (P5)
- [x] T7 | Replaced reverse-compiler with forward synthesize_chief_copy in flows/chief_copy.py | 5331550f | Build
      wire-validated ChiefCopy forward from closed MasterProof
        > 2026-12-25 Check: edited move keeps full ChiefMove provenance (P1, C3, P27)
- [x] T8 | Added transcribe_chief with two-end --only move atomicity and rejected copy-chief in transcribe_copy | 5331550f | Convert
      ChiefCopy into Docket without post-close Fold runs
        > 2026-12-25 Check: transcribe_chief enforces two-end --only move rule (P1)
- [x] T9 | Wired ChiefCopy into flows/proof_views.py (.diff3) and flows/lost.py | 5331550f | Read
      ChiefCopy in flows/proof_views.py plus flows/lost.py
        > 2026-12-25 Check: multi-role edits emit .diff3; edited moves pass lost (P1)
- [x] T10 | Renamed Jacket Closed.proof wire key to chief | 5331550f | Rename
      Jacket Closed.proof wire key to chief
        > 2026-12-25 Check: jacket.json writes closed.chief (P24, Vocabulary #40)
- [x] T11 | Deleted unused MasterProof.returned and CopiesReturned.returned | 5331550f | Delete
      unused MasterProof.returned field in desk/proof/
        > 2026-12-25 Check: MasterProof serializes no unread returned list (P24)
- [x] T12 | Escalated cross-stage modifications and moves on closed places to copy-chief | 5331550f | Route
      cross-stage re-edits of closed places to copy-chief
        > 2026-12-25 Check: 4c edit on 4a-closed cue escalates with 4a reason (P25)
