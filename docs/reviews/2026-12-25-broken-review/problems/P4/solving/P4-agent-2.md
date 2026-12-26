# Solution Candidates for P4 (`P4-agent-2`)

## Stepping back: Impossible by design, and dropped approaches

P4 arises because three distinct domain decisions with incompatible scopes, keys, and state transitions -- (1) per-role unsettled `question`s, (2) place-scoped collapsed `code concern`s, and (3) proposal-bound `f`-place `matter approval`s -- are collapsed into one untagged 4-string tuple (`HumanQuery` / `HumanAnswer` in `human.toml`) and one single-transition pause event (`AsksTheHuman`), while `commands/human.py` re-derives prompt sets through a CLI-local pipeline that unions committed historical `MasterProof` rounds with uncommitted turn answers.

Making P4 **impossible by design** requires three structural properties:
1. **Sum types instead of untagged product tuples**: each prompt kind and each recorded human decision carries only the fields and lookup key of its own domain concept, so category meaning is never reconstructed from English display substrings (`_is_matter_approval`) or from whichever sibling queries happen to remain unwithdrawn in memory (`concerns_at`).
2. **Round-scoped prompt evaluation in `flows/`**: every prompt source names one uncommitted decision boundary (a copy set, a turn's returned answers against its sent batch, or active disposition rulings), and already-approved `f`-place proposals are classified as *settled* rather than pending prompts.
3. **Distinct pause events for distinct resume transitions**: `Admission.asks` (role must replace its `query`) and `Admission.approvals` (proposal is already complete; re-run fold with `--human` once approved, or withdraw if declined) remain distinct through `flows/bus.py`, `desk/report.py`, `flows/report.py`, and `commands/check.py`.

### Dropped weak approaches
- **Patching `commands/human.py` to write `role = "copy-chief"` on collapsed code concerns and passing `existing` to `queries_in_proof` while keeping the untagged 4-field `[[answer]]` record**: Dropped. Because `copy-chief` is also the actor on `RecastRuling` `f`-place matter approvals (`role = "copy-chief"`), keeping an untagged 4-field `[[answer]]` record *forces* `_code_concern_answer` and `upsert_answer` to retain `_is_matter_approval(question)` prose-template sniffing so a chief `f0` approval `"yes"` is not misread as a collapsed `code concern` answer at `f0` (violating Criterion 4). It also still resurrects Stage 4 `f`-place prompts when `human --from-proof P --sent B --from-answers ... --show` runs without `--human` (`existing = ()`).
- **Writing a pause-sidecar file on exit `5` (`ASKS_THE_HUMAN`) from `check`/`collate`/`turn`/`disposition`**: Dropped. `commands/check.py` is strictly read-only (`"It checks and does not write"`), `docs/the-turn.md:483` and `scripts/smoke_middle.ps1:1534, 1860` enforce that exit-`5` rollbacks write no files, and `smoke_middle.ps1:1509, 1850, 2388` invokes `human` immediately after `check` *before* `collate` or `turn` runs.

---

## Candidate 1 (**Best Possible End Result**): Sum-Typed Prompt & Multi-Table `HumanLedger` Model + `NeedsMatterApproval` Event + Flow-Owned Round Resolution

### How it works and how it changes the machinery

1. **Sum-typed prompt and ledger domain model (`src/comment_review/flows/human.py`)**:
   - Replace `HumanQuery(role, at, question, code_concern: bool)` with a discriminated union of three frozen dataclasses (`HumanPrompt = RoleQuestion | CodeConcern | MatterApproval`):
     - `RoleQuestion(role: str, at: str, question: str)`: produced by `queries_in_copies` / `queries_in_answers` when `not _is_code_concern(settles)`. Display kind: `"question"`.
     - `CodeConcern(role: str, at: str, question: str)`: produced by `queries_in_copies` / `queries_in_answers` when `_is_code_concern(settles)`. Display kind: `"code concern"`.
     - `MatterApproval(role: str, at: str, action: str, digest: str, reason: str)`: produced by `corrections_to_matter`, `corrections_in_answers`, `corrections_in_rulings`, and `recast_approval`, where `action` is `"<instruction>"` or `"<instruction> -> <dest>"` or `"recast"`, and `digest = sha_of(text)[:12]`. Its display prompt (`@property def question(self) -> str: return f"approve this {self.action} [{self.digest}] to the file's matter: {self.reason}"`) is pure output formatting; `_MATTER_PREFIX`, `_MATTER_CLAUSE`, and `_is_matter_approval` are deleted.
   - Replace `tuple[HumanAnswer, ...]` and single-table `[[answer]]` in `human.toml` with `HumanLedger` holding three typed tables matching the three domain lifecycles:
     - `[[question]]` -> `QuestionAnswer(role: str, at: str, question: str, answer: str)`, unique key `(role, at, question)`. Matches only `RoleQuestion` with exact `(role, at, question)`.
     - `[[code_concern]]` -> `CodeConcernAnswer(at: str, answer: str, role: str = "", question: str = "")`, unique key `(at, role, question)`:
       - When `human` records an answer for a `CodeConcern` **without `--role`** (whether 1 or N roles raised a `code concern` at `at`), it writes a place-scoped entry `CodeConcernAnswer(at=chosen.at, answer=answer)` (`role` and `question` omitted in TOML).
       - When `human` is given **`--role <role>`**, it writes a role-scoped entry `CodeConcernAnswer(at=chosen.at, role=chosen.role, question=chosen.question, answer=answer)`.
       - `answered()` matches a `CodeConcern(role, at, question)` by checking exact role-scoped `(at, role, question)` first, then place-scoped `(at, "", "")`. `concerns_at` live-sibling co-occurrence and the unreachable `if one.role == CHIEF:` fallback in `_code_concern_answer` are deleted. Single-copy `check --edit-copy --human`, single-role `check --answers --human`, and `collate --human` / `turn --human` after any subset of asking roles withdraws and replaces its `query` all resolve identically in any order.
       - Upserting a place-scoped `CodeConcernAnswer(at=at, answer=...)` (when `--role` is omitted) replaces all `[[code_concern]]` entries at `at` (both place-scoped and role-scoped) while leaving `[[question]]` and `[[matter_approval]]` tables untouched by type.
     - `[[matter_approval]]` -> `MatterDecision(role: str, at: str, action: str, digest: str, reason: str, answer: str)`, unique key `(role, at, action, digest, reason)`:
       - Matches `MatterApproval` on exact `(role, at, action, digest, reason)` (preserving proposal-bound invalidation whenever proposed text, move destination, or reason changes).
       - Affirmative `answer` (`_is_affirmative`) classifies the `MatterApproval` as **approved** (omitted from `pending`, clearing the fold/`check` gate immediately).
       - Non-affirmative `answer` emits `Problem(role, at, f"the human declined this matter change ({ans.answer!r}) -- withdraw it")` (rolling back folds/`check` at exit `1` `BROKEN`) and retains the item in `pending` for `human --show` with `answer: <reply>`.

2. **Flow-owned active-round prompt discovery and shared `ROLE=PATH` shard loader (`src/comment_review/flows/human.py`, `src/comment_review/flows/answers.py`, `src/comment_review/flows/proof_io.py`, `src/comment_review/commands/human.py`, `src/comment_review/commands/turn.py`)**:
   - Move the duplicated 30-line `ROLE=PATH` shard-answer loading and disjoint `slot_key` overlap check out of `commands/turn.py:116-145` and `commands/human.py:192-224` into one shared flow helper (`flows/answers.py` / `flows/proof_io.py:load_turn_answer_shards`), and rename `flows/proof_io.py:load_answers` to `load_human_ledger` so turn answers and human ledger loads no longer share homonymous names.
   - Move `_collect_queries`, `_queries_from_copy_paths`, and `_queries_from_turn_answers` out of `commands/human.py` into `flows/human.py:resolve_prompts(source, ledger) -> ResolvedPrompts(pending, approved, notes)`:
     - **Turn source** (`--sent` + `--from-answers`, with optional `--from-proof` supplying `proof.read_from` fallback only): evaluates **only** the active turn's `given` answers (`queries_in_answers(given)` + `corrections_in_answers(given, ledger)`). It never calls `queries_in_proof(proof)` when `--from-answers` is present, because `proof` represents prior *already-committed* rounds. Even when `--human` is omitted on `human --from-proof P --sent B --from-answers ... --show`, historical Stage 4 or earlier-turn `f`-place edits on `P` never appear.
     - **Copy source** (`--jacket`+`--stage` or `--from-copy`): evaluates `copies` against `ledger`, placing unwithdrawn queries (`RoleQuestion`, `CodeConcern`) plus unapproved and declined `MatterApproval`s into `pending`, and affirmatively approved `MatterApproval`s into `approved`.
     - **Recast source** (`--at` + `--recast-prose` + `--reason`): validates through `RecastRuling.read` (the single source of truth in `desk/proof/disposition.py`), so `--recast-prose ""` (whole-paragraph `f`-place drop) is accepted while non-empty whitespace-only `--reason` or `--question` is refused, and `commands/human.py` runs `expand_args` *before* validation (matching `mark.py` and `diff_mark.py`).
     - **Standalone proof source** (`--from-proof` without `--from-answers`): evaluates queries and matter edits on `proof` (`edit_copies`, `places`/`moves` turn answers, and active `RecastRuling` dispositions on `proof.places`) against `ledger`, putting affirmatively approved matter changes into `approved` rather than `pending`.
   - **`format_prompts` (`--show`) and `match_prompt` (recording)**:
     - `--show` renders `resolved.pending` (so affirmatively approved matter edits do not resurface as pending items).
     - `match_prompt` searches `resolved.pending` first; only when **zero** items in `resolved.pending` match `(at, role, question)` does it search `resolved.approved` from the active source. Thus an already-approved `f`-place edit never collides (`multiple human questions match <at>`) with a current-round query, `code concern`, or new `f`-place edit at `<at>`, while idempotent re-answering (`human --from-copy C --human H.toml --at m.py@f0 --answer no` on an approved `f0` mark when nothing else is pending at `m.py@f0`) continues to work in place.

3. **Distinct pause events and synchronized stdout/prose (`src/comment_review/desk/report.py`, `src/comment_review/flows/report.py`, `src/comment_review/flows/bus.py`, `src/comment_review/commands/check.py`, `src/comment_review/flows/transcribe.py`, `src/comment_review/flows/proof_views.py`, `src/plugin/`, `docs/the-turn.md`)**:
   - Preserve `Admission(asks=..., approvals=...)`'s existing separation through `flows/bus.py` instead of flattening `approvals` into `events.AsksTheHuman`:
     - Add `NeedsMatterApproval(role: str, at: str, prompt: str)` to `desk/report.py` (with no `answer` field, because an answered matter approval is never an exit-`5` pause event: affirmative clears, non-affirmative emits `Refused`). Include it in `Event` and `rollback()`, and count `(events.AsksTheHuman, events.NeedsMatterApproval)` toward `FoldOutcome.ASKS_THE_HUMAN` (exit `5`) in `flows/report.py:fold_outcome`.
     - `flows/report.py:event_lines` (`collate`, `turn`, `disposition`):
       - `AsksTheHuman` (unanswered): `asks the human {event.at}: {event.role} -- {event.question}; ask it, record the answer in the answers file, and send it back to {event.role}` (unchanged; `scripts/smoke_middle.ps1` assertions pass verbatim).
       - `AsksTheHuman` (answered): `answered by the human {event.at}: {event.role} -- {event.answer}; {event.role} replaces this query with its mark or answer` (unchanged).
       - `NeedsMatterApproval` (unapproved): `asks the human {event.at}: {event.role} -- {event.prompt}; ask it, record the answer in the answers file, and re-run with --human (or withdraw if declined)`.
     - `commands/check.py`:
       - Role queries (`RoleQuestion` / `CodeConcern`): keeps `_for_the_role` (`...; this is the role's part done -- hand the copy back, and the task agent asks it`) when unanswered and `answered_query_lines` when answered (preserving `smoke_middle.ps1:1295, 1780`).
       - Matter approvals (`MatterApproval`): prints `asks the human {approval.at}: {approval.role} -- {approval.question}; this is the role's part done -- hand the copy back, and the task agent asks for approval`.
     - `flows/transcribe.py:167, 302-307` and `flows/proof_views.py:59-61`: type `CopyTranscription.pending` as `tuple[HumanPrompt, ...]` (all three variants expose `.at` and `.question`, so `_render_pending` continues to work unchanged).
     - Update `SKILL.md:471-533, 616-622`, `references/reviewer-brief.md:514-520`, and `docs/the-turn.md:127-140, 492-502` to state the single unified workflow and remove the countermanding workarounds.

4. **What else must change to make Candidate 1 possible**:
   - Because `human.toml` moves from untagged `[[answer]]` tables to typed `[[question]]`, `[[code_concern]]`, and `[[matter_approval]]` tables (and `HumanLedger` replaces `tuple[HumanAnswer, ...]`), unit tests in `tests/test_human.py`, `tests/test_matter_approval.py`, `tests/test_human_command.py`, `tests/test_bus.py`, `tests/test_admission.py`, `tests/test_check_command.py`, `tests/test_collate_command.py`, and `tests/test_turn_command.py` that hand-construct `HumanAnswer(...)` tuples or raw `[[answer]]` TOML strings must update to construct `HumanLedger` / typed entries (or record via `human`). `scripts/smoke_middle.ps1` already drives `human.toml` solely through `comment-review.py human` and needs no TOML changes.
   - Update `tests/gates/test_smoke_fixture.py:1021, 1049, 1064` anti-backdoor TOML literals check to also reject raw `[[question]]`, `[[code_concern]]`, and `[[matter_approval]]` literals alongside `[[answer]]`.

### Rules, thresholds, special cases, and project-owner decisions
- **Rules / special cases added**:
  - None by heuristic; two explicit precedence rules replace existing implicit heuristics:
    1. For a `CodeConcern`, an exact role-scoped `[[code_concern]]` entry (`role == prompt.role and question == prompt.question`) takes precedence over a place-scoped `[[code_concern]]` entry (`role == ""`), while upserting without `--role` collapses all `[[code_concern]]` entries at `at` into one place-scoped entry.
    2. `match_prompt` matches against `pending` prompts first and falls back to `approved` matter prompts in the active source only when zero `pending` prompts match `(at, role, question)`.
  - Preserves existing `AFFIRMATIVE` token set (`yes`, `y`, `approve`, `approved`, `accept`, `accepted`, `ok`) and 12-hex SHA-256 proposal digest length.
- **Decisions left for the project owner**:
  1. Whether `human.toml` should replace `[[answer]]` cleanly with `[[question]]`, `[[code_concern]]`, and `[[matter_approval]]` (no legacy `[[answer]]` parser, since `human.toml` is a per-run scratch artifact authored exclusively by `comment-review.py human` under `Process: #434`).
  2. Exact stdout tail wording for `NeedsMatterApproval` in `flows/report.py` (`"ask it, record the answer in the answers file, and re-run with --human (or withdraw if declined)"`) and in `commands/check.py`.

### Next unseen case
- **Absorbed by design**:
  - A third role raising a `code concern` at `at` in a later turn after two roles settled a collapsed `code concern` at `at` (or sequential withdrawals in any subset/order across sharded copies and turn shards).
  - Multiple `f`-place edits and a `code concern` or ordinary `query` coexisting at the same `f0` address across Stage `4a`, Stage `4c`, turns, and chief `recast` (including `--recast-prose ""` dropping `f0`), or changing the wording of `MatterApproval`'s human-facing prompt text (since matching keys on structured `(role, at, action, digest, reason)`, never on formatted English prose).
- **Needs a new variant/ruling only if**: a fourth human-interaction lifecycle with a genuinely new state transition (neither role-replacement query, place-wide concern, nor proposal-bound approval gate) is introduced; adding it becomes adding a fourth sum-type arm and table rather than guarding string prefixes.

---

## Candidate 2: Discriminated Single-Table `[[answer]]` (`kind` Field) + Kind-Tagged `AsksTheHuman` + Flow-Owned Round Resolution

### How it works and how it changes the machinery

1. **Explicit `PromptKind` tag on `HumanQuery`, `HumanAnswer` (`[[answer]]`), and `AsksTheHuman` (`src/comment_review/flows/human.py`, `src/comment_review/desk/report.py`, `src/comment_review/flows/report.py`, `src/comment_review/commands/check.py`)**:
   - Keep `human.toml` as a single `[[answer]]` array-of-tables and keep `tuple[HumanAnswer, ...]` as the `--human` signature across `admit` and `bus.py`, while adding an explicit `PromptKind` `StrEnum` (`QUESTION = "question"`, `CODE_CONCERN = "code concern"`, `MATTER_APPROVAL = "matter approval"`):
     - `HumanQuery(role: str, at: str, question: str, kind: PromptKind = PromptKind.QUESTION)` (replacing `code_concern: bool`; `_approval` sets `kind=PromptKind.MATTER_APPROVAL` at construction; `_is_matter_approval` substring sniffing is deleted).
     - `HumanAnswer(role: str, at: str, question: str, answer: str, kind: PromptKind = PromptKind.QUESTION)`:
       - Serialized in `human.toml` as `[[answer]]` with five keys: `kind`, `role`, `at`, `question`, `answer`.
       - When `human` records a `CODE_CONCERN` answer **without `--role`**, it writes `kind = "code concern"`, `role = ""`, `at = chosen.at`, `question = ""` (place-scoped: `read_answers` requires non-blank `role` and `question` for `QUESTION` and `MATTER_APPROVAL`, and allows empty `role`/`question` for place-scoped `CODE_CONCERN`, keying uniqueness on `(kind, role, at, question)`).
       - `answered()` partitions `answers` strictly by `one.kind`: `QUESTION` matches exact `(QUESTION, role, at, question)`; `CODE_CONCERN` matches role-scoped `(CODE_CONCERN, role, at, question)` first, then place-scoped `(CODE_CONCERN, "", at, "")`; `_unapproved()` matches exact `(MATTER_APPROVAL, role, at, question)` (where `question` still embeds `[<12-hex>]` and `reason`). Both `concerns_at` co-occurrence matching and `one.role == CHIEF` fallback are deleted.
     - `events.AsksTheHuman(role: str, at: str, question: str, answer: str = "", is_approval: bool = False)` (or `kind` boolean/enum from `desk` leaf): `flows/bus.py` sets `is_approval=True` for `approvals`, and `flows/report.py:event_lines` + `commands/check.py` render the re-run-with-`--human` approval message when `is_approval=True` and the send-back-to-`<role>` message when `is_approval=False`.

2. **Same flow-owned active-round discovery, `--recast-prose ""` fix, and shared `ROLE=PATH` shard loader as Candidate 1**:
   - Move prompt resolution into `flows/human.py` (`--sent` + `--from-answers` evaluates only the active turn's `given` answers without calling `queries_in_proof(proof)`; already-approved `MATTER_APPROVAL`s move to `approved` rather than `pending`, with fallback in `match_query` only when `pending` has zero matches at `at`).
   - Run `expand_args` before `_validate_args` in `commands/human.py` and delegate recast validation to `RecastRuling.read` so `--recast-prose ""` works for `f`-place drops.
   - Extract shared `ROLE=PATH` shard-answer loading into `flows/` for `commands/turn.py` and `flows/human.py`, and synchronize `SKILL.md`, `references/reviewer-brief.md`, and `docs/the-turn.md`.

### Rules, thresholds, special cases, and project-owner decisions
- **Rules / special cases added**:
  - Conditional field validation inside `read_answers`: `role` and `question` must be non-blank when `kind` is `"question"` or `"matter approval"`, and must be either both empty (place-scoped) or both non-blank (role-scoped) when `kind` is `"code concern"`.
  - `MatterApproval` identity remains coupled to the exact formatted `question` string (`"approve this <name> [<12-hex>] to the file's matter: <reason>"`) rather than structured `(action, digest, reason)` fields, and `AsksTheHuman` still carries an unused `answer: str = ""` field when `is_approval=True`.
- **Decisions left for the project owner**:
  1. Whether `read_answers` requires `kind` on every `[[answer]]` row (cleanest; no fallback) or defaults an omitted `kind` strictly to `"question"` (never sniffing `question` text).
  2. Exact stdout tail wording for `is_approval=True` pause lines.

### Next unseen case
- **Absorbed**: Multi-role collapsed `code concern`s across single-copy `check` and sequential withdrawals, turn-time `f`-place prompt isolation, and empty `f`-place chief recasts work without heuristics.
- **Needs another rule if**: Any future change rewords `MatterApproval`'s English prompt template mid-run (invalidating existing `human.toml` approvals in that run because matching still compares the formatted `question` string), or if a new prompt kind needs fields that do not fit `(kind, role, at, question, answer)` -- requiring conditional nullability rules per `kind` on the flat `[[answer]]` table.

---

## Why Candidate 1 is marked as the Best Possible End Result

Candidate 1 makes every invalid combination (`MatterApproval` matched by formatted English display text, `CodeConcernAnswer` carrying an arbitrary first-matched sibling's `role`/`question`, `NeedsMatterApproval` carrying an `answer` string on a pause event) unrepresentable in Python types and in `human.toml`, rather than enforcing conditional empty-string conventions (`role = ""`, `question = ""`) inside a single flat `[[answer]]` tuple. Because `Process: #434` already restricts `human.toml` reading and writing exclusively to `comment-review.py` CLI commands (`human` and `--human` readers), there is no external hand-authored compatibility obligation forcing three distinct domain records into one `[[answer]]` table.

---

## Notes for the Coordinator (Cross-Problem Interactions)

1. **Interaction with P5 (`src/comment_review/flows/bus.py:559-563`, `src/comment_review/desk/proof/master_proof.py`)**:
   - Part `W3.4` (`C8`) sits at the seam between P4 and P5: `_on_dispositions` (`flows/bus.py:559-561`) currently passes only the single current-call `applied` list to `corrections_in_rulings` and emits the pause event (`NeedsMatterApproval` in Candidate 1 / `AsksTheHuman` in Candidate 2). Both P4 candidates keep `corrections_in_rulings(rulings, human)` accepting `Sequence[Disposition]` and include active `place.disposition` `RecastRuling`s when `flows/human.py` inspects a standalone `MasterProof` (`--from-proof`), composing cleanly with P5's fix for accumulating pre-close dispositions on `MasterProof`.
2. **Interaction with P1 and P13 (`src/comment_review/flows/transcribe.py:33, 167, 302-307`, `src/comment_review/flows/proof_views.py:24, 59-61, 156-159`)**:
   - `transcribe_copy` builds `CopyTranscription.pending` from `admission.asks` and `admission.approvals`, and `proof_views.save_copy` formats each item via `_render_pending(query)` reading `.at` and `.question`. Both candidates expose `.at` and `.question` across all prompt variants, so `transcribe.py` and `proof_views.py` require only updating the type import (`HumanPrompt` in Candidate 1; unchanged `HumanQuery` in Candidate 2) without conflicting with P1 or P13.
3. **Interaction with P22 (`src/comment_review/flows/answers.py`)**:
   - Consolidating `ROLE=PATH` shard-answer loading into `flows/answers.py` (or `flows/proof_io.py`) touches envelope loading (`returned_slots_of` / `slot_key`), disjoint from `_one_answer` composition (`flows/answers.py:330-339`) in P22.
4. **Coverage of `W3.3` / `C2` (`--recast-prose ""` deadlock on `f`-place drops)**:
   - Both candidates resolve `W3.3` (`C2`, cited in P4's `W3` and `A8` parts) by running `expand_args` before validation in `commands/human.py` and validating recast prompts through `RecastRuling.read` in `flows/human.py`, allowing `--recast-prose ""` (whole-paragraph `f`-place deletion) to be recorded in `human.toml`.
