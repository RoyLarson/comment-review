# Fix ideas

- Run record: [run-record.md](./run-record.md)

## P1
- C3 | In `src/comment_review/flows/chief_copy.py`, keep the `MoveMark` with an unedited arrival `raw_text` plus a composable destination `PatchMark`/`DropMark` (or fail `CannotTranscribe` rather than dropping an agreed move), and preserve full moved sentence attribution for `lost`.
- C4 | Deserialize `chief.serialize()` in `_verify_round_trip` before running `admit`, require `filled(quoted)` (and `replacement == ""` or `filled(replacement)`) in `_widen_to_unique`/`_edit_mark`, and enforce `_change_problems` on `Rewrite` and `RecastRuling`.
- W2 | In `flows/chief_copy.py`, keep `MoveMark` with an unedited arrival `raw_text` (or destination-edited `PatchMark`/`DropMark` composable over `MoveMark.raw_text`) rather than dropping `MoveMark` when moved words change, check `dest_place.disposition` alongside `move.disposition` and `origin_place.disposition` when choosing `mover_mark`, and deserialize `chief.serialize()` via `EditCopy.deserialize` inside `_verify_round_trip` (plus enforce `_change_problems` on `Rewrite` and `RecastRuling`).
- A1 | Separate Stage 5's persisted post-merge stage settlement record (or enrich the copy-chief closing container with explicit settled place texts and intact two-end agreed move provenance, validated through `deserialize()` in `_verify_round_trip`) from pre-fold single-reviewer substring-quoting `Mark` constraints, so agreed moves with edited prose never degrade into unlinked marks (`C3`), wire round-tripping is proven before `collate`/`turn`/`disposition` exit `0` (`C4`), and `transcribe_copy` does not need to re-run 9-pass multi-role `Fold` reduction up to 8 times per stage.
- D1 | Allow `MoveMark` (or a composite/two-part chief-copy move mark per `TODO/move-is-a-composite-mark.md`) on `EditCopy(role="copy-chief")` to decouple move provenance (`origin -> destination` and original moved sentences for `lost` and `--only` atomicity) from post-move destination edits/recasts, preserve contributing role sides (or side metadata) for multi-role composed places so `proof_views.save_replay` renders `.diff3` views, and run `EditCopy.deserialize("<chief>", chief.serialize())` inside `_verify_round_trip`.
- I1 | Give `EditCopy(role="copy-chief")` (or `MoveMark` on a chief copy) an explicit settled-end representation -- or always decompose an edited agreed move into an unedited-snippet `MoveMark` (preserving full moved sentence attribution for `lost` and two-end `--only` linking for `transcribe`) plus direct end-setting marks without dropping `MoveMark`; deserialize `chief.serialize()` inside `_verify_round_trip` before calling `admit`; and persist per-role sides (or write `.diff3` at Stage 5 close from `MasterProof.places` where `len(place.sides) >= 2`) so `proof_<stage>/`, `root<stage>/`, and `proof/` actually emit `.diff3` views for multi-role compositions.

## P2
- C2 | In `src/comment_review/commands/human.py`, remove `("--recast-prose", args.recast_prose)` from the non-empty/non-whitespace check loop while keeping `--question` and `--reason` checked.
- W3 | Allow empty `--recast-prose ""` in `commands/human.py` (alongside the `HumanQuery`/`HumanAnswer` and `corrections_in_rulings` fixes in `P4` and `P5`).
- A8 | Centralize pre-validation `@path` expansion and paragraph-empty rules in `flows/` so `commands/human.py` allows empty `--recast-prose ""` (`C2`).
- D2 | Extract one shared raw-paragraph text validator (enforcing surrogate checks, anchor-line exclusion, and whitespace-only rejection while taking an explicit `allow_empty: bool` parameter) used by `Mark.read`, `Rewrite.read`, and `RecastRuling.read`; allow `commands/human.py` `--recast-prose ""` (skipping the `not value.strip()` check for `--recast-prose`); and allow a turn `drop` answer (or empty `change` on turn deletion).
- I4 | Share `_change_problems` (`EMPTY_PATCH` and anchor-line contamination) across `Amendment`, `Rewrite`, and `RecastRuling`, allowing `""` only where `may_empty` / `RecastRuling` drops whole.

## P3
- C9 | Check `kind = answer_type(instruction)` in `src/comment_review/flows/diff_mark.py:_build_entry` and return a refusal when `change is not None` and `not kind.owes_change`.
- A9 | Move question-dependent claim/change admissibility (`owes_change` and `(Question.ESCALATION, "agree")` -> `("side",)`) onto `ANSWERS` / `Answer` class metadata queried by `flows/diff_mark.py` (`C9`), and widen `test_tables_name_the_rows.py` to AST-check subclass `isinstance` and string row literals outside `TABLES`.
- D2 | Refuse `--change` / `--raw-text` / `--cite` on `mark` and `diff_mark` instructions whose types do not owe or accept them.
- I4 | Check `not kind.owes_change` (and `--raw-text` when `not row.carries_raw_text`) in `flows/fill.py:build_entry` and `flows/diff_mark.py:_build_entry`; move question-specific `claim_all` onto `ANSWERS` rows so `AgreeAnswer.read` and `flows/diff_mark.py` read one declaration; and extend `test_tables_name_the_rows.py` or `DispositionRow` so `RecastRuling` rules are not hand-branched in `flows/bus.py`.

## P4
- C6 | In `src/comment_review/commands/human.py`, when `args.from_answers` is given, use `--from-proof` only for `read_froms` (or filter `queries_in_proof` against `existing` answers so already-approved prompts on `proof` do not collide with live turn prompts).
- W3 | Tag `HumanAnswer` / `HumanQuery` (or record collapsed code concerns under `role = "copy-chief"` in `commands/human.py` when `--role` is omitted and `chosen.code_concern` is `True`) so sibling `check --human` and post-withdrawal `collate --human`/`turn --human` still match; and filter `queries_in_proof` against `existing` answers (or use `--from-proof` only for `read_from` when `--from-answers` is passed).
- A8 | Move live pending-query discovery into `flows/`, filtering already-approved `proof` matter prompts when `--from-answers` is passed (`C6`).
- D3 | Persist an explicit `kind` discriminator (`"question"`, `"code_concern"`, `"matter_approval"`) in `human.toml` `[[answer]]` and on `HumanQuery`/`HumanAnswer` instead of sniffing `_is_matter_approval(question)` substrings or requiring sibling `code_concern` queries to remain simultaneously unwithdrawn in `queries`; match `kind == "code_concern"` answers by `at` even when one role runs `check --edit-copy` alone or withdraws first; and filter `queries_in_proof` against existing `human.toml` matter approvals (or read only `proof.read_from` when `--from-answers` is passed).
- I5 | Pass `existing` human answers when filtering proof queries in `commands/human.py` (`C6`).
- N4 | Split `HumanQuery` (`flows/human.py`) into `HumanPrompt` (or union `HumanQuery | MatterApproval`), rename `queries_in_copies_and_matter` / `queries_in_proof` / `kind_of_query` to `prompts_in_*` / `kind_of_prompt` (excluding already-approved historical matter changes on `MasterProof`), and emit distinct console guidance on `AsksTheHuman` for a `matter approval` (`"ask it, record the answer in human.toml, and re-run with --human"`) vs a role `query` (`"ask it, record the answer in human.toml, and send it back to <role>"`).

## P5
- C8 | In `src/comment_review/flows/bus.py:_on_dispositions`, evaluate rule admissibility against pre-disposition place/move state so an earlier incremental `taken_in` or placement ruling on an unclosed proof can be replaced, and pass all active `place.disposition` rulings to `corrections_in_rulings`.
- W3 | Pass all active `place.disposition` rulings on `places` to `corrections_in_rulings` in `flows/bus.py`.
- W4 | Re-evaluate `_on_dispositions` from pre-disposition `marks_pass`/`answers_pass` state (reconstructing `places` from `proof.edit_copies` + recorded `place.answers` + merged `{prior_dispositions | new_disposition}`, or keeping pre-disposition `filed` and open-move eligibility intact until stage close) so intermediate `ruling<k>.json` files allow revising any earlier chief ruling or move placement.
- A9 | Evaluate incremental dispositions in `flows/bus.py` against pre-disposition place/move state while checking `corrections_in_rulings` across all active `place.disposition` rulings (`C8`).
- D4 | In `_on_dispositions` (and `placement_pass`), derive pre-disposition `Place` and `Move` states from `edit_copies` + `answers` before validating and applying the combined map of prior + new dispositions (allowing an incremental ruling on an unclosed proof to replace an earlier incremental ruling at that slot), and run `corrections_in_rulings` over all active `Place.disposition` entries on the proof rather than only `applied`.

## P6
- C7 | Default `row.series` in `src/comment_review/flows/stage.py:stage_of` to `set(ADDRESSED) - {COVERS}` and exclude `COVERS`-series places/move ends from `downstream_readers` auto-settlement.
- W5 | Exclude `COVERS` (`f`) from default `row.series` in `flows/stage.py:stage_of` (`set(ADDRESSED) - {COVERS}`) and suppress `downstream_readers` auto-settlement in `passes._settled_single_side` and `move.placement_pass` whenever a place or move end is in the `f` series.
- A7 | Compute `downstream_readers` in `stage_of` over `set(ADDRESSED) - {COVERS}` while excluding `COVERS` places from lone-proposer auto-settlement (`C7`).
- D5 | Replace `MasterProof.downstream_readers: bool` with the downstream multi-role covered series set (excluding `COVERS` `"f"`, and defaulting `row.series` in `stage_of` to `set(ADDRESSED) - {COVERS}` so `f`-series edits/moves never auto-settle without `copy-chief` review).

## P7
- D5 | Check `stage.series` and `stage.cap` on placed/admitted marks when `stage.series` or `stage.cap` is non-empty (distinguishing empty intervals within allowed series when `cap == 0` from places excluded by `stage.series` or `stage.cap`), and propagate `admits` into turn `Slot` / `_on_answers` validation.

## P8
- A7 | Distinguish `EditorialRole` (the 4 Stage 4 perspectives) from copy-holding `Actor` / `StageRole` (`ROLES | {"compact", "copy-chief"}`) so Stage 6 records `role="compact"`, `EditCopy.deserialize` validates `role` against the closed actor set, and `docs/vocabulary.md` aligns with `vocabulary.toml:50`.
- D5 | Add an explicit actor/role representation covering `compact` (`condenser`) and `copy-chief` without aliasing Stage 6 to `block-context`.
- N5 | Introduce a `compact` (or `condenser`) role member or separate `Actor` / `CopyHolder` enum (`ROLES | {"compact", "copy-chief"}`) so Stage 6 topology (`--stage 6=compact`) and `6_compact_1.json` record `"role": "compact"` instead of `"block-context"`; update `EditCopy.role` docstring to `"copy holder (`Role`, `compact`, or `copy-chief`)"`; and update `vocabulary.toml:53` (`reviewer`) so it describes a dispatched Stage 4 editorial role agent rather than claiming flags and keys spell `reviewer` (while updating `docs/vocabulary.md:152-160` to match `docs/the-turn.md:86` on `copy chief` as a task-agent seat).

## P9
- W6 | Add a CLI validator/writer for freeform `findings.json` and `decided_<stage>.json` (unifying `"sources"`), snapshot per-stage freeform drafts so `stage reopen` rolls back cleanly, teach `lost --jacket` to read paired relocations from `decided_<stage>.json` (and page-to-freeform `drop`/`add` pairs), and allow `prove_unchanged` to omit `--imprimatur` when proving freeform-only selections.
- A2 | Provide CLI validation/recording subcommands for freeform findings and stage decisions (aligning `"sources"` and code-concern tracking) and move temporary freeform validation worktree creation into a CLI command.
- D7 | Add a validating CLI writer/checker for freeform `findings.json` and `decided_<stage>.json` (unifying `"sources"`).

## P10
- W1 | Share one scope-admission predicate between `flows.gather._walk` and `flows.stage._scoped_files` (filtering walked directory entries to `INSTALLED_REGISTRY.for_path(p) is not None or INSTALLED_REGISTRY.is_freeform(p)`, while keeping explicitly named file paths checked), and run `_verify_checkout_unchanged` consistently once `original_binder.json` exists.
- A2 | Preserve freeform baseline paths across `_load_original_baseline` fallbacks rather than returning `set()`.
- A4 | Run `_verify_checkout_unchanged` (plus `_verify_unseen` for newly touched out-of-scope pages) inside `close_stage` before writing `proof_<stage>/` and sealing `jacket.json`.

## P11
- W7 | In `references/write.md` Step 2, populate `<run-dir>/build` from the current working tree (`git stash create` plus copying current `git ls-files --others --exclude-standard` untracked files from `<repo>`, without overlaying Stage-4a `<run-dir>/manuscript/` or `manuscript-deleted.json`), since `_verify_checkout_unchanged` and `prove_unchanged` already proved in-scope files in `<repo>` unchanged from run start.
- A2 | Move temporary validation worktree creation into a CLI command (or restrict `write.md` Step 2's overlay onto a `git stash create` worktree to untracked manuscript files only, never dirty tracked run-start files).

## P12
- W8 | Persist per-stage view data at `stage close` so `root<prev>` can be removed immediately on `stage close`, and add a `stage clean --jacket` CLI command for deterministic worktree cleanup.
- A4 | Add a CLI worktree/run cleanup subcommand (`stage clean` or automatic `root<prev>` teardown once cumulative view inputs are persisted at `stage close`) and stop requiring live `root<prev>` worktrees in `_views_through_stage`.

## P13
- C5 | In `src/comment_review/flows/stage.py:_close`, accumulate `documented` cues across `_chain(rows, stage)` for `drafted_paths` before calling `imprimatur.save(target_dir, ...)`.
- W11 | Filter `imprimatur.NAME` and `.diff`/`.diff3` view files explicitly in `flows/lost.py` (or iterate only over drafted schedules plus freeform draft paths) rather than `overlay.rglob("*")` + `(repo / rel).is_file()`.
- A3 | Separate drafted repo pages from sidecar metadata (`<out>/pages/<rel>` vs `<out>/imprimatur.json` and `<out>/views/<rel>.diff*`, or keep sidecars outside `<out>` and out of `<run-dir>/root<stage>`), extract one shared flow helper used by both `stage close` and `replay` to write cumulative `imprimatur.json` + views (`C5`), and have `lost` and Stage 7b enumerate drafted pages from `imprimatur.json` rather than globbing `overlay.rglob("*")`.
- D6 | Accumulate `documented` cues across `_chain(rows, stage)` for `drafted_paths` when writing `<run-dir>/proof_<stage>/imprimatur.json` in `flows/stage.py:_close`; store sidecars (`imprimatur.json`, `.diff`, `.diff3`) under a dedicated metadata subdirectory (or drive `lost.py` from an explicit drafted-files manifest instead of `overlay.rglob("*")` + `(repo / rel).is_file()`), and keep `.diff`/`.diff3` views out of the live git worktree `<run-dir>/root<stage>`.
- I6 | Store `imprimatur.json` and `.diff`/`.diff3` views under a dedicated metadata subdirectory (or skip sidecars explicitly in `lost.py` and `gather` rather than writing `.diff` files into `root<stage>` worktrees or relying on `(repo / rel).is_file()`).

## P14
- A2 | Separate general `@path` scratch directories (`SCRATCH DIR`) from `FREEFORM DIR`.
- I6 | Hand Stage 4 and Turn dispatches a dedicated `SCRATCH DIR` (e.g. `<run-dir>/scratch/<stage>_<role>_<n>`, matching Stage 6's `compact.md`) for `@path` `.txt` files and `proof --copy` previews so `FREEFORM DIR` holds only `<FREEFORM DIR>/<path>` freeform copies and `findings.json`.
- N8 | Rename packet key `FREEFORM DIR` to `WORK DIR` or `SCRATCH DIR` (matching Stage 6's `<scratch-dir>` in `compact.md:18`), placing any actual freeform file copies in a `freeform/` subdirectory inside it; and qualify `set pages` vs `freeform drafts` consistently in `commands/proof.py` and `commands/lost.py`.

## P15
- C10 | In `src/comment_review/commands/report.py:save_next_batch` (and `stage reopen`), unlink any existing `{base.stem}_{role}_{idx}{base.suffix}` shard files (and `base` when `not batch`) so stale shard batches cannot survive a re-collate or `stage reopen`.
- W8 | In `commands/report.py:save_next_batch` and `flows/stage.py:_discard`, unlink any pre-existing `<stage>_batch*` (including per-role shard files), `<stage>_proof*`, and `<stage>_chief.json` artifacts before writing or reopening.
- A8 | Move Stage 5 artifact commit persistence (`write_chief_copy` + `save_proof` + `save_next_batch` with stale shard cleanup, `C10`) into `flows/` and clean Stage 5 artifacts in `flows/stage.py:_discard`.

## P16
- A8 | Move shard-answer loading and disjoint-key merging into `flows/`.
- I5 | Rename `flows/proof_io.py:load_answers` to `load_human_answers` (and `flows/human.py:read_answers` to `read_human_answers`), and add one shared `load_turn_answers(specs, ...)` helper in `flows/answers.py` / `flows/proof_io.py` used by `commands/turn.py`, `commands/human.py`, `commands/check.py`, and `flows/diff_mark.py` (ignoring untouched `instruction: None` entries during shard-overlap checks).

## P17
- A8 | Apply uniform pre-validation `@path` expansion across CLI authoring gateways in `flows/` / `commands/`.
- I7 | Restrict `expand_args` in every CLI command solely to content/prose value flags (never filesystem `Path` flags such as `--edit-copy`, `--sent`, `--answers`, `--repo`) and always run `expand_args` before semantic validation.

## P18
- I7 | Standardize exit-`2` (`UNREADABLE`/usage) diagnostics on `stderr` via `report.refused(...)` and classify `EditCopy.deserialize` (`parse_copy`) failures consistently as exit `1` (`BROKEN`) across `proof.py`, `lost.py`, `gather.py`, `stage.py`, and `addresses.py`.

## P19
- C1 | In `src/comment_review/desk/evaluate/passes.py:_delimited_body`, slice `body[-1][:closing]` (and compute `last`) before slicing `body[0][len(indent + op):]`.
- W9 | Fix `C1`'s single-line `*/` slice order in `_delimited_body` (or delegate delimiter stripping to `reading.comment`).
- A5 | Extend `reading.comment` (`Fragment` / `comment_form`) to expose each fragment's parsed delimiter key and marker-stripped body lines directly (and move optional `comment_scanner` dispatch onto `ReaderBinding` in `reading/readers.py`), deleting `_scanned_delimiter`, `_literal_delimiter`, `_delimited_body` (`C1`), `_line_comment_body`, and the `"rust-lexical"` import/branch from `desk/evaluate/passes.py`.
- I3 | Extract language-scanner lookup out of `reading/comment.py` and `desk/evaluate/passes.py` onto `ReaderBinding` (`reading/readers.py`), reuse `Comment` / `Fragment` delimiter stripping from `reading/comment.py` instead of re-stripping raw text in `passes.py` (eliminating `C1` at its root), and unify structural prose-run / fence / doctest / list folding in `reading/prose.py` so `_wrap_key` and `lost` share one paragraph-folding implementation.

## P20
- D10 | Normalize `base` and `sides` through `_terminated` in `src/comment_review/flows/proof_views.py:_render_diff3` before calling `differences.diff3`.
- I2 | Normalize line breaks and unterminated final lines inside `differences.diff3` itself (matching `differences.compose` at `differences.py:209-218`) so both `flows/bus.py` and `flows/proof_views.py` render valid conflict markers without caller-specific `_terminated` shims.

## P21
- W9 | Thread an optional `wrap_width` (from topology/jacket or style-sheet metadata, defaulting to 88 only when unset) into `decide` / `_unify_wraps`.
- I2 | Thread an optional `wrap_width` into `decide`/`_unify_wraps` (or prefer narrower wraps when no width is configured).
- N16 | Rename `_WRAP_WIDTH` in `src/comment_review/desk/evaluate/passes.py:519` to `_DEFAULT_WRAP_TIEBREAKER_COLUMNS` (or thread the repo's Stage 1 style-sheet width into wrap representative selection).

## P22
- I2 | Apply wrap normalization consistently across composition boundaries (`composed_side`, `flows/answers.py:_one_answer`, and `_from_sides`) before `compose`.

## P23
- A6 | Expand `FORBIDDEN` in `tests/test_areas.py` to match `.claude/rules/design.md:36-46` across all areas (`binder`, `desk`, `docket`, `results`, `reading`, `concordance`, `machine`, and `commands` -- forbidding `machine`, `flows`, `commands`, and `concordance` outside `flows`), inject a line-reader callable into `desk.collator` from `flows`, move `write_raw` out of `results.compositor.draft` into `flows.proof_setter`, and replace `results/compositor.py`'s `binder.page.Page` import with a reader-side `Protocol` to empty `KNOWN`.

## P24
- W12 | Update `docs/the-turn.md:586-587` to describe `stage close --chief` checking `chief_copy.dispatched == entry.dispatched`.
- A12 | Update `docs/the-turn.md:586-590` (and `flows/jacket.py:82-92` docstrings) to describe `stage close --chief` verifying `EditCopy(role="copy-chief")` and `chief_copy.dispatched == entry.dispatched`.
- D7 | Align `docs/the-turn.md:586-590`, `flows/jacket.py` (`Closed`), `MasterProof`, and `chief_copy.py` (either populate `chief.dispatched = proof.returned` or retire redundant `MasterProof.returned`).
- I8 | Remove `CopiesReturned.returned` and `MasterProof.returned` (or stop writing `"returned"` while tolerating legacy wire keys if needed).
- N1 | Qualify the four `proof` artifacts distinctly across code, docs, and prompts: use `master_proof` (`--master-proof` or explicit `"master proof"` in help/messages and `<closed-master-proof>` in `SKILL.md`) for `MasterProof` JSON; rename or alias `Closed.proof` in Python/docstrings and `docs/the-turn.md:570-614` to `chief_copy` / `"closed chief copy"` (fixing `docs/the-turn.md:586-587` to say `dispatched` on the chief copy rather than `returned` on the proof, bumping `jacket.json` `FORMAT` if the JSON key `"proof"` is also renamed to `"chief"`); rename `PROOF ROOT` to `STAGE ROOT` (matching `<stage-root>` in `SKILL.md:32` and `stage_root` in `flows/stage.py:855`, since at Stage `4a` it is the untouched checkout); and reserve `set proof` / `SET PROOF DIR` for compositor-set output directories (`proof_<stage>/`, `proof/`, `accepted/`).

## P25
- A10 | Remove `Schedule.role`, `Pulled.set_by`, and `flows/revise.py:_set_by` (alongside their orphaned docstrings and unit tests), keeping `Docket` and `Pulled` focused on alterations, root path, refusals, and `documented` cues.
- I8 | Remove `Schedule.role`, `Pulled.set_by`, and `flows/revise.py:_set_by`.

## P26
- N2 | Separate pre-edit, post-edit, substring, and stripped-prose names: use `stripped_text` (or `prose_text`) on `Paragraph.text` so `raw_text` vs `text` cannot invert between `Paragraph` and `Place`/`Alteration`; on `Slot`, rename composed candidate `raw_text` to `composed_text` (keeping `base` for pre-edit text); on CLI flags, align `disposition --prose` / `human --recast-prose` with `--change` (or `--raw-paragraph`) so whole delimiter-bearing raw paragraphs share one term and validation helper across `Mark`, `Rewrite`, and `RecastRuling`; and when `MoveMark` / `AddMark` wire shape is revisited (`TODO/move-is-a-composite-mark.md`), separate `snippet` from destination `after_raw_text`.

## P27
- N7 | Rename `add`'s claim key / CLI flag from `anchor` / `--anchor` to `target` / `--target` or `symbol` / `--symbol` (matching `AddMark.named_anchor`, e.g. `--named-anchor`), or if `claim.anchor` stays locked by `docs/the-mark.md`, fix `reviewer-brief.md:280-281` to say `"naming that declaration in backticks (e.g. `compute_rates`)"` instead of `"naming that line of code in backticks"`, and fix `flows/chief_copy.py:_anchor_token` to extract the declared identifier after `def`/`class`/`fn`/`struct`/`enum` rather than `cleaned.split()[0]` (`` `def` ``).

## P28
- D11 | Update `src/comment_review/desk/proof/disposition.py:234-235` (and consider supporting/migrating wire key `"ruling"`) so diagnostics name the chief's ruling consistently.
- N3 | Align each actor's action noun with its wire key and loader function: rename `flows/proof_io.py:load_answers` to `load_human_answers`, `flows/human.py:read_answers` to `read_human_answers`, and `desk/proof/answer.py:read_answers` to `read_turn_answers`; in `SKILL.md:574-576`, change `two answers` / `| answer |` to `two rulings` / `| ruling |` to match `disposition --ruling`; and if wire schemas are versioned, serialize `Disposition.name` under `"ruling"` (matching `--ruling`) and `Answer.name` under `"answer"` (or document `"instruction"` on `Answer` explicitly as turn-answer action in `vocabulary.toml`).

## P29
- N6 | Use `MANUSCRIPT ROOT` (or `CHECKOUT ROOT`) and `manuscript_binder.json` (or `baseline_binder.json`) for run-start `<repo>` artifacts so `original` stays strictly the current stage's input text (`taken_in --side original`); name `<run-dir>/manuscript/` `manuscript-overlay` in code/docs; qualify packet `BINDER` as `RECEIVED BINDER` (or state in `vocabulary.toml:23` that a dispatched agent receives its shard/stage-narrowed received binder); and rename `--repo` on non-git path lookup (`addresses resolve`) or document `--root` alias so sparse `PROOF DIR` directories are not called git repositories.

## P30
- N9 | Pair `mark --clear` (as an alias or replacement for `mark --withdraw`) with `diff_mark --clear` for local pre-fold JSON entry removal; distinguish `Placement.REJECTED` (or `CHIEF_STET`) from `Placement.WITHDRAWN` if move rejection provenance matters on `Move.placement`, or document on `Placement.WITHDRAWN` and `WithdrawAnswer` that `Place` withdrawal escalates `prior_sides` to `copy-chief` while `Move` withdrawal finalizes only when every mover withdraws.

## P31
- N10 | Rename `is_open(move)` (`desk/proof/move.py:164`) to `is_undecided(move)` (matching `UNDECIDED` at line 48) and reword `"not an open move"` / `"zero open moves"` in `flows/bus.py:397,466` and `flows/chief_copy.py:4` to `"not an undecided move"` / `"zero undecided moves"`.

## P32
- A14 | Add a `Kind` polysemy entry to `docs/vocabulary.md` (or rename `desk.stages.Kind` to `StageKind`).
- D8 | Add a `Kind` polysemy entry (`reading.series.Kind` vs `desk.stages.Kind`) to `docs/vocabulary.md`, or rename one enum (`PlaceKind` / `StageKind`).
- N11 | Replace `settle` / `settled` / `auto-settle` on places and moves (`chief_copy.py:737` `"decided"`, `passes.py:291,335,495`, `move.py:103`, `master_proof.py:44-45`, `vocabulary.toml:50,73`, `SKILL.md:295,465,585-586`) with `decide` / `decided` / `auto-decide` per `Process: #333`; reconcile `docs/vocabulary.md` (`lines 8-12, 55, 59, 64, 152-160, 306-307, 349-353, 380-385`) with 0.2.4's live `Command.MARK`, `Command.DIFF_MARK`, `copy chief` seat, `Binder` fields, and `Kind` declared polysemy (`PlaceKind` vs `StageKind` vs `kind_of_query`).

## P33
- N12 | Rename `desk.proof.source.Source` to `Citation` (or `CitedSource`) and `machine.repo.Source` to `SourceFile` (or `FileSnapshot`) so `flows/` modules never collide on `Source`; align freeform `findings.json` and `decided_<stage>.json` (`references/freeform.md:31,42`, `SKILL.md:647`) to `"sources"` matching `Mark`, `Answer`, and `RecastRuling`.

## Apart (isolated defects)
- W10 | Reword `src/plugin/agents/comment-review-module-context.md:101` from `"an add with a destination"` to `"an add at the empty place on that owning function (looked up with addresses find)"`.
- W12 | Update `docs/the-turn.md:170-180` to include `keep_movers` before `cover_ends`/`hold_ends`.
- A11 | Add `keep_movers` between `answers_pass` and `cover_ends` in `docs/the-turn.md:170-180`.
- N15 | Add `keep_movers` between `answers_pass` and `cover_ends` in `docs/the-turn.md:170-180` to match `src/comment_review/desk/evaluate/passes.py:509`.
- A13 | Replace `<script>` in `src/plugin/skills/comment-review/references/compact.md` with `<skill>/scripts/comment-review.py` and remove the `<script>` special case from `tests/gates/test_skill_commands.py:45-47`.
- N14 | Replace `<script>` and `<proof pages root>` in `src/plugin/skills/comment-review/references/compact.md` with `<skill>/scripts/comment-review.py` and `<PROOF ROOT>` (matching `SKILL.md` and sibling references) and remove the `<script>` special case from `tests/gates/test_skill_commands.py:45-47`.
- D9 | Update `src/comment_review/flows/proof_views.py:3-5` to describe `.diff` files as unified paragraph diff views rather than `DiffMark`.
- N13 | Replace `(DiffMark and pending human queries)` and `(DiffMark)` in `src/comment_review/flows/proof_views.py:3-5` with `(unified paragraph diffs and pending human prompts)` and `(unified paragraph diffs)`.
- N17 | Update `src/comment_review/reading/addresser.py:59-64` to describe `prove_unchanged`'s actual working-tree vs draft comparison and `PROVEN` / `UNCHECKED` / `FAIL` outcomes.
- N18 | Add a note in `docs/decision-log.md` (or keep `diff_mark` spelling consistent in new entries) noting `Command.DIFF_MARK` shipped as `diff_mark` with `--change` rather than `diff-mark` / `--prose`.
- I8 | Simplify `src/comment_review/flows/proof_views.py:save_views(out, transcription)` by removing `save_docket` and its unreachable `else` branch.
- I9 | Delete `decode_proof` from `src/comment_review/flows/proof_io.py`.
- I10 | Delete `TOML_ERRORS` from `src/comment_review/exceptions.py`.
- I11 | Delete `Event` from `src/comment_review/desk/report.py`.
- I12 | Have `Mark._claim_problems` read `cls.needs_anchor` in `src/comment_review/desk/proof/mark.py` (or retire `needs_anchor` alongside its `docs/the-mark.md:271` and `tests/gates/test_mark_shape.py:147` entries).
- I13 | Move `lossless` and `identity` out of `src/comment_review/results/compositor.py` into `tests/helpers.py`.
- I14 | Move `marks_on` out of `src/comment_review/flows/fill.py` into `tests/gates/test_smoke_fixture.py` (or delete if redundant with `EditCopy.deserialize`).
- I15 | Delete `compatible_contexts` from `src/comment_review/reading/context.py` and update `tests/test_reading_context.py` to assert `==`.
- I16 | Delete `decode_documentation` from `src/comment_review/reading/python/documentation.py` (or have `reading/python/__init__.py` call it instead of `_decode_validated`).
