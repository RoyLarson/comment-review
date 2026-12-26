# Vocabulary discovery

- Run record: `docs/reviews/2026-12-25-broken-review/run-record.md`
- Target: `feat/0.2.4-what-a-reviewer-is-handed` against `main` (`5afe179bd51b2cf3485199da45d6b4b7c7838fb8..923af987166d2706cc0c8d83cb93727d299ed5eb`), centered on the 0.2.4 restoration range (`da4473d95aad0d5abf9b23f32a0e93685ba8bb4b..923af987166d2706cc0c8d83cb93727d299ed5eb`)
- Revision: `923af987166d2706cc0c8d83cb93727d299ed5eb` (working tree unmodified)
- Scope: `src/comment_review/`, `src/comment-review.py`, `src/plugin/`, `scripts/`, `tests/` (with gate focus on `tests/gates/`), and governing requirements in `docs/`, `AGENTS.md`, `GEMINI.md`, and `.claude/rules/`.

---

## 1. Glossary

Explicit definitions are marked `[explicit]`; meanings observed from code, CLI interfaces, wire payloads, or usage without a standalone definition are marked `[inferred]`. Each meaning links to its competing-meaning group (`VG1`..`VG16`) where overlap, divergence, or missing distinctions occur.

### `proof` / `master proof` / `closed proof` / `set proof` / `PROOF ROOT` / `PROOF DIR` (`VG1`)

- `M-PROOF-1` `[explicit]` **Set proof pages directory**: Pages as set by the compositor onto file copies, pulled to be judged by a reviewer, copy chief, proofreader, or author (`src/comment_review/references/vocabulary.toml:90`; `src/plugin/skills/comment-review/SKILL.md:110`). Instantiated across four distinct directory shapes:
  - `<run-dir>/proof`: full-run Stage 7a replay output containing only changed pages, `imprimatur.json`, and `.diff`/`.diff3` views (`SKILL.md:714`; `src/comment_review/flows/stage.py:1017-1021`).
  - `<run-dir>/proof_<stage>/`: per-stage set pages, `imprimatur.json`, and cumulative `.diff`/`.diff3` views built by `stage close --chief` (`src/comment_review/flows/stage.py:864-898`; `SKILL.md:678`).
  - `<run-dir>/accepted`: selectively approved (`proof --jacket --only`) set pages passed as `PROOF DIR` to Stage 8 (`src/plugin/skills/comment-review/references/write.md:18-19,53`).
  - `<FREEFORM DIR>/proof` or `<scratch-dir>/proof`: single-role draft pages set by `proof --copy` (`src/plugin/skills/comment-review/references/reviewer-brief.md:487`; `src/plugin/skills/comment-review/references/compact.md:62`).
- `M-PROOF-2` `[explicit]` **Stage source tree (`PROOF ROOT` / `proof root`)**: The full repository tree against which a dispatched stage resolves file reads, `addresses find`, `mark`, `diff_mark`, `check`, and `proof --copy` (`reviewer-brief.md:29-32`; `flows/stage.py:629-630`). At Stage `4a`, `PROOF ROOT` equals `ORIGINAL ROOT` (`<repo>`, the untouched checkout with zero set pages and zero `.diff`/`.diff3` files); at later stages (`4c`, `6`), it is `<run-dir>/root<stage>`, a full git worktree with `<run-dir>/manuscript/`, prior closed chief copies, `.diff`/`.diff3` views, and `<run-dir>/freeform/draft/` overlaid (`flows/stage.py:247-260,323-350`).
- `M-PROOF-3` `[explicit]` **`MasterProof` container (`master_proof`, `--proof`, `--proof-out`, `--from-proof`, `<closed-proof>`)**: The middle's fold state JSON holding `edit_copies`, `places`, `moves`, `page_readings`, `page_shas`, `dispatched`, `returned`, and `downstream_readers` (`vocabulary.toml:98`; `src/comment_review/desk/proof/master_proof.py:22-58`). Shortened to `proof` in CLI flags (`commands/collate.py:72`; `commands/turn.py:73,87`; `commands/disposition.py:58,61`; `commands/human.py:87`), loader helpers (`flows/proof_io.py:105,125,211`), console messages (`commands/disposition.py:211,214`), and skill placeholders (`SKILL.md:456-458,603-604` `<last proof>`, `<closed-proof>`).
- `M-PROOF-4` `[inferred]` **Jacket `Closed.proof` reference (`stages.<stage>.closed.proof`, `"closed proof"`)**: The relative path and `sha256` stored in `jacket.json` when `stage close` completes (`src/comment_review/flows/jacket.py:82-92,144,228-237`). Before 0.2.4 (`Process: #184`), this pointed to a closed `MasterProof`; after 0.2.4 (`Process: #435`), `stage close --chief` stores `<stage>_chief.json` (`EditCopy(role="copy-chief")`) in `Closed.proof` (`flows/stage.py:285-308,898`), while `flows/jacket.py:19-20,83-88`, `flows/stage.py:48-55,155,214,651,922-946`, and `docs/the-turn.md:570-614` still call this field and file `"closed proof"`.
- `M-PROOF-5` `[explicit]` **`proof` CLI subcommand (`Command.PROOF`)**: The console command (`src/comment_review/commands/proof.py:1-28`; `src/comment_review/__main__.py:41`) that transcribes either a jacket's closed chief copies (`--jacket`) or one role's edit copy (`--copy`) into an in-memory `Docket` and pulls drafted pages into `--out`.
- `M-PROOF-6` `[inferred]` **`desk.proof` Python subpackage**: Package namespace (`src/comment_review/desk/proof/`) containing all middle domain records (`Mark`, `Sheet`, `EditCopy`, `MasterProof`, `Place`, `Move`, `State`, `Answer`, `Disposition`, `Source`).

### `diff_mark` / `diff-mark` / `DiffMark` / `Answer` (`VG2`)

- `M-DIFFMARK-1` `[explicit]` **`Answer` domain record (retired `DiffMark` noun)**: One role's typed turn response to a batch `Slot` (`HoldAnswer`, `WithdrawAnswer`, `CorrectAnswer`, `PatchAnswer`, `CleanAnswer`, `QueryAnswer`, `AgreeAnswer`, `StetAnswer`), explicitly listed as replacing retired `DiffMark` in `docs/vocabulary.md:59` and `docs/the-turn.md:27` (`src/comment_review/desk/proof/answer.py:54`).
- `M-DIFFMARK-2` `[explicit]` **`diff_mark` CLI subcommand and flow (`Command.DIFF_MARK`)**: Subcommand `comment_review diff_mark` (`__main__.py:35`; `src/comment_review/commands/diff_mark.py:1-23`; `src/comment_review/flows/diff_mark.py:1-13`) that inspects sent turn batch slots (`--show`), files validated turn answers into `{role: [entries]}` JSON, or clears slot entries (`--clear`).
- `M-DIFFMARK-3` `[inferred]` **`diff-mark` / `DiffMark` in 0.2.4 governing rulings and plans**: Hyphenated command spelling `diff-mark` and PascalCase `DiffMark` used in `docs/decision-log.md:7884,7896,7936,8027` (`Process: #434`, `#436`, `#441`) and `docs/plans/0.2.4-restore-desk-cli-backend.md:1,17,40-41,76` to refer to `Command.DIFF_MARK` (`diff_mark`) and turn answers.
- `M-DIFFMARK-4` `[inferred]` **Per-paragraph `.diff` unified hunk view**: Used in `src/comment_review/flows/proof_views.py:3,5` (`".diff (DiffMark and pending human queries)"`, `".diff (DiffMark) for each changed place"`) to describe unified diff files written beside set pages by `save_copy` and `save_docket`.

### `answer` / `answers` (`VG3`)

- `M-ANS-1` `[explicit]` **Reviewer turn answer (`Answer`, `--answers`, `--from-answers`)**: An entry in `{role: [entries]}` answering a turn batch `Slot` (`desk/proof/answer.py:54`; `flows/answers.py:119,185`; `desk/proof/place.py:58` `Place.answers`; `desk/proof/move.py:77` `Move.answers`; `commands/check.py:249`; `commands/turn.py:79`; `commands/diff_mark.py:70`; `commands/human.py:95`).
- `M-ANS-2` `[explicit]` **Human question response (`HumanAnswer`, `human.toml` `[[answer]]`, `--answer`, `load_answers`)**: One author reply in `human.toml` (`[[answer]]` with fields `role`, `at`, `question`, `answer`) to a `human-review-necessary` query or `f`-place matter approval (`src/comment_review/flows/human.py:51,60-61,254`; `commands/human.py:121`; `flows/proof_io.py:8,166` `load_answers`, which loads `human.toml` rather than turn `Answer` JSON).
- `M-ANS-3` `[inferred]` **Copy-chief disposition wire discriminator (`Disposition.serialize()["answer"]`)**: The JSON key `"answer"` on serialized `Disposition` entries holding `"taken_in"` or `"recast"` (`src/comment_review/desk/proof/disposition.py:56,86,227,235`; `commands/disposition.py:147`), and the table column header `answer` in `SKILL.md:574-576` for `taken_in` and `recast`.
- `M-ANS-4` `[inferred]` **CLI query output line**: Ordinary-noun usage in `reviewer-brief.md:115` ("One answer can name more than one place") for `addresses find` output.

### `instruction` / `ruling` / `disposition` (`VG4`)

- `M-INSTR-1` `[explicit]` **Mark `Instruction` (the seven)**: Closed `StrEnum` of seven editorial actions a reviewer mark may carry: `clean`, `query`, `drop`, `correct`, `patch`, `add`, `move` (`vocabulary.toml:36`; `src/comment_review/desk/proof/mark.py:56-81`; `EditCopy.admits` in `desk/proof/edit_copy.py:36-38`).
- `M-INSTR-2` `[inferred]` **Turn answer action (`Answer` wire `"instruction"`, `diff_mark --instruction`)**: One of the eight turn-answer names (`hold`, `withdraw`, `correct`, `patch`, `clean`, `query`, `agree`, `stet`) stored under JSON key `"instruction"` on batch `Slot` and `Answer` wire dicts (`flows/answers.py:95`; `desk/proof/answer.py:75,105,352,395`) and passed via `diff_mark --instruction` (`commands/diff_mark.py:83-85`).
- `M-RULING-1` `[explicit]` **Reviewer mark / finding**: Used across `vocabulary.toml:36-37,46`, `reviewer-brief.md:8,54,162`, `commands/mark.py:1,9,102`, and `flows/fill.py:1,12` as a synonym for a `Mark` or `Instruction` placed on an `EditCopy`.
- `M-RULING-2` `[explicit]` **Copy-chief `Disposition` (`TakenInRuling`, `RecastRuling`, `disposition --ruling`)**: One of the copy chief's two decisions (`taken_in`, `recast`) closing a carried-forward place, undecided move, or style-sheet-recast decided place (`vocabulary.toml:50,100`; `desk/proof/disposition.py:36,152,160`; `commands/disposition.py:73`).
- `M-RULING-3` `[inferred]` **Author code-concern choice**: One of the three human responses (`add a TODO`, `not a concern`, `leave it`) to a `code concern` query (`reviewer-brief.md:349`).
- `M-RULING-4` `[explicit]` **Recorded architectural decision**: A dated decision by Roy in `docs/decision-log.md` (`AGENTS.md:62,213`; `GEMINI.md:172`).

### `raw_text` / `text` / `change` / `prose` / `base` / `snippet` (`VG5`)

- `M-TEXT-1` `[explicit]` **Seeded pre-edit paragraph characters (`Mark.raw_text` default, `Paragraph.raw_text`, `Place.base`)**: Exact source characters on disk (including indentation and comment/docstring delimiters) of a paragraph before editing (`src/comment_review/reading/paragraph.py:139-156`; `docs/the-mark.md:37`; `desk/proof/mark.py:148`; `desk/proof/place.py:49`).
- `M-TEXT-2` `[explicit]` **Post-edit destination paragraph characters (`AddMark.raw_text`, `MoveMark.raw_text`, `mark --raw-text`)**: On marks where `Row.carries_raw_text` is `True` (`add`, `move`), `raw_text` holds the **updated** destination paragraph as it will read after the snippet lands, rather than the pre-edit base (`docs/the-mark.md:149,230,273`; `commands/mark.py:35-42,139-143`; `flows/fill.py:390-426`; `flows/answers.py:92` `movers[*].raw_text`).
- `M-TEXT-3` `[inferred]` **Composed candidate paragraph on a turn `Slot` (`Slot.raw_text`)**: On a `composition` turn batch slot, `raw_text` holds `place.text` -- the candidate paragraph composed from proposing roles' marks -- rather than `place.base` (`flows/bus.py:732`; `flows/answers.py:63,79,330`; `reviewer-brief.md:403,439`).
- `M-TEXT-4` `[explicit]` **Delimiter-stripped normalized prose (`Paragraph.text`)**: A paragraph's prose joined across lines with comment markers stripped by `comment_form` for claim matching (`reading/paragraph.py:159-174`).
- `M-TEXT-5` `[inferred]` **Decided raw paragraph characters (`Place.text`, `Alteration.text`)**: Unlike `Paragraph.text`, `Place.text` (`desk/proof/place.py:61`) and `Alteration.text` (`src/comment_review/docket/docket.py:56`) hold delimiter-bearing raw source text ready for the compositor to write to disk (`None` or `""` for deletion/unset).
- `M-TEXT-6` `[explicit]` **Whole updated paragraph (`Mark.change` on `drop`/`correct`/`patch`, `Rewrite.change`, `diff_mark --change`)**: The complete post-edit paragraph as raw text (`docs/the-mark.md:42,56-64`; `desk/proof/mark.py:369-379`; `desk/proof/answer.py:187-195`).
- `M-TEXT-7` `[explicit]` **Arriving or departing substring (`AddMark.change`, `MoveMark.change`, `snippet`)**: On `add` and `move`, `change` holds only the inserted text or the moved text subtracted from the origin, serialized as `"snippet"` in placement turn slots (`docs/the-mark.md:139-150`; `desk/proof/mark.py:375-376,534,577`; `flows/answers.py:92`).
- `M-TEXT-8` `[explicit]` **Chief replacement paragraph (`RecastRuling.prose`, `disposition --prose`, `human --recast-prose`)**: The complete post-edit paragraph written by the copy chief as raw text, where `""` deletes the paragraph (`desk/proof/disposition.py:160-170`; `commands/disposition.py:78`; `commands/human.py:102`).

### `role` / `editorial role` / `reviewer` / `copy-chief` / `condenser` / `compact` / `proofreader` / `review` / `task-agent` / `managing editor` (`VG6`)

- `M-ROLE-1` `[explicit]` **Closed four-member `Role` enum (`desk.stages.Role`, `ROLES`)**: `ownership-context`, `block-context`, `function-context`, `module-context` -- the only role identifiers admitted by `desk/topology.py:163` (`src/comment_review/desk/stages.py:96-125`; `vocabulary.toml:52`).
- `M-ROLE-2` `[inferred]` **Copy-holder / actor identifier string (`EditCopy.role`, `Schedule.role`, `HumanQuery.role`, `HumanAnswer.role`)**: Free `str` field on middle/write/human records that holds either one of the four `ROLES` or `"copy-chief"` (`CHIEF`, `desk/proof/disposition.py:32`; `desk/proof/edit_copy.py:27,49`; `flows/stage.py:835`; `flows/human.py:180,322`; `docket/docket.py:78,103`).
- `M-ROLE-3` `[explicit]` **Stage 6 compaction persona (`condenser`, `compact`, `comment-review-compact`, `6=block-context`)**: Called `the condenser` in `SKILL.md:89,698,850` and `src/plugin/agents/comment-review-compact.md:8`, keyed as `compact` in `vocabulary.toml:384`, dispatched to agent `comment-review:comment-review-compact`, but configured in topology as `--stage 6=block-context` (`SKILL.md:317`) because `desk/topology.py` only admits `M-ROLE-1` (`ROLES`), stamping `"role": "block-context"` onto Stage 6's `EditCopy`.
- `M-ROLE-4` `[explicit]` **Vocabulary recipient table key (`vocabulary.toml` `[roles]`)**: Seven agent/prompt keys (`task-agent`, the four `ROLES`, `compact`, `review`) plus shared key `all` (`vocabulary.toml:117-423`; `scripts/check_vocabulary.py:99-104`). Note `copy chief` has a `[definitions]` entry (`vocabulary.toml:50`) and no `[roles]` key or dedicated agent file (`SKILL.md:12` vests both `managing editor` and `copy chief` in `task-agent`, contrasting with `docs/vocabulary.md:152-160`).
- `M-ROLE-5` `[explicit]` **`reviewer` identifier term**: Defined in `vocabulary.toml:53` as `"The identifier for an editorial role, in flags, filenames and report stems"`, whereas CLI flags (`--role`) and JSON keys (`"role"`) spell the identifier `role`, and `SKILL.md`/`reviewer-brief.md` use `reviewer` for the dispatched Stage 4 agent.

### `original` / `manuscript` / `checkout` / `--repo` / `root` / `ORIGINAL ROOT` / `PROOF ROOT` (`VG7`)

- `M-ORIG-1` `[explicit]` **Stage input base text (`taken_in original`, `decided <address>: original`, `ORIGINAL`)**: The paragraph text as the current stage read it -- at Stage `4a` the run-start text, and at Stage `4c` or `6` the text **with earlier stages' decided edits already set** (`vocabulary.toml:73` clause 1; `docs/vocabulary.md:64`; `docs/decision-log.md:7491` `Process: #396`; `desk/proof/disposition.py:31`).
- `M-ORIG-2` `[explicit]` **Untouched run-start repository checkout (`ORIGINAL ROOT`, `original root`, `original_binder.json`, `reads = "original"`)**: The repository working tree `<repo>` as the run began, kept byte-for-byte unmodified until Stage 7b (`vocabulary.toml:73` clause 2; `SKILL.md:387`; `flows/stage.py:133,245,594,629`; `desk/topology.py:119`; `docs/decision-log.md:7966,8048` `Process: #438`, `#443`).
- `M-MANU-1` `[explicit]` **Run-start text in `<repo>` (`manuscript`)**: Every file a stage can read as it stood when this run began (`vocabulary.toml:74`; `docs/decision-log.md:7606` `Process: #409`; `SKILL.md:387`).
- `M-MANU-2` `[explicit]` **Partial snapshot overlay directory (`<run-dir>/manuscript/` + `manuscript-deleted.json`)**: Directory written once by `snapshot_manuscript` containing in-scope files, every unignored untracked file in `<repo>`, and **every** tracked file across the entire repository differing byte-for-byte from `jacket.ref` at run start, overlaid onto detached `git worktree` checkouts of `jacket.ref` (`flows/jacket.py:69-73,377-482`; `flows/stage.py:366-374`; `SKILL.md:731-734`; `write.md:90-92`).
- `M-REPO-1` `[inferred]` **`--repo` CLI root argument**: Overloaded across commands to mean (a) the untouched git checkout `<repo>` (`stage open/reopen/close`, `proof --jacket`, `prove_unchanged`, `lost`), (b) `<stage-root>` (`<run-dir>/root<stage>` worktree on `mark`, `diff_mark`, `check`, `proof --copy`, `addresses find`), or (c) `<PROOF DIR>` (`<run-dir>/proof` or `<run-dir>/accepted`, a non-git sparse directory of drafted files, on `addresses resolve --repo "<PROOF DIR>"` in `references/review.md:37`).

### `source` / `sources` (`VG8`)

- `M-SRC-1` `[explicit]` **Evidence citation entry (`desk.proof.source.Source`, `"sources"`, `--cite`/`--verbatim`/`--ran`)**: `TypedDict` `{cite: str, verbatim: str, ran: NotRequired[str]}` carried in tuple/list `"sources"` on `Mark`, `Answer`, and `RecastRuling` (`src/comment_review/desk/proof/source.py:11-25`; `docs/the-mark.md:41,363-367`).
- `M-SRC-2` `[explicit]` **Freeform finding citation list (`"source"` singular)**: The list of `{cite, verbatim, ran}` objects on a freeform finding in `FREEFORM DIR/findings.json`, spelled `"source"` rather than `"sources"` (`src/plugin/skills/comment-review/references/freeform.md:31,42`; `SKILL.md:647`).
- `M-SRC-3` `[explicit]` **Decoded file snapshot (`machine.repo.Source`, `flows.source.source_of`)**: `NamedTuple` carrying a source file's raw bytes, decoded text, line-ending kind, BOM flag, and 16-hex SHA-256 prefix (`src/comment_review/machine/repo.py:82`; `src/comment_review/flows/source.py`; `src/comment_review/flows/lost.py:26,140`).
- `M-SRC-4` `[inferred]` **Pending-question input container (`commands/human.py` "question source")**: The CLI input (`--jacket`/`--stage`, `--from-copy`, `--from-proof`, `--sent`/`--from-answers`, or `--recast-prose`/`--reason`) from which `human` discovers pending `HumanQuery` items (`commands/human.py:74,144`).
- `M-SRC-5` `[explicit]` **1-based `(copy, sheet, mark)` filing pointer (`Filed.source`)**: Index tuple into `MasterProof.edit_copies` stored on each `Filed` entry (`src/comment_review/desk/proof/place.py:40`).
- `M-SRC-6` `[explicit]` **Input-artifact label (`Unadmitted.source`)**: Artifact identifier string carried on `Unadmitted` page-identity refusals (`src/comment_review/flows/reading_context.py:48`).

### `settle` / `settled` / `auto-settle` vs `decide` / `decided` vs `close` / `closed` (`VG9`)

- `M-SETTLE-1` `[explicit]` **Claim verified by evidence (`settle`, `claim.settles`)**: Resolving whether a prose claim is true from code, citations, or execution (`vocabulary.toml:39,56`; `docs/vocabulary.md:570-588`; `docs/decision-log.md:6951` `Process: #333`: `"claim settled, place decided"`).
- `M-SETTLE-2` `[inferred]` **Place, move, or stage reaching a decided state (`settles`, `settled`, `auto-settle`)**: Used across 0.2.4 code and skill prose for fold evaluation of places and moves (`desk/evaluate/passes.py:291,335,495`; `desk/evaluate/move.py:103`; `desk/proof/master_proof.py:44-45`; `flows/stage.py:1203`; `flows/chief_copy.py:737` default reason `"settled"`; `vocabulary.toml:50,73`; `SKILL.md:295,465,585-586` `"whether settled as decided"`), overlapping `M-DECIDE-1`.
- `M-DECIDE-1` `[explicit]` **Place closed by fold (`decided`, `DECIDED`)**: `Place.state in {State.STANDS, State.AGREED}` (`src/comment_review/desk/proof/state.py:34-35`; `docs/vocabulary.md:202,573`).
- `M-CLOSE-1` `[explicit]` **Closed `MasterProof` (`unclosed(proof) == []`)**: A `MasterProof` where every `Place.state in DECIDED` and zero `Move`s satisfy `is_open(move)` (`flows/bus.py:288-303`; `vocabulary.toml:98`).
- `M-CLOSE-2` `[inferred]` **Closed copy-chief `EditCopy` (`<stage>_chief.json`)**: An `EditCopy(role="copy-chief")` emitted once a `MasterProof` closes (`SKILL.md:106,668`; `flows/stage.py:286,957`); `EditCopy` carries no boolean `closed` field of its own, so `stage close --chief` checks `role == "copy-chief"`, `stage == name`, `dispatched == entry.dispatched`, and `transcribe_copy` admission (`flows/stage.py:835-862`).
- `M-CLOSE-3` `[explicit]` **Closed `Stage` (`StageEntry.closed`)**: A stage whose `StageEntry.closed` (`Closed(proof, sha256)`) is recorded in `jacket.json` and whose `<run-dir>/proof_<stage>/` directory has been built (`vocabulary.toml:103`; `flows/jacket.py:82-109`; `flows/stage.py:898-904`).

### `withdraw` / `withdrawn` / `clear` / `stet` / `decline` / `declined` (`VG10`)

- `M-WITHDRAW-1` `[explicit]` **Delete mark from `EditCopy` (`mark --withdraw`, `flows.fill.withdraw`)**: Mutates a role's `EditCopy` wire dict in place to remove a placed `Mark` entry (`commands/mark.py:9-13,121-125`; `flows/fill.py:584-642`).
- `M-WITHDRAW-2` `[explicit]` **Delete turn answer from answers file (`diff_mark --clear`, `flows.diff_mark.clear_answer`)**: Mutates `{role: [entries]}` JSON in place to remove placed answer entry/entries at a slot (`commands/diff_mark.py:78-81`; `flows/diff_mark.py:267-311`). Named `--clear` rather than `--withdraw` because `withdraw` is an `--instruction` value on `diff_mark`.
- `M-WITHDRAW-3` `[explicit]` **Turn `WithdrawAnswer` (`diff_mark --instruction withdraw`)**: A recorded turn answer removing a role's `side` on an `escalation` (`SideEffect.REMOVES`) or a mover's filing on a `placement` (`PlacementEffect.REMOVES`) (`desk/proof/answer.py:214-220`; `desk/answers/table.py:85,94`). On a `Place`, if every role that changed the place withdraws, 0.2.4 keeps `prior_sides` and carries the place forward `State.CONTESTED` to `copy-chief` (`desk/evaluate/passes.py:416-423`; `Process: #436`); on a `Move`, if every mover withdraws, `move.placement` becomes final `Placement.WITHDRAWN` (`desk/evaluate/move.py:183-184`).
- `M-WITHDRAW-4` `[inferred]` **Chief move rejection (`Placement.WITHDRAWN` via `taken_in --side original`)**: When the copy chief rules `taken_in --side original` on an undecided move, `move._ruled` sets `move.placement = Placement.WITHDRAWN` (`desk/evaluate/move.py:227-228`; `SKILL.md:567`).
- `M-STET-1` `[explicit]` **Reader placement refusal (`StetAnswer`)**: A reader's turn answer on `Question.PLACEMENT` contesting a move for the copy chief (`PlacementEffect.CONTESTS`, `desk/proof/answer.py:345-350`; `docs/vocabulary.md:450`). The copy chief cannot emit `stet` (`desk/proof/disposition.py:228-231`).
- `M-DECLINE-1` `[explicit]` **Human rejection of `f`-place matter change**: Any non-affirmative `answer` in `human.toml` for a matter approval, causing `collate`, `turn`, or `disposition` to emit a refusal `Problem` at exit `1` (`flows/human.py:210-223`; `SKILL.md:511-519`).
- `M-DECLINE-2` `[inferred]` **Author omission under selective `--only` approval**: Changed addresses on an earlier stage's closed chief copy omitted from `proof --jacket --only`, tracked in `_declined_addresses` and `_check_declined_shas` (`flows/stage.py:1056-1104,1121`; `write.md:25`).

### `HumanQuery` / `human question` / `query` / `code concern` / `matter approval` (`VG11`)

- `M-HQ-1` `[explicit]` **Reviewer `query` mark or turn answer (`QueryMark`, `QueryAnswer`)**: Ruling emitted when a claim is unsettled, carrying `shape` (`outside-my-role`, `unable-to-determine`, or `human-review-necessary`), `attempted`, and `settles` (`vocabulary.toml:39`; `desk/proof/mark.py:400-440`; `desk/proof/answer.py:250-294`). Only `human-review-necessary` pauses for the human; the other two shapes defer (`Stance.DEFERS`, `SideEffect.DEFERS`).
- `M-HQ-2` `[explicit]` **Ordinary `human-review-necessary` question (`kind_of_query == "question"`)**: Matched in `human.toml` strictly by `(role, at, question)`; even after `human.toml` holds an answer, `collate --human` and `turn --human` continue exiting `5` (`ASKS_THE_HUMAN`) until the asking role withdraws its `query` and files a non-query mark/answer (`flows/human.py:332-334,433`; `SKILL.md:521-529`).
- `M-HQ-3` `[explicit]` **Code concern (`claim.settles == "code concern"`, `HumanQuery.code_concern = True`)**: Subtype of `human-review-necessary` query reporting a defect in executable code (`flows/human.py:63-64,82-85`; `reviewer-brief.md:345-360`). Collapses across roles at `at` in `human` and `answered()` (`flows/human.py:309-325,489-490,507`), takes three author choices (`add a TODO`, `not a concern`, `leave it`), and on freeform files skips `human.toml` entirely (`SKILL.md:485-486,531-533`).
- `M-HQ-4` `[explicit]` **`f`-place matter approval (`approve this ... [<12-hex>] to the file's matter: ...`)**: Synthesized as a `HumanQuery` by `corrections_to_matter`, `corrections_in_answers`, `corrections_in_rulings`, and `recast_approval` (`flows/human.py:109-192,420-425`), though `SKILL.md:501-503` notes `"it is not a query"`. Unlike `M-HQ-2`/`M-HQ-3`, an affirmative `human.toml` answer clears the gate immediately on re-run without role withdrawal, while a non-affirmative answer turns into an exit-`1` `Problem` (`flows/human.py:204-224`; `SKILL.md:507-519`).

### `draft` / `drafts` / `copy` / `copies` / `FREEFORM DIR` / `revise root` / `overlay` (`VG12`)

- `M-DRAFT-1` `[explicit]` **Compositor-set page file (`Drafted`, `prove_unchanged --drafts`, `revise root`)**: A reader-backed source file written into `--out` by `proof_setter.run` / `revise.pull` (`commands/proof.py:12-15,24`; `commands/prove_unchanged.py`; `write.md:10-20,66-74`).
- `M-DRAFT-2` `[explicit]` **Edited freeform file (`<run-dir>/freeform/draft/<path>`, `FREEFORM DRAFTS`)**: Stage 5 copy-chief output for a file with no reader (`SKILL.md:61,113,651-658`; `references/review.md:10` where `FREEFORM DRAFTS` is contrasted with `PROOF DIR`). Both `M-DRAFT-1` and `M-DRAFT-2` directories are passed together as positional `overlays` (`"directories of drafts"`) to `commands/lost.py:8,35`.
- `M-DRAFT-3` `[inferred]` **Single-role scratch proof (`proof --copy` `"role's own draft"`)**: Set pages pulled from one reviewer's `EditCopy` into `<FREEFORM DIR>/proof` (`commands/proof.py:17,63`; `flows/transcribe.py:275`; `reviewer-brief.md:487`).
- `M-COPY-1` `[explicit]` **`EditCopy` JSON container (`<run-dir>/copies/*.json`, `<stage>_chief.json`)**: Structured JSON holding `{role, read_from, sheets, stage, admits, dispatched}` (`vocabulary.toml:47`; `desk/proof/edit_copy.py:23`).
- `M-COPY-2` `[explicit]` **Reviewer's edited freeform source file (`<FREEFORM DIR>/<path>`)**: Full text copy of an unparsed source file edited with `Edit` (`references/freeform.md:12,16`; `SKILL.md:74,112,634`).
- `M-FREEFORMDIR-1` `[inferred]` **Dual-purpose per-dispatch scratch and freeform directory (`FREEFORM DIR`)**: `<run-dir>/freeform/<stage>_<role>_<n>`, handed to every reviewer and turn dispatch even when zero freeform files exist, to store `@path` multiline `.txt` inputs for `mark` / `diff_mark` and temporary `proof --copy` directories (`SKILL.md:395,546`; `reviewer-brief.md:43,184,293,414,487`).

### `binder` (`VG13`)

- `M-BINDER-1` `[explicit]` **Initial Stage 2 scope binder (`<run-dir>/binder.json`)**: Redacted `Binder` gathered from `<repo>` at Stage 2 and read by `topology --build`, never read or updated by `stage open` (`SKILL.md:262,306`).
- `M-BINDER-2` `[inferred]` **Checkout baseline binder (`<run-dir>/original_binder.json`)**: Written on the first `stage open` and re-gathered/grown mid-run by `_verify_unseen` whenever a stage's docket touches an out-of-scope file (`flows/stage.py:18-29,133,398-425,492-545,612-613`; `Process: #443`).
- `M-BINDER-3` `[explicit]` **Stage binder (`<run-dir>/binder<stage>.json`)**: Redacted `Binder` gathered from `<stage-root>` (including unscoped arrival pages from earlier stages) and recorded in `StageEntry.binder` (`flows/stage.py:599-619`; `flows/verify.py:117`).
- `M-BINDER-4` `[explicit]` **Per-dispatch received binder (`<run-dir>/copies/binders/<copy>.json`, packet `BINDER`)**: Shard- and `deals`-narrowed `Binder` containing only one dispatch's assigned pages and over-cap/matching-series places (`flows/fan_out.py:received_binder_of`; `flows/verify.py:120-121,515-565`; `SKILL.md:365,389`; `reviewer-brief.md:33-34`).
- `M-BINDER-5` `[inferred]` **Unredacted address-gate binder (`absent=True`)**: In-memory `Binder` holding `Page` (including empty places) built by `flows/revise.py:267-292` `_binder_over` for `assert_addresses_held` (`binder/binder.py:53-56,77-85`).

### `open` / `is_open` (`VG14`)

- `M-OPEN-1` `[explicit]` **Uncontested undecided move (`Placement.OPEN`)**: Initial `Placement` value `"open"` when a move still awaits reader votes or (for a lone mover without downstream multi-role readers) the copy chief, contrasted with `Placement.CONTESTED` (`"contested"`) when a reader answered `stet` (`src/comment_review/desk/proof/move.py:8-13,40-42`; `SKILL.md:452,466`).
- `M-OPEN-2` `[explicit]` **Any undecided move (`is_open(move)` == `move.placement in UNDECIDED`)**: Predicate returning `True` for **both** `Placement.OPEN` and `Placement.CONTESTED` (`desk/proof/move.py:48,164-171`), used in code and refusal messages (`"not an open move"`, `"zero open moves"`) to mean `OPEN | CONTESTED` (`flows/bus.py:300,339,397,466,539`; `flows/chief_copy.py:4`; `docs/the-turn.md:362`).
- `M-OPEN-3` `[explicit]` **Open run stage (`OpenStage`, `stage open`)**: A topology stage recorded in `jacket.stages` whose `closed` field is `None` (`flows/stage.py:1194-1232`).

### `width` / `comment wrap` / `_WRAP_WIDTH` (`VG15`)

- `M-WIDTH-1` `[explicit]` **Published line width (`width`)**: The target repository's published column limit measured at Stage 1 and recorded in the style sheet (`vocabulary.toml:72`; `SKILL.md:186-191,210,595`).
- `M-WIDTH-2` `[explicit]` **Measured comment wrap (`observed comment wrap`)**: Median and maximum comment column measured from the target repository at Stage 1; `compact.md:32-33` caps condensed lines at `min(published width, measured comment wrap)` (`SKILL.md:212-213`).
- `M-WIDTH-3` `[inferred]` **Hardcoded fold wrap preference (`_WRAP_WIDTH = 88`)**: Constant `88` in `src/comment_review/desk/evaluate/passes.py:519,785-790` (`_rep_key`) used by `_unify_wraps` to pick a canonical side among wrap-equivalent comment proposals without consulting the style sheet's `width` or `comment wrap`.

### `Kind` / `kind` (`VG16`)

- `M-KIND-1` `[explicit]` **Place / paragraph structural kind (`reading.series.Kind`, `Paragraph.kind`)**: Nine-member `StrEnum` classifying segments on a page (`docstring`, `interval`, `margin`, `matter`, `leading`, `code`, `comment_run`, etc.) (`src/comment_review/reading/series.py:37`; `reading/paragraph.py:67`; `compact.md:34`).
- `M-KIND-2` `[explicit]` **Topology stage kind (`desk.stages.Kind`, `Stage.kind`)**: Single-member `StrEnum` (`Kind.EDITORIAL = "editorial"`) classifying what a stage returns (`src/comment_review/desk/stages.py:71-94`, whose docstring notes undeclared polysemy with `reading.series.Kind` and points to `docs/vocabulary.md`, where `Kind` has no entry).
- `M-KIND-3` `[explicit]` **Human prompt classification (`flows.human.kind_of_query`)**: Label `"code concern"`, `"matter approval"`, or `"question"` printed by `human --show` and confirmation lines (`src/comment_review/flows/human.py:427-434,448`; `commands/human.py:349`).

### `anchor` (`VG17`)

- `M-ANCHOR-1` `[explicit]` **Mechanical verbatim line of code (`Paragraph.anchor`, `Mark.anchor`)**: The exact source line of code (or `<module>` / `<eof>`) to which a paragraph answers (`"IT IS ALWAYS CODE, VERBATIM -- a line of code, never a name and never a symbol"` in `src/comment_review/reading/paragraph.py:72-74`; `src/comment_review/references/vocabulary.toml:20`; `src/comment_review/desk/proof/mark.py:146`; `docs/the-mark.md:36`).
- `M-ANCHOR-2` `[explicit]` **Backticked declaration symbol name (`AddMark.named_anchor`, `claim.anchor`, `mark --anchor`)**: Backticked declaration identifier validated against `ANCHOR_NAME` (`ANCHOR_EXAMPLE = "`compute_rates`"`) on `add` marks (`src/comment_review/desk/proof/mark.py:127-130,539-544`; `docs/the-mark.md:118-119,229`; `src/plugin/skills/comment-review/references/reviewer-brief.md:239`), conflated with `M-ANCHOR-1` in `reviewer-brief.md:280-281` and `src/comment_review/flows/chief_copy.py:111-116` (`_anchor_token` emitting `` `def` ``).

### `UNPROVABLE` (stale outcome term)

- `M-UNPROVABLE-1` `[inferred]` **Retired `prove_unchanged` outcome cited in `reading/addresser.py:60`**: `src/comment_review/reading/addresser.py:59-64` states `prove_unchanged` returns `UNPROVABLE` against a git base ref, whereas `src/comment_review/flows/prove_unchanged.py:3-5,87` compares working-tree vs draft files directly and emits only `PROVEN`, `UNCHECKED`, or `FAIL`.

---

## 2. Competing-meaning groups

### `VG1`: `proof` / `master proof` / `closed proof` / `set proof` / `PROOF ROOT` / `PROOF DIR`
- **Phenomena**: Polysemy + semantic drift across the 0.2.4 `Process: #435` / `#438` boundary (`M-PROOF-1` through `M-PROOF-6`).
- **Observed overlap and drift**:
  1. `Closed.proof` (`flows/jacket.py:82-92,144,231`, JSON key `"proof"` under `stages.<stage>.closed`) and `"closed proof"` throughout `flows/stage.py:48-55,155,214,651,922-946` and `docs/the-turn.md:576,586-614` now store and load `<stage>_chief.json` (`EditCopy(role="copy-chief")`), whereas `SKILL.md:456-458,603-604` uses `<closed-proof>` for the closed `MasterProof` JSON fed into `disposition --proof "<closed-proof>" --out "<stage>_chief.json"`. In `docs/the-turn.md:586-587`, `"the proof is closed, stamped with its name, and its returned equals the copies the jacket records as dispatched"` mixes `MasterProof.returned` with `EditCopy.dispatched` (`flows/stage.py:846` checks `chief_copy.dispatched != entry.dispatched`; `EditCopy` has no `returned` attribute).
  2. `PROOF ROOT` (`SKILL.md:388`; `reviewer-brief.md:29-32`; `flows/stage.py:630`) is defined as `"your stage's set proof tree"`, yet at Stage `4a` it is `<repo>` (`ORIGINAL ROOT`), which has had no proof set and holds no `.diff`/`.diff3` files; at `4c`/`6` it is `<run-dir>/root<stage>` (a full worktree), whereas `<run-dir>/proof`, `<run-dir>/proof_<stage>/`, and `PROOF DIR` hold sparse directories of changed files plus `imprimatur.json`.
- **Candidate names / qualifiers**:
  - `master_proof` / `--master-proof` (already established in `vocabulary.toml:98` and `MasterProof`) for `M-PROOF-3`.
  - `chief_copy` / `closed_chief_copy` (already established in `flows/chief_copy.py`, `stage close --chief`, `flows/stage.py:954` `closed_copies`) for `M-PROOF-4`.
  - `set_proof` / `set proof` (already established in `commands/stage.py:43` and `scripts/smoke_middle.ps1:288`) for `M-PROOF-1` sparse drafted directories (`proof_<stage>/`, `proof/`, `accepted/`).
  - `stage_root` / `STAGE ROOT` (already established in `SKILL.md:32` `<stage-root>` and `flows/stage.py:855` `stage_root`) for `M-PROOF-2`.
- **Producer / consumer / boundary sites**: `flows/jacket.py:82-148,226-241`; `flows/stage.py:48-56,285-308,628-633,819-947`; `commands/stage.py:42-57`; `commands/collate.py:71-89`; `commands/turn.py:73-99`; `commands/disposition.py:57-67,210-216`; `docs/the-turn.md:360-389,570-615`; `SKILL.md:387-389,456-458,601-613,668-680`.
- **Compatibility constraints**: `jacket.json` format `1` (`flows/jacket.py:76,144,228`) hardcodes wire key `"closed": {"proof": ..., "sha256": ...}`; CLI flags `--proof`, `--proof-out`, `--from-proof`, and packet keys `PROOF ROOT` / `PROOF DIR` are gated by `tests/gates/test_skill_commands.py` and `vocabulary.toml`.
- **Boundary counterevidence**: `stage close` renamed its CLI flag to `--chief` (`commands/stage.py:51`), `flows/stage.py:285,292-305` `_closed_copy` explicitly validates `decode_copy` and `copy.role == "copy-chief"` with error messages saying `"closed chief copy"`, and `flows/transcribe.py` is gated against importing `MasterProof`.

### `VG2`: `diff_mark` / `diff-mark` / `DiffMark` / `Answer`
- **Phenomena**: Retired term revival + CLI/doc spelling divergence + docstring polysemy (`M-DIFFMARK-1` through `M-DIFFMARK-4`).
- **Observed overlap and divergence**:
  1. `docs/vocabulary.md:59` marks `DiffMark` retired (`"do not bring these back"` -> `Answer`), and `scripts/retired_words.toml` does not list `diffmark` or `diff_mark`.
  2. `__main__.py:35` registers `Command.DIFF_MARK` as `"diff_mark"` (underscore), which `SKILL.md` and `reviewer-brief.md` invoke, while `docs/decision-log.md:7884,7896,7936,8027` and `docs/plans/0.2.4-restore-desk-cli-backend.md:17,76` spell the CLI subcommand `diff-mark` (hyphen) and `DiffMark`.
  3. `flows/proof_views.py:3,5` uses `DiffMark` for a third concept: per-paragraph unified `.diff` comparison files written beside set pages (`save_copy`, `save_docket`), which are neither `Answer` records nor `diff_mark` CLI calls.
- **Candidate names / qualifiers**:
  - `diff_mark` (for the CLI command/flow, if `docs/vocabulary.md:59` is updated to record the command's restoration) vs `turn answer` (`Answer`) for the domain record, vs `place diff view` / `unified diff view` in `flows/proof_views.py:3,5`.
- **Producer / consumer / boundary sites**: `__main__.py:35`; `commands/diff_mark.py:1-202`; `flows/diff_mark.py:1-311`; `desk/proof/answer.py:1-60`; `flows/proof_views.py:1-12`; `docs/vocabulary.md:59`; `docs/decision-log.md:7884-7945`; `reviewer-brief.md:396-468`.
- **Compatibility constraints**: `Command` derives CLI names via `name.lower()` (`DIFF_MARK` -> `"diff_mark"`, matching `prove_unchanged`); `tests/gates/test_skill_commands.py` checks every `AGENT_FACING` invocation against `COMMANDS`.
- **Boundary counterevidence**: Every shipped invocation in `SKILL.md` and `reviewer-brief.md` consistently spells the command `diff_mark` (enforced by `test_skill_commands.py`), and `flows/diff_mark.py` delegates deserialization directly to `flows.answers.answers_of` / `desk.proof.answer.Answer`.

### `VG3`: `answer` / `answers` (Turn `Answer` vs Human `HumanAnswer` vs Chief `Disposition` wire `"answer"`)
- **Phenomena**: Polysemy across three actors, three file formats, and wire keys (`M-ANS-1` through `M-ANS-4`).
- **Observed overlap and divergence**:
  1. `flows/proof_io.py:8,166` `load_answers(path)` loads `human.toml` (`tuple[HumanAnswer, ...]`), whereas `desk/proof/answer.py:402` `read_answers(where, raw)` parses turn `Answer` dicts (`dict[int, dict[str, Answer]]`), and `flows/human.py:254` `read_answers(text, where)` parses `human.toml` (`list[HumanAnswer]`).
  2. `Disposition.serialize()` (`desk/proof/disposition.py:56,86,227,235`) and `commands/disposition.py:147` store the copy chief's `--ruling` (`"taken_in"` or `"recast"`) under JSON key `"answer"`, and `SKILL.md:574-576` calls `taken_in` and `recast` `"two answers"` (`| answer | use it when |`), while `read_disposition` (`disposition.py:230`) rejects turn/mark names with `"`{name}` is a role's answer; the chief's ruling is owed here"`.
- **Candidate names / qualifiers**:
  - `turn_answer` / `TurnAnswer` (`M-ANS-1`), `human_answer` / `HumanAnswer` / `load_human_answers` (`M-ANS-2`, matching `commands/report.py:174` `human_answers`), and `ruling` (`M-ANS-3`, matching `disposition --ruling`).
- **Producer / consumer / boundary sites**: `desk/proof/answer.py:54,402`; `flows/answers.py:119,185`; `flows/human.py:51,254`; `flows/proof_io.py:166`; `commands/report.py:174`; `desk/proof/disposition.py:56,86,227-236`; `commands/disposition.py:73,147`; `SKILL.md:574-580`.
- **Compatibility constraints**: `MasterProof` JSON wire embeds `Place.disposition` with `"answer": "taken_in"|"recast"` and `Place.answers` with turn answers; `human.toml` uses `[[answer]]` with `answer = "..."`; CLI flags `--answers`, `--from-answers`, and `--answer` are public command interfaces.
- **Boundary counterevidence**: Turn answers live in `{role: [...]}` JSON (`--answers` / `--from-answers`), human answers live in `human.toml` (`--human` / `--answer`), and chief dispositions are written via `disposition --ruling` onto `MasterProof`, with distinct parsers (`read_answer`, `human.read_answers`, `read_disposition`).

### `VG4`: `instruction` vs `ruling` vs `disposition`
- **Phenomena**: Polysemy + synonymy across stage boundaries (`M-INSTR-1`, `M-INSTR-2`, `M-RULING-1`..`M-RULING-4`).
- **Observed overlap and divergence**:
  1. `vocabulary.toml:36` defines `instruction` as a closed set of seven (`clean, query, drop, correct, patch, add, move`), and `EditCopy.admits` (`desk/proof/edit_copy.py:181-199`) validates `"instruction"` strictly against `Instruction` (those 7). However, turn batch slots (`flows/answers.py:95`), `Answer.serialize()` (`desk/proof/answer.py:105`), and `diff_mark --instruction` (`commands/diff_mark.py:83`) also use `instruction` for the 8 turn-answer actions (`agree`, `hold`, `withdraw`, `stet`, `clean`, `query`, `correct`, `patch`).
  2. `ruling` is used interchangeably for a reviewer's `Mark` (`vocabulary.toml:36-37`, `reviewer-brief.md:162`, `commands/mark.py:1`, `flows/fill.py:1`), a copy-chief `Disposition` (`commands/disposition.py:73 --ruling`, `TakenInRuling`, `RecastRuling`), an author's code-concern response (`reviewer-brief.md:349`), and Roy's project decisions (`docs/decision-log.md`).
- **Candidate names / qualifiers**:
  - `mark instruction` (`Instruction`, 7 members) vs `turn answer` / `answer instruction` (`ANSWER_NAMES`, 8 members) vs `chief ruling` / `disposition` (`RULING_NAMES`, 2 members).
- **Producer / consumer / boundary sites**: `vocabulary.toml:36-37,50,100`; `desk/proof/mark.py:56,198`; `desk/proof/answer.py:75,105,395`; `commands/mark.py:116`; `commands/diff_mark.py:83`; `commands/disposition.py:73`; `reviewer-brief.md:162,349,418`.
- **Compatibility constraints**: Wire key `"instruction"` is shared by `BlankMark`, `Mark`, `Slot`, and `Answer`, and `"instruction": null` is tested by `desk.proof.mark.untouched` and `flows.answers.answers_of` (`filled(entry.get("instruction"))`).
- **Boundary counterevidence**: `mark --instruction` restricts choices to `INSTRUCTION_NAMES` (7), `diff_mark --instruction` restricts choices to `ANSWER_NAMES` (8) validated against `(question, instruction) in ANSWERS`, and `disposition --ruling` restricts choices to `RULING_NAMES` (2) while `read_disposition` explicitly rejects `INSTRUCTION_NAMES` and `answer_type(name)`.

### `VG5`: `raw_text` vs `text` vs `change` vs `prose` vs `base` vs `snippet`
- **Phenomena**: Polysemy + polarity reversal (`raw_text` pre-edit vs post-edit; `text` stripped vs raw; `change` full paragraph vs substring) + synonymy (`change` vs `prose`) (`M-TEXT-1` through `M-TEXT-8`).
- **Observed overlap and divergence**:
  1. `raw_text` reverses temporal polarity by instruction and container: on `BlankMark` and `clean`/`query`/`drop`/`correct`/`patch`, `raw_text` is the **pre-edit base** (`M-TEXT-1`); on `add` and `move` (`mark --raw-text`), `raw_text` is the **post-edit destination paragraph** (`M-TEXT-2`); on a `composition` turn `Slot`, `raw_text` is the **composed candidate text** (`place.text`, `M-TEXT-3`).
  2. `change` changes granularity by instruction: on `drop`/`correct`/`patch` marks and `correct`/`patch` turn answers (`diff_mark --change`), `change` is the **whole updated paragraph** (`M-TEXT-6`); on `add` and `move` marks, `change` is only the **arriving or departing snippet** (`M-TEXT-7`, which `Slot.serialize` re-labels `"snippet"` at `flows/answers.py:92`).
  3. `text` reverses delimiter representation across layers: `Paragraph.text` (`reading/paragraph.py:159`, `M-TEXT-4`) strips comment delimiters (`! NOT text` warning at line 151), whereas `Place.text` (`desk/proof/place.py:61`) and `Alteration.text` (`docket/docket.py:56`, `M-TEXT-5`) hold full delimiter-bearing raw text.
  4. `prose` (`RecastRuling.prose`, `disposition --prose`, `human --recast-prose`, `M-TEXT-8`) denotes a whole updated raw-text paragraph with comment delimiters -- the same concept as `Rewrite.change` (`M-TEXT-6`), except `prose=""` drops the paragraph whereas `Rewrite` refuses `change=""` (`desk/proof/answer.py:150`). (Note: `docs/decision-log.md:7896` `Process: #434` wrote `diff-mark ... from --sent <batch.json> and --prose / .txt inputs`, conflating `diff_mark --change` with `disposition --prose`.)
- **Candidate names / qualifiers**:
  - `base` / `base_raw_text` (`M-TEXT-1`), `destination_raw_text` / `arrival_raw_text` (`M-TEXT-2`), `composed_raw_text` (`M-TEXT-3`), `stripped_prose` (`M-TEXT-4`), `decided_raw_text` (`M-TEXT-5`), `snippet` (`M-TEXT-7`, already used in `Slot.serialize` and `the-mark.md:139`), `recast_prose` (`M-TEXT-8`, already used in `human --recast-prose`).
- **Producer / consumer / boundary sites**: `docs/the-mark.md:37-69,139-155,273-274`; `desk/proof/mark.py:148-151,369-385,531-585`; `flows/fill.py:365-426,500-523`; `flows/chief_copy.py:186-310,401-782`; `flows/answers.py:63-95,330-338`; `flows/bus.py:728-746`; `reading/paragraph.py:139-174`; `desk/proof/place.py:49,61`; `docket/docket.py:56`; `desk/proof/disposition.py:160-180`.
- **Compatibility constraints**: `Mark.FIELDS` (`address, anchor, raw_text, instruction, claim, reason, sources, change`) is locked by `tests/gates/test_mark_shape.py` against `docs/the-mark.md:33-43`.
- **Boundary counterevidence**: `desk/marks/table.py` isolates `Row.carries_raw_text` and `Row.sets(mark, touch, base)` so the fold never trusts `mark.raw_text` as the base (`flows.on_the_page.held_at` reads `place.base` directly from the page, `flows/fill.py:365` `_seeded_beside` re-reads the page when a prior mark at the address had `carries_raw_text=True`).

### `VG6`: `role` vs `editorial role` vs `reviewer` vs `copy-chief` vs `condenser`/`compact` vs `proofreader`/`review` vs `task-agent`/`managing editor`
- **Phenomena**: Missing distinctions + enum/wire mismatch + doc/config divergence (`M-ROLE-1` through `M-ROLE-5`).
- **Observed overlap and divergence**:
  1. `desk.stages.Role` (`M-ROLE-1`) is closed to the four Stage 4 roles (`ownership-context`, `block-context`, `function-context`, `module-context`), and `desk/topology.py:163` refuses any other role name. As a result, Stage 6 compaction (`SKILL.md:317,698`) builds its topology row as `--stage 6=block-context` (seeding `6_block-context_1.json` with `"role": "block-context"`), then dispatches that copy to `comment-review:comment-review-compact` (`the condenser`), which reads `[roles].compact` (23 terms, vs `[roles]."block-context"`'s 49 terms in `vocabulary.toml`).
  2. `EditCopy.role` (`desk/proof/edit_copy.py:27`: `"the editorial role it was seeded for and that filled it"`) also carries `"copy-chief"` (`CHIEF`) on synthesized `<stage>_chief.json`, which is outside `ROLES`.
  3. `docs/vocabulary.md:152-161` states `"The copy chief becomes its own agent file, separate from the task agent"` and `"Do not add copy chief to vocabulary.toml until that agent file exists"`, whereas `vocabulary.toml:50` already defines `"copy chief"` as `"the task agent, at max turns"` and no `comment-review-copy-chief.md` exists (`docs/the-turn.md:86` calls it `"a seat, not a separate dispatch"`).
  4. `vocabulary.toml:53` defines `reviewer` as `"The identifier for an editorial role, in flags, filenames and report stems"`, while all CLI flags (`--role`) and JSON keys (`"role"`) use `role` rather than `reviewer`.
- **Candidate names / qualifiers**:
  - Distinguish `editorial role` (`ROLES`, the 4 Stage 4 desks), `stage agent` / `seat` (`task-agent` / `managing editor`, `copy-chief`, `condenser` / `compact`, `proofreader` / `review`), and `copy_holder` / `actor` (`ROLES | {"copy-chief"}`).
- **Producer / consumer / boundary sites**: `desk/stages.py:96-140`; `desk/topology.py:162-177`; `desk/proof/edit_copy.py:23-55,124-126`; `desk/proof/disposition.py:32`; `SKILL.md:12-19,313-319,370-377,684-710`; `src/plugin/agents/comment-review-compact.md:1-20`; `vocabulary.toml:49-53,117-423`; `docs/vocabulary.md:147-162`; `scripts/check_vocabulary.py:99-148`.
- **Compatibility constraints**: `ROLES` is enforced on topology TOML in `jacket.json`; agent filenames `comment-review-<role>.md` map 1:1 to `[roles]` keys in `scripts/check_vocabulary.py:130,185`.
- **Boundary counterevidence**: Stage 6 runs `block-context` alone with `cap`, `series = ("b", "c")`, and `admits = ("patch", "drop", "add", "clean", "query")`, and its `EditCopy` never mixes in the same stage fold with Stage `4c`'s `block-context` copy because `_dealt_problems` (`flows/verify.py:683-704`) isolates copies by `copy.stage`.

### `VG7`: `original` vs `manuscript` vs `checkout` / `--repo` vs `root` / `ORIGINAL ROOT` / `PROOF ROOT`
- **Phenomena**: Reintroduced polysemy of `original` + full-tree vs partial-overlay `manuscript` + 3-way `--repo` overload (`M-ORIG-1`, `M-ORIG-2`, `M-MANU-1`, `M-MANU-2`, `M-REPO-1`).
- **Observed overlap and divergence**:
  1. `Process: #396` and `#409` (`docs/vocabulary.md:64`) retired `original` in the run-start sense in favor of `manuscript`, restricting `original` to the text a stage read (`taken_in original`). In 0.2.4 (`Process: #438`, `#443`), `ORIGINAL ROOT` (`SKILL.md:387`; `vocabulary.toml:73`), `original root` (`flows/stage.py:629`), and `original_binder.json` (`flows/stage.py:133`) use `original` in the run-start `<repo>` sense alongside `reads = "original"` (`desk/topology.py:119`). At Stage `4c` or `6`, `ORIGINAL ROOT` is `<repo>` (run-start manuscript), while `original` in `taken_in original` and `decided <addr>: original` is `PROOF ROOT` (`<run-dir>/root4c` or `root6`, with prior stages' edits applied).
  2. `manuscript` denotes both the complete untouched `<repo>` (`M-MANU-1`) and `<run-dir>/manuscript/` (`M-MANU-2`), a partial file overlay of only scoped/untracked/dirty files requiring a detached `git worktree` at `jacket.ref` plus `manuscript-deleted.json` to reconstruct `<repo>` (`flows/jacket.py:377-435`; `write.md:88-94`).
  3. `--repo` (`M-REPO-1`) takes `<repo>` on run-level commands, `<stage-root>` (`PROOF ROOT`) on stage-level commands, and `<PROOF DIR>` (a non-git sparse directory of drafted pages) on `addresses resolve --repo "<PROOF DIR>"` (`references/review.md:37`).
- **Candidate names / qualifiers**:
  - `stage_base` (for `M-ORIG-1`, matching `Place.base`) vs `MANUSCRIPT ROOT` / `manuscript_binder.json` (for `M-ORIG-2`), `manuscript_overlay` (for `M-MANU-2`), and `--root` (for non-git tree resolution in `M-REPO-1`).
- **Producer / consumer / boundary sites**: `vocabulary.toml:73-74`; `docs/vocabulary.md:64`; `flows/stage.py:133,240-260,366-374,398-490,594-633`; `flows/jacket.py:69-73,377-493`; `SKILL.md:32-34,387-388,578,731-735`; `reviewer-brief.md:27-32,108,474,487`; `references/review.md:10,33-38`; `references/write.md:88-95`.
- **Compatibility constraints**: `taken_in --side original`, `reads = "original"` in `jacket.json` topology TOML, `--repo` across CLI commands, and `ORIGINAL ROOT` / `PROOF ROOT` in agent packets and `vocabulary.toml:73`.
- **Boundary counterevidence**: `vocabulary.toml:73` explicitly documents both senses of `original` side by side (`taken_in original` vs `ORIGINAL ROOT`), and `addresses resolve --repo` only resolves file paths under the given root without invoking `git`.

### `VG8`: `source` / `sources`
- **Phenomena**: Homonymous `Source` types across areas + singular/plural JSON key divergence (`"sources"` vs `"source"`) + CLI flag group name (`M-SRC-1` through `M-SRC-4`).
- **Observed overlap and divergence**:
  1. `desk.proof.source.Source` (`TypedDict` `{cite, verbatim, ran}`) and `machine.repo.Source` (`NamedTuple` of file bytes/text/sha) share the class name `Source` (e.g., `flows/lost.py:26,67` imports `machine.repo.Source` and names a dict `sources`, while `flows/chief_copy.py:36` imports `desk.proof.source.Source`).
  2. `Mark`, `Answer`, and `RecastRuling` serialize evidence citations under plural `"sources"`, whereas `references/freeform.md:31,42` and `SKILL.md:647` specify singular `"source": [ { "cite": ..., "verbatim": ... } ]` in `findings.json`.
- **Candidate names / qualifiers**:
  - `Citation` / `SourceCitation` (`M-SRC-1`) vs `FileSource` / `SourceText` (`M-SRC-3`); align or document `"source"` (`M-SRC-2`) vs `"sources"` (`M-SRC-1`); `question_input` (`M-SRC-4`).
- **Producer / consumer / boundary sites**: `desk/proof/source.py:11`; `machine/repo.py:82`; `flows/source.py`; `flows/lost.py:26,67`; `flows/chief_copy.py:36,45-92`; `references/freeform.md:31,42`; `SKILL.md:647`; `commands/human.py:74,135-146`.
- **Compatibility constraints**: `"sources"` on `Mark.FIELDS` is gated by `test_mark_shape.py`; `findings.json` has no Python parser in `src/` (it is read by the task agent at Stage 5 per `SKILL.md:634-665`).
- **Boundary counterevidence**: Area isolation (`.claude/rules/design.md:36-45`) prevents `desk` from importing `machine`, so `desk.proof.source.Source` and `machine.repo.Source` only meet inside `flows/`.

### `VG9`: `settle` / `settled` / `auto-settle` vs `decide` / `decided` vs `close` / `closed`
- **Phenomena**: Semantic drift violating a recorded polysemy resolution (`Process: #333`) + three-object lifecycle overloading of `closed` (`M-SETTLE-1`, `M-SETTLE-2`, `M-DECIDE-1`, `M-CLOSE-1`..`M-CLOSE-3`).
- **Observed overlap and divergence**:
  1. `docs/vocabulary.md:570-590` (`Process: #333`) resolved the polysemy of `settled` by ruling `"claim settled, place decided"` and retiring `"a paragraph stage 5 settled"`. In 0.2.4 (`Process: #437`), `settle` / `settled` / `auto-settle` returned across `passes.py:291,335,495`, `move.py:103`, `master_proof.py:44-45`, `stage.py:1203`, `chief_copy.py:737` (`_reason_for(place, "settled")`), `vocabulary.toml:50,73` (`"settled decisions"`, `"settled changes"`), and `SKILL.md:295,465,585-586` (`"whether settled as decided"`).
  2. `closed` applies to `MasterProof` (`unclosed(proof) == []`), copy-chief `EditCopy` (`"closed copy-chief edit copy"`, which has no `closed` field on `EditCopy`), and `StageEntry.closed` in `jacket.json`.
- **Candidate names / qualifiers**:
  - Keep `settle` strictly for `M-SETTLE-1` (evidence settling a claim/query) and use `decide` / `auto-decide` (`M-DECIDE-1`) for places/moves; qualify `closed master proof`, `synthesized chief copy` (or `stage chief copy`), and `closed stage`.
- **Producer / consumer / boundary sites**: `docs/vocabulary.md:570-590`; `vocabulary.toml:39,50,73,98,103`; `desk/evaluate/passes.py:291,335,495,885`; `desk/evaluate/move.py:103`; `flows/chief_copy.py:737`; `flows/bus.py:288-303`; `flows/stage.py:285-308,800-904,954-986`; `SKILL.md:295,449,456,465,585,668,676`.
- **Compatibility constraints**: `claim.settles` and `--settles` are wire/CLI contracts; `DECIDED` / `decided <address>` and `Closed` in `jacket.json` are persisted/console contracts.
- **Boundary counterevidence**: In code types and console events, `State` uses `STANDS` / `AGREED` grouped as `DECIDED` and `desk/report.py` emits `Decided`, never `Settled`.

### `VG10`: `withdraw` / `withdrawn` vs `clear` vs `stet` vs `decline` / `declined`
- **Phenomena**: Polysemy + asymmetric CLI verb naming (`--withdraw` vs `--clear` vs `--instruction withdraw`) + asymmetric `Place` vs `Move` withdrawal outcomes (`M-WITHDRAW-1`..`M-WITHDRAW-4`, `M-STET-1`, `M-DECLINE-1`, `M-DECLINE-2`).
- **Observed overlap and divergence**:
  1. Removing a draft entry from a JSON file before folding is called `--withdraw` on `mark` (`M-WITHDRAW-1`), but `--clear` on `diff_mark` (`M-WITHDRAW-2`), because `diff_mark --instruction withdraw` (`M-WITHDRAW-3`) files an affirmative turn `WithdrawAnswer` rather than deleting the slot's answer.
  2. In turn evaluation, all-proposers `withdraw` on a changed `Place` does **not** settle on `base`; it restores `prior_sides` and carries the place forward `State.CONTESTED` to `copy-chief` (`passes.py:416-423`), whereas all-movers `withdraw` on a `Move` finalizes `Placement.WITHDRAWN` without consulting `copy-chief` (`move.py:183-184`), and `Placement.WITHDRAWN` is also set when `copy-chief` rejects an open/contested move via `taken_in --side original` (`move.py:228`, `M-WITHDRAW-4`).
  3. `declined` means both a human rejecting an `f`-place matter approval in `human.toml` (which blocks the fold at exit `1`, `M-DECLINE-1`) and an author omitting an address from `proof --jacket --only` at Stage 7b (which leaves that place unset unless a later stage's accepted page-sha depends on it, `M-DECLINE-2`).
- **Candidate names / qualifiers**:
  - Distinguish `unplace` / `clear` (removing an unsubmitted entry from a role's file) from `withdraw` (filing a turn withdrawal); distinguish `mover-withdrawn` from `chief-rejected` (`taken_in original`) if provenance on `Move.placement` is inspected; qualify `declined matter approval` vs `unapproved` / `omitted` `--only` places (matching `flows/stage.py:1123` `unaccepted`).
- **Producer / consumer / boundary sites**: `commands/mark.py:121-130,198-208`; `flows/fill.py:584-642`; `commands/diff_mark.py:78-85,174-181`; `flows/diff_mark.py:267-311`; `desk/evaluate/passes.py:373-374,416-423`; `desk/evaluate/move.py:159-167,183-184,227-228,345-387`; `flows/human.py:204-224`; `flows/stage.py:1056-1133`.
- **Compatibility constraints**: `--withdraw`, `--clear`, `--instruction withdraw`, `--instruction stet`, and `Placement.WITHDRAWN` (`"withdrawn"` on `MasterProof` wire) are public CLI/wire contracts.
- **Boundary counterevidence**: `Move.disposition` is serialized alongside `Move.placement`, allowing a consumer that checks `move.disposition` to tell chief `taken_in original` apart from mover `withdraw`.

### `VG11`: `HumanQuery` / `human question` vs `query` vs `code concern` vs `matter approval`
- **Phenomena**: Missing type/lifecycle distinction under shared `HumanQuery` / `asks the human` / `human.toml` surface (`M-HQ-1` through `M-HQ-4`).
- **Observed overlap and divergence**:
  1. `flows/human.py:42` uses one `HumanQuery` tuple and one console prefix (`asks the human <at>: <role> -- <question>`) for both `human-review-necessary` `query` marks/answers (`M-HQ-2`, `M-HQ-3`) and `f`-place `matter approval` gates (`M-HQ-4`, which `SKILL.md:503` explicitly states `"is not a query"`).
  2. Their post-answer lifecycles diverge sharply: an answered `matter approval` clears directly on `collate --human` / `turn --human` / `disposition --human` (if affirmative) or fails at exit `1` (if non-affirmative), whereas an answered `query` (`question` or `code concern`) keeps `collate --human` and `turn --human` at exit `5` (`ASKS_THE_HUMAN`, printing `answered by the human ...; <role> replaces this query with its mark or answer`) until the role withdraws its `query` and files a real mark/answer (`SKILL.md:507-531`).
  3. A `code concern` (`M-HQ-3`) on a reader-backed page is recorded in `human.toml` (collapsing sibling concerns at `at`), whereas a `code concern` on a freeform file writes no `human.toml` entry and settles directly in the chief's freeform draft (`SKILL.md:485-486,531-533`).
- **Candidate names / qualifiers**:
  - `HumanPrompt` / `HumanAsk` as the union over `HumanQuery` (actual `human-review-necessary` queries, including `CodeConcern`) and `MatterApproval` (`f`-place change approvals), matching `kind_of_query`'s three labels (`"question"`, `"code concern"`, `"matter approval"`).
- **Producer / consumer / boundary sites**: `flows/human.py:42-252,309-456,502-550`; `commands/human.py:246-351`; `flows/verify.py:190-198`; `flows/bus.py:214-219,367-372,559-563`; `commands/check.py:168-175,220-232`; `SKILL.md:471-534`.
- **Compatibility constraints**: `human.toml` `[[answer]]` schema (`role, at, question, answer`) and `asks the human` / `answered by the human` stdout format (asserted by `scripts/smoke_middle.ps1:456-477`).
- **Boundary counterevidence**: `flows/human.py:194,427` `_is_matter_approval` and `kind_of_query` distinguish matter approvals by the `_MATTER_PREFIX` / `_MATTER_CLAUSE` digest template, and `flows/verify.py:84-85` `Admission` already separates `asks` (human queries) from `approvals` (unapproved matter changes) before `flows/bus.py:215-216` merges both into `events.AsksTheHuman`.

### `VG12`: `draft` / `drafts` vs `copy` / `copies` vs `FREEFORM DIR` vs `revise root` / `overlay`
- **Phenomena**: Polysemy + misleading directory naming (`M-DRAFT-1`..`M-DRAFT-3`, `M-COPY-1`, `M-COPY-2`, `M-FREEFORMDIR-1`).
- **Observed overlap and divergence**:
  1. `drafts` denotes compositor-set reader-backed pages in `commands/proof.py:13` and `prove_unchanged --drafts` (`M-DRAFT-1`, also called `revise root` in `flows/revise.py:24` and `PROOF DIR` in `review.md:10`), hand-edited unparsed files in `<run-dir>/freeform/draft/` (`M-DRAFT-2`, called `FREEFORM DRAFTS` in contrast to `PROOF DIR` in `review.md:10`), and single-role preview proofs in `proof --copy` (`M-DRAFT-3`), while `commands/lost.py:35` calls both `<run-dir>/proof` and `<run-dir>/freeform/draft` `overlays` (`"directories of drafts"`).
  2. `copy` denotes both an `EditCopy` JSON container (`M-COPY-1`) and a role's edited freeform source file (`M-COPY-2`, `SKILL.md:112` `"a role's freeform copies"`).
  3. `FREEFORM DIR` (`M-FREEFORMDIR-1`) is passed in every stage-4 and turn packet (`SKILL.md:395,546`) and used by `reviewer-brief.md:184,293,414,487` as the scratch directory for `@path` multiline text files and `proof --copy` output on reader-backed pages, even when the run has zero freeform files (while Stage 6 `compact.md:18` names the same scratch role `<scratch-dir>`).
- **Candidate names / qualifiers**:
  - `set pages` / `proof pages` (`M-DRAFT-1`), `freeform drafts` (`M-DRAFT-2`), `role proof preview` (`M-DRAFT-3`), `edit copy` (`M-COPY-1`) vs `freeform file copy` (`M-COPY-2`), and `SCRATCH DIR` (or `WORK DIR`) vs `FREEFORM DIR` (`M-FREEFORMDIR-1`).
- **Producer / consumer / boundary sites**: `SKILL.md:110-115,395-404,546-548,634-665,704,714-787`; `reviewer-brief.md:43-45,184,293,414,487-491`; `compact.md:18-19,62`; `review.md:10`; `write.md:10-40,66-79`; `commands/proof.py:12-27,59-86`; `commands/lost.py:8,35`; `flows/revise.py:1-25`.
- **Compatibility constraints**: `prove_unchanged --drafts` CLI flag; `FREEFORM DIR`, `FREEFORM DRAFTS`, `PROOF DIR` packet labels in `SKILL.md` and `references/*.md`.
- **Boundary counterevidence**: Within `SKILL.md:98-115`, the handoff table qualifies `edit copy`, `proof, the pages as set`, `a role's freeform copies`, and `freeform/draft/<path>`.

### `VG13`: `binder` (`binder.json` vs `original_binder.json` vs `binder<stage>.json` vs `received binder` vs `_binder_over`)
- **Phenomena**: Missing qualifier distinctions across five `Binder` instances with different redaction, scope, and mutability invariants (`M-BINDER-1` through `M-BINDER-5`).
- **Observed overlap and divergence**:
  1. `vocabulary.toml:23` defines `binder` as `"every PAGE in scope"`, yet the `BINDER` path handed to a dispatched reviewer (`reviewer-brief.md:33`; `SKILL.md:389`) is the **received binder** (`copies/binders/<stage>_<role>_<n>.json`, `M-BINDER-4`), which holds only one shard's pages and only places matching the stage's `series` and `cap` (`deals`).
  2. `<run-dir>/binder.json` (`M-BINDER-1`) is gathered once at Stage 2 solely for `topology --build`, whereas `<run-dir>/original_binder.json` (`M-BINDER-2`) is created at first `stage open` as the immutable checkout baseline -- except `_verify_unseen` (`flows/stage.py:492-545`) overwrites and grows `original_binder.json` mid-run when a mark touches an out-of-scope file (`Process: #443`), while `<run-dir>/binder.json` stays untouched.
  3. Disk binders serialize `RedactedPage` (prose-holding places only), whereas `Binder` in memory (`bind(..., absent=True)` in `flows/revise.py:291`, `M-BINDER-5`) holds `Page` (including empty places).
- **Candidate names / qualifiers**:
  - `scope_binder` (`binder.json`), `baseline_binder` / `original_binder` (`original_binder.json`), `stage_binder` (`binder<stage>.json`), `received_binder` (`copies/binders/<copy>.json`, already established in `flows/fan_out.py` and `flows/verify.py`), and `unredacted_binder` (`absent=True`).
- **Producer / consumer / boundary sites**: `vocabulary.toml:23`; `binder/binder.py:28-86,153-157`; `flows/stage.py:133,390-425,492-545,590-633,1184,1200`; `flows/fan_out.py:received_binder_of`; `flows/verify.py:117-122,262-276,515-565`; `flows/revise.py:267-292`; `SKILL.md:262,306,365,389,412`.
- **Compatibility constraints**: `check --edit-copy --binder` requires the dispatch's `received_binder`, while `collate --jacket` loads both `StageEntry.binder` (`stage_binder`) and each dispatch's `received_binder`.
- **Boundary counterevidence**: `flows/verify.py:262-276,515-565` explicitly labels `"stage binder"` vs `"received binder {i}"` and cross-checks that the union of `received` binders per role equals the stage binder's required places without overlap.

### `VG14`: `open` / `is_open` (Move `Placement.OPEN` vs `UNDECIDED` vs `OpenStage`)
- **Phenomena**: Predicate/enum-member mismatch (`M-OPEN-1` vs `M-OPEN-2`) + stage lifecycle homonym (`M-OPEN-3`).
- **Observed overlap and divergence**:
  - `Placement` (`desk/proof/move.py:33-50`) defines `Placement.OPEN = "open"` (`M-OPEN-1`) alongside `Placement.CONTESTED = "contested"`, and groups both into `UNDECIDED = frozenset({Placement.OPEN, Placement.CONTESTED})`. However, the helper `is_open(move)` (`desk/proof/move.py:164-171`, `M-OPEN-2`) returns `move.placement in UNDECIDED`. Consequently, `"open move"` in code, docstrings, and refusal diagnostics (`flows/bus.py:397,466` `"not an open move"`; `flows/chief_copy.py:4` `"zero open moves"`; `docs/the-turn.md:362`) means `OPEN | CONTESTED`, whereas `"open"` on console `PlacementCarried` lines (`open <origin> -> <destination>` vs `contested <origin> -> <destination>`, `SKILL.md:452,466`; `docs/the-turn.md:498`) means `Placement.OPEN` alone.
- **Candidate names / qualifiers**:
  - `is_undecided(move)` / `"undecided move"` for `move.placement in UNDECIDED` (matching `UNDECIDED` in `desk/proof/move.py:48` and `docs/the-turn.md:36,337`), reserving `Placement.OPEN` for uncontested pending moves.
- **Producer / consumer / boundary sites**: `desk/proof/move.py:33-51,164-171`; `flows/bus.py:296-302,339,395-398,464-468,539,638-648`; `flows/chief_copy.py:4`; `docs/the-turn.md:362,498`; `SKILL.md:452,466`.
- **Compatibility constraints**: `"open"` and `"contested"` are serialized values of `Move.placement` on `MasterProof` and printed prefixes of `PlacementCarried` console lines; `"not an open move"` is an emitted refusal message in `flows/bus.py:397,466`.
- **Boundary counterevidence**: Every runtime branch calls `is_open(move)` or checks `move.placement in UNDECIDED` / `FINAL`, never confusing `move.placement == Placement.OPEN` for `UNDECIDED` in control flow.

### `VG15`: `width` vs `comment wrap` vs `_WRAP_WIDTH = 88`
- **Phenomena**: Hardcoded domain threshold diverging from measured style-sheet vocabulary (`M-WIDTH-1`, `M-WIDTH-2`, `M-WIDTH-3`).
- **Observed overlap and divergence**:
  - `vocabulary.toml:69,72` and `SKILL.md:186-213,595` define `width` as the target repo's published line-width limit measured at Stage 1 into the style sheet alongside `observed comment wrap`, and `compact.md:32-33` wraps to `min(published width, measured comment wrap)`. Meanwhile, 0.2.4's wrap-equivalence unifier in `desk/evaluate/passes.py:519,785-790` defines `_WRAP_WIDTH = 88` (`"Order key preferring <=88-column wraps with fewer lines, then narrower width"`), using a fixed 88-column threshold independent of the target repo's style-sheet `width` or `comment wrap` (compare `.claude/rules/shipped.md:10-12` on hardcoded limits).
- **Candidate names / qualifiers**:
  - Distinguish `published_width` (`M-WIDTH-1`), `measured_comment_wrap` (`M-WIDTH-2`), and `default_wrap_tiebreaker_width` (or style-sheet-supplied `wrap_width`) (`M-WIDTH-3`).
- **Producer / consumer / boundary sites**: `vocabulary.toml:69,72`; `desk/evaluate/passes.py:519,785-805`; `SKILL.md:186-213,595`; `references/compact.md:32-37`; `.claude/rules/shipped.md:10-12`.
- **Compatibility constraints**: `passes.decide` currently receives `(places, moves, turn, *, downstream_readers)` with no style-sheet `width` parameter.
- **Boundary counterevidence**: `_WRAP_WIDTH = 88` in `_rep_key` only breaks ties among sides already proven word-for-word wrap-equivalent by `_wrap_key`; Stage 5's style-sheet sweep (`SKILL.md:593-599`) instructs the copy chief to `recast` any changed place that exceeds Stage 1's recorded `width`.

### `VG16`: `Kind` / `kind`
- **Phenomena**: Undeclared/partially declared class homonymy (`M-KIND-1`, `M-KIND-2`, `M-KIND-3`).
- **Observed overlap and divergence**:
  - `reading.series.Kind` (`reading/series.py:37`, 9 place/segment kinds) and `desk.stages.Kind` (`desk/stages.py:71`, 1 stage kind `EDITORIAL`) share the class name `Kind`. `desk/stages.py:74-84` explicitly warns that `docs/vocabulary.md` is where polysemy is declared and calls an undeclared second sense a defect, yet `docs/vocabulary.md` contains no declaration for `Kind`. `flows/human.py:427` adds a third sense (`kind_of_query`: `"code concern"`, `"matter approval"`, `"question"`).
- **Candidate names / qualifiers**:
  - `PlaceKind` / `SegmentKind` (`M-KIND-1`), `StageKind` (`M-KIND-2`), and `PromptKind` / `HumanAskKind` (`M-KIND-3`), or an explicit polysemy entry in `docs/vocabulary.md`.
- **Producer / consumer / boundary sites**: `reading/series.py:37`; `reading/paragraph.py:67`; `desk/stages.py:71-94,149,183`; `flows/human.py:427-448`; `docs/vocabulary.md:559-569`.
- **Compatibility constraints**: Internal Python enum names; wire format uses `"kind": "editorial"` in topology TOML and `"kind"` on binder row dicts (`binder/page.py`).
- **Boundary counterevidence**: `reading` (leaf) and `desk` (middle) operate on `Paragraph` and `Stage` respectively; no current module imports both `Kind` enums simultaneously.

### `VG17`: `anchor` (`Mark.anchor` / `Paragraph.anchor` vs `AddMark` `claim.anchor` / `mark --anchor`)
- **Phenomena**: Competing type/value meanings on one `AddMark` record (`M-ANCHOR-1` vs `M-ANCHOR-2`), added during collation from `names` (`N7`, `P27`).
- **Observed overlap and divergence**:
  - `vocabulary.toml:20`, `reading/paragraph.py:72-74`, and `Mark.anchor` define `anchor` strictly as a verbatim line of code (never a symbol name), whereas `AddMark` (`claim.anchor`, `mark --anchor`, `reviewer-brief.md:239`) uses `anchor` for a backticked declaration symbol name (`` `compute_rates` ``). `reviewer-brief.md:280-281` conflates both (`"naming that line of code in backticks"`), and `flows/chief_copy.py:111-116` (`_anchor_token`) splits `place.anchor` on whitespace and writes keyword tokens such as `` `def` `` into `claim.anchor`.
- **Candidate names / qualifiers**:
  - `code_anchor` / `anchor_line` (`M-ANCHOR-1`) vs `named_anchor` / `target_symbol` (`M-ANCHOR-2`, matching `AddMark.named_anchor`).
- **Producer / consumer / boundary sites**: `vocabulary.toml:20`; `reading/paragraph.py:72-74`; `desk/proof/mark.py:127-130,146,539-570`; `commands/mark.py:26,131`; `flows/chief_copy.py:111-117,750-760`; `reviewer-brief.md:239,278-281`; `docs/the-mark.md:36,118-119,229`.
- **Compatibility constraints**: `claim` key `"anchor"` on `add` is specified in `docs/the-mark.md:118-119,229` (checked by `tests/gates/test_mark_shape.py` / `test_brief_table.py`) and exposed as `mark --anchor`.

---

## 3. Index

Revision: `923af987166d2706cc0c8d83cb93727d299ed5eb`. Scope: `feat/0.2.4-what-a-reviewer-is-handed` (`src/`, `scripts/`, `tests/gates/`, `docs/`, `AGENTS.md`, `GEMINI.md`, `.claude/rules/`).

| Term / Variant | File:Line | Surrounding Text | Source Role | Meaning Link |
| --- | --- | --- | --- | --- |
| `proof` | `src/comment_review/references/vocabulary.toml:90` | `proof = "Pages as set, pulled to be judged -- what a PROOFREADER reads..."` | definition | `M-PROOF-1` |
| `master proof` | `src/comment_review/references/vocabulary.toml:98` | `"master proof" = "Every place the fold has seen: its base text, the marks on it..."` | definition | `M-PROOF-3` |
| `PROOF ROOT` | `src/plugin/skills/comment-review/references/reviewer-brief.md:29` | `- PROOF ROOT -- your stage's set proof tree, which every path... resolves against` | instruction | `M-PROOF-2` |
| `proof root` | `src/comment_review/flows/stage.py:630` | `f" proof root {root}; binder {binder_path},"` | implementation | `M-PROOF-2` |
| `PROOF DIR` | `src/plugin/skills/comment-review/references/review.md:10` | `PROOF DIR (<run-dir>/proof, or <run-dir>/accepted when selective --only...)` | instruction | `M-PROOF-1` |
| `proof_<name>` | `src/comment_review/flows/stage.py:864` | `proof_stage_dir = jacket_file.parent.resolve() / f"proof_{name}"` | implementation | `M-PROOF-1` |
| `Closed.proof` | `src/comment_review/flows/jacket.py:86` | `proof: the closed proof's path, relative to the jacket file.` | declaration | `M-PROOF-4` |
| `closed.proof` | `src/comment_review/flows/stage.py:287` | `path = resolved_path(closed.proof, jacket_file)` (decoded as chief `EditCopy`) | implementation | `M-PROOF-4` |
| `closed proof` | `docs/the-turn.md:586` | `A stage closes when it is open and the proof is closed... and its returned equals` | documentation | `M-PROOF-4` (stale vs `M-PROOF-3`) |
| `<closed-proof>` | `src/plugin/skills/comment-review/SKILL.md:604` | `disposition --proof "<closed-proof>" --out "<run-dir>/<stage>_chief.json"` | instruction | `M-PROOF-3` |
| `--proof` | `src/comment_review/commands/disposition.py:58` | `ap.add_argument("--proof", required=True, help="the master proof as the last fold...")` | CLI interface | `M-PROOF-3` |
| `Command.PROOF` | `src/comment_review/__main__.py:41` | `PROOF = auto()` -> `commands/proof.py` | declaration | `M-PROOF-5` |
| `DiffMark` | `docs/vocabulary.md:59` | `\| DiffMark \| -> Answer, desk/proof/answer.py. What a role hands back in a turn.` | documentation | `M-DIFFMARK-1` |
| `DIFF_MARK` | `src/comment_review/__main__.py:35` | `DIFF_MARK = auto()` -> `"diff_mark"` | declaration | `M-DIFFMARK-2` |
| `diff_mark` | `src/comment_review/commands/diff_mark.py:1` | `"""The diff_mark command: inspect turn batch slots and file validated answers.` | CLI interface | `M-DIFFMARK-2` |
| `diff-mark` | `docs/decision-log.md:7884` | `All structured containers are written through CLI subcommands (diff-mark, human...` | documentation | `M-DIFFMARK-3` |
| `DiffMark` | `src/comment_review/flows/proof_views.py:3` | `save_copy(out, transcription) .diff (DiffMark and pending human queries)` | documentation | `M-DIFFMARK-4` |
| `Answer` | `src/comment_review/desk/proof/answer.py:54` | `class Answer: """What every answer carries, whatever its name.` | declaration | `M-ANS-1` |
| `HumanAnswer` | `src/comment_review/flows/human.py:51` | `class HumanAnswer(NamedTuple): """One section of the answers file...` | declaration | `M-ANS-2` |
| `load_answers` | `src/comment_review/flows/proof_io.py:166` | `def load_answers(path: Path) -> tuple[tuple[HumanAnswer, ...], list[str]]:` | implementation | `M-ANS-2` |
| `read_answers` | `src/comment_review/desk/proof/answer.py:402` | `def read_answers(where: str, raw: object) -> tuple[dict[int, dict[str, Answer]]...` | implementation | `M-ANS-1` |
| `read_answers` | `src/comment_review/flows/human.py:254` | `def read_answers(text: str, where: str) -> tuple[list[HumanAnswer], list[str]]:` | implementation | `M-ANS-2` |
| `"answer"` | `src/comment_review/desk/proof/disposition.py:86` | `"answer": self.name` (on `Disposition.serialize()`) | wire key | `M-ANS-3` |
| `answer` | `src/plugin/skills/comment-review/SKILL.md:576` | `\| answer \| use it when \| it carries \|` (`taken_in`, `recast`) | instruction | `M-ANS-3` |
| `instruction` | `src/comment_review/references/vocabulary.toml:36` | `instruction = "One of the seven rulings a reviewer may emit: clean, query..."` | definition | `M-INSTR-1` |
| `--instruction` | `src/comment_review/commands/diff_mark.py:83` | `ap.add_argument("--instruction", choices=list(ANSWER_NAMES), ...)` | CLI interface | `M-INSTR-2` |
| `ruling` | `src/comment_review/commands/mark.py:1` | `"""The mark command: one ruling, placed on a role's edit copy from the console.` | documentation | `M-RULING-1` |
| `--ruling` | `src/comment_review/commands/disposition.py:73` | `ap.add_argument("--ruling", choices=RULING_NAMES, help="the chief's ruling...")` | CLI interface | `M-RULING-2` |
| `rulings` | `src/plugin/skills/comment-review/references/reviewer-brief.md:349` | `The author answers a code concern with one of three rulings` | instruction | `M-RULING-3` |
| `raw_text` | `docs/the-mark.md:37` | `\| raw_text \| the paragraph as it stands, verbatim -- what the role's change...` | definition | `M-TEXT-1` |
| `--raw-text` | `src/comment_review/commands/mark.py:139` | `help="for an add or a move: the paragraph as it will read, with the added..."` | CLI interface | `M-TEXT-2` |
| `Slot.raw_text` | `src/comment_review/flows/bus.py:732` | `raw_text=place.text if place.text is not None else place.base` | implementation | `M-TEXT-3` |
| `Paragraph.text` | `src/comment_review/reading/paragraph.py:159` | `def text(self) -> str: """The prose JOINED, so a wrapped claim matches...` | declaration | `M-TEXT-4` |
| `Place.text` | `src/comment_review/desk/proof/place.py:61` | `text: str \| None = None` (decided delimiter-bearing raw text) | declaration | `M-TEXT-5` |
| `Alteration.text` | `src/comment_review/docket/docket.py:56` | `text: the replacement, or None to delete.` | declaration | `M-TEXT-5` |
| `Mark.change` | `src/comment_review/desk/proof/mark.py:373` | `change: the RESULT -- the updated paragraph, as RAW TEXT... On a move it is the snippet` | declaration | `M-TEXT-6` / `M-TEXT-7` |
| `prose` | `src/comment_review/desk/proof/disposition.py:170` | `prose: str` (on `RecastRuling`, `--prose`, `--recast-prose`) | declaration | `M-TEXT-8` |
| `Role` | `src/comment_review/desk/stages.py:96` | `class Role(StrEnum): """The four editorial roles -- a closed set...` | declaration | `M-ROLE-1` |
| `EditCopy.role` | `src/comment_review/desk/proof/edit_copy.py:49` | `role: str` (holds one of `ROLES` or `"copy-chief"`) | declaration | `M-ROLE-2` |
| `6=block-context` | `src/plugin/skills/comment-review/SKILL.md:317` | `--stage 6=block-context --cap 6=<cap> --series 6=b,c --admits 6=...` | instruction | `M-ROLE-3` |
| `condenser` | `src/plugin/agents/comment-review-compact.md:8` | `You are an EDITOR for code comments and documentation. You are the CONDENSER.` | instruction | `M-ROLE-3` |
| `copy chief` | `src/comment_review/references/vocabulary.toml:50` | `"copy chief" = "Who folds the roles' edit copies... the task agent, at max turns..."` | definition | `M-ROLE-4` |
| `copy chief` | `docs/vocabulary.md:159` | `! Do not add copy chief to vocabulary.toml until that agent file exists` | documentation | `M-ROLE-4` (contradicts `vocabulary.toml:50`) |
| `reviewer` | `src/comment_review/references/vocabulary.toml:53` | `reviewer = "The identifier for an editorial role, in flags, filenames..."` | definition | `M-ROLE-5` |
| `original` | `src/comment_review/references/vocabulary.toml:73` | `original = "The text a stage read... In a packet, ORIGINAL ROOT names..."` | definition | `M-ORIG-1` / `M-ORIG-2` |
| `ORIGINAL_BINDER` | `src/comment_review/flows/stage.py:133` | `ORIGINAL_BINDER = "original_binder.json"` | declaration | `M-ORIG-2` / `M-BINDER-2` |
| `manuscript` | `src/comment_review/references/vocabulary.toml:74` | `manuscript = "The text as it stood when THIS RUN began..."` | definition | `M-MANU-1` |
| `MANUSCRIPT` | `src/comment_review/flows/jacket.py:69` | `MANUSCRIPT = "manuscript"` (`snapshot_manuscript` partial overlay) | declaration | `M-MANU-2` |
| `--repo` | `src/plugin/skills/comment-review/references/review.md:37` | `addresses resolve <address> --repo "<PROOF DIR>"` | instruction | `M-REPO-1` |
| `Source` | `src/comment_review/desk/proof/source.py:11` | `class Source(TypedDict): """One source as a mark holds it...` | declaration | `M-SRC-1` |
| `"source"` | `src/plugin/skills/comment-review/references/freeform.md:31` | `"source": [ { "cite": "redacted_pkg/settings.js:7", ... } ]` | example / instruction | `M-SRC-2` |
| `Source` | `src/comment_review/machine/repo.py:82` | `class Source(NamedTuple):` (raw file bytes/text/sha) | declaration | `M-SRC-3` |
| `settle` | `docs/vocabulary.md:571` | `a claim is settled, a place is decided. Ruled 2026-11-22, Process: #333` | documentation | `M-SETTLE-1` |
| `"settled"` | `src/comment_review/flows/chief_copy.py:737` | `reason = _reason_for(place, "settled")` | implementation | `M-SETTLE-2` |
| `auto-settles` | `src/plugin/skills/comment-review/SKILL.md:295` | `collate auto-settles 4a's lone-proposer non-drop marks` | instruction | `M-SETTLE-2` |
| `decided` | `src/comment_review/desk/proof/state.py:35` | `DECIDED = frozenset({State.STANDS, State.AGREED})` | declaration | `M-DECIDE-1` |
| `unclosed` | `src/comment_review/flows/bus.py:288` | `def unclosed(proof: MasterProof) -> list[str]:` | implementation | `M-CLOSE-1` |
| `close_stage` | `src/comment_review/flows/stage.py:799` | `def close_stage(jacket_file: Path, name: str, chief_path: Path, ...)` | implementation | `M-CLOSE-2` / `M-CLOSE-3` |
| `--withdraw` | `src/comment_review/commands/mark.py:121` | `ap.add_argument("--withdraw", action="store_true", ...)` | CLI interface | `M-WITHDRAW-1` |
| `--clear` | `src/comment_review/commands/diff_mark.py:78` | `mode.add_argument("--clear", action="store_true", ...)` | CLI interface | `M-WITHDRAW-2` |
| `WithdrawAnswer` | `src/comment_review/desk/proof/answer.py:215` | `class WithdrawAnswer(Answer): """withdraw: the role takes back its side...` | declaration | `M-WITHDRAW-3` |
| `WITHDRAWN` | `src/comment_review/desk/evaluate/move.py:228` | `elif ruling.taken_side == ORIGINAL: move.movers, move.placement = {}, Placement.WITHDRAWN` | implementation | `M-WITHDRAW-4` |
| `StetAnswer` | `src/comment_review/desk/proof/answer.py:345` | `class StetAnswer(Answer): """stet: the role refuses the move...` | declaration | `M-STET-1` |
| `declined` | `src/comment_review/flows/human.py:210` | `declined: list[Problem] = []` (non-affirmative matter approval) | implementation | `M-DECLINE-1` |
| `_declined_addresses` | `src/comment_review/flows/stage.py:1093` | `def _declined_addresses(copy: EditCopy, only: tuple[str, ...]) -> list[str]:` | implementation | `M-DECLINE-2` |
| `HumanQuery` | `src/comment_review/flows/human.py:42` | `class HumanQuery(NamedTuple):` (holds queries, code concerns, and matter approvals) | declaration | `M-HQ-2` / `M-HQ-3` / `M-HQ-4` |
| `CODE_CONCERN` | `src/comment_review/flows/human.py:64` | `CODE_CONCERN = "code concern"` | declaration | `M-HQ-3` |
| `corrections_to_matter` | `src/comment_review/flows/human.py:109` | `def corrections_to_matter(copies: list[EditCopy], ...)` | implementation | `M-HQ-4` |
| `--drafts` | `src/plugin/skills/comment-review/references/write.md:71` | `prove_unchanged --drafts "<drafts>" --imprimatur "<drafts>/imprimatur.json"` | instruction | `M-DRAFT-1` |
| `FREEFORM DRAFTS` | `src/plugin/skills/comment-review/references/review.md:10` | `any changed FREEFORM DRAFTS (<run-dir>/freeform/draft/<path>)` | instruction | `M-DRAFT-2` |
| `FREEFORM DIR` | `src/plugin/skills/comment-review/references/reviewer-brief.md:184` | `write it under FREEFORM DIR with your file-write tool and pass '@path'` | instruction | `M-FREEFORMDIR-1` |
| `BINDER` | `src/plugin/skills/comment-review/references/reviewer-brief.md:33` | `- BINDER -- your assigned review places...` (receives `copies/binders/<copy>.json`) | instruction | `M-BINDER-4` |
| `_verify_unseen` | `src/comment_review/flows/stage.py:492` | `def _verify_unseen(...): """Verify out-of-scope pages... and grow the original binder.` | implementation | `M-BINDER-2` |
| `is_open` | `src/comment_review/desk/proof/move.py:164` | `def is_open(move: Move) -> bool: return move.placement in UNDECIDED` | implementation | `M-OPEN-2` |
| `_WRAP_WIDTH` | `src/comment_review/desk/evaluate/passes.py:519` | `_WRAP_WIDTH = 88` | declaration | `M-WIDTH-3` |
| `Kind` | `src/comment_review/reading/series.py:37` | `class Kind(StrEnum):` (9 place kinds on a page) | declaration | `M-KIND-1` |
| `Kind` | `src/comment_review/desk/stages.py:71` | `class Kind(StrEnum): """What a stage hands back. EDITORIAL...` | declaration | `M-KIND-2` |

---

## 4. Uncertain meanings and naming alternatives

1. **Whether `copy chief` is permanently a seat of `task-agent` or still slated for a dedicated agent file (`VG6`)**:
   - `docs/vocabulary.md:152-160` declares `"The copy chief becomes its own agent file, separate from the task agent"` and `"Do not add copy chief to vocabulary.toml until that agent file exists"`.
   - `docs/the-turn.md:86` declares `"The chief may be the task agent wearing that hat. The role is a seat, not a separate dispatch"`, and `vocabulary.toml:50` defines `"copy chief"` as `"the task agent, at max turns"`.
   - Naming alternatives remain open between treating `copy-chief` as a dispatched `[roles]` entry vs documenting it in `docs/vocabulary.md` as a non-dispatched seat on `task-agent`.
2. **Whether `DiffMark` is retired only as a Python class name or also as a domain noun (`VG2`)**:
   - `docs/vocabulary.md:59` retires `DiffMark` in favor of `Answer`, whereas `Process: #434` and `#436` (`docs/decision-log.md:7884,7929`) explicitly restored the `diff_mark` CLI subcommand and refer to turn answers as `DiffMark` answers, while `flows/proof_views.py:3,5` uses `DiffMark` for `.diff` unified view hunks.
   - Alternatives: keep `Answer` for the domain type and `diff_mark` strictly for the CLI tool (retiring `DiffMark` in `proof_views.py`), or adopt `diff mark` across the turn answer domain.
3. **Whether Stage 6 `compact` is intended to become a `desk.stages.Role` member or remain an alias configuration of `block-context` (`VG6`)**:
   - `SKILL.md:317` passes `--stage 6=block-context` while `SKILL.md:698` dispatches `comment-review-compact` with `[roles].compact`. It is unsettled in the docs whether `Role` (`desk/stages.py:96`) purposefully excludes `compact` so `Stage` stays restricted to the four editorial roles, or whether `"role": "block-context"` on `6_block-context_1.json` is an interim workaround.
4. **Whether `Closed.proof` in `jacket.json` keeps the wire key `"proof"` for format-1 compatibility or is an incomplete rename from `MasterProof` to `chief` (`VG1`)**:
   - `flows/jacket.py:76,82-92,144` uses `FORMAT = 1` and `Closed(proof=..., sha256=...)`, while `commands/stage.py:51` switched to `--chief` and `flows/stage.py:285-308` decodes `closed.proof` strictly as `EditCopy(role="copy-chief")`.

---

## 5. Questions for the review perspectives

### Workflow and behavior (`W`)
- **Q-W1 (`VG11`)**: In `SKILL.md:479-534` and `flows/human.py:109-224,309-375`, `HumanQuery` unifies `human-review-necessary` queries (`question` and collapsed `code concern`) with `f`-place `matter approval` prompts, even though an answered `matter approval` clears immediately on `collate --human` / `turn --human` / `disposition --human` while an answered `query` keeps exiting `5` (`ASKS_THE_HUMAN`) until the asking role withdraws and replaces it (and freeform code concerns skip `human.toml` altogether). Does every workflow branch (including turn-time `f`-place rewrites, chief `f`-place `recast`s, and collapsed multi-role code concerns) transition cleanly without stranding the task agent at exit `5` or exit `1`?
- **Q-W2 (`VG10`)**: In `desk/evaluate/passes.py:416-423` (`Process: #436`), when all proposing roles `withdraw` on a changed `Place`, evaluation restores `prior_sides` and carries the place forward `State.CONTESTED` (`owed=()`) to `copy-chief`; in `desk/evaluate/move.py:183-184`, when all movers `withdraw` on a `Move`, evaluation finalizes `Placement.WITHDRAWN` without carrying to `copy-chief`. Does this `Place` vs `Move` withdrawal asymmetry match the turn workflow in `docs/the-turn.md:267-283` and `SKILL.md:562-579` (especially if `copy-chief` attempts `taken_in --side <withdrawn-role>` on the restored `prior_sides`)?
- **Q-W3 (`VG7`)**: In `references/write.md:88-95` (Stage 7b Step 2 local validation) vs `SKILL.md:731-735` (Stage 7a freeform build), Stage 7a builds `<run-dir>/freeform-build` from `<pre-edit ref>` + `<run-dir>/manuscript/`, whereas Stage 7b builds `<run-dir>/build` from `git stash create` (the current working tree) **and then also** overlays `<run-dir>/manuscript/` and deletes `manuscript-deleted.json`. Given `Process: #443`'s invariant that reviewed files in `<repo>` stay byte-identical while out-of-scope files in `<repo>` may have been edited mid-run (`Process: #443` / `0.2.4-restore-desk-cli-backend.md` P2), can overlaying `<run-dir>/manuscript/` (which snapshots every tracked file differing from `ref` at run start, `flows/jacket.py:437-482`, not only scoped files!) overwrite out-of-scope edits in `<run-dir>/build` during baseline validation?
- **Q-W4 (`VG15`)**: In `desk/evaluate/passes.py:519,785-805`, `_unify_wraps` selects a winning side using hardcoded `_WRAP_WIDTH = 88` without knowing the repo's Stage 1 `width` or `observed comment wrap` (`SKILL.md:186-213`). If a target repo's published `width` is narrower (e.g., 72 or 79 columns) or wider (e.g., 100 columns), how does `_unify_wraps`'s 88-column representative interact with Stage 5's style-sheet `recast` sweep (`SKILL.md:593-599`) and Stage 6 compaction (`compact.md:32-33`)?

### Architecture and ownership (`A`)
- **Q-A1 (`VG6`)**: `desk/stages.py:96-125` restricts `Role` to the four Stage 4 editorial roles, forcing Stage 6 compaction to masquerade in `jacket.json` topology and `EditCopy.role` as `block-context` (`SKILL.md:317`) while dispatching `comment-review-compact` (`SKILL.md:698`) with `[roles].compact` (`vocabulary.toml:384`), and `EditCopy.role` also holds `"copy-chief"` (`flows/chief_copy.py`, `flows/stage.py:835`) outside `Role`. Which component owns the closed set of valid copy-holding actors vs dispatched agents, and does overloading `block-context` onto Stage 6 blur ownership in `MasterProof`, `Schedule.role` (`flows/revise.py:294` `_set_by`), or audit provenance (`SKILL.md:798`)?
- **Q-A2 (`VG13`, `VG7`)**: `<run-dir>/binder.json` (Stage 2), `<run-dir>/original_binder.json` (first `stage open`, later mutated in place by `_verify_unseen` at `flows/stage.py:492-545`), `<run-dir>/binder<stage>.json`, and `<run-dir>/manuscript/` all track baseline/scope state across `flows/jacket.py` and `flows/stage.py`. Who is the single authoritative owner of the run's baseline file set and hashes when an out-of-scope file enters via a cross-file `move`?
- **Q-A3 (`VG1`)**: `Process: #435` gated `flows/transcribe.py` against importing `MasterProof` so `EditCopy(role="copy-chief")` is the single door into `Docket`, while `flows/chief_copy.py` (`synthesize_chief_copy`) reconstructs composite `Mark`s (`MoveMark` + synthetic `PatchMark`/`DropMark`s) from `MasterProof` and re-runs `flows.verify.admit` (`Fold`) to prove round-trip equivalence, and `transcribe_copy` then runs `admit` (`Fold`) a third time on `stage close` and a fourth time on `proof --jacket`. Is stage-close verification owned by one boundary or duplicated across `chief_copy`, `stage.close_stage`, and `stage.replay`?

### Domain and contracts (`D`)
- **Q-D1 (`VG1`)**: In `flows/jacket.py:82-109,144,228-238`, `Closed.proof` (`stages.<stage>.closed.proof`) is typed and documented as `"the closed proof's path"`, and `docs/the-turn.md:570-614` still states `stage close` checks `proof.returned` against `dispatched` and records the closed `MasterProof`, whereas `flows/stage.py:285-308,828-904` requires an `EditCopy(role="copy-chief")` and checks `chief_copy.dispatched`. Do all producers, consumers, error messages (`UnreadableInput` docstrings/messages), and governing specs (`docs/the-turn.md`) agree on the contract of `StageEntry.closed`?
- **Q-D2 (`VG4`, `VG3`)**: `Answer` uses wire key `"instruction"` (`desk/proof/answer.py:105`, 8 values) while `vocabulary.toml:36` and `EditCopy.admits` (`desk/proof/edit_copy.py:181`) define `instruction` as the 7 `Mark` instructions; meanwhile `Disposition` uses wire key `"answer"` (`desk/proof/disposition.py:86`, 2 values) while `commands/disposition.py:73` calls the flag `--ruling` and `SKILL.md:576` calls it `answer`. Do any validation boundaries, error messages, or agent instructions leak one closed set's contract into another?
- **Q-D3 (`VG5`)**: `raw_text` means pre-edit base on 5 marks, post-edit destination paragraph on `add`/`move`, and composed candidate text on `composition` turn `Slot`s; `change` means whole paragraph on 3 marks + `Rewrite` answers, and substring `snippet` on `add`/`move`; `prose` means whole paragraph on `RecastRuling` (allowing `""` to drop, unlike `Rewrite.change`). Does `flows/chief_copy.py` preserve every `Mark` classifier contract (`docs/the-mark.md:100-170`, including `quotes_original` uniqueness, `MoveMark` snippet subtraction, `AddMark` backticked `named_anchor` token synthesis at `chief_copy.py:111-117`, and `correct` dropped-word advisory notes) for every valid `MasterProof` state (such as chief `recast`s, multi-role compositions, wrap unifications, and partial moves)?
- **Q-D4 (`VG8`)**: `references/freeform.md:31,42` and `SKILL.md:647` define the freeform `findings.json` citation list field as singular `"source"`, whereas `Mark`, `Answer`, and `RecastRuling` use plural `"sources"`. Does any tool, gate, or prompt consumer expect `"sources"` on freeform findings or `decided_<stage>.json`?

### Implementation and patterns (`I`)
- **Q-I1 (`VG3`, `VG8`)**: Three different functions are named `read_answers` / `load_answers` across two completely different domain types (`desk/proof/answer.py:402` `read_answers` -> turn `Answer`s; `flows/human.py:254` `read_answers` -> `human.toml` `HumanAnswer`s; `flows/proof_io.py:166` `load_answers` -> `human.toml` `HumanAnswer`s, while turn answer files are loaded via `load_value` + `returned_slots_of` + `answers_of` in `commands/turn.py`, `commands/check.py`, `commands/human.py`, and `flows/diff_mark.py`). Is turn-answer file loading and shard merging duplicated across those four callers instead of sharing a typed loader in `flows/proof_io.py` / `flows/answers.py`?
- **Q-I2 (`VG12`, `VG7`)**: Reviewers are handed `FREEFORM DIR` (`<run-dir>/freeform/<stage>_<role>_<n>`) as their general scratch directory for `@path` multiline arguments and `proof --copy` previews even when reviewing zero freeform files (`reviewer-brief.md:184,414,487`), while Stage 4/5 freeform steps (`SKILL.md:421,634-665`) inspect `<FREEFORM DIR>/<path>` and `findings.json`, and `stage open` / `replay` overlay `<run-dir>/freeform/draft/`. Can leftover scratch `.txt` or `<FREEFORM DIR>/proof` files collide with freeform file inspection or `stage reopen` cleanup (`flows/stage.py:679`)?

### Names and purpose (`N`)
- **Q-N1 (`VG2`)**: `DiffMark` is listed as retired in `docs/vocabulary.md:59` (`-> Answer`), spelled `diff_mark` in `COMMANDS` and shipped skill prose, spelled `diff-mark` and `DiffMark` in `docs/decision-log.md` (`#434`, `#436`, `#441`) and `docs/plans/0.2.4-restore-desk-cli-backend.md`, and used in `flows/proof_views.py:3,5` to name `.diff` unified view hunks. Where do these names misrepresent their items across `docs/`, `flows/proof_views.py`, and the CLI?
- **Q-N2 (`VG1`, `VG7`)**: At Stage `4a`, `PROOF ROOT` (`reviewer-brief.md:29`: `"your stage's set proof tree"`) points to `<repo>` (`ORIGINAL ROOT`, the untouched manuscript with no set proof), while at Stage `4c`, `original` (`taken_in original`) refers to `PROOF ROOT` (`root4c`) rather than `ORIGINAL ROOT` (`<repo>`), and `Stage 8` (`review.md:10,37`) passes `--repo "<PROOF DIR>"` where `PROOF DIR` is neither a git repo nor `PROOF ROOT`. Do these root/proof names misrepresent what each directory holds to the agents reading the packets?
- **Q-N3 (`VG9`, `VG14`, `VG16`)**: Check three documented vocabulary rules against current code and prose: (a) `settle` / `auto-settle` used for places and moves in 0.2.4 (`chief_copy.py:737`, `passes.py:291`, `SKILL.md:295,585`, `vocabulary.toml:50,73`) against `Process: #333` (`docs/vocabulary.md:571`: `"a claim is settled, a place is decided"`); (b) `is_open(move)` (`desk/proof/move.py:164`) and `"not an open move"` (`flows/bus.py:397,466`) meaning `Placement.OPEN | Placement.CONTESTED` (`UNDECIDED`) while console output prints `open` vs `contested`; and (c) `desk/stages.py:74-84` claiming `docs/vocabulary.md` records `Kind`'s polysemy when `docs/vocabulary.md` has no `Kind` entry.

---

## 6. Coverage

- **Files and components semantically examined**:
  - Governing requirements and plans: `docs/plans/0.2.4-restore-desk-cli-backend.md`, `docs/plans/0.2.4-restore-desk-cli-systems.md`, `docs/plans/0.2.4-restore-desk-cli-agents.md`, `docs/vocabulary.md` (complete, lines 1-593), `docs/the-turn.md` (complete, lines 1-692), `docs/the-mark.md` (complete, lines 1-382), `docs/limitations.md`, `docs/gates.md`, `docs/decision-log.md` (recent 0.2.4 rulings `#432`..`#443` plus targeted searches for `#33`, `#86`, `#333`, `#385`, `#396`, `#409`), `docs/design/README.md`, `docs/design/binder/README.md`, `docs/design/concordance/README.md`, `docs/design/results/README.md`, `AGENTS.md`, `GEMINI.md`, `.claude/rules/agents.md`, `.claude/rules/backend.md`, `.claude/rules/design.md`, `.claude/rules/shipped.md`.
  - Shipped vocabulary and plugin prose: `src/comment_review/references/vocabulary.toml` (all 76 definitions and 8 `[roles]` lists), `src/plugin/skills/comment-review/SKILL.md` (all 855 lines), `references/reviewer-brief.md` (all 520 lines), `references/compact.md`, `references/review.md`, `references/write.md`, `references/freeform.md`, and all 6 `src/plugin/agents/*.md` files.
  - Shipped Python implementation: `src/comment_review/__main__.py`, `read_from.py`, `binder/binder.py`, `docket/docket.py`, `reading/context.py`, `reading/paragraph.py` (lines 55-230), `desk/stages.py`, `desk/topology.py`, `desk/answers/table.py`, `desk/dispositions/table.py`, `desk/evaluate/passes.py` (lines 1-800), `desk/evaluate/move.py`, `desk/proof/mark.py` (lines 1-800), `desk/proof/answer.py`, `desk/proof/disposition.py`, `desk/proof/edit_copy.py`, `desk/proof/master_proof.py`, `desk/proof/place.py`, `desk/proof/move.py`, `desk/proof/state.py`, `desk/proof/source.py`, `flows/chief_copy.py` (lines 1-800), `flows/diff_mark.py`, `flows/human.py`, `flows/stage.py` (all 1260 lines), `flows/jacket.py`, `flows/answers.py`, `flows/proof_views.py`, `flows/transcribe.py`, `flows/bus.py`, `flows/revise.py`, `flows/verify.py`, `flows/proof_io.py`, `flows/fill.py`, `flows/lost.py`, and CLI modules `commands/{collate,turn,disposition,diff_mark,human,stage,proof,check,mark,report,lost}.py`.
  - Dev scripts and gates: `scripts/check_vocabulary.py`, `scripts/vocabulary_sweep.py`, `scripts/retired_words.toml`, `scripts/smoke_middle.ps1` (lines 1-800 + concordance hits), `tests/gates/{test_agent_tools,test_shipped_no_backdoors,test_skill_commands}.py`; executed `uv run python scripts/check_vocabulary.py` and `uv run python scripts/vocabulary_sweep.py` read-only.
- **Collection filters and concordance baseline**:
  - Regex concordance scan ran over 320 scoped files (`src/`, `scripts/`, `docs/`, `tests/gates/`, `.claude/rules/`, `AGENTS.md`, `GEMINI.md`), excluding `__pycache__/`, gitignored `corpora/`, `prototype/` (explicitly reference-only / non-shipping per `AGENTS.md`), and non-gate unit test bodies under `tests/test_*.py`. Frequency observations are repository counts without an external natural-language corpus baseline.
- **Indexed vs semantically examined occurrences and coverage gaps**:
  - High-frequency terms (`role` 3,741 hits; `answer` 2,347 hits; `proof` 2,051 hits; `binder` 1,771 hits; `source` 1,701 hits; `instruction` 1,097 hits; `ruling` 862 hits; `settled` 803 hits) were indexed across all 320 scanned files and semantically examined at all definition sites, container boundaries, CLI parsers, plugin prompts, and 0.2.4 changed modules; historical occurrences in earlier sections of `docs/decision-log.md` (lines 1-7800), `docs/history.md`, `TODO/completed/*.md`, `evals/`, `evidence/`, and language reader internals (`src/comment_review/reading/python/**`, `src/comment_review/reading/rust/**`, `src/comment_review/results/galley.py`, `src/comment_review/results/compositor.py`) were indexed or sampled rather than read line-by-line.
  - `plugins/comment-review/` (generated release output of `scripts/release.py`, not rebuilt between releases per `.claude/rules/shipped.md:36-41`) was excluded in favor of `src/`.

---

## 7. Collated additions, corrections, and group statuses

- **Collation corrections to existing meanings**:
  - `VG1` / `VG9` (`MasterProof.returned`): `MasterProof.returned` (`src/comment_review/desk/proof/master_proof.py:42,56,286`) is populated identically to `dispatched` by `src/comment_review/commands/collate.py:143-144` and serialized on disk with zero production readers across `src/`, while `src/comment_review/flows/chief_copy.py:879` copies `proof.dispatched` into `chief.dispatched` (`D7`, `I8`, `P24`).
  - `VG6` / `VG11` (`CHIEF` and collapsed `code concern`): Verified `CHIEF = "copy-chief"` in both `src/comment_review/desk/proof/disposition.py:32` and `src/comment_review/flows/chief_copy.py:20,874`. `src/comment_review/flows/human.py:321-323` and `src/plugin/skills/comment-review/references/reviewer-brief.md:515` treat `role = "copy-chief"` in `human.toml` as the canonical collapsed multi-role `code concern` actor, whereas `src/comment_review/commands/human.py:338-342` writes `chosen.role` (the first matching reviewer role) and never `"copy-chief"` (`W3`, `D3`, `P4`).

| Group | Collated status | Perspectives behind it | Not examined by |
| --- | --- | --- | --- |
| `VG1` | demonstrated effect (`P1`, `P13`, `P24`) | workflow, architecture, domain, implementation, names | none |
| `VG2.1` (runtime `Command.DIFF_MARK` `diff_mark` vs turn `Answer` domain type) | reliable boundary | workflow, architecture, domain, implementation, names | none |
| `VG2.2` (`DiffMark` retirement in `docs/vocabulary.md:59`, `.diff` view misnomer in `proof_views.py:3-5`, and `diff-mark` plan/decision-log spelling) | demonstrated effect (`P32`; isolated `D9`/`N13`, `N18`) | domain, implementation, names | none |
| `VG3` | demonstrated effect (`P16`, `P28`) | architecture, domain, implementation, names | none |
| `VG4` | demonstrated effect (`P3`, `P7`, `P28`) | domain, implementation, names | none |
| `VG5` | demonstrated effect (`P1`, `P2`, `P26`) | workflow, architecture, domain, implementation, names | none |
| `VG6` | demonstrated effect (`P4`, `P8`, `P32`) | workflow, architecture, domain, names | none |
| `VG7` | demonstrated effect (`P11`, `P13`, `P29`) | workflow, architecture, implementation, names | none |
| `VG8` | demonstrated effect (`P9`, `P33`) | workflow, architecture, domain, names | none |
| `VG9` | demonstrated effect (`P5`, `P24`, `P32`) | domain, names | none |
| `VG10.1` (`withdraw` / `withdrawn` vs `--clear` across `mark`, `diff_mark`, `Place` escalation, and `Move` `Placement.WITHDRAWN`) | demonstrated effect (`P30`) | names | none |
| `VG10.2` (`stet` reader placement refusal and `declined` matter approval vs `--only` omitted addresses) | reliable boundary | workflow, architecture, domain, implementation, names | none |
| `VG11` | demonstrated effect (`P2`, `P4`) | workflow, architecture, domain, implementation, names | none |
| `VG12` | demonstrated effect (`P9`, `P13`, `P14`) | workflow, architecture, domain, implementation, names | none |
| `VG13.1` (`original_binder.json` baseline scope vs `jacket.scope`/`close_stage`, and packet `BINDER` vs `vocabulary.toml:23`) | demonstrated effect (`P10`, `P29`) | workflow, architecture, names | none |
| `VG13.2` (`stage_binder` vs per-dispatch `received_binder` vs in-memory `absent=True` `Binder` verification) | reliable boundary | domain, implementation | none |
| `VG14.1` (`is_open(move)` and `"not an open move"` denoting `UNDECIDED` vs `Placement.OPEN`) | demonstrated effect (`P31`) | names | none |
| `VG14.2` (`OpenStage` run-stage lifecycle vs `Move` placement) | reliable boundary | workflow, architecture, domain, implementation, names | none |
| `VG15` | demonstrated effect (`P21`) | workflow, implementation, names | none |
| `VG16.1` (runtime separation across `reading.series.Kind`, `desk.stages.Kind`, and `flows.human.kind_of_query`) | reliable boundary | workflow, architecture, domain, implementation | none |
| `VG16.2` (undeclared `Kind` polysemy contradicting `desk/stages.py:74-84` and `docs/vocabulary.md`) | demonstrated effect (`P32`) | architecture, domain, names | none |
| `VG17` (`anchor`: verbatim code line `Paragraph.anchor`/`Mark.anchor` vs backticked symbol `AddMark` `claim.anchor`) | demonstrated effect (`P27`) | names | workflow, architecture, domain, implementation |
