# Metric Check for P13

## Problem Unity and Statement Check

- **Split:** None. `P13` is one problem with one underlying design cause. Before `0.2.4`, `flows/revise.py:8-12` and `commands/proof.py:24-27` defined a single-purpose revise root holding strictly the drafted repository pages and no other files. When `0.2.4` added multi-part set proofs (`Process: #415/#417` `imprimatur.json`, `Process: #429` `.diff`/`.diff3` views, `Process: #438` per-stage `root<stage>`, `proof_<stage>`, and `proof`/`accepted`), no shared owner was introduced for what a set proof contains on disk or how a cumulative set proof is assembled across stages. Consequently, four callers (`commands/proof.py:177`, `flows/stage.py:348` `_build`, `flows/stage.py:864-898` `_close`, and `flows/stage.py:1016-1022` `_replay`) each open-coded their own assembly of `{drafted pages, imprimatur, comparison views}` and wrote sidecars directly into the repository-relative file tree. Because set-proof assembly ownership and set-proof artifact layout ownership define the constructor and representation of the same missing boundary over the same call sites, solving one without the other would either leave duplicated cumulative assembly diverging (`C5`) or leave mixed repository/sidecar trees colliding (`W11`, `A3`, `D6`, `I6`). (Unrelated worktree-pinning and `FREEFORM DIR` scratch overloading are already separated into `P12` and `P14`.)
- **Restatement:** None. Both the statement and consequence in `problems/P13/problem.md` match what `C5`, `W11`, `A3`, `D6`, and the set-proof sites of `I6` demonstrate in the source tree (`flows/stage.py`, `flows/imprimatur.py`, `flows/proof_views.py`, `flows/lost.py`, `commands/proof.py`, `references/write.md`). `problems/P13/problem.md` was left unchanged.
- **Not yet understood:** No (7 of 7 criteria pass).

---

## Per-Criterion Check

### Criterion 1: Disjoint repository-content and tool-artifact namespaces (collision impossible by design)
- **Test 1 (Checkable against a proposed design):** **PASS** -- A reader can test any proposed path/flag layout against a target repository tracking `imprimatur.json`, `<path>.diff`, or `<path>.diff3` across `stage open`, `stage close`, `proof --jacket`, and `proof --copy` and check directly whether any tool-generated metadata or view path can equal or alias a repository-content path.
- **Test 2 (Describes the result, not a solution's shape):** **PASS** -- States the namespace-disjointness outcome without prescribing how or where metadata and comparison views are placed (e.g. sibling directories, bundle subdirectories, or explicit output flags) or naming a design pattern.
- **Evidence support:** **PASS** -- Directly supported by `W11` (`flows/lost.py:59-65`), `A3` (`commands/proof.py:24-27, 176-180`, `flows/stage.py:348, 886-897, 1017-1021`), `D6` (`flows/imprimatur.py:24-30`, `flows/proof_views.py:84-112`), and `I6` (`flows/stage.py:348-349, 886-898, 1017-1022`).
- **Decision:** **KEEP**

### Criterion 2: Unpolluted stage source worktrees (`<run-dir>/root<stage>`)
- **Test 1 (Checkable against a proposed design):** **PASS** -- A reader can inspect what `stage open` writes into `<run-dir>/root<stage>` in any proposed design and verify that zero non-repository tool sidecars exist inside that worktree before or after `_gather_and_seed`.
- **Test 2 (Describes the result, not a solution's shape):** **PASS** -- States the required cleanliness of the stage's working source tree (`<run-dir>/root<stage>`) without prescribing where `stage open`'s comparison views live instead or how reviewers access them.
- **Evidence support:** **PASS** -- Directly supported by `A3` (`flows/stage.py:348`), `D6` (`flows/stage.py:348`), and `I6` (`flows/stage.py:348-349, 599-605`).
- **Decision:** **KEEP**

### Criterion 3: Structural identification of drafted pages without heuristics or manual agent filtering
- **Test 1 (Checkable against a proposed design):** **PASS** -- A reader can trace each named consumer (`lost`, `prove_unchanged`, Proofreader `addresses resolve`, Stage 7b `<run-dir>/build` validation, and Stage 7b copy-back into `<repo>`) in a proposed design and verify that each receives or enumerates strictly drafted target-repository pages without `(repo / rel).is_file()` checks, extension blacklists, or prompt-level caveats over a mixed tree.
- **Test 2 (Describes the result, not a solution's shape):** **PASS** -- Rules out heuristic and manual filtering over mixed trees while leaving open any structural separation (pure draft roots, bundle subtrees, CLI copy/apply surfaces, or explicit manifests).
- **Evidence support:** **PASS** -- Directly supported by `W11` (`flows/lost.py:59-65`), `A3` (`flows/lost.py:58-65`, `references/write.md:12-13, 71-72, 95, 102-104`), `D6`, `I6`, and governing Stage 8 `references/review.md:37` (`addresses resolve <address> --repo "<PROOF DIR>"`).
- **Decision:** **KEEP**

### Criterion 4: Cumulative correspondence across pages, imprimatur cues, and comparison views at every stage (`C5`, `Process: #438`)
- **Test 1 (Checkable against a proposed design):** **PASS** -- A reader can trace multi-stage edits (e.g. Stage `4a` altering `f0` or `a1` on `alpha.py` followed by Stage `4c` editing `b1` on `alpha.py`) through a proposed design's `proof_<stage>`, `proof`, and `accepted` outputs and verify that drafted pages, imprimatur `a*`/`f0` cues, and `.diff`/`.diff3` views match the same cumulative set of approved changes against `<repo>`, that `prove_unchanged` against `<repo>` succeeds on `proof_<stage>`, and that `stage close --chief` refuses on code-preservation failure.
- **Test 2 (Describes the result, not a solution's shape):** **PASS** -- States the correspondence invariant across the three outputs and the `prove_unchanged` / `stage close` verification result without dictating whether cumulative state is derived via full replay, persisted stage metadata, or another mechanism.
- **Evidence support:** **PASS** -- Directly supported by `C5` (`flows/stage.py:883-886`), `A3` (`flows/stage.py:864-897, 1013-1022`), `D6` (`flows/stage.py:883-892`), and governing `docs/decision-log.md` `Process: #438`.
- **Decision:** **KEEP**

### Criterion 5: Single cumulative set-proof assembly rule and net removal of duplicated/compensating machinery
- **Test 1 (Checkable against a proposed design):** **PASS** -- A reader can inspect a proposed design's module responsibilities and call paths for `stage open`, `stage close`, `proof --jacket`, and `flows/lost.py` to check whether multi-stage cumulative derivation has one shared owner and whether the duplicated assembly paths and `flows/lost.py` `(repo / rel).is_file()` sidecar heuristic are removed.
- **Test 2 (Describes the result, not a solution's shape):** **PASS** -- Requires unified responsibility for cumulative derivation and removal of duplicated/compensating code (directly addressing `P13`'s `"without a shared cumulative assembly owner"`), without prescribing any named design pattern, module/class structure, or replay algorithm.
- **Evidence support:** **PASS** -- Directly supported by `P13`'s statement, `C5`, `W11` (`flows/lost.py:59-65`), `A3` (`flows/stage.py:348, 864-897, 1013-1022`), and `D6`.
- **Decision:** **KEEP**

### Criterion 6: Transactional cleanup across all outputs on refusal or error
- **Test 1 (Checkable against a proposed design):** **PASS** -- A reader can trace refusal and `OSError`/exception paths across `stage open`, `stage close`, `proof --jacket`, and `proof --copy` in a proposed design and check that when outputs span separated draft, imprimatur, and view paths, a failure in any step leaves zero partial directories, stray sidecars, or mutated `jacket.json` entries on disk.
- **Test 2 (Describes the result, not a solution's shape):** **PASS** -- Describes the post-failure all-or-nothing filesystem and manifest state (citing `flows/revise.py`'s existing transactional guarantee `A16`) without prescribing a staging or rollback mechanism.
- **Evidence support:** **PASS** -- Directly supported by `A3` (sound contrast `A16` at `flows/revise.py:17-20, 122-125`, plus `flows/stage.py:261-264, 874-916, 1016-1027`, `commands/proof.py:165-180`, and `flows/proof_views.py:231-239`) and `D6`.
- **Decision:** **KEEP**

### Criterion 7: Fit with governing workflow, architecture boundaries, and repository gates
- **Test 1 (Checkable against a proposed design):** **PASS** -- Every bullet names concrete, checkable invariants: zero writes/sidecars in `<repo>` before Stage 7b copy-back; direct access to set proof pages and `.diff`/`.diff3` views for Stage 4/Turn reviewers, Stage 5 copy chief, Stage 6 condenser, Stage 8 Proofreader, and Stage 7a author (`git diff --no-index`); and compliance with `tests/test_areas.py`, `MasterProof`-free `flows/transcribe.py`, CLI-only containers, generic path/Python 3.11 stdlib rules, and `test_skill_commands.py` / `Process: #441` gates.
- **Test 2 (Describes the result, not a solution's shape):** **PASS** -- Captures governing project constraints and actor access requirements (`Process: #434, #435, #438, #439, #441, #443`, `.claude/rules/design.md`, `.claude/rules/shipped.md`) without constraining how namespaces are separated or how shared assembly is structured.
- **Evidence support:** **PASS** -- Directly supported by `A3`, `D6`, `I6`, and the run record's governing requirements.
- **Decision:** **KEEP**
