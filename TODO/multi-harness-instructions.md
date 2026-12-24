# Initialize multi-harness instructions for Antigravity and Codex

```
Status:   open
Progress: 0 of 8 tasks closed
Owner:    systems
Requires-Roy: false
Raised:   2026-12-24 (guidance review 2026-12-24)
```

## Objective

Antigravity and Codex load `AGENTS.md` at session start and ignore `CLAUDE.md`,
while neither scans `.claude/skills/`. With the repository manual inside
`CLAUDE.md` and `AGENTS.md` holding only a pointer table, Antigravity and Codex
sessions and fresh subagents start without the repository's commands, Python
3.11 floor, `uv run ty check` rule, layout, or documentation rules in context,
and neither harness discovers `cut-a-release`.

Move the shared repository manual into `AGENTS.md` as the single source, turn
`CLAUDE.md` and `GEMINI.md` into thin harness adapters that inline
`docs/conventions.md` and `docs/lanes.md` using each harness's include syntax,
and move `cut-a-release` into `.agents/skills/cut-a-release/SKILL.md` with a
thin `.claude/skills/` wrapper, `.gitignore` rules, and `docs/lanes.md`
ownership updated to match.

## Tasks

- [ ] T1 | Move the shared repository manual into AGENTS.md
        > 2026-12-24 Check: AGENTS.md holds the manual; codex prompt-input loads it
- [ ] T2 | Repoint CLAUDE.md at the resident instruction files
        > 2026-12-24 Check: CLAUDE.md imports AGENTS.md, conventions.md, lanes.md
- [ ] T3 | Add GEMINI.md for Antigravity resident instruction loading
        > 2026-12-24 Check: GEMINI.md expands conventions.md, lanes.md under 24 KB
- [ ] T4 | Move cut-a-release into .agents/skills
        > 2026-12-24 Check: codex debug prompt-input discovers cut-a-release
- [ ] T5 | Point .claude/skills/cut-a-release at .agents/skills
        > 2026-12-24 Check: .claude/skills/cut-a-release/SKILL.md imports .agents copy
- [ ] T6 | Update .gitignore for .agents/skills entries
        > 2026-12-24 Check: git check-ignore covers .agents/skills scratch
- [ ] T7 | Ignore local .codex state in .gitignore
        > 2026-12-24 Check: git check-ignore matches .codex/
- [ ] T8 | Add AGENTS.md, GEMINI.md to the repo-wide row in docs/lanes.md
        > 2026-12-24 Check: docs/lanes.md lists AGENTS.md, CLAUDE.md, GEMINI.md
