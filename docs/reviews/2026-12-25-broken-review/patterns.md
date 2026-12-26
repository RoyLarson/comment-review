# Pattern Discovery

- **Run record**: `docs/reviews/2026-12-25-broken-review/run-record.md`
- **Target**: Branch `feat/0.2.4-what-a-reviewer-is-handed` against `main` (`5afe179bd51b2cf3485199da45d6b4b7c7838fb8..923af987166d2706cc0c8d83cb93727d299ed5eb`), centered on the 0.2.4 restoration range (`da4473d95aad0d5abf9b23f32a0e93685ba8bb4b..923af987166d2706cc0c8d83cb93727d299ed5eb`)
- **Revision**: `923af987166d2706cc0c8d83cb93727d299ed5eb` (working tree unmodified)
- **Scope**: Substantial branch-finishing review covering `src/comment_review/`, `src/comment-review.py`, `src/plugin/`, `scripts/`, and `tests/`

---

## Structural job category 1: Module, layer, and external-mechanism boundaries

### DP1 -- Area isolation and dependency direction across read-end, middle, write-end, leaves, machine, flows, and CLI

- **Structural job and sites**
  - Responsibility: Partition `src/comment_review/` into isolated domain areas (`binder` read-end, `desk` middle, `docket` and `results` write-end), pure leaves (`reading`, `differences`, `constants`, `exceptions`, `wire`), side-effect adapters (`machine`), orchestration (`flows`), and CLI entry points (`commands`), keeping domain areas decoupled from one another and from git/filesystem I/O.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, full `src/comment_review/` package and import boundary gate in `tests/test_areas.py`.
  - Defining sites: `.claude/rules/design.md:28-60`; `docs/design/README.md:17-58`; `docs/design/results/README.md:14-21`; `tests/test_areas.py:9-69, 71-100, 177-218`.
  - Representative sites: `src/comment-review.py:1-29`; `src/comment_review/__main__.py:18-90`; `src/comment_review/results/compositor.py:47`; `src/comment_review/flows/reading_context.py:21-38`; `src/comment_review/flows/answers.py:43-54`; `src/comment_review/flows/jacket.py:35-36`; `src/comment_review/commands/collate.py:28-48`; `src/comment_review/commands/human.py:23-62`.
- **Currently in use**
  - Explicitly declared Layered / Area-Isolated Architecture (`.claude/rules/design.md:28-60`) backed by an AST import-graph gate (`tests/test_areas.py:9-69`).
  - Partial uniformity with two distinct boundary idioms and unguarded `machine` imports:
    1. Area-to-area decoupling holds across peer end/middle packages (`binder`, `desk`, and `docket` do not import one another; `commands` imports only sibling `commands`, `flows`, and leaves), but `flows` is **not** the sole importer of `machine`: `src/comment_review/desk/collator.py:59` imports `can_escape, read_raw` from `comment_review.machine.repo` and `src/comment_review/results/compositor.py:48` imports `write_raw` from `comment_review.machine.repo` (unguarded because `tests/test_areas.py:49-55` omitted `"machine"`, `"flows"`, `"commands"`, and `"concordance"` from `FORBIDDEN["binder" | "desk" | "docket" | "results"]`), alongside the `KNOWN` cross-area import `src/comment_review/results/compositor.py:47` (`Page` from `comment_review.binder.page`, `tests/test_areas.py:65-68`).
    2. Across `flows`, two boundary representations coexist: structural `typing.Protocol` interfaces (`Imprinted` in `src/comment_review/flows/reading_context.py:21-38`; `_SheetLike` and `_CopyLike` in `src/comment_review/flows/answers.py:43-54`) vs direct concrete imports of `desk.proof.*`, `binder.*`, `docket.*`, and `results.*` types throughout `flows/` (permitted by `tests/test_areas.py:17`) and `commands/` re-importing `desk` types indirectly through `flows` re-exports or helper signatures (while `commands/` itself is barred from importing `desk` directly).
- **Expected to be in use**
  - Project expectation (`.claude/rules/design.md:28-59`; `docs/design/results/README.md:14-21`): Layered / Ports-and-Adapters isolation where `binder`, `desk`, `docket`, and `results` share zero cross-area imports, reader-side `Protocol`s replace concrete cross-area type coupling (eliminating `KNOWN`), `machine` owns git/subprocess side effects exclusively under `flows`, and `commands` remains thin CLI parsing and exit-code formatting over `flows`.
- **Counterevidence and constraints**
  - `tests/test_areas.py:65-68` pins `KNOWN` as an exact-equality set (`assert violations == KNOWN`), so new violations fail immediately and removing the last violation forces `KNOWN` to shrink.
  - `flows` is explicitly designated as the wiring layer that bridges `binder`, `desk`, `docket`, `results`, and `machine` (`tests/test_areas.py:17`; `.claude/rules/design.md:45-48`).

### DP2 -- CLI-only structured container authoring and `@path` console boundary vs direct file authoring

- **Structural job and sites**
  - Responsibility: Provide the sole mutation surface through which reviewers, the copy chief, and the task agent author or alter structured review artifacts (`edit_copy`, turn `answers`, `master_proof`, `chief` `edit_copy`, `human.toml`, `jacket.json`) without hand-editing JSON/TOML or fighting shell quoting on Windows/POSIX, while handling prose files that have no language reader.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `src/comment_review/commands/`, `src/comment_review/flows/fill.py`, `src/plugin/`.
  - Defining sites: `docs/decision-log.md:7884-7908` (`Process: #434`); `src/comment_review/__main__.py:18-90`; `src/comment_review/commands/report.py:64-106`; `src/comment_review/flows/fill.py:150-169`; `src/plugin/skills/comment-review/SKILL.md:57-79`.
  - Representative sites: `src/comment_review/commands/mark.py:75-85, 169-219`; `src/comment_review/commands/diff_mark.py:48-57, 124-202`; `src/comment_review/commands/disposition.py:52, 112-217`; `src/comment_review/commands/human.py:65, 125-153, 296-351`; `src/plugin/skills/comment-review/SKILL.md:634-666`; `src/plugin/skills/comment-review/references/freeform.md:10-33, 83-90`; `src/plugin/skills/comment-review/references/reviewer-brief.md:175-192`.
- **Currently in use**
  - Explicitly declared Command-Dispatch CLI (`Command` `StrEnum` + `importlib.import_module` in `src/comment_review/__main__.py:18-90`) paired with `@path` file-indirection helpers (`expand_args` and `SourceAction` in `src/comment_review/commands/report.py:64-106`; `read_at_value` in `src/comment_review/flows/fill.py:150-169`, which strips UTF-8 BOM, normalizes `\r\n` to `\n`, and strips at most one trailing `\n`).
  - Partial uniformity across two dimensions:
    1. Across CLI commands, `@path` expansion scope and ordering vary: `commands/mark.py:75-85, 169` expands `@path` on both prose/claim flags and path/address flags (`copy`, `repo`, `address`) before validation; `commands/diff_mark.py:48-57, 128` expands `@path` on prose, address, and path flags (`answers`, `batch`, `repo`) before validation; `commands/disposition.py:52, 129` expands `@path` on `("address", "to", "side", "prose", "reason", "repo")` (omitting `proof`, `proof_out`, `out`, `human`) before validation; `commands/human.py:65, 298-301` expands `@path` only on `("answer", "question", "recast_prose", "reason")` *after* `_validate_args(args)` runs; and `stage`, `collate`, `turn`, `check`, `proof`, `topology` do not call `expand_args`.
    2. Competing workflow across reader-backed vs freeform files: reader-backed pages forbid direct JSON/TOML authoring (`SKILL.md:76-79`), whereas freeform files instruct reviewers to write `FREEFORM DIR/findings.json` directly with `Write` (`references/freeform.md:18-33, 84`) and instruct the task agent to author `<run-dir>/freeform/decided_<stage>.json` directly (`SKILL.md:62, 73, 663-665`).
- **Expected to be in use**
  - Project expectation (`docs/decision-log.md` `Process: #30, #434`; `SKILL.md:76-79`; `tests/gates/test_shipped_no_backdoors.py:1-30`): CLI Gateway / Command Adapter pattern where every structured container has a validating CLI writer with uniform `@path` argument expansion and atomic write-on-valid-input behavior.
- **Counterevidence and constraints**
  - Freeform files have no language reader or cue addresser (`docs/design/results/README.md:138-145`), so `EditCopy`/`MasterProof` containers cannot hold freeform hunks under the current cue-addressed model.
  - `read_at_value` (`src/comment_review/flows/fill.py:155-169`) deliberately strips one trailing `\n` because `Write` tools and text editors append a final newline to scratch `.txt` files.

---

## Structural job category 2: Variation across modes, providers, formats, or rules

### DP3 -- Dispatching variations across editorial instructions, turn answers, and chief dispositions

- **Structural job and sites**
  - Responsibility: Represent and evaluate the 7 editorial instructions (`clean`, `drop`, `add`, `correct`, `patch`, `move`, `human-review-necessary`), the 5 turn answers (`agree`, `extend`, `withdraw`, `challenge`, `human-review-necessary`) across 2 question kinds (`reread`, `escalation`), and the 5 chief dispositions (`taken_in`, `recast`, `stet`, `hold`, `withdraw`) without scattering row-name conditionals across callers.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `src/comment_review/desk/` and `src/comment_review/flows/`.
  - Defining sites: `docs/the-turn.md:141-165`; `docs/the-mark.md:242-306`; `src/comment_review/desk/marks/table.py:28-46, 138-192`; `src/comment_review/desk/answers/table.py:21-98`; `src/comment_review/desk/dispositions/table.py:27-44`; `tests/gates/test_tables_name_the_rows.py:1-44`.
  - Representative sites: `src/comment_review/desk/proof/mark.py:56-77, 133-257, 368-696`; `src/comment_review/desk/proof/answer.py:33-399`; `src/comment_review/desk/proof/disposition.py:35-236`; `src/comment_review/flows/diff_mark.py:85-90`; `src/comment_review/flows/bus.py:488-534`; `src/comment_review/flows/chief_copy.py:119-128, 186-221, 586-782`.
- **Currently in use**
  - Explicitly declared dual-structure pattern (`docs/the-turn.md:143-160`; `docs/the-mark.md:261-265`):
    1. Polymorphic Type-Classifier Hierarchies (`Mark`, `Answer`, `Disposition` frozen dataclass subclasses) owning wire deserialization/serialization, `ClassVar` claim schemas (`claim_all`, `claim_any`, `claim_optional`), and page-independent invariants (`read_mark`, `read_answer`, `read_disposition`).
    2. Declarative Strategy-Row Dispatch Tables (`INSTRUCTIONS`, `ANSWERS`, `DISPOSITIONS`) owning evaluation behavior (`touches`, `sets`, `reads`, `notes`, `pairs`/`Stance`; `SideEffect`/`PlacementEffect`; `closes`/`sets`), guarded by `tests/gates/test_tables_name_the_rows.py`.
  - Partial / ad-hoc conditional branches outside the tables in `flows/` and `read`:
    - `AgreeAnswer` declares `claim_all = ()` (`desk/proof/answer.py:318`), while `AgreeAnswer.read` branches on `question is Question.ESCALATION` (`desk/proof/answer.py:329-340`) and `flows/diff_mark.py:87-88` repeats `if question is Question.ESCALATION and instruction == "agree":` to require `to_side` before `read_answer`.
    - `flows/bus.py:489-534` branches on `isinstance(disposition, RecastRuling)` for source-attribution validation and no-op recast refusal (which `test_tables_name_the_rows.py` does not flag because it regex-matches enum attributes and double-quoted disposition literals rather than subclass `isinstance` checks).
    - `flows/chief_copy.py:119-127, 722-781` branches on `isinstance(one.mark, CorrectMark)`, `answer.name == "correct"`, and directly instantiates `CleanMark`, `DropMark`, `AddMark`, `CorrectMark`, `PatchMark`, and `MoveMark` when inverting settled `Place`s back into an `EditCopy`.
    - `flows/fill.py:113-148` and `flows/diff_mark.py:93-135` enforce only `CLAIM_FLAGS` while `Mark.read`/`Answer.read` ignore unowed wire fields (allowing `--change` on non-rewriting instructions to exit `0` and vanish), and `Mark.read`, `Rewrite.read`, `RecastRuling.read`, and `commands/human.py:307-315` enforce incompatible raw-paragraph rules (`""` deletion, whitespace-only text, and code-anchor exclusion).
- **Expected to be in use**
  - Project expectation (`docs/the-turn.md:143-160`; `docs/the-mark.md:261-265`; `tests/gates/test_tables_name_the_rows.py:1-15`): Data-Driven Row Tables paired with Subclass Deserializers where per-row claim rules and per-row evaluation rules each have a single authoritative table/type owner rather than caller-side row-name or subclass conditionals.
- **Counterevidence and constraints**
  - `test_tables_name_the_rows.py:8-11` explicitly states the limits of its regex check.
  - `flows/chief_copy.py` performs the inverse mapping from net `(base, text, move)` deltas back into concrete `Mark` constructors (`Process: #435`), where choosing which `Mark` subclass represents a net text delta is a synthesis policy rather than forward mark evaluation.

### DP12 -- Per-language reading, flat ordinal cue addressing, binder redaction, and `ReadingContext` admission

- **Structural job and sites**
  - Responsibility: Lex source files across supported languages (`python`, `rust`) without altering formatting or executing arbitrary AST transforms, assign stable flat ordinal cue addresses (`path@cue` across `a`, `b`, `c`, `d`, `f` series), redact empty slots in saved binders while keeping full pages for verification, and reject stale or mismatched `(sha, language, reader)` artifacts.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `src/comment_review/reading/`, `src/comment_review/binder/`, `src/comment_review/flows/reading_context.py`, `src/comment_review/flows/on_the_page.py`.
  - Defining sites: `docs/addressing.md:14-188`; `docs/design/binder/README.md:30-91`; `.claude/rules/backend.md:28-61`; `src/comment_review/reading/language.py:17-67`; `src/comment_review/reading/readers.py:21-176`.
  - Representative sites: `src/comment_review/binder/page.py:64-327, 772-800`; `src/comment_review/binder/binder.py:28-256`; `src/comment_review/flows/reading_context.py:21-170`; `src/comment_review/flows/on_the_page.py:31-217`; `src/comment_review/desk/evaluate/passes.py:47, 52, 642-664, 770-773`.
- **Currently in use**
  - Explicitly declared Registry + Reader-Binding Plugin pattern (`INSTALLED_REGISTRY` loading `references/languages/*.toml` in `reading/language.py:17-37`, paired with `INSTALLED_BINDINGS` in `reading/readers.py:122-151` mapping `"python-lexical"` and `"rust-lexical"` to `ReaderBinding` factories).
  - Explicitly declared Dual-Page Representation (`Page` vs `RedactedPage` in `binder/page.py` and `binder/binder.py:41-95`, selected via `bind(..., absent=...)`; marked provisional in `docs/design/binder/README.md:59, 87-91`).
  - Explicitly declared Imprint Admission Guard (`Imprint(sha, ReadingContext)` in `flows/reading_context.py:49-149` paired with `PageCache` in `flows/on_the_page.py:137-186`).
  - Inferred boundary leak across language readers and `desk`: `desk/evaluate/passes.py:47, 52, 642-664, 770-773` imports `first_literal` (Python docstring literal helper) and `comment_review.reading.rust.scanner.comment_scanner`, and branches explicitly on `if definition.reader == "rust-lexical":` inside `_strip_comment` for wrap unification rather than dispatching through `ReaderBinding` or `LanguageDefinition`.
- **Expected to be in use**
  - Project expectation (`.claude/rules/backend.md:47-61`; `docs/design/binder/README.md:40-66`): Language-Reader Strategy / Registry where per-language lexical specifics live inside `reading/<lang>/` and `references/languages/<lang>.toml`, full `Page`s are used for address verification, and `Imprint` admission runs at artifact load boundaries.
- **Counterevidence and constraints**
  - `tests/test_areas.py:9, 195` classifies all of `reading` (including `reading.rust.scanner`) as a leaf module that `desk` is permitted to import.
  - `docs/design/binder/README.md:87-91` explicitly records `bind(..., absent=...)` redaction placement as provisional against `Process: #107`.

---

## Structural job category 3: Multi-step workflow coordination, retries, replay, and error or transaction ownership

### DP4 -- Editorial stage fold lifecycle, synchronous message bus, and in-memory Unit of Work

- **Structural job and sites**
  - Responsibility: Coordinate the three Stage 5 convergence steps (`CopiesReturned` from `collate`, `AnswersReturned` from `turn`, `DispositionsWritten` from `disposition`) so any validation error, domain refusal, or unanswered human query rolls back cleanly without writing partial disk state, and a closing step atomically produces both the closed `MasterProof` and the synthesized `copy-chief` `EditCopy`.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `src/comment_review/flows/bus.py`, `src/comment_review/desk/work/fold.py`, `src/comment_review/flows/verify.py`, `src/comment_review/commands/{collate,turn,disposition,report}.py`.
  - Defining sites: `docs/the-turn.md:391-455`; `src/comment_review/flows/bus.py:78-251, 316-386, 413-636, 752-756`; `src/comment_review/desk/work/fold.py:25-118`.
  - Representative sites: `src/comment_review/flows/verify.py:99-225`; `src/comment_review/commands/collate.py:134-171`; `src/comment_review/commands/turn.py:153-171`; `src/comment_review/commands/disposition.py:182-217`; `src/comment_review/commands/report.py:109-128`.
- **Currently in use**
  - Explicitly declared In-Process Message Bus (`HANDLERS` mapping message classes to `_on_copies`, `_on_answers`, `_on_dispositions` in `flows/bus.py:171-183, 752-756`) driving an in-memory Unit of Work (`Fold` in `desk/work/fold.py:25-118`) over fresh aggregates (`_places_on`, `_moves_on` in `flows/bus.py:253-261, 664-666`).
  - Partial variation in how the three bus handlers invoke `Fold` and how CLI commands persist outputs:
    - `_on_copies` delegates to `flows.verify.admit` (`verify.py:99-225`), which strips `UNSETTLABLE` human queries via `_without_queries` (`verify.py:198-200`) to run a trial `Fold` alongside pending queries, then either discards or commits that trial fold (`bus.py:224-250`).
    - `_on_answers` and `_on_dispositions` check inputs and human queries up front and return `_rolled_back` before instantiating `Fold`, calling `Fold.run()` only when pre-checks pass (`bus.py:332-385, 422-579`).
    - At the CLI persistence boundary, when `code == ExitCode.OK` and `--chief-out` / `--out` is requested, `collate.py:162-168`, `turn.py:159-165`, and `disposition.py:203-209` each call `report.write_chief_copy(...)` *before* `save_proof(...)`, repeating the two-file write sequence across three command modules (and writing non-`OK` `REREADS`/`ESCALATIONS` proofs + turn batches via `save_proof` + `save_next_batch` in `collate` and `turn`).
- **Expected to be in use**
  - Project expectation (`docs/the-turn.md:391-447`; `docs/plans/0.2.4-restore-desk-cli-backend.md:56-68`): Message Bus + Unit of Work where every round is atomic (rollbacks write zero files; commits write verified proof/batch/chief-copy outputs in a uniform commit sequence).
- **Counterevidence and constraints**
  - Running `write_chief_copy` before `save_proof` on `ExitCode.OK` guarantees that if `synthesize_chief_copy` raises `CannotSynthesizeChiefCopy`, the command fails without leaving an unclosed or half-closed `MasterProof` on disk (`commands/report.py:109-128`).
  - `_on_copies` runs `admit`'s query-stripped trial fold deliberately (`verify.py:198-218`) so one `collate` invocation reports both human questions and structural mark conflicts on other places in the same batch (`docs/the-turn.md:418-425`).

### DP10 -- Multi-stage run manifest (`jacket.json`), baseline hash sealing, and detached-worktree stage trees (`ORIGINAL ROOT` vs `PROOF ROOT`)

- **Structural job and sites**
  - Responsibility: Track multi-stage run topology and closed stage outputs across CLI invocations, preserve the user's `<repo>` byte-for-byte untouched until Stage 7b copy-back, expose both untouched `ORIGINAL ROOT` and prior-stage-set `PROOF ROOT` to downstream stages, and clean up temporary git worktrees.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `src/comment_review/flows/{jacket,stage}.py`, `src/comment_review/machine/repo.py`, `src/plugin/skills/comment-review/{SKILL.md,references/write.md}`.
  - Defining sites: `docs/the-turn.md:568-615`; `docs/decision-log.md:7966-7993, 8048-8072` (`Process: #431, #432, #438, #443`); `src/comment_review/flows/jacket.py:81-211, 292-511`; `src/comment_review/flows/stage.py:201-634, 636-710, 725-917, 919-1176`.
  - Representative sites: `src/comment_review/machine/repo.py:343-362`; `src/plugin/skills/comment-review/SKILL.md:309-340, 412-433, 668-680`; `src/plugin/skills/comment-review/references/write.md:20-87`.
- **Currently in use**
  - Explicitly declared Job-Jacket Manifest (`Jacket` in `flows/jacket.py:111-149` storing run-dir-relative paths via `stored_path`, pre-edit commit `ref`, `scope`, linear-chain `topology` enforced by `_not_a_chain`, and per-stage `Closed(proof, sha256)` tamper seals verified in `_closed_copy` at `flows/stage.py:276-299`).
  - Explicitly declared Baseline Snapshot + Sequential Worktree Replay (`flows/stage.py:249-374, 969-1035`):
    - First `stage open` snapshots working-tree dirty/untracked scope files into `<run-dir>/manuscript/` + `manuscript-deleted.json` (`flows/jacket.py:377-435`) and records `original_binder.json` (`flows/stage.py:612-613`).
    - `_verify_checkout_unchanged` (`flows/stage.py:445-490`) checks `<repo>` against `original_binder.json` `page.sha` digests and `manuscript/` freeform bytes on subsequent `stage open` (not on the first `stage open` before `original_binder.json` exists, and **not** on `stage close` `_close` at `flows/stage.py:819-910`) and on `replay` (`proof --jacket`), using raw `walk_files` in `_scoped_files` (`flows/stage.py:376-388`) rather than `flows/gather.py:107-133`'s source/freeform registry predicate, and growing `original_binder.json` via `_verify_unseen` (`flows/stage.py:492-545`) when cross-file moves bring out-of-scope files into later stages.
    - Later stages (`<run-dir>/root<stage>`), `stage close` (`<run-dir>/proof_<stage>`), and `proof --jacket` (`<run-dir>/proof` or `<run-dir>/accepted`) create detached git worktrees (`git worktree add --detach`), overlay `manuscript/`, sequentially run `revise.pull` for each closed stage's chief copy, write `.diff`/`.diff3` views (`proof_views.py`), and -- in `_stage_tree` (`stage.py:349`) but *not* in `replay` (`stage.py:990-1023`) -- overlay `freeform/draft/`.
  - Split lifetime ownership for detached git worktrees:
    - `replay` (`flows/stage.py:1025-1027`) owns and removes its temporary worktree inside a `finally` block (`remove_worktree`).
    - `open_stage` creates `<run-dir>/root<stage>` and leaves it registered with git (`flows/stage.py:34-35, 319-373`); `close_stage` (`_views_through_stage` at `flows/stage.py:785-791`) requires every earlier stage's `root<prev>` directory to still exist on disk (`if not prev_root.is_dir(): raise UnreadableInput(...)`); and cleanup of `root<stage>` and `freeform-build` worktrees is delegated to agent prose instructions in `SKILL.md:429-433` and `references/write.md:41-42, 84-86` (`git -C <repo> worktree remove --force ...` followed by `git worktree prune`), with no CLI cleanup subcommand.
- **Expected to be in use**
  - Project expectation (`docs/the-turn.md:568-615`; `docs/decision-log.md` `Process: #431, #432, #438, #443`): Immutable Baseline + Deterministic Event/Copy Replay over isolated scratch worktrees, with tamper-evident stage seals and deterministic resource cleanup on both completion and abort.
- **Counterevidence and constraints**
  - `<run-dir>/root<stage>` cannot be removed inside `open_stage` because Stage 4 reviewers read files from `PROOF ROOT` (`root<stage>`) during Stage 4, Stage 5 commands (`collate`, `turn`, `disposition`) pass `--repo <PROOF ROOT>`, and later `stage close` calls read `root<prev>` in `_views_through_stage` (`flows/stage.py:785-791`).

### DP11 -- File-partitioned fan-out sharding for edit copies and turn batches

- **Structural job and sites**
  - Responsibility: Partition large review scopes across multiple parallel subagent instances of the same role without overlapping file/place ownership, both during initial Stage 4 marking and during Stage 5 `turn` rounds.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `src/comment_review/flows/{topology,fan_out,answers,verify}.py`, `src/comment_review/commands/{report,turn,human}.py`.
  - Defining sites: `docs/plans/0.2.4-restore-desk-cli-backend.md:32, 75-77`; `src/comment_review/flows/topology.py:89-165`; `src/comment_review/flows/fan_out.py:46-242`; `src/comment_review/flows/answers.py:141-183`.
  - Representative sites: `src/comment_review/commands/report.py:150-172`; `src/comment_review/commands/turn.py:116-145`; `src/comment_review/commands/human.py:192-224`; `src/comment_review/flows/verify.py:515-680`; `src/plugin/skills/comment-review/SKILL.md:538-555`.
- **Currently in use**
  - Explicitly declared Greedy Weight-Balanced File Partitioning (`_deal` in `flows/topology.py:148-165` sorting files by descending size/place weight into `k` shards, plus `_deal_arrivals` in `flows/fan_out.py:138-177` assigning out-of-scope move destination pages to the lightest shard), enforced by `OverlappingShards` / `UncoveredPage` (`flows/fan_out.py:225-241`) and `admit`'s `_received_problems` (`flows/verify.py:515-565`).
  - Turn-batch sharding (`shard_batches` in `flows/answers.py:141-183`, called by `save_next_batch` in `commands/report.py:150-172`) writes both the unsharded `<stage>_batch<t>.json` and per-shard `<stage>_batch<t>_<role>_<idx>.json` files, routing each slot by matching `slot.origin_path` (else `slot.dest_path`, else shard `0`) to the shard `EditCopy.sheets` and omitting shards with zero carried-forward slots.
  - Duplicated shard-answer merge loops in callers: `commands/turn.py:116-145` and `commands/human.py:192-224` each implement their own `--answers ROLE=PATH` / `--from-answers ROLE=PATH` accumulator loop checking overlapping `slot_key`s across shards of the same role.
- **Expected to be in use**
  - Project expectation (`flows/fan_out.py:20-24`; `docs/plans/0.2.4-restore-desk-cli-backend.md:75-77`): Disjoint File-Shard Scatter-Gather across both initial edit copies and turn batches, with one shared shard-answer reader/merger validating disjoint `slot_key`s.
- **Counterevidence and constraints**
  - `shard_batches` intentionally omits empty shards (`flows/answers.py:148, 179-181`) so subagents whose assigned files settled on round 0 are not re-dispatched with empty batches (`SKILL.md:541-543`).

### DP13 -- Transactional draft setting (`revise.pull` + `proof_setter.run`), compositor layout, and executable-code preservation gates

- **Structural job and sites**
  - Responsibility: Apply a `Docket` of alterations to source files to produce set draft trees without mutating `<repo>`, ensure no executable tokens or line endings changed, verify cue addresses remain stable across setting, and prevent multiple competing code paths from building draft trees.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `src/comment_review/flows/{revise,proof_setter,prove_unchanged,imprimatur,lost}.py`, `src/comment_review/results/{galley,compositor}.py`, `tests/test_no_second_draft_path.py`.
  - Defining sites: `docs/design/results/README.md:31-172`; `docs/decision-log.md:7752-7761` (`Process: #424`), `8037-8047` (`Process: #442`); `src/comment_review/flows/revise.py:85-292`; `tests/test_no_second_draft_path.py:27-68`.
  - Representative sites: `src/comment_review/flows/proof_setter.py:141-280, 395-794`; `src/comment_review/flows/prove_unchanged.py:56-162`; `src/comment_review/flows/imprimatur.py:1-49`; `src/comment_review/results/galley.py:99-197`; `src/comment_review/results/compositor.py:91-320`; `src/comment_review/flows/lost.py:52-104`.
- **Currently in use**
  - Explicitly declared Single-Door Transactional Staging Pipeline (`revise.pull` in `flows/revise.py:85-214`, guarded by AST caller gate `tests/test_no_second_draft_path.py:48-57` ensuring `revise.py` is the sole caller of `proof_setter.run`):
    1. `proof_setter.run` sets altered files into a sibling temporary scratch directory (`galley.reset` -> `compositor.draft` -> `_reread` span/order/code-count check -> `_prove` lexical preservation check returning `documented` cues).
    2. `revise.pull` copies unchanged scope files into `into`, overlays scratch drafts, runs `assert_addresses_held` (re-binding before/after with `absent=True` and asserting `known_addresses` set equality), and deletes `scratch`, `into`, and newly created parent directories on any `BaseException` or refusal.
    3. `prove_unchanged` (`flows/prove_unchanged.py:56-162`) re-verifies final `<drafts>` against `<repo>` using `imprimatur.json` (`flows/imprimatur.py:1-49`), checking `page_b.read.preserved(page_a.read, documented=..., allow_interpreter_change=...)` plus newline-sequence equality (`after.newline != before.newline`), and marking freeform files `UNCHECKED`.
  - Ad-hoc overlay file filtering in `flows/lost.py:58-65`: because `stage close` and `proof --jacket` write sidecar artifacts (`imprimatur.json`, `<rel>.diff`, `<rel>.diff3`) directly inside the draft overlay directory (`flows/stage.py:886, 897, 1020-1022`), `flows/lost.py:58-65` walks `overlay.rglob("*")` and skips sidecars implicitly via `if not original.is_file(): continue` (relying on `<repo>` not having tracked files at those relative paths).
  - Note also that `docs/design/results/README.md:60-172` describes a `{cue -> anchor}` `assert_addresses_held` design under "What is provisional" (`Process: #104`) that has not been implemented in `flows/revise.py:216-265` (which still compares `known_addresses` sets).
- **Expected to be in use**
  - Project expectation (`docs/the-turn.md:382-389, 601-614`; `.claude/rules/backend.md:63-67`; `Process: #424, #438, #441`): Single-Door Transactional Draft Pipeline with atomic scratch rollback, deterministic head-of-file/closing-gap blank-line rules (`compositor.py:191, 234-249, 261-262`), and independent code-preservation verification.
- **Counterevidence and constraints**
  - `imprimatur.json` and `.diff`/`.diff3` views are co-located in `--out` (`<run-dir>/proof` or `<run-dir>/accepted`) so reviewers, the human author, `lost`, and `prove_unchanged` address a single directory root per set proof (`SKILL.md:717-755`; `references/write.md:20-58`).

### DP14 -- Coordinator-subagent role packets, tool-permission boundaries, and pre-write Proofreader gate across `src/plugin/`

- **Structural job and sites**
  - Responsibility: Coordinate LLM agents across Stages 1-8 (4 editorial reviewers, Stage 5 copy chief in task agent, Stage 6 condenser, Stage 7a/7b pre-write Proofreader and author gate) while preventing subagents from mutating `<repo>` or bypassing CLI validators and keeping instructions single-sourced.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `src/plugin/skills/comment-review/`, `src/plugin/agents/`, `tests/gates/test_agent_tools.py`, `tests/gates/test_skill_commands.py`.
  - Defining sites: `docs/decision-log.md:7966-8004` (`Process: #438, #439`); `.claude/rules/agents.md:1-30`; `docs/limitations.md:16-85`; `src/plugin/skills/comment-review/SKILL.md:45-93, 354-434, 435-837`; `tests/gates/test_agent_tools.py:19-26, 136-194`.
  - Representative sites: `src/plugin/skills/comment-review/references/reviewer-brief.md:18-71, 311-332, 392-520`; `src/plugin/skills/comment-review/references/compact.md:1-102`; `src/plugin/skills/comment-review/references/write.md:1-119`; `src/plugin/skills/comment-review/references/review.md:1-52`; `src/plugin/skills/comment-review/references/freeform.md:1-104`; `src/plugin/agents/comment-review-review.md:1-40`; `src/plugin/agents/comment-review-ownership-context.md:1-125`.
- **Currently in use**
  - Explicitly declared Coordinator-Subagent Packet Architecture (`SKILL.md` orchestrating subagent dispatches with typed key-value prompt packets, single-sourced stage references under `references/*.md`, and role prompts under `agents/comment-review-*.md`).
  - Explicitly declared Two-Tier Tool-Capability Partition (`tests/gates/test_agent_tools.py:19-26`):
    - 5 writer agents (`ownership-context`, `block-context`, `function-context`, `module-context`, `compact`) carry `Read, Grep, Glob, Bash, Write, Edit, LSP` (needing `Write`/`Edit` to create `@path` scratch files in `FREEFORM DIR` and edit freeform copies, plus `Bash` to invoke `comment-review.py`).
    - 1 read-only Proofreader (`comment-review-review.md:5`) carries `Read, Grep, Glob, Bash, LSP` (no `Write` or `Edit`), running at Stage 7a over `<run-dir>/proof` + `freeform/draft` before human presentation and re-running at Stage 7b over `<run-dir>/accepted` (when `--only` subsets findings or post-read freeform edits occur) *before* anything is copied into `<repo>` (`Process: #438`).
  - Inferred variations in packet assembly and placeholder conventions across `src/plugin/`:
    - Stage 4 dispatches pass `BRIEF: <skill>/references/reviewer-brief.md` and `FREEFORM SHEET: <skill>/references/freeform.md` by file path (`SKILL.md:398-401`), whereas Stage 6 (`SKILL.md:701`) and Stage 8 (`SKILL.md:827`; `references/write.md:51`) instruct the task agent to paste `references/compact.md` and `references/review.md` whole into the prompt (while `agents/comment-review-compact.md:10` and `agents/comment-review-review.md:13` say "in your prompt or passed by path").
    - `references/compact.md:46-64` writes `<script>` as the CLI launcher placeholder, whereas `SKILL.md`, `reviewer-brief.md`, `write.md`, `review.md`, and `comment-review-ownership-context.md` write `<skill>/scripts/comment-review.py` (accommodated by a special regex alternation in `tests/gates/test_skill_commands.py:45-47`).
    - Freeform stage orchestration (`SKILL.md:634-666`; `references/write.md:70-89`) relies on the LLM task agent manually matching hunks across roles, editing `freeform/draft/<path>`, writing `decided_<stage>.json`, and running formatters/compilers in a temporary `freeform-build` worktree, in contrast to the deterministic CLI fold/revise/prove pipeline used for reader-backed pages.
- **Expected to be in use**
  - Project expectation (`.claude/rules/agents.md:18-30`; `docs/limitations.md:75-85`; `Process: #438, #439`): Single-Sourced Reference Packets, strict separation between subagent outputs and task-agent copy-chief decisions, least-privilege agent tool declarations, and pre-write read-only proofreading of the exact candidate files prior to working-tree mutation.
- **Counterevidence and constraints**
  - Claude Code tool permissions are per-tool (`Write`, `Edit`, `Bash`) rather than path-scoped, so writer subagents that need scratch files for `@path` arguments or freeform draft copies must be granted `Write`/`Edit` and constrained by prompt rules (`reviewer-brief.md:66-70`) plus `_verify_checkout_unchanged` (`flows/stage.py:445-490`).

### DP16 -- Error, refusal, and diagnostic signaling across domain, flows, and CLI exit codes

- **Structural job and sites**
  - Responsibility: Distinguish and propagate file/git/parse I/O failures, malformed wire inputs, domain mark/turn/disposition refusals, unanswered human queries, and multi-round convergence states (`rereads`, `escalations`, `not_returned`) from lower layers to CLI stdout/stderr and exit codes.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `src/comment_review/exceptions.py`, `src/comment_review/flows/`, `src/comment_review/commands/`.
  - Defining sites: `docs/the-turn.md:471-502`; `.claude/rules/shipped.md:20-25`; `src/comment_review/exceptions.py:1-71`; `src/comment_review/commands/report.py:43-55, 131-136, 217-240`; `src/comment_review/flows/report.py:13-22, 83-102`.
  - Representative sites: `src/comment_review/flows/diff_mark.py:207, 274`; `src/comment_review/flows/fill.py:208`; `src/comment_review/flows/stage.py:141-165`; `src/comment_review/flows/transcribe.py:41-66`; `src/comment_review/flows/revise.py:72-83`; `src/comment_review/commands/proof.py:95-103, 123-125, 146-149`; `src/comment_review/commands/lost.py:47-48, 60-61`.
- **Currently in use**
  - Explicitly declared Bound Exception-Tuple Convention (`READ_ERRORS`, `TOML_ERRORS`, `PARSE_ERRORS`, `GIT_ERRORS` and `Refused(ValueError)` in `src/comment_review/exceptions.py:24-71`, plus module-local tuples `DEAL_REFUSALS`, `BUILD_ERRORS` in `flows/stage.py:157-165`) to prevent PEP 758 formatter rewrites on Python 3.11 (`.claude/rules/shipped.md:20-22`).
  - Competing error-propagation idioms across `flows/` and `commands/`:
    1. Result-or-error tuples of varying arity: 2-tuples `(value | None, list[str])` or `(value | None, str)` in `proof_io.py`, `human.py`, `topology.py`, `mark.py`; 3-tuples `(done, broken, unreadable)` in `flows/diff_mark.py:207, 274` and `(imprints, why, unadmitted)` in `flows/fill.py:208`.
    2. Tagged unions on the read end: `Page | ReadFailure` in `reading/` and `Page | str` in `flows/gather.py:166`.
    3. Module-specific exception hierarchies in orchestration flows: `UnreadableInput` vs `_Refused` in `flows/stage.py:141-155`; `CannotTranscribe` / `CannotAdmit` / `CannotApprove` in `flows/transcribe.py:41-66`; `CannotSynthesizeChiefCopy` in `flows/chief_copy.py:45-49`; `AddressesMoved` / `Refused` in `flows/revise.py:72-83`; `CannotCompose` in `results/compositor.py`.
    4. Domain event lists mapped to 7 `ExitCode` values (`0..6`) via `FoldOutcome` (`flows/report.py:13-22, 83-102`) for `collate`, `turn`, `disposition`, `check`, and `mark`, whereas `stage`, `proof`, `lost`, `prove_unchanged`, `gather`, `topology`, and `addresses` return `0`, `1`, or `2` directly -- with some exit-2 paths printing to `stderr` via `report.refused(...)` and others printing exit-2 error text to `stdout` (`commands/proof.py:95-103, 123-125, 146-149`; `commands/lost.py:47-48, 60-61`).
- **Expected to be in use**
  - Project expectation (`docs/the-turn.md:471-502`; `.claude/rules/shipped.md:20-25`): Bound exception tuples in every `except` clause, consistent distinction between unreadable/usage errors (exit `2`) and domain refusals (exit `1`), and predictable stdout vs stderr routing across CLI commands.
- **Counterevidence and constraints**
  - `commands/report.py:1-12` scopes the 7-value `ExitCode` enum (`0..6`) to Stage 5 fold/desk commands (`collate`, `turn`, `disposition`, `check`, `mark`) where `3..6` carry turn/human workflow signals that non-desk commands (`gather`, `proof`, `prove_unchanged`, `lost`) never produce.

---

## Structural job category 4: State representation, lifecycle transitions, and domain invariants

### DP5 -- Place and Move state machines, multi-pass reducer ordering, and `downstream_readers` lone-proposer settlement

- **Structural job and sites**
  - Responsibility: Reduce all roles' marks, turn answers, and chief dispositions over a stage's places and moves into deterministic `Place` states (`stands`, `agreed`, `composed`, `contested`, `refused`, `to-come`) and `Move` placements (`open`, `agreed`, `contested`, `withdrawn`, `refused`), enforcing reader consent (`owed_a_say`) when multiple readers share a stage or when a lone-role stage feeds no multi-reader stage covering that series.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `src/comment_review/desk/proof/{state,place,move,master_proof}.py`, `src/comment_review/desk/evaluate/{passes,move}.py`, `src/comment_review/flows/stage.py`.
  - Defining sites: `docs/the-turn.md:95-124, 166-229`; `docs/decision-log.md:7929-7965` (`Process: #436, #437`); `src/comment_review/desk/proof/state.py:6-35`; `src/comment_review/desk/evaluate/passes.py:200-517, 809-918`; `src/comment_review/desk/evaluate/move.py:34-411`.
  - Representative sites: `src/comment_review/flows/stage.py:1244-1258`; `src/comment_review/desk/proof/master_proof.py:57, 252-292`; `src/comment_review/desk/evaluate/passes.py:416-423, 504-515`.
- **Currently in use**
  - Explicitly declared Multi-Pass Domain Reducer (`decide` in `desk/evaluate/passes.py:468-516`) executing 9 ordered passes over `places` and `moves`:
    1. `placement_pass`
    2. `decide_ends`
    3. `marks_pass`
    4. `answers_pass` (looped for `t` in `range(1, turn + 1)`)
    5. `keep_movers` (present in `passes.py:509`, omitted from the pass-order list in `docs/the-turn.md:170-180`)
    6. `cover_ends`
    7. `hold_ends`
    8. `dispositions_pass`
    9. `keep_ends`
  - Context flag persisted on `MasterProof` for `Process: #437`: `flows/stage.py:1244-1258` (`has_downstream_readers`) computes a boolean `downstream_readers` by checking whether any later non-`cap` stage with `len(set(later.roles)) >= 2` has `set(later.series or ADDRESSED) & current_series` (where `ADDRESSED = ("a", "b", "c", "f")`), persists `downstream_readers` on `MasterProof` (`master_proof.py:57, 291`), and threads it through `admit`, `Fold`, `decide`, `placement_pass`, `marks_pass`, `answers_pass`, `_from_sides`, and `_settled_single_side` so a lone proposer with zero silent peers settles as `State.AGREED` / `Placement.AGREED` when `downstream_readers=True` (`4a` -> `4c`), while escalating to `Question.ESCALATION` when `downstream_readers=False` (e.g. a lone terminal stage).
    - Note interaction on `f`-series places: `ADDRESSED` includes `"f"`, and `later.series == ()` expands to `ADDRESSED` (`flows/stage.py:1245-1250`), even though `flows/distribute.py`'s `handed` omits `f` places from seeded `4c` edit copies unless a `4c` role explicitly adds/looks up `f0`, while `f`-place changes independently trigger `f`-place human matter approval (`flows/human.py:109-225`).
  - Special-case carry-forward rule for all-withdrawn places (`Process: #436` item 3): in `answers_pass` (`desk/evaluate/passes.py:416-423`), when `not sides` and `any(text != place.base for text in prior_sides.values())`, `place` transitions to `State.CONTESTED` with `sides=prior_sides`, `question=Question.ESCALATION`, `owed=()`, preserving `prior_sides` on `place.sides` so the copy chief can rule `taken_in` on a withdrawn proposal or `original`.
- **Expected to be in use**
  - Project expectation (`docs/the-turn.md:166-229`; `Process: #180, #195, #205, #385, #436, #437`): Deterministic Multi-Pass State Reducer enforcing the uniform reader-consent invariant (every proposal has either another reader's consent or a copy-chief disposition before taking effect) with synchronized documentation of pass ordering.
- **Counterevidence and constraints**
  - Storing `downstream_readers: bool` on `MasterProof` avoids introducing a `jacket.json` dependency into `turn` and `disposition`, preserving their contract of operating solely from `--proof` and `--repo` (`commands/turn.py:23-25`).

### DP6 -- Three-way text composition, wrap-equivalence unification, and `diff3` conflict rendering

- **Structural job and sites**
  - Responsibility: Compose compatible edits to the same comment/docstring from a common `base`, recognize when two sides differ only by line-wrapping of prose paragraphs (preserving verbatim constructs such as code fences, doctests, tables, lists, and `name:` entries), and render unresolved multi-side conflicts as `diff3` blocks for turn prompts and `.diff3` review files.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `src/comment_review/differences.py`, `src/comment_review/desk/evaluate/passes.py`, `src/comment_review/flows/{bus,proof_views,answers}.py`.
  - Defining sites: `docs/decision-log.md:7817-7828, 7929-7948` (`Process: #429, #436`); `docs/plans/0.2.4-restore-desk-cli-backend.md:29, 69-74`; `src/comment_review/differences.py:30-141, 158-393`; `src/comment_review/desk/evaluate/passes.py:519-807, 870`.
  - Representative sites: `src/comment_review/desk/evaluate/passes.py:114`; `src/comment_review/flows/answers.py:336`; `src/comment_review/flows/bus.py:704-736`; `src/comment_review/flows/proof_views.py:64-112, 145-164, 184-223`.
- **Currently in use**
  - Explicitly declared Two-Level Diff/Merge Algorithm (`differences.compose` at `differences.py:158-295` doing line-level `SequenceMatcher` opcodes with intra-hunk whitespace/word-token `SequenceMatcher` composition when hunks overlap, and `differences.diff3` at `differences.py:80-140, 298-393` rendering n-way conflict markers).
  - Explicitly declared Canonical Wrap-Key Equivalence Grouping (`_unify_wraps` and `_wrap_key` in `desk/evaluate/passes.py:519-807`), which parses comment/docstring tokens into `(kind, prefix_shape, prose_or_verbatim)` runs, groups equivalent sides, and selects a representative via `_rep_key` (preferring lines `<= 88` columns).
  - Partial application across composition and `diff3` call sites:
    1. `_unify_wraps` runs in `_from_sides` (`passes.py:870`, comparing sides across *different* roles), whereas `composed_side` (`passes.py:114`, composing one role's multiple marks at the same place) and `flows.answers._one_answer` (`flows/answers.py:336`, composing one role's `--append` turn answers) call `compose(...)` directly without `_unify_wraps`.
    2. `flows/bus.py:704-725` normalizes `place.base` and `place.sides` through `_terminated` (`\r\n` -> `\n` plus ensuring a trailing `\n`) before calling `differences.diff3`, whereas `flows/proof_views.py:66, 153, 210` passes `place.base` and `sides` directly to `differences.diff3` without `_terminated` normalization.
- **Expected to be in use**
  - Problem-shape and project expectation (`docs/plans/0.2.4-restore-desk-cli-backend.md:29, 69-74`; `Process: #429, #436`): Canonical Text-Equivalence + 3-Way Merge Service with uniform line-termination handling across every `diff3` renderer and clear rules for which composition boundaries apply wrap unification.
- **Counterevidence and constraints**
  - Within a single role (`composed_side` and `--append`), multiple `patch`/`move` marks on one place usually edit distinct substrings of `place.base` rather than re-wrapping the whole comment twice.

### DP7 -- Synthesizing `EditCopy(role="copy-chief")` from `MasterProof` and single-door transcription into `Docket`

- **Structural job and sites**
  - Responsibility: Bridge Stage 5's multi-role `MasterProof` convergence state into a persistent Stage 5 closing artifact (`EditCopy(role="copy-chief")`) so `flows/transcribe.py` has a single input contract (`EditCopy`) into the in-memory `Docket` and `MasterProof` never leaks past Stage 5.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `src/comment_review/flows/{chief_copy,transcribe}.py`, `src/comment_review/docket/docket.py`, `tests/test_chief_copy.py`.
  - Defining sites: `docs/decision-log.md:7909-7928, 8018-8036` (`Process: #435, #441`); `src/comment_review/flows/chief_copy.py:45-914`; `src/comment_review/flows/transcribe.py:170-313`; `tests/test_chief_copy.py:59-103`.
  - Representative sites: `src/comment_review/docket/docket.py:1-151`; `src/comment_review/commands/report.py:109-128`; `src/comment_review/commands/stage.py:50-82`; `src/comment_review/commands/proof.py:55-188`.
- **Currently in use**
  - Explicitly declared Reverse-Compiler / Adapter with Round-Trip Self-Check (`synthesize_chief_copy` in `flows/chief_copy.py:784-914`):
    1. Converts settled `MasterProof` places and agreed `Move`s back into concrete `Mark` instances (`CleanMark`, `DropMark`, `AddMark`, `CorrectMark`, `PatchMark`, and `MoveMark` plus synthetic companion `PatchMark`/`DropMark`s for edited/recast move ends in `_marks_for_move` at `chief_copy.py:236-720`).
    2. Runs `_verify_round_trip` (`chief_copy.py:885-914`), calling `admit([chief], root)` on the newly synthesized `EditCopy` and checking that every non-`STANDS` place folds back to the `MasterProof`'s decided `place.text` (modulo `\r\n` vs `\n` normalization via `_norm_eol`).
    3. `flows/transcribe.py:236-313` (`transcribe_copy`) is gated by `tests/test_chief_copy.py:90-103` to hold zero AST references to `MasterProof`; it runs `admit([target], repo)` on the `EditCopy` (after optional `_scope_to_only` filtering for `--only` selective acceptance at `transcribe.py:170-234`) and builds the in-memory `Docket` (`docket/docket.py:81-151`).
  - Note consequences of the pipeline shape: `admit([chief], repo)` runs in memory without `EditCopy.deserialize` inside `_verify_round_trip`, `_mark_for_place` (`chief_copy.py:722-782`) collapses multi-role `State.COMPOSED` places into a single `copy-chief` mark so `proof_views.save_replay` (`proof_views.py:70-82, 184-212`) sees `< 2` proposing filings and writes zero `.diff3` files for multi-role compositions, `_marks_for_move` (`chief_copy.py:693-719`) drops or narrows `MoveMark` when moved words are edited at the destination, and `admit` + `Fold` re-runs across `stage close`, `stage open` (`_build`), `_views_through_stage`, and `proof --jacket` (`replay`).
- **Expected to be in use**
  - Project expectation (`Process: #435, #441`; `.claude/rules/backend.md:14-18`): Single-Door Boundary Adapter where `EditCopy(role="copy-chief")` is Stage 5's closing artifact, `Docket` remains purely in-memory with zero serialization methods, and `flows/transcribe.py` accepts only `EditCopy`.
- **Counterevidence and constraints**
  - Re-running `admit` inside `_verify_round_trip` and `transcribe_copy` provides an invariant check that no synthesized chief copy can be written if `admit` would reject it later at `stage close` or `proof`.

### DP8 -- Provisional single-`Mark` `move` representation vs two-end `Move` aggregate and companion-mark decomposition

- **Structural job and sites**
  - Responsibility: Represent relocating prose from an origin cue (`address` / `claim.from`) to a destination cue (`claim.to`, possibly in another file or empty `d`/`b`/`c`/`a` slot) across marking, multi-role turn evaluation, chief disposition, chief-copy synthesis, selective `--only` human acceptance, and Stage 7a `lost` sentence accounting.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `src/comment_review/desk/proof/{mark,move}.py`, `src/comment_review/desk/marks/table.py`, `src/comment_review/desk/evaluate/move.py`, `src/comment_review/flows/{chief_copy,transcribe,lost}.py`.
  - Defining sites: `docs/the-mark.md:123-214`; `src/comment_review/desk/proof/mark.py:573-644`; `src/comment_review/desk/marks/table.py:74-97, 186-191`; `src/comment_review/desk/proof/move.py:53-171`.
  - Representative sites: `src/comment_review/desk/evaluate/move.py:34-411`; `src/comment_review/flows/chief_copy.py:236-720`; `src/comment_review/flows/transcribe.py:196-206`; `src/comment_review/flows/lost.py:113-138`; `src/plugin/skills/comment-review/references/freeform.md:62-64`.
- **Currently in use**
  - Explicitly declared Provisional Dual-Representation (`docs/the-mark.md:132-196`; `desk/proof/mark.py:632-642`):
    1. On the wire (`EditCopy`), a move is a single `MoveMark` placed on the origin `Sheet`, carrying `address == claim.from`, `claim.to`, `change` (moved snippet subtracted from origin), and `raw_text` (full destination text, overloading `Mark.raw_text` via `Row.carries_raw_text=True`).
    2. During desk evaluation, `moves_in` (`desk/evaluate/move.py:34-75`) projects `MoveMark`s into separate `Move` aggregates keyed by `"origin -> destination"` (`desk/proof/move.py:53-55`), holding both ends `State.TO_COME` until placement settles (`Placement.AGREED` / `WITHDRAWN` / `CONTESTED` / `REFUSED`), then evaluating origin subtraction (`_after_leaving` in `desk/marks/table.py:74-97`) and destination landing.
    3. At Stage 5 close, because one `MoveMark` can only subtract `mark.change` verbatim from `origin.base` and requires every word of `dest.base` and `mark.change` to appear in `MoveMark.raw_text` (`desk/marks/table.py:74-97`; `flows/verify.py:374-417`), `flows/chief_copy.py:236-720` (`_marks_for_move`, `_origin_companion_marks`, `_dest_companion_marks`, `_narrow_move_clauses`) decomposes any agreed move whose origin or destination was concurrently edited or recast by the chief into `[MoveMark, *companion_PatchMarks_or_DropMarks]` via token-diff replacement or vacate-and-append fallback (`_vacate_and_append_patches`).
    4. Downstream, `flows/transcribe.py:196-206` enforces atomic two-end `--only` selection (`CannotApprove` if one end of a `MoveMark` is in `--only` without the other), and `flows/lost.py:113-138` scans `MoveMark`s in closed chief copies so relocated sentences are checked at their destination file rather than reported lost from their origin file.
    5. On freeform files (`references/freeform.md:62-64`), relocations use a separate representation: two findings (`add` at destination + `drop` at origin).
- **Expected to be in use**
  - Project expectation (`docs/the-mark.md:132-206`; `Process: #56, #172, #195, #205, #283`): Atomic Two-End Relocation Lifecycle across verification, turns, chief rulings, chief-copy synthesis, selective `--only` approval, and `lost` sentence checks, with provisional single-`Mark` assumptions explicitly bounded.
- **Counterevidence and constraints**
  - `docs/the-mark.md:132-182` explicitly marks the single-`Mark` wire shape provisional and enumerates the three premises that would trigger migrating to a composite two-part mark (`TODO/move-is-a-composite-mark.md`).

### DP9 -- Stateless human pause/resume ledger (`human.toml`), `code concern` sibling collapsing, and `f`-place matter digest gates

- **Structural job and sites**
  - Responsibility: Pause Stage 5 folding when a role files `human-review-necessary` or alters file-header `f`-series matter (copyright/license/SPDX/interpreter lines), record the human's ruling via CLI without adding a waiting state to `Place`, collapse duplicate `code concern` questions across sibling roles at the same address, and resume folding once answered.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `src/comment_review/flows/human.py`, `src/comment_review/commands/{human,check}.py`, `src/comment_review/flows/{verify,bus}.py`.
  - Defining sites: `docs/the-turn.md:125-140`; `docs/decision-log.md:7884-7908` (`Process: #197, #198, #199, #434`); `src/comment_review/flows/human.py:42-225, 254-376, 393-588`; `src/comment_review/commands/human.py:155-351`.
  - Representative sites: `src/comment_review/commands/check.py:168-175, 220-232`; `src/comment_review/flows/verify.py:190-194`; `src/comment_review/flows/bus.py:214-219, 367-372, 559-563`.
- **Currently in use**
  - Explicitly declared Stateless Rollback + External Answer Ledger (`human.toml` holding `[[answer]]` entries with `(role, at, question, answer)`, matched in `flows/human.py:254-376`).
  - Three distinct matching and lifecycle policies multiplexed onto the same `HumanQuery` / `HumanAnswer` 4-field schema:
    1. Ordinary `human-review-necessary` marks/turn-answers: exact `(role, at, question)` match; even after an answer is recorded in `human.toml`, `collate`/`turn` still rolls back with exit `5` (`ASKS_THE_HUMAN`) and `"answered by the human (\"...\")"` until the asking role withdraws or replaces its `human-review-necessary` mark/answer (`flows/human.py:282-298`; `docs/the-turn.md:130-136`).
    2. `code concern` queries (`claim.settles.strip().lower() == "code concern"`): relaxed `(at, is_code_concern)` matching across sibling roles (`flows/human.py:309-375`), with `commands/human.py` omitting `--role` to record answers for every asking sibling role (`flows/human.py:502-550`); still requires each asking role to replace its `human-review-necessary` mark/answer (`clean` or prose mark) before folding proceeds.
    3. `f`-place matter approvals (`flows/human.py:69-70, 109-225`): synthesized dynamically from non-`clean` `f`-series proposals/recasts with a 12-hex SHA-256 text digest embedded inside the `question` string (`"approve this <name> [<digest>] to the file's matter: <reason>"`), detected by string prefix/substring in `_is_matter_approval` (`flows/human.py:187-196`); unlike role queries, an affirmative answer (`AFFIRMATIVE` set at `flows/human.py:56-66`) clears the gate immediately on re-run without modifying the mark, while a non-affirmative answer becomes a `Problem` refusal (`ExitCode.BROKEN`).
- **Expected to be in use**
  - Project expectation (`docs/the-turn.md:125-140`; `Process: #197-#199, #434`): Stateless External Approval Ledger authored and inspected exclusively via `comment-review.py human` (`--show` and recording flags), keeping `Place` free of human-wait states.
- **Counterevidence and constraints**
  - Embedding `[<12-hex digest>]` in the synthetic `question` string binds approval to the exact proposed `f`-place replacement text while keeping `human.toml` to a single `[[answer]]` record format (`flows/human.py:92-99`).

---

## Structural job category 5: Governance gates, witness verification, and release assembly

### DP15 -- Independent-oracle gates, self-firing witness tests, and source-to-plugin release assembly

- **Structural job and sites**
  - Responsibility: Verify structural invariants (no backdoor file flags, valid CLI invocations in skill prose, tool frontmatter limits, row-table dispatch, single draft-tree builder, no `MasterProof` in `transcribe`, CLI-only smoke fixtures, Python 3.11 syntax compatibility) with gates that prove they can fail, and assemble `plugins/comment-review/` wholesale from `src/`.
  - Context: Revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `tests/gates/`, `tests/test_*.py`, `scripts/`, `plugins/comment-review/`.
  - Defining sites: `docs/gates.md:1-108`; `docs/decision-log.md:8018-8047` (`Process: #441, #442`); `.claude/rules/shipped.md:14-46`; `scripts/release.py:1-79`.
  - Representative sites: `tests/gates/test_shipped_no_backdoors.py:1-124`; `tests/gates/test_skill_commands.py:1-394`; `tests/gates/test_agent_tools.py:1-327`; `tests/gates/test_smoke_fixture.py:466-581, 751-1068`; `tests/gates/test_tables_name_the_rows.py:1-44`; `tests/test_areas.py:49-100`; `tests/test_chief_copy.py:59-103`; `tests/test_no_second_draft_path.py:27-68`; `scripts/check_shipped_syntax.py`; `scripts/smoke_fixture.py:1-800`.
- **Currently in use**
  - Explicitly declared Independent-Oracle Gate + Negative Witness Test pattern (`docs/gates.md:96-105`), where each gate pairs its positive repository scan against synthetic bad inputs (`TestThe...ItselfFires` / `test_*_itself_fires`) proving the check rejects violations.
  - Explicitly declared Wholesale Release Assembly (`scripts/release.py:1-79` wiping and rebuilding `plugins/comment-review/` from `src/plugin/`, `src/comment_review/`, and `src/comment-review.py` at release time; `.claude/rules/shipped.md:36-45`). Note that at revision `923af987166d2706cc0c8d83cb93727d299ed5eb`, `plugins/comment-review/` has not yet been rebuilt since `a2aca702` (`0.2.4-beta.13`), while all gates inspect `src/`.
  - Split placement and test framework across architectural/system gates:
    - Older and `systems`-lane gates under `tests/gates/` (`test_agent_tools.py`, `test_shipped_no_backdoors.py`, `test_skill_commands.py`, `test_smoke_fixture.py`, `test_tables_name_the_rows.py`, etc.) use `unittest.TestCase` (discoverable by both `pytest` and `unittest discover`, per `AGENTS.md`).
    - Structural gates added or maintained alongside backend modules (`tests/test_areas.py`, `tests/test_no_second_draft_path.py`, and `test_transcribe_module_has_no_master_proof_reference` in `tests/test_chief_copy.py:90-103`) live outside `tests/gates/` as plain `pytest` functions (not discovered by `unittest discover tests/gates`).
- **Expected to be in use**
  - Project expectation (`docs/gates.md:96-108`; `AGENTS.md`; `.claude/rules/shipped.md:36-45`; `Process: #441, #442`): Independent-Oracle Gates with Negative Witnesses across every structural invariant, clear ownership/location of gate suites, and release-time assembly of `plugins/comment-review/` via `scripts/release.py`.
- **Counterevidence and constraints**
  - `.claude/rules/shipped.md:38-41` explicitly specifies that `plugins/` is rebuilt and committed at release (`scripts/release.py`) and is not expected to mirror `src/` on intermediate development commits; `AGENTS.md` designates `uv run pytest -q` as the test runner.

---

## Uncertain classifications

1. **Relationship between the restored 0.2.4 cue-addressed desk/CLI architecture and `decision-log.md Process: #427` (`2026-12-23`)**:
   - `docs/decision-log.md:7780-7803` (`Process: #427`) records an architectural ruling to replace the cue/mark/fold middle with git worktrees and `git merge-file` (`the git middle`), while `Process: #434-#443` (`2026-12-24` to `2026-12-25`) and the three `0.2.4-restore-desk-cli-*.md` plans explicitly restore and complete the cue-addressed desk/CLI/chief-copy architecture on `feat/0.2.4-what-a-reviewer-is-handed`. Discovery did not settle which components of `desk/` and `flows/` are treated as permanent vs transitional for `0.2.4` beyond what `docs/the-mark.md` and `docs/design/` explicitly mark provisional.
2. **`flows/chief_copy.py` companion-mark decomposition for edited/recast `MoveMark` ends (DP7, DP8)**:
   - When an agreed `Move` has concurrent edits or a chief recast at its origin or destination, `_marks_for_move` (`src/comment_review/flows/chief_copy.py:236-720`) synthesizes `[MoveMark, *companion_PatchMarks_or_DropMarks]` (including token-diff or `_vacate_and_append_patches` fallback). Evidence did not settle whether this multi-mark synthesis is an intended permanent adapter pattern over `EditCopy` or a workaround for `MoveMark` carrying fixed `change` / `raw_text` fields under the provisional single-`Mark` representation (`docs/the-mark.md:132-182`).
3. **Provisional `assert_addresses_held` documentation vs implementation (DP13)**:
   - `docs/design/results/README.md:60-172` specifies a `{cue -> anchor}` map check (`Process: #104`) under "What is provisional", whereas `src/comment_review/flows/revise.py:216-265` compares `known_addresses` sets before and after `bind(..., absent=True)`. Evidence did not settle whether set-equality is the settled `0.2.4` contract or an unfinished migration to anchor-identity checking.

---

## Questions for the review perspectives

- **`architecture` -- DP1, DP12**: Does importing `comment_review.reading.rust.scanner.comment_scanner` and `first_literal` and branching on `if definition.reader == "rust-lexical":` inside `src/comment_review/desk/evaluate/passes.py:47, 52, 642-664, 770-773` violate the language-isolation rule in `.claude/rules/backend.md:47-54` ("All per-language rules belong to that language's reader package and its language definition file"), even though `tests/test_areas.py:9` permits `desk` to import `reading`?
- **`architecture` -- DP4, DP7**: `collate` (`src/comment_review/commands/collate.py:162-168`), `turn` (`src/comment_review/commands/turn.py:159-165`), and `disposition` (`src/comment_review/commands/disposition.py:203-209`) each coordinate multi-artifact persistence (`write_chief_copy` then `save_proof`, or `save_proof` then `save_next_batch`) outside `flows/bus.py`, and `admit` re-runs across `_verify_round_trip`, `transcribe_copy`, `stage open`, `stage close`, and `replay`. Are persistence transaction ownership and re-admission responsibilities placed in the right layer?
- **`architecture` -- DP10**: `open_stage` creates `<run-dir>/root<stage>` git worktrees (`src/comment_review/flows/stage.py:319-373`), `_views_through_stage` (`src/comment_review/flows/stage.py:785-791`) requires every prior stage's `root<prev>` directory to remain on disk when closing a later stage, and worktree removal is left to manual `git worktree remove --force` commands in `src/plugin/skills/comment-review/SKILL.md:429-433` and `references/write.md:41-42, 84-86`. What owns worktree lifecycle cleanup when a run aborts mid-stage or an agent skips manual cleanup?
- **`architecture` -- DP15**: Should structural invariant gates added in `tests/test_chief_copy.py:59-103` (`test_transcribe_module_has_no_master_proof_reference`), `tests/test_no_second_draft_path.py:27-68`, and `tests/test_areas.py:49-100` live alongside the `unittest.TestCase` gate suite in `tests/gates/` or remain split across `tests/`?
- **`workflow` -- DP2, DP14**: Reader-backed files go through deterministic CLI containers (`mark`, `diff_mark`, `collate`, `turn`, `disposition`, `stage close`, `proof`, `prove_unchanged`), whereas freeform files (`src/plugin/skills/comment-review/SKILL.md:634-666`; `references/freeform.md:10-33, 62-90`; `references/write.md:70-89`) rely on direct JSON authoring (`findings.json`, `decided_<stage>.json`) and LLM hunk-merging into `freeform/draft/<path>` (which `_stage_tree` overlays at `src/comment_review/flows/stage.py:349`, while `replay` at `stage.py:990-1023` does not). Do the two pipelines fit together coherently across multi-stage runs, Stage 7a `lost`, and Stage 7b selective approval?
- **`workflow` -- DP5**: In `src/comment_review/flows/stage.py:1244-1258`, `has_downstream_readers` expands an empty `later.series == ()` to `ADDRESSED = ("a", "b", "c", "f")`. When stage `4a` (`ownership-context`, series `()` or `"f"`) proposes a mark on `f0` or `a0` and `4c` has `series == ()`, how do `downstream_readers=True`, `f`-place human matter approval (`src/comment_review/flows/human.py:109-225`), and `distribute.handed` omitting `f` slots from seeded `4c` copies interact?
- **`workflow` -- DP9**: Ordinary and `code concern` answers in `human.toml` keep returning exit `5` (`ASKS_THE_HUMAN`) on `collate`/`turn` until the asking role withdraws or replaces its `human-review-necessary` mark/answer, whereas `f`-place matter approvals clear in place on re-run (`src/comment_review/flows/human.py:163-184, 282-298`; `src/plugin/skills/comment-review/SKILL.md:494-536, 567-573`). Does `SKILL.md`'s Stage 5 dispatch loop handle both resume behaviors without getting stuck or re-prompting the human?
- **`domain` -- DP5**: In `src/comment_review/desk/evaluate/passes.py:416-423`, when all proposers withdraw on a turn (`not sides` and `any(text != place.base for text in prior_sides.values())`), `answers_pass` sets `State.CONTESTED` with `sides=prior_sides` and `question=Question.ESCALATION`. Does restoring withdrawn sides onto `place.sides` preserve every invariant expected by `DispositionsWritten` (`src/comment_review/flows/bus.py:451-535`), `proof_views.py`, and `synthesize_chief_copy` (`src/comment_review/flows/chief_copy.py:722-782`)?
- **`domain` -- DP7, DP8**: In `src/comment_review/flows/chief_copy.py:236-720`, `_marks_for_move` synthesizes `MoveMark` plus companion `PatchMark`/`DropMark`s (and `_narrow_move_clauses` narrows `MoveMark.change` line-by-line) to satisfy `_verify_round_trip` (which compares `_norm_eol(folded) != _norm_eol(expected)` at `chief_copy.py:908`). Are there valid closed `MasterProof` move + recast/compose states where `_marks_for_move` cannot synthesize a round-tripping `EditCopy`, or where `--only` filtering in `src/comment_review/flows/transcribe.py:170-234` and `lost` tracking in `src/comment_review/flows/lost.py:113-138` see narrowed or split move marks differently from the closed `MasterProof`?
- **`domain` -- DP13**: `stage close` and `proof --jacket` write `imprimatur.json`, `<rel>.diff`, and `<rel>.diff3` directly into the draft output directory (`src/comment_review/flows/stage.py:886, 897, 1020-1022`), and `src/comment_review/flows/lost.py:58-65` filters `overlay.rglob("*")` solely by checking `if not (repo / rel).is_file(): continue`. What happens if a target repository tracks a file named `imprimatur.json` or `<path>.diff`?
- **`implementation` -- DP2, DP11, DP16**: Examine the cross-command inconsistencies in `@path` expansion (`src/comment_review/commands/human.py:65, 298-301` running `expand_args` after `_validate_args` vs `mark.py:75-85, 169`, `diff_mark.py:48-57, 128`, and `disposition.py:52, 129`), the duplicated shard-answer loading/overlap check in `commands/turn.py:116-145` and `commands/human.py:192-224`, and exit-2 error messages printed to `stdout` in `commands/proof.py:95-103, 123-125, 146-149` and `commands/lost.py:47-48, 60-61` vs `stderr` elsewhere.
- **`implementation` -- DP3**: Examine the table-bypass branches in `src/comment_review/flows/diff_mark.py:87-88` (`question is Question.ESCALATION and instruction == "agree"`), `src/comment_review/desk/proof/answer.py:318, 329-340` (`AgreeAnswer`), and `src/comment_review/flows/bus.py:489-534` (`isinstance(disposition, RecastRuling)`).
- **`implementation` -- DP6**: Examine why `_unify_wraps` (`src/comment_review/desk/evaluate/passes.py:870`) applies only across roles and not in `composed_side` (`passes.py:114`) or `flows/answers.py:336`, and why `flows/bus.py:704-725` normalizes inputs with `_terminated` before `differences.diff3` while `flows/proof_views.py:66, 153, 210` passes unnormalized strings to `differences.diff3`.
- **`names` -- DP2, DP7, DP9, DP10, DP14**: Check role, artifact, and placeholder naming consistency across code and prose: `EditCopy(role="copy-chief")` vs `CHIEF = "chief"` (`src/comment_review/flows/chief_copy.py:42` vs `src/comment_review/desk/proof/disposition.py:32`), `<run-dir>/proof_<stage>` vs `<run-dir>/proof` vs `<stage>.proof.json` (set draft directories vs serialized `MasterProof` JSON), `<script>` in `src/plugin/skills/comment-review/references/compact.md:46-64` vs `<skill>/scripts/comment-review.py` in sibling references, and `passes.py:509` (`keep_movers`) vs `docs/the-turn.md:170-180`.

---

## Coverage

- **Examined in full or governing sections**:
  - Governing requirements & design docs: `AGENTS.md`, `GEMINI.md`, `.claude/rules/design.md`, `.claude/rules/backend.md`, `.claude/rules/agents.md`, `.claude/rules/shipped.md`, `docs/plans/0.2.4-restore-desk-cli-backend.md`, `docs/plans/0.2.4-restore-desk-cli-systems.md`, `docs/plans/0.2.4-restore-desk-cli-agents.md`, `docs/the-turn.md`, `docs/the-mark.md`, `docs/addressing.md`, `docs/gates.md`, `docs/limitations.md`, `docs/design/README.md`, `docs/design/binder/README.md`, `docs/design/concordance/README.md`, `docs/design/results/README.md`, `docs/decision-log.md` (lines 7750-8072 covering `Process: #424-#443`).
  - CLI & entry points: `src/comment-review.py`, `src/comment_review/__main__.py`, `src/comment_review/commands/{addresses,check,collate,diff_mark,disposition,gather,human,lost,mark,proof,prove_unchanged,report,stage,topology,turn}.py`.
  - Flows: `src/comment_review/flows/{answers,bus,chief_copy,diff_mark,distribute,fan_out,fill,gather,human,imprimatur,jacket,lost,on_the_page,places,proof_io,proof_setter,proof_views,prove_unchanged,reading_context,report,revise,stage,topology,transcribe,verify}.py`.
  - Desk (middle): `src/comment_review/desk/{collator,stages,topology}.py`, `src/comment_review/desk/evaluate/{move,passes}.py`, `src/comment_review/desk/work/fold.py`, `src/comment_review/desk/marks/{rules,table}.py`, `src/comment_review/desk/answers/table.py`, `src/comment_review/desk/dispositions/table.py`, `src/comment_review/desk/proof/{answer,disposition,edit_copy,mark,master_proof,move,place,sheet,state}.py`.
  - Read-end, write-end, machine, leaves: `src/comment_review/{differences,exceptions}.py`, `src/comment_review/binder/{binder,page}.py`, `src/comment_review/docket/docket.py`, `src/comment_review/results/{compositor,galley}.py`, `src/comment_review/machine/repo.py`, `src/comment_review/reading/{language,readers}.py`.
  - Plugin prose: `src/plugin/skills/comment-review/SKILL.md`, `src/plugin/skills/comment-review/references/{compact,freeform,review,reviewer-brief,write}.md`, `src/plugin/agents/comment-review-{block-context,compact,function-context,module-context,ownership-context,review}.md`.
  - Scripts & gates: `scripts/release.py`, `scripts/smoke_fixture.py` (lines 1-800), `tests/test_areas.py`, `tests/test_chief_copy.py` (lines 1-120), `tests/test_no_second_draft_path.py`, `tests/gates/{test_agent_tools,test_shipped_no_backdoors,test_skill_commands,test_smoke_fixture,test_tables_name_the_rows}.py`.
- **Collection filters**:
  - Focused on files in the run record's Scope (`src/comment_review/`, `src/comment-review.py`, `src/plugin/`, `scripts/`, `tests/`) and governing requirements; excluded `vocabulary.md` in the work folder per independence rule.
- **Unread coverage gaps**:
  - Per-language lexer internals under `src/comment_review/reading/python/` and `src/comment_review/reading/rust/` (beyond `reading/language.py`, `reading/readers.py`, and their calls from `desk/evaluate/passes.py`), `src/comment_review/index/`, `src/comment_review/commands/referrers.py`, `src/comment_review/wire.py`, and `src/comment_review/constants.py`.
  - `scripts/smoke_fixture.py` lines 801-end and `scripts/smoke_middle.ps1` (examined structurally via `tests/gates/test_smoke_fixture.py`), plus dev utilities `scripts/{check_shipped_syntax,check_vocabulary,dead_sweep,fetch_corpora,find_llm_repos,render_page,vocabulary_sweep}.py`.
  - Unit test bodies under `tests/` outside the gate/boundary tests listed above, generated output under `plugins/comment-review/` (verified via git log and `.claude/rules/shipped.md`), and out-of-scope directories `prototype/`, `evidence/`, `evals/`, and `corpora/`.

---

## Collated splits, newly observed entries, and collated statuses

### DP4.1 -- In-process message bus and single-round in-memory `Fold` Unit of Work

- **Structural job and sites**: Execute one Stage 5 evaluation round (`CopiesReturned`, `AnswersReturned`, `DispositionsWritten`) over isolated in-memory copies of `Place` and `Move` records so any validation failure, domain refusal, or pending human prompt rolls back cleanly without partial mutations (`Revision 923af987166d2706cc0c8d83cb93727d299ed5eb`; defining sites: `docs/the-turn.md:391-455`, `src/comment_review/desk/work/fold.py:25-118`, `src/comment_review/flows/bus.py:78-261, 613-636, 752-756`; representative sites: `src/comment_review/flows/verify.py:99-225`).
- **Currently in use**: Explicitly declared In-Process Message Bus (`HANDLERS` in `flows/bus.py:171-183`) driving `Fold` (`desk/work/fold.py:25-118`) over freshly cloned `_places_on` / `_moves_on` records, paired with `verify.admit`'s query-stripped trial fold (`verify.py:198-200`) to surface human prompts and mark conflicts together.
- **Expected to be in use**: Project expectation (`docs/the-turn.md:391-447`): side-effect-free in-memory Unit of Work per bus dispatch.
- **Counterevidence and constraints**: `_on_copies` intentionally runs a trial `Fold` with queries stripped so one `collate` call reports all structural conflicts alongside human asks.

### DP4.2 -- Cross-invocation incremental `disposition` state persistence and multi-artifact CLI round commits

- **Structural job and sites**: Chain multiple single-ruling `disposition` CLI invocations across intermediate `ruling<k>.json` `MasterProof` snapshots and persist `{chief_copy, master_proof, next_batch + shard_batches}` atomically when a round advances or closes (`Revision 923af987166d2706cc0c8d83cb93727d299ed5eb`; defining sites: `docs/plans/0.2.4-restore-desk-cli-backend.md:56-68`, `src/comment_review/flows/bus.py:420-580`, `src/comment_review/commands/report.py:109-172`; representative sites: `src/comment_review/commands/collate.py:162-170`, `src/comment_review/commands/turn.py:159-170`, `src/comment_review/commands/disposition.py:187-217`, `src/comment_review/desk/evaluate/move.py:130-131, 256-277`).
- **Currently in use**: Partial / misapplied incremental snapshot persistence: each `disposition` call persists post-disposition `State.STANDS`, `Placement.FINAL`, and `decide_ends`-pruned `Place.filed` lists onto `ruling<k>.json`, validates subsequent rulings against that closed post-disposition state (`bus.py:465, 481`), checks `corrections_in_rulings` only on the current call's `applied` list (`bus.py:559`), and repeats multi-file commit sequences across `commands/{collate,turn,disposition}.py`.
- **Expected to be in use**: Project and problem-shape expectation (`SKILL.md:608-628`, `.claude/rules/design.md:46`): pre-disposition role state preserved separately from accumulated dispositions until stage close, committed through one `flows/` persistence owner.
- **Counterevidence and constraints**: Running `write_chief_copy` before `save_proof` (`commands/report.py:109-128`) prevents leaving a closed `MasterProof` on disk if chief-copy synthesis raises `CannotSynthesizeChiefCopy`.

### DP11.1 -- Disjoint file-partitioned sharding of edit copies, arrival pages, and turn slots

- **Structural job and sites**: Partition pages and carried-forward turn slots across parallel role shards without overlapping file/place ownership, including out-of-scope move destination pages (`Revision 923af987166d2706cc0c8d83cb93727d299ed5eb`; defining sites: `src/comment_review/flows/topology.py:89-165`, `src/comment_review/flows/fan_out.py:46-242`, `src/comment_review/flows/answers.py:141-183`; representative sites: `src/comment_review/flows/verify.py:515-565`).
- **Currently in use**: Uniform Greedy Weight-Balanced File Partitioning (`_deal`, `_deal_arrivals`, `shard_batches`) enforced by `OverlappingShards` / `UncoveredPage` and `_received_problems`.
- **Expected to be in use**: Project expectation (`flows/fan_out.py:20-24`): disjoint file-level shard assignment across Stage 4 and Stage 5.
- **Counterevidence and constraints**: `shard_batches` deliberately omits empty shards (`flows/answers.py:148, 179-181`) so shards with zero carried-forward slots are not re-dispatched.

### DP11.2 -- Turn-shard batch file lifecycle and `ROLE=PATH` shard-answer gather

- **Structural job and sites**: Persist and clean up per-shard turn batch files across re-collations and `stage reopen`, and merge returned `ROLE=PATH` shard answer files with uniform overlap and unasked-role validation (`Revision 923af987166d2706cc0c8d83cb93727d299ed5eb`; defining sites: `src/comment_review/commands/report.py:150-172`, `src/comment_review/flows/stage.py:660-710`; representative sites: `src/comment_review/commands/turn.py:116-145`, `src/comment_review/commands/human.py:192-224`, `src/comment_review/commands/check.py:189-219`, `src/comment_review/flows/diff_mark.py:138-151`, `src/plugin/skills/comment-review/SKILL.md:538-555`).
- **Currently in use**: Ad-hoc caller loops: `save_next_batch` writes non-empty shard files without unlinking stale shard files at that stem, `stage reopen` `_discard` leaves `<stage>_batch*.json` on disk, and four callers duplicate turn-answer loading and `slot_key` overlap loops with diverging checks.
- **Expected to be in use**: Project expectation (`flows/proof_io.py:20-25`, `docs/plans/0.2.4-restore-desk-cli-backend.md:75-77`): deterministic shard-batch cleanup before writing/reopening and one shared `flows/` turn-answer loader/merger.
- **Counterevidence and constraints**: `turn` derives sent slots from `MasterProof` without `--sent` (`commands/turn.py:23-25`), while still sharing the same `ROLE=PATH` answer envelope and disjoint `slot_key` invariant as `human`.

### DP12.1 -- Read-path language registry, flat ordinal cue addressing, dual-page redaction, and `Imprint` admission

- **Structural job and sites**: Lex supported languages via registered bindings, assign flat ordinal `path@cue` addresses, redact empty slots in saved binders, and enforce `(sha, language, reader)` `Imprint` identity across containers (`Revision 923af987166d2706cc0c8d83cb93727d299ed5eb`; defining sites: `docs/addressing.md:14-188`, `src/comment_review/reading/language.py:17-67`, `src/comment_review/reading/readers.py:21-176`; representative sites: `src/comment_review/binder/page.py:64-327`, `src/comment_review/binder/binder.py:28-256`, `src/comment_review/flows/reading_context.py:21-170`).
- **Currently in use**: Uniform `INSTALLED_REGISTRY` + `INSTALLED_BINDINGS` plugin registry, provisional `Page`/`RedactedPage` (`bind(..., absent=...)`), and `Imprint` admission guards.
- **Expected to be in use**: Project expectation (`.claude/rules/backend.md:28-61`, `docs/design/binder/README.md:30-91`): registry-dispatched reading and `Imprint` verification at container load boundaries.
- **Counterevidence and constraints**: `docs/design/binder/README.md:87-91` records `bind(..., absent=...)` redaction placement as explicitly provisional (`Process: #107`).

### DP12.2 -- Per-language comment-delimiter and scanner isolation between `reading/` and `desk/`

- **Structural job and sites**: Strip language-specific comment openers, continuation markers, and closing delimiters for both claim matching and wrap-equivalence comparison without leaking per-language scanner rules outside `reading/<lang>/` (`Revision 923af987166d2706cc0c8d83cb93727d299ed5eb`; defining sites: `.claude/rules/backend.md:47-54`, `src/comment_review/reading/comment.py:486-506, 640-766`; representative sites: `src/comment_review/desk/evaluate/passes.py:46-53, 629-782`, `src/comment_review/reading/readers.py:35-43, 122-151`).
- **Currently in use**: Duplicated / leaked implementation: `reading/comment.py:496-500` and `desk/evaluate/passes.py:52, 629-773` both branch on `definition.reader == "rust-lexical"`, and `passes.py` imports `reading.rust.scanner.comment_scanner` and `first_literal` while near-copying `_comment_fragment` into `_delimited_body` (introducing `C1`).
- **Expected to be in use**: Project expectation (`.claude/rules/backend.md:47-54`): per-language scanner dispatch owned by `ReaderBinding` / `reading/<lang>/` and exposed through `reading/comment.py` without language branches or copied delimiter slicing in `desk/`.
- **Counterevidence and constraints**: `tests/test_areas.py:9, 195` permits `desk` to import the `reading` leaf as a whole, so the AST area gate does not guard language-specific submodules inside `reading/`.

### DP13.1 -- Single-door transactional page drafting (`revise.pull`) and `prove_unchanged` code-preservation verification

- **Structural job and sites**: Stage altered reader-backed pages into an isolated scratch tree with `assert_addresses_held` rollback and verify executable-token and line-ending preservation against `<repo>` (`Revision 923af987166d2706cc0c8d83cb93727d299ed5eb`; defining sites: `docs/design/results/README.md:31-172`, `src/comment_review/flows/revise.py:85-292`, `tests/test_no_second_draft_path.py:27-68`; representative sites: `src/comment_review/flows/proof_setter.py:141-280`, `src/comment_review/flows/prove_unchanged.py:56-162`, `src/comment_review/results/{galley,compositor}.py`).
- **Currently in use**: Uniform Single-Door Transactional Staging Pipeline (`revise.pull` -> `proof_setter.run` -> `assert_addresses_held` with `BaseException` cleanup), enforced by `test_no_second_draft_path.py`, paired with `prove_unchanged`.
- **Expected to be in use**: Project expectation (`Process: #424, #442`, `.claude/rules/backend.md:63-67`): single-door transactional setting and lexical preservation proof.
- **Counterevidence and constraints**: `flows/revise.py:216-265` checks `known_addresses` set equality while `docs/design/results/README.md:60-172` explicitly marks `{cue -> anchor}` checking provisional (`"The code does not do this yet"`, `Process: #104`).

### DP13.2 -- Set-proof directory bundle assembly, sidecar placement, and `Schedule.role` / `Pulled.set_by` provenance

- **Structural job and sites**: Package drafted source pages alongside cumulative `imprimatur.json` and `.diff`/`.diff3` comparison views across `proof`, `stage close`, `stage open`, and `lost` without corrupting repository-relative file namespaces or carrying dead provenance (`Revision 923af987166d2706cc0c8d83cb93727d299ed5eb`; defining sites: `src/comment_review/flows/revise.py:8-12`, `src/comment_review/commands/proof.py:24-27, 176-180`; representative sites: `src/comment_review/flows/stage.py:348, 864-898, 1016-1022`, `src/comment_review/flows/imprimatur.py:22-30`, `src/comment_review/flows/proof_views.py:84-112, 166-239`, `src/comment_review/flows/lost.py:58-65`, `src/comment_review/docket/docket.py:78-84, 103`, `src/comment_review/flows/revise.py:54-67, 294-311`).
- **Currently in use**: Competing callers (`commands/proof.py`, `stage._close`, `stage._replay`, `stage._build`) inject `imprimatur.json` and `<rel>.diff`/`.diff3` directly into drafted repo trees and live `root<stage>` worktrees (with `_close` omitting prior-stage `documented` cues in `proof_<stage>/imprimatur.json` per `C5`, and `lost.py` filtering `overlay.rglob("*")` heuristically via `(repo / rel).is_file()`), while `Schedule.role` -> `Pulled.set_by` (`P25`) and `proof_views.save_docket` (isolated `I8`) remain wired with zero terminal consumers.
- **Expected to be in use**: Project and problem-shape expectation (`flows/revise.py:8-12`, `.claude/rules/design.md:19-26, 62-67`, `Process: #429, #438`): one shared cumulative set-proof bundle builder keeping metadata sidecars separated (or explicitly manifested) from repository paths, with dead reversal/docket carryovers removed.
- **Counterevidence and constraints**: `prove_unchanged` already accepts `--drafts` and `--imprimatur` as separate CLI paths (`references/write.md:71-72`), so co-locating sidecars inside `--drafts` is not required by the preservation gate.

### DP14.1 -- Two-tier subagent tool-permission partition and pre-write read-only Proofreader gate

- **Structural job and sites**: Prevent the pre-write Proofreader from mutating files while ensuring candidate set proofs and freeform drafts are proofread before Stage 7a human review and after selective Stage 7b `--only` filtering prior to writing `<repo>` (`Revision 923af987166d2706cc0c8d83cb93727d299ed5eb`; defining sites: `docs/decision-log.md:7966-8004` `Process: #438, #439`, `src/plugin/agents/comment-review-review.md:1-40`, `tests/gates/test_agent_tools.py:19-26, 136-194`; representative sites: `src/plugin/skills/comment-review/SKILL.md:769-780, 822-837`, `src/plugin/skills/comment-review/references/write.md:45-64`).
- **Currently in use**: Uniform Two-Tier Tool-Capability Partition (5 writer roles vs read-only `comment-review-review` omitting `Write`/`Edit`, enforced by `test_agent_tools.py` with negative witnesses).
- **Expected to be in use**: Project expectation (`Process: #438, #439`): least-privilege read-only Proofreader gate running over candidate files before working-tree mutation.
- **Counterevidence and constraints**: Claude Code permissions are tool-level rather than path-scoped, requiring `Write`/`Edit` on Stage 4/6 agents that create `@path` `.txt` scratch inputs or freeform copies.

### DP14.2 -- Stage packet workspaces, Stage 6 actor configuration, stage deal enforcement, and prompt-scripted freeform/worktree orchestration

- **Structural job and sites**: Hand subagents consistent single-sourced packets, workspace paths, actor identities, enforced stage deals (`series`, `cap`, `admits`), and CLI-backed workflows across Stages 1-8 (`Revision 923af987166d2706cc0c8d83cb93727d299ed5eb`; defining sites: `.claude/rules/agents.md:1-30`, `src/plugin/skills/comment-review/SKILL.md:57-79, 317, 385-434, 538-666, 698-765`; representative sites: `src/plugin/skills/comment-review/references/{reviewer-brief,freeform,compact,write}.md`, `src/comment_review/flows/{fill,verify,bus}.py`, `src/plugin/agents/comment-review-module-context.md:101`).
- **Currently in use**: Split / ad-hoc prompt orchestration: `FREEFORM DIR` doubles as every reader-backed dispatch's general `@path` / `proof --copy` scratch folder (`SKILL.md:395, 546`, contrasting `<scratch-dir>` in `compact.md:18`); Stage 6 configures `--stage 6=block-context` while dispatching `comment-review-compact`; `Stage.series`/`Stage.cap` act only as seed filters rather than admission guards on returned marks and `Stage.admits` is omitted from turn validation; freeform findings/decisions and `build`/`root<stage>` worktrees are hand-authored and torn down via prompt shell/JSON instructions (with `write.md:88-93` clobbering out-of-scope edits via `manuscript/`); and `compact.md` / `module-context.md:101` carry isolated placeholder/instruction drift.
- **Expected to be in use**: Project expectation (`.claude/rules/agents.md:18-30`, `docs/the-turn.md:541-560`, `Process: #193, #432, #434`): dedicated scratch workspaces separate from freeform mirrors, truthful stage actor attribution, enforced stage deal/admit invariants, and CLI-owned container validation and worktree lifecycle.
- **Counterevidence and constraints**: Freeform files lack lexical cue addresses (`docs/design/results/README.md:138-145`), requiring file-copy diffs while still permitting CLI validation of `findings.json`/`decided_<stage>.json` and CLI-managed worktrees.

### DP15.1 -- Self-firing negative-witness gate structure, lane-based gate placement, and `scripts/release.py` assembly

- **Structural job and sites**: Pair structural/release gates with synthetic negative witnesses proving each check can fail, keep gate ownership aligned with `docs/lanes.md` (`Process: #5`), and rebuild `plugins/comment-review/` wholesale from `src/` at release (`Revision 923af987166d2706cc0c8d83cb93727d299ed5eb`; defining sites: `docs/gates.md:1-108`, `docs/lanes.md`, `.claude/rules/shipped.md:36-45`, `scripts/release.py:1-79`; representative sites: `tests/gates/test_{shipped_no_backdoors,skill_commands,agent_tools,mark_shape,smoke_fixture}.py`, `tests/test_{no_second_draft_path,chief_copy,areas}.py`).
- **Currently in use**: Uniform Independent-Oracle + Negative-Witness test structure (`TestThe...ItselfFires` / `test_*_itself_fires`) running together under `uv run pytest -q`, with `scripts/release.py` assembling `plugins/` at release.
- **Expected to be in use**: Project expectation (`docs/gates.md:96-108`, `Process: #5, #441, #442`).
- **Counterevidence and constraints**: `.claude/rules/shipped.md:38-41` explicitly defers `scripts/release.py` rebuilds of `plugins/comment-review/` to release commits.

### DP15.2 -- Gate oracle scope completeness in `test_areas.py`, `test_tables_name_the_rows.py`, and `check_vocabulary.py`

- **Structural job and sites**: Ensure the import-area gate, row-table dispatch gate, and vocabulary ledger gate inspect the full domain surface their contracts claim to guard (`Revision 923af987166d2706cc0c8d83cb93727d299ed5eb`; defining sites: `.claude/rules/design.md:32-46`, `docs/the-turn.md:143-160`, `AGENTS.md:198-199`; representative sites: `tests/test_areas.py:49-55, 153-174`, `tests/gates/test_tables_name_the_rows.py:8-11, 30-33`, `scripts/check_vocabulary.py:85-86, 213-227`).
- **Currently in use**: Partial oracle coverage: `test_areas.py` omits `"machine"`, `"flows"`, `"commands"`, and `"concordance"` from non-command `FORBIDDEN` tuples (missing `desk/collator.py` and `results/compositor.py` importing `machine.repo`); `test_tables_name_the_rows.py` scans only enum attributes and five double-quoted literals (missing `"agree"`, `"correct"`, single-quoted strings, and subclass `isinstance` branches); and `check_vocabulary.py` splits `docs/vocabulary.md` at `## Retired` (line 14), leaving lines 15-593 unchecked against `src/` and `vocabulary.toml`.
- **Expected to be in use**: Project expectation (`docs/gates.md`): a gate claiming to enforce an architectural, table-dispatch, or vocabulary rule fails whenever a violation of that rule exists in the checked tree.
- **Counterevidence and constraints**: `test_tables_name_the_rows.py:8-11` documents its regex blind spots in its docstring, keeping the test's self-description honest without closing the unguarded `flows/` surface.

### DP17 -- Structural prose-paragraph wrap-folding across comment and docstring fragments

- **Structural job and sites**: Collapse soft line wraps inside comment and docstring prose into logical paragraphs while preserving structural/verbatim boundaries (fenced code blocks, doctests, lists, Markdown headings, tables, field entries, and hanging indents), both when testing wrap equivalence in Stage 5 (`_wrap_key`) and when accounting for surviving sentences in Stage 7a (`lost`) (`Revision 923af987166d2706cc0c8d83cb93727d299ed5eb`; defining sites: `src/comment_review/reading/prose.py:69-83, 100-155, 181-266`, `src/comment_review/desk/evaluate/passes.py:520-626`; representative sites: `src/comment_review/flows/lost.py:68-100`, `src/comment_review/desk/evaluate/passes.py:744-783`).
- **Currently in use**: Competing parallel implementations with diverging grammars: `reading/prose.py` (`fragment_paragraphs` / `_fold_entries`, used by `flows/lost.py`) toggles `in_fence = not in_fence` on inline `` ``` `` lines, folds `>>>`/`...` doctest lines into prose, recognizes `#` headings and `:param:`/`**name**:` fields, and tab-expands hanging indents; `desk/evaluate/passes.py` (`_section_runs`, used by `_wrap_key`) tracks matched fence lengths and inline fences via `_next_fence`, preserves `>>>`/`...` doctests verbatim, omits `#` headings and `:param:`/`**name**:` fields, and counts unexpanded `len(line) - len(line.lstrip(" \t"))`.
- **Expected to be in use**: Problem-shape and project expectation (`.claude/rules/design.md:50-51`, `reading/` leaf ownership): one shared structural prose-run / paragraph folder in `reading/prose.py` consumed by both wrap-equivalence evaluation and `lost` sentence extraction.
- **Counterevidence and constraints**: `_wrap_key` also records comment delimiter opener/prefix shape alongside prose runs so distinct comment styles do not unify across incompatible delimiters, which wraps rather than replaces shared prose-run folding.

### Collated pattern statuses

| Entry | Collated status | Findings / contrasts | Perspectives behind it | Not examined by |
| --- | --- | --- | --- | --- |
| `DP1` | demonstrated mismatch | `A6`, `N12` (`P23`, `P33`; contrasts `A17`, `N19`, `N21`; isolated `I13`) | architecture, implementation, names | workflow, domain |
| `DP2` | demonstrated mismatch | `W3`, `W6`, `A2`, `A8`, `D2`, `D7`, `I7`, `N8`, `N9` (`P2`, `P3`, `P9`, `P14`, `P17`, `P30`; contrasts `D14`, `N23`) | workflow, architecture, domain, implementation, names | none |
| `DP3` | demonstrated mismatch | `A9`, `D2`, `D5`, `I4`, `N2`, `N3`, `N7` (`P2`, `P3`, `P7`, `P26`, `P27`, `P28`; contrasts `D12`, `I19`, `N26`) | architecture, domain, implementation, names | workflow |
| `DP4.1` | sound match | `I17`, `N22`, `W15` | workflow, architecture, domain, implementation, names | none |
| `DP4.2` | demonstrated mismatch | `W3`, `W4`, `A1`, `A8`, `A9`, `D4` (`P1`, `P5`, `P15`) | workflow, architecture, domain | none |
| `DP5` | demonstrated mismatch | `W4`, `W5`, `A7`, `D4`, `D5`, `N9`, `N10`, `N11` (`P5`, `P6`, `P7`, `P30`, `P31`, `P32`; contrast `W15`; isolated `W12`/`A11`/`N15`) | workflow, architecture, domain, implementation, names | none |
| `DP6` | demonstrated mismatch | `W9`, `A5`, `D10`, `I2`, `I3`, `N16` (`P19`, `P20`, `P21`, `P22`; contrast `I18`) | workflow, architecture, domain, implementation, names | none |
| `DP7` | demonstrated mismatch | `W2`, `A1`, `D1`, `I1`, `I8`, `N1`, `N5`, `N7`, `N11` (`P1`, `P8`, `P24`, `P27`, `P32`; contrast `D13`; isolated `I8`, `I9`) | workflow, architecture, domain, implementation, names | none |
| `DP8` | demonstrated mismatch | `W2`, `W6`, `A1`, `A2`, `D1`, `I1`, `N2`, `N9` (`P1`, `P9`, `P26`, `P30`; contrast `W17`) | workflow, architecture, domain, implementation, names | none |
| `DP9` | demonstrated mismatch | `W3`, `A2`, `A8`, `D3`, `I5`, `N3`, `N4` (`P2`, `P4`, `P5`, `P9`, `P28`; contrast `D15`) | workflow, architecture, domain, implementation, names | none |
| `DP10` | demonstrated mismatch | `W1`, `W6`, `W7`, `W8`, `A2`, `A4`, `D6`, `D7`, `I6`, `N1`, `N6` (`P9`, `P10`, `P11`, `P12`, `P13`, `P24`, `P29`; contrasts `W14`, `W16`, `A15`, `A19`) | workflow, architecture, domain, implementation, names | none |
| `DP11.1` | sound match | `W17` | workflow, architecture, domain, implementation | names |
| `DP11.2` | demonstrated mismatch | `W8`, `A8`, `I5` (`P15`, `P16`) | workflow, architecture, domain, implementation | names |
| `DP12.1` | sound match | `W16`, `D17`, `N20`, `N21`, `N24` | workflow, architecture, domain, implementation, names | none |
| `DP12.2` | demonstrated mismatch | `W9`, `A5`, `I3` (`P19`; isolated `I15`, `I16`) | workflow, architecture, implementation | domain, names |
| `DP13.1` | sound match | `W13`, `W14`, `A16`, `D16`, `I21`, `N19`, `N25` (isolated `N17`) | workflow, architecture, domain, implementation, names | none |
| `DP13.2` | demonstrated mismatch | `W11`, `A3`, `A10`, `D6`, `I6`, `I8` (`P13`, `P25`; isolated `I8`, `I13`) | workflow, architecture, domain, implementation | names |
| `DP14.1` | sound match | `A18`, `I20` | workflow, architecture, implementation | domain, names |
| `DP14.2` | demonstrated mismatch | `W6`, `W7`, `W8`, `A2`, `A4`, `A7`, `D5`, `D7`, `I6`, `N5`, `N8`, `N12` (`P7`, `P8`, `P9`, `P11`, `P12`, `P14`, `P33`; isolated `W10`, `A13`/`N14`) | workflow, architecture, domain, implementation, names | none |
| `DP15.1` | sound match | `A16`, `A18`, `D12`, `I21` (isolated `I14`) | architecture, domain, implementation, names | workflow |
| `DP15.2` | demonstrated mismatch | `A6`, `A9`, `I4`, `N11` (`P3`, `P23`, `P32`) | architecture, implementation, names | workflow, domain |
| `DP16` | demonstrated mismatch | `A8`, `I7` (`P2`, `P17`, `P18`; isolated `I10`) | architecture, implementation | workflow, domain, names |
| `DP17` | demonstrated mismatch | `I3` (`P19`) | implementation | workflow, architecture, domain, names |
