# P13 Solution Candidates (`P13-agent-2`)

## Impossible by design

P13 arises from two structural conflations:

1. **Shared filesystem root across unbounded repository paths and tool artifacts**: Target-repository relative paths (`<rel>`) can name any filename or extension (`imprimatur.json`, `fixtures/case.py.diff`, `proof/readme.md`, `snippet.txt`). Whenever tool metadata (`imprimatur.json`), comparison views (`<rel>.diff`, `<rel>.diff3`), or scratch files (`@path` `.txt`, temporary `proof --copy` dirs) are written under the same root directory whose relative paths denote repository files (`<out>`, `<run-dir>/root<stage>`, `<FREEFORM DIR>`), path collisions and consumer heuristics (`flows/lost.py:59-65`'s `overlay.rglob("*")` + `(repo / rel).is_file()`) are inevitable. Collision and heuristic filtering become **impossible by design** only when every directory mirroring repository relative paths (`root<stage>`, a set proof's drafted-pages tree, and freeform file trees) is **exclusively** a pure repository-content tree (a 1-to-1 bijection between files under that root and target-repository relative paths), while tool metadata, comparison views, and `@path` scratch files live under disjoint directory roots.
2. **Parallel open-coded stage-replay builders**: `flows/stage.py` currently maintains three separate stage-chain builders -- `_build` (`lines 311-350`, discarding `documented` and writing views into `root<stage>`), `_close` + `_views_through_stage` + `_filtered_view` (`lines 751-917`, pulling drafted pages from cumulative `stage_root` and cumulative views against `original_repo`, while passing only the closing stage's `pulled.documented` to `imprimatur.save` -> `C5`, and requiring every prior `root<prev>` directory to remain on disk), and `_replay` + `_replayed` (`lines 989-1176`, accumulating `written` cues and `views` from a fresh worktree). Divergence between drafted pages, `imprimatur.json`, and `.diff`/`.diff3` views becomes **impossible by design** when a set proof is assembled and code-proved against `<repo>` by **one** shared cumulative stage-chain builder over any stage prefix `[S_1, ..., S_k]`.

### Explored and dropped directions

- **Co-located directory with an added `manifest.json` sidecar (dropped)**: Adding `<out>/manifest.json` so `lost.py` and Stage 7b read a file list instead of `overlay.rglob("*")` still fails Criterion 1: if `<repo>` tracks `imprimatur.json`, `manifest.json`, or `<rel>.diff` alongside `<rel>`, writing both into `<out>` still overwrites one file with the other on disk, and still leaves `.diff`/`.diff3` polluting live `root<stage>` git worktrees.
- **Dot-directory sidecars inside the drafted source root, e.g. `<out>/<rel>` + `<out>/.comment-review/{imprimatur.json,views/}` (dropped)**: Fails Criterion 1 & 3 whenever a repository tracks dotfiles under `.comment-review/`, and still forces `lost.py`, Stage 7b copy-back, and directory-walk consumers to carry exclusion rules on `<out>` rather than treating the drafted pages root as a pure repository tree.
- **Implicit sibling paths `<out>.imprimatur.json` and `<out>.views/` created unannounced outside `--out` (dropped in favor of explicit Candidate 1 bundle or explicit Candidate 2 flags)**: Having `--out /path/to/proof` silently claim two additional sibling entries in `/path/to/` breaks the containment expectation that `--out <dir>` writes only inside `<dir>` and causes agent cleanup (`rm -rf "<scratch>/proof"` after `proof --copy`, `reviewer-brief.md:490`, `compact.md:70`) to leak sibling `.views` directories.

---

## Candidate 1 (Best Possible End Result): Self-Contained Partitioned Set-Proof Bundle (`<out>/{pages,views,imprimatur.json}`) + Pure `root<stage>` Worktree + Single Transactional Cumulative Set-Proof Assembler

### How it works and how it changes the machinery

1. **Partitioned set-proof bundle layout (`src/comment_review/flows/set_proof.py`, new orchestration flow)**:
   Every set proof written to disk -- `<run-dir>/proof_<stage>` (`stage close`), `<run-dir>/proof` (Stage 7a `proof --jacket`), `<run-dir>/accepted` (Stage 7b `proof --jacket --only`), and `<scratch-dir>/proof` (`proof --copy`) -- is a single directory `<out>` whose root holds only three fixed, disjoint slots:
   - `<out>/pages/<rel>`: the pure revise root (`Pulled.root` produced by `revise.pull`), holding **strictly** the drafted target-repository source pages at their repo-relative paths and zero other files (`<out>/pages/` is always created, empty when zero pages were scheduled).
   - `<out>/views/<rel>.diff` and `<out>/views/<rel>.diff3`: comparison views written by `flows/proof_views.py` (`<out>/views/` is always created, empty when zero views apply).
   - `<out>/imprimatur.json`: `{rel: [approved a* and f0 cues]}` written by `flows/imprimatur.save(bundle_dir, documented)` at the bundle root (outside `pages/` and `views/`), written uniformly across `stage close`, `proof --jacket`, and `proof --copy` (from `pulled.documented`).

2. **Unpolluted `root<stage>` git worktree and disjoint reviewer scratch (`flows/stage.py`, `SKILL.md`, `references/reviewer-brief.md`, `references/freeform.md`)**:
   - `stage open` (`flows/stage.py:248-265, 311-350`) no longer calls `proof_views.save_replay` into `<run-dir>/root<stage>`. `<run-dir>/root<stage>` holds strictly target-repository files (`jacket.ref` detached worktree + `manuscript/` overlay minus `manuscript-deleted.json` + prior closed stages' set pages + `freeform/draft/`).
   - When opening a stage with non-empty predecessor chain (`reads = "revise:<prev>"`), `stage open` writes cumulative comparison views against `<repo>` into `<run-dir>/views_<stage>/` (a disjoint sibling directory under `<run-dir>`, printed alongside `original root` and `proof root`, and removed by `_discard` on `stage reopen` at `flows/stage.py:669-699` as well as on `except BaseException:` rollback in `_open`).
   - To eliminate `I6`'s companion `FREEFORM DIR` collision in the same boundary, Stage 4 and Stage 5 turn dispatches pass a dedicated `SCRATCH DIR` (`<run-dir>/scratch/<stage>_<role>_<n>` and `<run-dir>/scratch/<stage>_turn<t>_<role>_<n>`, matching Stage 6 `compact.md:18`'s `<scratch-dir>`) for `@path` `.txt` inputs and `proof --copy --out "<SCRATCH DIR>/proof"`, while `FREEFORM DIR` (`<run-dir>/freeform/<stage>_<role>_<n>`) stores freeform repo copies under `<FREEFORM DIR>/files/<path>` beside `<FREEFORM DIR>/findings.json` (cleaned on `stage reopen`).

3. **Single cumulative stage-chain replay and `prove_unchanged` verification (`flows/set_proof.py`, `flows/stage.py`, `commands/proof.py`)**:
   - Consolidates `_build` (`flows/stage.py:311-350`), `_close` + `_views_through_stage` + `_filtered_view` (`lines 751-917`), and `_replay` + `_replayed` (`lines 989-1176`) into one shared cumulative chain runner in `flows/set_proof.py` (or `flows/stage.py` calling `flows/set_proof.py`):
     - Starts from a detached worktree of `jacket.ref`, applies `_start` (`manuscript/` overlay + `manuscript-deleted.json` deletion), and runs `_verify_checkout_unchanged(repo, run_dir, jacket, ...)` (closing the gap where `stage close` previously did not verify `<repo>` remained unchanged).
     - Steps through any stage chain `[(stage_name, chief_copy, stage_only), ...]` in order: runs optional `_check_declined_shas`, `transcribe_copy(chief_copy, tree, only=stage_only)`, `_verify_unseen`, and `_set(docket, tree, run_dir)` (via `revise.pull`, keeping `flows/revise.py` as the sole caller of `proof_setter.run` per `tests/test_no_second_draft_path.py`).
     - Accumulates `written.setdefault(schedule.path, set()).update(documented.get(schedule.path, ()))` and `views.append(_stage_view(transcription, only=stage_only))` in lockstep across every stage in the chain.
   - **Unified transactional bundle commit & code-preservation gate (`Process: #438`)**:
     - Stages the complete bundle in a temporary sibling directory `staging = scratch / "bundle"` (`staging/pages/<rel>`, `staging/imprimatur.json`, `staging/views/<rel>.diff[3]`).
     - For `proof --copy`, `revise.pull(docket, repo, staging / "pages")` sets the pages directly into `staging/pages`, writes `staging/imprimatur.json` from `pulled.documented`, and calls `proof_views.save_copy(staging / "views", transcription)`.
     - For `stage close` and `proof --jacket`, runs `prove_unchanged.run(original_repo, staging / "pages", [Path(rel) for rel in written], approved=written)` **before committing**; if `report.failures > 0`, raises `_Refused(list(report.messages))` so `stage close` and `proof --jacket` refuse and roll back if code preservation against `<repo>` fails (`C5`, `Process: #438`).
     - Commits `staging` into `<out>` (or atomically swaps `staging` into `<run-dir>/proof_<stage>`, keeping any prior `proof_<stage>` backed up until `save_jacket` succeeds and restoring/cleaning on `BaseException`).
     - Prints `<rel> -> <out>/pages/<rel>` on `proof` stdout.
   - **Net machinery removed**:
     - Deletes `_views_through_stage` (`flows/stage.py:767-796`) and its requirement that every earlier stage's `root<prev>` directory remain on disk when closing later stages (`DP10`).
     - Deletes `_filtered_view` (`flows/stage.py:751-764`, unless the project owner chooses stage-touched page filtering under Owner Decision 1 below).
     - Deletes dead `proof_views.save_docket` and the `transcription is None` fallback branch in `proof_views.save_views` (`flows/proof_views.py:166-182, 225-239`, `DP13.2` / `I8`).
     - Removes the `(repo / rel).is_file()` sidecar-skipping filter from `flows/lost.py:62` (and `_drafts`'s `.diff`/`.diff3`/`imprimatur.json` exclusions in `tests/test_stage_command.py:707-717`).

4. **Structural draft enumeration in every consumer (Criterion 3 & Criterion 7)**:
   - `flows/lost.py:58-65`: receives pure draft directories (`"<run-dir>/proof/pages"` and `"<run-dir>/freeform/draft"`); every file under an overlay is unconditionally a drafted repository file (`rel = path.relative_to(overlay).as_posix()`).
   - `prove_unchanged` (`references/write.md:71-73`): keeps its existing CLI flags unchanged, invoked as `prove_unchanged --drafts "<drafts>/pages" --imprimatur "<drafts>/imprimatur.json" --repo . <path> ...` (leaving all standalone `prove_unchanged` tests in `tests/test_proof_command.py` untouched).
   - Proofreader (`references/review.md:10, 37`, `SKILL.md:772, 824`): reads set pages from `<PROOF DIR>/pages` (running `addresses resolve <address> --repo "<PROOF DIR>/pages"`) and optional views from `<PROOF DIR>/views`.
   - Stage 7a Author (`SKILL.md:785`, `Process: #439`): receives `git diff --no-index "<path>" "<run-dir>/proof/pages/<path>"`.
   - Stage 7b `<run-dir>/build` validation and final `<repo>` copy-back (`references/write.md:12-13, 95, 102-103`): copies every file in `"<drafts>/pages"` directly to its relative path in `"<run-dir>/build"` and `<repo>` with zero LLM sidecar filtering.
   - `vocabulary.toml` (`imprimatur`, `proof`, `stage open`, `stage close`), `scripts/smoke_middle.ps1`, and `scripts/smoke_fixture.py` (`write_proof_imprimatur`, `write_proof_views`, `write_partial_expected`) update paths to `pages/` and `views/`.

### Rules, thresholds, special cases, and project-owner decisions

- **Added rules / thresholds / special cases**: **Zero** thresholds and **zero** filename/extension heuristics. One structural layout rule governs every set-proof directory (`<out>/pages/`, `<out>/views/`, `<out>/imprimatur.json`).
- **Decisions left for the project owner**:
  1. **Scope of pages inside per-stage `<run-dir>/proof_<stage>/pages/`**:
     - *Option A (Recommended -- zero special cases)*: Full cumulative prefix -- `proof_<stage>` holds every page altered by any stage through `<stage>` (so `proof_<last>` is identical to `<run-dir>/proof`, `_filtered_view` is deleted, and a non-modifying Stage 6 still leaves `proof_6` showing the run's full cumulative set proof). Note: updates `test_stage_close_omits_diff_sidecars_for_undrafted_earlier_pages` (`tests/test_stage_command.py:877`).
     - *Option B*: Stage-touched pages with cumulative state -- restrict `proof_<stage>` to pages scheduled in `<stage>`'s own docket while slicing `(pages, imprimatur, views)` together from the same cumulative chain result so `prove_unchanged` against `<repo>` still holds on every drafted page in `proof_<stage>`.
  2. **`stage close` without `--repo` when `original_binder.json` is absent**: In normal runs `open_stage` always writes `original_binder.json` (`flows/stage.py:612-613`); if a synthetic caller omits `--repo` and has no `original_binder.json`, `stage close` should refuse with a clear message asking for `--repo` rather than falling back to non-cumulative `stage_root` views (`flows/stage.py:890-892`), so every `proof_<stage>` satisfies the same cumulative contract.

### What happens with the next case nobody has seen

- Target repo tracks `imprimatur.json`, `pages/index.tsx`, `views/render.py`, `tests/golden/foo.py.diff`, `tests/golden/foo.py.diff3`, `findings.json`, or `proof/notes.md`: **Absorbed without a new rule.** Under `<out>/pages/`, those files live at `<out>/pages/imprimatur.json`, `<out>/pages/pages/index.tsx`, `<out>/pages/views/render.py`, and `<out>/pages/tests/golden/foo.py.diff`; diff views live under `<out>/views/...`; freeform copies live under `<FREEFORM DIR>/files/...`; `@path` scratch lives under `<SCRATCH DIR>/...`.
- A 4-stage custom topology (`4a -> 4b -> 4c -> 6`) where `4a` edits `f0`, `4b` adds `a2`, `4c` patches `b1`, and `6` condenses `b1`: **Absorbed without a new rule.** Each `stage close` replays `[4a..k]`, accumulates `{"a2", "f0"}` in `imprimatur.json`, renders cumulative views against `<repo>`, and proves code preservation against `<repo>`.
- An early `git worktree remove` of `root4a` right after `4a` closes: **Absorbed without a new rule.** Closing `4c` or `6` no longer inspects `root4a` (`_views_through_stage` is gone).

---

## Candidate 2: Pure Revise Root `--out` (`<out>/<rel>`) + Explicit Disjoint CLI Flags (`--views-out`, `--imprimatur-out`) and `<run-dir>` Metadata Roots + Single Cumulative Assembler

### How it works and how it changes the machinery

1. **Pure repository-file directories everywhere**:
   Restores `flows/revise.py:8-12` and `commands/proof.py:24-27` literally on `<out>` itself: `<run-dir>/proof`, `<run-dir>/accepted`, `<run-dir>/proof_<stage>`, `<run-dir>/root<stage>`, and `proof --copy --out <dir>` hold **only** repository files at `<dir>/<rel>` and zero metadata or `.diff`/`.diff3` files.
2. **Explicit disjoint paths for `imprimatur` and `views`**:
   - `commands/proof.py` adds `--views-out <dir>` (fresh directory, validated disjoint from `--repo` and `--out`) and `--imprimatur-out <file.json>` (validated disjoint from `--repo`, `--out`, and `--views-out`; valid with `--jacket`).
   - `stage open` writes `<run-dir>/root<stage>/` (pure worktree) and `<run-dir>/views_<stage>/` (comparison views).
   - `stage close` writes `<run-dir>/proof_<stage>/` (pure cumulative pages), `<run-dir>/proof_<stage>_views/` (cumulative `.diff`/`.diff3` views), and `<run-dir>/proof_<stage>_imprimatur.json` (cumulative `a*`/`f0` cues), verified via `prove_unchanged.run` before `save_jacket`.
   - Uses the exact same single cumulative stage-chain replay engine as Candidate 1, removing `_views_through_stage`, `C5`, `save_docket`, and `flows/lost.py`'s `(repo / rel).is_file()` heuristic, while keeping `<run-dir>/proof/<path>` unchanged in `git diff --no-index "<path>" "<run-dir>/proof/<path>"`, `lost ... "<run-dir>/proof"`, `prove_unchanged --drafts "<run-dir>/proof"`, and `addresses resolve --repo "<PROOF DIR>"`.

### Rules, thresholds, special cases, and project-owner decisions

- **Added rules / special cases**:
  1. Pairwise path-disjointness validation across up to four paths (`--repo`, `--out`, `--views-out`, `--imprimatur-out`) plus coordinated multi-path rollback if any write fails after an earlier output succeeded.
  2. Mode split when optional `--views-out` or `--imprimatur-out` is omitted on `proof`, unless both flags are made required on `proof --jacket` (and `--views-out` required on `proof --copy`).
  3. Every agent reference (`SKILL.md`, `write.md`, `reviewer-brief.md`, `compact.md`) must pass, track, and delete two or three paths per `proof` invocation instead of one `--out` directory.
- **Decisions left for the project owner**:
  1. Same Owner Decisions 1 and 2 as Candidate 1.
  2. Whether `--imprimatur-out` and `--views-out` are required or optional on `commands/proof.py`.

### What happens with the next case nobody has seen

- Target-repo path collisions (`imprimatur.json`, `<rel>.diff`): **Absorbed** as long as `--views-out` and `--imprimatur-out` are validated disjoint from `--out` and `--repo`.
- If a future stage artifact (e.g. a per-proof summary or provenance file) is added to a set proof: **Requires another CLI flag (`--<artifact>-out`), pairwise overlap rule, rollback entry, and prompt update across four agent files**, whereas Candidate 1 absorbs a new set-proof metadata file as another top-level entry inside `<out>/` outside `pages/` and `views/`.

---

## Candidate 3: Tamper-Sealed Incremental Stage Snapshots in `jacket.json` + Partitioned Set-Proof Bundle

### How it works and how it changes the machinery

1. Uses Candidate 1's partitioned bundle layout (`<out>/{pages,views,imprimatur.json}`) and unpolluted `root<stage>` + `views_<stage>` directories, **and replaces repeated full-chain worktree replay on linear transitions with sealed incremental snapshots**:
   - `flows/jacket.py` extends `Closed` (bumping `JACKET_FORMAT`) to seal not only `(proof, sha256)` of `<stage>_chief.json`, but also the SHA-256 digest of `<run-dir>/proof_<stage>/imprimatur.json` and a `{rel: sha256}` map of `<run-dir>/proof_<stage>/pages/<rel>` and `views/<rel>.diff[3]`.
   - `stage close --stage <k>` verifies `proof_<k-1>`'s sealed digests (when `k > 1`), starts a staging tree from `manuscript/` + `proof_<k-1>/pages/`, applies only stage `<k>`'s `chief_copy` via `transcribe_copy` + `revise.pull`, merges `documented` cues with `proof_<k-1>/imprimatur.json`, merges `StageView`s, runs `prove_unchanged.run` against `<repo>`, and records the new `Closed` seal in `jacket.json`.
   - `stage open --stage <k+1>` verifies `_verify_checkout_unchanged` and `proof_<k>`'s seal, overlays `proof_<k>/pages/` + `freeform/draft/` onto `root<k+1>`, and points reviewers directly at `proof_<k>/views/` without re-running `transcribe_copy` or `revise.pull` on stages `1..k`.
   - `proof --jacket` without `--only` verifies `_verify_checkout_unchanged` and `proof_<last>`'s seal and copies `proof_<last>` to `--out`; `proof --jacket --only ...` still runs Candidate 1's full `_replay_chain` from `jacket.ref` + `manuscript/`.

### Rules, thresholds, special cases, and project-owner decisions

- **Added rules / special cases**:
  1. `jacket.json` wire-schema change (`JACKET_FORMAT` bump) and recursive file-digest sealing/verification for `proof_<stage>`.
  2. Two execution paths that must remain semantically identical: incremental snapshot materialization (for `stage open`, `stage close`, and blanket `proof --jacket`) vs full `_replay_chain` (still required whenever `--only` selective acceptance declines an earlier stage's change or when `proof_<prev>` was deleted).
  3. Merging `.diff` / `.diff3` across stages incrementally requires persisting serialized `StageView` data (or still re-reading prior chief copies against prior snapshots to build `StageView`s).
- **Decisions left for the project owner**:
  1. Whether `JACKET_FORMAT` wire changes and dual snapshot/replay paths are warranted given typical 2-to-3-stage (`4a -> 4c -> 6`) run lengths (note: full-chain replay in Candidate 1 needs no `jacket.json` format change and keeps a single code path).

### What happens with the next case nobody has seen

- Selective `--only` approval declining one place in `4a` on a page `4c` left untouched: falls back to `_replay_chain`; any subtle divergence between incremental overlay and `_replay_chain` (e.g. out-of-scope `_verify_unseen` ordering) becomes a two-path consistency hazard that Candidate 1 avoids by running `_replay_chain` everywhere.

---

## Why Candidate 1 is marked as the Best Possible End Result

Candidate 1 makes every failure mode in P13 impossible by structure while **removing** machinery rather than adding flags or dual execution paths:
- `--out` remains a **single** self-contained directory argument on `proof` (atomic creation, atomic `rm -rf` cleanup after `proof --copy`, single `git diff --no-index $ProofExpectedDir $ProofDir` directory comparison in smoke tests, and natural home for any future set-proof metadata without touching `pages/`).
- `<out>/pages/`, `<run-dir>/root<stage>/`, and `<FREEFORM DIR>/files/` are 100% pure target-repository file trees; collisions with `imprimatur.json`, `.diff`, `.diff3`, `findings.json`, or `@path` `.txt` scratch files cannot happen for any repository layout.
- One cumulative stage-chain assembler governs `stage open`, `stage close`, and `proof --jacket`, proving every set proof against `<repo>` with `prove_unchanged` before commit (`C5`, `Process: #438`) and deleting `_views_through_stage`, `_filtered_view`, `save_docket`, and `flows/lost.py`'s `(repo / rel).is_file()` heuristic.

**What else across the repo has to change to land Candidate 1 cleanly**:
- `backend` lane: `src/comment_review/flows/{set_proof,stage,proof_views,imprimatur,lost}.py`, `src/comment_review/commands/{proof,lost,prove_unchanged}.py` (docstrings/help text and `proof` bundle call), and unit tests `tests/test_{stage,stage_command,proof,proof_command,chief_copy,lost,the_chain}.py`.
- `agents` lane: path updates in `src/plugin/skills/comment-review/SKILL.md` and `src/plugin/skills/comment-review/references/{write,review,reviewer-brief,compact,freeform}.md` (`<out>/pages/<path>`, `<out>/views/`, `PROOF VIEWS`, `SCRATCH DIR`).
- `systems` lane: path updates in `scripts/smoke_middle.ps1` and `scripts/smoke_fixture.py` (`write_proof_imprimatur`, `write_proof_views`, `write_partial_expected`, `set_proof` assertions).
- Shared vocabulary (no lane): `src/comment_review/references/vocabulary.toml` (`imprimatur`, `proof`, `stage open`, `stage close`).

---

## Notes for Coordinator (Cross-Problem Interactions)

- **Interaction with `P1`**: `P1` addresses `EditCopy(role="copy-chief")` dropping edited `MoveMark`s, collapsing multi-role compositions to `< 2` filings in `proof_views.save_replay`, and re-running `admit` + `Fold` across stage boundaries. Candidate 1's single cumulative stage-chain assembler replaces the three separate stage-transcription loops (`_build`, `_views_through_stage`/`_close`, `_replayed`) with one shared step boundary, so any `P1` change to Stage 5's closing artifact or `StageView` `.diff3` representation plugs into one site instead of three. In `flows/lost.py`, `P13` modifies only lines 58-65 (pure draft enumeration) while `P1` touches lines 113-138 (`_moves`).
- **Interaction with `P22` (part `I2`)**: `P22` part `I2` touches `flows/proof_views.py:64-67` (`_render_diff3` newline termination before `differences.diff3`). `P13` changes only the output root directory passed to `proof_views` (`<out>/views/` and `<run-dir>/views_<stage>/` instead of `<out>` and `root<stage>`) and deletes dead `save_docket`, composing without conflict.
- **Interaction with `P19`**: `P19` touches `reading/prose.py:fragment_paragraphs` (called by `flows/lost.py:163`), disjoint from `P13`'s drafted-file enumeration in `flows/lost.py:58-65`.
- **Interaction with `P4` / `P5`**: `flows/proof_views.py:156-159` (`save_copy`) formats `transcription.pending` (`query.at`, `query.question`) for `proof --copy`; unaffected unless `P4` renames those two attributes on pending queries.
