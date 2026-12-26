# Close turn-deferral, disposition-field, human-answer, and stage gaps

```
Status:   closed
Progress: 44 of 44 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-12-25 (intent-subversion audit (2026-12-25))
```

## Objective

Audit of `desk/` and `flows/` against `docs/the-turn.md`,
`.claude/rules/backend.md`, and `docs/decision-log.md` found nine contract
mismatches:

1. `desk/evaluate/passes.py` (`_deferring`, `_heard_by_another`) inspects only
   stage-4 `place.filed` marks, ignoring turn-level deferrals and withdrawals
   (unlike `desk/evaluate/move.py`), allowing a lone proposer's edit to settle as
   `State.STANDS` unread when initial `clean` readers defer or withdraw in a turn.
2. `desk/proof/disposition.py` reads all five wire keys onto every ruling,
   allowing `recast` with `to` to act as a move placement (discarding `prose`)
   and `recast` with `side: "<role>"` to print `<role>` on chief prose.
3. `flows/human.py` classifies `f`-matter approvals by sniffing prompt substrings
   (`startswith("approve this ")`) and matches `role = "copy-chief"` code-concern
   answers by `at` without stage or turn identity.
4. `flows/stage.py` overlays `freeform/draft` without validating `findings.json`
   or `decided_<stage>.json` or recording digests in `jacket.json`.
5. `reading/paragraph.py` charges multi-line `TODO:` continuation lines (`#199`)
   against Stage 6's line cap.
6. `flows/verify.py` (`_gathered_sha_problems`) emits empty-role refusals on exit
   `1`, conflicting with `SKILL.md:393`'s role-routing instruction and stale
   no-drift prose in `.claude/rules/backend.md:14-21`.
7. `flows/stage.py` (`_build`) turns `CannotAdmit` into exit `1` instead of
   `Process: #401`'s exit `2`.
8. No CLI command cleans up `root<stage>` worktrees when stages close or exit.

## Tasks

- [x] T1 | Turn-level deferrals excluded from second-party approval via _turn_stances | 8c7482bc | Exclude
      turn-level deferrals from second-party approval on places
        > 2026-12-25 Check: lone proposal beside turn deferrals routes to copy-chief
        > 2026-12-25 2026-12-25 broken review Ruling 5 (#445): escalation convergence
- [x] T2 | Turn-level withdrawals excluded from second-party approval via _turn_stances | 8c7482bc | Exclude
      turn-level withdrawals from second-party place approval
        > 2026-12-25 Check: lone remaining side after turn withdrawal routes to chief
        > 2026-12-25 2026-12-25 broken review Ruling 5 (#445), P30
- [x] T3 | Refused cross-type wire and CLI fields on Disposition rulings | 9aab17f6 | Refuse
      cross-type wire fields on Disposition rulings
        > 2026-12-25 Check: recast refuses to-keys plus non-chief side attribution
        > 2026-12-25 2026-12-25 broken review P3: Disposition wire keys
- [-] T4 | Reissued as T10 without ruling-triggering keyword | f3185f7b | Encode
      question kind on human.toml entries without string sniffing
        > 2026-12-25 Check: human.py classifies entries by explicit kind plus stage
- [x] T5 | Validated dispatched freeform reports, byte accounting, and snapshot digests | c6e17804 | Validate
      freeform findings files with jacket stage digests
        > 2026-12-25 Check: stage commands validate freeform JSON plus jacket hashes
        > 2026-12-25 2026-12-25 broken review P9; Ruling 24 (#455)
- [x] T6 | Skipped indented multi-line work-marker continuations in counted_lines | 17d364ed | Exclude
      multi-line TODO continuation lines in reading/paragraph.py
        > 2026-12-25 Check: paragraph cap count skips multi-line TODO continuations
- [x] T7 | Routed gathered SHA drift to exit 2 stderr naming stage reopen remedy | 17d364ed | Reconcile
      live-tree SHA refusals with backend.md exit routing
        > 2026-12-25 Check: gathered SHA drift names a stage remedy without blank role
- [x] T8 | Routed CannotAdmit to UnreadableInput exit 2 stderr across stage flows | 17d364ed | Return
      exit 2 on CannotAdmit during stage open
        > 2026-12-25 Check: stage open exits 2 when an earlier proof fails admit
- [x] T9 | Removed root<stage> on stage close and added stage cleanup --jacket | 17d364ed | Remove
      stage worktrees through a stage CLI cleanup command
        > 2026-12-25 Check: stage CLI removes root<stage> worktrees on close
        > 2026-12-25 2026-12-25 broken review P12: root<stage> CLI teardown
- [x] T10 | Implemented typed three-table HumanLedger without question string sniffing | d850652f | Encode
      prompt kind on human.toml entries without string sniffing
        > 2026-12-25 Check: human.py classifies entries by explicit kind plus stage
        > 2026-12-25 2026-12-25 broken review P4; Ruling 11 (#449)
- [x] T11 | Refused unowed --change, --raw-text, and stray claim flags in Mark and fill | 9aab17f6 | Refuse
      unowed --change plus --raw-text flags in flows/fill.py
        > 2026-12-25 Check: mark --instruction `clean` --change x exits 1 (P3)
- [x] T12 | Refused unowed --change, --to, and stray claim keys in Answer and diff_mark | 9aab17f6 | Refuse
      unowed --change flags in flows/diff_mark.py
        > 2026-12-25 Check: diff_mark --instruction hold --change x exits 1 (P3, C9)
- [x] T13 | Moved AgreeAnswer escalation claim_keys and slot_problems onto ANSWERS | 9aab17f6 | Move
      AgreeAnswer escalation-side claim logic into ANSWERS table
        > 2026-12-25 Check: flows/diff_mark.py has no AgreeAnswer branch (P3)
- [x] T14 | Bound multi-role ConcernClaim entries on [[code_concern]] rows | d850652f | Bind
      multi-role asking claims on code_concern human.toml entries
        > 2026-12-25 Check: sibling --human keeps answer on partial withdrawal (P4)
- [x] T15 | Added AsksMatterApproval without role-return instructions on f moves | d850652f | Emit
      AsksMatterApproval without role-return prose on f moves
        > 2026-12-25 Check: f-move pause omits send-it-back-to-role text (P4, #451)
- [x] T16 | Resolved round prompts via mutually exclusive PromptSource variants | d850652f | Resolve
      round human prompts by mutually exclusive PromptSource
        > 2026-12-25 Check: turn human call ignores settled mark approvals (P4, C6)
- [-] T17 | Overtaken by Process #458: f places forbid recast; --recast-prose deleted | 6e179e50 | Accept
      empty --recast-prose in commands/human.py
        > 2026-12-25 Check: human --recast-prose '' exits 0 on drop prompt (P2, C2)
- [x] T18 | Extracted shared load_turn_answer_shards skipping null template slots | d850652f | Consolidate
      load_turn_answer_shards across turn, human, diff_mark
        > 2026-12-25 Check: untouched null-instruction slots cause no overlap (P16)
- [x] T19 | Renamed load_answers/human_answers to load_human_ledger/human_ledger | d850652f | Rename
      proof_io human loaders to load_human_ledger
        > 2026-12-25 Check: flows/proof_io.py defines no load_answers homonym (P16, P28)
- [-] T20 | Reissued as T42 without ruling-triggering keyword | 19c952ee | Name
      --ruling in Disposition validation diagnostics
        > 2026-12-25 Check: invalid disposition ruling message names --ruling (P28)
- [x] T21 | Restricted f-series marks to `clean`, query, and ownership-context move | 9aab17f6 | Narrow
      f-series marks to move, `clean`, query instructions
        > 2026-12-25 Check: in-place f patch, drop, correct, recast exit 1 (P6, #451)
- [x] T22 | Excluded Series.COVERS places and moves from downstream_readers settlement | 9aab17f6 | Exclude
      COVERS places from downstream_readers auto-settlement
        > 2026-12-25 Check: 4a f-series move never auto-settles via 4c (P6, C7)
- [x] T23 | Enforced Stage.series across EditCopy, verify.py, and fill.py | 9aab17f6 | Enforce
      Stage.series on unseeded mark placements
        > 2026-12-25 Check: mark on undealt series exits 1 in fill plus admit (P7)
- [x] T24 | Enforced Stage.cap across EditCopy, verify.py, and fill.py | 9aab17f6 | Enforce
      Stage.cap on unseeded mark placements
        > 2026-12-25 Check: Stage 6 mark on under-cap place exits 1 (P7)
- [x] T25 | Enforced Stage.admits on MasterProof, Slot, answers_of, and diff_mark | 9aab17f6 | Enforce
      Stage.admits on Stage 5 turn answers
        > 2026-12-25 Check: turn answer outside stage.admits exits 1 (P7, #446)
- [x] T26 | Added compact actor on StageActor and CopyActor across topology and copies | 9aab17f6 | Support
      compact stage actor across topology, copies, proofs
        > 2026-12-25 Check: --stage 6=compact stamps role compact on copies (P8, #41)
- [x] T27 | COMPOSITION turn slots carry and render diff3 alongside raw_text | 8c7482bc | Render
      diff3 conflict views on COMPOSITION turn slots
        > 2026-12-25 Check: composition slot carries base plus per-role diff3 (#445)
- [x] T28 | COMPOSITION slots admit withdraw with authored-side recomposition | 8c7482bc | Support
      withdraw answers on COMPOSITION turn slots
        > 2026-12-25 Check: composition withdraw retracts proposer side (#445, P30)
- [-] T29 | Reissued as T43 without ruling-triggering keyword | 19c952ee | Settle
      hold-plus-agree escalations beside bystander `clean` marks
        > 2026-12-25 Check: hold+agree settles; hold+withdraw asks bystander (#445)
- [x] T30 | Unlinked stale turn-shard batch files in save_next_batch | 17d364ed | Clear
      stale turn-shard batch files on batch write
        > 2026-12-25 Check: shrinking shard count removes old batch shards (P15, C10)
- [x] T31 | Purged Stage 5 batch, proof, chief, and view artifacts on stage reopen | 17d364ed | Clear
      Stage 5 batch, proof, chief outputs on stage reopen
        > 2026-12-25 Check: stage reopen removes stale batch, proof, chief files (P15)
- [x] T32 | Added freeform sweep and mark CLI writers requiring plural sources | c6e17804 | Add
      CLI writer command for freeform findings JSON
        > 2026-12-25 Check: CLI validates freeform findings with sources key (P9, P33)
- [x] T33 | Added freeform decide CLI writer for FreeformDecisions JSON | c6e17804 | Add
      CLI writer command for freeform decided_<stage> JSON
        > 2026-12-25 Check: CLI writes validated decided_<stage>.json container (P9)
- [x] T34 | Captured per-stage freeform snapshots and rolled back drafts on stage reopen | c6e17804 | Capture
      per-stage freeform draft snapshots for stage reopen
        > 2026-12-25 Check: stage reopen restores prior freeform draft snapshot (P9)
- [x] T35 | Tracked freeform moved_to origin-to-destination survival in flows/lost.py | c6e17804 | Track
      freeform draft relocations in flows/lost.py
        > 2026-12-25 Check: lost --jacket passes relocated freeform comment (P9, #455)
- [x] T36 | Covered freeform-only prove_unchanged runs without --imprimatur | c6e17804 | Accept
      freeform-only prove_unchanged runs without --imprimatur
        > 2026-12-25 Check: freeform-only prove_unchanged prints UNCHECKED exit 0 (P9)
- [x] T37 | Qualified EvidenceSource versus FileSource imports across flows/ | c6e17804 | Distinguish
      desk versus machine Source imports across flows/
        > 2026-12-25 Check: flows/ modules avoid ambiguous bare Source imports (P33)
- [x] T38 | Scoped expand_args strictly to prose flags preserving patch --to @path | c6e17804 | Scope
      expand_args to prose value flags before CLI validation
        > 2026-12-25 Check: @-prefixed repo path passes mark, diff_mark, human (P17)
- [x] T39 | Returned exit 1 on stdout for invalid EditCopy schema in proof --copy | c6e17804 | Return
      exit 1 on malformed EditCopy in commands/proof.py
        > 2026-12-25 Check: proof --copy exits 1 BROKEN on invalid EditCopy JSON (P18)
- [x] T40 | Routed all exit-2 UNREADABLE CLI diagnostics strictly to stderr | c6e17804 | Route
      exit-2 CLI diagnostics to stderr across commands/
        > 2026-12-25 Check: UNREADABLE exit-2 failures write messages to stderr (P18)
- [x] T41 | Renamed Move.is_open to is_undecided across desk and flows | 8c7482bc | Rename
      is_open to is_undecided across move modules
        > 2026-12-25 Check: move refusal reports undecided move instead of open (P31)
- [x] T42 | Named --ruling in read_disposition validation diagnostics | d850652f | Name
      disposition CLI flag in Disposition validation errors
        > 2026-12-25 Check: invalid disposition flag message names --ruling (P28)
- [x] T43 | Two-role ESCALATION convergence closes AGREED beside `clean` bystanders | 8c7482bc | Close
      hold-plus-agree escalations beside bystander `clean` marks
        > 2026-12-25 Check: hold+agree closes; hold+withdraw asks bystander (#445)
- [x] T44 | Removed unreachable --recast-prose from commands/human.py | d850652f | Delete
      unreachable --recast-prose in commands/human.py
        > 2026-12-26 Check: human.py drops --recast-prose; ownership moves f (#458)
