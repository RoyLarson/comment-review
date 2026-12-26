# Solution Candidates for P22 (`P22-agent-2`)

## Stepping back: Impossible by design

Soft-wrap conflicts and cross-boundary inconsistencies exist because `differences.compose` diffs raw physical lines and raw comment-continuation tokens (`"\n"`, `"#"`, `"*"`, indentation), treating soft line breaks inside a reflowable prose run as literal word-level edits, while `_unify_wraps` sits as a pre-filter at only one of four composition sites (`desk/evaluate/passes.py:_from_sides`) and compares only whole-paragraph equality (`_wrap_key`).

P22 becomes **impossible by design** when:
1. A comment/docstring paragraph's **content and structural grammar** (indentation, comment/docstring delimiter frame, blank-line section breaks, list/heading/field starts, verbatim fenced-code/doctest/table lines, and prose word/punctuation tokens) is separated in representation from **soft-wrap joints** (whether two consecutive words in one reflowable prose run -- or a delimited opener/closer and its body -- are separated by `" "` or by `"\n" + continuation_prefix`); and
2. **One leaf-level wrap-aware composition operation** over that representation is the sole entry point used by single-role mark composition (`composed_side`), multi-entry `--append` turn rewrites (`_one_answer`), cross-role side folding (`_from_sides`), and Stage 5 `synthesize_chief_copy` companion-mark verification.

### Approaches explored and dropped

- **Dropped -- Call whole-paragraph `_unify_wraps` at all composition sites before raw `differences.compose`**: Fixes identical-word wraps in `composed_side` and `_one_answer`, but fails Criterion 3 whenever Proposal A edits sentence 1 and re-wraps untouched sentence 2 while Proposal B edits sentence 3 (or Proposal A only re-wraps `base` while Proposal B edits words): `_wrap_key(A) != _wrap_key(B)`, so `_unify_wraps` is a no-op, and raw `differences.compose` either raises `CannotCompose` when shifted `\n# ` tokens overlap a multi-word edit or silently splices both sides' line breaks together into ragged 1-2 word runt lines.
- **Dropped -- Pure AST block-tree 3-way merge with unconditional `textwrap.wrap` re-rendering**: Parsing `Fragment -> Section -> Block` as a rigid tree and re-wrapping every edited `ProseRun` from scratch fails in two places in the real machinery: (a) when one proposal splits a paragraph (`JOINT -> SECTION_BREAK`) while another edits a word in the second sentence, block-level tree alignment treats the 1-section -> 2-section split and the 1-section word edit as a whole-section conflict; and (b) unconditionally re-wrapping touched `ProseRun`s collapses intentional short-line comments like `base = "# one\n# two\n# three\n"` (`# 1\n# two\n# 3\n` in `tests/test_passes.py:583-595, 1618-1668`) onto a single line `# 1 two 3\n`.

---

## Candidate 1: Leaf-Consolidated Soft-Joint Canonical Token Composition (`reading` + `differences`)

### How it works and how it changes the machinery

1. **Move comment-wrap structure parsing out of `desk` into `reading/` (`src/comment_review/reading/comment.py` and `src/comment_review/reading/prose.py`)**:
   - Delete the 260 lines of near-copied delimiter stripping and structural run parsing in `src/comment_review/desk/evaluate/passes.py:46-53, 520-783` (`_scanned_delimiter`, `_literal_delimiter`, `_delimited_body`, `_line_comment_body`, `_fragment_opener_and_body`, `_docstring_fragment_opener`, `_section_runs`), removing `desk`'s direct imports of `reading.rust.scanner.comment_scanner` and `reading.docstring.first_literal`.
   - Have `reading/comment.py` (`comment_form` / `Fragment`, which already computes `starts[0] += len(indent + op)` at line 706, fixing single-line Rust `/* ... */` closer slicing `C1`) expose each fragment's parsed delimiter frame (`first_indent`, delimiter kind/opener/closer/parenthesisation, `lead`, continuation `rest`, closing `trail`, `suffix`, `anchor_width`) and raw byte offsets of stripped body lines, paired with one structural section-run segmenter in `reading/prose.py` partitioning each non-blank section into `VerbatimRun` (code fences tracking fence character and length, `>>>`/`...` doctests and intra-section output, `|` table rows) and `ProseRun` (headings, `:` headers, bullets, numbered items, `name:`/`**name**:`/`:field:` entries, and paragraphs, with exact raw offsets for every soft-wrap joint).

2. **Provide one shared wrap-equivalence and wrap-aware composition service in `src/comment_review/differences.py`**:
   - Add `wrap_key(address, anchor, text)`, `unify_wraps(address, anchor, sides, *, wrap_width=88)`, and `compose_comment(address, anchor, base, sides, *, newline="\n", wrap_width=88)` in `differences.py` (a leaf importing the `reading` leaf; permitted by `.claude/rules/design.md:39` and `tests/test_areas.py:153-174`).
   - Normalize `constants.LINE_BREAK` (`\r\n` / `\r` -> `\n`) on `base` and `sides` up front and restore `newline` at return, matching `differences.compose` (`differences.py:209-218`).
   - **Step A -- Deterministic whole-paragraph unification (`unify_wraps`)**:
     - Group `sides` by `wrap_key(address, anchor, side)` and pick `min(candidates, key=_rep_key)` for each equivalence class (accounting for `len(anchor)` on line 0 of `c`-series trailing comments, matching `Fragment.cut` at `reading/comment.py:89`).
     - If `len(set(unified.values())) == 1`, return that representative directly. A single proposal that only re-wraps `base` (`len == 1`) returns its exact re-wrapped text (`text != base`, Criterion 5).
   - **Step B -- Soft-joint canonical token stream merge**:
     - When `base` (if non-empty) and all non-empty `sides` parse as valid comments/docstrings at `(address, anchor)`:
       - Treat any side with `wrap_key(side) == wrap_key(base)` as contributing zero word/structure edits against `base` (recording its wrap layout/width preference rather than emitting shifted line-break edits), so a pure re-wrap of `base` never conflicts with another proposal's word edit (Criterion 3).
       - Partition `base` and each remaining distinct side into a lossless sequence of `CanonicalToken(key, raw)` items (`"".join(t.raw for t in tokens) == text`):
         - **Frame scoping**: Each fragment's prose/structural tokens carry `(first_indent, delimiter_key)` in `key`, so proposals that disagree on leading indentation (`"    #"` vs `"#"`), comment delimiter (`"/*"` vs `"/**"`, `"///"` vs `"//"`), or docstring quote/parenthesisation (`'"""'` vs `"'''"`) conflict automatically, while dropping one fragment in a multi-fragment Rust comment still composes cleanly with a word edit in a surviving fragment.
         - **Structural & verbatim preservation**: Blank-line separators emit `SECTION_BREAK` keys; transitions between distinct `ProseRun`s or `VerbatimRun`s emit `RUN_BREAK` keys; `VerbatimRun` lines emit exact whitespace/character/newline tokens (`key == raw`); empty string `""` (whole-paragraph drop) emits `()` whereas an empty marker `"# \n"` emits literal marker tokens.
         - **Soft-wrap invariance**: Inside a `ProseRun`, any inter-word whitespace or soft line break + continuation marker (`" "`, `"  "`, `"\n    # "`, `"\n     * "`, `"\n        "`), as well as delimited `OpenerJoint` (after `/*` or `"""`) and `CloserJoint` (before `*/` or `"""`), emits a `SoftJoint` key (`("joint", first_indent, delimiter_key)`). Soft-wrap shifts on untouched words therefore produce `equal` opcodes (`0` edits) in `SequenceMatcher`.
       - Diff each side's `CanonicalToken` keys against `base`:
         - Deduplicate operations by `(i1, i2, tuple(t.key for t in replacement))`, choosing the raw replacement tokens from the best-wrapped proposer via `_rep_key` when two sides make the same multi-word edit with different internal wraps.
         - Coalesce pure deletions (`replacement == ()`) whose overlap consists solely of `SoftJoint` tokens (preserving adjacent multi-drop composition such as dropping line 2 and line 3 of `# one\n# two\n# three\n`).
         - Raise `CannotCompose` whenever two distinct edits `_meet` on any word, punctuation, verbatim, delimiter, or structural token (or insert distinct tokens at the same position).
       - **Layout reconstruction & lexical postcondition**:
         - Join `.raw` tokens from `merged_tokens`. When no side re-wrapped `base` and every touched `ProseRun` stays within the effective wrap width (and preserves single-line vs multi-line delimiter coherence), keep the joined raw tokens untouched (preserving intentional short-line layouts like `# 1\n# two\n# 3\n` byte-for-byte).
         - Whenever a touched `ProseRun` overflows the effective width, mixes single-line delimited openers/closers with multi-line body joints, or combines a word edit with a base-equivalent re-wrap proposal, re-flow only that touched `ProseRun` through `Fragment`'s own `(lead, rest, trail, anchor_width)` `textwrap.wrap` formatter (`reading/comment.py:233-253`).
         - Assert `wrap_key(address, anchor, result)` matches the merged canonical key (raising `CannotCompose` if re-reading through `comment_form` ever disagrees), proving by construction that `result` is valid raw comment syntax for `(address, anchor)`.
     - Fallback for non-comment synthetic slices (such as `flows/chief_copy.py:_move_complement`'s markerless `" second."` token complement): when a side is not a valid standalone comment of `address`'s grammar, fall back to raw `_compose_tokens(base, sides)`.

3. **Route all four composition boundaries through `compose_comment` / `unify_wraps`**:
   - `src/comment_review/desk/evaluate/passes.py:composed_side` (lines 79-115) & `sides_of` (line 157): pass `address=place.address, anchor=place.anchor` (falling back to `filed[0].mark` when called directly in unit tests) and invoke `compose_comment`.
   - `src/comment_review/desk/evaluate/passes.py:_from_sides` (lines 870-900): invoke `unify_wraps` and `compose_comment`; after `compose_comment` produces `composed`, normalize any `sides[role]` whose `wrap_key` already equals `wrap_key(composed)` to `composed` so `owed_a_say` (`passes.py:200-245`) never owes an extra turn to a role that already proposed all the composed words, while owing a turn to every non-deferring reader that has not yet seen all combined word edits (Criterion 5).
   - `src/comment_review/flows/answers.py:_one_answer` (lines 330-339): invoke `compose_comment(first.address, first.anchor, base, ...)`.
   - `src/comment_review/flows/chief_copy.py` (lines 306, 420, 443, 473, 577): invoke `compose_comment(place.address, place.anchor, ...)` in companion-mark probes so `synthesize_chief_copy` and `transcribe_copy` (`admit` -> `composed_side`) fold under the identical contract (Criterion 6).

### Rules, thresholds, special cases, and project-owner decisions

- **Thresholds**: Retains default `wrap_width = 88` (`_WRAP_WIDTH = 88`) when no explicit width is passed, using `max(wrap_width, max_input_width)` only as an upper bound before re-flowing a newly widened composed `ProseRun` when inputs themselves already exceeded 88 columns.
- **Rules / special cases**:
  1. Pure deletion overlap coalescing applies *only* when the overlapping base tokens are exclusively `SoftJoint`s; overlapping word or structural deletions still conflict under `_meet`.
  2. Non-comment synthetic strings (specifically `chief_copy.py:_vacate_and_append_origin_marks`'s markerless token complement) bypass comment-joint tokenization and use raw `_compose_tokens`.
- **Decisions left for the project owner**:
  - Whether Stage 5/turn composition should remain governed by the default `88`-column representative preference until `width` is added to `jacket.json` (addressed in Candidate 2), or thread Stage 1's style-sheet `width` into CLI containers now.
  - When Role A *only* re-wraps `base` (0 word edits) and Role B edits a word without re-wrapping, whether the composed paragraph should adopt Role A's wrap width on that prose run (treating the re-wrap as an intentional layout edit that composes with Role B's word edit) or prefer whichever of Role A's / Role B's wrap widths best satisfies `_rep_key`.

### What happens with the next case nobody has seen

- **Absorbed without new rules**: Any new combination of marks (`patch` + `correct`, two `add`s, two `move` arrivals, three `--append` turn rewrites, or 4 roles editing 3 different sentences while 2 of them re-wrap the paragraph at 65 and 79 columns, or single-line vs multi-line `/* ... */` / `"""..."""` wraps combined with disjoint word edits) composes deterministically under the same `CanonicalToken` projection, and satisfies associativity across role groupings (`test_every_grouping_of_the_edits_into_roles_reaches_one_outcome`).
- **Needs a grammar/reader addition only when**: A new prose markup construct (e.g. an unrecognized admonition block syntax that must be kept line-verbatim rather than reflowed) or a new target language is added -- both handled once in `reading/` without touching `differences.py`, `desk/`, or `flows/`.

---

## Candidate 2 [Best Possible End Result]: Unified `StructuredComment` Document Model in `reading/` + Soft-Joint Composition + Run-Scoped Style-Sheet `wrap_width`

### How it works and how it changes the machinery

Builds on Candidate 1's **Soft-Joint Canonical Token Composition** in `differences.py`, and extends it in two structural ways so comment structure, wrap width, and prose folding have **one representation across the entire pipeline**:

1. **First-class `StructuredComment` / `StructuredFragment` in `reading/` (`reading/comment.py`, `reading/prose.py`, `reading/readers.py`)**:
   - Instead of `Fragment` storing only flattened `paragraphs: tuple[str, ...]` (forcing `reading/prose.py:fragment_paragraphs` to re-guess comment prefixes with `_OPENED_LINE0` / `_LINE_COMMENT` regexes and forcing wrap composition to re-segment body lines), `ReaderBinding` (`reading/readers.py:36-43, 122-151`) declares an optional `comment_scanner` capability (removing the hardcoded `value.reader == "rust-lexical"` branch from `reading/comment.py:496`), and `comment_form` populates `Fragment` directly with:
     - `frame: DelimiterFrame` (`first_indent`, `kind`, `opener`, `closer`, `lead`, `continuation`, `trail`, `suffix`, `anchor_width`, `opener_alone`, `closer_alone`), and
     - `sections: tuple[CommentSection, ...]` holding `tuple[VerbatimBlock | ProseRun, ...]` with raw byte spans.
   - All three consumers read that single parsed structure:
     1. `differences.compose_comment` & `unify_wraps` (for `composed_side`, `_from_sides`, `_one_answer`, and `chief_copy`),
     2. `Fragment.cut` (`drop` and `move` origin subtraction and re-wrapping), and
     3. `reading/prose.py:fragment_paragraphs` (Stage 7a `lost` sentence extraction, eliminating the fence/doctest/heading/field-list grammar divergence between Stage 5 and Stage 7a).

2. **Thread Stage 1's style-sheet `wrap_width` through `Jacket` and Stage 4-6 containers (`W9`)**:
   - Add optional `--width <cols>` to `stage init` (and optional `wrap_width: int | None = None` on `Jacket`, `EditCopy`, `MasterProof`, and turn `Slot`, defaulting to `None` -> `88` when run standalone without `--width`).
   - `SKILL.md` passes Stage 1's effective comment wrap target (`min(published width, measured comment wrap)`) to `stage init --width <cols>`.
   - `_rep_key` and overflow re-wrapping in `compose_comment` use the container's `wrap_width`, so in a 72- or 79-column repo a 79-column 3-line proposal beats an 86-column 2-line style-sheet violation (avoiding unnecessary Stage 5 `disposition --ruling recast` turns), and in a 100-column repo a valid 96-column 2-line wrap beats an 84-column 3-line wrap (avoiding unnecessary Stage 6 compaction).

### What else has to change beyond P22 to make Candidate 2 possible

- **In `backend` (touches `P19`)**: Extending `ReaderBinding` in `reading/readers.py` with `comment_scanner`, enriching `Fragment` in `reading/comment.py`, unifying `reading/prose.py`'s structural grammar, and adding optional `wrap_width: int | None = None` serialization to `flows/jacket.py`, `desk/proof/{edit_copy,master_proof}.py`, and `flows/answers.py:Slot`.
- **In `systems` and `agents` (cross-lane)**: Adding `--width` to `commands/stage.py` (`stage init`), updating `src/plugin/skills/comment-review/SKILL.md` Stage 2/3 to pass `--width` from Stage 1's style sheet (per `AGENTS.md`'s two-lane sequencing rule: land and verify the backend flag first, then update `SKILL.md` in `agents`), and updating `tests/gates/test_skill_commands.py` if needed.

### Rules, thresholds, special cases, and project-owner decisions

- **Thresholds**: Eliminates hardcoded `_WRAP_WIDTH = 88` during jacketed runs in favor of the target repository's measured/published `wrap_width`, keeping `88` solely as the fallback default when `wrap_width is None` (standalone non-jacket invocations/tests).
- **Rules / special cases**:
  - One unified structural run grammar governs both `compose_comment` and Stage 7a `lost` (`fragment_paragraphs`): inline code fences (```` ```foo``` ````) do not open multi-line fences; outer fences close only on matching fence char of `>=` length; `>>>`/`...` doctests stay verbatim; Markdown `#` headings and `:field:` / `**name**:` / `name:` entries all start structural runs; tabs expand consistently (`expandtabs(4)`) when comparing structural hanging indents.
  - Retains Candidate 1's `SoftJoint`-only deletion coalescing rule.
- **Decisions left for the project owner**:
  1. Whether to add `--width <cols>` to `stage init` / `jacket.json` (and sequence the `SKILL.md` update in `agents` per `AGENTS.md:34-43`), or keep Candidate 1's wire-unchanged `88`-column fallback for `0.2.4`.
  2. When reconciling `passes.py`'s and `reading/prose.py`'s structural run rules into one grammar, confirming that Markdown `#` headings, `:param x:` RST fields, and `**name**:` bolded fields should also be preserved as structural run boundaries during wrap unification (preventing two proposals from flattening a Markdown heading or `:param:` list into prose).

### What happens with the next case nobody has seen

- **Absorbed by design**:
  - Adding a third reader-backed language (e.g. Go, TypeScript, C) requires only registering its `ReaderBinding` and `.toml` definition: wrap unification, multi-mark/turn/role composition, `drop`/`move` cutting, and Stage 7a `lost` automatically share its comment delimiters with zero edits to `desk/` or `differences.py`.
  - Target repositories with 72-, 79-, 100-, or 120-column width rules settle wrap-equivalent proposals onto a style-compliant wrap on the first fold without triggering extra Stage 5 copy-chief recasts or false Stage 6 compactions.

---

## Cross-problem interaction notes (for the coordinator)

1. **Interaction with `P19`**: `P19` covers `reading/comment.py` hardcoding `"rust-lexical"`, `Fragment` flattening delimiter/prose-run structure, `desk/evaluate/passes.py:46-53, 520-783` duplicating delimiter stripping (`C1` at `passes.py:672`), and `passes.py` vs `reading/prose.py` diverging on structural prose-folding rules. Both Candidate 1 and Candidate 2 remove the duplicated parser from `desk/evaluate/passes.py` into `reading/`; Candidate 2's `StructuredComment` + `ReaderBinding.comment_scanner` directly unifies the `P19` and `P22` boundary so they do not build two separate representations in `reading/`.
2. **Interaction with `P1`**: Criterion 6 requires `synthesize_chief_copy` and `transcribe_copy` to round-trip composed places. Under `0.2.4`'s current `chief_copy.py`, `_vacate_and_append_origin_marks` (`src/comment_review/flows/chief_copy.py:364-478`) emits a synthetic `DropMark` whose `change` is `_move_complement(base_o, rem_text)` -- which can be a raw substring without a leading comment marker (e.g. `" second."` in `tests/test_chief_copy.py:1068`). Candidate 1 & 2's non-comment fallback to `_compose_tokens` keeps `chief_copy.py` round-tripping today; if `P1`'s chosen solution replaces `_vacate_and_append_origin_marks` / companion-mark synthesis, that fallback special case can be deleted outright.
3. **Note on Part `I2` site split**: Raw finding `I2` also described `differences.diff3` missing line-break and final-newline normalization in `flows/proof_views.py`; `P22`'s problem record (`problem-record.md:7, 10`) and `criteria.md` properly scoped `P22` to wrap-equivalence and `compose` boundaries (`passes.py` and `flows/answers.py`), so neither candidate above alters `differences.diff3`.
