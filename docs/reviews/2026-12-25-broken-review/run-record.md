# Run record

- Objective: Getting the system so it handles all of the merge pieces and allows the agents to manipulate the files through the tool and that everything fits together this time (stated in the review request; governed by `docs/plans/0.2.4-restore-desk-cli-backend.md`, `docs/plans/0.2.4-restore-desk-cli-systems.md`, `docs/plans/0.2.4-restore-desk-cli-agents.md`, `docs/the-turn.md`, `docs/the-mark.md`, `docs/addressing.md`, and `docs/decision-log.md`).
- Target: Branch `feat/0.2.4-what-a-reviewer-is-handed` against `main` (`5afe179bd51b2cf3485199da45d6b4b7c7838fb8..923af987166d2706cc0c8d83cb93727d299ed5eb`), with the 0.2.4 desk-CLI, merge/turn/composition, copy-chief `EditCopy`, set-proof, and agent-instruction restoration commits in `da4473d95aad0d5abf9b23f32a0e93685ba8bb4b..923af987166d2706cc0c8d83cb93727d299ed5eb`.
- Revision: `923af987166d2706cc0c8d83cb93727d299ed5eb` (working tree unmodified).
- Scope: Branch-finishing review of `feat/0.2.4-what-a-reviewer-is-handed` against `main` (`5afe179bd51b2cf3485199da45d6b4b7c7838fb8..923af987166d2706cc0c8d83cb93727d299ed5eb`), centered on the 0.2.4 restoration range (`da4473d95aad0d5abf9b23f32a0e93685ba8bb4b..923af987166d2706cc0c8d83cb93727d299ed5eb`) and its connected read-end, desk/middle, write-end, CLI, gate, and plugin prose components across `src/comment_review/`, `src/comment-review.py`, `src/plugin/`, `scripts/`, and `tests/`. Substantial review: the target modifies dozens of modules, flows, containers, CLI commands, anti-subversion gates, and agent/skill instruction files spanning the entire comment-review pipeline.
- Governing requirements:
  - Branch restoration plans: `docs/plans/0.2.4-restore-desk-cli-backend.md`, `docs/plans/0.2.4-restore-desk-cli-systems.md`, `docs/plans/0.2.4-restore-desk-cli-agents.md`
  - Architecture and domain specifications: `docs/the-turn.md`, `docs/the-mark.md`, `docs/addressing.md`, `docs/parsing.md`, `docs/vocabulary.md`, `docs/limitations.md`, `docs/gates.md`, `docs/design/README.md`, `docs/design/binder/README.md`, `docs/design/concordance/README.md`, `docs/design/results/README.md`
  - Recorded decisions and history: `docs/decision-log.md`, `docs/history.md`
  - Repository rules, conventions, and lane ownership boundaries: `AGENTS.md`, `GEMINI.md`, `docs/lanes.md`, `docs/conventions.md`, `.claude/rules/agents.md`, `.claude/rules/backend.md`, `.claude/rules/design.md`, `.claude/rules/shipped.md`, `.claude/rules/corpora.md`
  - Shipped vocabulary inventory: `src/comment_review/references/vocabulary.toml`
- Vocabulary file: `docs/reviews/2026-12-25-broken-review/vocabulary.md`
- Work folder: `docs/reviews/2026-12-25-broken-review`
