All collation checks are complete and the outputs have been written directly to `docs/reviews/2026-12-25-broken-review/`:
- `problems/P1/problem.md` through `problems/P33/problem.md`
- `problems/index.md`
- `fix-ideas.md`
- `vocabulary.md` (updated with new/corrected meanings, `VG17` `anchor`, and collated group statuses)
- `patterns.md` (updated with corrected `DP1`/`DP3`/`DP7`/`DP10` fields, split `DP4.1`-`DP4.2`, `DP11.1`-`DP11.2`, `DP12.1`-`DP12.2`, `DP13.1`-`DP13.2`, `DP14.1`-`DP14.2`, `DP15.1`-`DP15.2`, new `DP17`, and collated pattern statuses)

## Check results

- **G1** -> **P1**:
  - 1. One cause: **passed** -- verified in `src/comment_review/flows/chief_copy.py:111-914` and `src/comment_review/flows/proof_views.py:70-82, 184-212`: all six parts (`C3`, `C4`, `W2`, `A1`, `D1`, `I1`) stem from reverse-compiling converged multi-role `MasterProof` outcomes into an in-memory single-role `EditCopy` `Mark` container without wire round-trip deserialization.
  - 2. Same cause: **passed** -- distinct from `G19` (`proof` naming and `MasterProof.returned` carryover) and `G20` (`Schedule.role` -> `Pulled.set_by` reversal carryover).
  - 3. Systemic: **passed** -- every part shares the Stage 5 -> write-end `synthesize_chief_copy` boundary cause.
  - 4. Placement: **passed** -- multi-module structural boundary problem.
  - 5. Completeness: **passed** -- all parts accounted for once.

- **G2** -> **P2, P3** (split):
  - 1. One cause: **failed** -- verified in `desk/proof/{mark,answer,disposition}.py`, `flows/{fill,diff_mark,bus}.py`, `commands/human.py:307-315`, and `tests/gates/test_tables_name_the_rows.py:30-44`: solving incompatible raw replacement-paragraph text rules (`""` whole-paragraph deletion, whitespace-only rejection, and code-anchor-line exclusion across `Mark._change_problems`, `Rewrite.read`, `RecastRuling.read`, and `commands/human.py:307-315`) leaves caller-side stray-field acceptance (`--change`/`--raw-text` silently dropped on non-rewriting `mark`/`diff_mark` instructions) and table-bypassing row/subtype branches (`AgreeAnswer` `("side",)`, `flows/bus.py` `isinstance(..., RecastRuling)`, and `test_tables_name_the_rows.py`'s regex gaps) fully in place, and vice versa. Split into **P2** (replacement-paragraph text contract) and **P3** (per-row allowed-field and table-dispatch ownership).
  - 2. Same cause: **passed** -- neither part merges with another group.
  - 3. Systemic: **failed** -- `D2` and `I4` bundled value-level paragraph-text rules with row-level field/table dispatch; split along that cause boundary.
  - 4. Placement: **passed** -- both `P2` and `P3` span multiple modules across `desk`, `flows`, `commands`, and `tests/gates`; checker also assigned `A8`'s `commands/human.py:307-315` (`C2`) site to `P2`.
  - 5. Completeness: **passed** -- `C2`, `C9`, `W3` (`commands/human.py:307-314`), `A8` (`commands/human.py:307-315`), `A9` (table/schema sites), `D2` (disjoint site split), and `I4` (disjoint site split) appear once each.

- **G3** -> **P4**:
  - 1. One cause: **passed** -- verified in `src/comment_review/flows/human.py:42-70, 187-225, 309-434` and `src/comment_review/commands/human.py:246-293, 328-342`: sibling `code concern` answer loss, turn-time `queries_in_proof` collisions (`C6`), and misleading `AsksTheHuman` stdout on `f`-place approvals (`N4`) all stem from multiplexing three distinct prompt lifecycles onto untagged `HumanQuery` / `HumanAnswer`.
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed**.
  - 5. Completeness: **passed**.

- **G4** -> **P5**:
  - 1. One cause: **passed** -- verified in `src/comment_review/flows/bus.py:462-571` and `src/comment_review/desk/evaluate/move.py:130-131, 256-277`: all parts (`C8`, `W3` site `bus.py:559-563`, `W4`, `A9` sites `bus.py:462-486, 559`, `D4`) stem from persisting and validating against post-disposition `Place.state`, `Move.placement`, and per-call `applied` rulings on intermediate `ruling<k>.json` snapshots instead of pre-disposition role state plus all accumulated dispositions.
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed**.
  - 5. Completeness: **passed**.

- **G5** -> **P6, P7** (split):
  - 1. One cause: **failed** -- verified in `src/comment_review/flows/stage.py:1244-1251`, `src/comment_review/binder/addresses.py:78-97`, `src/comment_review/flows/fill.py:480-486`, `src/comment_review/flows/verify.py:502-512, 643-648, 707-747`, and `src/comment_review/flows/bus.py:347-366`: fixing `stage_of` and `Fold` counting `COVERS` (`f`-series) places as covered by `downstream_readers` when `handed()` excludes `f` from downstream `4c` deals (`C7`, `W5`, `A7` sites, `D5` item 1) leaves single-stage `Stage.series`/`Stage.cap` non-enforcement on unseeded `fill.py:483` marks and `Stage.admits` non-enforcement on turn `Answer`s (`D5` items 2-3) completely in place, and vice versa (at Stage `4a`, `series`/`cap`/`admits` are unrestricted and `f0`/`f1` marks are chartered). Split into **P6** (`downstream_readers` `f`-series mismatch) and **P7** (unenforced `Stage.series`, `Stage.cap`, and turn-time `Stage.admits`).
  - 2. Same cause: **passed**.
  - 3. Systemic: **failed** -- `D5` combined cross-stage `downstream_readers` auto-settlement with intra-stage `series`/`cap`/`admits` admission; split accordingly.
  - 4. Placement: **passed** -- both `P6` and `P7` span multiple modules across `desk`, `binder`, and `flows` (`P7` directly affects `fill.py`, `verify.py`, `answers.py`, `bus.py`, and `chief_copy.py` against `docs/the-turn.md:541-546`).
  - 5. Completeness: **passed**.

- **G6** -> **P8**:
  - 1. One cause: **passed** -- verified in `src/comment_review/desk/stages.py:96-126`, `desk/topology.py:161-166`, `desk/proof/edit_copy.py:49`, `SKILL.md:317, 698`, and `vocabulary.toml:50-53`: closing `Role` on the four Stage 4 perspectives while leaving `EditCopy.role` an untyped `str` forces Stage 6 `compact` to impersonate `block-context` and prevents closed actor validation.
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed**.
  - 5. Completeness: **passed**.

- **G7** -> **P9**:
  - 1. One cause: **passed** -- all parts (`W6`, `A2` freeform sites, `D7` freeform sites) stem from freeform files running as an unintegrated LLM-authored file/JSON pipeline outside `comment-review.py`'s CLI container writers, per-stage set-proof rollback, `lost` relocation reader, and freeform-only `prove_unchanged` handling.
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed**.
  - 5. Completeness: **passed**.

- **G8** -> **P10**:
  - 1. One cause: **passed** -- verified in `src/comment_review/flows/stage.py:244-247, 376-545, 819-904`: `_scoped_files`'s raw `walk_files` mismatch with `gather._walk` (`W1`), `_load_original_baseline`'s `set()` freeform fallback (`A2` sites), and `_close` skipping `_verify_checkout_unchanged`/`_verify_unseen` (`A4` sites) all stem from split, inconsistent checkout-baseline ownership inside `flows/stage.py`.
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed**.
  - 5. Completeness: **passed**.

- **G9** -> **P11**:
  - 1. One cause: **passed** -- verified in `src/plugin/skills/comment-review/references/write.md:83-96` and `src/comment_review/flows/jacket.py:377-482`: overlaying run-start `<run-dir>/manuscript/` (which snapshots all run-start dirty tracked files across `<repo>`) onto a Stage 7b `git stash create` checkout clobbers mid-run out-of-scope edits permitted by `Process: #443`.
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed**.
  - 5. Completeness: **passed**.

- **G10** -> **P12**:
  - 1. One cause: **passed** -- verified in `src/comment_review/flows/stage.py:248-265, 767-796`: detached `root<stage>` git worktrees lack a Python teardown owner and remain pinned across stages by `_views_through_stage`.
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed**.
  - 5. Completeness: **passed**.

- **G11** -> **P13**:
  - 1. One cause: **passed** -- verified in `src/comment_review/flows/stage.py:348, 864-898, 1016-1022` and `src/comment_review/flows/lost.py:58-65`: callers outside `revise.pull` inject `imprimatur.json` and `.diff`/`.diff3` sidecars directly into drafted repository trees and `root<stage>` without a shared cumulative set-proof bundle builder (`C5`, `W11`, `A3`, `D6`, `I6` sidecar sites).
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed** -- `W11` upheld as part of `P13`.
  - 5. Completeness: **passed**.

- **G12** -> **P14**:
  - 1. One cause: **passed** -- overloading `<run-dir>/freeform/<stage>_<role>_<n>` (`FREEFORM DIR`) as both the exact-path freeform mirror and every reader-backed dispatch's general `@path` / `proof --copy` scratch workspace (`A2` site, `I6` `FREEFORM DIR` sites, `N8`).
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed**.
  - 5. Completeness: **passed**.

- **G13** -> **P15, P16** (split):
  - 1. One cause: **failed** -- verified in `src/comment_review/commands/report.py:109-172`, `src/comment_review/flows/stage.py:660-710`, `src/comment_review/commands/{turn,human,check}.py`, `src/comment_review/flows/diff_mark.py:138-151`, and `src/comment_review/flows/proof_io.py:166-177`: centralizing Stage 5 round output persistence (`write_chief_copy`, `save_proof`, `save_next_batch`) and unlinking stale `<stage>_batch*` / `<stage>_proof*` / `<stage>_chief.json` files on write and `stage reopen` (`C10`, `W8` shard sites, `A8` persistence/cleanup sites) leaves the four duplicated turn-answer JSON input loaders and `ROLE=PATH` `slot_key` overlap loops (diverging on unasked roles and counting untouched `"instruction": null` entries because `proof_io.load_answers` loads `human.toml`, `I5` turn-answer sites and `A8` turn-answer loader sites) completely in place, and vice versa. Split into **P15** (Stage 5 output persistence and shard/reopen cleanup) and **P16** (duplicated turn-answer loading and `ROLE=PATH` shard merging).
  - 2. Same cause: **passed**.
  - 3. Systemic: **failed** -- `A8` grouped output persistence/cleanup and input answer loading by CLI layer rather than by design cause; split accordingly.
  - 4. Placement: **passed** -- both `P15` and `P16` span 4+ modules across `commands/` and `flows/`.
  - 5. Completeness: **passed**.

- **G14** -> **P17, P18** (split):
  - 1. One cause: **failed** -- verified across `src/comment_review/commands/{mark,diff_mark,disposition,human,report,proof,lost,gather,stage,addresses}.py`: fixing `@path` argument expansion (`expand_args` applied to filesystem `Path` flags `--edit-copy`, `--sent`, `--answers`, `--repo` in `mark`/`diff_mark`/`disposition` and run after `_validate_args` in `human`) leaves `stdout` vs `stderr` diagnostic routing and `proof --copy` classifying `parse_copy` (`EditCopy.deserialize`) as exit `2` instead of exit `1` across `proof`, `lost`, `gather`, `stage`, and `addresses` completely untouched, and vice versa. Split into **P17** (`@path` expansion scope and validation ordering) and **P18** (exit-`1`/`2` classification and `stdout`/`stderr` stream routing).
  - 2. Same cause: **passed**.
  - 3. Systemic: **failed** -- `I7` bundled two independent CLI conventions affecting nearly disjoint sets of commands; split accordingly.
  - 4. Placement: **passed** -- `P17` spans 5 modules and `P18` spans 6 modules.
  - 5. Completeness: **passed** (with `A8`'s `commands/human.py:307-315` placed in `P2` and `commands/human.py:65, 296-306` in `P17`).

- **G15** -> **P19**:
  - 1. One cause: **passed** -- checker read of `src/comment_review/desk/evaluate/passes.py:520-783`, `src/comment_review/reading/comment.py:47-59, 486-506`, and `src/comment_review/reading/prose.py:100-241` confirmed `reading/prose.py:fragment_paragraphs` already folds `Fragment` prose runs from `Fragment.positions` without re-stripping delimiters; `_wrap_key` in `passes.py` re-implemented both `reading/comment.py` delimiter stripping (`C1`, `A5`) and `reading/prose.py` structural prose-run folding (`I3`) inside `desk` instead of consuming `reading/`.
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed**.
  - 5. Completeness: **passed**.

- **G16** -> **P20**:
  - 1. One cause: **passed** -- verified in `src/comment_review/differences.py:80-140` vs `209-218` and `src/comment_review/flows/proof_views.py:64-67`: `differences.diff3` omits the EOL and final-newline normalization contract `differences.compose` enforces on unterminated `Paragraph.raw_text` inputs.
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed** -- `D10` upheld as structural alongside `I2`.
  - 5. Completeness: **passed**.

- **G17** -> **P21, P22** (split):
  - 1. One cause: **failed** -- verified in `src/comment_review/desk/evaluate/passes.py:79-115, 519, 785-807, 870` and `src/comment_review/flows/answers.py:330-339`: threading Stage 1's repository style-sheet `width` / `comment wrap` into `_rep_key` to replace hardcoded `_WRAP_WIDTH = 88` (`N16`, `W9` width sites, `I2` width sites) leaves `_unify_wraps` running only on whole-paragraph-identical cross-role sides in `_from_sides` (omitting `composed_side`, `flows/answers.py:_one_answer`, and mixed wrap-plus-word edits) completely in place, and vice versa. Split into **P21** (`_WRAP_WIDTH = 88` divorced from style-sheet `width`/`cap`) and **P22** (wrap unification restricted to whole-paragraph cross-role `_from_sides`).
  - 2. Same cause: **passed**.
  - 3. Systemic: **failed** -- cross-stage style-sheet width configuration (`P21`) and composition-boundary wrap normalization (`P22`) have independent causes; split accordingly.
  - 4. Placement: **passed** -- both `P21` (`N16` upheld as structural across Stages 1, 5, and 6) and `P22` (`passes.py` and `flows/answers.py`) are multi-site structural problems.
  - 5. Completeness: **passed** -- `W9` and `I2` sites partitioned cleanly with zero overlap.

- **G18** -> **P23**:
  - 1. One cause: **passed** -- verified in `tests/test_areas.py:49-69`: omitting `"machine"`, `"flows"`, `"commands"`, and `"concordance"` from non-command `FORBIDDEN` tuples left direct `machine.repo` disk I/O in `desk/collator.py` and `results/compositor.py` unguarded alongside `KNOWN` (`A6`).
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed**.
  - 5. Completeness: **passed**.

- **G19** -> **P24**:
  - 1. One cause: **passed** -- verified in `flows/jacket.py:81-92`, `flows/stage.py:244-260, 285-308, 846-854`, `desk/proof/master_proof.py:42, 56`, `flows/chief_copy.py:878-880`, and `docs/the-turn.md:586-590`: overloading unqualified `proof` / `"closed proof"` across `MasterProof`, `Closed.proof` (`EditCopy(role="copy-chief")`), `PROOF ROOT`, and `PROOF DIR` left Stage 5's closing contract half-migrated across `MasterProof.returned`, `chief_copy.dispatched`, `Closed.proof`, and `docs/the-turn.md:586-590` (`W12` site `586-587`, `A12`, `D7` stage-close sites, `I8` `returned` sites, `N1`).
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed** -- `W12` (`586-587`) and `A12` upheld as structural parts of `P24`.
  - 5. Completeness: **passed**.

- **G20** -> **P25** (with `I8`'s `proof_views.save_docket` sites moved to Isolated defects):
  - 1. One cause: **failed** -- verified in `docket/docket.py:78-103`, `flows/transcribe.py:125, 147, 309`, `flows/revise.py:54-67, 174, 294-311`, and `flows/proof_views.py:5, 166-182, 225-239`: removing `Schedule.role` -> `_set_by` -> `Pulled.set_by` (carryover from deleted `compare` reversal) leaves `proof_views.save_docket` (carryover from deleted `proof --from-docket`, which never reads `Schedule.role`) completely untouched, and vice versa.
  - 2. Same cause: **passed**.
  - 3. Systemic: **failed** -- `I8` grouped unrelated post-deletion remnants by historical commit rather than shared mechanism.
  - 4. Placement: **failed** on `I8` sites `src/comment_review/flows/proof_views.py:5; src/comment_review/flows/proof_views.py:166-182; src/comment_review/flows/proof_views.py:225-239` -- `save_docket` is an unreachable branch confined to a single module (`flows/proof_views.py`, matching `I9`-`I16`), so it was moved to **Isolated defects**, while the 3-module cross-area `Schedule.role` -> `Pulled.set_by` carryover (`A10` + `I8` `docket`/`transcribe`/`revise` sites) became **P25**.
  - 5. Completeness: **passed**.

- **G21** -> **P26, P27** (split):
  - 1. One cause: **failed** -- verified in `desk/proof/{mark,answer,disposition,place}.py`, `reading/paragraph.py:72-74, 139-174`, `flows/chief_copy.py:111-117, 750-760`, and `references/reviewer-brief.md:239, 278-281`: fixing text-payload polarity/granularity/delimiter inversions across `raw_text`, `change`, `prose`, and `text` (`N2`) leaves `AddMark`'s `claim.anchor` / `mark --anchor` collision between verbatim code lines and backticked symbol names (`reviewer-brief.md:280-281` contradiction and `chief_copy._anchor_token` emitting `` `def` ``, `N7`) completely in place, and vice versa. Split into **P26** (`N2`) and **P27** (`N7`).
  - 2. Same cause: **passed**.
  - 3. Systemic: **failed** -- `N2` and `N7` concern unrelated fields and domain concepts (`VG5` text payloads vs `VG17` code-line/symbol `anchor`); split accordingly.
  - 4. Placement: **passed** -- both `P26` and `P27` span multiple modules, specs, and prompts.
  - 5. Completeness: **passed**.

- **G22** -> **P28**:
  - 1. One cause: **passed** -- cross-wired action/response labels (`Answer` -> `"instruction"`, `Disposition` `--ruling` -> `"answer"`, and `load_answers`/`read_answers` colliding across turn `Answer` JSON and `human.toml`, `D11` and `N3`).
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed** -- `D11` upheld as structural alongside `N3`.
  - 5. Completeness: **passed**.

- **G23** -> **P29**:
  - 1. One cause: **passed** -- stage-packet and CLI root/binder naming (`ORIGINAL ROOT`/`original_binder.json` vs `taken_in original`, `<run-dir>/manuscript/` delta overlay vs full `manuscript`, packet `BINDER` vs `vocabulary.toml:23`, and `--repo "<PROOF DIR>"`, `N6`).
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed**.
  - 5. Completeness: **passed**.

- **G24** -> **P30**:
  - 1. One cause: **passed** -- `withdraw` / `withdrawn` vs `--clear` overloading across pre-fold JSON entry removal, non-retracting `Place` escalation, `Move` retraction, and chief move rejection (`N9`).
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed**.
  - 5. Completeness: **passed**.

- **G25** -> **P31**:
  - 1. One cause: **passed** -- `is_open(move)` and `"open move"` / `"not an open move"` denoting composite `UNDECIDED` (`OPEN | CONTESTED`) across 5 modules and `docs/the-turn.md` while `Placement.OPEN` denotes uncontested moves alone (`N10`).
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed**.
  - 5. Completeness: **passed**.

- **G26** -> **P32**:
  - 1. One cause: **passed** -- verified in `scripts/check_vocabulary.py:85-86, 213-227` and `src/comment_review/desk/stages.py:71-85`: `docs/vocabulary.md` below line 14 (`## Retired`) is unchecked against `src/` and `vocabulary.toml`, allowing retired/prohibited rules (`settle` vs `decide`, `Command.MARK`, `DiffMark`, `copy chief`, `row`, `Binder`, and missing `Kind` polysemy) to contradict live 0.2.4 code (`A14`, `D8`, `N11`).
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed** -- `A14` and `D8` upheld as structural parts of `P32`.
  - 5. Completeness: **passed**.

- **G27** -> **P33**:
  - 1. One cause: **passed** -- `Source` / `source` / `"sources"` homonymy and singular/plural drift across `desk.proof.source.Source`, `machine.repo.Source`, `Filed.source`, `Unadmitted.source`, `flows/`, and `freeform.md` (`N12`).
  - 2. Same cause: **passed**.
  - 3. Systemic: **passed**.
  - 4. Placement: **passed**.
  - 5. Completeness: **passed**.

## Isolated defects

- W10 | src/plugin/agents/comment-review-module-context.md:101 | Instructs `module-context` to file `"an add with a destination"` for a cross-module rule, whereas `add` takes only `--missing` and `--anchor` and `mark --instruction add` refuses `--to`.
- W12 (site docs/the-turn.md:170-180), A11, N15 | docs/the-turn.md:170-180 | The pass-order specification for `desk.evaluate.passes.decide` omits `keep_movers` (`src/comment_review/desk/evaluate/passes.py:509`), listing 8 passes where `decide` runs 9.
- A13, N14 | src/plugin/skills/comment-review/references/compact.md:13; src/plugin/skills/comment-review/references/compact.md:22; src/plugin/skills/comment-review/references/compact.md:42; src/plugin/skills/comment-review/references/compact.md:47; src/plugin/skills/comment-review/references/compact.md:56; src/plugin/skills/comment-review/references/compact.md:63; src/plugin/skills/comment-review/references/compact.md:87 | `compact.md` uses `<script>` and `<proof pages root>` placeholders where `SKILL.md` and every sibling reference use `<skill>/scripts/comment-review.py` and `<PROOF ROOT>`, requiring a special regex branch in `tests/gates/test_skill_commands.py:45-47`.
- D9, N13 | src/comment_review/flows/proof_views.py:3-5 | Module docstring calls unified `.diff` paragraph view files `DiffMark`, conflating `differences.unified` diff views with the `diff_mark` turn-answer command and retired `DiffMark` record.
- N17 | src/comment_review/reading/addresser.py:59-64 | Module docstring claims `prove_unchanged` reads from a git base ref and returns `UNPROVABLE`, whereas `src/comment_review/flows/prove_unchanged.py:3-5,87` compares working-tree vs draft files directly and emits `PROVEN`, `UNCHECKED`, or `FAIL`.
- N18 | docs/decision-log.md:7884; docs/decision-log.md:7889; docs/decision-log.md:7897-7898; docs/decision-log.md:7942; docs/plans/0.2.4-restore-desk-cli-backend.md:17; docs/plans/0.2.4-restore-desk-cli-backend.md:76 | Governing 0.2.4 plan and decision-log entries spell `Command.DIFF_MARK` (`"diff_mark"` in `src/comment_review/__main__.py:35`) as hyphenated `diff-mark` and refer to `diff_mark --change` as `--prose` at `docs/decision-log.md:7898`.
- I8 (sites src/comment_review/flows/proof_views.py:5; src/comment_review/flows/proof_views.py:166-182; src/comment_review/flows/proof_views.py:225-239) | src/comment_review/flows/proof_views.py:5; src/comment_review/flows/proof_views.py:166-182; src/comment_review/flows/proof_views.py:225-239 | `save_docket` and the `docket` fallback branch in `save_views` are unreachable in production after `--from-docket` was removed (`flows/stage.py:890` and `commands/proof.py:177` always pass a non-`None` `CopyTranscription`).
- I9 | src/comment_review/flows/proof_io.py:9; src/comment_review/flows/proof_io.py:125-135 | `decode_proof` has zero callers across `src/`, `scripts/`, and `tests/` after `stage close` switched from `MasterProof` to `decode_copy`.
- I10 | src/comment_review/exceptions.py:6; src/comment_review/exceptions.py:48-50 | `TOML_ERRORS` has zero callers anywhere in the repository (`exceptions.py:49` notes `"Nothing under src/ catches it"`).
- I11 | src/comment_review/desk/report.py:124-133 | `Event` union type alias in `desk/report.py` has zero imports or references anywhere in `src/`, `scripts/`, or `tests/`.
- I12 | src/comment_review/desk/proof/mark.py:185-187; src/comment_review/desk/proof/mark.py:548 | `Mark.needs_anchor` / `AddMark.needs_anchor` is unread by any runtime check in `src/` (`mark.py:185-186` notes `"No check reads it"`; referenced only by `tests/gates/test_mark_shape.py:147`).
- I13 | src/comment_review/results/compositor.py:19-20; src/comment_review/results/compositor.py:362-407 | `lossless` and `identity` in shipped `results/compositor.py` have zero production or `scripts/` callers (used only in `tests/`).
- I14 | src/comment_review/flows/fill.py:6; src/comment_review/flows/fill.py:338-355 | `marks_on` in shipped `flows/fill.py` has zero production or `scripts/` callers (imported only by `tests/gates/test_smoke_fixture.py:39`).
- I15 | src/comment_review/reading/context.py:30-32 | `compatible_contexts` in shipped `reading/context.py` has zero production or `scripts/` callers (used only in `tests/test_reading_context.py`).
- I16 | src/comment_review/reading/python/documentation.py:206-220 | `decode_documentation` in shipped `reading/python/documentation.py` has zero production or `scripts/` callers (`reading/python/__init__.py:52` calls `_decode_validated`; used only in `tests/reading/test_python.py`).

## Dropped

None.

## Group statuses

| Group | Status | Perspectives behind it | Not examined by |
| --- | --- | --- | --- |
| VG1 | demonstrated effect | workflow, architecture, domain, implementation, names | none |
| VG2.1 (runtime `Command.DIFF_MARK` `diff_mark` vs turn `Answer` domain type) | reliable boundary | workflow, architecture, domain, implementation, names | none |
| VG2.2 (`DiffMark` retirement in `docs/vocabulary.md:59`, `.diff` view misnomer in `proof_views.py:3-5`, and `diff-mark` plan/decision-log spelling) | demonstrated effect | domain, implementation, names | none |
| VG3 | demonstrated effect | architecture, domain, implementation, names | none |
| VG4 | demonstrated effect | domain, implementation, names | none |
| VG5 | demonstrated effect | workflow, architecture, domain, implementation, names | none |
| VG6 | demonstrated effect | workflow, architecture, domain, names | none |
| VG7 | demonstrated effect | workflow, architecture, implementation, names | none |
| VG8 | demonstrated effect | workflow, architecture, domain, names | none |
| VG9 | demonstrated effect | domain, names | none |
| VG10.1 (`withdraw` / `withdrawn` vs `--clear` across `mark`, `diff_mark`, `Place` escalation, and `Move` `Placement.WITHDRAWN`) | demonstrated effect | names | none |
| VG10.2 (`stet` reader placement refusal and `declined` matter approval vs `--only` omitted addresses) | reliable boundary | workflow, architecture, domain, implementation, names | none |
| VG11 | demonstrated effect | workflow, architecture, domain, implementation, names | none |
| VG12 | demonstrated effect | workflow, architecture, domain, implementation, names | none |
| VG13.1 (`original_binder.json` baseline scope vs `jacket.scope`/`close_stage`, and packet `BINDER` vs `vocabulary.toml:23`) | demonstrated effect | workflow, architecture, names | none |
| VG13.2 (`stage_binder` vs per-dispatch `received_binder` vs in-memory `absent=True` `Binder` verification) | reliable boundary | domain, implementation | none |
| VG14.1 (`is_open(move)` and `"not an open move"` denoting `UNDECIDED` vs `Placement.OPEN`) | demonstrated effect | names | none |
| VG14.2 (`OpenStage` run-stage lifecycle vs `Move` placement) | reliable boundary | workflow, architecture, domain, implementation, names | none |
| VG15 | demonstrated effect | workflow, implementation, names | none |
| VG16.1 (runtime separation across `reading.series.Kind`, `desk.stages.Kind`, and `flows.human.kind_of_query`) | reliable boundary | workflow, architecture, domain, implementation | none |
| VG16.2 (undeclared `Kind` polysemy contradicting `desk/stages.py:74-84` and `docs/vocabulary.md`) | demonstrated effect | architecture, domain, names | none |
| VG17 (`anchor`: verbatim code line `Paragraph.anchor`/`Mark.anchor` vs backticked symbol `AddMark` `claim.anchor`) | demonstrated effect | names | workflow, architecture, domain, implementation |

## Pattern statuses

| Entry | Status | Perspectives behind it | Not examined by |
| --- | --- | --- | --- |
| DP1 | demonstrated mismatch | architecture, implementation, names | workflow, domain |
| DP2 | demonstrated mismatch | workflow, architecture, domain, implementation, names | none |
| DP3 | demonstrated mismatch | architecture, domain, implementation, names | workflow |
| DP4.1 | sound match | workflow, architecture, domain, implementation, names | none |
| DP4.2 | demonstrated mismatch | workflow, architecture, domain | none |
| DP5 | demonstrated mismatch | workflow, architecture, domain, implementation, names | none |
| DP6 | demonstrated mismatch | workflow, architecture, domain, implementation, names | none |
| DP7 | demonstrated mismatch | workflow, architecture, domain, implementation, names | none |
| DP8 | demonstrated mismatch | workflow, architecture, domain, implementation, names | none |
| DP9 | demonstrated mismatch | workflow, architecture, domain, implementation, names | none |
| DP10 | demonstrated mismatch | workflow, architecture, domain, implementation, names | none |
| DP11.1 | sound match | workflow, architecture, domain, implementation | names |
| DP11.2 | demonstrated mismatch | workflow, architecture, domain, implementation | names |
| DP12.1 | sound match | workflow, architecture, domain, implementation, names | none |
| DP12.2 | demonstrated mismatch | workflow, architecture, implementation | domain, names |
| DP13.1 | sound match | workflow, architecture, domain, implementation, names | none |
| DP13.2 | demonstrated mismatch | workflow, architecture, domain, implementation | names |
| DP14.1 | sound match | workflow, architecture, implementation | domain, names |
| DP14.2 | demonstrated mismatch | workflow, architecture, domain, implementation, names | none |
| DP15.1 | sound match | architecture, domain, implementation, names | workflow |
| DP15.2 | demonstrated mismatch | architecture, implementation, names | workflow, domain |
| DP16 | demonstrated mismatch | architecture, implementation | workflow, domain, names |
| DP17 | demonstrated mismatch | implementation | workflow, architecture, domain, names |

## Pattern corrections

- **Corrections to `DP1` (`patterns.md:22-23`)**:
  - `flows` is *not* the sole importer of `machine`: `src/comment_review/desk/collator.py:59` imports `can_escape, read_raw` from `comment_review.machine.repo` and `src/comment_review/results/compositor.py:48` imports `write_raw` from `comment_review.machine.repo`, because `tests/test_areas.py:49-55` omitted `"machine"`, `"flows"`, `"commands"`, and `"concordance"` from `FORBIDDEN["binder" | "desk" | "docket" | "results"]` (`A6`, `P23`).
  - The `typing.Protocol` in `src/comment_review/flows/reading_context.py:21-38` is named `Imprinted` (not `HasReadingContext` / `CarriesImprints`), and the `typing.Protocol`s in `src/comment_review/flows/answers.py:43-54` are named `_SheetLike` and `_CopyLike` (not `_HasSheets`).
- **Additions to `DP3` and `DP14.2`**:
  - `flows/fill.py:113-148` and `flows/diff_mark.py:93-135` check only `CLAIM_FLAGS` while `Mark.read`/`Answer.read` ignore unowed wire fields (`P3`), and `Mark.read`, `Rewrite.read`, `RecastRuling.read`, and `commands/human.py:307-315` enforce incompatible raw-paragraph text invariants (`P2`).
  - `Stage.series` and `Stage.cap` act only as initial slot-seeding filters (`src/comment_review/flows/distribute.py`, `src/comment_review/flows/verify.py:502-512`) rather than admission guards on returned marks (`src/comment_review/flows/fill.py:483` appends any cue on a sheet's page), and `Stage.admits` is checked on `Mark`s (`flows/verify.py:707-747`) while omitted from turn `Answer` validation (`src/comment_review/flows/bus.py:347-366`) (`D5`, `P7`).
- **Correction to `DP7`**:
  - Because `src/comment_review/flows/chief_copy.py:722-782` (`_mark_for_place`) collapses multi-role `State.COMPOSED` places into a single `copy-chief` `PatchMark`/`CorrectMark`, `src/comment_review/flows/proof_views.py:70-82, 184-212` (`save_replay`) sees `< 2` proposing filings and writes zero `.diff3` files for multi-role Stage 5 compositions (`D1`, `I1`, `P1`).
- **Corrections to `DP10` (`patterns.md:125`)**:
  - `_verify_checkout_unchanged` (`src/comment_review/flows/stage.py:445-490`) does *not* run on `stage close` (`_close`, `flows/stage.py:819-910`) or on the first `stage open` before `original_binder.json` exists (`flows/stage.py:245`), and `_scoped_files` (`flows/stage.py:376-388`) walks directory targets with raw `walk_files` instead of `flows/gather.py:107-133`'s source/freeform registry predicate (`W1`, `A4`, `P10`).
- **Splits and newly added entries** (written in full to `patterns.md`):
  - `DP4` split into `DP4.1` (single-round in-memory `Fold` Unit of Work, `sound match`: `I17`, `N22`, `W15`) and `DP4.2` (cross-invocation incremental `disposition` persistence and multi-artifact CLI commits, `demonstrated mismatch`: `P1`, `P5`, `P15`).
  - `DP11` split into `DP11.1` (disjoint file-partitioned sharding of edit copies, arrival pages, and turn slots, `sound match`: `W17`) and `DP11.2` (turn-shard batch file lifecycle and `ROLE=PATH` shard-answer gather, `demonstrated mismatch`: `P15`, `P16`).
  - `DP12` split into `DP12.1` (read-path language registry, cue addressing, dual-page redaction, and `Imprint` admission, `sound match`: `W16`, `D17`, `N20`, `N21`, `N24`) and `DP12.2` (per-language comment-delimiter and scanner isolation between `reading/` and `desk/`, `demonstrated mismatch`: `P19`).
  - `DP13` split into `DP13.1` (single-door transactional page drafting in `revise.pull` and `prove_unchanged`, `sound match`: `W13`, `W14`, `A16`, `D16`, `I21`, `N19`, `N25`; checker verified `docs/design/results/README.md:156-172` already marks `{cue -> anchor}` provisional `"The code does not do this yet"`) and `DP13.2` (set-proof directory bundle assembly, sidecar placement, and `Schedule.role`/`Pulled.set_by` carryover, `demonstrated mismatch`: `P13`, `P25`, isolated `I8`).
  - `DP14` split into `DP14.1` (two-tier subagent tool-permission partition and pre-write read-only Proofreader gate, `sound match`: `A18`, `I20`) and `DP14.2` (stage packet workspaces, Stage 6 actor configuration, stage deal enforcement, and prompt-scripted freeform/worktree orchestration, `demonstrated mismatch`: `P7`, `P8`, `P9`, `P11`, `P12`, `P14`, `P33`).
  - `DP15` split into `DP15.1` (self-firing negative-witness gate structure, lane-based gate placement, and `scripts/release.py` assembly, `sound match`: `A16`, `A18`, `D12`, `I21`) and `DP15.2` (gate oracle scope completeness in `test_areas.py`, `test_tables_name_the_rows.py`, and `check_vocabulary.py`, `demonstrated mismatch`: `P3`, `P23`, `P32`).
  - `DP17` added (competing structural prose-paragraph wrap-folding implementations in `reading/prose.py:100-266` vs `desk/evaluate/passes.py:520-626`, `demonstrated mismatch`: `P19`).

## Synthesis

Across the reviewed `0.2.4` scope, the system is organized as a multi-stage editorial pipeline driven by an LLM coordinator (`SKILL.md`) over a Python backend (`src/comment_review/`) partitioned into a read end (`reading`, `binder`), a middle (`desk`), a write end (`docket`, `results`), filesystem/git adapters (`machine`), orchestration (`flows`), and CLI subcommands (`commands`). Several foundational subsystems are cleanly designed and well-guarded: read-path `LanguageRegistry` / `ReaderBinding` lexing, flat ordinal cue addressing, and `(sha, language, reader)` `Imprint` verification (`DP12.1`); disjoint file-shard partitioning across Stage 4 copies, out-of-scope move arrival pages, and turn slots (`DP11.1`, `W17`); single-round in-memory `Fold` rollback (`DP4.1`, `I17`) including mutual `withdraw` escalation/retraction (`W15`); single-door transactional page drafting in `revise.pull` -> `proof_setter.run` with `assert_addresses_held` rollback and `prove_unchanged` token/newline preservation (`DP13.1`, `W13`, `I21`); `replay`'s scoped detached worktree and cumulative `imprimatur.json` (`W14`, `A15`, `D16`); and the read-only pre-write Proofreader gate (`DP14.1`, `A18`).

Where the machinery acts like a Rube Goldberg machine rather than a cohesive system is at the **joints added or stretched during the 0.2.4 restoration** -- places where post-merge or multi-stage state was forced through narrower pre-merge, single-shot, or reader-only contracts, or where ownership split between Python flows, thin CLI modules, and LLM prompt prose:

1. **The Stage 5 -> Stage 6/7/8 boundary (`P1`, `P24`, `P25`, `DP7`, `DP8`)**: To seal `MasterProof` inside Stage 5 (`Process: #435`) without persisting `Docket`, `flows/chief_copy.py` reverse-compiles converged multi-role outcomes back into single-reviewer `EditCopy(role="copy-chief")` `Mark`s. Because `Mark` and provisional single-`Mark` `MoveMark` enforce single-role pre-merge substring/word-retention invariants, destination word edits or re-wraps on agreed moves silently drop or narrow `MoveMark` (breaking Stage 7a `lost` and Stage 7b `--only` move atomicity), multi-role compositions collapse to one mark (erasing `.diff3` views in `save_replay`), `_verify_round_trip` bypasses `EditCopy.deserialize` wire checks, and downstream hops re-run `admit` + 9-pass `Fold` repeatedly (`P1`). Meanwhile `proof` / `Closed.proof`, `MasterProof.returned` (dead), `chief_copy.dispatched`, `docs/the-turn.md:586-590` (`P24`), and `Schedule.role` -> `Pulled.set_by` (`P25`, plus isolated `save_docket` `I8`) still carry half-migrated contracts and dead plumbing from before `Process: #435`.
2. **Incremental Stage 5 CLI loops, payload/row contracts, and human pause/resume (`P2`, `P3`, `P4`, `P5`, `P15`, `P16`, `P17`, `P18`, `DP2`, `DP3`, `DP4.2`, `DP9`, `DP11.2`, `DP16`)**: Moving agents exclusively onto CLI writers (`Process: #434`) shifted `disposition` from a single batch fold to chained single-ruling commits over `ruling<k>.json`, while `_on_dispositions` still mutates and validates against post-disposition `Place.state` / `Move.placement` and per-call `applied` rulings (`P5`), locking out revisions to earlier incremental rulings and bypassing `f`-place matter checks on prior incremental recasts. Replacement-paragraph text invariants (`""` deletion, whitespace-only rejection, code-anchor exclusion) lack a shared contract across `Mark`, `Rewrite`, `RecastRuling`, and `commands/human.py` (`P2`), while per-row allowed-field and subtype dispatch split between `desk` and `flows/` silently drops `--change`/`--raw-text` on non-rewriting instructions (`P3`). `HumanQuery` / `human.toml` flattens role questions, collapsed multi-role `code concern`s, and `f`-place matter approvals into one untagged 4-string record (`P4`), losing sibling code-concern answers on single-copy `check` or sequential withdrawal and colliding prior `f`-place approvals with turn questions. At the CLI layer, Stage 5 output persistence and shard/reopen cleanup (`P15`), `ROLE=PATH` turn-answer loading (`P16`), `@path` expansion (`P17`), and exit-`1`/`2` stream routing (`P18`) are duplicated or inconsistent across `commands/`.
3. **Stage topology contracts, actor identity, and baseline/worktree/set-proof lifecycles (`P6`, `P7`, `P8`, `P10`, `P11`, `P12`, `P13`, `DP5`, `DP10`, `DP13.2`)**: `stage_of` and `Fold` treat `f`-series places as covered by `downstream_readers` even though `handed()` excludes `f` from `4c` (`P6`), intra-stage `Stage.series`/`Stage.cap`/`Stage.admits` rules leave unseeded `mark` placements and Stage 5 turn answers unguarded (`P7`), and closed 4-role `Role` forces Stage 6 `compact` to impersonate `block-context` (`P8`). Run baseline and worktree ownership is split across `gather._walk` vs `stage._scoped_files` (aborting `stage open 4c` on any scoped directory containing a `README.md` or `.toml`) and `close_stage` (which skips `_verify_checkout_unchanged`, `P10`), `snapshot_manuscript` + `write.md` Step 2 (which overlays run-start dirty tracked files onto a live `git stash create` worktree, clobbering allowed mid-run out-of-scope edits, `P11`), and unowned `root<stage>` git worktrees pinned by `_views_through_stage` and left to manual prompt cleanup (`P12`). Set-proof directories (`proof_<stage>/`, `proof/`, `accepted/`, and live `root<stage>`) co-locate `imprimatur.json` and `.diff`/`.diff3` sidecars inside repository file trees without a shared cumulative builder (`P13`), breaking `prove_unchanged` on multi-stage `proof_<stage>/` docstring/`f0` edits and forcing heuristic filtering in `lost.py`.
4. **Parallel unintegrated freeform pipeline, `FREEFORM DIR` scratch overloading, text/lexical duplication, and guard/vocabulary drift (`P9`, `P14`, `P19`, `P20`, `P21`, `P22`, `P23`, `P26`-`P33`, `DP1`, `DP6`, `DP12.2`, `DP14.2`, `DP15.2`, `DP17`)**: Freeform files bypass CLI container writers (`findings.json`, `decided_<stage>.json`), per-stage set-proof rollback, `lost` relocation tracking, and freeform-only `prove_unchanged` (`P9`), while `FREEFORM DIR` is overloaded as every reader-backed dispatch's scratch folder (`P14`). Inside `desk` and `differences`, `passes.py` near-copies `reading/comment.py` and `reading/prose.py` (`P19`, causing single-line `*/` bug `C1` and diverging prose folding from `lost`), `differences.diff3` omits the line-termination normalization `differences.compose` enforces (`P20`), `_unify_wraps` hardcodes `_WRAP_WIDTH = 88` divorced from Stage 1's style-sheet `width` (`P21`), and wrap unification runs only on whole-paragraph cross-role sides in `_from_sides` (`P22`). Finally, incomplete gate scopes in `tests/test_areas.py` (`P23`), `test_tables_name_the_rows.py` (`P3`), and `scripts/check_vocabulary.py` (`P32`) allowed direct `machine` I/O in `desk`/`results` and extensive field/action/baseline/vocabulary inversions (`P26`-`P33`) to land with green checks.

## Questions

1. **Single-`Mark` `MoveMark` vs composite/two-part move representation on `EditCopy(role="copy-chief")` (`P1`, `DP7`, `DP8`)**: `docs/the-mark.md:165-182` marks single-`Mark` `move` provisional and names `"any destination whose text one mark cannot state"` as the trigger for `TODO/move-is-a-composite-mark.md`, while `Process: #435` requires `EditCopy(role="copy-chief")` as Stage 5's closing artifact. Whether `0.2.4` should keep single-role `Mark` rules (decomposing destination-edited moves into an unedited-arrival `MoveMark` plus composable destination `PatchMark`s) or widen the chief-copy move representation requires a scope ruling from Roy against `docs/plans/0.2.4-restore-desk-cli-backend.md` and `TODO/move-is-a-composite-mark.md`.
2. **Stage 6 `compact` / `condenser` and `copy-chief` actor representation (`P8`, `P32`, `VG6`)**: `docs/vocabulary.md:152-160` states `"The copy chief becomes its own agent file"` and forbids adding `copy chief` to `vocabulary.toml` until then, whereas `docs/the-turn.md:86` and `vocabulary.toml:50` define `copy chief` as a non-dispatched seat of `task-agent`, and `SKILL.md:317` aliases Stage 6 `compact` to `6=block-context`. Settling whether `desk.stages.Role` should remain limited to the four Stage 4 roles (paired with a wider `CopyHolder` / `StageActor` enum) or include `compact` directly requires Roy's ruling reconciling `docs/vocabulary.md:152-160` with `docs/the-turn.md:86`.
3. **`jacket.json` `FORMAT = 1` wire key `"closed": {"proof": ...}` (`P24`, `VG1`)**: Settling whether `flows/jacket.py` should retain JSON wire key `"proof"` for `FORMAT = 1` run-directory compatibility (updating Python identifiers, docstrings, and `docs/the-turn.md:586-590` to `chief_copy`) or bump `FORMAT = 2` to rename the wire key to `"chief"` requires confirming whether pre-existing `0.2.4-beta` run directories must remain readable.
(Note: Collator Question 4 on `{cue -> anchor}` in `assert_addresses_held` / `prove_unchanged` was settled by checker read of `docs/design/results/README.md:156-172`, which already explicitly marks Section 4 provisional under `"## 6. What is provisional: The code does not do this yet... This section describes the ruling in Process: #104 rather than the tree"`.)
