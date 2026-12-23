# Repository guidelines

`CLAUDE.md` is this project's manual. Claude Code loads it, the files it
imports, and the path-scoped rules under `.claude/rules/` by itself. Other
harnesses load none of them, so read them explicitly.

At task start, read `CLAUDE.md`, `docs/conventions.md`, and `docs/lanes.md`.

Before editing a file, read each rule file whose paths match it:

| Paths | Rule file |
| --- | --- |
| `src/plugin/**` | `.claude/rules/agents.md` |
| `src/comment_review/**`, `tests/**` | `.claude/rules/backend.md` |
| `src/comment_review/**` | `.claude/rules/design.md` |
| `src/**`, `plugins/**` | `.claude/rules/shipped.md` |
| `corpora/**`, `evals/**`, `scripts/fetch_corpora.py` | `.claude/rules/corpora.md` |
