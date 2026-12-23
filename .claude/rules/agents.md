---
paths:
  - "src/plugin/**"
---

# Agent prose rules
## The skill's own instructions

`src/plugin/skills/comment-review/SKILL.md` is the task agent's own instructions --
read it before touching the skill.

The seven instructions (`clean`, `query`, `drop`, `correct`, `patch`, `add`,
`move`) and the checkable/necessary matrix that resolves them are defined in SKILL.md -- read it
rather than re-deriving the rules here, since it is the single source and this file must not
restate it.

## The four editorial roles

Reviewers are read-only and never see SKILL.md directly; they read the shared
`references/reviewer-brief.md`. Fixing what you find destroys the finding -- MARK and APPLY are
deliberately separate stages/actors.

## One source per stage

`references/` under the skill directory (`write.md`, `compact.md`, `residue-check.md`,
`review.md`, `reviewer-brief.md`) are each single-sourced for one stage -- nothing pastes their
content elsewhere, and a change to a rule belongs in exactly one of these files (or in
`docs/limitations.md` for orchestration-level rules).

Changing the agent files or the skill's prose follows [`docs/limitations.md`](../../docs/limitations.md).
