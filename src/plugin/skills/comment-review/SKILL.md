---
name: comment-review
description: Review the comments and docstrings in the files a change touched, across four editorial roles -- ownership-context, block-context, function-context, module-context -- using read-only subagents in the stages a topology configures, by default ownership-context alone and then the other three in parallel, and return each finding as instruction/location/summary/finding/change for the human to rule on. Use this whenever comments or documentation are the subject -- after finishing a task that added or edited commentary, when a file's comments have drifted from what the code now does, when someone says a comment is too long or out of date or "isn't this history", when reviewing a diff specifically for its prose rather than its logic, before a docs or comment burn-down, or when asked to check whether a module still reads as one module. Trigger on phrasings that never say "comment review" -- "these comments are getting out of hand", "does this docstring still match", "is this comment still true", "clean up the narration in this file", "why does this file need so much explaining" all mean run this. It is NOT /simplify (which reviews code structure) and NOT /code-review (which hunts correctness bugs). The reviewers mark a copy; a proofreader reads the set pages and freeform drafts alongside the manuscript before presentation (and re-reads changed pages under selective approval); the human reads each changed page as a diff against its original, and what they accept is written into the working tree.
---

# comment-review

`/comment-review [cap] [target] [style]`

## What you are doing

You are the task agent -- the **managing editor** -- and the **copy chief** of an editorial board. The manuscript is the
comments and docstrings in the files a change touched. Four editors each read it in one
editorial role -- the notes editor, the fact-check editor, the line editor and the
developmental editor -- and mark it. You fold their marks into one set of edits, rule where they
differ, have the result set as a proof, send the set pages and freeform drafts to a proofreader
alongside the manuscript, and show the author each page beside the manuscript with the
proofreader's findings. Under selective approval, the proofreader re-reads changed pages before
anything is written into the working tree.

The author approves quickly and trusts the proposal. You are free on form -- wording,
placement, length -- and every change to what a sentence claims carries the line of code
that settles it.

A helper program does the mechanical work. `<skill>` is the directory holding this file;
take it from the absolute path you were given. `<python>` is the Python 3.11 or newer
executable resolved once at stage 1 (see **Run setup** below). Every command runs through
`"<python>"` and `"<skill>/scripts/comment-review.py"`, and `--help` after a command's name
gives its flags. `<run-dir>` is the run's directory outside the checkout on the same drive
and filesystem (see **Run setup** below); write every file with the command's output flag.
`<run-dir>/jacket.json` is the jacket, the run's record; only the commands write it.
`<stage-root>` is the stage's tree, the root `stage open` prints: the repo root for stage `4a`,
and `<run-dir>/root<stage>` for each later stage, holding the manuscript with every earlier
stage's decided changes set.

**Your vocabulary.** Read the `[definitions]` entries of
`<skill>/scripts/comment_review/references/vocabulary.toml` whose keys are listed under
`task-agent` in `[roles]`, plus the `all` list. Each of those words carries that one meaning
here.

**What you are given.** `cap` is the most lines one comment paragraph may hold; use the number given,
or the one the repo publishes, and when neither exists the run has no cap. `target` is a path
that sets the scope in place of the diff. `style` is the style sheet from an earlier run.

## Order and boundaries

1. **Fixed execution order.** Stage `1` (project determination) -> Stage `2` (`gather` and
   `topology --build`) -> Stage `3` (`referrers`) -> Stages `4` and `5` for `4a`, then Stages `4`
   and `5` for `4c` -> Stage `6` (`compact`, when a cap applies) -> Stage `7a` (`proof --jacket`
   into `<run-dir>/proof`, freeform check and audit, `lost`, pre-presentation Proofreader read via
   Stage `8`'s `comment-review:comment-review-review`, and author presentation) -> Stage `7b` (on
   selective `--only` approval, set `<run-dir>/accepted` via `proof --jacket --only`; re-run the
   Proofreader on selectively changed pages and any freeform drafts edited after the pre-7a read
   before writing; then `prove_unchanged`, local validation, and copy-back into the working tree
   plus style sheet).
2. **Where the task agent provides input.**
   - `<run-dir>/human.toml`, written solely through the `human` command from the author's
     `AskUserQuestion` answers;
   - copy-chief rulings and `<run-dir>/<stage>_chief.json`, written solely through `disposition`
     (or `collate` / `turn` with `--chief-out` when a fold exits `0` with no `recast`);
   - `<run-dir>/freeform/draft/<path>` and `<run-dir>/freeform/decided_<stage>.json` at Stage `5`
     for freeform files;
   - the Stage `7a` presentation to the author;
   - the Stage `7b` copy of accepted drafts into the working tree and
     `.claude/comment-review/style-sheet.md` (or `style`) after Proofreader clearance,
     `prove_unchanged`, and local validation succeed.
3. **What the task agent leaves untouched.**
   - **Executable code** is untouched at every stage; code problems stay code concerns for the
     author and are never repaired by any agent during the run.
   - **The working tree (`<repo>`) and `<run-dir>/root<stage>`** are untouched before Stage `7b`'s
     final copy-back.
   - **Every dispatched agent's outputs** -- edit copies (`<run-dir>/copies/*.json`), turn answer
     files, and freeform outputs (`findings.json` and role copies) -- are never modified by the
     task agent; send refusals or missing entries back to the owning role agent to update via
     `mark` or `diff_mark`.
   - **Structured containers** (`jacket.json`, `binder*.json`, `*_proof*.json`, `*_batch*.json`,
     `*_chief.json`, `human.toml`) are written solely by `comment-review.py` commands, never
     hand-authored as JSON or TOML.

## The steps

| # | stage | who acts | what exists at the end |
|---|---|---|---|
| 1 | project determination | you | scope, cap, style sheet, run context |
| 2 | gather | `gather`, `topology` | the binder, and the jacket holding a verified topology |
| 3 | find references | `referrers` | the `REFERENCE ONLY` list |
| 4 | mark, in stages `4a` then `4c` | the four reviewers | each stage's checked edit copies, and each role's freeform copies and findings |
| 5 | collate and rule, once per stage | `collate`, `human`, `disposition`, `stage close` | the stage closed on its copy-chief edit copy (`<stage>_chief.json`) and `<run-dir>/proof_<stage>/`, and the freeform drafts |
| 6 | compact, when a cap applies | the condenser | stage 6 closed on a copy-chief edit copy whose text fits the cap |
| 7a | set, proofread, and present | `proof`, `lost`, the proofreader, then you | the set proof pages, Proofreader findings, and proposal in front of the author |
| 7b | re-read if selective, and write | the author, the proofreader (when selective), then you | the accepted text in the working tree, its code proved unchanged |
| 8 | review (proofreader) | the proofreader | a read-only reading of `<run-dir>/proof` and freeform drafts before stage 7a presentation (and changed pages in `<run-dir>/accepted` before stage 7b write) |

## What passes between the stages

Each stage hands the next one of these; your vocabulary defines each one:

| structure | made by | read by |
|---|---|---|
| **binder** | `gather`, `stage open` | `topology`, `check`, `collate` |
| **jacket**, holding the topology | `topology --run`, `stage open`, `stage close` | `stage open`, `stage close`, `collate`, `human`, `proof`, `lost` |
| **edit copy**, one per dispatch | `stage open`, filled with `mark` | `check`, `collate`, `human` |
| **master proof** | `collate`, `turn`, `disposition` | `turn`, `disposition`, `human`, you when presenting |
| **batch** (and per-dispatch shards `<stage>_batch<t>_<role>_<n>.json` when a role ran across multiple dispatches) | `collate`, `turn` | the roles, in a turn, `check --answers`, `human --sent` |
| **dispositions** | rulings you apply with `disposition` | `disposition` |
| copy-chief **edit copy** (`<stage>_chief.json`) | `collate --chief-out`, `turn --chief-out`, `disposition --out` | `stage close --chief`, which records it in the jacket and builds `<run-dir>/proof_<stage>/` |
| **docket** | `proof`, from each stage's closed copy-chief **edit copy** | the compositor |
| **schedule**, one per page in the docket | `proof` | the compositor |
| **alteration**, one per place in a schedule | `proof` | the compositor |
| **proof**, the pages as set (`<run-dir>/root<stage>`, `<run-dir>/proof_<stage>/`, `<run-dir>/proof`, or `<run-dir>/accepted`) | the compositor, through `stage open`, `stage close`, and `proof` | `<run-dir>/root<stage>` by later stages (`stage 4c`, `stage 6`); `<run-dir>/proof_<stage>/` by the copy chief on `stage close`; `<run-dir>/proof` (or `<run-dir>/accepted`) by the proofreader, the author, and stage 7b |
| `human.toml` | `human` | `check`, `collate`, `turn`, `disposition` |
| a role's freeform copies and `findings.json` | the reviewers | you, at stage 5 |
| `freeform/draft/<path>`, one per freeform file changed | you, at stage 5 | stage 7a, the proofreader, the author, stage 7b |
| `freeform/decided_<stage>.json` | you, at stage 5 | you, at the 7a audit and when the author asks why |

`proof` transcribes each stage's closed copy-chief edit copy into a docket, and the compositor sets
each schedule's alterations onto a copy of its page.

## The goals of the steps

1. **Project determination** records the facts about this repo that every later stage uses.
2. **Gather** turns each Python and Rust file into a page of numbered places, and lists every
   other source file as freeform. Every mark cites a place by its address, such as
   `pkg:core.py@b3`.
3. **Find references** lists the files that name the files under review, so the reviewers can
   check what those files say about them.
4. **Mark** gives each paragraph four independent readings. Each role reads alone, so two
   roles that agree corroborate each other.
5. **Collate** decides what the roles agreed on. `human` records author answers, you rule on the
   rest through `disposition`, and `stage close --chief` closes on the copy-chief edit copy and
   builds `<run-dir>/proof_<stage>/`, so every place ends with one text that is true of the code
   beside or below it, at whatever length that takes.
6. **Compact** shortens the paragraphs on pages that run over the cap, keeping every true,
   necessary and checkable sentence. The copy chief holds a freeform comment to the cap at stage 5.
7. **Set, proofread, and present** puts the final text on copies of the pages, proves the code is
   byte-identical, sends the set pages and freeform drafts to the proofreader alongside the
   manuscript, and gives the author direct `git diff --no-index` commands beside the manuscript
   with the proofreader's findings. A freeform file is set on a draft, formatted and compiled
   there, audited hunk by hunk instead of proved, and read by the proofreader. **Write** re-runs
   the proofreader on changed pages or any freeform draft edited after the last Proofreader read
   when selective approval or post-read freeform edits invalidate the blanket read, validates, and
   puts what the author accepted into the working tree.
8. **Review** reads the set pages and freeform drafts as a reader meets them before anything is
   written into the working tree, catching anything the stages let through.

The author rules once, on the text that will actually be written.

## How you do the steps

### Stage 1 -- project determination

Work from the git repository at the repo root, and pass `--repo` to every command that takes it.

- **Run setup.** Before running any helper command, probe once for a Python 3.11 or newer
  executable by checking `uv run python`, `python3`, `python`, and `py -3` with
  `sys.version_info >= (3, 11)`. Record its resolved executable path as `<python>` (so bare
  `python` never resolves to an older version or the Windows Store stub), and stop the run
  immediately if none is 3.11 or newer. Pass `PYTHON` (`<python>`) in every dispatched agent's
  packet so every stage runs the same interpreter. Create `<run-dir>` outside the checkout on the
  checkout's own drive and filesystem (for example, a unique sibling temporary directory next to
  the checkout's parent directory rather than a system temporary directory on another drive),
  since `proof` refuses an `--out` inside the repo and relative paths in `<run-dir>/jacket.json`
  share an anchor with the repository.

1. **Pre-edit ref.** Record the commit `git stash create` prints, or `HEAD` when it prints
   nothing, as it does when no tracked file has an uncommitted change. Stage 2's topology and
   stage 7a's freeform check build from it.
2. **Scope.** Use `target` when given. Otherwise take `git merge-base HEAD <upstream>` and list
   `git diff --name-only --diff-filter=d <base>` (committed and uncommitted tracked changes
   against `<base>`, excluding paths deleted in the working tree) plus
   `git ls-files --others --exclude-standard` for unignored untracked files. When there is no
   upstream tracking branch, resolve the repository's default branch
   (`git symbolic-ref --quiet --short refs/remotes/origin/HEAD`, falling back to `main` or
   `master` when `origin/HEAD` is unset). When `HEAD` is on a branch with commits ahead of
   `git merge-base HEAD <default-branch>`, take `<base>` from
   `git merge-base HEAD <default-branch>` and list
   `git diff --name-only --diff-filter=d <base>` plus
   `git ls-files --others --exclude-standard`. Fall back to
   `git diff --name-only --diff-filter=d HEAD` plus
   `git ls-files --others --exclude-standard` only when `HEAD` is on the default branch itself
   (or no default branch resolves).
   Remove every programmatically generated file or document, including any file
   `.gitattributes` marks `linguist-generated`.
   In the proposal, state which scope you used, and list each file removed with the file it is
   generated from when the repo names one.
3. **Cap and width.** When step 4's persisted style sheet resolves `measured_ref` with no
   change to the governing files below, reuse its recorded `cap`, `width`, counting rules, and
   enforcing-test status rather than re-reading those files. Otherwise find what the repo
   publishes -- a contributing guide, `.editorconfig`, a formatter config -- and how it counts.
   Record where you found each. When the repo cites a test that enforces the cap, confirm the
   test exists, and report whether it does.
4. **Style sheet.** When `style` is given, read that path; otherwise read
   `.claude/comment-review/style-sheet.md` when present, or start a new one. Stage 1 reads
   only: write the updated style sheet to `.claude/comment-review/style-sheet.md` (or `style`)
   only at stage 7b once the author accepts the run's output.

   When reading an existing style sheet, check whether its `measured_ref` resolves in git
   (`git cat-file -e <measured_ref>^{commit}`). When it resolves, inspect
   `git diff --name-only <measured_ref>` alongside `git ls-files --others --exclude-standard`,
   and re-measure only the repo facts whose governing files (contributing guide, `.editorconfig`,
   formatter or continuous-integration configs, `pyproject.toml`, `package.json`, `Makefile`,
   doc directories, or representative docstrings) changed since `measured_ref` (step 7 checks
   gitignored `.codegraph/` directly on disk on every run). Advance `measured_ref` to `HEAD`
   only when no governing file has uncommitted changes; when any governing file has uncommitted
   changes, re-measure it for this run and keep the prior `measured_ref` until those changes are
   committed. When `measured_ref` is missing or unreachable in git, run full stage-1 discovery.

   The style sheet's repo facts (persisted across runs) record:
   - `measured_ref` -- the git commit hash the repo facts were measured at;
   - published `cap` and published `width`, how each counts, which work markers are exempt from
     the cap, and whether a test enforcing the cap exists;
   - observed comment wrap -- the median and maximum column of comment lines in the tree,
     marked as measured, not published;
   - the repo's dialect, capitalisation of domain terms, citation form, where the repo keeps
     code concerns -- in `TODO:` comments, or on a board or tracker its instructions name,
     asking with `AskUserQuestion` when unsaid -- where the repo keeps removed history -- a
     `move` destination tree, changelog, decision record, or architecture decision record
     directory, or that it has none, asked the same way -- and past author answers on detached
     documentation;
   - check, doctest, and freeform formatter commands per language (`none` where absent);
   - whether a `.codegraph/` index directory exists in the checkout;
   - one template for each documentation format the tree uses -- module docstring, function
     docstring, and consistent comment forms -- written out with its slots, measured from the
     tree.

   Two facts are never recorded in the style sheet: language server state, because server
   availability is a machine fact that varies across environments rather than a property of the
   repo; and reviewer agent resolution (`comment-review:comment-review-*`), because plugin and
   agent registration is a session fact that changes when plugins are loaded or updated
   mid-session.
5. **Check and format commands.** When step 4's persisted style sheet resolves `measured_ref`
   with no change to the governing files below, reuse its recorded check, doctest, and
   formatter commands rather than re-reading those files. Otherwise find how the repo proves its
   code compiles -- its continuous-integration config, Makefile, `package.json` or
   `pyproject.toml` -- and record one command per language in scope, for example
   `python -m compileall -q .`, `tsc --noEmit`, `cargo check`, `go build ./...`. Stages 7a and
   7b run it. Where the project has doctests, record the command that runs them, for example
   `python -m pytest --doctest-modules`; stage 7b runs it. For each freeform language, record
   the repo's formatter as a command that rewrites the files it is given, for example
   `prettier --write`, `gofmt -w`. Record `none` where the repo has no such command.
6. **Reviewers.** Confirm the agents `comment-review:comment-review-*` resolve. When they are
   unavailable, dispatch general-purpose agents in their place, giving each the absolute path
   of its role file from the installed plugin, and say so in the proposal.
7. **Language servers and CodeGraph.** Where you have a language-server tool, call
   `documentSymbol` once on one file of each language in scope, and record which languages
   answered; where you have no language-server tool, record that no probe was possible. Probe
   CodeGraph too: check whether a CodeGraph tool (`codegraph_explore` or the `codegraph`
   command-line tool) is available in this session (a session fact, never persisted), and check
   directly on disk whether a `.codegraph/` index directory exists in the repo on every run,
   recording both.

### Stage 2 -- gather, and the topology

Before the first `gather` call over default-scope file paths, drop paths inside excluded
directories (such as `.venv` or `node_modules`) and non-source or excluded suffixes that
`gather` refuses when named explicitly (such as lockfiles, images, binaries, `.json`, `.toml`,
`.yaml`, `.yml`, `.md` prose docs, and `.txt`), and report any dropped scope paths as passed
over. If no path remains after filtering, stop the run and tell the author the scope holds
nothing to review.

```bash
"<python>" "<skill>/scripts/comment-review.py" gather --repo . --out "<run-dir>/binder.json" <paths...>
```

The gather reads the files a reader claims; `gather --languages` lists those languages. It lists
every other source file under `freeform` in the binder, unopened, and prints the first twenty
under `FREEFORM`. A named file that is neither exits nonzero, and a walked one prints under
`PASSED OVER`. When the default scope named it, take it out of the paths, gather again, and report
it as passed over. Report every gap it prints, and the freeform list.

The gather also prints one line on stderr for each detached documentation it read, in the form
`warning: <path>:<line>: detached documentation (owner on line <n>)`, or `(owner: module)` when
the owner is the module. The documentation starts at `<line>` and is
read as a comment, or as the file's matter where it falls inside the front or back matter. Ask
the author about each line with `AskUserQuestion`, showing that comment and its owner, the
anchor it was written for, and offering two answers: move it to the owner's `a` cue, or leave
it where it is. Record each answer in the style sheet. For each `move it`, name the comment and
the owner's `a` cue in the prompt of the `4a` dispatch that holds the page, as a `move` the
author asked for.

When the binder lists any `freeform` files whose language has a stage-1 formatter command (not
`none`), verify before opening stage 4 that each such file is already unchanged by that
formatter, without modifying the working tree: create a temporary detached worktree
`"<run-dir>/freeform-precheck"` from `<pre-edit ref>`, copy the in-scope freeform files (and any
uncommitted formatter config in the working tree) from the repo over it, run the stage-1 formatter command on
those copies, diff each copy against the repo file with `git diff --no-index`, and remove the
worktree with `git worktree remove --force "<run-dir>/freeform-precheck"`. (A non-mutating check
flag on the formatter that reads the working tree directly is equivalent.) If any in-scope
freeform file differs under the formatter, hold the run before stage 4 and report the unformatted
file paths to the author: stage 7a formats drafts and audits `git diff --no-index`, which could
not separate pre-existing formatter rewrites from reviewer edits.

Then build the topology into the jacket: two stages, and a third when a cap applies. Stage `4a`
runs `ownership-context` alone, so that where each paragraph belongs is decided before the
others read it. When `4c` follows `4a` on the same addressed series, `collate` auto-settles
`4a`'s lone-proposer non-`drop` marks (including `move`s, whose landed text the three `4c` roles
read), leaving only whole-paragraph `drop`s, `f`-place matter approvals, and human queries for
stage 5 before `4c` opens. Stage `4c` runs the other three roles against that placement.
`<n>` is the places on the gather's `GATHERED` line divided by 100, rounded up, at least 1, and
at most the number of pages and freeform files together. When the binder holds no
page and no freeform file, stop the run and tell the author the scope holds nothing to review. `--build` deals each role's pages so
its dispatches hold near-equal places. `--ref` is the pre-edit ref, and the paths are the ones
you gathered; the jacket records both as the run's.

```bash
"<python>" "<skill>/scripts/comment-review.py" topology --build --binder "<run-dir>/binder.json" --run "<run-dir>" \
  --repo . --ref <pre-edit ref> \
  --stage 4a=ownership-context/<n> \
  --stage 4c=block-context/<n>,function-context/<n>,module-context/<n> \
  <paths...>
```

When a cap applies and the binder holds a page, add stage 6, the compaction, to the same
command:

```bash
  --stage 6=block-context --cap 6=<cap> --series 6=b,c --admits 6=patch,drop,add,clean,query
```

`--build` verifies what it writes and exits 0 when the topology fits the binder. On exit 1 it
prints one misfit per line; change the `--stage` value and build again. Once a stage has opened,
the jacket's topology is fixed.

The binder holds only the places that hold prose. To look up any place, ask `addresses`,
which reads the file; each series is counted separately, and `--line '<module>'` or `'<eof>'`
names the places no line does, at the head and the foot of the file:

```bash
"<python>" "<skill>/scripts/comment-review.py" addresses find --repo "<stage-root>" --file "<path>" --line <n>|'<module>'|'<eof>' --series a|b|c|f
"<python>" "<skill>/scripts/comment-review.py" addresses resolve <address> --repo "<stage-root>"
```

### Stage 3 -- find references

```bash
"<python>" "<skill>/scripts/comment-review.py" referrers --repo . <paths under review...>
```

It prints every tracked file that names a file under review, drops tokens matching more than
one-tenth of tracked files, and lists any omitted tokens with file counts under `DROPPED`. When
the remaining candidate list is short enough to pass whole, hand it over as `REFERENCE ONLY`.
When the remaining list is too large to hand over whole without flooding every reviewer packet,
prioritize:

1. mirror or design documentation and test documents naming the files under review;
2. the repo's decision record and documents holding dated facts; and
3. direct importers or callers of the changed symbols.

Whenever `REFERENCE ONLY` narrows `referrers`' output by hand-selection, or when `referrers`
reports `DROPPED` tokens, record the selection rule and counts (`N returned by referrers, M
selected for REFERENCE ONLY`, plus any `DROPPED` tokens and file counts) directly inside the
`REFERENCE ONLY` section of every stage-4 packet so each reviewer's inputs remain reproducible.

### Stage 4 -- mark

Stage 4 runs twice: `4a`, then stages 4 and 5 again for `4c`. `<stage>` is the one running. Open
it: this builds the stage's tree, gathers it into `<run-dir>/binder<stage>.json`, and seeds one
edit copy and one received binder per dispatch:

```bash
"<python>" "<skill>/scripts/comment-review.py" stage open --jacket "<run-dir>/jacket.json" --stage <stage> --repo .
```

It refuses a stage whose stage before has not closed. It prints the stage's root, which is
`<stage-root>`, then each edit copy, named `<stage>_<role>_<n>.json`, and its received binder,
saved as `copies/binders/<stage>_<role>_<n>.json`, with the count of freeform files dealt to it.
Dispatch one agent per edit copy of the stage, in batches no larger than the number of agents the
session can run at once:

| desk | agent | its question |
|---|---|---|
| notes editor | `comment-review:comment-review-ownership-context` | does this comment belong to the anchor it sits on? |
| fact-check editor | `comment-review:comment-review-block-context` | is every claim in this paragraph true of the code it sits with? |
| line editor | `comment-review:comment-review-function-context` | does the commentary match what the function is for? |
| developmental editor | `comment-review:comment-review-module-context` | do the comments say this is one module? |

All four roles run on every review, `ownership-context` at `4a` and the other three at `4c`.
Each agent's prompt is its packet, every section filled --
`UNAVAILABLE` is a complete answer. The agent reads each file the packet names from its path:

   - `PYTHON` -- absolute path of `<python>`, the Python 3.11 or newer executable resolved at stage 1
   - `BRIEF` -- absolute path of [`references/reviewer-brief.md`](references/reviewer-brief.md)
   - `VOCABULARY` -- absolute path of `<skill>/scripts/comment_review/references/vocabulary.toml`;
     the role reads the `[definitions]` entries whose keys are listed under it in `[roles]`, plus
     the `all` list
   - `SKILL DIR` -- absolute path of `<skill>`
   - `ORIGINAL ROOT` -- absolute path of the repository root holding the untouched manuscript
   - `PROOF ROOT` -- `<stage-root>`, absolute (the repository root at `4a`, and `<run-dir>/root<stage>` at `4c`, holding the manuscript with earlier stages' decided changes set plus `.diff`/`.diff3` comparison views)
   - `BINDER` -- absolute path of this agent's received binder
   - `EDIT COPY` -- absolute path of this agent's own copy
   - `FILES UNDER REVIEW` and `REFERENCE ONLY` (including the selection rule and counts when narrowed or when `referrers` reported `DROPPED` tokens)
   - `STYLE SHEET`, templates included
   - `LANGUAGE SERVERS` -- which languages answered at stage 1
   - `CODEGRAPH` -- whether a CodeGraph tool and `.codegraph/` index are both available, or `UNAVAILABLE`
   - `FREEFORM DIR` -- absolute path of `<run-dir>/freeform/<stage>_<role>_<n>`, this agent's own
     directory
   - `FREEFORM SHEET` -- absolute path of [`references/freeform.md`](references/freeform.md), when
     the received binder lists a freeform file

An agent whose received binder lists no page takes a shorter packet: `FREEFORM SHEET` in place of
`BRIEF`, then `PYTHON`, `VOCABULARY`, `SKILL DIR`, `ORIGINAL ROOT`, `PROOF ROOT`, `BINDER`,
`EDIT COPY`, `FILES UNDER REVIEW`, `REFERENCE ONLY` (with any selection rule and counts),
`STYLE SHEET` and `FREEFORM DIR`. Its edit copy holds no place and
returns as seeded; `collate` still reads it.

Each agent fills its copy in place and runs `check` on it. An agent dealt a freeform file also
returns the paths of its `findings.json` and its copies. An agent that never returns is
relaunched as a new instance with the same packet. When an agent returns, run the same
check yourself:

```bash
"<python>" "<skill>/scripts/comment-review.py" check --edit-copy "<run-dir>/copies/<file>" --binder "<run-dir>/copies/binders/<file>" --repo "<stage-root>"
```

Exit 0 means the copy is ready to fold. Exit 5 means only human questions are pending,
which stage 5 asks. Exit 2 is an input that will not read, and no mark can correct it; act on it
as on `collate`'s exit 2, below. On exit 1, send the copy back to its own agent with the lines
`check` printed; the agent corrects its own marks. When a copy still fails on its second
return, stop the stage and report the role and the lines `check` printed.

For each freeform file, confirm the agent's `findings.json` holds that path with its `swept`
list. Send a missing path back to its agent. When it is still missing on the second return, report
that role as unanswered on that file.

Roles in one stage work blind to each other. Stage `4c` starts from what `4a` left: once stage 5
has closed `4a`, `stage open --stage 4c` builds `<run-dir>/root4c` from the manuscript with
`4a`'s decided changes and the files in `<run-dir>/freeform/draft/` set over it.

On every exit from the run -- normal completion after stage 7b, an early stop (nothing to
review, unformatted freeform file, repeated `check` failure, or unverified refusal), or the
author declining all changes at stage 7a or 7b -- remove every temporary worktree the run created
(`"<run-dir>/freeform-precheck"`, `"<run-dir>/root<stage>"`, `"<run-dir>/freeform-build"`,
`"<run-dir>/build"`) with `git worktree remove --force "<worktree>"`.

### Stage 5 -- collate, and rule as copy chief

The jacket names the open stage's binder, its root and every copy it dispatched:

```bash
"<python>" "<skill>/scripts/comment-review.py" collate --jacket "<run-dir>/jacket.json" --stage <stage> \
  --proof-out "<run-dir>/<stage>_proof0.json" --batch-out "<run-dir>/<stage>_batch1.json" \
  --chief-out "<run-dir>/<stage>_chief.json"
```

Act on the exit code first:

| exit | meaning | what you do |
|---|---|---|
| `0` | every place decided | read every changed place whole and sweep every changed place against the style sheet, and rule on any freeform findings, both below; when no place takes a `recast`, `<stage>_chief.json` from `--chief-out` is ready for `stage close` (or run `disposition --proof "<closed-proof>" --out "<run-dir>/<stage>_chief.json"`). Then close the stage, below |
| `1` | the round rolled back; each refusal line names `<role> <place>: <reason>`, and any `asks the human` lines are questions still pending | send each refusal line to its role, which withdraws the mark the line names with `mark --edit-copy "<copy>" --withdraw --address <place> --instruction <instruction>` and marks again; re-check and re-run, and ask the questions when the re-run exits `5` |
| `2` | a file could not be read, or a page will not admit: its saved reading no longer matches the installed reader, or its sha or reading disagrees with another input's | where a line ends `regather`, run `stage reopen` with the `--jacket`, `--stage` and `--repo` the stage opened with, which gathers the stage again and seeds fresh copies, and relaunch each of its dispatches with its packet; otherwise correct the invocation. No role is sent a line |
| `3`, `4` | places or moves carried forward -- `composed`, `contested` or `open` -- to the roles each line names, or to `copy-chief` | run the turns and rule on them, below |
| `5` | human questions are owed, and nothing was refused | ask them, below, then re-run with `--human` |
| `6` | a dispatch never returned its copy; each line reads `not returned <copy>: <role>`, and nothing was folded | relaunch that dispatch as a new instance with its packet, then re-run |

Keep the path of the latest committed proof. A closed proof
can come from `collate`, `turn` or `disposition`; use that file wherever
`<closed-proof>` appears below. A refused round supplies no new proof.

A place is decided when every role that read it proposed the same text or answered `clean`, and
a change to it was read by a party besides its proposer: another role, or you. A role whose only
marks there are `outside-my-role` or `unable-to-determine` queries does not count as that party.
`collate` prints each decided place as `decided <place>: original` or `decided <place>: <roles>`.
A change only its proposer read (except a lone-proposer mark other than a whole-paragraph `drop`
at `4a` when `4c` follows on the same addressed series, which `collate` auto-settles) is put to
you: it prints as `composed <place>: copy-chief (composition)`, or for a move `open <origin> ->
<destination>: copy-chief (placement)`, and takes no turn. The lines under `for the chief` name a `correct`
whose change removes words its claim never quoted; weigh that when you rule, and show it to
the author at 7a.

**Human questions.** Each line `asks the human <at>: <role> -- <question>; ask it, ...` is one
question, and `<question>` is the text before `; ask it,`, which the answer repeats exactly.
Ask it with `AskUserQuestion`, showing the paragraph at `<at>` (both ends for a move) and the
query's `attempted` text from the role's copy. A query whose `settles` reads `code concern` is
a code concern: offer the author three answers -- `add a TODO` (first, as the default),
`not a concern` and `leave it` -- and record the one chosen; the role knows what each asks of
it.

When two or more roles raise the same code concern at one place `<at>` (or on the same freeform
comment), collapse them into one `AskUserQuestion` showing the paragraph at `<at>` and each
role's raised concern together, rather than asking once per role. For a place on a page, inspect
pending questions and record every answer in `<run-dir>/human.toml` solely through the `human`
command (omitting `--role` when multiple roles raised a `code concern` at `<at>` collapses their
questions into one entry under the first matching asking role, which `collate` and `turn` match
by `at` across every asking role at that place); for a freeform comment, no `human.toml` entry
is written (it settles directly in step 3 of **Freeform findings.** below):

```bash
"<python>" "<skill>/scripts/comment-review.py" human --jacket "<run-dir>/jacket.json" --stage <stage> \
  --human "<run-dir>/human.toml" --show
"<python>" "<skill>/scripts/comment-review.py" human --jacket "<run-dir>/jacket.json" --stage <stage> \
  --human "<run-dir>/human.toml" --at <place or move> --answer '<the human answer>' [--role <role>]
```

For questions raised in a turn, pass `--from-proof "<last proof>" --sent "<run-dir>/<stage>_batch<t>.json" --from-answers <role>="<file>"`
(the combined stage batch file; `--from-answers` is repeatable across sharded role answer files)
with `--human "<run-dir>/human.toml" --at <place or move> --answer '<the human answer>'` in place
of `--jacket` and `--stage`. For an `f`-place chief `recast`, pass
`--at <f-place> --recast-prose '@<file>' --reason '<why>' --human "<run-dir>/human.toml" --answer '<the human answer>'`.

A question reading `approve this <instruction> ... [<12-hex>] to the file's matter: <reason>`
asks for approval of a real mark (or turn rewrite) that changes an `f` place, moves text out of
one, or moves text into one -- it is not a `query`. Ask each on its own, showing the text at
`<at>` (both ends for a move) and the proposed `change`, and record the answer with `human`
(passing `--question` if needed to pick among multiple questions at `<at>`):

- **Approved** (an affirmative `answer` such as `"yes"` or `"approved"`): the copy already holds
  a real mark (or the turn answers file already holds the rewriting answer), so do not send it
  back to the role and do not run `mark --withdraw`. Re-run `collate` or `turn` with
  `--human "<run-dir>/human.toml"` to accept it directly.
- **Declined** (any non-affirmative `answer`): re-running `collate` or `turn` with `--human`
  exits `1` refusing that change:
  - for a copy (`collate --human`), send the copy back to its role to run
    `mark --edit-copy "<copy>" --repo "<stage-root>" --withdraw --address <place> --instruction <instruction>`,
    re-mark without changing the file's matter, re-run `check`, and re-run `collate` with
    `--human "<run-dir>/human.toml"`;
  - for a turn (`turn --human`), send the turn batch back to its role to replace its rewriting
    answer in `ANSWERS OUT` without changing the file's matter, re-run `check --answers`, and
    re-run `turn` with `--human "<run-dir>/human.toml"`.

For a `human-review-necessary` `query` on a page, `collate --human "<run-dir>/human.toml"` and
`turn --human "<run-dir>/human.toml"` still exit `5` while any edit copy or turn answer retains
that `query` (printing `answered by the human <at>: <role> -- <answer>; <role> replaces this
query with its mark or answer`). For a copy (`collate --human`), send each asking role its
`[[answer]]` section (or the collapsed `[[answer]]` at `<at>`) with its copy so it withdraws
its `query`, files the settled mark, and re-runs `check`; for a turn (`turn --human`), send
each asking role its `[[answer]]` section (or the collapsed `[[answer]]` at `<at>`) with its
turn batch so it replaces its `query` answer in `ANSWERS OUT` and re-runs `check --answers` --
then re-run `collate` or `turn` with the same inputs plus `--human "<run-dir>/human.toml"`. When multiple roles settle a collapsed code
concern at `<at>`, compose the resulting prose and any `TODO:` comment into one text as copy
chief under **Ruling.** below. For a freeform comment, no edit copy holds a `query` mark, so
compose the resulting prose and any `TODO:` comment directly into the freeform draft under
**Freeform findings.** below without resuming any role.

**Turns.** When `collate` writes a batch, run one turn even when you are told no number, so
every role owed a say reads the text composed from the marks before you rule. A place or move
put to `copy-chief` is in no batch; you rule on it below.
Run more turns only when you are told a number above one. `collate` and `turn` emit
`<run-dir>/<stage>_batch<t>.json` and, for any role that ran across multiple dispatches,
per-dispatch shard batches `<run-dir>/<stage>_batch<t>_<role>_<n>.json` scoped to each dispatch's
pages. Dispatch one agent per shard batch (or one per role when unsharded), with a full packet:
`BRIEF` (absolute path of [`references/reviewer-brief.md`](references/reviewer-brief.md)),
`VOCABULARY` (`<skill>/scripts/comment_review/references/vocabulary.toml`, reading its role's
`[roles]` keys plus `all`), `PYTHON` (`<python>`), `SKILL DIR` (`<skill>`), `ORIGINAL ROOT`
(absolute repo root holding the untouched manuscript), `PROOF ROOT` (`<stage-root>`),
`STYLE SHEET`, `FREEFORM DIR`, `BATCH` (that agent's shard batch, or the stage batch
`<run-dir>/<stage>_batch<t>.json` when unsharded), and `ANSWERS OUT` (that agent's answer path,
filled via `diff_mark`). Check each returned file with
`check --answers "<file>" --sent "<shard-or-stage-batch>" --role <role> --repo "<stage-root>"`; and
fold them with
`turn --proof "<last proof>" --answers <role>="<file>" ... --proof-out "<run-dir>/<stage>_proof<t>.json" --batch-out "<run-dir>/<stage>_batch<t+1>.json" --chief-out "<run-dir>/<stage>_chief.json"`.
Repeated `--answers <role>="<file>"` across a sharded role's dispatches joins those shard answer
files (refusing overlapping slot keys), rather than replacing the first. `turn` exits with the
codes in the table above: on `1` each role corrects its answers file, and on `5` you run the same
`turn` again with `--human`. The turns end when a turn writes no batch or the count is reached.

**Ruling.** Rule on every place still carried forward, reading the code beside or below each paragraph
first. Read each composed paragraph whole, and confirm every pronoun, contrast word and pointer in
it still has what it refers to. Rule in this order, because each step builds on the one before:

1. `query` -- resolve what it asks.
2. `move` and `drop` -- decide where the prose lives. A move prints as
   `<placement> <origin> -> <destination>`, and its two ends are *to come*: they wait on the
   placement and take no ruling. Read both ends against their code first: taking a move in says
   the origin reads right without the snippet and the destination reads right with it. Rule the
   placement with a ruling that carries `to`: `taken_in` with `side` the mover, which moves the
   paragraph, or `original`, which withdraws the move from both ends and keeps the paragraph
   where it is. Taking in a move only its mover read also decides each end that reads exactly as
   the move sets it; an end where the mover changed more comes back for its own ruling.
3. `correct` -- fix what is false, against the code at the place the prose now sits.
4. `patch` -- improve the wording of text now known to be true.
5. `add` -- insert new text at its anchor.

Each ruling is one of two answers:

| answer | use it when | it carries |
|---|---|---|
| `taken_in` | one side is right | `side`: the role whose text stands, or `original` to keep the paragraph as it was; at an end of an agreed move, `original` is refused, below |
| `recast` | you write the paragraph yourself | `prose`: your paragraph, as raw text; empty `prose` drops the paragraph whole |

A `correct` outranks any number of `clean`s. Verify every clause you keep: each path it cites is tracked,
each name exists, and each count re-derives.

**Whole-paragraph read.** Before closing the stage -- including when `collate` exited `0`, where a
`drop` or agreed edit beside `clean` marks settles `decided` with no turn -- read every place
whose text changed (`text != base`, whether settled as `decided` or ruled by you, especially
paragraphs shortened by a `drop` or composed across marks) whole against the surrounding
paragraph and code. Confirm every remaining sentence is still grammatical, every pronoun,
contrast word, and pointer still has its referent, and no spacing or punctuation slip remains.
Where a `decided` place fails that check, write a `recast` ruling for it via `disposition` so
an explicit ruling repairs it before stage 7a.

**The style sheet.** Sweep every place whose text changed (`text != base`) -- decided role
marks, turn outcomes, and your own rulings alike, not only your `recast`s -- against the style
sheet: its dialect, review-round and history labels, the width stage 1 recorded, and its
templates. Where any changed place breaks one, `recast` it into line with the style sheet, keeping every
claim it makes, and name the style-sheet entry in the `reason`. A decided place takes only a
`recast`. Apply these rulings via `disposition` with your other rulings even when `collate`
exited `0`.

When a fold exits `0` with `--chief-out "<run-dir>/<stage>_chief.json"` and neither the
whole-paragraph read nor the style-sheet sweep needs a `recast`, `<stage>_chief.json` is already
written (or emit it from a closed proof via
`disposition --proof "<closed-proof>" --out "<run-dir>/<stage>_chief.json"`). Otherwise apply
each copy-chief ruling incrementally through `disposition`, writing multi-line `--prose` or
`--reason` values to a scratch `.txt` file under `<run-dir>` and passing `'@<path>'`:

```bash
"<python>" "<skill>/scripts/comment-review.py" disposition --proof "<last proof>" \
  --proof-out "<run-dir>/<stage>_ruling<k>.json" --out "<run-dir>/<stage>_chief.json" \
  --address <address> [--to <destination>] --ruling taken_in|recast \
  [--side <role>|original] [--prose '@<file>'] --reason '<why>' [--cite <path>:<line>]
```

A `recast` on a decided place that failed the whole-paragraph read or style-sheet check also runs
through `disposition`, citing code with `--cite` when changing claims. A `recast` of an `f` place
asks the author first: `disposition` exits `5` and prints the question. Ask it with
`AskUserQuestion`, showing the paragraph and your prose, record the answer with
`human --at <f-place> --recast-prose '@<file>' --reason '<why>' --human "<run-dir>/human.toml" --answer '<the human answer>'`
(with `--reason` and `--recast-prose` matching the `disposition` invocation verbatim),
and run `disposition` again with `--human "<run-dir>/human.toml"`. Where the author refuses,
change the ruling.

It names any move or carried-forward place still unruled. While places or move ends remain carried
forward, `disposition` writes `--proof-out`, withholds `--out`, and exits `3` or `4`: rule those
from the code at each end and feed the new `--proof-out` into the next `disposition` call (with a
fresh `--proof-out` filename each round), since that proof already carries the earlier rulings.
Once it exits `0`, it writes `<run-dir>/<stage>_chief.json` for `stage close`.

At an end of an agreed move, a ruling that puts back the end's text from before the move --
`taken_in original`, or a `recast` to that text -- is refused, naming the move: an agreed move
stands whole, so rule the move's text there or a further change to it.

**Freeform findings.** Read each role's `findings.json` from its path, and diff each of its copies
against the file it copied:

```bash
git diff --no-index -U0 "<base>" "<FREEFORM DIR>/<path>"
```

`<base>` is the file at `<stage-root>/<path>`. The command exits
1 when the files differ. Then, working from `references/freeform.md`:

1. Match each hunk to a finding, and each finding but a `query` to a hunk. A hunk belongs to the
   finding whose comment its old-side lines fall within. An insertion, `-N,0`, belongs to the `add`
   whose `at` is line N or N+1. Send anything unmatched back to its role.
2. Open every `source` and confirm it says what the finding claims. Send a finding whose source
   fails back to its role.
3. Ask each `human-review-necessary` query as a human question, above. Settle it from the answer,
   writing the edit a role would have made. A query of either other shape defers, as on a page.
4. Copy the base of each file with a change that stands to `<run-dir>/freeform/draft/<path>`, unless
   a stage before already drafted it.
5. Take the changes to one comment together, `correct` before `patch`, and rule as above: one side's
   text, the original, or your own. Write the result into the draft. Two roles changing one comment
   end as one edit.
6. Read each edit against the code around it, and hold it to the cap.
7. Read each freeform file for a comment over the cap that no finding reached, and shorten it in
   the draft as a `patch`.

Anything sent back that still fails on its second return is left out, and its role is reported as
unanswered on that finding.

Write the result to `<run-dir>/freeform/decided_<stage>.json`, a list of the findings' own shape with
`roles` added to each, naming every role whose change stands in it, and `at` the line in the
draft, holding only the changes that stand. A run with no pages prints `0 places` at `collate` and
carries on.

**Closing the stage.** Record the stage's closed copy-chief edit copy in the jacket and build its
set proof:

```bash
"<python>" "<skill>/scripts/comment-review.py" stage close --jacket "<run-dir>/jacket.json" \
  --stage <stage> --chief "<run-dir>/<stage>_chief.json" --repo .
```

It refuses a copy-chief edit copy that has not closed, that is another stage's, or that did not
fold every copy the stage dispatched. It records `<stage>_chief.json` in the jacket and builds
`<run-dir>/proof_<stage>/` holding the stage's set proof pages, `imprimatur.json`, and cumulative
`.diff`/`.diff3` views against the manuscript in `<repo>`. Then go on to `4c`, or after `4c` to
stage 6 when the topology holds it, or to 7a.

### Stage 6 -- compact, when a cap applies

Stage 6 runs as a third stage over every page in scope, when stage 2 gave the topology its row.
Open it once `4c` has closed:

```bash
"<python>" "<skill>/scripts/comment-review.py" stage open --jacket "<run-dir>/jacket.json" --stage 6 --repo .
```

Each received binder and edit copy holds only the comment paragraphs over the cap. When
`stage open` prints `0 places` across every seeded edit copy (because no `b` or `c` paragraph
exceeds the cap after `4c` closed), do not dispatch `comment-review:comment-review-compact`:
run `collate --jacket "<run-dir>/jacket.json" --stage 6 --proof-out "<run-dir>/6_proof0.json" --chief-out "<run-dir>/6_chief.json"`
directly on the empty seeded copy or copies and close the stage with
`stage close --jacket "<run-dir>/jacket.json" --stage 6 --chief "<run-dir>/6_chief.json" --repo .`.

Otherwise dispatch `comment-review:comment-review-compact` with `VOCABULARY`
(`<skill>/scripts/comment_review/references/vocabulary.toml`, reading `[roles].compact` plus
`all`), `PYTHON` (`<python>`), its edit copy and received binder,
[`references/compact.md`](references/compact.md) pasted whole, the style sheet, the cap, the
helper script's path (`<skill>/scripts/comment-review.py`) and `<skill>`, `ORIGINAL ROOT`
(absolute repo root, the manuscript), `PROOF ROOT` (`"<run-dir>/root6"`, the set proof pages
root), and `<scratch-dir>` (a scratch directory outside the repo root, such as
`"<run-dir>/compact"`). Check the copy against its received binder with `--repo "<run-dir>/root6"`, fold with
`collate --jacket "<run-dir>/jacket.json" --stage 6 --proof-out "<run-dir>/6_proof0.json" --chief-out "<run-dir>/6_chief.json"`,
rule as in stage 5 via `disposition --out "<run-dir>/6_chief.json"`, and close with
`stage close --jacket "<run-dir>/jacket.json" --stage 6 --chief "<run-dir>/6_chief.json" --repo .`:
no other role reads the condenser's changes, so each one is put to you.

### Stage 7a -- set and present

```bash
"<python>" "<skill>/scripts/comment-review.py" proof --jacket "<run-dir>/jacket.json" --repo . --out "<run-dir>/proof"
```

It refuses until every stage has closed. It sets every stage's closed copy-chief edit copy over
the manuscript, in stage order, and writes one draft per page any stage changed, carrying every
stage's changes.

Use a fresh `--out` directory each time. `proof` prints one `<path> -> <draft>` line per page
it set. It reads each drafted page back and proves its code byte-identical to the manuscript.
When it refuses, it prints what refused and where; read that, fix the input, and set again.

**Code concerns.** Where the repo keeps code concerns outside its comments, list each one the
author answered `add a TODO`, with its place and the role's question, so the author can file
it.

**Freeform files.** Check the drafts stage 5 wrote, in this order:

1. Run `git worktree add --detach "<run-dir>/freeform-build" <pre-edit ref>`, overlay every
   file under `"<run-dir>/manuscript/"` onto `"<run-dir>/freeform-build"`, and delete any path
   listed in `"<run-dir>/manuscript-deleted.json"` when present, so untracked and uncommitted
   manuscript files are in place. Then run the stage 1 check command in
   `"<run-dir>/freeform-build"` and keep its result as the baseline.
2. Copy each draft over its `<path>` in `"<run-dir>/freeform-build"`, run the formatter on those
   paths, and run the check command again.
3. Copy the formatted files back over the drafts.

The check passes when the second run passes everything the baseline passed. When it fails
something the baseline passed, hold the run at this stage: edit the draft until it passes, and run
steps 2 and 3 again. When the failure comes from code no finding touched, bring the author the output
and the files it names. A language with no formatter or no check command, one whose command cannot run in the
worktree, or one whose baseline passes nothing is reported as not verified. On every exit from
this check -- pass, report, or early stop -- remove the worktree with
`git worktree remove --force "<run-dir>/freeform-build"`.

Then audit each draft:

```bash
git diff --no-index -U0 "<path>" "<run-dir>/freeform/draft/<path>"
```

Every changed line belongs to a decided finding, and every decided finding has its change. Any
other change holds the run at this stage: edit the draft until the change is gone, and audit it
again. Nothing is presented until the audit passes. The command exits 1 when the files differ.

**Sentences in no file.** List each sentence the write removes that is neither still in its own
file nor in the file an agreed `move` sent it to. Name the jacket and the `proof` output, and
add `<run-dir>/freeform/draft` when stage 5 wrote freeform drafts:

```bash
"<python>" "<skill>/scripts/comment-review.py" lost --repo . --jacket "<run-dir>/jacket.json" \
  "<run-dir>/proof" ["<run-dir>/freeform/draft"]
```

Present the list with the proposal, so the author can give a sentence a home before accepting.

**Pre-presentation Proofreader read.** After `proof --jacket` sets `<run-dir>/proof` (including
every copy-chief `recast`), the freeform check and audit finish on `<run-dir>/freeform/draft`,
and `lost` runs, dispatch `comment-review:comment-review-review` (read-only; see **Stage 8 --
review** below) over `PROOF DIR` (`"<run-dir>/proof"`), any `FREEFORM DRAFTS`
(`"<run-dir>/freeform/draft/<path>"`), and `ORIGINAL ROOT` (`.`). If it flags a defect introduced
by a stage 5 freeform draft, repair the draft, re-run its check and audit, and re-run
`comment-review:comment-review-review` on the repaired draft before presenting. Present every
Proofreader finding alongside the proposal below so no copy-chief `recast` or freeform draft
reaches the author or disk without an independent fresh reader. This read covers **blanket
approval** of `<run-dir>/proof` and `<run-dir>/freeform/draft`; selective approval (`--only`) or
any edit to a freeform draft after the last Proofreader read invalidates it on the affected files
and triggers a re-read at stage 7b before anything is written.

Present directly to the author:

- one command per changed page and per drafted freeform file to compare it directly against the
  untouched manuscript: `git diff --no-index "<path>" "<run-dir>/proof/<path>"` (and
  `git diff --no-index "<path>" "<run-dir>/freeform/draft/<path>"` for freeform drafts)
- the Proofreader's findings on `<run-dir>/proof` and `<run-dir>/freeform/draft`, with pre-existing
  defects listed separately
- `lost`'s removed-sentences list and any external code concerns (`add a TODO`)
- the count of places raised and places marked `clean`, and `N swept, M raised` per freeform file
- which places you ruled as copy chief, and how
- the longest paragraph that will remain
- the scope source, the roles that ran, the language servers that answered, and CodeGraph availability
- for freeform files: the check baseline and result, the formatter, the hunks audited, and each
  language not verified
- the updated style sheet, holding every decision this run made

When the author asks why any change was made, answer from the stage's `<stage>_chief.json` /
master proof or `decided_<stage>.json`. The author may edit a freeform draft line by line. Close
by asking the author to accept all of it (covered by the pre-presentation Proofreader read),
accept the places they name as `<stage>:<address>` and the freeform files they name by path
(selective approval, which triggers stage 7b's Proofreader re-read on changed pages and edited
drafts), or accept none.

### Stage 7b -- write

Load [`references/write.md`](references/write.md) and follow it. On selective approval (`--only`)
or any edit to a freeform draft after the last Proofreader read, it re-runs the Proofreader on
changed pages in `<run-dir>/accepted` (when created) and edited drafts before writing anything
into the working tree; then it runs `prove_unchanged`, validates locally, and writes the accepted
drafts and style sheet into the working tree.

### Stage 8 -- review

The proofreader runs read-only **before** anything is written into the working tree: at stage 7a
over `<run-dir>/proof` and `<run-dir>/freeform/draft` before author presentation (and again on
any freeform draft repaired during stage 7a), and again at stage 7b over changed pages in
`<run-dir>/accepted` (when selective `--only` approval created it) and any freeform draft edited
after the last Proofreader read.

Dispatch `comment-review:comment-review-review` with `VOCABULARY`
(`<skill>/scripts/comment_review/references/vocabulary.toml`, reading `[roles].review` plus
`all`), `PYTHON` (`<python>`), `ORIGINAL ROOT` (absolute repo root holding the untouched
manuscript), `PROOF DIR` (`"<run-dir>/proof"`, or `"<run-dir>/accepted"` when selective `--only`
approval created it; omit when re-reading only edited freeform drafts), any changed
`FREEFORM DRAFTS` (`"<run-dir>/freeform/draft/<path>"`), the style sheet, the absolute path of
`<skill>`, and [`references/review.md`](references/review.md) pasted into its prompt whole.

At stage 7a, bring its findings to the author alongside the proposal (with pre-existing defects
listed separately). At stage 7b, bring any selective-approval re-read finding to the author for
acceptance before writing into the working tree. Once stage 7b writes the accepted,
Proofreader-read, `prove_unchanged`-proven, locally validated drafts and style sheet into the
working tree (and removes temporary worktrees), the author already holds the separate list of
pre-existing defects and chooses for each page and freeform file: done, a new comment-review
round with those findings as its input, or an immediate follow-up. Start the round or make the
follow-up only on the author's answer.

## What to expect from the other agents

**The four reviewers** each return their edit copy filled in place, one mark per paragraph
they read, `check` exiting 0 or 5, and for a freeform file the paths of their findings and
copies. Each mark carries one of the seven instructions; see the generated instruction table under
*The seven instructions* in [`references/reviewer-brief.md`](references/reviewer-brief.md) (and
`[definitions]` in `vocabulary.toml`) for the keys and payload each instruction carries.

A `query` shaped `human-review-necessary` is a question for the author, which you ask at
stage 5. Two marks on the same sentence in different files are one finding; rule them
together.

**The condenser** returns its edit copy, checked, each over-cap paragraph patched shorter,
marked `clean` with what holds it at length, or holding a question for the author.

**The proofreader** is read-only and reads the set pages and freeform drafts before anything is
written into the working tree, returning each page and freeform draft as done or with the
sections to bring to the author, and naming separately every defect that predates this run.
