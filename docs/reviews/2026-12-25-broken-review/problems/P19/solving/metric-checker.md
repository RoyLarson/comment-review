# Metric Checker Return -- P19

## Problem Unity and Restatement

- **Split check:** Not split. Parts `C1`, `W9` (at `src/comment_review/desk/evaluate/passes.py:672`), `A5`, and `I3` are views of one systemic design cause: comment reading in `reading/` (`reading/comment.py`, `reading/readers.py`, `reading/prose.py`) neither dispatches per-language comment scanning without hardcoding `"rust-lexical"` nor retains parsed delimiter form and structural prose runs on `Comment`/`Fragment`, so `reading/prose.py` reconstructs line indentation from `Fragment.positions` and raw-prefix regexes while `desk/evaluate/passes.py` (`_wrap_key`) reaches into per-language reader internals and near-copies both `reading/comment.py`'s delimiter/marker stripping (introducing `C1`/`W9@672`) and `reading/prose.py`'s structural prose wrap-folding (`_section_runs` vs `_fold_entries`) with diverging rules. Collation already separated `W9`'s distinct causes (`_WRAP_WIDTH = 88` policy into `P21`; composition-boundary invocation sites into `P22`).
- **Restatement:** Restated in `docs/reviews/2026-12-25-broken-review/problems\P19\problem.md` so the statement and consequence accurately reflect `A5` and `I3` across both `reading/` and `desk/evaluate/passes.py` (with zero fix ideas):
  - **Statement:** `` `reading/comment.py` flattens `Fragment` prose without preserving parsed delimiter form or structural prose runs and hardcodes `"rust-lexical"` outside `reading/readers.py`, while `desk/evaluate/passes.py` reaches into language-reader internals and near-copies both `reading/comment.py` delimiter stripping and `reading/prose.py` structural wrap-folding with diverging rules. ``
  - **Consequence:** `` Omitting `starts[0] += len(indent + op)` in `passes.py`'s copy of `_delimited_body` fails to strip `*/` from single-line delimited comments, escalating wrap-only single-line vs multi-line Rust `/* ... */` comment proposals to `State.CONTESTED`; `passes.py` (`_section_runs`) and Stage 7a `lost` (`reading/prose.py:fragment_paragraphs`) disagree on inline and nested code fences, `>>>` / `...` doctest lines, Markdown `#` headings, `:field:` and `**name**:` entries, and tab-expanded indents; and adding a third reader-backed language requires editing language-agnostic comment handling (`reading/comment.py`) and the middle's state reducer (`desk/evaluate/passes.py`) instead of only a reader package, its language definition, and reader registration. ``
  - **Earlier statement:** `` `desk/evaluate/passes.py` reaches into language-reader internals and near-copies `reading/comment.py` delimiter stripping and `reading/prose.py` structural wrap-folding with diverging rules. ``
  - **Earlier consequence:** `` Omitting `starts[0] += len(indent + op)` in `passes.py`'s copy of `_delimited_body` fails to strip `*/` from single-line block comments, escalating wrap-only single-line vs multi-line Rust `/* ... */` comment proposals to `State.CONTESTED`; `passes.py` (`_section_runs`) and `lost` (`reading/prose.py:fragment_paragraphs`) disagree on inline code fences, doctest lines, Markdown headings/field lists, and tab-expanded indents; and adding a third language requires editing the middle's state reducer (`desk/evaluate/passes.py`) alongside `reading/`. ``
  - **Reason for restatement:** Parts `A5` (`reading/comment.py:486-506`, `reading/readers.py:35-43, 122-151`) and `I3` (`reading/comment.py:640-766`, `reading/prose.py:100-155`) show that the boundary defect spans `reading/` as well as `desk/evaluate/passes.py`: `reading/comment.py` itself hardcodes `value.reader == "rust-lexical"` outside `reading/readers.py` (so adding a third reader-backed language requires editing language-agnostic `reading/comment.py`, violating `.claude/rules/backend.md:47-53`, not merely editing `reading/` generally), and `Fragment` flattens prose without retaining parsed delimiter form or shared structural prose runs, which is why `reading/prose.py` reconstructs line indents from raw-prefix regexes and `desk/evaluate/passes.py` re-parses raw comment text and structural runs from scratch.

---

## Per-Criterion Check

### Criterion 1: Single source of comment delimiter and marker stripping
- **Test 1 (Checkable against a proposed design): PASS.** A reader can trace where delimiter identity (opener and closer kind, parenthesization, quote spelling, trailing code suffix) and marker-stripped body content are computed and consumed in any proposed design, verifying that they derive from one comment-reading definition rather than a second raw-text parser in `desk/`.
- **Test 2 (Describes the result, not a solution's shape): PASS.** States what becomes unexpressible (delimiter-offset divergences between comment reading and wrap-equivalence evaluation such as `C1`) without prescribing any named pattern, data structure, field layout on `Fragment`/`Comment`, or function placement.
- **Evidence check: PASS.** Directly supported by `C1`, `W9` (`passes.py:672`), `A5` (`passes.py:629-782` vs `reading/comment.py:640-766`), and `I3` (`reading/comment.py:705-707` vs `passes.py:672-676`, `734-782`).
- **Fit against restated P19: PASS.** Directly addresses the duplicated delimiter and marker stripping across `reading/comment.py` and `desk/evaluate/passes.py`.

### Criterion 2: Per-language lexical isolation across `desk/` and language-agnostic comment handling
- **Test 1 (Checkable against a proposed design): PASS.** A reader can inspect a proposed design's module imports, conditionals, and language-extension points to verify that no `desk/` module imports `reading.<lang>.*` or inspects reader identifiers or per-language lexical rules, that language-agnostic comment and evaluation modules have no hardcoded branches on language or reader names (such as `"rust-lexical"`), and that adding a new reader-backed language touches only that language's reader package, its `.toml` language definition, and installed-reader registration.
- **Test 2 (Describes the result, not a solution's shape): PASS.** States the architectural isolation invariant and extension boundary from `.claude/rules/backend.md:47-53` without prescribing Strategy, Registry, `ReaderBinding` field shapes, or specific call signatures.
- **Evidence check: PASS.** Directly supported by `A5` (`passes.py:46-52, 770-772`, `reading/comment.py:486-506`, `reading/readers.py:35-43, 122-151`), `I3` (`passes.py:766-773`), and `.claude/rules/backend.md:47-53`.
- **Fit against restated P19: PASS.** Aligns directly with the restated problem across both `desk/evaluate/passes.py` and `reading/comment.py`.

### Criterion 3: One structural prose-folding grammar across wrap evaluation and Stage 7a `lost`
- **Test 1 (Checkable against a proposed design): PASS.** A reader can check any proposed design to verify that wrap-equivalence evaluation and Stage 7a `lost` derive structural prose runs and paragraphs from a single grammar rather than parallel line folders, and agree on all seven listed constructs (fenced code blocks matching opening character/minimum length and inline fenced spans, `>>>` / `...` doctest runs, Markdown `#` headings and `:` section headers, bullet and numbered list items, `|` table rows, bare `name:` / bolded `**name**:` / `:field:` entries, and tab-expanded line and continuation indentation).
- **Test 2 (Describes the result, not a solution's shape): PASS.** Specifies the shared prose-grammar invariants and construct coverage without prescribing module placement, intermediate AST/token types, or folding state-machine mechanics.
- **Evidence check: PASS.** Every listed construct and divergence is directly documented in `I3` (`passes.py:520-626` vs `reading/prose.py:69-83, 100-155, 181-266`).
- **Fit against restated P19: PASS.** Directly addresses the parallel structural prose-folding grammars and their documented divergences.

### Criterion 4: Behavioral fidelity for both wrap-equivalence evaluation and `lost` sentence extraction
- **Test 1 (Checkable against a proposed design): PASS.** Every positive wrap-equivalence case (single-line vs multi-line delimited comments including Rust `/* ... */` and `/** ... */`), every non-equivalence boundary (differing prose words, paragraph breaks, list/field/header/table structure, verbatim indentation or internal whitespace in fenced code blocks and doctests, comment or quote delimiter spelling, leading indentation, trailing newline presence, trailing suffixes), and `lost` sentence extraction over reader-backed fragments and freeform prose/code files can be checked directly against a proposed design's behavior.
- **Test 2 (Describes the result, not a solution's shape): PASS.** Purely behavioral end-to-end equivalence, distinction, and extraction properties; prescribes no internal design shape.
- **Evidence check: PASS.** Directly supported by `C1`, `W9` (`passes.py:672`), `I3`, `passes.py:571-580, 744-783`, `reading/prose.py:100-266`, and `flows/lost.py:154-167`.
- **Fit against restated P19: PASS.** Verifies resolution of `C1`/`W9@672` and non-regression across wrap evaluation and Stage 7a `lost`.

### Criterion 5: Elimination of duplicated machinery within leaf/middle area boundaries
- **Test 1 (Checkable against a proposed design): PASS.** A reader can verify that the parallel delimiter-stripping and structural prose-folding functions in `desk/evaluate/passes.py` are removed and check the proposed design's module imports against `.claude/rules/design.md`'s area table (`reading` remains a leaf importing no higher area, `desk` imports only permitted leaves, and `tests/test_areas.py` gains no `KNOWN` crossings).
- **Test 2 (Describes the result, not a solution's shape): PASS.** States the removal of duplicated machinery and preservation of governing area-directionality rules without prescribing how `reading` or `desk` organize their types or interfaces internally.
- **Evidence check: PASS.** Directly supported by `A5`, `I3`, `.claude/rules/design.md:28-51`, and `tests/test_areas.py:9-68`.
- **Fit against restated P19: PASS.** Ensures the duplication in `desk/evaluate/passes.py` is eliminated within governing area boundaries.

---

## Passing Criteria for P19 (5 of 5 passed)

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
