# Align agent tool grants, stage references, and single-source tables

```
Status:   closed
Progress: 6 of 6 tasks closed
Owner:    agents
Requires-Roy: false
Raised:   2026-12-25 (intent-subversion audit (2026-12-25))
```

## Objective

Audit of `src/plugin/` against `.claude/rules/agents.md`, `docs/limitations.md`,
and `docs/decision-log.md` surfaced five agent-facing contract drifts:

1. `references/compact.md` never instructs the condenser to run `proof --copy`
   after `check` passes, skipping the `.diff`/`.diff3` delimiter self-check
   required by `Process: #429`.
2. `src/plugin/agents/comment-review-review.md` declares a read-only proofreader
   role (`vocabulary.toml:90`: "reports, and moves nothing"), yet carries `Write`
   and `Edit` tools in its frontmatter.
3. `references/reviewer-brief.md` turn guidance describes raw `sides` JSON slots
   rather than `diff3` conflict views answered via `DiffMark` CLI calls.
4. `.claude/rules/agents.md:25` still cites deleted `residue-check.md` while
   omitting `freeform.md`.
5. `SKILL.md:731-739` hand-restates a seven-instruction table whose `drop`
   summary diverges from `vocabulary.toml` and `reviewer-brief.md`'s generated
   table.

## Tasks

- [x] T1 | compact.md requires proof --copy diff inspection before returning | 7ad1ce52a8f7305da352bed7605a9bb626b947aa | Require
      proof --copy inspection in references/compact.md
        > 2026-12-25 Check: compact.md runs proof --copy diff check before returning
- [x] T2 | Removed Write and Edit from comment-review-review.md frontmatter | 8b67e2c4aaa54b30c556ef9406ca69bcda75ef53 | Remove
      write tools from comment-review-review.md frontmatter
        > 2026-12-25 Check: proofreader agent frontmatter omits Write plus Edit
- [x] T3 | reviewer-brief.md documents diff3 batch views via diff_mark CLI | 7ad1ce52a8f7305da352bed7605a9bb626b947aa | Update
      reviewer-brief.md turn guidance for diff3 batch views
        > 2026-12-25 Check: reviewer-brief.md documents answering diff3 via DiffMark
- [x] T4 | .claude/rules/agents.md lists live reference files only | 8b67e2c4aaa54b30c556ef9406ca69bcda75ef53 | Update
      .claude/rules/agents.md to list live reference files only
        > 2026-12-25 Check: .claude/rules/agents.md drops deleted residue-check.md
- [x] T5 | SKILL.md points instruction summary at reviewer-brief.md table | 8b67e2c4aaa54b30c556ef9406ca69bcda75ef53 | Point
      SKILL.md instruction summary at one generated table source
        > 2026-12-25 Check: SKILL.md avoids a divergent hand-maintained table
- [x] T6 | reviewer-brief.md defines deterministic outside-my-role rules | 7ad1ce52a8f7305da352bed7605a9bb626b947aa | Define
      when a reviewer role files an outside-my-role query
        > 2026-12-25 Check: reviewer-brief.md states deterministic outside-my-role rules
