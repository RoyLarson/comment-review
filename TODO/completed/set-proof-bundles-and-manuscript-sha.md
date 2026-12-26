# Partition set-proof bundles and preserve MANUSCRIPT ROOT page shas

```
Status:   closed
Progress: 7 of 7 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-12-25 (2026-12-25 broken review
          (docs/reviews/2026-12-25-broken-review/report.md))
```

## Objective

The 2026-12-25 broken review
([report.md](../docs/reviews/2026-12-25-broken-review/report.md), `P10`, `P13`,
`P14`; `C5`) found three coupled lifecycle defects across checkout baseline
admission, set-proof directories, and stage worktrees:

1. `flows/stage.py` (`_scoped_files`, `_load_original_baseline`) walks every
   file under a target directory rather than applying `gather`'s source and
   freeform admission rules, failing `stage open --stage 4c` whenever a
   reviewed directory contains a non-source file (`README.md`, `.toml`), while
   skipping `_verify_checkout_unchanged` on `stage close` and maintaining
   intermediate-stage `sha` checks retired by `Process: #453`.
2. Set proofs (`proof_<stage>`, `proof`, `accepted`, `proof --copy`) and
   `root<stage>` worktrees co-locate drafted repo pages with `imprimatur.json`
   and `.diff`/`.diff3` views, while `_close` omits prior-stage `a*` and `f0`
   cues from `proof_<stage>/imprimatur.json` (`C5`).
3. Closed stages cannot be reopened when pre-7a proofreading or `copy-chief`
   inspection finds a defect (`Process: #447`).

Share `gather`'s file-admission predicate across `flows/stage.py`, carry
`MANUSCRIPT ROOT` page `sha`s unchanged from binder to docket (`Process: #453`),
publish partitioned `<bundle>/{pages,views,imprimatur.json}` set proofs through
`flows/set_proof.py` and `replay_chain` (including pre-close `proof_<stage>`
refresh and unlocked `stage reopen`), and fail on non-repository overlay files
in `flows/lost.py` (`Process: #447, #453, #456`).

## Tasks

- [x] T1 | Shared admitted_files_in_scope across flows/gather.py and flows/stage.py | 17d364ed | Unify
      gather file admission with stage._scoped_files
        > 2026-12-25 Check: directory with README.md passes stage open 4a to 4c (P10)
- [x] T2 | Carried invariant MANUSCRIPT ROOT page SHAs and per-cue base checks | 17d364ed | Carry
      MANUSCRIPT ROOT page shas without mid-stage sha updates
        > 2026-12-25 Check: stage drops _check_declined_shas; --only uses base (P10)
- [x] T3 | Published partitioned pages, views, imprimatur bundles in flows/set_proof.py | 17d364ed | Publish
      partitioned pages, views, imprimatur in set_proof.py
        > 2026-12-25 Check: set proofs write pages/, views/, cumulative cues (P13, C5)
- [x] T4 | Unified stage open, close, replay onto replay_chain and views<stage> | 17d364ed | Unify
      stage open, close, replay on replay_chain
        > 2026-12-25 Check: stage close checks baseline; views<stage> holds diffs (P13)
- [x] T5 | Refreshed pre-close proof_<stage> bundles on collate, turn, disposition | 17d364ed | Render
      pre-close proof_<stage> bundles on Stage 5 rounds
        > 2026-12-25 Check: collate, turn, disposition refresh proof_<stage> (#447)
- [x] T6 | Unlocked stage reopen on closed stages with reverse-topology teardown | 17d364ed | Support
      stage reopen on closed stages with replay invalidation
        > 2026-12-25 Check: reopening closed 4a invalidates downstream 4c (#447)
- [x] T7 | Refused non-repository overlay files in flows/lost.py on exit 2 stderr | 17d364ed | Refuse
      non-repository overlay files in flows/lost.py
        > 2026-12-25 Check: stray sidecar file in lost overlays exits nonzero (P13)
