# P32

- ID: P32
- Run record: [run-record.md](../../run-record.md)
- Statement: `docs/vocabulary.md`, `vocabulary.toml`, and live 0.2.4 code contradict one another on `settle` vs `decide`, restored `mark`/`diff_mark`, `copy chief`, `row`, `Binder`, and undeclared `Kind` polysemy because `scripts/check_vocabulary.py` checks `docs/vocabulary.md` only above line 14.
- Consequence: Coding agents and maintainers consulting `docs/vocabulary.md` (as `AGENTS.md:62,199` and `desk/stages.py:82` require) receive false prohibitions and stale contracts claiming `Command.MARK`, `DiffMark`, `copy chief` in `vocabulary.toml`, and `row`/`rows` are retired or forbidden, `Binder` carries `pulled`/`references`, `settle` is barred on places/moves (while 0.2.4 code and `SKILL.md:586` write `"settled"` and `"whether settled as decided"`), and `Kind` polysemy is declared in `docs/vocabulary.md` when no entry exists -- all while `scripts/check_vocabulary.py` exits `0`.
- Primary locations: docs/vocabulary.md:8-12; docs/vocabulary.md:55-64; docs/vocabulary.md:152-160; docs/vocabulary.md:306-307; docs/vocabulary.md:349-353; docs/vocabulary.md:380-385; docs/vocabulary.md:570-590; scripts/check_vocabulary.py:85-86; scripts/check_vocabulary.py:213-227; src/comment_review/desk/stages.py:71-85; src/comment_review/flows/chief_copy.py:737; src/comment_review/references/vocabulary.toml:32; src/comment_review/references/vocabulary.toml:50; src/comment_review/references/vocabulary.toml:73; src/plugin/skills/comment-review/SKILL.md:295; src/plugin/skills/comment-review/SKILL.md:585-586
- Parts:
  - A14 (unranked isolated in raw `architecture`, promoted to structural in collation) | Checker read of `src/comment_review/desk/stages.py:74-84` and `scripts/check_vocabulary.py:85-86, 213-227` confirmed `desk.stages.Kind`'s false pointer to `docs/vocabulary.md` is part of `docs/vocabulary.md` drifting unchecked past `RETIRED_HEADING`.
  - D8 (unranked isolated in raw `domain`, promoted to structural in collation) | Promoted for the same shared cause with `N11` and `A14`.
  - N11 (rank 11; category: terminology, secondary: contract; introduced) | `docs/vocabulary.md:3-6` keeps Stage 4 editorial subagents from loading `docs/vocabulary.md`, but coding agents maintaining the repo are explicitly directed to `docs/vocabulary.md` by `AGENTS.md:62,199` and `desk/stages.py:82`.
- Sound contrasts: none
- Outcome: unchosen
