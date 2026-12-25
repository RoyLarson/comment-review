# Restore the copy-chief final edit_copy and CLI workflow

```
Status:   closed
Progress: 15 of 15 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-12-25 (live run observation (2026-12-25))
```

## Objective

The original desk design (`docs/decision-log.md` `Process: #29` and `#30`,
2026-08-29/30) specified that:

1. `master_proof` reconciles multiple role `edit_copy` documents into **one
   final `edit_copy` (`role: "copy-chief"`) of the exact same shape**;
2. **no agent ever hand-authors a JSON container** -- the ordinary path leaves
   the copy chief transcribing nothing, and any chief override runs through a
   CLI command (`copy-chief-edit --sheet ... --mark-address ... --replace ...`);
3. `docket` transcription takes one `edit_copy` shape (`nothing about the
   chief's is special`), and Stage 7a presents directly from that single copy.

Across four subsequent changes, that design was dismantled:

- Instead of a CLI editor on a copy-chief `edit_copy`, `disposition` required
  the task agent to hand-author a raw JSON container (`dispositions.json`).
- When `chief_mark` hit a bug synthesizing composed `patch`-only sides as a
  source-less `correct`, `Process: #184` (2026-09-18) bypassed the chief
  `edit_copy` by adding a second transcription path directly from
  `master_proof`.
- Once bypassed, `Process: #313` (`4d43e9fe`, 2026-11-21) deleted the chief
  `edit_copy` completely, forcing Stage 7a presentation (`SKILL.md:685-687`) to
  manually dereference `master_proof` `filed` indices back into embedded role
  copies.
- `Process: #385` (2026-11-23) then routed every lone-proposer change in Stage
  `4a` (`ownership-context`) to `copy-chief`, turning a last-resort exception
  path into 198 hand-authored JSON entries in a live external run (197 accepted)
  even though Stage `4c` immediately reads `<run-dir>/root4c` (`SKILL.md:243-244`
  also states the false reason `"no other role reads its changes"`). With
  reviewers having `mark --edit-copy` while the chief had no `edit_copy` or CLI
  editor of its own, the task agent reached into the reviewers' `edit_copy`
  files instead.

Restore the copy-chief's final `edit_copy` and CLI workflow so no agent authors
a JSON container, Stage 7a and `proof` consume one `edit_copy` shape, and Stage
`4a` settlement accounts for what Stage `4c` and `lost` check downstream.

## Tasks

- [x] T1 | Synthesized EditCopy(role="copy-chief") from closed MasterProof in flows/chief_copy.py with round-trip admit check; test_chief_copy passed | 7b71dce92bcf7f01c5a29fae31d09179f8cd8b9b | Restore
      the copy-chief edit_copy as Stage 5 closing output
        > 2026-12-25 Check: Stage 5 closes on one copy-chief edit_copy holding marks
- [x] T2 | Replaced --dispositions JSON input with direct CLI ruling flags and --out chief copy emission on disposition; test_disposition_command passed | 7b71dce92bcf7f01c5a29fae31d09179f8cd8b9b | Add
      a CLI command for copy-chief edits without raw JSON files
        > 2026-12-25 Check: no stage requires a hand-authored dispositions.json array
- [x] T3 | Extended transcribe_copy(..., only=...) with move-end atomicity as sole entry into Docket; test_chief_copy and test_revise passed | 7b71dce92bcf7f01c5a29fae31d09179f8cd8b9b | Route
      proof docket transcription through one edit_copy path
        > 2026-12-25 Check: proof transcribes the copy-chief edit_copy with role copies
- [x] T4 | Added downstream_readers 4a->4c lone-proposer auto-settlement for non-drops and moves while keeping drop and human-query routing; test_passes and test_move passed | 7b71dce92bcf7f01c5a29fae31d09179f8cd8b9b | Reconcile
      Stage 4a lone-proposer settlement against Stage 4c
        > 2026-12-25 Check: Stage 4a avoids manual chief JSON entries before Stage 4c
- [x] T5 | Added diff_mark CLI subcommand writing strict {role: [entries]} turn answer files; test_diff_mark passed | 071e33bca837cc0268622ac082709914d56fad11 | Add
      a CLI command for filing turn answers without raw JSON files
        > 2026-12-25 Check: roles file turn answers via CLI with no raw JSON editing
        > 2026-12-25 Related: diffmark-and-diff3-turn-view.md T2 (DiffMark CLI)
- [x] T6 | Added human CLI subcommand (--show and recording/updating [[answer]] in human.toml with TOML round-trip check and sibling code-concern collapse); test_human_command passed | aac785cd44fc834a3d63e57e37fceb7a2a5f555c | Add
      a CLI command for recording human answers without raw TOML
        > 2026-12-25 Check: task agent records human answers via CLI into human.toml
- [x] T7 | Wrote cumulative .diff and .diff3 views against original repo in root<stage> at stage open; test_stage and test_stage_command passed | 7b71dce92bcf7f01c5a29fae31d09179f8cd8b9b | Set
      stage-open proof roots with diff views against original root
        > 2026-12-25 Check: stage open writes .diff plus .diff3 views in root<stage>
- [x] T8 | Switched stage close to --chief setting proof_<stage>/ with cumulative .diff and .diff3 views against original repo; test_stage_command passed | 7b71dce92bcf7f01c5a29fae31d09179f8cd8b9b | Set
      Stage 5 proof_<stage> pages on closed chief edit_copy folds
        > 2026-12-25 Check: stage close --chief verifies proof_<stage> code preservation
- [x] T9 | Removed docket_of_proof alongside Docket JSON wire flags and load_docket; test_chief_copy and test_proof_command passed | 7b71dce92bcf7f01c5a29fae31d09179f8cd8b9b | Remove
      docket_of_proof with Docket JSON wire flags from proof
        > 2026-12-25 Check: proof drops --from-docket plus --to-docket wire options
- [x] T10 | Removed check --contract, contracts(), Disposition.contract(), Source.contract(), rules.allowed(), distribute --shape, and multi-shape slots_of | 071e33bca837cc0268622ac082709914d56fad11 | Remove
      wire-schema contract flags with multi-shape slots_of
        > 2026-12-25 Check: check drops --contract while slots_of reads one envelope
- [x] T11 | Removed standalone commands/distribute.py CLI while retaining flows/distribute.py for stage open; test_distribute_command passed | 02d7f70205e022204e8b8a59601aa0bb19310e13 | Remove
      standalone distribute CLI subcommand
        > 2026-12-25 Check: __main__.py drops distribute while stage open seeds copies
- [x] T12 | Removed standalone commands/compare.py and flows/compare.py CLI and overturned tests; 744 focused tests passed | 02d7f70205e022204e8b8a59601aa0bb19310e13 | Remove
      standalone compare CLI subcommand
        > 2026-12-25 Check: __main__.py drops compare along with commands/compare.py
- [x] T13 | Removed MasterProof from flows/transcribe.py and added AST/import gate test with self-firing witness in test_chief_copy.py | 7b71dce92bcf7f01c5a29fae31d09179f8cd8b9b | Gate
      flows/transcribe.py against importing MasterProof
        > 2026-12-25 Check: gate fails if flows/transcribe.py references MasterProof
- [x] T14 | Moved compositor round-trip diagnostic into tests/helpers.py and removed commands/compositor.py and flows/compositor.py; test_compositor passed | 02d7f70205e022204e8b8a59601aa0bb19310e13 | Move
      compositor round-trip diagnostic from CLI into tests
        > 2026-12-25 Check: __main__.py drops compositor while round-trip tests stay
- [x] T15 | Verified checkout files directly against stored original_binder.json page shas with zero EOL drift allowed; stage tests passed | 12f43a7b | Match
      checkout files against stored original binder hashes
        > 2026-12-25 Check: stage verifies original binder shas; refuses EOL drift
