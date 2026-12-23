# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development and review

Follow the global workflow for design assessment, scope, planning, review,
and verified completion.

## What this repo is

A Claude Code plugin (`comment-review`) plus the machinery used to develop and measure it.
The plugin is an editorial board for the comments and docstrings a change touched: four
read-only reviewer agents walk one page, a task agent (the `/comment-review` skill)
synthesizes instructions, the human approves the exact replacement text, and WRITE puts it on disk and
proves the executable code byte-identical.

And the subject is the design as much as the wording. A comment says what code is FOR,
so checking it against what the code DOES is a check on the structure. Where the two disagree
and the code is right, the comment is corrected; where the CODE is what is wrong, the role
raises a code concern and does not bend the prose to fit.

A role cannot propose the code change, and that costs something MEASURED. Roy,
2026-08-23: *"we can't tell the agents to review all of this and not give them an out for
properly resolving the issues. Several times they were overly restricted by what they could do
and that caused tension in the recommendations."* The harness records the shape:
`module-context` found a module announcing one subject while holding four, had no instruction for
*split this module*, and widened the docstring to announce TWO -- the defect its own trigger is
named for.

Two lanes, and they are sequenced because of the measurement, not the filing. Roy,
2026-08-23: *"it has to be landed in the code, tested that the effectiveness didn't change, and
then change the agents to tell them they can use it. Verify that it improved the
recommendations."*

Shipping both at once destroys the attribution. A movement in the output could be the
SHAPE or the INSTRUCTION, and nothing separates them after the fact -- so the question the
second half exists to answer cannot be asked. Both comparisons need a grader.

-> [docs/decision-log.md](docs/decision-log.md), *Metaphor and its limits*.

### Why it exists: A green gate is not evidence of a good result

A gate says the code still parses, still runs, still says what it said. None can say
whether the prose beside it is true, or whether a reader would learn the reason a thing is the
way it is. That gap is the whole remit of the four editorial roles, and it is why this is a
reviewer rather than a linter.

[`docs/gates.md`](docs/gates.md) holds the measured cases, the three ways a green run means
nothing, and what to ask before trusting a new check.

The repo root is not the plugin. Only `plugins/comment-review/` ships to a user's
`.claude/`; everything else (`docs/`, `evidence/`, `evals/`, `corpora/`, `scripts/`) is
development and measurement tooling that stays behind.

See [Repo layout](#repo-layout) for the editable source trees and
generated plugin output.

## Commands

Run project Python commands, pytest, Ruff, and ty through `uv run`. Use
installed `job-board` for board operations and `claude plugin validate` for
plugin validation. The project pins Python 3.11 in `.python-version` and
`[project] requires-python`; shipped code must run on that version.

-> [docs/history.md](docs/history.md), 2026-08-17.

```bash
# The gather -- stages 2-3 of the skill -- over one or more files
uv run python src/comment-review.py gather --repo . <paths...>
uv run python src/comment-review.py gather --languages

# Stage 3 inbound: which tracked files NAME the files under review
uv run python src/comment-review.py referrers --repo . <paths...>

# Stage 7b gate: prove WRITE changed no executable code
uv run python src/comment-review.py prove_unchanged --drafts <proof-out> --repo . \
  --imprimatur <proof-out>/imprimatur.json <paths...>

# The write chain: a docket -> a REVISE. `--out` must not exist yet; the chain's
# own shutil.copytree requires it fresh. The order lives in flows/revise.py.
uv run python src/comment-review.py proof --from-docket <docket>.json --repo . --out <dir>

# Stage 7a: the removed sentences neither in their own file nor where a move sent them
uv run python src/comment-review.py lost --repo . --jacket <run-dir>/jacket.json <proof-out> [<freeform-drafts>]

# What one stage's revise changed, against the tree it was pulled from
uv run python src/comment-review.py compare --original <root> --revise <root> [paths...]

# The pinned corpora: git worktrees / clones into corpora/<name>/, gitignored
uv run python scripts/fetch_corpora.py [--list] [--only numpy pymc] [--clean sentry]
uv run python evals/generator_split.py <corpus-dir> [paths...]
uv run python scripts/find_llm_repos.py --pages 3 --min-hits 2

# Tests. PYTEST, and only pytest.
uv run pytest -q
uv run pytest -q -k galley

# Gates
uv run ruff check .
uv run ruff format .
uv run ty check
uv run python scripts/check_shipped_syntax.py     # AFTER ruff format; reads src/
uv run python scripts/release.py                  # assemble plugins/ from src/; at release
uv run python scripts/check_vocabulary.py
claude plugin validate plugins/comment-review     # release gate; before tagging

# Inputs, not gates -- each always exits 0 and wants a human to rule on its rows
uv run python scripts/vocabulary_sweep.py         # terms of art the inventory misses
uv run python scripts/dead_sweep.py [--names] [--links]
uv run python scripts/render_page.py <paths...> [--show margin|prose|rows]
```

### The board

Use installed `job-board` for board operations. Follow the global workflow and job-board procedure for board
writes, including Roy's express-approval requirement for hand edits.

In this repo a plan in `docs/plans/` is one release's scope and closes with it. It is not
`docs/superpowers/plans/`, which is written for an engineer with no context: exact files, TDD
steps, a commit per task.

### The suite

A skip that needs symlinks runs only where they exist.

Tests are written in plain pytest and build their inputs from the code --
pages from `page_for` over real source, binders from `bind`, with a literal only
where malformed *is* the input. `tests/gates/` is the exception and is still
`unittest.TestCase`, which is what `unittest discover` finds; it survived the
replacement because it asks a different question, whether a gate still bites.

-> [docs/history.md](docs/history.md), 2026-08-25.

### The gates

Run `ruff` and `ty` through `uv run`. Both are pinned
dev dependencies. A bare `ruff` is whatever the machine has, and `ruff format`
rewrites source. Ruff config lives in `pyproject.toml`, and `corpora/` is
excluded from linting.

**Run `uv run ty check` without path arguments.** The `[tool.ty.src]`
configuration in `pyproject.toml` includes both `src/` and `tests/`.

`src/comment-review.py vocabulary` moved to `prototype/` on 2026-08-25 and does
not run.

## Architecture

Rules for one part of the tree are in `.claude/rules/` and load when a file in that part
is read: `backend.md` for `src/comment_review/` and `tests/`, `agents.md` for `src/plugin/`,
`shipped.md` for `src/` and `plugins/`, and `corpora.md` for `corpora/` and `evals/`.

### Repo layout

| path                              | what                                                                                                                                                                       |
| --------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `src/comment_review/` | Python source; edit it here. `src/comment-review.py` is the launcher and the only file allowed to modify `sys.path`. See [docs/the-turn.md](docs/the-turn.md) for the desk architecture. |
| `src/plugin/`                     | the prose an agent reads, and the only place to edit it -- `agents/*.md`, `SKILL.md`, `references/*.md` and `plugin.json`, in the plugin's own shape |
| `plugins/comment-review/`         | the shipped plugin -- OUTPUT of `scripts/release.py`, all of it, rebuilt at release from `src/plugin/` and `src/comment_review/` |
| `docs/`                           | how this system behaves today, and the rules for changing it: `addressing.md` (how a place is NAMED -- the crux, and what the line-numbered form got wrong), `parsing.md` (where a page's structure could come from), `limitations.md` (read before changing agent files or skill prose), `vocabulary.md` (the settled terms, and every word this system stopped using), `the-turn.md` (the SOURCE for what a TURN is, what a DiffMark answers, and what closes the editorial roles -- the loop lived only in chat until 2026-09-02 and was reconstructed wrong twice), `history.md` (what the system used to DO and stopped doing -- a retired format or mechanism, with the commit that removed it, so an OLD artifact can still be read), `decision-log.md` (WHAT was decided and WHEN -- the dated chain of rulings, retractions and supersessions; the commentary on WHY is `history.md`'s. Cited as `decision-log.md TOPIC: #N`) |
| `docs/plans/`                     | release scopes -- what one version ships, what it does not, and which TODOs it works. NOT `docs/superpowers/plans/`, and the split is deliberate: Roy, 2026-08-19, *"I don't want to conflate the rigorous one for the less rigorous one."* A superpowers plan is written for an engineer with no context -- exact files, TDD steps, a commit per task. A plan is not A TODO: *"Todos can remain open an indefinite amount of time and make progress as we see fit. Plans are scopes of work to be complete in one run."* Anything in a plan that does not get done is filed in `TODO/` before the plan closes |
| `evidence/`                       | the prose defects the system is measured against, and the searches scored on them: per-module probe reports over a real codebase, the triage that ranked them, `ga/ground_truth.py` and the candidate rewrites it scores. Nothing here describes this system's own behavior -- that is `docs/`                                                    |
| `evals/`                          | `generator_split.py` (the authorship split) and `test-cases.jsonl`. The twelve planted hazards and their grader are NOT here -- there is no end-to-end grade, see `.claude/rules/corpora.md` |
| `corpora/`                        | `corpora.toml` MANIFEST of pinned corpora; the trees themselves are fetched, never vendored (gitignored)                                                                   |
| `scripts/`                        | `release.py` (which assembles `plugins/`), `fetch_corpora.py`, `find_llm_repos.py`, `check_shipped_syntax.py` -- none of this ships with the plugin                        |
| `prototype/`                      | REFERENCE, not source. The middle of the chain -- the desk, the verdicts, the record -- moved here 2026-08-25. Nothing imports it, nothing ships it, it does not run. Kept to be read, not to be run; the middle it prototyped was rebuilt 2026-09-18 -- `docs/decision-log.md Process: #183`. See `prototype/README.md` |
| `.claude-plugin/marketplace.json` | lets this checkout be installed as a plugin marketplace in the same session (`claude plugin marketplace add <path>` then `claude plugin install comment-review`)           |

## Working on this repo

A heredoc here includes PowerShell's here-string, `@'...'@`. A multi-step or repeated edit
is a `.py` script written under the job's tmp dir and run with `uv run python`.

- Grade a comment-review run from its diff, never from its own report -- self-reported
  confidence has been measured to not discriminate real from fabricated findings.

-> [docs/decision-log.md](docs/decision-log.md), *Process*.

### Cutting a release, and the version number

Proposing a tag is the moment to check which branch you are on. A tag is a main-only act,
so wanting one means the work has been accumulating somewhere -- and if that somewhere is main,
it went there without the branch question ever being asked.

The procedure is the `cut-a-release` skill,
[`.claude/skills/cut-a-release/SKILL.md`](.claude/skills/cut-a-release/SKILL.md): the version
stated three times, assembling `plugins/`, validating, and publishing, with the reasons for each.

-> [docs/decision-log.md](docs/decision-log.md), *Process*.

## The metaphor is editorial, and it is a rule

This is an editorial board. Four editorial roles read a manuscript and write editorial
marks on it; a proofreader reads the finished proof and says whether the document
deserves more marks. Think about the work that way, and take a new term from publishing -- what
would an editor, a copy desk or a proofreader call this? -- before reaching anywhere else.

Check a candidate term against the register before proposing it, not after. Words taken from
another field have each named something publishing already had a word for.

When a category is doing two jobs, ask what the thing is, find the second job in the answer,
and name that job by what it does; only then look for the trade's word for it. Do this before
inventing a rule to make one category cover both. A term reached the other way names a category
nobody has yet shown to exist.

For every word used in this skill and plugin, refer to its definition and usage in
[docs/vocabulary.md](docs/vocabulary.md), including the types of marks.

One consistent register is a role an agent can occupy rather than a glossary it has to consult.
This is the reason for the rule, not a measurement: nothing in this repo tests it.

-> [docs/history.md](docs/history.md), *Historical excerpts relocated from instructions -- 2026-12-23*.

## Documentation Rules

**When quoting a ruling in this file, quote it in full.** Use the commit
that first recorded it as the source. Locate that commit with
`git log -S`, using text from the ruling as the search string.

- Do not write prose rules, thresholds, or assumptions into docs unless something in the code
  actually consumes them. If nothing reads it, delete it.
- Never attribute assumptions about Q unless they stated them in this session or they are
  recorded in a cited file. Cite the source inline.
- Prefer a glossary entry over repeated inline definitions.
- No all-caps words in prose unless they name a constant or an enum in the program. Existing
  text changes when the file is next edited.
- Do not write subjective statements about properties of the project -- "robust", "elegant",
  "carefully designed", "solid", "maintainable", "intuitive", "works well" -- in comments,
  docstrings, README prose, or commit messages. A false *measurement* can be re-derived and
  corrected; a claim that something is "robust" has no oracle. Nothing can check it, so it
  survives every review and every rewrite regardless of whether it was ever true -- it is the
  one class of prose this repo's four editorial roles cannot catch, because both block-context and
  function-context need something to resolve the claim against. Write what is measured, what is
  enforced, or what was observed, and let the reader judge. If a sentence cannot be falsified
  by reading the code or re-running a command, it does not belong.
- `clean` is reserved, not a synonym for "vaguely good": it is one of the seven instructions named
  in `SKILL.md` and must not be used as a loose adjective for code or
  prose anywhere in this repo. As an instruction it means nothing to report from that role, and
  each role's `clean` asserts something specific -- read what, in that role's own file under
  `src/plugin/agents/`, which states it.

## Exploration Budget

- Cap initial exploration at ~10 tool calls; if you still lack context, report what you
  found and ask rather than continuing to browse.
- Prefer dispatching a Task agent for open-ended codebase exploration so the main context
  stays uncluttered by the subagent's intermediate output.

## Lanes -- "You are the ..."

Use `docs/lanes.md` for path ownership and `docs/conventions.md` for
responsibilities and crossing permissions. Read both before changing
another lane's files. The conventions include the vocabulary and
mechanical-substitution exceptions and explain what to do when a lane
trips a gate.

The full roles, the crossing rules and the path map are in the two files loaded below.

-> [docs/decision-log.md](docs/decision-log.md), *Process*.

## Always resident -- loaded by the `@` lines below

The two `@` lines at the end of this file are what put `conventions.md` and `lanes.md` in
context, in full. An ordinary markdown link does not -- it makes a file findable, not
present. **Keep both lines;** if they are somehow not in context, read the two files before changing
rules or crossing lanes.

@docs/conventions.md
@docs/lanes.md
