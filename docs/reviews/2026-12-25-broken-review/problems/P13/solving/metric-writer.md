# Evaluation Criteria for P13

Problem: Set-proof and stage-worktree directories co-locate drafted source files with sidecar metadata (`imprimatur.json`, `.diff`, `.diff3`) without a shared cumulative assembly owner.

1. **Disjoint repository-content and tool-artifact namespaces (collision impossible by design)**
   Tool-generated metadata (`imprimatur.json`) and comparison views (`.diff`, `.diff3`) cannot collide with, overwrite, or alias any target-repository relative path across `stage open`, `stage close`, `proof --jacket`, and `proof --copy` outputs, even when the target repository tracks or modifies files named `imprimatur.json`, `<path>.diff`, or `<path>.diff3`.

2. **Unpolluted stage source worktrees (`<run-dir>/root<stage>`)**
   An opened stage's working source tree (`<run-dir>/root<stage>`) holds only target-repository files (the run's base ref overlaid with manuscript files, prior closed stages' set pages, and freeform drafts) and zero tool-generated sidecar files, so git worktree operations and directory-scoped `gather` walks over `root<stage>` encounter no non-repository files.

3. **Structural identification of drafted pages without heuristics or manual agent filtering**
   Every consumer of drafted pages -- `lost`, `prove_unchanged`, Proofreader `addresses resolve`, Stage 7b validation in `<run-dir>/build`, and Stage 7b final copy-back into `<repo>` -- enumerates or receives strictly the drafted target-repository pages by construction, without relying on `(repo / rel).is_file()` existence heuristics (`flows/lost.py`), file-extension exclusions, or LLM instructions to skip non-draft files co-located in a draft tree (`references/write.md`).

4. **Cumulative correspondence across pages, imprimatur cues, and comparison views at every stage (`C5`, `Process: #438`)**
   For every set proof produced at stage close (`proof_<stage>`) as well as at full-run or selective replay (`proof`, `accepted`), the drafted pages, the imprimatur record of approved `a*` (docstring) and `f0` (interpreter-line) cues, and the `.diff` / `.diff3` comparison views represent the exact same cumulative set of approved changes relative to `<repo>` (`ORIGINAL ROOT`). Running `prove_unchanged` against `<repo>` using a stage set proof and its imprimatur record succeeds even when an `a*` or `f0` change on a drafted page was approved in an earlier stage (`C5`), and `stage close --chief` refuses if set-proof code-preservation verification fails (`Process: #438`).

5. **Single cumulative set-proof assembly rule and net removal of duplicated/compensating machinery**
   Cumulative multi-stage derivation of drafted pages, approved `a*`/`f0` imprimatur cues, and comparison views against `<repo>` is governed by one shared assembly responsibility rather than parallel, independently maintained implementations across `stage open`, `stage close`, and `proof --jacket` replay, removing both the duplicated builder paths that allowed `stage close` and `replay` to diverge and the compensating sidecar-filtering heuristic in `flows/lost.py`.

6. **Transactional cleanup across all outputs on refusal or error**
   If transcription, drafting, address verification, code-preservation verification, imprimatur writing, or comparison-view writing refuses or fails on I/O during `stage open`, `stage close`, `proof --jacket`, or `proof --copy`, no partial draft directory, stray imprimatur or `.diff`/`.diff3` output, or half-closed `jacket.json` entry remains on disk (preserving the transactional staging property of `flows/revise.py`).

7. **Fit with governing workflow, architecture boundaries, and repository gates**
   - `<repo>` (`ORIGINAL ROOT`) remains byte-for-byte untouched (including line endings and zero untracked sidecars) until Stage 7b final copy-back (`Process: #438`, `#443`).
   - Stage 4 and Turn reviewers (`stage open` and `proof --copy`), Stage 5 copy chief (`proof_<stage>`), Stage 6 condenser, Stage 8 Proofreader (reading `proof` / `accepted` beside `<repo>`), and the Stage 7a author (running direct `git diff --no-index` commands against `<repo>/<path>` and the drafted page per `Process: #439`) retain direct access to set proof pages and `.diff` / `.diff3` comparison views (`Process: #438`).
   - The design obeys package area isolation (`tests/test_areas.py`, `.claude/rules/design.md`), keeps `flows/transcribe.py` free of `MasterProof` (`Process: #435`), preserves CLI-only structured container authoring (`Process: #434`), follows generic path handling and Python 3.11 stdlib-only constraints (`.claude/rules/shipped.md`), and keeps CLI flags, shipped skill/reference prose (`SKILL.md`, `references/*.md`), `vocabulary.toml`, and all `Process: #441` gates aligned without relaxing any gate.
