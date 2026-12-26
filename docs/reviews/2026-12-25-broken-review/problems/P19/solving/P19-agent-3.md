# Solution Candidates for P19 (`P19-agent-3`)

## Impossible by design

P19 arises because `reading/comment.py` parses a comment's lexical envelope (delimiters, continuation markers, trailing code suffixes) and marker-stripped body lines once in `_comment_fragment` (`src/comment_review/reading/comment.py:640-791`) and `_concatenated_or_first` (`src/comment_review/reading/docstring.py:83-163`), and then discards both the parsed delimiter identity and the marker-stripped body lines when constructing `Fragment` (`reading/comment.py:47-59`). Because `Fragment` retains only `raw_text`, space-flattened `paragraphs`, and character offsets `positions`:

1. `reading/prose.py:fragment_paragraphs` (`lines 100-155, 243-266`) has to re-infer delimiters and line indentation from `raw_text` using raw-prefix regexes (`_OPENED_LINE0`, `_DELIMITED_STAR`, `_LINE_COMMENT`), and gives up altogether on `Docstring` where `positions == ()` (`line 110`).
2. `desk/evaluate/passes.py` (`lines 46-53, 520-783`) reaches across into per-language internals (`reading.rust.scanner.comment_scanner`, `reading.docstring.first_literal`, `definition.reader == "rust-lexical"`), re-parses delimiters from `part.raw_text` (omitting `starts[0] += len(indent + op)` in `_delimited_body` at `line 672`, producing `C1`), and runs a second line-folding state machine (`_section_runs`) whose grammar diverges from `reading/prose.py:_fold_entries`.
3. `reading/comment.py` itself hardcodes `value.reader == "rust-lexical"` (`line 496`), Python string-literal regexes `(?i)[rub]*("""|'''|"|')` (`lines 688, 697`), Python `;` statement-separator stripping (`lines 714-718`), and `/*` margin-star stripping (`lines 731-742`), while `reading/docstring.py` sits at top-level `reading/` importing `reading.python.{documentation,records,scanner}`.

Making P19 **impossible by design** requires three structural properties:
1. **Per-language lexical comment framing lives exclusively behind `ReaderBinding` (`DP12.1`, `DP12.2`)**: each language's reader package (`reading/python/`, `reading/rust/`) parses raw comment/docstring text into language-agnostic `Fragment` envelopes and marker-stripped body lines; neither `reading/comment.py` nor `desk/` can name a language, a reader identifier, or a language's lexical tokens.
2. **Parse once, retain on `Fragment`**: `Fragment` carries its parsed delimiter identity and marker-stripped body lines directly from `comment_form`, so no downstream consumer ever slices raw comment openers, closers, or continuation stars again (`C1` becomes unexpressible).
3. **One structural prose-run grammar (`reading/prose.py`)**: one parser turns marker-stripped body lines into typed structural prose runs (`ProseRun`), and both wrap-equivalence evaluation (`desk/evaluate/passes.py`) and Stage 7a sentence extraction (`flows/lost.py` via `fragment_paragraphs` and `freeform_paragraphs`) project directly from those runs.

*(Dropped early during exploration: patching `starts[0] += len(indent + op)` in `passes.py` or exposing `_fragment_opener_and_body` as a second raw-text parser in `reading/comment.py` while keeping `_section_runs` and `_fold_entries` separate. Both leave two delimiter parsers or two prose-folding grammars in place and still fail Criteria 1, 2, and 3.)*

---

## Candidate 1 (Best Possible End Result): Reader-Bound Lexical Comment Framing + Typed `DelimiterForm` & `ProseRun` IR

### How it works and how it changes the machinery

1. **Break the `CommentSpan` cycle and move all per-language lexical comment framing behind `ReaderBinding` (`reading/source.py`, `reading/readers.py`, `reading/python/`, `reading/rust/`, `reading/comment.py`)**:
   - Move `CommentSpan` (and introduce `DelimiterForm`) into `src/comment_review/reading/source.py` (re-exporting `CommentSpan` from `reading/comment.py` so existing callers remain compatible).
   - Define `DelimiterForm` as a language-agnostic frozen value object (`kind`, `openers`, `closer`, `parenthesised`).
   - Extend `ReaderBinding` (`src/comment_review/reading/readers.py:36-57`) with an optional keyword-defaulted lexical comment parser hook `parse_comment: CommentParser | None = None`:
     - **`"rust-lexical"` (`reading/rust/`)**: binds a Rust comment framer using `reading.rust.scanner.comment_scanner(definition)` and `definition.rules["comments"]`, stripping `/*` / `/**` / `/*!` openers and `*/` closers using exact scanned token offsets (`starts[0] += len(indent + op)` in one place) and stripping at most one conventional space/tab after continuation `*` via `r"^[ \t]*\*(?:[ \t]|$)"`.
     - **`"python-lexical"` (`reading/python/` + `reading/docstring.py`)**: moves Python string-literal docstring parsing under `reading/python/` (keeping `reading/docstring.py` as a compatibility re-export) and populates `Fragment.delimiter` and `Fragment.body_lines` on parenthesised/concatenated `Docstring`s as well.
   - Result in `reading/comment.py`: **zero** references to `"rust-lexical"`, `reading.rust.*`, `reading.python.*`, `op.startswith("/*")`, `[rub]*`, or `";"`.

2. **Enrich `Fragment` with parsed envelope and marker-stripped body lines (`reading/comment.py:47-59`)**:
   - Add defaulted fields to `Fragment`: `delimiter: DelimiterForm = DelimiterForm()`, `body_lines: tuple[str, ...] = ()`, `inline_head: bool = False`.

3. **Unify structural prose-run parsing in `reading/prose.py` (`parse_prose_sections` -> `ProseRun`)**:
   - Define `ProseRun(kind, lines, verbatim)` and `parse_prose_sections(lines, *, inline_head=False, strip_md_headings=False)` walking `lines` in a single pass across fences, blank lines, doctests, table rows, Markdown `#` headings, bullets/numbered items/field entries, section headers, and `expandtabs(4)` indentation.

4. **Project both Stage 7a `lost` and Stage 5 `_wrap_key` from `parse_prose_sections`**:
   - `fragment_paragraphs(fragment)` and `freeform_paragraphs(rel, text)` use `parse_prose_sections`.
   - `desk/evaluate/passes.py` deletes ~260 lines of duplicated delimiter/section functions and per-language imports, calling `comment_wrap_key(comment_at(address, text, anchor=anchor))`.

5. **Guard per-language reader isolation in `tests/test_areas.py`**:
   - Assert no module outside `reading/<lang>/` and `reading/readers.py` imports `comment_review.reading.<lang>.*`.

### Rules, thresholds, special cases, and owner decisions

- **Rules / thresholds added**: `expandtabs(4)` relative body indent; CommonMark fence matching; `r"^[ \t]*\*(?:[ \t]|$)"` margin-star stripping.
- **Decisions left for the project owner**:
  1. Concatenated string-literal wrap equivalence (`tuple(dict.fromkeys(token_openers))` vs `tuple(token_openers)`).
  2. Keep `reading/docstring.py` as a thin compatibility re-export vs moving `Docstring` completely into `reading/python/docstring.py`.

---

## Candidate 2: Shared `reading/comment.py` Delimiter Stripper + `ReaderBinding` Scanner/Literal Hooks + Unified Functional Line Folder in `reading/prose.py`

Adds `comment_scanner` and `literal_docstring` hooks to `ReaderBinding` while keeping `_comment_fragment` in `reading/comment.py` and using a boolean-flag `_fold_sections` function in `reading/prose.py`.

---

## Candidate 3: Canonical Comment String Projection (`canonical_comment_text`) Replacing Tuple Wrap Keys

Builds on Candidate 1's `ReaderBinding` + `ProseRun` and re-renders a canonical unwrapped comment string for `_wrap_key` comparison instead of a tuple key.

---

## Notes for the Coordinator (Cross-Problem Interactions)

1. **Direct interaction with `P22`**: `ProseRun` (`verbatim=False` vs `verbatim=True`) directly supports `P22` mixed wrap-plus-word composition.
2. **Co-existence in `src/comment_review/flows/lost.py` with `P1` and `P13`**: Preserves `fragment_paragraphs` and `freeform_paragraphs` signatures unchanged.
3. **Gate scope note (`tests/test_areas.py`)**: Adds per-language subpackage boundary assertion.
