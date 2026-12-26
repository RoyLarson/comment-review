# The four roles are named for what they read, not for the desk they sit at

```
Status:   open
Progress: 3 of 10 tasks closed
Owner:    agents
Requires-Roy: false
Raised:   2026-08-19 (Roy approving the desk names while the paragraph rename landed,
          2026-08-19)
Updated:  2026-08-19 -- DEFERRED past 0.2.4 -- Roy, 2026-08-19: 'I agree though on that
          we can wait.' Its scope is what a reviewer is HANDED; a role's NAME is what
          dispatches it.
Triaged:  2026-08-23 -- the fifth box was a citation instruction, not a checkpoint; it is
          ticked and its content is in the Objective. Status corrected from `blocked` to
          `deferred`: nothing external blocks it, Roy ruled it waits
Re-scoped: 2026-11-29 -- Vocabulary #39 aligns all six agent ids and titles; Process
           #428 stages this in its own plan
```

## Objective

Every plugin agent carries two names today -- a scope or stage id on the wire
and an editorial title in its prompt -- and two of the 2026-08-19 desk titles
(`notes editor` and `line editor`) point agents toward the wrong job in
publishing.

### Settled role table (`decision-log.md Vocabulary: #39`, 2026-11-29)

One name per agent across `src/plugin/agents/`, wire/topology ids, `[roles]` in
`references/vocabulary.toml`, and prompt titles:

| previous id | previous prompt title | settled id and title (`Vocabulary: #39`) | remit summary |
| --- | --- | --- | --- |
| `ownership-context` | notes editor | `placement-editor` | anchoring to the right code, one site per proposition, load-bearing necessity, `f0`/`f1` matter |
| `block-context` | fact-check editor | `fact-check-editor` | present state vs history, obituaries, repo-wide counts/exclusivity, enforcing bounds, cited paths, worked examples |
| `function-context` | line editor | `technical-editor` | declaration signature/docstring/caller/body agreement on one job, reachability, guard tautologies, prohibitions, unstated contracts |
| `module-context` | developmental editor | `developmental-editor` | single-subject file cohesion, banner structure, exposed-surface omissions/obituaries, module state and import behavior |
| `compact` (wired as `6=block-context`) | condenser | `condenser` | shortening verified commentary to fit `cap` within `width` without losing facts, constraints, or evidence |
| `review` | proofreader | `proofreader` | cold end-to-end read of accepted files on disk against style sheet, templates, and editing seams |

### Superseded 2026-08-19 table (kept for legibility)

Reconstructed 2026-08-17 in `ownership-is-read-first-but-nothing-makes-it-so.md`
and amended 2026-08-19 (`fact-checker` -> `fact-check editor`); `notes editor`
and `line editor` were superseded on 2026-11-29 (`Vocabulary: #39`) because
"line editor" in publishing means stylistic sentence polishing (inviting
`laundering`) and "notes editor" means footnote formatting rather than placement
and deduplication:

| role | 2026-08-19 desk | status |
| --- | --- | --- |
| `ownership-context` | notes editor | superseded by `placement-editor` (`Vocabulary: #39`) |
| `block-context` | fact-check editor | kept (`fact-check-editor`) |
| `function-context` | line editor | superseded by `technical-editor` (`Vocabulary: #39`) |
| `module-context` | developmental editor | kept (`developmental-editor`) |

### Stage-4 remit overlaps to resolve in the same plan (`Process: #428`)

1. Repo-wide exclusivity and quantified claims (`"single source of truth"`, `"every X does Y"`): currently in both `comment-review-block-context.md:44-56` and `comment-review-module-context.md:52-59`.
2. Caller fence claims (`"only called from X"`, `"never for Y"`, `"callers pass Z"`): currently in both `comment-review-function-context.md:35-41` and `comment-review-module-context.md:30-44`.
3. Deduplicating a rule stated across multiple sites to one owner: currently in both `comment-review-ownership-context.md:55-60` and `comment-review-module-context.md:83-92`.

### Wire sites affected

- Plugin agent files and frontmatter `name` fields under `src/plugin/agents/` (and `plugins/comment-review/agents/` at release).
- `Role` members in `src/comment_review/desk/stages.py` and topology stage lines in `SKILL.md` (including retiring `--stage 6=block-context`).
- `[roles]` keys and `editorial role` definition in `src/comment_review/references/vocabulary.toml`, checked together by `scripts/check_vocabulary.py`.
- Held historical records in `evidence/cycle-0.2.3/records/` and `evidence/comment-review-skill-023-dev-review/records/` (`T1`).

## Tasks

- [ ] T1 | T1 -- * !! DECIDE FIRST what happens to the two held runs in
      `evidence/`, filed by the OLD stems. Verify: the ruling is recorded in
      `docs/decision-log.md`.
- [-] T2 | Superseded by T8, T9 under Vocabulary #39 (all six agents) | d5cfaae4dd26bd2bd6b4cde3cf74da956539f88e | T2
      -- Rename the four agent files under `agents/` and the ids inside them.
      Verify: `claude plugin validate plugins/comment-review` exits 0 and no old
      id is left.
- [ ] T3 | T3 -- Move the `[roles]` keys in `references/vocabulary.toml` to the
      new names. Verify: `uv run python scripts/check_vocabulary.py` exits 0.
- [-] T4 | SUPERSEDED by T7: no --reviewers flag exists; roles are named in the 4a/4c topology | 22c3a0abcbc86509c74296319ce5b719a43338ca | T4
      -- Rename the role in the shipped prose: `SKILL.md`'s 4a/4c dispatch table
      and the `--reviewers` examples. Verify: no old role name is left in
      `plugins/`.
- [ ] T5 | T5 -- Rename the role in `docs/` and `CLAUDE.md`'s command block.
      Verify: only the held-run paths T1 ruled on keep an old name in `docs/`
      and `CLAUDE.md`.
- [x] T6 | Each role file opens with its desk; SKILL.md and vocabulary name the desks | eab60741 | Update
      agent files, SKILL.md and vocabulary to name each role by its desk,
      keeping the ids; verify each role file opens with its desk
- [ ] T7 | Rename the roles in SKILL.md's 4a/4c topology lines
        > 2026-11-22 Check: no old role name is left in src/plugin/
- [ ] T8 | Rename the six agent files to their Vocabulary #39 role ids
        > 2026-11-29 Check: all six agent files, ids, titles match Vocabulary #39
        > 2026-12-25 Vocabulary #41: sequenced in separate Process #428 plan
- [ ] T9 | Update Role members in desk/stages.py to Vocabulary #39
        > 2026-11-29 Check: stages.py, topology retire *-context, 6=block-context
- [ ] T10 | Assign one owner to each of the three stage-4 remit overlaps
        > 2026-11-29 Check: no duplicated remit claim across the four role files
