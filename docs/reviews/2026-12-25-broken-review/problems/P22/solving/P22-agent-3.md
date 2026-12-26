# Solution Candidates for P22 (`P22-agent-3`)

## Stepping Back: Impossible by Design

Why can soft-wrap differences conflict or behave differently across composition boundaries today?
1. Proposals (`Mark.change`, `Mark.raw_text`, `Rewrite.change`) are exchanged and composed as physical-line, delimiter-bearing raw strings, and `differences.compose` diffs physical lines first and raw tokens (`\n`, horizontal whitespace, word, punctuation) second. To `differences.compose`, a soft line break in a comment (`"\n"`, `"    "`, `"#"`, `" "`) is a 3-to-4-token sequence, whereas an inline word space (`" "`) is 1 token -- so soft wrapping looks indistinguishable from a substantive token edit. Even within a single role, `DropMark` and `MoveMark` (`Touch.ORIGIN`) call `Fragment.cut` (`src/comment_review/reading/comment.py:240`), which runs `textwrap.wrap` over the remaining prose run and alters `\n# ` positions on untouched sentences, while `CorrectMark`/`PatchMark` (`src/comment_review/desk/marks/rules.py:137`) runs `base.replace(...)` without re-wrapping -- making two marks on one paragraph collide on soft wraps.
2. `_unify_wraps` was added as a whole-paragraph pre-filter at only one call site (`desk.evaluate.passes._from_sides`, `passes.py:870`), leaving `composed_side` (`passes.py:114`), `flows.answers._one_answer` (`answers.py:336`), and `flows.chief_copy` (`chief_copy.py:306, 420, 443, 473, 577`) on raw `differences.compose`, and leaving mixed wrap-plus-word proposals unhandled everywhere.

**What would make P22 impossible by design?**
In a pure canonical-document architecture, edits and merges would never operate on soft-wrapped, delimiter-prefixed strings at all: every place and proposal would hold `(CommentEnvelope, tuple[Block, ...])` where a `ProseRun` is an unwrapped word/punctuation sequence (soft line breaks cannot even be expressed in the merge domain), and line-wrapping + comment-prefix layout would happen once when `results/compositor.py` renders the page to the target repository's width.

Within this codebase's governing constraints -- where a lone intentional re-wrap of `base` must remain a real change (`text != base`, Criterion 5), authors' intentional line breaks on unreflowed lines (e.g. `# 1\n# 2\n# 3\n`) must hold, and every composed `Place.text` / `Answer.change` must already be valid delimiter-bearing raw source text (Criterion 6) -- we achieve the same structural guarantee by **making canonical prose-unit diffing the single composition primitive across every boundary** while carrying lossless raw trivia alongside each unit for projection back to raw comment text.

---

## Explored and Dropped Approaches

1. **Dropped -- Apply existing whole-paragraph `_unify_wraps` at `composed_side` and `_one_answer` before raw `differences.compose`**:
   - Fails Criterion 3: whenever Proposal A edits sentence 1 and re-wraps sentence 2 (including via `Fragment.cut` on a `drop` or `move` origin) while Proposal B edits sentence 2 or 3 without that re-wrap, `_wrap_key(A) != _wrap_key(B)`, so `_unify_wraps` is a no-op and raw `differences.compose` still raises `CannotCompose`.
2. **Dropped -- Optimistic raw `differences.compose` with fallback to canonical prose merge only on `CannotCompose`**:
   - **Proved unsound (silent word resurrection without raising `CannotCompose`)**:
     Consider `base = "# Alpha beta.\n    # Epsilon zeta.\n"`.
     - Proposal A edits `"Alpha"` -> `"A"` and re-wraps `"Epsilon"` up onto line 1: `"# A beta. Epsilon\n    # zeta.\n"`. Because `"\n", "    ", "#", " "` is 4 tokens (`> 1` token `"Epsilon"`), raw token `SequenceMatcher` aligns `"\n    # "` and decomposes Proposal A into: `replace "Alpha" -> "A"`, `insert " Epsilon"` before `"\n    # "`, and `delete "Epsilon "` after `"\n    # "`.
     - Proposal B legitimately drops `"Epsilon"`: `"# Alpha beta.\n    # zeta.\n"` (`delete "Epsilon "` after `"\n    # "`).
     - Raw `differences.compose` sees `delete "Epsilon "` as an equal shared edit by `{A, B}`, applies Proposal A's phantom `insert " Epsilon"` on line 1, **raises no `CannotCompose`**, and returns `"# A beta. Epsilon\n    # zeta.\n"` -- silently resurrecting the word Proposal B deleted.
   - Conclusion: Comment composition must **always** diff in canonical unit space where soft wraps inside a prose run have weight 1 and match inline spaces (`key = ("soft",)`), never in raw comment-prefix token space first.

---

## Remaining Candidates

### Candidate 1: Self-Contained Leaf `(key, raw)` Structural-Unit 3-Way Merge (`compose_comment`)

#### How it works and how it changes the machinery
1. **Reversible `(Envelope, Unit(key, raw))` parsing in the leaf layer (`src/comment_review/reading/` + `src/comment_review/differences.py`)**:
   - Extract comment-delimiter and structural-run parsing out of `src/comment_review/desk/evaluate/passes.py:519-807` into `reading` (reusing `reading/comment.py`'s single delimiter stripper with `starts[0] += len(indent + op)` so single-line `/* ... */` strips `*/` properly, and treating line-0 `#!` shebangs at `Series.FILE` as verbatim lines rather than `#` prose).
   - Parse any raw text `T` at `(address, anchor)` into `ParsedComment(envelope, lead_raw, units, trail_raw)` satisfying the lossless identity `lead_raw + "".join(u.raw for u in units) + trail_raw == T`:
     - `EmptyEnvelope` when `T == ""` (whole-paragraph deletion), distinct from an empty comment marker like `"# \n"` (which has `LineEnvelope("#")` and `units == ()`).
     - `Envelope` captures `(first_indent, fragment_delimiter_signatures)` where each fragment signature records delimiter syntax (`("line", marker)`, `("block", opener, closer, suffix)`, or `("literal", parenthesised, tuple_of_all_literal_openers, suffix)`), normalizing CRLF/CR to LF internally and normalizing a single trailing newline to `base`'s termination (so `@path` inputs stripped by `read_at_value` and inline CLI strings ending in `\n` do not falsely diverge, while restoring requested `newline` on output).
     - `units: tuple[Unit, ...]` partitions the fragment bodies:
       - **Inside a `ProseRun`**: words and punctuation are `Unit(key=("w", tok), raw=tok)`; every inter-word gap inside the same prose run -- whether `" "` or `"\n    # "` or `"\n     * "` or `"\n    "` -- is `Unit(key=("soft",), raw=raw_gap)`.
       - **Between sections / runs**: blank comment separator lines are `Unit(key=("section",), raw=raw_sep)`; structural line starts (headers ending in `:`, bullets `[-*+] `, numbered items `\d+[.)] `, Markdown `#` headings, `name:` / `:field:` / `**name**:` entries at `<=` prior field indent, and verbatim transitions) open with `Unit(key=("break", kind, rel_indent), raw=raw_break)`.
       - **Inside a `VerbatimRun`** (fenced code blocks tracking fence char/length and inline fences, `>>>`/`...` doctest blocks, `|` tables, line-0 `#!` shebangs): comment-margin prefixes sit in `raw` while every content indent, space, word, punctuation, and newline is `Unit(key=("v", tok), raw=raw_tok)`.
     - The canonical wrap key of `T` is `(parsed.envelope, tuple(u.key for u in parsed.units))`.
     - If `address` has no registered language reader or `T` holds no comment/docstring form, `ParsedComment` falls back to `VerbatimEnvelope` over raw `differences._TOKEN` units (behaving identically to `differences.compose`).

2. **Single composition algorithm `compose_comment(address, anchor, base, sides, *, newline="\n", wrap_width=88)` (and `unify_comment_wraps`)**:
   - **Empty `sides`**: returns `base`.
   - **Equivalence grouping**: groups `sides` by canonical wrap key and picks one deterministic representative per group via `_rep_key(text, anchor=anchor, wrap_width=wrap_width)` (accounting for `len(anchor)` on `Series.ON` trailing comments; preferring `max_width <= wrap_width`, then fewer lines if fitting else smaller `max_width`, then lexicographic `text`), completely independent of dict/role/mark/answer order.
   - **Single equivalence group across all sides** (including a lone proposal that only re-wraps `base`, or `N` proposals agreeing on all words and structure modulo soft wrap): returns that group's representative directly, preserving a lone re-wrap's `text != base`.
   - **Envelope compatibility check**: across active (`side != base`) groups, differing `Envelope`s raise `CannotCompose` (preserving conflicts on leading indent, quote/comment delimiter kind, and `""` vs `"# \n"`), except the boundary vacate-plus-append case (`MoveMark` origin setting `""` while another mark only inserts at `0` or `len(base.units)` under `base.envelope`).
   - **Canonical unit 3-way diff & `_meet` conflict check**: diffs each side's `[u.key for u in side.units]` against `[u.key for u in base.units]` with `SequenceMatcher(..., autojunk=False)`. Overlapping modified key spans, two distinct insertions at the same key index, or an insertion strictly inside a modified key span raise `CannotCompose`.
   - **Raw reconstruction & soft-break projection**:
     - If the merged canonical key equals an active group's canonical key and no other side reflowed `base` (e.g. Side A made edits 1 + 2 while Side B made edit 2 with a different wrap), returns that matching group's representative directly.
     - Otherwise splices replacement `Unit`s onto `base.units`:
       - On `equal` `("soft",)` units, if one side changed line-break status (`"\n" in raw`) relative to `base`, adopts that side's `raw` separator (and similarly adopts multi-line `lead_raw`/`trail_raw` when converting a single-line block/docstring to multi-line).
       - **Reflow guard**: Within any `ProseRun` where `>= 2` sides altered `equal` soft-break positions (which could otherwise leave a stranded 1-word line) OR one side reflowed soft breaks while another side's word replacement pushed a line in that run past `effective_width = max(wrap_width, max_width_of_reflowing_side)`, re-wraps that `ProseRun` alone with `textwrap.wrap` using the fragment's `(lead, continuation_prefix, effective_width)`. Unreflowed runs are never re-wrapped (preserving intentional multi-line layouts like `# 1\n# 2\n# 3\n`).
       - Verifies `wrap_key(result) == merged_key` (and `comment_at` validity) before returning.

3. **Consolidating all four boundaries**:
   - `src/comment_review/desk/evaluate/passes.py`:
     - Delete lines `519-807` (`_WRAP_WIDTH` through `_unify_wraps`) and all language/scanner imports (`first_literal`, `comment_scanner`, `INSTALLED_REGISTRY`, `LanguageDefinition`, `CommentSpan`, `Fragment`, `Docstring`).
     - `composed_side(role, filed, base, *, address="", anchor="")` (deriving `(address, anchor)` from `filed[0]` when omitted by direct 3-arg test callers, and receiving `place.address, place.anchor` from `sides_of(place)`): calls `compose_comment`.
     - `_from_sides(place, sides, ...)`: unifies `sides` with `unify_comment_wraps`, settles if `len(distinct) == 1`, else calls `compose_comment(place.address, place.anchor, place.base, sides)`, aligns any `sides[role]` whose `wrap_key == wrap_key(composed)` to `composed` (so `owed_a_say` owes turns only to readers that have not yet proposed or accepted the combined words), and enters `State.COMPOSED`.
   - `src/comment_review/flows/answers.py`:
     - `_one_answer` (`line 336`): calls `compose_comment(first.address, first.anchor, base, {f"answer {i}": one.change for i, one in rewrites})`.
   - `src/comment_review/flows/chief_copy.py`:
     - `_split_dest_edit` (`line 306`), `_vacate_and_append_origin_marks` (`lines 420, 443, 473`), and `_origin_edit_marks` (`line 577`): call `compose_comment` at `dest_place` / `origin_place` so `synthesize_chief_copy` probes candidate mark sets under the exact same contract `transcribe_copy` folds them with.

#### Rules, thresholds, special cases, and project-owner decisions
- **Thresholds**: Retains `wrap_width: int = 88` as a default parameter on `compose_comment` / `unify_comment_wraps` (no wire or CLI flag additions).
- **Rules / special cases**:
  1. Empty string `""` has `EmptyEnvelope` and only composes with a non-empty side when that side makes a pure boundary insertion at `0` or `len(base.units)` (preserving `MoveMark` origin vacate + `AddMark`, while contesting `""` vs `"# \n"` or `""` vs word edit).
  2. Line-0 `#!` shebangs at `Series.FILE` and unrecognized language suffixes use `VerbatimEnvelope` (no soft-wrap folding).
  3. Reflow guard triggers `textwrap.wrap` on a `ProseRun` only when `>= 2` sides altered unedited soft-break positions in that run or a reflowed run exceeds `effective_width`.
- **Decisions left for the project owner**:
  1. Whether `wrap_width` should stay defaulted to `88` in 0.2.4 or be fed from Stage 1's style sheet via CLI/jacket (see Candidate 3).
  2. When Proposal A *only* re-wraps `base` (0 word edits) and Proposal B edits words (1 word edit), aligning `sides["b"]` to `composed` when `wrap_key(sides["b"]) == wrap_key(composed)` means only Role A (and any `clean` readers) is in `owed`, not Role B (since Role B already proposed all words in `composed`). Confirm whether Role B should also re-read when another role changed its line wrapping.

#### Next unseen case
- **Absorbed automatically**: Any combination of `drop`/`move`-induced `Fragment.cut` re-wraps with `patch`/`correct` marks in one role (`mark` / `composed_side`), `--append` turn rewrites wrapped at different widths, multi-line vs single-line Rust `/* ... */` or Python `"""..."""` edits, and new languages whose comments use standard line markers or block delimiters in `references/languages/*.toml`.
- **Needs a rule/extension**: A target repository with a non-88 column limit (72, 79, or 100) still sees `_rep_key` prefer `<= 88`-column wraps unless `wrap_width` is configured per run; and a prose convention introducing a new inline/block verbatim construct outside fences, doctests, tables, lists, headings, and `name:` fields would require adding that construct to `reading`'s structural run classifier.

---

### Candidate 2: Two-Level Block-AST 3-Way Merge + Deterministic Prose-Block Formatter

#### How it works and how it changes the machinery
1. **Explicit 2-level `CommentDoc` AST in `reading`**:
   - Parses raw comments/docstrings into `CommentDoc(envelope, fragments)` where each fragment contains an ordered tuple of `Block` nodes: `VerbatimBlock(raw_text)` (fences, doctests, tables, shebangs) and `ProseBlock(kind, rel_indent, lead_prefix, cont_prefix, words, raw_lines)`.
2. **Two-level merge in `differences` / `reading`**:
   - Whole-document equivalence grouping and `_rep_key` selection work identically to Candidate 1 for single proposals and whole-comment wrap-equivalent proposals.
   - When combining distinct edits across proposals:
     - **Outer merge**: 3-way merges the sequence of `Block`s by canonical block key. Any `Block` untouched by all sides, or modified by only one equivalence group of sides (e.g., Role A edits the summary paragraph while Role B edits an `Args:` entry), keeps its exact `raw_lines` untouched.
     - **Inner merge**: When two or more proposals make disjoint word edits *within the same `ProseBlock`*, merges the canonical `(word | punct)` sequence of that block (raising `CannotCompose` if word spans overlap). For rendering that jointly-edited `ProseBlock`:
       - If every editing proposal preserved a 1-to-1 line correspondence on unedited gaps of `base` (in-place word edits like `# 1\n# 2\n# 3\n`), preserves `base`'s line breaks.
       - If any editing proposal shifted soft line breaks in that `ProseBlock`, formats the entire `ProseBlock` cleanly from its merged words via `textwrap.wrap(..., width=target_width)` instead of splicing per-word `raw` separators from different proposals.
3. **Same four boundary call sites**: `composed_side`, `_from_sides`, `flows.answers._one_answer`, and `flows.chief_copy`.

#### Rules, thresholds, special cases, and project-owner decisions
- **Thresholds**: `wrap_width: int = 88` (or min/max width inferred from participating proposals capped at `88`).
- **Rules / special cases**:
  1. Two-level block alignment: if one proposal splits one `ProseBlock` into two paragraphs (`\n\n`) while another edits a word in the second half of the original `ProseBlock`, outer block-level `SequenceMatcher` sees a 1-block-to-2-block replacement overlapping a 1-block edit and raises `CannotCompose` unless a cross-block word projection special case is added (whereas Candidate 1's flat unit stream with `("section",)` units composes disjoint paragraph-split + word-edit naturally!).
  2. Full-block `textwrap.wrap` on any soft-break shift inside a `ProseBlock` will join an adjacent short sentence in the *same* non-blank section onto the previous wrapped line if it fits within `target_width` (note: in `tests/test_passes.py:1964-1987`, `base = "# First sentence stays.\n# Second sentence old.\n"` has two short lines in one non-blank section; when `b_side` wraps sentence 1 across two lines and `c_side` edits sentence 2, re-wrapping the whole `ProseBlock` to 88 columns would fold `"Second sentence new."` onto line 2 unless `target_width` or intentional sentence-per-line preservation is special-cased).
- **Decisions left for the project owner**:
  1. Whether inserting a blank-line paragraph break (`\n\n`) in one half of a paragraph should conflict or compose with a disjoint word edit in the other half.
  2. Whether a jointly-edited multi-sentence comment block with no blank line between sentences may have all sentences reflowed together to `wrap_width` when one sentence wraps.

#### Next unseen case
- **Absorbed automatically**: Arbitrary multi-side word edits and multi-side re-wraps within separate docstring sections (`Summary`, `Args`, `Returns`, `Raises`), always emitting evenly wrapped prose blocks.
- **Needs a rule/extension**: Paragraph-splitting edits paired with disjoint word edits in the same original block, and short-line sentence-per-line comments where one sentence wraps onto two lines while an adjacent sentence on the next line is expected to stay on its own line.

---

### Candidate 3 (Marked: Best Possible End Result): Unified `reading` Structured-Comment & Prose-Unit Model + Leaf `(key, raw)` Composer + Run-Scoped Style-Sheet `wrap_width`

*This candidate reaches beyond P22's four call sites into `reading/` (consolidating P19's duplicated lexing/folding machinery) and run configuration (`W9`'s style-sheet width) to give the cleanest possible end-to-end system.*

#### How it works and how it changes the machinery
1. **Single authoritative comment & structural-prose reader in `src/comment_review/reading/` (eliminating P19's duplication)**:
   - `ReaderBinding` (`src/comment_review/reading/readers.py`) gains an optional `comment_scanner: Callable[[LanguageDefinition], Callable[[str], tuple[CommentSpan, ...] | None]] | None = None` field, wired on `"rust-lexical"` in `INSTALLED_BINDINGS`. Neither `reading/comment.py` nor `desk/` ever branches on `definition.reader == "rust-lexical"` or imports `reading.rust.scanner`.
   - `Fragment` (`src/comment_review/reading/comment.py`) retains its parsed delimiter metadata (`delimiter_kind`, `opener`, `closer`, `indent`, `lead_raw`, `trail_raw`, and stripped line spans with `starts[0] += len(indent + op)` already applied), and `Docstring` (`src/comment_review/reading/docstring.py`) preserves per-literal quote openers and raw uncollapsed line breaks rather than pre-flattening `decoded` with `re.finditer(r"\s+|\S", decoded)` before structural run folding.
   - `src/comment_review/reading/prose.py` becomes the **single structural prose grammar** for the entire codebase (handling fenced code blocks with fence-char/length and inline-fence tracking, `>>>`/`...` doctest blocks, `|` tables, Markdown `#` headings, bullets/numbered lists, `name:` / `:field:` / `**name**:` entries with tab-expanded hanging indents, and line-0 `#!` shebang exclusion). It exposes two projections from one parse:
     1. `fragment_paragraphs(fragment)` -> normalized prose strings for Stage 7a `lost`.
     2. `comment_units(comment)` -> Candidate 1's lossless `ParsedComment(envelope, lead_raw, units, trail_raw)` for wrap equivalence and 3-way composition.

2. **Shared wrap-aware composition contract (`compose_comment` / `unify_comment_wraps`) in the leaf layer (`differences` + `reading`)**:
   - Uses Candidate 1's lossless `(key, raw)` unit-stream 3-way merge algorithm (avoiding Candidate 2's paragraph-split block-boundary friction and preserving `test_wrap_equivalent_pair_composes_with_disjoint_third_role_edit`'s untouched line breaks while preventing any phantom word-move resurrection).
   - Replaces all direct `compose` / `_unify_wraps` calls across `desk/evaluate/passes.py` (`composed_side`, `_from_sides` + wrap-key alignment for `owed_a_say`), `flows/answers.py` (`_one_answer`), and `flows/chief_copy.py`, deleting the 290-line duplicate parser in `passes.py:519-807`.

3. **Run-scoped `wrap_width` from Stage 1's style sheet (eliminating hardcoded `_WRAP_WIDTH = 88` from `W9`)**:
   - Add an optional `wrap_width: int = 88` field to `Jacket` (`flows/jacket.py`, set via `stage open --wrap-width <cols>` from Stage 1's `min(published width, observed comment wrap)`), persisted on `EditCopy`, `MasterProof`, and turn `Batch` metadata (defaulting to `88` when omitted for backward compatibility).
   - `mark`, `diff-mark`, `check`, `collate`, `turn`, and `transcribe_copy` pass the container's `wrap_width` into `compose_comment` / `unify_comment_wraps`.
   - In a 72- or 79-column repo, `_rep_key` automatically picks the compliant 79-column 3-line proposal over an 86-column 2-line violation (eliminating avoidable Stage 5 `disposition --ruling recast` turns); in a 100-column repo with `cap = 2`, `_rep_key` picks the valid 96-column 2-line wrap over an 84-column 3-line wrap (eliminating avoidable Stage 6 compactions).

4. **What else beyond P22 must change to make Candidate 3 possible**:
   - `reading/readers.py`, `reading/comment.py`, `reading/docstring.py`, and `reading/prose.py` (`backend` lane, overlapping P19).
   - `flows/jacket.py`, `commands/stage.py`, `desk/proof/{edit_copy,master_proof}.py`, and `flows/answers.py` (`backend` lane) to carry optional `wrap_width: int = 88`.
   - `src/plugin/skills/comment-review/SKILL.md` (`agents` lane) and `tests/gates/test_skill_commands.py` (`systems` lane, if CLI flag inventory checks `stage open` flags) to pass `--wrap-width` at `stage open` from Stage 1's measured style sheet.

#### Rules, thresholds, special cases, and project-owner decisions
- **Thresholds**: Default fallback `wrap_width = 88` when `--wrap-width` is omitted; otherwise driven directly by the target repository's Stage 1 measured `min(published width, observed comment wrap)`.
- **Rules / special cases**: Same 3 semantic rules as Candidate 1 (`EmptyEnvelope` boundary-insert rule, `VerbatimEnvelope` fallback for shebangs/unregistered suffixes, and reflow guard on multi-reflow or over-width reflowed runs), with zero per-language branches outside `ReaderBinding`.
- **Decisions left for the project owner**:
  1. Cross-lane scope decision: whether to land `--wrap-width` across `backend` + `agents` (`SKILL.md`) now, or land the `wrap_width: int = 88` parameter in `backend` now and wire `SKILL.md` `--wrap-width` in the `agents` lane under the two-lane sequencing rule (`AGENTS.md:34-43`).
  2. Unified structural grammar choices shared between wrap composition and Stage 7a `lost` (e.g. doctest `>>>`/`...` lines treated as verbatim rather than folded prose in `lost`, matching `passes.py`'s stricter rule).
  3. Same `owed_a_say` consent question as Candidate 1 when one role only re-wraps `base` and another role edits words.

#### Next unseen case
- **Absorbed automatically**:
  - Adding a third reader-backed language (e.g. Go, TypeScript, C): registering its `ReaderBinding` and `.toml` definition automatically gives `mark`, `diff-mark`, `check`, `collate`, `turn`, `transcribe_copy`, and `lost` full wrap-aware composition and delimiter stripping with zero edits to `reading/comment.py`, `differences.py`, or `desk/`.
  - Target repositories with 72-, 79-, 80-, 100-, or 120-column style sheets settle directly on style-compliant wraps without Stage 5 `recast` churn or false Stage 6 compaction.
  - Paragraph-split + disjoint-word edits, `drop`/`move` `Fragment.cut` reflows + `patch`/`correct` edits, single-line vs multi-line delimited block comments, and `--append` turn rewrites all compose through one code path.
- **Needs a rule/extension**: Only genuinely new markup syntax inside comments (e.g. an unrecognized domain-specific diagram block without code fences) would need an entry in `reading/prose.py`'s single structural grammar.

---

## Notes for the Coordinator (Cross-Problem Interactions)

1. **Interaction with P19 (`reading/comment.py`, `reading/prose.py`, `reading/readers.py`, `desk/evaluate/passes.py:519-783`)**:
   - P19 and P22 intersect directly on `desk/evaluate/passes.py:519-807` and `W9`/`C1`. Both Candidate 1 and Candidate 3 delete the duplicated delimiter/prose parser from `desk/evaluate/passes.py` and consume `reading`'s parser from the leaf layer. Candidate 3 explicitly completes the unification with `reading/prose.py` and `ReaderBinding` so P19 and P22 do not build two separate comment-unit parsers in `reading/`.
2. **Interaction with P1 (`src/comment_review/flows/chief_copy.py`)**:
   - `flows/chief_copy.py` currently calls raw `differences.compose` at 5 sites (`lines 306, 420, 443, 473, 577`) to test whether decomposed `[MoveMark, *companion_marks]` fold back to `text_d` / `text_o`, while `_verify_round_trip` and `transcribe_copy` fold them via `composed_side`. Under Criteria 1 & 6, if `chief_copy.py`'s multi-mark decomposition stays, those 5 sites must call `compose_comment` so `chief_copy.py` and `composed_side` never disagree (which also fixes `_origin_edit_marks` failing whenever `MoveMark` at `Touch.ORIGIN` re-wraps `rem_text` via `Fragment.cut`). If P1 replaces `chief_copy.py`'s heuristic mark decompiler with a lossless post-merge representation, those 5 probe sites disappear cleanly without affecting `compose_comment` at `composed_side`, `_from_sides`, or `_one_answer`.
3. **Interaction with P5 (`MasterProof` state during incremental `disposition`)**:
   - If Candidate 3 persists `wrap_width` on `MasterProof` (like `downstream_readers`), `MasterProof.serialize`/`deserialize` carries one additional immutable stage-config integer; it does not mutate across incremental dispositions.
4. **Scope note on raw finding `I2`**:
   - Raw finding `I2` covered both `differences.diff3` missing line-break/final-newline normalization in `flows/proof_views.py` and wrap-equivalence composition boundaries; P22's problem record (`Parts` lines 9-10) and `criteria.md` scoped P22 cleanly to wrap-aware composition across boundaries. (Normalizing line endings/termination inside `differences.diff3` is orthogonal to `compose_comment` and will not conflict with any P22 candidate.)
