# Restrict smoke_middle to CLI commands and raw text inputs

```
Status:   closed
Progress: 7 of 7 tasks closed
Owner:    systems
Requires-Roy: false
Raised:   2026-12-25 (live run observation (2026-12-25))
```

## Objective

`scripts/smoke_middle.ps1` and `scripts/smoke_fixture.py` currently pass even
though the copy-chief workflow has no CLI command and requires raw JSON files.
That is Case 2 of `docs/gates.md` (the check shares the defect):

1. Copy-chief rulings (`dispositions.json`, `dispositions-ends.json`,
   `second-dispositions.json`, `compacting-dispositions.json`) are written
   directly with `json.dumps(...)` in `smoke_fixture.py` (`write_texts`,
   `write_second_plant`, `write_compacting`), and `tests/gates/test_smoke_fixture.py`
   asserts those raw JSON dumps instead of failing on them.
2. Turn answers (`answers-<role>.json`, `answers2-<role>.json`,
   `replace_answers`) are written directly with `json.dumps(...)` in
   `smoke_fixture.py` (`write_answers`, `write_answers2`, `replace_answers`).
3. Human answers (`human.toml`) are hand-formatted as TOML text in
   `smoke_fixture.py` (`write_human`).
4. `write_ungathered_plant` (`smoke_fixture.py:3550-3605`) mutates a seeded
   `edit_copy` in Python and dumps JSON directly instead of calling `mark`.

To uphold `docs/decision-log.md` `Process: #30` ("No agent ever authors a
container"), the happy path of `smoke_middle.ps1` must only invoke
`src/comment-review.py` commands using CLI flags and raw `.txt` prose inputs
(plus fixture source and expected comparison files), with deliberate raw
tampering confined strictly to negative refusal sub-plants (such as `widen`)
that assert exit `1`. A gate in `tests/gates/` must fail if the smoke script or
fixture writes happy-path JSON or TOML containers directly.

## Tasks

- [x] T1 | AST and PS1 container gate added with negative witnesses | 0aef0fba9dec375e4ad8676d5105297ed4e911e1 | Gate
      smoke_middle against happy-path structured container writes
        > 2026-12-25 Check: gate fails when happy-path smoke steps write JSON or TOML
- [x] T2 | Chief rulings routed via disposition CLI and stage close --chief | 7639aaede512e5295fa41fd9d39429ae9951692c | Route
      smoke_middle copy-chief rulings through CLI commands
        > 2026-12-25 Check: smoke_fixture writes zero dispositions JSON files
- [x] T3 | Turn answers routed via diff_mark CLI; escalation agree planted | 7639aaede512e5295fa41fd9d39429ae9951692c | Route
      smoke_middle turn answers through CLI commands
        > 2026-12-25 Check: smoke_fixture writes zero turn-answer JSON files
- [x] T4 | Human answers recorded via human CLI without raw TOML writes | 7639aaede512e5295fa41fd9d39429ae9951692c | Route
      smoke_middle human answers through CLI commands
        > 2026-12-25 Check: smoke_fixture writes no raw human.toml tables
- [x] T5 | Ungathered sub-plant driven via mark CLI and raw .txt files | 7639aaede512e5295fa41fd9d39429ae9951692c | Run
      mark CLI calls in the ungathered smoke sub-plant
        > 2026-12-25 Check: ungathered plant invokes mark instead of json.dumps
- [x] T6 | set_proof section exercises 4a->4c(/2)->6 set proofs and format | 7639aaede512e5295fa41fd9d39429ae9951692c | Extend
      smoke_middle to a 4a -> 4c -> 6 set-proof topology
        > 2026-12-25 Check: smoke exercises diff3, sharded turn, set proofs, ruff format
- [x] T7 | test_shipped_no_backdoors gates src/ against retired backdoors | 0aef0fba9dec375e4ad8676d5105297ed4e911e1 | Gate
      shipped files against retired container backdoors
        > 2026-12-25 Check: gate forbids dispositions.json plus docket_of_proof in src/
