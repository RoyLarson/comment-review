# Conventions -- the lanes in full, and the agreements between them

How work divides, what each lane may change, and what it must ask for. The path -> lane map is
authoritative in [`lanes.md`](lanes.md); this file holds the reasoning and the agreements.

**A rule lives in exactly one file.** What is here is not in `CLAUDE.md` and not in a TODO.

---

## Session roles -- in full

Roy runs sessions on this repo in parallel, each opened as *"You are the `backend` -- I need you
to ..."*. **The lane scopes what you may change.** If a task touches a file another lane owns,
**name the lane and ask** rather than editing in passing.

### `agents` -- what an agent is TOLD

The four reviewer files, `SKILL.md`, and the reference each stage reads. It owns the WORDING an
agent acts on: what a role's remit is, what it must refuse, what the task agent does between
stages, and how an instruction is expressed.

**It does not own what the tools DO.** A reviewer that needs a different fact from the census
is a `backend` request; the agent file may not describe an output the census does not produce.

### `backend` -- what the Python actually does

`src/comment_review/**`: the lexer, the page, the addresser, the census, the
compositor, the galley, the record, the desk, the collator. It owns the reading, the addressing, the
setting and the checking -- and `docs/addressing.md` and `docs/parsing.md`, which describe them.

**It does not own the agent's instructions.** Changing what the census EMITS is `backend`;
changing what a reviewer is told to DO with it is `agents`.

**And it owns its own tests.** A case in `tests/` asking whether this Python does what it says
is `backend`'s to write and to keep green -- see [`lanes.md`](lanes.md), *`tests/**` -> the lane
that owns what the test ASKS*. Landing a behaviour change with nothing able to notice it regress
is this lane's defect.

### `testing` -- how well the running system does, and what that is scored against

`evals/`, `evidence/`, `corpora/`. The planted hazards and their pass criteria, the test cases,
**the grader**, the grades it keeps, and the pinned corpora. Its work lives on the harness
branch.

**It does not own `tests/`.** A test is owned by the lane that owns what it makes a claim
about -- the table is in [`lanes.md`](lanes.md).

!! **A test that cannot fail is a defect wherever it lives, not a pass.** See
[`gates.md`](gates.md): *"does the check pass" is not the question; "could the check fail" is.*

It does not own the gates that run in CI -- those are `systems`.

-> [`decision-log.md`](decision-log.md), *Process* #5, which settles that a test is owned by the lane that owns what it makes a claim about.

### `systems` -- whether it installs, and whether the gates bite

`scripts/**` (the dev tools), the manifests, the release, `.gitignore`, `CHANGELOG.md`, and
`docs/gates.md`. It owns `check_shipped_syntax.py`, `check_vocabulary.py`,
`fetch_corpora.py`, `dead_sweep.py` and the floor-interpreter rules.

!! **A lane that trips a gate fixes its own code. It does not edit the gate to let the code
through.** That is the one crossing this repo has no tolerance for, because a gate edited to
pass is indistinguishable afterwards from a gate that always passed.

**And `systems` owns the backlog as a board.** Any lane files a TODO in whatever lane owns
the thing it found; `systems` decides where each one sits, splits one that holds two
problems, and merges two that hold one.

**Adding a task is any lane's**, because whoever found the thing creates it.

**What is not any lane's:** ticking a box and rewriting an Objective belong to the lane that
owns the work, because both assert that the work's state or shape has changed. Moving a file
between owners, splitting one that holds two problems, and merging two that hold one are
arrangement, and arrangement is `systems`'.

-> [`decision-log.md`](decision-log.md), *Process*, for what `systems` arranges and what it does not own.

---

## The vocabulary is shared, and crossing is the point

`references/vocabulary.toml` and `docs/vocabulary.md` belong to **no lane**. A lane that renames
something, splits a module, or notices a term drifting **updates the other side in the same
change**. It does not file a TODO and move on, and it does not wait to be asked.

**This is one of two standing exceptions to "name the lane and ask"** -- the other is below,
and it is the same principle. Everywhere else, asking is cheap and editing in passing is how a
change nobody reviewed reaches a file nobody owns.

-> [`decision-log.md`](decision-log.md), *Vocabulary*, and [`evidence/rename-left-history-in-the-comments/`](../evidence/rename-left-history-in-the-comments/README.md) for the run that measured the cost.

---

## A one-for-one substitution is not a crossing

**A lane may make a mechanical one-for-one swap in another lane's file when its own change
forces it.** What it may not do is change what the instruction **means**.

| | allowed | not allowed |
| --- | --- | --- |
| a command's spelling | `python x/y.py` -> `python -m pkg.y` | adding a flag, changing an argument |
| a renamed symbol | the new name at every site | rewording the sentence around it |
| a moved file | the new path | changing WHEN the stage runs it |

!! **The test is whether a reader's behaviour changes.** If the agent does the same thing for
the same reason and only types something different, it is a substitution. If it would now do
something different, decide differently, or refuse where it did not -- that is the owning
lane's, and the answer is *name the lane and ask*.

**It is the same principle as the vocabulary rule, arriving from the other side.** There, a
lane must update the other side because leaving it stale rots. Here, a lane may update the
other side because leaving it stale BREAKS -- a command that names a path that no longer
exists is not a stylistic lag, it is an instruction that cannot be followed. **In both, the
alternative is filing a TODO and shipping a file that is wrong in the meantime.**

-> [`decision-log.md`](decision-log.md), *Vocabulary*, where the swap was ruled allowed.

---

## How a `P` gets written, and when

A `T` names an owed outcome on a TODO; a `P` names one concrete step of how the
plan accomplishes its `T`s. **Once TODO tasks are selected for a plan, decompose
the work into `P` steps rather than splitting new implementation sub-steps into
`T`s or grouping several `T`s under one umbrella `P`.** Include requested review
passes (such as `simplify` and `code-review`) as `P` steps when the plan mandates
them between units, so a non-trivial plan carries at least as many active `P`
steps as `T` tasks (`P >= T`).

A `docs/plans/*.md` entry names the `T` tasks it works, and its `T` and `P` boxes
together say when the branch is finished.

**Where a design deliberately reaches into territory that will later belong
somewhere else, mark it provisional in the code and in the records.** Necessary
now is not correct forever, and a boundary never written down as temporary
calcifies by silence.

---

## Working agreements

- **Name the lane and ask.** A one-line question costs less than a change the owning lane has to
  discover by reading a diff.
- **A filed finding goes to whatever lane owns the thing found.** The lane that found it files
  it; the lane that owns it works it. **A new file only when nothing holds it** -- see the
  global job-board procedure.
- **A gate is not a lane's to relax.** See `systems`, above.
- **A ruling is recorded by whoever received it** -- `docs/decision-log.md` for what and when,
  `docs/history.md` for why. Neither is owned.
- **`Owner:` is who ticks the boxes; `Requires-Roy:` is whether a DECISION is owed.** They answer
  different questions and a file may carry both.

**What this exists to stop is a lane fixing something in passing.** The change is usually small
and usually right, and it lands in a file whose owner never saw it, in a branch about something
else -- so the next person to touch that file reads it as settled.
