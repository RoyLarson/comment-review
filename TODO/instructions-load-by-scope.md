# Instructions load by scope, not all at once

```
Status:   open
Progress: 2 of 9 tasks closed
Owner:    systems
Requires-Roy: false
Raised:   2026-12-23 (guidance review 2026-12-23)
```

## Objective

Every session loads `CLAUDE.md`, `docs/conventions.md`, and `docs/lanes.md` in
full: 1014 lines. Anthropic's guidance for these files targets under 200 lines
each, and says an `@` import loads with the file that imports it, so the two
imports save nothing. Most of the text matters for one kind of work only, and a
large share is the dated record behind a rule, not the rule.

Keep each rule's wording and change when it loads. Rules for one part of the
tree move to `.claude/rules/` files scoped to those paths, which Claude Code
loads when it reads a matching file. Each rule that stays resident keeps a
one-sentence reason; its dated quotations and measurements move to
`docs/history.md`. `docs/conventions.md` keeps the roles, crossing rules, and
working agreements; design discipline becomes its own scoped file.

`lanes.md` records that changing these files is a decision, so Roy approves the
exact wording of every move before it is made.

## Tasks

- [x] T1 | Roy approved wording; 54 of 56 removed lines found in history | 757b9f91e6e0d52aaf8fdc47c62e2c4150894ecf | Move
      the metaphor record to docs/history.md
        > 2026-12-23 Check: Roy approves wording; moved text found in history.md
- [x] T2 | Roy approved wording; 71 of 72 removed lines found in history | 36fcf16f1b5471b76899c6690fd1ce22fe6e509d | Move
      the board-section record to docs/history.md
        > 2026-12-23 Check: Roy approves wording; moved text found in history.md
- [ ] T3 | Scope the architecture notes to the backend source paths
        > 2026-12-23 Check: rule file loads on a read under src/comment_review/
- [ ] T4 | Scope the editorial-role notes to the plugin prose paths
        > 2026-12-23 Check: rule file loads on a read under src/plugin/
- [ ] T5 | Scope the shipped-code constraints to the shipped paths
        > 2026-12-23 Check: rule file loads on a read under plugins/
- [ ] T6 | Scope the release version rules to the plugins path
        > 2026-12-23 Check: rule file loads on a read under plugins/
- [ ] T7 | Scope the corpora rules to the corpora paths
        > 2026-12-23 Check: rule file loads on a read under corpora/
- [ ] T8 | Split design discipline out of conventions.md into a scoped file
        > 2026-12-23 Check: conventions.md keeps roles, crossings, agreements
- [ ] T9 | Measure what a fresh session loads at start
        > 2026-12-23 Check: line count of files loaded at start, before and after
