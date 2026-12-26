# Criteria for P4

1. **Explicit lifecycle identity without substring or live-sibling reconstruction**
   Per-role `human-review-necessary` queries, place-scoped collapsed `code concern`s, and proposal-bound `f`-place matter approvals are distinguished directly by their domain and persisted representations rather than inferred by matching free-text substrings on prompt prose or by checking which sibling roles' queries happen to remain unwithdrawn in the current invocation.

2. **Order- and scope-independent settlement of collapsed `code concern`s**
   Recording one human answer for a multi-role `code concern` at a place or move (omitting `--role` on `human`, as `SKILL.md` prescribes) satisfies every role that raised a `code concern` there whether a subsequent command inspects a single role's output (`check --edit-copy --human`, `check --answers --human`) or folds all roles (`collate --human`, `turn --human`), and continues to satisfy the remaining asking roles after one or more sibling roles have withdrawn and replaced their queries.

3. **Settled `f`-place matter approvals do not resurface as pending prompts**
   Inspecting or matching human prompts for a stage or turn -- including `human --from-proof ... --sent ... --from-answers ...` (with or without `--show`) when `MasterProof` or edit copies hold mark-stage or earlier-turn `f`-place changes already approved in the human answers record -- does not re-emit already-approved matter changes as pending items that collide with a current-round query, `code concern`, or new `f`-place edit at the same address.

4. **Lifecycle-accurate pause/resume output and synchronized instructions**
   When `check`, `collate`, `turn`, or `disposition` pauses at exit `5` (`ASKS_THE_HUMAN`), its stdout accurately states the transition for that item's lifecycle -- directing role replacement only for unsettled role queries, and directing human approval plus re-running the fold command (or withdrawal on refusal) for `f`-place matter approvals -- so CLI stdout, `SKILL.md`, `references/reviewer-brief.md`, and `docs/the-turn.md` state one workflow without prose countermanding what the tool prints.

5. **Flow-owned pending-prompt resolution and removal of compensating machinery**
   Determining which prompts across copies, proofs, turn answers, chief rulings, and recorded human responses are pending or answered lives in `flows/` (keeping `commands/human.py` as a thin argument-to-flow adapter per `.claude/rules/design.md`), and unreachable or compensating machinery built around the conflated record (such as fallback branches matching an answer shape the CLI writer never writes, prose-template sniffing to recover item kind, and contradictory `SKILL.md` / `reviewer-brief.md` workarounds) is removed rather than layered over.

6. **Preservation of CLI-only authoring, isolation, proposal-bound invalidation, and gates**
   Every human query, collapsed `code concern`, and `f`-place matter approval remains inspectable, recordable, and idempotently updatable solely through `comment-review.py` CLI subcommands and raw text inputs (`Process: #197, #198, #199, #289, #434`), while preserving:
   - exact `(role, at, question)` isolation for ordinary (non-`code concern`) queries so an answer to one question never silently satisfies a different question or role at that address;
   - proposal-bound invalidation and refusal on `f`-place matter changes so any edit to the proposed text, move destination, or reason requires fresh approval, and any non-affirmative response refuses the fold at exit `1` (`BROKEN`); and
   - compliance with area isolation (`tests/test_areas.py`), table-driven row dispatch (`tests/gates/test_tables_name_the_rows.py`), shipped Python 3.11 syntax (`scripts/check_shipped_syntax.py`), vocabulary (`scripts/check_vocabulary.py`), and synchronized end-to-end smoke assertions (`scripts/smoke_middle.ps1`).

## Notes for coordinator

- Scope alignment: Raw findings `W3`, `A8`, and `I5` also discuss empty `f`-place recast prose (`C2`), incremental `disposition` matter verification across prior rulings on `places` (`C8`), stale shard-batch cleanup (`C10`), and duplicated `ROLE=PATH` turn-answer loaders. Because P4's statement, consequence, and part-site filters scope P4 specifically to the multiplexing of queries, collapsed `code concern`s, and `f`-place matter approvals, the criteria above stay within P4's scoped sites; solution agents touching `flows/human.py` and `commands/human.py` should watch for interactions if `C2`, `C8`, or turn-answer loader consolidation are being solved in sibling chosen problems.
