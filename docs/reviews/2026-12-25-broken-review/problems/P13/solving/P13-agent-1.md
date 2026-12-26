# P13 Solution Candidates (`P13-agent-1`)

## Stepping back: Impossible by design (and dropped approaches)

P13 has two coupled structural causes:
1. **Shared path namespace**: If a directory `D` mirrors target-repository relative paths (`D/<rel>`), the entire relative-path space under `D` belongs to the target repository. No filename or suffix (`imprimatur.json`, `<rel>.diff`, `<rel>.diff3`, `findings.json`, `proof/`, `snippet.txt`) is guaranteed absent from an arbitrary target repository. Collision becomes **impossible by design** only when every target-repository content tree (`pages`, `root<stage>`, freeform file copies) and every tool-artifact or scratch tree (`imprimatur.json`, `.diff`/`.diff3` views, `@path` `.txt` scratch files) occupy **physically disjoint directory roots**.
2. **Parallel multi-stage derivation**: `stage._build` (`stage open`), `stage._close` (`stage close`), `stage._replay` (`proof --jacket`), and `commands/proof.py` (`proof --copy`) assemble `{drafted pages, cumulative imprimatur cues, comparison views}` through separate code paths, and `stage._close` never runs `prove_unchanged` against `<repo>` (`ORIGINAL ROOT`). Divergence between drafted pages, `imprimatur.json`, and `.diff`/`.diff3` views (`C5`) becomes **impossible by design** when one cumulative replay and bundle-assembly owner derives all three from the same stage chain and verifies `prove_unchanged` against `<repo>` before atomic publication.

**Dropped weak approaches**:
- *Extension or filename exclusion lists in `flows/lost.py` and `references/write.md`* (e.g., skipping `imprimatur.json` and `*.diff`/`*.diff3`): fails Criterion 1 whenever `<repo>` tracks `imprimatur.json` or golden `.diff`/`.diff3` fixtures, and leaves `<run-dir>/root<stage>` polluted.
- *Co-located `manifest.json` inside `<out>` listing drafted paths*: fixes `lost.py`'s `(repo / rel).is_file()` heuristic, but still shares one filesystem namespace between `<out>/manifest.json`, `<out>/imprimatur.json`, `<out>/<rel>.diff[3]`, and `<out>/<rel>` (failing Criterion 1 on repos tracking those names, leaving `root<stage>` polluted, and leaving `PROOF DIR` mixed for `addresses resolve --repo` and directory copy-back).

---

## Candidate 1 [BEST POSSIBLE END RESULT]: Structured Set-Proof Bundle (`<out>/{pages/, views/, imprimatur.json}`) + Unified Cumulative Chain Replay (`flows/set_proof.py`) + Disjoint `views<stage>/` & `SCRATCH DIR`

### How it works and how it changes the machinery

1. **Single set-proof bundle layout owner (`src/comment_review/flows/set_proof.py`, aligning with `DP13.1`, `DP13.2`, `DP1`)**
   Defines a `SetProof` layout value and atomic staging builder for every set-proof directory (`--out` of `proof --jacket` and `proof --copy`, and `<run-dir>/proof_<stage>` of `stage close`):
   - `<out>/pages/<rel>`: pure revise root built via `flows/revise.py:pull` (or copied from the replayed chain worktree's `revise.pull`-verified pages), holding **only** drafted target-repository pages at `<rel>` and zero sidecars. Exists as an empty directory when zero pages changed.
   - `<out>/views/<rel>.diff` and `<out>/views/<rel>.diff3`: comparison views written via `flows/proof_views.py` (`save_replay` or `save_copy`). Exists as an empty directory when zero views exist.
   - `<out>/imprimatur.json`: record of approved `a*` (docstring) and `f0` (interpreter-line) cues for the drafted pages in `<out>/pages/`, written at `<out>/imprimatur.json` outside `pages/` and `views/`.
   - **Atomic staging & code-preservation gate**: `set_proof` stages the entire bundle inside a temporary directory on the same volume outside `<repo>` (`dir=out.parent` when `not out.parent.is_relative_to(repo)`, else `dir=repo.parent` on the same drive so nested `run_dir`s inside `<repo>` such as `repo/.tmp_run` never trip `undraftable` while keeping `os.replace` same-volume), runs `flows.prove_unchanged.run(repo, staging / "pages", [repo / rel for rel in drafted_rels], approved=documented)` against the baseline root (`<repo>` for jacket/stage close; `--repo` for `--copy`), and refuses + deletes staging if `report.failures > 0` or any I/O error / `BaseException` occurs. Only after verification passes does it atomically publish `staging` to `<out>` via `os.replace`.

2. **Single cumulative multi-stage replay engine (`src/comment_review/flows/stage.py`, aligning with `DP10`, `DP13.2`)**
   Replaces the three divergent multi-stage builders (`_build`, `_close` + `_views_through_stage`, and `_replay` + `_replayed`) with one shared step runner (`_apply_chain` / `_replay_chain`):
   - Given `(tree, repo, run_dir, jacket, jacket_file, steps)` where each step is `(stage_name, chief_copy, only)`:
     1. Verifies `<repo>` against `original_binder.json` and `manuscript/` via `_verify_checkout_unchanged` (closing the gap where `_close` previously skipped `_verify_checkout_unchanged`).
     2. For each step in topology order: checks `_check_declined_shas` when `only is not None`, runs `transcribe_copy(copy, tree, only=only)`, runs `_verify_unseen` to verify and add unscoped move-arrival files to `original_binder.json`, runs `_set(docket, tree, run_dir)` (through `revise.pull`, keeping `revise.py` as the sole caller of `proof_setter.run` per `tests/test_no_second_draft_path.py`), accumulates `documented[schedule.path].update(step_documented.get(schedule.path, ()))` across **all** stages in `steps`, and appends `_stage_view(transcription, only=only)` to `views`.
   - **Three callers of the shared chain**:
     - `stage open` (`_open` / `_build`): runs `_apply_chain` for prior closed stages directly onto `<run-dir>/root<stage>`, overlays `<run-dir>/freeform/draft/` onto `<run-dir>/root<stage>`, and writes `proof_views.save_replay(run_dir / f"views{name}", repo, views)` into a sibling directory **`<run-dir>/views<name>/`** instead of `root<name>` (`stage.py:348`). `<run-dir>/root<name>` holds zero `.diff`/`.diff3` files. If `_open` fails, both `root<name>` and `views<name>` are removed; `stage reopen` (`_discard`) removes `views<name>` alongside `root<name>`. `open_stage` stdout includes `proof views <views_dir>` when a prior stage exists.
     - `stage close` (`_close`): validates `chief_copy` (role, stage, `dispatched == entry.dispatched`, and `transcribe_copy(chief_copy, stage_root)` against `stage_root`), then runs `_replay_chain` over `[*(prior closed stages in _chain(rows, stage)), (name, chief_copy, None)]` in a temporary worktree and writes `<run-dir>/proof_<name>/{pages/, views/, imprimatur.json}` via `set_proof.write_replay_bundle` (which runs `prove_unchanged.run` against `original_repo` using the cumulative `documented` map!). Only after `proof_<name>` is verified and atomically placed on disk does `_close` persist `Closed` into `jacket.json` (removing `proof_<name>` if `save_jacket` fails).
     - `proof --jacket` (`replay`): runs `_replay_chain` over all closed stages (with `accepted` from `--only`) and calls the **same** `set_proof.write_replay_bundle` into `--out`.
     - `proof --copy` (`commands/proof.py` -> `set_proof.pull_copy_bundle`): moves `transcribe_copy` + `revise.pull` + `imprimatur.save` + `proof_views.save_copy` + `prove_unchanged.run` out of `commands/proof.py` into `flows/set_proof.py:pull_copy_bundle`, leaving `commands/proof.py` a thin CLI adapter. `proof` stdout prints `<rel> -> <out>/pages/<rel>` per drafted page.
   - **Machinery deleted**:
     - `flows/stage.py`: deletes `_views_through_stage` (lines 767-796, also removing `stage close`'s requirement that earlier `root<prev>` worktrees still exist on disk), `_filtered_view` (lines 751-764), and `_close`'s ad-hoc `revise.pull` + partial `imprimatur.save` + `scratch_parent` branch (lines 875-897).
     - `flows/proof_views.py`: deletes dead `save_docket` (lines 166-182) and `save_views`'s `docket` fallback branch.
     - `flows/lost.py`: deletes the compensating `if (repo / rel).is_file():` sidecar-skipping filter (line 62). Every file in each `overlay` (`<out>/pages`, `<run-dir>/freeform/draft`) is a drafted file by construction; `changed` is collected as a `set[str]`, and an overlay path that is not a file in `repo` raises a refusal instead of being silently ignored.

3. **Disjoint reviewer scratch vs freeform file trees (`SKILL.md`, `references/reviewer-brief.md`, `references/freeform.md`, `flows/stage.py:_discard`, aligning with `DP14.2` & sound contrast `I20` in `compact.md`)**
   - Stage 4 and Stage 5 Turn packets pass `SCRATCH DIR` (`<run-dir>/scratch/<stage>_<role>_<n>` for Stage 4; `<run-dir>/scratch/<stage>_turn<t>_<role>_<n>` for Stage 5 turns) for all `@path` `.txt` files (`snippet.txt`, `destination.txt`, `answer.txt`) and `proof --copy --out "<SCRATCH DIR>/proof"`, matching Stage 6 `compact.md`'s `<scratch-dir>`.
   - `FREEFORM DIR` (`<run-dir>/freeform/<stage>_<role>_<n>`) stores freeform repository file copies under `<FREEFORM DIR>/files/<path>` alongside `<FREEFORM DIR>/findings.json` (and `_discard` on `stage reopen` removes both `freeform/<copy.stem>` and `scratch/<copy.stem>`).

4. **Downstream consumer & prose alignment (`src/plugin/`, `vocabulary.toml`, `scripts/smoke_*.{ps1,py}`, `tests/`)**
   - `SKILL.md` Stage 4/5/6/7a/8, `references/reviewer-brief.md`, `references/compact.md`:
     - Packets include `PROOF VIEWS` (`<run-dir>/views<stage>`, or `NONE` at the first stage).
     - `proof --copy --out "<SCRATCH DIR>/proof"`: reviewers read `<SCRATCH DIR>/proof/pages/<path>` beside `<SCRATCH DIR>/proof/views/<path>.diff` (and `.diff3`).
     - Stage 7a `lost`: `lost --repo . --jacket "<run-dir>/jacket.json" "<run-dir>/proof/pages" ["<run-dir>/freeform/draft"]`.
     - Stage 7a Author `git diff --no-index`: `git diff --no-index "<path>" "<run-dir>/proof/pages/<path>"` (`Process: #439`).
   - `references/review.md`: Proofreader reads set pages from `<PROOF DIR>/pages` (and comparison views in `<PROOF DIR>/views` if needed) and runs `addresses resolve <address> --repo "<PROOF DIR>/pages"`.
   - `references/write.md`:
     - Step 1: `prove_unchanged --drafts "<proof-dir>/pages" --imprimatur "<proof-dir>/imprimatur.json" --repo . <path> ...`
     - Step 2 & Step 3: copies every file under `<proof-dir>/pages` into `<run-dir>/build` and then into `<repo>` (`git diff --no-index "<path>" "<proof-dir>/pages/<path>"`), with zero non-draft files present in `<proof-dir>/pages`.
   - `src/comment_review/references/vocabulary.toml`: updates `imprimatur`, `stage open`, and `stage close` definitions to state the `<out>/{pages,views,imprimatur.json}` and `views<stage>` layout accurately.

### Rules, thresholds, and special cases added; decisions left for the project owner

- **Rules added**: One structural layout invariant (`SetProof` bundle = `{pages/, views/, imprimatur.json}`; stage open views = `<run-dir>/views<stage>/`; freeform copies = `<FREEFORM DIR>/files/<path>`; scratch = `<SCRATCH DIR>`).
- **Thresholds and special cases added**: Zero thresholds. Zero filename/extension special cases (removes existing special cases in `lost.py`, `stage.py:_close`, and `test_stage_command.py:_drafts`).
- **Decisions left for the project owner**:
  1. **Scope of `proof_<stage>/pages/` at `stage close`**: Under Candidate 1's unified `_replay_chain`, `proof_<stage>` holds the full cumulative set proof through `<stage>` (every page modified by any stage up through `<stage>`, matching its cumulative `views/` and cumulative `imprimatur.json`). If the project owner instead prefers `proof_<stage>/pages/` to omit pages modified only in *earlier* stages that `<stage>` left untouched, `write_replay_bundle` would filter `documented` and `pages` to `closing_stage_paths` (still keeping cumulative `documented[rel]` cues from all stages `1..k` on each included `rel` so `C5` and `prove_unchanged` hold). Full cumulative `proof_<stage>` requires zero filtering special cases.
  2. **Subdirectory names inside a set-proof bundle**: `pages/` and `views/` (beside `imprimatur.json`), or alternative editorial terms from the register if preferred by the project owner (any fixed names under `<bundle>/` preserve complete disjointness because target-repo paths live strictly beneath `<bundle>/pages/`).

### What happens with the next case nobody has seen

- **Target repo tracks `imprimatur.json`, `foo.py.diff`, `foo.py.diff3`, `pages/index.py`, `views/render.py`, `findings.json`, `proof/app.js`, or `snippet.txt`**: Absorbed automatically with zero rules or rulings. Target-repo paths sit strictly inside `<out>/pages/<rel>`, `<run-dir>/root<stage>/<rel>`, and `<FREEFORM DIR>/files/<rel>`, which are rooted separately from `<out>/imprimatur.json`, `<out>/views/`, `<run-dir>/views<stage>/`, `<FREEFORM DIR>/findings.json`, and `<SCRATCH DIR>/`.
- **A new metadata artifact is added to set proofs in a future release** (e.g., provenance or timing summary): Absorbed at `<out>/<new-artifact>` (or `<out>/views/`) without touching `<out>/pages/`, `lost`, `prove_unchanged`, `addresses resolve`, or Stage 7b copy-back.
- **A 3- or 4-stage custom topology modifies `f0` in Stage 1, `a0` in Stage 2, `b1` in Stage 3, and `clean` in Stage 4**: Absorbed automatically by `_replay_chain`; every `proof_<stage>` carries the exact cumulative pages, cumulative `a0`+`f0` `imprimatur.json` cues, and cumulative `views/`, verified against `<repo>` by `prove_unchanged` before closing.
- **Someone passes `<out>` instead of `<out>/pages` to `lost`**: Refused explicitly rather than silently returning `0 sentences in no file`, because `flows/lost.py` no longer silently skips overlay paths absent from `<repo>`.

---

## Candidate 2: Pure Revise-Root `--out` + Disjoint Explicit Sidecar Flags (`--imprimatur-out`, `--views-out`) & Run-Dir Stage Sidecars

### How it works and how it changes the machinery

1. **`--out` stays a pure revise root (`<out>/<rel>`) with zero subdirectories**
   Preserves the literal wording of `flows/revise.py:8-12` and `commands/proof.py:24-27` (`"--out is the revise root: it holds only the pages the docket schedules, as drafted, and no other file"`):
   - `<run-dir>/proof/<rel>`, `<run-dir>/accepted/<rel>`, `<run-dir>/proof_<stage>/<rel>`, and `<SCRATCH DIR>/proof/<rel>` hold **only** drafted target-repository pages directly at `<rel>`.
   - Existing consumer paths for drafted pages (`lost ... "<run-dir>/proof"`, `prove_unchanged --drafts "<run-dir>/proof"`, `addresses resolve --repo "<run-dir>/proof"`, `git diff --no-index "<path>" "<run-dir>/proof/<path>"`, and Stage 7b copy-back from `<run-dir>/proof`) keep `<out>/<rel>` without a `/pages` path segment.

2. **Sidecars move to explicit disjoint CLI flags and `<run-dir>` sibling paths**
   - `commands/proof.py` adds `--views-out <dir>` (accepted with `--jacket` or `--copy`) and `--imprimatur-out <file>` (accepted with `--jacket`, rejected with `--copy` at exit `2` alongside `--only`). Both targets are validated before execution for non-existence and disjointness from `--repo` and `--out`.
   - `SKILL.md` / `write.md` / `reviewer-brief.md` / `compact.md` pass explicit disjoint paths:
     - Stage 7a: `proof --jacket "<run-dir>/jacket.json" --repo . --out "<run-dir>/proof" --imprimatur-out "<run-dir>/proof_imprimatur.json" --views-out "<run-dir>/proof_views"`
     - Stage 7b (`--only`): `proof --jacket "<run-dir>/jacket.json" --repo . --only ... --out "<run-dir>/accepted" --imprimatur-out "<run-dir>/accepted_imprimatur.json" --views-out "<run-dir>/accepted_views"`
     - Stage 4/6 (`--copy`): `proof --copy "<copy>" --repo "<PROOF ROOT>" --out "<SCRATCH DIR>/proof" --views-out "<SCRATCH DIR>/proof_views"`
   - `stage close` writes pure cumulative drafted pages to `<run-dir>/proof_<stage>/`, cumulative imprimatur to `<run-dir>/proof_<stage>_imprimatur.json`, and cumulative views to `<run-dir>/proof_<stage>_views/`.
   - `stage open` leaves `<run-dir>/root<stage>` pure (zero sidecars) and writes prior-stage views to `<run-dir>/views<stage>/` (`PROOF VIEWS`).
   - Uses the exact same unified `_replay_chain` + pre-commit `prove_unchanged.run` engine, deletes `_views_through_stage`, `_filtered_view`, `save_docket`, and `lost.py`'s `(repo / rel).is_file()` filter, and separates `SCRATCH DIR` from `FREEFORM DIR/files/<path>`.

### Rules, thresholds, and special cases added; decisions left for the project owner

- **Rules and special cases added**:
  - Adds two CLI flags to `commands/proof.py` (`--imprimatur-out`, `--views-out`), plus flag-combination validation (`--imprimatur-out` forbidden with `--copy`; pairwise overlap validation across `--repo`, `--out`, `--views-out`, `--imprimatur-out`).
  - Multi-target commit/rollback rule: because one logical set proof spans up to three separate filesystem entries (`--out`, `--views-out`, `--imprimatur-out`), staging cannot publish all three in a single atomic `os.replace`; committing them sequentially requires compensating cleanup of already-renamed siblings if rename 2 or 3 fails on Windows.
- **Decisions left for the project owner**:
  1. Whether `--imprimatur-out` and `--views-out` on `proof --jacket` are required flags or optional (omitting the sidecar when the flag is omitted vs defaulting to derived sibling paths `<out>_imprimatur.json` / `<out>_views`, noting that derived sibling names create implicit sibling collisions in `out.parent`).

### What happens with the next case nobody has seen

- **Target repo tracks `imprimatur.json`, `foo.py.diff`, or `pages/index.py`**: Absorbed without collision because `--out`, `--views-out`, and `--imprimatur-out` are required to be pairwise disjoint and disjoint from `--repo`.
- **A new metadata artifact is added to set proofs later**: Requires adding another CLI flag (`--<artifact>-out`), pairwise disjointness check, and another multi-path rollback step on `commands/proof.py` and in `SKILL.md` / `write.md` (unlike Candidate 1, which absorbs new bundle artifacts inside `<bundle>/` with zero CLI flag changes).

---

## Candidate 3: Candidate 1's Set-Proof Bundle + CLI-Owned Stage-7b Copy-Back & Worktree Teardown (Reaches Beyond P13)

### How it works, how it changes the machinery, and what else would have to change

1. **Same foundation as Candidate 1**:
   - Uses Candidate 1's `<out>/{pages/, views/, imprimatur.json}` bundle layout (`flows/set_proof.py`), unified `_replay_chain` with built-in `prove_unchanged.run` on `stage close` and `proof`, pure `<run-dir>/root<stage>` worktrees with `<run-dir>/views<stage>/`, removal of `lost.py`'s `(repo / rel).is_file()` heuristic, and `SCRATCH DIR` vs `FREEFORM DIR/files/<path>`.
2. **Extends beyond P13 into Stage 7b write-back and worktree lifecycle (`references/write.md`, `DP10`, `DP14.2`, unchosen `A4`)**:
   - Adds CLI subcommands on `stage` (e.g., `stage apply --jacket J --proof <bundle> [--freeform <dir>] --repo .` and `stage cleanup --jacket J --repo .`):
     - `stage apply` verifies `_verify_checkout_unchanged` (`Process: #443`, ensuring `<repo>` did not drift between Stage 7a presentation and Stage 7b author approval), runs `prove_unchanged.run` over `<bundle>/pages` against `<repo>` using `<bundle>/imprimatur.json`, copies `<bundle>/pages/<rel>` (and approved freeform drafts) into `<repo>` in Python with raw byte/line-ending preservation, emits the per-file unified diffs for the Stage 7b report, and tears down `<run-dir>/root<stage>` git worktrees recorded in `jacket.json`.
     - `stage cleanup` deterministically removes any open/closed `root<stage>` worktrees recorded in `jacket.json` on early stop or author decline (`write.md:41-42`, `SKILL.md:429-433`).
3. **What else beyond P13 would have to change to make Candidate 3 possible**:
   - `commands/stage.py` and `flows/stage.py` gain `apply` and `cleanup` verbs (exercised in `SKILL.md` and `references/write.md` to satisfy `tests/gates/test_skill_commands.py`'s rule that every shipped subcommand/flag is invoked in agent-facing prose).
   - `references/write.md` Step 2 (`<run-dir>/build` local test/doctest baseline check per `Process: #432`) still runs in the task agent before `stage apply` because Stage 1's discovered test/doctest/compiler shell commands live in the style sheet rather than `jacket.json` (unless `jacket.json` were further widened to execute user shell commands, which is unnecessary).
   - Overlaps unchosen problem `A4` (run-wide git worktree teardown on abort/decline) and `vocabulary.toml` entries for `stage`.
   - **Why Candidate 1 is marked Best Possible End Result over Candidate 3**: Candidate 1 achieves 100% of P13's namespace-disjointness, cumulative-imprimatur/view correspondence, and pure-draft-tree guarantees with **zero new CLI commands or flags** and already breaks `stage close`'s coupling to `root<prev>` (`_views_through_stage`), while remaining a strict prefix onto which `stage apply` / `stage cleanup` can be layered if `A4` is scheduled later.

### Rules, thresholds, and special cases added; decisions left for the project owner

- **Rules added**: Candidate 1's layout rule plus CLI ownership of final `<repo>` copy-back (`stage apply`) and worktree teardown (`stage cleanup`).
- **Thresholds and special cases added**: Zero thresholds; adds `--freeform-only` / selective freeform file list handling on `stage apply` when a run modified only freeform files or when the author accepted a subset of freeform drafts.
- **Decisions left for the project owner**:
  1. Same two decisions as Candidate 1 (cumulative vs stage-touched `proof_<stage>/pages/`, and bundle subdirectory names).
  2. Verb naming on `stage` (`apply` / `cleanup` vs publishing `write` as its own command in `__main__.py:COMMANDS`) and whether Stage 7b copy-back should move into the CLI now or stay separate with `A4`.

### What happens with the next case nobody has seen

- Absorbs all repository-filename and multi-stage cases identically to Candidate 1, plus absorbs mid-Stage-7a author edits to `<repo>` before copy-back (caught by `_verify_checkout_unchanged` inside `stage apply`) and partial freeform-only runs without LLM `cp` / worktree-removal omissions.

---

## Notes for the Coordinator (Cross-Problem Interactions)

1. **Interaction with `P1` (`flows/chief_copy.py`, `flows/proof_views.py`, `flows/transcribe.py`, `flows/lost.py`)**:
   - `P1` addresses *what* Stage 5 closes on (`<stage>_chief.json` reverse-compilation dropping edited `MoveMark`s and collapsing multi-role sides so `proof_views.save_replay` sees `< 2` filings and omits `.diff3`).
   - `P13` addresses *where* set-proof pages, `imprimatur.json`, and `.diff`/`.diff3` views live and unifies multi-stage derivation (`stage open`, `stage close`, `proof --jacket`) into one replay/bundle pipeline.
   - The two compose cleanly along `CopyTranscription` / `StageView` and `flows/lost.py`: `P13` changes `lost_sentences` lines 58-65 (overlay file enumeration) while `P1` changes `_moves` lines 113-138 (move provenance); and unifying `_build`, `_close`, and `_replay` in `P13` means whatever multi-role `.diff3` view representation `P1` restores on `StageView` automatically lands identically across `<run-dir>/views<stage>/`, `<run-dir>/proof_<stage>/views/`, and `<run-dir>/proof/views/`.
2. **Interaction with `P22` and `P19` (`flows/proof_views.py`, `reading/prose.py`)**:
   - `P22` (part `I2`) modifies `_render_diff3` / `differences.diff3` line-break termination inside `flows/proof_views.py:47-67`, while `P13` changes the output directory passed to `proof_views.save_copy` / `save_replay` (`<bundle>/views` and `<run-dir>/views<stage>`) and removes dead `save_docket`. Orthogonal edits in the same module.
   - `P19` modifies `reading/prose.py:fragment_paragraphs` (called by `flows/lost.py:163`), orthogonal to `flows/lost.py:58-65` overlay discovery.
3. **Interaction with unchosen problems (`A4`, `I8`)**:
   - Candidate 1's removal of `_views_through_stage` (`flows/stage.py:767-796`) eliminates the requirement that earlier stages' `root<prev>` directories remain on disk during later `stage close` calls (`DP10`), removing a blocker for `A4` (worktree lifecycle cleanup), and removes dead `proof_views.save_docket` (`I8`, `DP13.2`).
