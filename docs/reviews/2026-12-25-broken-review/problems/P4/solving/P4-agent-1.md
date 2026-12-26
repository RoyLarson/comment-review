# Solution Candidates for P4 (`P4-agent-1`)

## Impossible by Design -- Stepping Back

P4 exists because three distinct domain objects with incompatible keys and opposite lifecycles --
1. **Unsettled role question** (`query` with `shape = "human-review-necessary"`, `settles != "code concern"`): keyed by `(role, at, question)`; recording an answer keeps the round paused at exit `5` until `role` replaces its `query`;
2. **Place-collapsable code concern** (`query` with `shape = "human-review-necessary"`, `settles == "code concern"`): one human ruling settles a concrete set of `(role, question)` concerns raised together at `at`; recording an answer keeps the round paused at exit `5` for each still-unwithdrawn asking role until all replace their `query`; and
3. **Completed-proposal matter approval** (`f`-series mark, turn `Rewrite`, or chief `RecastRuling`): keyed by `(actor, at, action, proposal_digest, reason)`; the proposal is already final, so an affirmative decision clears the gate in place with no role round-trip, while a non-affirmative decision becomes a domain refusal (`Refused`, exit `1`)

-- are erased into a single untagged 4-string tuple `HumanQuery(role, at, question)` / `HumanAnswer(role, at, question, answer)` and a single `AsksTheHuman(role, at, question, answer)` report event.

To make P4 **impossible by design** rather than guarded against by heuristics:
- An `f`-place matter approval must not be representable as a role `query`, must not serialize its proposal digest inside a free-text `question` string that has to be sniffed back out via prefix matching, and must not emit an event type that carries an "answered but still paused at exit 5" state (an impossible state for matter approvals) or prints `"send it back to <role>"`.
- A collapsed `code concern` settlement must record every `(role, question)` claim it actually settled at write time, so matching never depends on which *other* roles happen to still hold live unwithdrawn queries at read time (`check --edit-copy` on one copy, or `collate`/`turn` after the first role withdraws), while never matching a brand-new `code concern` raised at the same address in a later turn or later stage.
- Pending-prompt resolution must belong to a single `flows/` owner that treats `--sent` + `--from-answers` as the active turn round (never sweeping prior-round `MasterProof` history into turn prompts) and separates settled matter approvals from pending prompts.

### Approaches Explored and Dropped

1. **Dropped: Patching `commands/human.py` to write `role = "copy-chief"` on collapsed code concerns, passing `existing` into `queries_in_proof`, and branching on `_is_matter_approval(event.question)` in `flows/report.py`.**
   - *Why dropped*: Fails on the very next unseen case. `<run-dir>/human.toml` spans the entire run (`4a`, `4c`, turns). If a collapsed concern writes `role = "copy-chief"` at `m.py@b1` and `_code_concern_answer` matches `one.role == CHIEF` by `at` alone, then after Stage `4a` (or Stage `4c` mark round) settles and withdraws its concern at `m.py@b1`, any *new* `code concern` raised at `m.py@b1` in Turn 1 or Stage `4c` silently auto-answers itself from the stale `copy-chief` row without asking the human. It also retains prose-template sniffing (`_is_matter_approval`), which misclassifies any role query whose `reason` happens to match the `"approve this ... to the file's matter: ..."` pattern and violates Criterion 4.
2. **Dropped: Seeding pending prompt stubs directly into `human.toml` during `collate` / `turn` / `disposition` exit-`5` rollbacks so `human` needs no source flags.**
   - *Why dropped*: Violates `DP4.1` (side-effect-free Unit-of-Work rollback on exit `5`, `docs/the-turn.md:483`), and fails whenever `human` is invoked right after `check` *before* `collate` or `turn` runs (`scripts/smoke_middle.ps1:1508-1529, 1849-1855`) or when `collate`/`turn`/`disposition` is first invoked without `--human` (`SKILL.md:551, 609`; `tests/test_matter_approval.py:289`).

---

## Candidate 1 (Best Possible End Result): Discriminated Prompt & Ledger Algebra (`[[question]]`, `[[code_concern]]`, `[[matter_approval]]`), Split Desk Pause Events, and Unified `flows/` Round-Prompt Resolution

### How it works and how it changes the machinery

1. **Sum-type prompt and ledger model in `src/comment_review/flows/human.py` (`DP3`, `DP9`, `D15`)**
   - Replaces `HumanQuery` and `HumanAnswer` with explicit typed variants:
     - **Active prompts (`HumanPrompt`)**:
       - `RoleQuestion(role: str, at: str, question: str)`
       - `CodeConcernPrompt(role: str, at: str, question: str)`
       - `MatterApprovalPrompt(role: str, at: str, action: str, digest: str, reason: str)` (with a pure display property `.summary` rendering `f"approve this {self.action} [{self.digest}] to the file's matter: {self.reason}"` for human display only, never parsed back).
     - **Persisted ledger (`HumanLedger` over `human.toml`)** with three variant-specific TOML arrays-of-tables, each owning an exact schema with no unused or overloaded fields:
       ```toml
       [[question]]
       role = "block-context"
       at = "store.py@b5"
       question = "whether this note belongs beside the code or at the foot is the author's call"
       answer = "keep it beside the rounding"

       [[code_concern]]
       at = "m.py@b1"
       answer = "add a TODO"
       asked = [
         { role = "block-context", question = "branch A is unreachable" },
         { role = "function-context", question = "helper duplicates guard" },
       ]

       [[matter_approval]]
       role = "ownership-context"
       at = "alpha.py@f0"
       action = "patch"
       digest = "4b9c8e12a0f3"
       reason = "isolate sys.path from user site packages"
       answer = "approve"
       ```
   - **Exact structural matching and deletion of compensating heuristics**:
     - `RoleQuestion` matches `HumanLedger.questions` strictly by `(role, at, question)`.
     - `CodeConcernPrompt` matches `HumanLedger.code_concerns` strictly by `entry.at == prompt.at and ConcernClaim(prompt.role, prompt.question) in entry.asked`. Whether `human` recorded a single-role concern (with or without `--role`) or collapsed N sibling roles at `at`, every covered `(role, question)` claim is persisted in `asked`. Single-copy `check --edit-copy` / `check --answers` and `collate` / `turn` after partial withdrawals resolve in $O(1)$ without inspecting live sibling queries.
     - `MatterApprovalPrompt` matches `HumanLedger.matter_approvals` strictly by `(role, at, action, digest, reason)`. Affirmative answers (`AFFIRMATIVE`) clear the prompt; non-affirmative answers produce `Problem(role, at, f"the human declined this matter change ({entry.answer!r}) -- withdraw it")`.
     - Deletes `_MATTER_PREFIX` / `_MATTER_CLAUSE` parsing (`_is_matter_approval`), `_code_concern_answer`, `concerns_at`, `non_concern_keys`, `by_at`, and the unreachable `if one.role == CHIEF:` fallback in `_code_concern_answer` and `upsert_answer`.
   - **Terminology disambiguation (`VG3`, `I5`)**:
     - Renames `flows/human.py:read_answers` -> `read_human_ledger` (`format_human_ledger`) and `flows/proof_io.py:load_answers` -> `load_human_ledger` (updating `commands/report.py:human_answers` -> `human_ledger`), ending the homonym collision with `desk.proof.answer.read_answers`.

2. **Split pause events and lifecycle-accurate stdout (`src/comment_review/desk/report.py`, `flows/report.py`, `flows/bus.py`, `commands/check.py`)**
   - `desk/report.py` keeps `AsksTheHuman(role, at, question, answer="")` exclusively for unsettled role queries (`RoleQuestion` / `CodeConcernPrompt`) and adds `AsksMatterApproval(role: str, at: str, action: str, digest: str, reason: str)` (with **no `answer` field**, making an answered-yet-paused matter approval unrepresentable).
   - `flows/verify.py:Admission` already separates `asks` and `approvals` (`D15`); `flows/bus.py` (`_on_copies`, `_on_answers`, `_on_dispositions`) now preserves that split, emitting `AsksTheHuman` for `asks` and `AsksMatterApproval` for `approvals`.
   - `flows/report.py`:
     - `fold_outcome` returns `FoldOutcome.ASKS_THE_HUMAN` when `out` contains `AsksTheHuman` or `AsksMatterApproval` (and no `Refused`).
     - `event_lines` keeps exact `AsksTheHuman` lines (`asks the human <at>: <role> -- <question>; ask it, record the answer in the answers file, and send it back to <role>` and `answered by the human <at>: <role> -- <answer>; <role> replaces this query with its mark or answer`) and renders `AsksMatterApproval` as:
       `asks the human <at>: <role> -- approve this <action> [<digest>] to the file's matter: <reason>; ask it, record the answer in the answers file, and re-run with --human`
   - `commands/check.py`:
     - Keeps exact role-query lines (`this is the role's part done -- hand the copy back, and the task agent asks it` and `answered_query_lines`).
     - Renders pending `MatterApprovalPrompt`s with `asks the human <at>: <role> -- <summary>; this is the role's part done -- hand the copy back, and the task agent asks for approval`.

3. **Flow-owned round prompt resolution & shared shard-answer loader (`src/comment_review/flows/proof_io.py`, `flows/human.py`, `commands/human.py`, `commands/turn.py`)**
   - Adds a single `load_turn_answers(specs: Sequence[str])` helper in `flows/proof_io.py` that parses `ROLE=PATH`, loads JSON via `load_value`, validates envelopes via `returned_slots_of`, and checks disjoint answered `slot_key`s across shards -- shared by `commands/turn.py` and `flows/human.py` (eliminating `I5`'s 30-line duplication).
   - Moves all prompt collection and ledger filtering out of `commands/human.py` into `flows/human.py:resolve_round_prompts(source, ledger) -> ResolvedPrompts(pending, settled_approvals, notes)`:
     - **Turn source (`from_answers` given)**: inspects only the current turn's `given` answers (`queries_in_answers(given)` + `corrections_in_answers(given, ledger)`). When `--from-proof` is also passed alongside `--sent`/`--from-answers` (as in `SKILL.md:495` and `smoke_middle.ps1:1850`), `proof` is used solely to supply fallback `proof.read_from` -- never sweeping `proof.edit_copies` or earlier turns into the current turn's prompts.
     - **Copy source (`jacket`+`stage` or `from_copy`)**: inspects `queries_in_copies(copies)` + `corrections_to_matter(copies, ledger)`.
     - **Standalone proof source (`from_proof` without `from_answers`)**: inspects `proof.edit_copies`, `proof`'s recorded turn `answers`, and `[p.disposition for p in proof.places if p.disposition is not None]`, filtered through `ledger`.
     - **Recast source (`recast_prose` + `reason` at `at`)**: constructs `MatterApprovalPrompt(CHIEF, at, RecastRuling.name, digest, reason)` (note: uses `RecastRuling.name`, never a double-quoted ruling literal, complying with `test_tables_name_the_rows.py`) and checks `ledger`.
     - Across every source, `MatterApprovalPrompt`s affirmatively approved in `ledger` land in `settled_approvals`, **not** `pending`:
       - `--show` renders `pending` only (printing `"no pending human questions"` when only settled approvals exist; declined matter approvals remain in `pending` for `--show` with `answer: no` because they still block the fold).
       - `match_prompts` searches `pending` first (with optional `--role`, `--question`, and optional `--kind question|code-concern|matter-approval` filters). If `len(matches) > 1` and all matches are `CodeConcernPrompt`s (with `--role` omitted), all matched `(role, question)` claims collapse into one `CodeConcernDecision`. Only when `0` items in `pending` match at `at` does `match_prompts` check current-round `settled_approvals` so idempotent CLI re-answering (e.g. changing an approved `f0` answer from `"yes"` to `"no"` on `--from-copy`) still works while never colliding with any pending prompt!
   - `commands/human.py` becomes a thin CLI adapter (~90 lines) that expands `@path` arguments before value checks, calls `flows/human.py`, and maps outcomes to exit codes.

4. **Synchronized instructions and documentation (`src/plugin/skills/comment-review/SKILL.md`, `references/reviewer-brief.md`, `docs/the-turn.md`)**
   - `SKILL.md:471-531, 616-622`: aligns with the new matter-approval stdout (`re-run with --human`), removing the countermanding `"so do not send it back to the role"` workaround and the `"into one entry under the first matching asking role"` apology.
   - `references/reviewer-brief.md:514-520`: removes the unreachable `"naming copy-chief"` workaround, stating cleanly that the task agent hands the role the `[[question]]` or `[[code_concern]]` decision covering its role and question at `at`.
   - `docs/the-turn.md:127-140, 495-497`: adds the `AsksMatterApproval` row beside `AsksTheHuman` in the console-event table.

### Rules, thresholds, special cases added, and decisions left for the project owner

- **Rules / special cases added**:
  - None heuristic; two explicit domain rules replace existing heuristics:
    1. When `--sent` and `--from-answers` are supplied to `human`, `--from-proof` (if also supplied) provides only `proof.read_from` context rather than unioning historical proof rounds with current turn answers.
    2. `match_prompts` resolves against `pending` prompts first, consulting current-source `settled_approvals` only when zero `pending` prompts exist at `at` (preserving idempotent `"yes" -> "no"` updates without collision).
  - Upsert rule on `[[code_concern]]`: recording a `CodeConcernDecision` covering `claims` removes those `claims` from any prior `[[code_concern]]` at `at` (dropping the prior table if its remaining `asked` becomes empty) and writes the updated table, enforcing uniqueness of `(role, at, question)` across all `[[code_concern]]` tables.
- **Decisions left for the project owner**:
  1. **`human.toml` table schema (`Process: #198` refinement)**: Whether `human.toml` should move from a single `[[answer]]` array-of-tables to three variant-specific arrays (`[[question]]`, `[[code_concern]]`, `[[matter_approval]]`) as in Candidate 1, or keep a single `[[answer]]` array with an explicit `kind` tag and per-role expansion as in Candidate 2.
  2. **Optional `--kind` disambiguation flag on `human`**: Whether to expose `--kind question|code-concern|matter-approval` on `commands/human.py` (alongside `--role` and `--question`) for the case where multiple roles raise a `code concern` at an `f` place while another role simultaneously holds an *unapproved* `f`-place matter edit there.

### What happens with the next case nobody has seen?

- **Unseen case 1 -- New `code concern` at the same address in a later turn or downstream stage (`4a` -> `4c`)**: Absorbed by design. Because `<run-dir>/human.toml` persists across the whole run and `[[code_concern]]` binds `asked = [{role, question}, ...]`, Stage `4a`'s settled concern at `mod.py@b1` never auto-answers a different `code concern` raised at `mod.py@b1` in Turn 1 or Stage `4c`.
- **Unseen case 2 -- A role files an ordinary `human-review-necessary` query whose `reason` starts with `"approve this ... to the file's matter: ..."`**: Absorbed by design. Item kind is carried by sum-type variant and TOML table (`[[question]]` vs `[[matter_approval]]`), never reconstructed from string prefixes.
- **Unseen case 3 -- Simultaneous unapproved `f0` matter change by Role A + two sibling `code concern`s by Roles B and C at `mod.py@f0`**:
  - If Role A's matter change is approved first, it moves to `settled_approvals` and Roles B+C collapse without flags.
  - If Roles B+C are answered *before* Role A's matter change is answered: with `--kind code-concern` (if included), Roles B+C collapse directly in one call; without `--kind`, `match_prompts` refuses ambiguity cleanly and requires approving Role A (`--role <Role A>`) first (no silent mis-recording either way).
- **Unseen case 4 -- Late/sequential shard copy inspection**: If `human` is run over all returned stage copies (`--jacket/--stage`), all sibling concerns collapse into `asked`; if a new copy later adds a concern the human has not yet seen, its `(role, question)` is absent from `asked`, forcing it to be shown to the human rather than silently inheriting an answer to a question the human never read.

---

## Candidate 2: Single `[[answer]]` Table with Explicit `kind` Discriminator and Per-Role Stamping on Collapsed `code concern`s

### How it works and how it changes the machinery

- Keeps **all** of Candidate 1's flow, event, stdout, and layering architecture -- `RoleQuestion` / `CodeConcernPrompt` / `MatterApprovalPrompt` in memory, `AsksTheHuman` vs `AsksMatterApproval` in `desk/report.py` and `flows/report.py`, shared `load_turn_answers` in `flows/proof_io.py`, flow-owned `resolve_round_prompts` separating `pending` from `settled_approvals`, thin `commands/human.py`, and synchronized `SKILL.md` / `reviewer-brief.md` / `docs/the-turn.md` -- **except** for the persisted `human.toml` wire format:
- Preserves `Process: #198`'s single `[[answer]]` array-of-tables ("one `[[answer]]` table per query, naming the role that asked") by adding an explicit `kind` field (`"question"` | `"code_concern"` | `"matter_approval"`):
  - For `kind = "question"` and `kind = "code_concern"`: carries `kind`, `role`, `at`, `question`, `answer`.
  - For `kind = "matter_approval"`: carries `kind`, `role`, `at`, `action`, `digest`, `reason`, `answer` (no fake `question` string).
- When `human` is called without `--role` at `--at` and matches $N \ge 1$ pending `CodeConcernPrompt`s, `flows/human.py` fans out at write time, upserting **one `kind = "code_concern"` `[[answer]]` row per matched asking role** (`(role_i, at, question_i, answer)`), and prints all settled roles (`recorded answer for block-context, function-context at m.py@b1 (code concern)`).
- Every read-time lookup in `flows/human.py` becomes a uniform $O(1)$ exact-key lookup per role:
  - `( "question", role, at, question )`
  - `( "code_concern", role, at, question )`
  - `( "matter_approval", role, at, action, digest, reason )`
  Because every asking sibling role has its own exact `[[answer]]` row in `human.toml`, single-copy `check --human` and sequential sibling withdrawals in `collate --human` / `turn --human` work trivially by exact match, and every reviewer handed `human.toml` finds an `[[answer]]` section naming its own `role` and its own `question`.

### Rules, thresholds, special cases added, and decisions left for the project owner

- **Rules / special cases added**:
  - `read_answers` validates `[[answer]]` fields conditionally on `kind`: `question` and `code_concern` require `(role, at, question, answer)`; `matter_approval` requires `(role, at, action, digest, reason, answer)`.
  - Write-time fan-out rule: omitting `--role` when matching multiple `CodeConcernPrompt`s at `at` stamps one `[[answer]]` row per matched prompt rather than one shared table.
- **Decisions left for the project owner**:
  1. Confirming `kind` (and `action`/`digest`/`reason` for `matter_approval`) on `[[answer]]` under `Process: #198`.
  2. Whether to include optional `--kind` on `commands/human.py` (same as Candidate 1).

### What happens with the next case nobody has seen?

- Absorbs unseen cases 1, 2, 3, and 4 identically to Candidate 1 (a new `code concern` in a later turn/stage has a new `(role, at, question)` key so it never falsely auto-answers; role queries with `"approve this ..."` text have `kind = "question"` so they never collide with `kind = "matter_approval"`).
- **One behavioral difference from Candidate 1 on mid-withdrawal answer revision**: Suppose Roles A and B raise a `code concern` at `m.py@b1`, `human` stamps `"add a TODO"` onto both A and B, Role A withdraws its query and files its `TODO:`, and *then* the task agent re-runs `human --at m.py@b1 --answer "not a concern"` without `--role` while only Role B still holds a query. Candidate 2 updates only still-live Role B's `[[answer]]` row (leaving Role A's historical row showing `"add a TODO"`, which Role A already acted on), whereas Candidate 1 updates or splits the group `[[code_concern]]` table.
- *Why Candidate 1 is ranked slightly above Candidate 2 as best end result*: Candidate 1 avoids variant-dependent conditional fields inside one overloaded `[[answer]]` table, stops calling an author's `f`-place matter sign-off an `[[answer]]`, and represents one collapsed human ruling as one table (`1` decision -> `N` claims) without duplicating answer text.

---

## Candidate 3: Lifecycle-Split CLI Subcommands (`human show`, `human answer`, `human approve`) Over Candidate 1's Discriminated Ledger & Events

### How it works and how it changes the machinery

- Builds on Candidate 1's full domain separation (`HumanPrompt` sum type, `[[question]]` / `[[code_concern]]` / `[[matter_approval]]` ledger tables in `human.toml`, `AsksTheHuman` vs `AsksMatterApproval` events, shared `load_turn_answers` in `flows/proof_io.py`, and flow-owned `resolve_round_prompts`), and extends that separation all the way to the CLI command grammar in `src/comment_review/commands/human.py` using `argparse` subparsers (matching `stage open|close` and `addresses find|resolve`, which `tests/gates/test_skill_commands.py:168-177` already supports):
  1. `comment-review.py human show (--jacket J --stage S | --from-copy C... | --from-proof P | --sent B --from-answers ROLE=A...) [--human H.toml]`
  2. `comment-review.py human answer --human H.toml --at ADDR --answer TEXT_OR_AT_PATH (--jacket J --stage S | --from-copy C... | --sent B --from-answers ROLE=A... [--from-proof P]) [--role ROLE] [--question TEXT_OR_AT_PATH]`
     - Scoped strictly to unsettled role queries (`RoleQuestion` and `CodeConcernPrompt`). Takes no `--recast-prose` or `--reason`. Never considers `MatterApprovalPrompt`s (neither pending nor settled), making cross-kind collision at an `f` place impossible even when an unapproved `f0` matter change and a multi-role `f0` code concern are simultaneously pending.
  3. `comment-review.py human approve --human H.toml --at F_ADDR --answer TEXT_OR_AT_PATH (--jacket J --stage S | --from-copy C... | --sent B --from-answers ROLE=A... [--from-proof P] | --recast-prose TEXT_OR_AT_PATH --reason TEXT_OR_AT_PATH) [--role ROLE] [--question TEXT_OR_AT_PATH]`
     - Scoped strictly to `MatterApprovalPrompt`s on `f` places. `--recast-prose` and `--reason` live exclusively here.
- Updates `SKILL.md` (`lines 488-505, 619`), `scripts/smoke_middle.ps1` (`lines 1509, 1526, 1850, 2388`), and `tests/test_human_command.py` to invoke `human show`, `human answer`, and `human approve`.
- Also updates `AsksTheHuman` and `AsksMatterApproval` stdout lines to name the exact subcommand that continues each pause (`record the answer with 'human answer', and send it back to <role>` vs `record the decision with 'human approve', and re-run with --human`, aligning with `Process: #286`).

### Rules, thresholds, special cases added, and decisions left for the project owner

- **Rules / special cases added**:
  - Zero cross-kind disambiguation rules needed: `human answer` only ever sees role queries/code concerns, and `human approve` only ever sees `f`-place matter approvals, eliminating `_validate_args`'s ad-hoc cross-flag matrix (`commands/human.py:125-153`).
- **Decisions left for the project owner**:
  1. Replacing flat `human --show` / `human --answer ...` flags with subcommands `human show` / `human answer` / `human approve` across `commands/human.py`, `SKILL.md` (`agents` lane), and `scripts/smoke_middle.ps1` (`systems` lane).
  2. The `human.toml` multi-table schema from Candidate 1.

### What happens with the next case nobody has seen?

- Absorbs **all** unseen cases -- including Unseen Case 3 (simultaneous *unapproved* `f0` matter change by Role A + two sibling `code concern`s by Roles B and C at `mod.py@f0`) with zero extra flags and in either order, because `human answer --at mod.py@f0` and `human approve --at mod.py@f0` operate on disjoint prompt namespaces by construction.
- *Trade-off vs Candidate 1*: Candidate 3 makes the CLI grammar itself impossible to cross-wire between queries and matter approvals, at the cost of changing existing `human` CLI invocations in `SKILL.md` and `scripts/smoke_middle.ps1` (crossing `backend`, `agents`, and `systems` lanes rather than keeping `smoke_middle.ps1`'s existing `human` command lines valid as in Candidate 1). If cross-lane CLI reshaping is in scope for this branch finish, Candidate 3 is the cleanest extension of Candidate 1; if preserving the existing `human` flag surface is preferred, Candidate 1 (with optional `--kind`) achieves the full domain and lifecycle separation without breaking existing `human` invocations.

---

## Interaction Notes Across Chosen and Adjacent Problems

1. **Interaction with `P5` (`src/comment_review/flows/bus.py:559-563` and `flows/human.py:171-185`)**:
   - `_on_dispositions` in `flows/bus.py:559` calls `corrections_in_rulings(..., message.human)`. P4 changes the pending items returned by `corrections_in_rulings` from `HumanQuery` (`AsksTheHuman`) to `MatterApprovalPrompt` (`AsksMatterApproval`) over `HumanLedger`; `P5` changes the first argument from per-call `applied` to all active `Disposition` rulings on `places`. The two changes are orthogonal and compose cleanly when `corrections_in_rulings` accepts `Sequence[Disposition]` and `HumanLedger`. In addition, P4's standalone `--from-proof` prompt resolver in `flows/human.py` should read `[p.disposition for p in proof.places if p.disposition is not None]` so unclosed intermediate `ruling<k>.json` proofs from `P5` also surface pending `f`-place `RecastRuling` approvals.
2. **Interaction with `P1` and `P13` (`src/comment_review/flows/transcribe.py:167, 302-307` and `flows/proof_views.py:59-62, 156-159`)**:
   - `CopyTranscription.pending` (used by `proof --copy` when a reviewer previews an uncollated `EditCopy`) currently holds `tuple[HumanQuery, ...]` rendered into `<rel>.diff` by `proof_views._render_pending`. Updating `CopyTranscription.pending` to `tuple[HumanPrompt, ...]` and reading `.at` plus display text in `_render_pending` touches `transcribe.py` and `proof_views.py` trivially without conflicting with `P1` (closed chief copies hold no pending human prompts) or `P13` (view directory layout).
3. **Interaction with adjacent `C2` (`src/comment_review/commands/human.py:300-315`)**:
   - Moving `expand_args` ahead of value validation and delegating recast-approval construction to `flows/human.py` touches `commands/human.py:300-315`, where `not value.strip()` currently rejects `--recast-prose ""` (preventing human approval of an `f`-place paragraph deletion via chief `recast --prose ""`). Note for coordinator: check `value == ""` vs whitespace-only `value` if `C2` is being coordinated alongside `commands/human.py` edits.
4. **Gate reminder (`tests/gates/test_tables_name_the_rows.py`)**:
   - `test_tables_name_the_rows.py:30-33` regex-matches double-quoted `"taken_in"`, `"recast"`, `"stet"`, `"hold"`, and `"withdraw"` anywhere (including comments and docstrings) in `.py` files outside `TABLES`. Any code or docstring in `desk/report.py`, `flows/human.py`, `flows/report.py`, or `commands/human.py` must continue referencing `RecastRuling.name` rather than double-quoting ruling names.
