# Solution Candidates for P22 (`P22-agent-1`)

## Stepping Back: Impossible by Design

Soft-wrap conflicts in `comment-review` happen for two structural reasons:
1. **Conflated representation in the merge algebra**: `differences.compose` (`src/comment_review/differences.py:158-295`) diffs raw physical lines and raw tokens (`\n`, horizontal whitespace, words, punctuation), treating a soft-wrap continuation sequence (`"\n    # "`, `"\n     * "`, `"\n    "`) inside a prose paragraph as ordinary content tokens on par with words and code fences.
2. **Boundary-specific pre-filtering**: `_unify_wraps` (`src/comment_review/desk/evaluate/passes.py:793-807, 870`) was bolted in front of only one of four composition sites (`_from_sides`), hashing entire paragraphs into an opaque tuple (`_wrap_key`) that can detect whole-paragraph wrap identity (`key_a == key_b`) but cannot align or merge two paragraphs that differ in both words and soft wrapping.

At the extreme representation limit, soft-wrap conflicts would vanish completely if `Page`, `Mark`, `Answer`, and `Place` never carried soft-wrapped raw strings at all -- storing prose runs solely as unwrapped token lists in an AST and letting `results/compositor.py` wrap every touched comment once at Stage 7. In the real machinery, going that far violates two required invariants:
- A lone intentional re-wrap proposal would collapse to `Place.base` (`State.STANDS`, unchanged), violating Criterion 5 and `tests/test_passes.py:1839-1861`.
- Fixing one word in a 15-line hand-wrapped comment (or a sentence-per-line comment such as `"# one\n# two\n# three\n"` in `tests/test_passes.py:1618-1625`) would reflow all untouched lines of the paragraph, producing noisy multi-line diffs.

What makes P22 **impossible by design while preserving raw-comment fidelity** is moving the equivalence relation *into the single paragraph-composition algebra itself*:
1. **One composition contract** for addressed comment paragraphs (`compose_comment`), called by every paragraph-merging boundary (`composed_side`, `_from_sides`, `flows.answers._one_answer`, and `flows.chief_copy` synthesis probes) -- making cross-boundary divergence unexpressible.
2. **A two-layer quotient representation** (`CommentProjection`) where every soft-wrap separator between words inside a soft-wrappable prose run carries **both** its semantic equivalence class (`SOFT_SEP`) and its surface trivia (`.raw`, e.g. `" "` vs `"\n    # "`). Because `SOFT_SEP == SOFT_SEP` during semantic diffing and conflict checking (`_meet`), a soft-wrap difference on unedited words **cannot** generate a competing edit span, while surface `.raw` trivia remains available to preserve untouched line breaks and lone re-wraps byte-for-byte.

### Explored and Dropped Approaches

- **Dropped -- Call existing whole-paragraph `_unify_wraps` at `composed_side` and `_one_answer`**: Satisfies Criteria 1-2 for whole-paragraph wrap-identical proposals, but completely fails Criterion 3 whenever one proposal edits words and re-wraps untouched prose (including single-role `drop`/`move` + `correct`/`patch` where `Fragment.cut` at `src/comment_review/reading/comment.py:60-163` re-wraps remaining words across a line break that the second mark's quote spans).
- **Dropped -- Unconditional unwrap-merge-rewrap via `textwrap.wrap`**: Flattening `base` and `sides` to unwrapped strings, running `differences.compose`, and wrapping every prose run with `textwrap.wrap` destroys intentional untouched line breaks inside prose runs (collapsing `"# one\n# two\n# three\n"` -> `"# 1 2 3\n"` against `tests/test_passes.py:1618-1625` and `tests/test_passes.py:1964-1986`, and corrupting unfenced indented usage blocks like `USAGE_DOCSTRING` in `tests/test_comment_wrapping.py:1026-1052`).

---

## Candidate 1 [BEST POSSIBLE END RESULT]: Quotient-Token Comment Projection & Two-Layer Semantic/Layout 3-Way Merge (`reading` + `differences` + `desk` + `flows`)

### How it works and how it changes the machinery

This candidate replaces the split between one-way `_wrap_key` hashing (`desk/evaluate/passes.py:519-807`) and comment-blind raw token merging (`differences.py:158-295`) with one lossless **Quotient-Token 3-Way Merge** service over parsed comment forms.

1. **Lossless `CommentProjection` in the `reading` leaf (`src/comment_review/reading/`)**:
   - Using `reading.comment.comment_form` (dispatched via `ReaderBinding` in `reading/readers.py` with zero `"rust-lexical"` or `first_literal` imports in `desk/evaluate/passes.py`), parse any raw comment `(path, series, anchor, raw_text)` into a `CommentProjection`:
     - **`envelope_key`** (semantic): `("EMPTY",)` for `raw_text == ""`; `("MARKER_ONLY", normalized_raw)` when `comment.text == ""` and `raw_text != ""` (keeping `""` vs `"# \n"` distinct per Criterion 4); otherwise `(first_indent, fragment_envelopes)` where each fragment records its delimiter kind (`"#"`, `"#:"` when uniform across lines, `"//"`, `"///"`, `"//!"`, `"/*"`, `"/**"`, `"/*!"`, or `("docstring", parenthesised, quote_opener)`), `closer`, and `suffix`.
     - **Fragment layout metadata** (surface trivia): per-fragment `(opener_sep, continuation_prefix, closer_sep)` -- e.g. inline `(" ", "     * ", " ")` vs multi-line `("\n     * ", "\n     * ", "\n     ")` on `/* ... */`, or inline `("", "    ", "")` vs closing-line `("", "    ", "\n    ")` on `"""..."""`.
     - **`tokens: tuple[ProjectedToken, ...]`**: a lossless tokenization of the fragment body where each token carries `(semantic, raw)`:
       - `SectionBreak(raw)`: blank comment lines between sections; `semantic = ("SECTION",)`.
       - `VerbatimLine(raw)`: fenced code block delimiters and interior lines (tracking fence char/length and ignoring inline backtick spans), `>>>`/`...` doctests and subsequent output lines in that section, `|` table rows, and unfenced blocks indented deeper than the prose paragraph base indent (`USAGE_DOCSTRING`); `semantic = ("VERBATIM", raw_without_eol)` so any whitespace or indent change inside verbatim constructs is a semantic edit.
       - `RunStart(kind, indent, marker, raw)`: structural run boundaries -- headers ending in `:`, Markdown `#` headings, bullet items (`[-*+][ \t]`), numbered items (`\d+[.)][ \t]`), and field entries (`name:`, `:param x:`, `**x**:` at `<=` active field indent); `semantic = ("RUN", kind, indent, marker)` so list/field/header flattening (`"- a\n- b"` vs `"- a - b"`, `"x: 1\ny: 2"` vs `"x: 1 y: 2"`, `"Returns:\n v"` vs `"Returns: v"`) produces distinct semantic tokens and never unifies.
       - `Word(text)`: non-whitespace word `\w+` or punctuation `[^\w\s]` inside a prose run; `semantic = ("WORD", text)`, `raw = text`.
       - `SoftSep(raw)`: any inter-word whitespace or soft line break + continuation marker/star/indent (`" "`, `"\n    # "`, `"\n     * "`, `"\n    "`) *between two `Word` tokens inside the same soft-wrappable prose run*; **`semantic = ("SOFT_SEP",)`**.
   - **`wrap_key(address, anchor, text)`** is simply `(projection.envelope_key, tuple(t.semantic for t in projection.tokens))` (plus `terminated` flag when comparing standalone raw strings, normalized across CRLF/LF). One parser defines both equivalence and merge tokens.

2. **Two-Layer 3-Way Merge (`compose_comment` in leaf `reading` / `differences`)**:
   Given `(address, anchor, base, sides, *, wrap_width: int = 88, newline: str = "\n")`:
   - **Step A -- EOL normalization & whole-paragraph wrap unification**:
     Normalize `\r\n`/`\r` to `\n`, recording `terminated = not base or base.endswith("\n")`. Group `sides` by `wrap_key(address, anchor, side)` and replace each equivalence group with `min(candidates, key=lambda t: rep_key(t, wrap_width))`.
     - If `len(set(unified.values())) == 1`: return that single representative (preserving `terminated` and `newline`). A lone re-wrap (`len(sides) == 1`, `side != base`) returns `side` untouched (Criterion 5); wrap-identical proposals across roles, single-role marks, or `--append` answers unify even when `base == ""` (two `add` marks).
   - **Step B -- Envelope & structural admission**:
     Project `base` and each distinct active side (`side != base`). If `base == ""` or any active side is `""` or `"MARKER_ONLY"` or unparseable, delegate to raw `differences.compose` (so two non-identical `add`s on `""`, or `""` whole-paragraph drop vs word edit / `"# \n"`, raise `CannotCompose`). If two active sides have differing `envelope_key`s (e.g. `///` vs `//`, `"""` vs `'''`, different `first_indent`), or one active side changed `envelope_key` while another edited body tokens under the old envelope, raise `CannotCompose` (Criterion 4).
   - **Step C -- Semantic 3-way diff & conflict check**:
     Diff `[t.semantic for t in side.tokens]` against `[t.semantic for t in base.tokens]` with `SequenceMatcher(autojunk=False)` (two-level section/run -> intra-run `SequenceMatcher(autojunk=False)`, matching `differences._compose_tokens`).
     - Pure soft-wrap differences match as `equal` (`("SOFT_SEP",) == ("SOFT_SEP",)`), emitting zero conflict spans.
     - Identical semantic edits `(i1, i2, semantic_replacement)` from multiple sides deduplicate once, choosing the replacement raw-token slice from the proposer with minimum `rep_key`.
     - Pairwise conflict check uses `differences._meet(a, b)`, with one boundary refinement for `SoftSep`-separated prose: when two edits are pure deletions `[a1, a2) -> ()` and `[b1, b2) -> ()` whose overlap `[max(a1, b1), min(a2, b2))` contains *only* `SoftSep` tokens (e.g. dropping both sentences of a two-sentence single-line comment `"# One. Two.\n"`), they coalesce into `[min(a1, b1), max(a2, b2)) -> ()` (vacating to `""` if no prose tokens remain). All overlapping word/punctuation/run/section/verbatim edits, same-position distinct insertions, or insertions strictly inside a replaced word span raise `CannotCompose`.
   - **Step D -- Single-donor layout projection & overflow-only reflow**:
     For each prose run in `base`:
     - Find which sides re-wrapped unedited `SoftSep` tokens in that run (`side_tok.raw != base_tok.raw` on an `equal` `SoftSep`, or single-line <-> multi-line `opener_sep`/`closer_sep` transition).
     - Pick **one deterministic layout donor** for that run: `base` if no side re-wrapped unedited gaps in that run; otherwise `min(rewrapping_sides, key=lambda s: rep_key(s, wrap_width))`. Unedited `SoftSep` gaps take `.raw` from that single donor (so two roles re-wrapping untouched sentence 2 at 60 vs 78 cols never union their line breaks into choppy 2-word lines, Role A's lone re-wrap of `base` combines cleanly with Role B's word edit, and `"# one\n# two\n# three\n"` + 3 word edits stays `"# 1\n# 2\n# 3\n"`).
     - If a fragment upgraded from single-line `/* ... */` to multi-line `/*\n * ...\n */` in `donor`, apply `donor`'s `(opener_sep, continuation_prefix, closer_sep)` across the fragment.
     - **Overflow-only reflow**: If at least one side wrapped the run within `wrap_width` (`donor != base` or a replacement span wrapped) and merging another side's longer word expansion pushed a physical line of that run over `max(wrap_width, donor_run_max_width)` (counting `len(anchor)` on line 0 of `c`-series trailing comments, matching `Fragment._set_run` at `reading/comment.py:88-92, 239-253`), reflow just that prose run with `textwrap.wrap` using its `lead` and `continuation_prefix`.
     - **Post-condition check**: Re-parse the composed string with `comment_at(address, result, anchor=anchor)` and verify its `wrap_key` equals the merged semantic key (falling back to raw `differences.compose` for multi-literal concatenated Python docstrings `"a " "b"` if literal quotes sit mid-run).

3. **Uniform wiring across all composition boundaries**:
   - **`desk.evaluate.passes.composed_side`** (`passes.py:79-136`): accepts `address: str = "", anchor: str = ""` (passed from `sides_of(place)` at line 157 as `place.address, place.anchor`, and inferred from `filed[0]` when omitted by direct 3-arg unit test callers, resolving `mark.to` when `Touch.DESTINATION`) and calls `compose_comment`. Covers `mark`, `check`, `collate`, `_verify_round_trip`, and `transcribe_copy`.
   - **`flows.answers._one_answer`** (`flows/answers.py:330-339`): calls `compose_comment(first.address, first.anchor, base, {f"answer {i}": one.change for i, one in rewrites})`. Covers `diff-mark --append` and `turn`.
   - **`desk.evaluate.passes._from_sides` & `owed_a_say`** (`passes.py:200-246, 851-900`): unifies wrap-equivalent sides first; when `len(distinct) > 1`, calls `compose_comment(place.address, place.anchor, place.base, sides)` and unifies any `sides[role]` whose `wrap_key` already equals `wrap_key(composed)` to `composed` before `owed_a_say` (so a role that already proposed all the composed words modulo soft wrapping -- e.g. Role B when Role A only re-wrapped `base` -- is not owed a redundant reread turn, while Role A *is* owed a turn for Role B's unseen word edit, and disjoint word-editing roles both remain in `owed`).
   - **`flows.chief_copy`** (`flows/chief_copy.py:306, 420, 443, 473, 577`): replaces raw `compose(base_d/base_o, sides)` with `compose_comment(place.address, place.anchor, base, sides)` so `synthesize_chief_copy`'s companion-mark probes match `transcribe_copy`'s `composed_side` fold identically (Criterion 6).
   - **Pure `differences.compose(base, sides)`**: stays intact as the unaddressed low-level leaf merger (`tests/test_differences.py` passes unchanged).
   - **Area isolation (`Criterion 7`)**: `CommentProjection` lives in `reading` (leaf); `compose_comment` lives in `differences` (importing leaf `reading`) or `reading/compose.py` (importing leaf `differences`). Zero forbidden cross-area imports in `tests/test_areas.py`, and 260 lines of duplicated parser code leave `desk/evaluate/passes.py`.

4. **What else would have to change for the complete end result (eliminating hardcoded `_WRAP_WIDTH = 88` in `W9`)**:
   - P22's 7 criteria are satisfied immediately with `wrap_width: int = 88` as the default parameter on `compose_comment` / `unify_wraps`.
   - To eliminate the hardcoded `88` across repositories with 72-, 79-, or 100-column style sheets (`W9`), Stage 1 already measures `min(published width, observed comment wrap)` (`SKILL.md:186-213`, `references/compact.md:32-33`). Threading an optional `wrap_width: int | None = None` field (defaulting to `88` when absent) from `stage open --width <n>` (or `topology.toml`) onto `Jacket`, seeded `EditCopy`, `MasterProof`, and turn `Slot`s lets `mark`, `check`, `collate`, `diff-mark`, `turn`, and `transcribe_copy` pass the repo's measured comment wrap width into `compose_comment` without requiring `mark`, `diff-mark`, or `turn` to read `jacket.json`.

### Rules, thresholds, special cases, and owner decisions

- **Rules & special cases added**:
  1. `SoftSep`-only overlap between two adjacent deletions coalesces into one deletion (and vacates the comment to `""` if zero prose tokens remain).
  2. Single deterministic layout donor per prose run (`min(rewrapping_sides, key=rep_key)`, or `base` if none re-wrapped unedited gaps), preventing unioned line breaks when two sides re-wrap the same untouched sentence at different columns.
  3. Overflow-only reflow via `textwrap.wrap` when a merged word expansion causes a wrapped run's physical line to exceed `max(wrap_width, donor_run_max_width)`.
  4. Uniform `#:` doc-comment prefixes and unfenced deeper-indented blocks (`USAGE_DOCSTRING`) are preserved as distinct opener/verbatim structures rather than stripped or folded into prose.
- **Thresholds**:
  - `wrap_width` defaults to `88` unless populated from Stage 1's style-sheet comment wrap width (`min(published width, observed comment wrap)`).
- **Decisions left for the project owner**:
  1. **Threading Stage 1 `wrap_width` into containers now vs keeping default `88` for 0.2.4**: Whether to add optional `wrap_width` to `stage open` / `EditCopy` / `MasterProof` / `Slot` (`SKILL.md` passing Stage 1's width) in this branch, or land `compose_comment(..., wrap_width=88)` first without wire-schema additions.
  2. **Role `owed_a_say` when Role A only re-wraps `base` and Role B edits words**: Under Criterion 5, unifying `sides[role]` when `wrap_key(sides[role]) == wrap_key(composed)` asks only Role A (who has not seen Role B's word edit) and does not re-ask Role B (whose words stand, now wrapped to Role A's width). Confirm whether Role B should ever be asked to approve Role A's pure soft-wrap change, or whether word/structure equivalence settles Role B's consent as Criterion 5 states.

### What happens with the next case nobody has seen

- **New reader-backed language (e.g. Go, C/C++, TypeScript, SQL)**: Absorbed without touching `desk/`, `differences.py`, or `flows/`. Once the language's `ReaderBinding` and `.toml` definition register its line/block comment delimiters in `reading/`, `CommentProjection` and `compose_comment` automatically support whole-paragraph and mixed wrap+word composition for that language.
- **Single-line vs multi-line block comments (`/* a. b. */` vs `/*\n * a.\n * b.\n */`) and trailing `c`-series multi-line block comments**: Absorbed by separating semantic `envelope_key` (`"/*"`, `"*/"`) from fragment layout trivia `(opener_sep, continuation_prefix, closer_sep)` and counting `anchor_width` on line 0.
- **Multi-literal concatenated Python docstrings (`("part one "\n "part two")`) with concurrent mixed word edits AND shifted literal boundaries**: Whole-paragraph wrap unification absorbs identical-word re-wraps across different literal splits; if two proposals simultaneously edit different words *and* re-split adjacent string literals at different points inside a multi-literal expression (especially with raw `r"..."` vs cooked `"..."` escapes), `CommentProjection`'s `comment_at` post-condition falls back to raw `differences.compose` (escalating if literal boundaries overlap) rather than risking malformed string-escape re-serialization. Supporting cross-literal reflow of mixed `r"..."`/`"..."` concatenated docstrings would require a Python literal re-encoder rule.

---

## Candidate 2: Base-Aligned Soft-Wrap Pre-Normalization Around Existing `differences.compose` + Post-Merge Run Reflow

### How it works and how it changes the machinery

Instead of introducing a `ProjectedToken` 3-way merge engine, this candidate retains `differences.compose` (`_compose_tokens`) unchanged as the sole 3-way merger and wraps it in a shared `compose_at_place(address, anchor, base, sides, *, wrap_width=88, newline="\n")` adapter used at all four composition sites (`composed_side`, `_from_sides`, `flows.answers._one_answer`, `flows.chief_copy`).

1. **Step 1 -- Shared whole-paragraph `_unify_wraps`**: Group `sides` by `wrap_key(address, anchor, side)` (delegating delimiter stripping to `reading.comment` so single-line `/* ... */` bug `C1` is fixed) and pick `min(group, key=rep_key)`. If only one distinct text remains, return it directly.
2. **Step 2 -- Project each side's unedited prose-run soft wraps back onto `base`'s raw layout**:
   For each distinct side `S` sharing `base`'s comment envelope (`base != ""`, `S != ""`):
   - Parse `base` and `S` into sections and structural runs.
   - Where sections and runs align and a `ProseRun` in `S` differs from `base`, align their whitespace-split word tokens with `SequenceMatcher(autojunk=False)`.
   - Rewrite `S` into a temporary raw comment `S_aligned` in which every inter-word gap between two `equal` (unedited) base words is restored to **`base`'s exact raw separator** (`" "` or `"\n<base_prefix>"`), and if `base` was single-line `/* ... */` while `S` was multi-line `/*\n * ...\n */`, collapse `S_aligned`'s opener/closer to `base`'s single-line envelope for the diff.
3. **Step 3 -- Delegate to `differences.compose(base, aligned_sides)`**:
   - Because soft-wrap changes on unedited words have been stripped from `S_aligned`, `differences.compose` diffs only actual word, punctuation, structural, and verbatim changes against `base`, raising `CannotCompose` on true overlaps.
4. **Step 4 -- Re-apply winning wrap layout**:
   - If any side `S` had `S_aligned != S` (meaning at least one side intentionally re-wrapped `base` or wrapped an edited paragraph), re-wrap only the re-wrapped prose runs of the composed output to the winning donor's target width (via `Fragment._set_run` / `textwrap.wrap`).

### Rules, thresholds, special cases, and owner decisions

- **Rules & special cases added**:
  1. Pre-merge string reconstruction (`S -> S_aligned`) translating multi-line delimited comments (`/*\n * ...\n */`, `"""\n...\n"""`) to match `base`'s opener/closer layout before `differences.compose` runs, then re-expanding after `differences.compose`.
  2. Internal soft-wrap normalization inside *replaced* multi-word spans: if Side A replaces `"old"` with `"very\n# long new"` on line 1 while Side B inserts `"# extra\n"` after line 1, `differences.compose`'s outer line-level `SequenceMatcher` (`differences.py:256`) sees a line-count change on line 1 unless replacement-internal soft wraps are also flattened to `" "` during Step 2 and re-wrapped in Step 4.
  3. Post-merge `textwrap.wrap` reflow on runs where `S_aligned != S`, bounded by `wrap_width` (default `88`).
- **Decisions left for the project owner**:
  - Same `wrap_width` container-threading decision and `owed_a_say` consent confirmation as Candidate 1.

### What happens with the next case nobody has seen

- Because Candidate 2 round-trips through raw physical lines to satisfy `differences.compose`'s line-first `SequenceMatcher`, unseen combinations of envelope layout transitions (e.g. a Python docstring with trailing `; x = 1` suffix switching from single-line to multi-line, or mixed comment fragments `/* a */ /* b */` on one line in Rust) require custom string-rewriting bridges in Step 2 and Step 4. In addition, Step 4's `textwrap.wrap` reflows the entire touched prose run to greedy column breaks rather than preserving a donor's exact hand-chosen line breaks when no overflow occurred.

---

## Candidate 3: Hierarchical Comment-AST 3-Way Merge with Modified-Run Typesetting (`Fragment._set_run`)

### How it works and how it changes the machinery

This candidate replaces flat token merging on comments with a **tree-structured 3-way merge** over a parsed `CommentAST` (`CommentNode -> FragmentNode -> SectionNode -> VerbatimNode | ProseRunNode(words)`), keeping raw slices on every AST node so untouched subtrees emit their exact original bytes and only merged `ProseRunNode`s are typeset.

1. **Parse into `CommentAST` (`reading/`)**: Every `FragmentNode`, `SectionNode`, and `RunNode` retains its `.raw_slice` alongside its normalized words/lines. Whole-paragraph wrap unification compares `CommentAST` value equality (ignoring `.raw_slice`) and picks `min(candidates, key=rep_key)` when ASTs match.
2. **Hierarchical 3-way AST merge**:
   - Envelopes must match across active sides (else `CannotCompose`).
   - Sections align via `SequenceMatcher` over section keys; non-overlapping section insertions/deletions compose, and sections edited by only one side keep that side's `.raw_slice` verbatim.
   - Within a section modified by `>= 2` sides, runs align via `SequenceMatcher`; a run modified by only one side keeps that side's `.raw_slice` verbatim.
   - Within a `ProseRunNode` modified by `>= 2` sides, word/punctuation tokens (`\w+ | [^\w\s]` plus inline adjacency flags) merge via 1D `SequenceMatcher` + `_meet`.
3. **Local run typesetting**: Any `ProseRunNode` whose words came from `>= 2` sides is typeset into raw comment lines using `Fragment._set_run`'s existing `textwrap.wrap` formatter (`reading/comment.py:188-253`) at the winning donor's width (capped at `wrap_width`). Wire into `composed_side`, `_from_sides`, `_one_answer`, and `chief_copy`.

### Rules, thresholds, special cases, and owner decisions

- **Rules & special cases added**:
  1. Three nested levels of `SequenceMatcher` alignment (sections -> runs -> words), with similarity-matching rules needed so a modified `ProseRunNode` aligns as a `"replace"` of the corresponding base `ProseRunNode` rather than `"delete" + "insert"` (since `"delete" + "insert"` at the run level would falsely treat two disjoint word edits in the *same* prose run as two competing whole-run replacements!).
  2. Special-case line-break preservation rule for short multi-line prose runs: when two or more proposals edit different lines of a deliberately short-wrapped prose run (such as `_LINES = "# one\n# two\n# three\n"` -> `"# 1\n# 2\n# 3\n"` in `tests/test_passes.py:1618-1625`), `Fragment._set_run`'s `textwrap.wrap` would collapse `"# 1\n# 2\n# 3\n"` onto one line `"# 1 2 3\n"` unless an extra heuristic detects non-fill manual line breaks in `base`.
- **Decisions left for the project owner**:
  - Run-similarity threshold for pairing modified `ProseRunNode`s across sides (e.g. shared structural kind/header or word-overlap ratio), plus `wrap_width` threading.

### What happens with the next case nobody has seen

- Absorbs section additions/removals and single-to-multiline block comment transitions cleanly because untouched sections/runs keep `.raw_slice` and merged runs render fresh delimiters via `_set_run`.
- Fragile on the next unseen intra-section prose edit: whenever two roles make heavy disjoint edits in one paragraph (dropping word-overlap similarity below the run-pairing threshold), the run-level aligner can misclassify a paired run edit as competing run replacements, OR `textwrap.wrap` collapses deliberate manual line breaks inside that run -- requiring new similarity or manual-break heuristics that Candidate 1's flat `ProjectedToken` + `SoftSep` donor model avoids completely.

---

## Notes for the Coordinator (Cross-Problem Interactions)

1. **Direct structural overlap with `P19` (`reading/comment.py`, `reading/prose.py`, `reading/readers.py`, `desk/evaluate/passes.py`)**:
   - `P19` addresses `passes.py:46-53, 520-783` duplicating `reading/comment.py`'s delimiter stripping (introducing `C1` on single-line Rust `/* ... */`) and `reading/prose.py`'s structural prose folding, plus `"rust-lexical"` branching outside `reading/readers.py`.
   - Candidate 1's `CommentProjection` in `reading/` is the exact shared representation both `P19` and `P22` need: `Fragment` / `CommentProjection` produced once in `reading/` (via `ReaderBinding`) supplies `fragment_paragraphs` for `lost` (`P19`) *and* `wrap_key` + `compose_comment` for `P22`, deleting all 260 duplicated lines in `desk/evaluate/passes.py` and fixing `C1` once. The solutions for `P19` and `P22` should be unified on that single `reading/` projection rather than introducing two parsers.
2. **Interaction with `P1` (`flows/chief_copy.py` Stage 5 boundary)**:
   - Criterion 6 requires `synthesize_chief_copy` decomposition to agree with `transcribe_copy` folding. Routing `flows/chief_copy.py:306, 420, 443, 473, 577` through `compose_comment` guarantees agreement with `composed_side` inside `transcribe_copy` (and lets companion patches compose across mover/origin soft-wraps). If `P1`'s chosen design replaces multi-mark reverse-compilation in `chief_copy.py` with a direct post-merge representation, those five probe calls in `chief_copy.py` go away with `chief_copy.py` while `compose_comment` continues to govern `composed_side`, `_from_sides`, and `flows.answers._one_answer` unchanged.
3. **Scope note on raw finding `I2`**:
   - Raw finding `I2` in `P22`'s problem record also cited `differences.diff3` missing line-break and final-newline normalization in `flows/proof_views.py:64-67, 153, 210` (`======= <side>` / `>>>>>>> end` glued onto unterminated lines). `P22`'s collated statement and 7 criteria cover only wrap-equivalence and composition; noting this so the `differences.diff3` normalization half of `I2` is not lost if not covered under a separate problem ID.
