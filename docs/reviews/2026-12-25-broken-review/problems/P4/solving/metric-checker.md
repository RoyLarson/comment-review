# Metric check for P4

## Problem check (split / restatement)

- **Decision**: Keep `P4` as one problem, unsplit and unrestated (`problems/P4/problem.md` unchanged).
- **One shared cause**: Every cited part of `P4` (`C6`, `W3` at its scoped sites, `A8` at `commands/human.py:246-293`, `D3`, `I5` at `flows/human.py:399-418` and `commands/human.py:271-285`, and `N4`) stems from one design cause: the human pause/resume subsystem multiplexes three distinct human-interaction lifecycles -- (1) per-role `human-review-necessary` queries (cleared only when the asking role withdraws and replaces its query), (2) place-scoped sibling-collapsed `code concern`s (answered once at an address across asking roles, then replaced independently by each asking role), and (3) proposal-bound `f`-place matter approvals (settled in place on an affirmative answer without role replacement, or refused at exit `1` on decline) -- through conflated `HumanQuery`, `HumanAnswer` (`human.toml`), and `AsksTheHuman` representations that erase lifecycle and settlement semantics. Sibling findings from raw `W3`, `A8`, and `I5` with distinct causes (`C2` empty recast prose, `C8` incremental `disposition` ruling accumulation, `C10` Stage 5 persistence and stale shard batches, and duplicated `ROLE=PATH` turn-answer loaders) are already separated into `P2`, `P5`, `P15`, `P16`, `P17`, and `P28`.
- **Statement and consequence**: `P4`'s current statement and consequence match what its parts show: lost sibling `code concern` answers in single-copy `check --human` and after sequential withdrawals (`W3`, `D3`), resurrected already-approved `f`-place matter prompts from `MasterProof` colliding with turn prompts under `human --from-proof ... --sent ... --from-answers ...` (`C6`, `W3`, `A8`, `D3`, `I5`), and `AsksTheHuman` stdout instructing the task agent to send `f`-place matter approvals back to `<role>` against `SKILL.md`'s workflow (`N4`).

## Criterion-by-criterion check

Each criterion was checked against the two tests in `references/solving.md` under *Criteria* -- **Test 1** (a reader could check it against a proposed design) and **Test 2** (it describes the result, not a solution's shape) -- and against `P4`'s problem-record evidence.

1. **Criterion 1: Explicit lifecycle identity without substring or live-sibling reconstruction** -- **DROPPED**
   - **Test 1**: **Pass**. A reader can inspect a proposed design's domain types and persisted `human.toml` format to check whether the three lifecycles have distinct representations and whether substring matching (`_is_matter_approval`) and live-sibling query-set inference (`concerns_at`) are absent.
   - **Test 2**: **Fail**. Requiring that per-role queries, collapsed `code concern`s, and `f`-place matter approvals all be *"distinguished directly by their domain and persisted representations"* prescribes a 3-variant domain-and-persistence data-model shape (translating `D3`'s `Pattern` remark about explicit discriminated union variants in memory and in `human.toml` into a mandatory schema requirement). That steers every solution agent toward one persistence shape and forecloses legitimate alternatives -- for example, expanding a collapsed `code concern` at `human` write time into per-role `[[answer]]` entries (keeping `human.toml`'s 4-field `[[answer]]` compatibility constraint noted in `N4` line 102 for queries while separating or proposal-keying matter approvals, yielding two persisted shapes rather than three). All behavioral and structural results behind Criterion 1 (no prose-template sniffing, no dependence on unwithdrawn sibling queries, and strict cross-kind isolation) are already enforced as results by Criteria 2, 5, and 6.
   - **Evidence**: Motivated by `D3` (`flows/human.py:42-58, 194-196, 347-359`) and `N4`, while conflicting with keeping `N4`'s noted `human.toml` `[[answer]]` schema open as a design trade-off for solution agents.

2. **Criterion 2: Order- and scope-independent settlement of collapsed `code concern`s** -- **PASSED**
   - **Test 1**: **Pass**. A reader can trace multi-role `code concern`s at a place or move through `human` (omitting `--role`), single-role `check --edit-copy --human` and `check --answers --human`, and `collate --human` / `turn --human` after one or more sibling roles withdraw and replace their queries, checking whether every asking role resolves as answered throughout.
   - **Test 2**: **Pass**. States the required end-to-end settlement invariance across single-role checks and sequential withdrawals without prescribing how `human.toml` or `flows/human.py` represents or matches the recorded answer.
   - **Evidence**: Supported by `W3` (item 1, executed CLI check `CHECK 2`), `D3` (executed check on `answered([q2], saved)`), `flows/human.py:12, 87-100, 227-251, 309-375`, `commands/check.py:158, 225`, and `SKILL.md:479-493, 521-530`.

3. **Criterion 3: Settled `f`-place matter approvals do not resurface as pending prompts** -- **PASSED**
   - **Test 1**: **Pass**. A reader can trace `human` inspection (`--show`) and recording (`--at ... --answer ...`) -- specifically including `human --from-proof ... --sent ... --from-answers ... --human ...` when `MasterProof` or edit copies hold earlier approved `f`-place changes -- and verify that settled matter changes do not reappear as pending items or collide at `--at` with current-round queries, `code concern`s, or new `f`-place edits.
   - **Test 2**: **Pass**. Describes the observable non-resurrection result without prescribing whether `MasterProof` is excluded from historical prompt harvesting, filtered against recorded human approvals, or split by source role.
   - **Evidence**: Supported by `C6`, `W3` (item 2), `A8` (item 3), `D3` (bullet 2), `I5` (item 3), and `N4` (item 3) at `commands/human.py:271-285` and `flows/human.py:393-418`.

4. **Criterion 4: Lifecycle-accurate pause/resume output and synchronized instructions** -- **PASSED**
   - **Test 1**: **Pass**. A reader can check the stdout lines emitted on exit `5` (`ASKS_THE_HUMAN`) by `check`, `collate`, `turn`, and `disposition` for both unsettled role queries and `f`-place matter approvals, and compare them with `SKILL.md`, `references/reviewer-brief.md`, and `docs/the-turn.md` to confirm they state one non-contradictory workflow.
   - **Test 2**: **Pass**. Specifies that the emitted transition guidance and documentation accurately reflect each item's lifecycle without prescribing event types or exact message templates.
   - **Evidence**: Supported by `N4` (`flows/bus.py:214-216, 367-370, 559-563`, `flows/report.py:31-40`, `SKILL.md:471-473, 501-529`, `docs/the-turn.md:495`), `commands/check.py:93-125, 168-169, 225-227`, and `W3`/`D3` (`references/reviewer-brief.md:514-520`).

5. **Criterion 5: Flow-owned pending-prompt resolution and removal of compensating machinery** -- **PASSED**
   - **Test 1**: **Pass**. A reader can verify in a proposed design that pending/answered prompt resolution across copies, proofs, turn answers, chief rulings, and recorded human responses resides in `flows/` (with `commands/human.py` acting only as a CLI argument-to-flow adapter) and that dead fallback branches, prose-template sniffing (`_is_matter_approval`), and contradictory prose workarounds are deleted rather than retained.
   - **Test 2**: **Pass**. Reflects the project's declared layer boundary in `.claude/rules/design.md:45-46` and removal of dead/compensating machinery (`references/roles/metric-writer.md`) without prescribing internal data structures or flow APIs.
   - **Evidence**: Supported by `A8` (item 3, `commands/human.py:246-293`, `.claude/rules/design.md:46`), `I5` (item 3), `D3` (`flows/human.py:194-196` `_is_matter_approval` and `flows/human.py:321-323` unreachable `CHIEF` fallback), `W3` (`reviewer-brief.md:514-520`), and `N4` (`SKILL.md:508-509`).

6. **Criterion 6: Preservation of CLI-only authoring, isolation, proposal-bound invalidation, and gates** -- **PASSED**
   - **Test 1**: **Pass**. A reader can check CLI-only inspection/recording/idempotent updates, exact `(role, at, question)` isolation for ordinary queries, proposal-bound invalidation (on text, destination, or reason edits) and exit-`1` (`BROKEN`) refusal on non-affirmative `f`-place responses, and compliance with the named repository gates and smoke suite.
   - **Test 2**: **Pass**. States the preserved invariants, governing rulings (`Process: #197, #198, #199, #289, #434`), and project gates that any solution must continue to satisfy without dictating the mechanism (such as how proposal digests are keyed or stored).
   - **Evidence**: Supported by `W3`, `D3`, `N4`, `docs/decision-log.md` (`Process: #197, #198, #199, #289, #434`), `flows/human.py:109-225, 332-334`, and `scripts/smoke_middle.ps1`.

## Criteria that pass

1. **Order- and scope-independent settlement of collapsed `code concern`s** *(was Criterion 2)*
   Recording one human answer for a multi-role `code concern` at a place or move (omitting `--role` on `human`, as `SKILL.md` prescribes) satisfies every role that raised a `code concern` there whether a subsequent command inspects a single role's output (`check --edit-copy --human`, `check --answers --human`) or folds all roles (`collate --human`, `turn --human`), and continues to satisfy the remaining asking roles after one or more sibling roles have withdrawn and replaced their queries.

2. **Settled `f`-place matter approvals do not resurface as pending prompts** *(was Criterion 3)*
   Inspecting or matching human prompts for a stage or turn -- including `human --from-proof ... --sent ... --from-answers ...` (with or without `--show`) when `MasterProof` or edit copies hold mark-stage or earlier-turn `f`-place changes already approved in the human answers record -- does not re-emit already-approved matter changes as pending items that collide with a current-round query, `code concern`, or new `f`-place edit at the same address.

3. **Lifecycle-accurate pause/resume output and synchronized instructions** *(was Criterion 4)*
   When `check`, `collate`, `turn`, or `disposition` pauses at exit `5` (`ASKS_THE_HUMAN`), its stdout accurately states the transition for that item's lifecycle -- directing role replacement only for unsettled role queries, and directing human approval plus re-running the fold command (or withdrawal on refusal) for `f`-place matter approvals -- so CLI stdout, `SKILL.md`, `references/reviewer-brief.md`, and `docs/the-turn.md` state one workflow without prose countermanding what the tool prints.

4. **Flow-owned pending-prompt resolution and removal of compensating machinery** *(was Criterion 5)*
   Determining which prompts across copies, proofs, turn answers, chief rulings, and recorded human responses are pending or answered lives in `flows/` (keeping `commands/human.py` as a thin argument-to-flow adapter per `.claude/rules/design.md`), and unreachable or compensating machinery built around the conflated record (such as fallback branches matching an answer shape the CLI writer never writes, prose-template sniffing to recover item kind, and contradictory `SKILL.md` / `reviewer-brief.md` workarounds) is removed rather than layered over.

5. **Preservation of CLI-only authoring, isolation, proposal-bound invalidation, and gates** *(was Criterion 6)*
   Every human query, collapsed `code concern`, and `f`-place matter approval remains inspectable, recordable, and idempotently updatable solely through `comment-review.py` CLI subcommands and raw text inputs (`Process: #197, #198, #199, #289, #434`), while preserving:
   - exact `(role, at, question)` isolation for ordinary (non-`code concern`) queries so an answer to one question never silently satisfies a different question or role at that address;
   - proposal-bound invalidation and refusal on `f`-place matter changes so any edit to the proposed text, move destination, or reason requires fresh approval, and any non-affirmative response refuses the fold at exit `1` (`BROKEN`); and
   - compliance with area isolation (`tests/test_areas.py`), table-driven row dispatch (`tests/gates/test_tables_name_the_rows.py`), shipped Python 3.11 syntax (`scripts/check_shipped_syntax.py`), vocabulary (`scripts/check_vocabulary.py`), and synchronized end-to-end smoke assertions (`scripts/smoke_middle.ps1`).

## Notes for coordinator

- **Cross-problem interaction (`P5`)**: `P5` (*"Incremental single-ruling `disposition` persists and validates against post-disposition `MasterProof` state instead of evaluating accumulated rulings over pre-disposition role state"*) is also chosen and touches `flows/bus.py:559-563` (`_on_dispositions` calling `corrections_in_rulings`). Solution agents for `P4` and `P5` should note where `flows/human.py` / `flows/bus.py` matter-approval checking meets `P5`'s accumulated-rulings validation.
- **Unchosen sibling boundaries**: Empty `--recast-prose ""` rejection (`P2`, `P17`), Stage 5 round-artifact cleanup (`P15`), and duplicated `ROLE=PATH` turn-answer loaders (`P16`, `P28`) remain distinct unchosen problems; `P4` solution agents only need `commands/human.py` to delegate pending-prompt resolution to `flows/`.
