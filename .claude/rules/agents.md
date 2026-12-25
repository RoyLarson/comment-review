---
paths:
  - "src/plugin/**"
---

# Agent prose rules
## The skill's own instructions

`src/plugin/skills/comment-review/SKILL.md` is the task agent's own instructions --
read it before touching the skill.

The seven instructions (`clean`, `query`, `drop`, `correct`, `patch`, `add`, `move`) have their
generated table and the checkable/necessary matrix in `references/reviewer-brief.md` (with
definitions in `vocabulary.toml`); orchestration lives in `SKILL.md`. Read those single sources
rather than restating them here.

## The four editorial roles

Reviewers are read-only and never see SKILL.md directly; they read the shared
`references/reviewer-brief.md`. Fixing what you find destroys the finding -- MARK and APPLY are
deliberately separate stages/actors.

## One source per stage

`references/` under the skill directory (`write.md`, `compact.md`, `freeform.md`,
`review.md`, `reviewer-brief.md`) are each single-sourced for one stage -- nothing pastes their
content elsewhere, and a change to a rule belongs in exactly one of these files (or in
`docs/limitations.md` for orchestration-level rules).

Changing the agent files or the skill's prose follows [`docs/limitations.md`](../../docs/limitations.md).
