# Instructions load by scope, not all at once

```
Status:   closed
Progress: 12 of 12 tasks closed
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
- [x] T3 | backend.md loaded after a read under src/comment_review/ | df85953d0c1cdfbecd3b9b69f9d6073dee0cf458 | Scope
      the architecture notes to the backend source paths
        > 2026-12-23 Check: rule file loads on a read under src/comment_review/
- [x] T4 | agents.md loaded after a read under src/plugin/ | df85953d0c1cdfbecd3b9b69f9d6073dee0cf458 | Scope
      the editorial-role notes to the plugin prose paths
        > 2026-12-23 Check: rule file loads on a read under src/plugin/
- [x] T5 | shipped.md loaded after a read under src/; plugins/ untested | df85953d0c1cdfbecd3b9b69f9d6073dee0cf458 | Scope
      the shipped-code constraints to the shipped paths
        > 2026-12-23 Check: rule file loads on a read under plugins/
- [x] T6 | Version rule sits in shipped.md; plugins/ read untested | df85953d0c1cdfbecd3b9b69f9d6073dee0cf458 | Scope
      the release version rules to the plugins path
        > 2026-12-23 Check: rule file loads on a read under plugins/
- [x] T7 | corpora.md loaded after a read of corpora/corpora.toml | df85953d0c1cdfbecd3b9b69f9d6073dee0cf458 | Scope
      the corpora rules to the corpora paths
        > 2026-12-23 Check: rule file loads on a read under corpora/
- [x] T8 | conventions.md is 146 lines: roles, crossings, agreements | ed5a3adb1c2c7e0a563027da91d946ba707537f4 | Split
      design discipline out of conventions.md into a scoped file
        > 2026-12-23 Check: conventions.md keeps roles, crossings, agreements
- [x] T9 | Files loaded at start total 479 lines, from 1014 | ed5a3adb1c2c7e0a563027da91d946ba707537f4 | Measure
      what a fresh session loads at start
        > 2026-12-23 Check: line count of files loaded at start, before and after
- [x] T10 | FINISHED | f1fe965e | Add rule pointers for other harnesses
- [x] T11 | FINISHED | f1fe965e | Remove wording that repeats a global rule
- [x] T12 | FINISHED | f1fe965e | Remove retired emphasis marks from the lanes
      and shipped rules
