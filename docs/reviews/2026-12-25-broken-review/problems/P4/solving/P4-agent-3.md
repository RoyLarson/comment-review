# P4 Solution Candidates (`P4-agent-3`)

## Stepping Back: Impossible by Design

`P4` arises because three distinct domain concepts with incompatible lifecycles and matching scopes are packed into one untagged record in memory (`HumanQuery(role, at, question, code_concern)`) and on disk (`HumanAnswer(role, at, question, answer)` in `human.toml`), one untagged pause event (`desk.report.AsksTheHuman`), and one un-scoped CLI collector (`commands/human.py:_collect_queries`):

1. **Ordinary role question** (`QueryMark` / `QueryAnswer`, `shape == "human-review-necessary"`, `settles != "code concern"`): per-`(role, at, question)` scope; remains an exit-`5` blocker after being answered until `<role>` withdraws and replaces its `query`.
2. **Code concern** (`QueryMark` / `QueryAnswer`, `shape == "human-review-necessary"`, `settles == "code concern"`): collapsible across sibling roles at `at` when answered without `--role`; remains an exit-`5` blocker for each asking role until that role withdraws and replaces its `query`.
3. **Matter approval** (proposing `Mark`, turn `Rewrite`, or chief `RecastRuling` touching an `f` place): proposal-bound `(role, at, action, digest, reason)` gate on an already-filed edit; clears in place on an affirmative response (zero role replacement) and turns into an exit-`1` `Problem` refusal on any non-affirmative response.

To make `P4` impossible by design rather than guarded by string-prefix checks (`_is_matter_approval`) and live-query co-occurrence heuristics (`concerns_at`):
- Distinct domain concepts must have **distinct types in memory and distinct schemas on disk**, so free-text `reason`s can never be misread as matter approvals and matter approvals can never carry a post-answer `"replaces this query"` transition.
- A collapsed `code concern` decision must **persist the exact `(role, question)` claims it settled** at record time, so matching never depends on whether sibling queries are still unwithdrawn or present in the current single-copy `check` call, and never acts as an open-ended wildcard for future code concerns at that address.
- Pause events for **unsettled role queries** and **unapproved matter proposals** must be distinct event types in `desk/report.py`, so a matter approval structurally cannot render `"send it back to <role>"`.
- Stage 5 prompt resolution must belong to `flows/` per active round (`CopiesSource`, `TurnSource`, `ProofSource`, `RecastSource`), where settled (affirmatively approved) matter proposals are partitioned out of pending prompts rather than re-emitted with `human=()`.

### Explored and Dropped Approaches

- **Dropped -- Adding a `kind` tag to `HumanAnswer` and matching `code_concern` by `(at, kind == "code_concern")` alone (or writing `role = "copy-chief"` at `at`)**: `<run-dir>/human.toml` persists across turns and across stages (`4a -> 4c -> 6`). An unbound `(at, kind == "code_concern")` wildcard satisfies single-copy `check` and sequential withdrawals, but once Round 0's (or Stage `4a`'s) concern at `m.py@b1` is withdrawn, a brand-new `code concern` raised at `m.py@b1` in Turn 1 (or Stage `4c`) silently matches the old answer without ever pausing to ask the human.
- **Dropped -- Chief-only `code concern` settlement skipping role replacement (`Process: #269` without multi-address chief capability)**: Tested against `smoke_middle.ps1:1497-1558` and `MasterProof`: answering `"add a TODO"` to a concern on a docstring (`fib.py@a1`) requires both editing `fib.py@a1` and adding a `TODO:` mark at an untouched body interval/margin (`global CALLS`), which `disposition` on `MasterProof` cannot create because `MasterProof.places` holds only places touched by `EditCopy` marks. It would also violate Criterion 1 (`check --human` and sequential role withdrawals).
- **Dropped -- Fixing `C6` only by skipping `queries_in_proof` when `--from-answers` is passed while keeping `human=()` in `queries_in_copies_and_matter` and `queries_in_proof`**: Leaves intra-stage collisions intact whenever one role's `f0` matter edit is already approved in `human.toml` while another role has an unanswered `query` or `code concern` at `f0` in `--jacket/--stage`, `--from-copy`, or standalone `--from-proof`.

---

## Candidate 1 (Best Possible End Result): Typed Discriminated Prompt & TOML Ledger (`[[question]]`, `[[code_concern]]`, `[[matter_approval]]`), Typed Pause Events, and Flow-Owned Round Resolution

### How it works and how it changes the machinery

1. **Polymorphic prompt and ledger records in `src/comment_review/flows/human.py` (matching `DP3`'s frozen-dataclass classifier idiom in `desk/proof/{mark,answer,disposition}.py`)**:
   - Replace `HumanQuery` with a 3-variant union `HumanPrompt = RoleQuestion | CodeConcern | MatterProposal`:
     - `RoleQuestion(role: str, at: str, question: str)`
     - `CodeConcern(role: str, at: str, question: str)`
     - `MatterProposal(role: str, at: str, action: str, digest: str, reason: str)` -- `action` is `f"{mark.instruction}{to}"`, `answer.name`, or `RecastRuling.name`; `digest` is `sha_of(text)[:12]`. Exposes a one-way formatting property `prompt_text`; nothing ever parses `prompt_text` back.
   - Replace `HumanAnswer` and untagged `[[answer]]` rows with `HumanLedger` containing three typed tuple collections persisted as separate TOML arrays of tables in `human.toml`:
     - `[[question]]` -> `QuestionRecord(role: str, at: str, question: str, answer: str)`, unique key `(role, at, question)`.
     - `[[code_concern]]` -> `CodeConcernRecord(at: str, answer: str, claims: tuple[ConcernClaim, ...])` where `ConcernClaim(role: str, question: str)` is serialized as `claims = [{ role = "...", question = "..." }, ...]`, with uniqueness enforced across `(at, claim.role, claim.question)`.
     - `[[matter_approval]]` -> `MatterRecord(role: str, at: str, action: str, digest: str, reason: str, answer: str)`, unique key `(role, at, action, digest, reason)`.
   - Delete `_MATTER_PREFIX`, `_MATTER_CLAUSE`, `_is_matter_approval`, `_code_concern_answer`, `concerns_at`, `by_at`, and every `one.role == CHIEF` fallback in `flows/human.py`.

2. **Lifecycle-specific pause events in `desk/report.py`, `flows/bus.py`, `flows/report.py`, and `commands/check.py`**:
   - Add `AwaitsMatterApproval(NamedTuple)` (`role: str`, `at: str`, `prompt: str`) alongside `AsksTheHuman` in `src/comment_review/desk/report.py`.
   - `AwaitsMatterApproval` renders `asks the human {event.at}: {event.role} -- {event.prompt}; ask it, record the answer in the answers file, and re-run with --human`.

3. **Flow-owned round prompt resolution and shared turn-answer loading (`flows/human.py`, `flows/answers.py`, `flows/proof_io.py`, `commands/human.py`, `commands/turn.py`, `commands/check.py`, `flows/diff_mark.py`)**:
   - Move source resolution out of `commands/human.py:_collect_queries` into `flows/human.py:resolve_prompt_source(...)` over explicit round sources (`StageCopiesSource`, `TurnAnswersSource`, `ProofSource`, `RecastSource`).
   - Add optional `--kind {question,code-concern,matter-approval}` on `commands/human.py`.
   - Synchronize `SKILL.md`, `references/reviewer-brief.md`, and `docs/the-turn.md`.

### Rules, thresholds, special cases added, and decisions left for the project owner

- **Rules/special cases added**: None heuristic; replaces string-prefix detection and live-query set heuristics with three record types and one two-tier lookup rule in `match_prompt` (active unsettled prompts first; settled matter approvals second for idempotent updates).
- **Decisions left for the project owner**:
  1. **TOML table naming in `human.toml`**: `[[question]]`, `[[code_concern]]`, `[[matter_approval]]` (Candidate 1) vs `[[answer]]` with required `kind` (Candidate 2).
  2. **Exact stdout wording for `AwaitsMatterApproval`**.

### What happens with the next case nobody has seen

- **Absorbed by design**: Free-text `reason`s starting with `"approve this "`; code concerns + `f0` license edits coexisting at `mod.py@f0`; Role A withdrawing first followed by single-copy `check` on Role B and a brand-new Turn-1 `code concern` by Role C; and chief `recast --prose ""` drops.

---

## Candidate 2: Tagged `[[answer]]` Ledger with Record-Time Per-Role Claim Fan-Out

Uses `[[answer]]` with required `kind = "question" | "code_concern" | "matter_approval"` and expands collapsed `code concern`s at record time into one `[[answer]]` row per matched asking `(role, at, question)`.

---

## Candidate 3 (Reaches Beyond Current Rollback Rule): Pause-Seeded Pending Docket in `human.toml`

Seeds/refreshes pending prompt entries (`status = "pending"`, `answer = ""`) in `human.toml` whenever a command is given `--human <path>` and pauses at exit `5`, allowing `human` to run without re-specifying round source flags.

---

## Notes on Interactions with Other Chosen Problems

- **Interaction with `P5`**: `_on_dispositions` passes all active `Disposition`s across `places` to `flows/human.py`'s ruling-matter evaluator, and `ProofSource` (`human --from-proof`) discovers unsettled `RecastRuling`s stored on `proof.places[*].disposition`.
- **Interaction with `P1` and `P13`**: `CopyTranscription.pending` holds `tuple[HumanPrompt, ...]`.
