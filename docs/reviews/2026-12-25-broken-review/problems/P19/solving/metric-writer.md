# Criteria for P19

1. **Single source of comment delimiter and marker stripping.** Comment delimiter identity (opener and closer kind, parenthesization, quote spelling, and trailing code suffix) and marker-stripped body content are derived from one comment-reading definition rather than re-parsed from raw comment text in `desk/`, making delimiter-offset divergences between comment reading and wrap-equivalence evaluation (such as `C1`) unexpressible.

2. **Per-language lexical isolation across `desk/` and language-agnostic comment handling.** No module in `desk/` imports per-language reader modules (`reading.<lang>.*`) or inspects language-reader identifiers or per-language lexical rules, and language-agnostic comment and evaluation modules contain no hardcoded branches on specific language or reader names (such as `"rust-lexical"`). Adding a new reader-backed language requires changes only in that language's reader package, its language definition file, and installed-reader registration.

3. **One structural prose-folding grammar across wrap evaluation and Stage 7a `lost`.** Wrap-equivalence evaluation and `lost` prose extraction derive structural prose runs and paragraphs from a single grammar rather than parallel line folders, agreeing on:
   - fenced code blocks (matching opening fence character and minimum length so shorter inner fences and single-line inline fenced spans do not corrupt fence state),
   - `>>>` / `...` doctest runs,
   - Markdown `#` headings and `:` section headers,
   - bullet and numbered list items,
   - `|` table rows,
   - bare (`name:`), bolded (`**name**:`), and `:field:` entries, and
   - tab-expanded line and continuation indentation.

4. **Behavioral fidelity for both wrap-equivalence evaluation and `lost` sentence extraction.** Single-line and multi-line delimited comments (including Rust `/* ... */` and `/** ... */`) carrying identical prose, leading indentation, delimiter kind, and suffix evaluate as wrap-equivalent instead of escalating to `State.CONTESTED`. Proposals that differ in prose words, paragraph breaks, list/field/header/table structure, verbatim indentation or internal whitespace inside fenced code blocks and doctests, comment or quote delimiter spelling, leading indentation, trailing newline presence, or trailing suffixes remain distinct in wrap evaluation, and `lost` continues to extract folded sentences accurately across both reader-backed fragments and freeform prose/code files.

5. **Elimination of duplicated machinery within leaf/middle area boundaries.** The duplicated delimiter-stripping and structural prose-folding machinery in `desk/evaluate/passes.py` is removed rather than kept in parallel by convention, while preserving `.claude/rules/design.md`'s area directionality (`reading` remains a leaf with no imports from `desk` or other higher areas, `desk` imports only permitted leaves, and `tests/test_areas.py` gains no `KNOWN` crossings).

---

### Notes for coordinator / metric checker

- **Scope boundary on `W9` (`P19` vs `P21` and `P22`)**: `problem-record.md` copies the full raw text of `W9`, which also discusses `_WRAP_WIDTH = 88` (split into `P21`, unchosen) and running wrap unification across `composed_side`, `--append` turn answers, and mixed wrap-plus-word edits (split into `P22`, chosen). `Parts:` in `P19`'s problem record scopes `W9` in `P19` strictly to `src/comment_review/desk/evaluate/passes.py:672` (`C1`: single-line vs multi-line Rust `/* ... */` wrap unification), so the criteria above stay strictly on `P19`'s cause without pulling `P21` or `P22` into `P19`. Solutions for `P19` and `P22` will meet at the wrap-equivalence boundary in `desk/evaluate/passes.py`.
