# Close gate blind spots across shipped syntax, frontmatter, and sweeps

```
Status:   closed
Progress: 16 of 16 tasks closed
Owner:    systems
Requires-Roy: false
Raised:   2026-12-25 (intent-subversion audit (2026-12-25))
```

## Objective

Audit of `tests/gates/` and `scripts/` against `docs/gates.md` (Modes 1 and 3)
found eleven checks that pass green over defects they exist to catch:

1. `scripts/check_shipped_syntax.py` does not inspect `ast.ExceptHandler` for the
   tuple-literal ban in `.claude/rules/shipped.md:20-25`, and `defined_at` skips
   module-level `Assign`/`AnnAssign` type aliases.
2. `tests/gates/test_skill_commands.py` omits `src/plugin/agents/*.md` (where
   `comment-review-ownership-context.md:88` invokes `addresses find`).
3. `tests/gates/test_frontmatter.py` splits lines on `": "` instead of parsing
   YAML, passing unclosed quotes and invalid plain scalars.
4. `tests/gates/test_brief_table.py` checks `_fresh_render().strip() in
   _committed_block()`, passing extra stale rows inside the generated markers.
5. `tests/gates/test_shipped_cli_encoding.py` regex-matches `utf8_console()` over
   raw source text including comments.
6. `tests/gates/test_mark_shape.py` inspects `Mark` without its seven subclasses.
7. `scripts/check_vocabulary.py` applies `[[mention]]` exemptions globally across
   all files rather than scoping each mention to the file named in its `why`.
8. `tests/gates/test_vocabulary.py` skips any line mentioning `page`/`pages` in
   `sheet_as_role_container_offenders` and any line mentioning `decision-log` in
   its `verdict` check.
9. `scripts/vocabulary_sweep.py` scrapes `## Retired` and bold prose from
   `docs/vocabulary.md`, suppressing 169 extra words beyond `vocabulary.toml`.
10. `tests/gates/test_agent_tools.py` forces `Write` and `Edit` onto the
    read-only proofreader (`comment-review-review.md`).

## Tasks

- [x] T1 | Refused tuple literals in ExceptHandler across shipped Python files | ae642b67 | Refuse
      tuple literals in shipped except clauses in check_shipped_syntax
        > 2026-12-25 Check: planted except (OSError, ValueError) fails syntax check
- [x] T2 | Tracked module-level Assign and AnnAssign aliases in check_shipped_syntax | ae642b67 | Track
      module-level type-alias assignments in check_shipped_syntax
        > 2026-12-25 Check: forward ref above an Assign alias fails syntax check
- [x] T3 | test_skill_commands checks agents/*.md with DEV_ONLY empty | 0aef0fba9dec375e4ad8676d5105297ed4e911e1 | Add
      src/plugin/agents/*.md to test_skill_commands.py inputs
        > 2026-12-25 Check: bogus flag in an agent markdown file fails gate
- [x] T4 | Validated shipped YAML frontmatter fences, quotes, lists, and flow arrays | ae642b67 | Validate
      shipped frontmatter blocks as YAML in test_frontmatter
        > 2026-12-25 Check: unclosed quote in frontmatter fails test_frontmatter
- [x] T5 | Enforced exact generated inner block and unique markers in test_brief_table | ae642b67 | Require
      exact generated table match in test_brief_table.py
        > 2026-12-25 Check: extra text inside generated markers fails test_brief_table
- [x] T6 | Detected utf8_console and reconfigure calls via AST in test_shipped_cli_encoding | ae642b67 | Detect
      utf8_console calls via AST in test_shipped_cli_encoding
        > 2026-12-25 Check: utf8_console() only in a comment fails encoding gate
- [x] T7 | Audited recursive Mark subclasses for undeclared ClassVars and fields | ae642b67 | Audit
      Mark subclasses in test_mark_shape.py prose-field checks
        > 2026-12-25 Check: ClassVar[str] added on MoveMark fails test_mark_shape
- [x] T8 | Scoped retired_words.toml mention exemptions to verified repo-relative POSIX files | a81e1665 | Scope
      retired-word mention exemptions by file in check_vocabulary
        > 2026-12-25 Check: backticked retired word outside its target file fails
- [x] T9 | Removed blanket page and decision-log skips in test_vocabulary.py with witnesses | a81e1665 | Narrow
      line exemptions in test_vocabulary.py container checks
        > 2026-12-25 Check: role-sheet misuse on a line mentioning page fails gate
- [x] T10 | Read known_terms solely from vocabulary.toml in vocabulary_sweep.py (76 settled terms) | a81e1665 | Read
      known_terms from vocabulary.toml in vocabulary_sweep.py
        > 2026-12-25 Check: vocabulary_sweep stops suppressing 169 retired/prose words
- [x] T11 | test_agent_tools forbids Write and Edit on proofreader agent | 0aef0fba9dec375e4ad8676d5105297ed4e911e1 | Scope
      test_agent_tools.py write tools to roles that write files
        > 2026-12-25 Check: test_agent_tools forbids Write plus Edit on proofreader
- [x] T12 | Replaced row-table regex with single-pass AST visitor and MoveFiling Protocol | ae642b67 | Widen
      row-table gate to string literals plus subclass checks
        > 2026-12-25 Check: planted RecastRuling isinstance in flows/ fails gate (P3)
- [x] T13 | Reconciled docs/vocabulary.md and vocabulary.toml for 0.2.4 contracts and Kind polysemy | a81e1665 | Reconcile
      docs/vocabulary.md with 0.2.4 terms plus Kind polysemy
        > 2026-12-25 Check: docs/vocabulary.md matches vocabulary.toml plus Kind (P32)
- [x] T14 | Extended check_vocabulary.py duplicate and retired checks across non-Retired vocabulary.md | a81e1665 | Extend
      check_vocabulary.py across all docs/vocabulary.md lines
        > 2026-12-25 Check: retired word below line 14 in vocabulary.md fails (P32)
- [x] T15 | Removed <script> alias in test_skill_commands and banned in backdoors gate | 554a0dc9 | Remove
      <script> placeholder alias in test_skill_commands.py
        > 2026-12-25 Check: test_skill_commands drops compact.md <script> branch (A13)
- [x] T16 | Migrated smoke_fixture.py, smoke_middle.ps1, and test_smoke_fixture.py to 0.2.4 partitioned bundles, ChiefCopy, 6=compact, CLI-only freeform, and anti-subversion gates | a976b193 | Update
      smoke scripts plus smoke gate for 0.2.4 bundle contracts
        > 2026-12-25 Check: test_smoke_fixture plus smoke_middle pass new CLI (P4, P13)
