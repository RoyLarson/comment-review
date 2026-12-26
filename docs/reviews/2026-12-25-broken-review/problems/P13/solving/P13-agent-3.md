# P13 Solution Candidates (`P13-agent-3`)

## Impossible-by-design framing and dropped approaches

P13 arises from two coupled structural causes:
1. **Shared filesystem root for disjoint domains**: one directory (`--out`, `<run-dir>/proof_<stage>`, `<run-dir>/proof`, `<run-dir>/accepted`, and `<run-dir>/root<stage>`) is simultaneously treated as a *repository-relative content mirror* (`<dir>/<rel>` <-> `<repo>/<rel>`) and as a *tool metadata bundle* (`<dir>/imprimatur.json`, `<dir>/<rel>.diff`, `<dir>/<rel>.diff3`). Because a target repository can legitimately track any relative path (`imprimatur.json`, `<rel>.diff`, `<rel>.diff3`), placing tool sidecars at any path inside a repository-mirror root makes path collision possible. The problem becomes **impossible by design** only when repository-content mirrors and tool-generated artifacts occupy **disjoint directory roots**.
2. **Parallel multi-stage builders instead of one cumulative replay**: `flows/stage.py` maintains three separate multi-stage assembly paths (`_build` for `stage open`, `_close` + `_views_through_stage` for `stage close`, and `_replay` + `_replayed` for `proof --jacket`). Because `_close` pulls only the closing stage's docket off `stage_root` instead of running the cumulative stage-chain replay that `_replay` uses, `proof_<stage>/imprimatur.json` drops earlier stages' `a*` and `f0` cues (`C5`), `_close` omits cumulative `prove_unchanged` verification against `<repo>` (`Process: #438`), and `_views_through_stage` forces earlier `root<prev>` worktrees to remain on disk.

**Approaches explored and dropped:**
- **In-band manifest or reserved dot-directory inside flat `--out` (e.g. `<out>/.comment-review/` or `<out>/.manifest.json`)**: Dropped. Any path inside a repository-mirror root can still be tracked by a target repository (including plugins tracking `.claude/` or fixture trees), still leaves non-repository files inside `PROOF DIR` during Stage 7b copy-back and `git diff --no-index`, and forces every consumer (`lost`, `prove_unchanged`, `write.md`) to filter exclusions instead of receiving a pure content tree.
- **Unpersisted on-demand comparison views (removing `.diff`/`.diff3` files in favor of a dynamic view CLI subcommand)**: Dropped. Violates `Process: #429` and `Process: #438` (comparison views must be set alongside set proofs for direct reading), violates `Process: #442` (`COMMANDS` surface minimization), still leaves `imprimatur.json` needing disk persistence between `proof` and `prove_unchanged`, and cannot reconstruct `proof --copy` views after the command exits without re-running transcription.
- **Incremental chaining in `stage close` (merging `proof_<prev>/imprimatur.json` into `pulled.documented`)**: Dropped. `jacket.json` tamper-seals `Closed(proof=<stage>_chief.json, sha256=...)`, not `proof_<prev>/imprimatur.json` or `root<prev>`; `proof --jacket --only` must replay from `jacket.ref + manuscript` regardless, so keeping incremental chaining in `_close` preserves two parallel multi-stage builders (violating Criterion 5).

---

## Candidate 1 (Best Possible End Result): Disjoint Set-Proof Bundle (`<out>/{pages,views,imprimatur.json}`) + Single Cumulative Set-Proof Flow (`flows/set_proof.py`) + Out-of-Worktree Stage Views (`<run-dir>/views<stage>/`)

### How it works and how it changes the machinery

1. **Explicit Set-Proof Bundle layout (`src/comment_review/flows/set_proof.py`)**
   Every set proof written by `stage close` (`<run-dir>/proof_<stage>`), `proof --jacket` (`<run-dir>/proof`, `<run-dir>/accepted`), and `proof --copy` (`--out <dir>`) has one uniform, disjoint directory layout owned by `SetProofLayout(root: Path)`:
   - `<bundle>/pages/<rel>` -- **the pure revise root**: holds strictly and exclusively drafted target-repository pages at their repo-relative paths `<rel>`, and zero other files (empty directory when 0 pages were altered). Built solely through `flows.revise.pull`, restoring `flows/revise.py:8-12`'s single-purpose revise-root invariant literally while keeping `revise.py` the sole caller of `proof_setter.run` (`tests/test_no_second_draft_path.py`).
   - `<bundle>/views/<rel>.diff` and `<bundle>/views/<rel>.diff3` -- comparison views, completely outside `pages/`.
   - `<bundle>/imprimatur.json` -- approved `a*` (docstring) and `f0` (interpreter-line) cues per drafted page, at the bundle root outside `pages/`.

   Even if `<repo>` tracks or modifies `imprimatur.json`, `pages/imprimatur.json`, `views/alpha.py.diff`, `alpha.py.diff`, or `alpha.py.diff3`, its repository files live strictly under `<bundle>/pages/...` and can never collide with `<bundle>/imprimatur.json` or `<bundle>/views/...`.

2. **Unpolluted `<run-dir>/root<stage>` worktrees and sibling `<run-dir>/views<stage>/` (`flows/stage.py`)**
   - `stage open` (for stages with prior closed stages, `chain != []`) builds `<run-dir>/root<stage>` (`PROOF ROOT`) with **only** repository content: detached git worktree at `jacket.ref`, `manuscript/` overlay, `manuscript-deleted.json` removals, prior closed stages' drafted pages, and `freeform/draft/` overlay. `proof_views.save_replay` is no longer called on `root<stage>`.
   - Cumulative comparison views of prior closed stages against `<repo>` are written outside the worktree to `<run-dir>/views<stage>/<rel>.diff` and `<rel>.diff3` (cleaned on `open_stage` rollback and in `reopen_stage` `_discard`).
   - `stage open` prints `proof views <views_dir>` alongside `original root <repo>; proof root <root>` when `chain != []` (at stage 1 where `chain == []`, `PROOF ROOT == ORIGINAL ROOT` and no prior stage views exist).

3. **Single cumulative stage-chain assembly owner (`flows/set_proof.py` + `flows/stage.py`)**
   Consolidate `_build`, `_close` + `_views_through_stage`, and `_replay` + `_replayed` into one shared cumulative stage-chain replay procedure `replay_chain(...)`:
   - Starts from a detached worktree at `jacket.ref` overlaid with `manuscript/` (minus `manuscript-deleted.json`) and verifies `_verify_checkout_unchanged` against `<repo>` (`original_binder.json`).
   - Iterates through the stage sequence `[(stage_name, chief_copy), ...]` in topology order (with optional `only` map for `proof --jacket --only`):
     - Validates unseen move-destination files against `<repo>` (`_verify_unseen`, persisting `original_binder.json` growth on `stage open` and `proof --jacket`, while checking without mutating `original_binder.json` during `stage close` so a later failed close or `stage open` test sees an unmutated baseline).
     - Applies each stage's `Docket` via `revise.pull` into the working tree, accumulating **both** `written: dict[str, set[str]]` (every drafted page -> union of approved `documented` `a*`/`f0` cues across all stages in the chain) and `views: list[StageView]`.
   - **Three callers, one rule**:
     - `stage open` (`_build`): runs `replay_chain` over prior closed stages directly into `<run-dir>/root<stage>`, overlays `freeform/draft/`, and writes `views` to `<run-dir>/views<stage>/`.
     - `stage close` (`_close`): runs `replay_chain` over `[(*prior_closed_stages), (name, chief_copy)]` in a temporary worktree, populates a temporary sibling bundle `staging` (`staging/pages/`, `staging/views/`, `staging/imprimatur.json` from cumulative `written`), runs `flows.prove_unchanged.run(original_repo, staging / "pages", [original_repo / rel for rel in written], approved=written)` against `original_repo` (refusing `stage close` if `failures > 0`, enforcing `Process: #438` item 2 and fixing `C5`), then atomically commits `staging` -> `<run-dir>/proof_<stage>` and updates `jacket.json`. (`_original_repo_for_close` resolves `--repo`, else `original_binder.json`'s `read_from["root"]`, else `rows[0]`'s `entry.root`, so `original_repo` is always defined.)
     - `proof --jacket` (`replay`): runs the exact same `replay_chain` + `prove_unchanged.run` + bundle commit into `out` (`out/pages/`, `out/views/`, `out/imprimatur.json`), printing `<rel> -> <out>/pages/<rel>` for each drafted page.
   - **Single-copy `proof --copy` (`commands/proof.py` -> `flows/set_proof.py`)**: builds `staging/pages/` via `revise.pull`, writes `staging/views/` via `proof_views.save_copy` and `staging/imprimatur.json` via `imprimatur.save(staging, pulled.documented)`, and atomically renames `staging` -> `out`, printing `<rel> -> <out>/pages/<rel>`.
   - **Net removals**:
     - Delete `_views_through_stage` from `flows/stage.py` (eliminating re-transcription against `root<prev>` and allowing earlier `root<prev>` worktrees to be removed before later stages close).
     - Delete `_close`'s separate `revise.pull` + non-cumulative `imprimatur.save` + `save_views` branch in `flows/stage.py`.
     - Delete unused `save_docket` and `save_views`'s `transcription is None` branch from `flows/proof_views.py` (zero callers anywhere in `src/`, `tests/`, or `scripts/`).

4. **Transactional staging and rollback across all four operations**
   - Every bundle build (`proof --copy`, `proof --jacket`, `stage close`) creates its staging directory inside `target.parent` (same filesystem), builds and verifies all three parts (`pages/`, `views/`, `imprimatur.json`), and publishes with a single atomic `staging.replace(target)` rename. Any refusal or `BaseException` removes `staging`, temporary worktrees, and newly created empty ancestor directories in `finally` without `target` ever having existed.
   - In `stage close`, if `save_jacket` fails after `proof_<stage>` is swapped into place, the handler removes the new `proof_<stage>` (and restores any prior directory moved aside) before re-raising.
   - In `stage open`, `BaseException` cleanup removes `root<stage>`, `views<stage>`, `binder<stage>.json`, and seeded `copies/` so a failed open leaves zero artifacts behind.

5. **Pure-tree consumers (zero sidecar heuristics)**
   - `flows/lost.py`: `overlays` passed to `lost` are pure draft trees (`"<run-dir>/proof/pages"` and `"<run-dir>/freeform/draft"`). Remove the silent `if (repo / rel).is_file():` sidecar-skipping filter; instead, validate up front that every file `rel` in `overlay` exists at `(repo / rel).is_file()` and refuse at exit `2` if not (so accidentally passing `<run-dir>/proof` instead of `<run-dir>/proof/pages` fails loudly rather than silently reporting `0 sentences in no file`).
   - `commands/prove_unchanged.py` / `flows/prove_unchanged.py`: receives `--drafts "<drafts>/pages" --imprimatur "<drafts>/imprimatur.json" --repo . <path> ...` (and can optionally allow `paths` with `nargs="*"` to default to enumerating all files in `--drafts` when omitted, since `--drafts` holds strictly drafted pages).
   - Shipped prose (`SKILL.md`, `references/write.md`, `references/review.md`, `references/reviewer-brief.md`, `references/compact.md`) and smoke/tests:
     - `SKILL.md` Stage 4 / Turn packets pass `PROOF VIEWS` (`<run-dir>/views<stage>`, or `NONE` at stage 1) beside `ORIGINAL ROOT` and `PROOF ROOT`; Stage 7a runs `lost` on `"<run-dir>/proof/pages"` and hands the author `git diff --no-index "<path>" "<run-dir>/proof/pages/<path>"`.
     - `references/review.md`: `PROOF DIR` is `"<run-dir>/proof/pages"` (or `"<run-dir>/accepted/pages"`), with optional `PROOF VIEWS` (`"<run-dir>/proof/views"` / `"<run-dir>/accepted/views"`), so `addresses resolve <address> --repo "<PROOF DIR>"` and Proofreader file reads see strictly set pages.
     - `references/write.md`: Step 1 runs `prove_unchanged --drafts "<drafts>/pages" --imprimatur "<drafts>/imprimatur.json"`, and Steps 2-3 copy every draft from `"<drafts>/pages/<path>"` (where zero non-repository files exist).
     - `reviewer-brief.md` and `compact.md`: inspect `<out>/pages/<path>` alongside `<out>/views/<path>.diff` and `<out>/views/<path>.diff3`.
   - **Extension beyond core set-proof scope for full workspace isolation (`I6` item 2)**:
     To eliminate the remaining namespace overlap noted in raw part `I6` item 2 (where Stage 4 and Turn reviewers write `@path` `.txt` files and `proof --copy --out "<FREEFORM DIR>/proof"` inside `<FREEFORM DIR>`, which also mirrors repository paths `<FREEFORM DIR>/<path>` for freeform files), add a dedicated `SCRATCH DIR` (`<run-dir>/scratch/<stage>_<role>_<n>`, cleaned in `stage reopen` `_discard`) to Stage 4 and Turn packets in `SKILL.md` and `reviewer-brief.md` (matching Stage 6 `compact.md`'s existing `<scratch-dir>`), leaving `FREEFORM DIR` exclusively for freeform copies and `findings.json`.

### Rules, thresholds, special cases, and project-owner decisions

- **Rules / thresholds / special cases added**: **Zero** thresholds or heuristic rules. By writing `imprimatur.json` uniformly for `proof --copy` as well as `stage close` and `proof --jacket`, every set-proof bundle has the exact same `{pages/, views/, imprimatur.json}` structure with zero mode special cases.
- **Decisions left for the project owner**:
  1. **Scope of `proof_<stage>/pages/` when earlier stages altered pages that `<stage>` left untouched**:
     - *Recommended (zero special cases)*: `proof_<stage>` holds the full cumulative set proof of all stages closed through `<stage>` (`s_1 .. s_k`), so `proof_6` after a clean Stage 6 still holds the run's set pages, cumulative `imprimatur.json`, and cumulative views (replacing `tests/test_stage_command.py:877-923` `test_stage_close_omits_diff_sidecars_for_undrafted_earlier_pages`, which pinned the old non-replay `_close` behavior).
     - *Alternative*: filter the emitted `pages/`, `views/`, and `imprimatur.json` keys at the end of `replay_chain` in `stage close` to `last_stage_scheduled_paths`, which preserves `test_stage_close_omits_diff_sidecars_for_undrafted_earlier_pages` while still carrying full cumulative `a*`/`f0` cues and cumulative views on every page `<stage>` drafted (`C5`).
  2. **Whether to include the `SCRATCH DIR` vs `FREEFORM DIR` packet split (`I6` item 2) in this change** or scope this change strictly to set proofs and `root<stage>` worktrees.

### What happens with the next case nobody has seen

- **Target repository tracks `imprimatur.json`, `alpha.py.diff`, `alpha.py.diff3`, `pages/foo.py`, or `views/bar.py`**: Absorbed by construction. Repository files live exclusively in `root<stage>/<rel>` and `<bundle>/pages/<rel>`; tool files live exclusively in `views<stage>/...`, `<bundle>/views/...`, and `<bundle>/imprimatur.json`.
- **A future tool artifact is added to set proofs (e.g. a stage summary or provenance ledger)**: Absorbed without touching any consumer of drafted pages (`lost`, `prove_unchanged`, `addresses resolve`, Stage 7b copy-back), because `<bundle>/pages/` remains strictly drafted repository files and any new bundle metadata sits outside `pages/`.
- **An agent accidentally passes `<run-dir>/proof` instead of `<run-dir>/proof/pages` to `lost`**: Caught deterministically at exit `2` because `lost` requires every file in an overlay to correspond to a file in `<repo>` rather than silently skipping unmatched paths.
- **Extreme corner inside `views/`**: If a target repo simultaneously edits a file `foo.py` *and* a file inside a directory literally named `foo.py.diff/bar.py`, `views/foo.py.diff` (file) and `views/foo.py.diff/bar.py.diff` (directory) would share a path inside `views/` (never affecting `pages/` or `<repo>`). If even file-vs-directory suffix collision inside `views/` should be impossible, splitting `views/` into `views/diff/<rel>.diff` and `views/diff3/<rel>.diff3` does not eliminate `foo.py.diff` directory vs file, whereas `views/diff/<rel>` and `views/diff3/<rel>` (or `views/<rel>/changes.diff`? No, keeping `views/<rel>.diff` preserves `.diff` file extensions) only encounters an issue if a repo names a *directory* `<edited-file>.diff/`.

---

## Candidate 2: Pure Revise-Root `--out` + Out-of-Band Sibling Flags (`--views-out`, `--imprimatur-out`) and Run-Dir Siblings

### How it works and how it changes the machinery

1. **Preserve `--out` (and `<run-dir>/proof`, `<run-dir>/accepted`, `<run-dir>/proof_<stage>`, `<run-dir>/root<stage>`) as flat, pure repository-mirror directories**
   - Every drafted page path remains `<out>/<rel>` (`<run-dir>/proof/<path>`, `<run-dir>/accepted/<path>`, `<run-dir>/proof_<stage>/<path>`), literally matching existing docstrings in `flows/revise.py:8-12` and `commands/proof.py:24-27` and keeping `SKILL.md:763, 785`, `references/review.md:37`, and `references/write.md:71, 95, 102` page paths shallow (no `/pages/` segment).
   - Zero sidecars are ever written inside `--out` or `root<stage>`.

2. **Out-of-band sibling paths for comparison views and `imprimatur.json`**
   - **`commands/proof.py`**:
     - `--out DIR` (required): pure revise root holding only drafted pages `<DIR>/<rel>`.
     - Add `--views-out VDIR` (optional; must not exist yet; validated pairwise disjoint from `--repo` and `--out`): writes `<VDIR>/<rel>.diff` and `<VDIR>/<rel>.diff3`.
     - Add `--imprimatur-out FILE` (optional, valid only with `--jacket`; validated outside `--repo`, `--out`, and `--views-out`): writes cumulative `imprimatur.json` to `FILE` (`<run-dir>/imprimatur.json` for Stage 7a, `<run-dir>/accepted-imprimatur.json` for Stage 7b `--only`).
   - **`flows/stage.py`**:
     - `stage open` (for `chain != []`): `<run-dir>/root<stage>` holds only repo files; prior-stage comparison views write to `<run-dir>/views_open_<stage>/`.
     - `stage close`: writes pure drafted pages to `<run-dir>/proof_<stage>/`, cumulative comparison views to `<run-dir>/views_<stage>/`, and cumulative imprimatur to `<run-dir>/imprimatur_<stage>.json`.

3. **Shared cumulative assembly and consumer validation**
   - Uses the exact same `flows/set_proof.py` `replay_chain` cumulative stage-chain assembly, `stage close` `prove_unchanged` verification against `<repo>`, dead `save_docket` / `_views_through_stage` removal, and fail-loud `flows/lost.py` validation as Candidate 1.
   - Updates `SKILL.md`, `references/write.md`, `references/reviewer-brief.md`, `references/compact.md`, and `scripts/smoke_middle.ps1` to pass `--views-out` and `--imprimatur-out` on `proof` invocations (verified by `tests/gates/test_skill_commands.py`).

### Rules, thresholds, special cases, and project-owner decisions

- **Rules and special cases added**:
  1. Adds two new CLI flags on `proof` (`--views-out` and `--imprimatur-out`), plus the flag-combination refusal `--imprimatur-out requires --jacket`.
  2. Adds a pairwise path-disjointness validation rule across `{--repo, --out, --views-out, --imprimatur-out}` so a caller cannot pass `--imprimatur-out "<out>/imprimatur.json"` or `--views-out "<out>"` and recreate the namespace collision.
  3. Multi-target rollback rule: because `--out`, `--views-out`, and `--imprimatur-out` (and `proof_<stage>/`, `views_<stage>/`, `imprimatur_<stage>.json`) are three separate filesystem entries rather than one bundle directory, committing requires three sequential renames with compensating `remove_tree`/`unlink` cleanup if rename #2 or #3 (or `save_jacket`) fails.
- **Decisions left for the project owner**:
  1. Whether `--views-out` and `--imprimatur-out` on `proof --jacket` (and `--views-out` on `proof --copy`) should be optional (allowing callers to omit views/imprimatur) or required so an agent cannot accidentally omit `--imprimatur-out` at Stage 7a/7b and lack the imprimatur needed by Stage 7b `prove_unchanged`.
  2. Same `proof_<stage>` cumulative-pages vs stage-scheduled-pages choice as Candidate 1.

### What happens with the next case nobody has seen

- **Target repository tracks `imprimatur.json` or `<path>.diff`/`.diff3`**: Absorbed as long as pairwise disjointness checks reject overlapping CLI paths.
- **A caller or LLM omits `--views-out` or `--imprimatur-out`, or another stage metadata file is needed later**: Unlike Candidate 1 (where `--out <bundle>` atomically produces all set-proof outputs under one directory with zero extra flags), Candidate 2 either allows incomplete set proofs when optional flags are omitted or requires adding another `--*-out` flag, pairwise overlap check, and multi-target rollback leg for each new set-proof artifact. For this reason, **Candidate 1** is marked as the best possible end result.

---

## Notes for the Coordinator

1. **Interaction with `P1` (`EditCopy(role="copy-chief")` / `transcribe_copy` / `proof_views.py` / `lost.py`)**:
   - `P1` and `P13` touch overlapping functions in `flows/stage.py` (`_build`, `_views_through_stage`, `_close`, `_replay`/`_replayed`), `flows/proof_views.py` (`save_replay`), and `flows/lost.py` (`lost_sentences`).
   - Consolidating `stage open`, `stage close`, and `proof --jacket` onto one cumulative assembly owner in `P13` directly eliminates one set of redundant re-transcriptions (`_views_through_stage`) noted in `P1` (`A1` item 3) and gives `P1` a single stage-replay pipeline through which any richer post-Stage-5 move or multi-role `.diff3` representation flows uniformly into `stage open`, `stage close`, and `proof --jacket`.
2. **Interaction with `P22` (`differences.diff3` line-termination in `flows/proof_views.py`)**:
   - `P22` (`I2`) modifies `_render_diff3` / `differences.diff3` string rendering inside `flows/proof_views.py`, whereas `P13` changes output directory routing (`<bundle>/views/` vs `<out>/`) and removes dead `save_docket`. Keeping rendering functions in `proof_views.py` decoupled from output directory layout allows `P13` and `P22` to compose cleanly.
3. **Interaction with `P19` (`reading/prose.py`) and `P4` (`flows/stage.py:_discard`)**:
   - `P19` touches paragraph folding in `reading/prose.py` (called by `flows/lost.py:_lines`), which is orthogonal to `P13`'s overlay file enumeration in `flows/lost.py:58-65`.
   - `P4` (`A8`) touches `flows/stage.py:_discard` (cleaning `<stage>_batch*.json` on `stage reopen`), where `P13` also cleans `<run-dir>/views<stage>` (and optional `scratch/<copy_stem>`).
4. **Test constraint in `tests/test_stage.py:586-608` (`test_original_binder_grows_only_after_verifying_new_file_sha`)**:
   - That test asserts `original_binder.json` has not yet grown on disk immediately after `close_stage("4a")` (growing on `open_stage("4c")` / `replay`). In the shared cumulative `replay_chain` helper, passing `persist_original_binder=False` during `stage close` (still verifying unseen destination file SHAs against `<repo>`, while writing the grown `original_binder.json` only on `stage open` and `replay`) preserves that invariant and ensures `stage close` mutates no run baseline files prior to its atomic commit.
5. **Scope note on raw part `I6` item 2 (`FREEFORM DIR` scratch dual duty)**:
   - `P13`'s problem statement and Criteria 1-7 focus on set-proof and stage-worktree directories (`imprimatur.json`, `.diff`, `.diff3`, `root<stage>`, `proof_<stage>`, `proof`, `accepted`, `proof --copy`), while raw part `I6` item 2 also noted `@path` `.txt` and `proof --copy` scratch usage inside `FREEFORM DIR`. Candidate 1 notes the optional `SCRATCH DIR` packet split so the coordinator can either include or defer it cleanly.
