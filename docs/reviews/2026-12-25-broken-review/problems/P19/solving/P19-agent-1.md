# Solution Candidates for P19 (`P19-agent-1`)

## Impossible-by-design framing

`P19` occurs because `reading/comment.py` (`comment_form` / `_comment_fragment`) already lexes comment openers, closers, literal docstrings, trailing suffixes, and marker-stripped body lines, **and then discards the parsed delimiter descriptor and marker-stripped lines** when constructing `Fragment` (retaining only flat space-joined `text`, `\n\s*\n`-flattened `paragraphs`, and character `positions`), while `ReaderBinding` (`reading/readers.py`) binds only whole-file `read` and `validate` callables with no paragraph-level comment or documentation-literal capability.

That two-part omission forced three downstream compensations:
1. `reading/comment.py:496-500, 531-540, 685-703` bypassed `ReaderBinding`, branching on `value.reader == "rust-lexical"` to import `reading.rust.scanner.comment_scanner` and reaching into `reading/docstring.py` (which imports `reading.python.{documentation,records,scanner}`) alongside hardcoded Python `[rub]*("""|'''|"|')` regexes.
2. `reading/prose.py:100-155, 243-266` (`fragment_paragraphs`) had to reconstruct comment line indentation from `Fragment.positions` using raw-prefix regexes (`_OPENED_LINE0`, `_DELIMITED_STAR`, `_LINE_COMMENT`), and gave up completely on parenthesised/concatenated `Docstring`s (`positions == ()`).
3. `desk/evaluate/passes.py:46-53, 520-783` (`_wrap_key`) reached directly into `reading.rust.scanner` and `reading.docstring`, duplicated `_grammar_for` and `_comment_fragment` (omitting `starts[0] += len(indent + op)` at line 672 and causing `C1`), and built a second structural prose folder (`_section_runs`) whose fence, doctest, heading, `:field:` / `**name**:`, and tab-indent rules diverged from `reading/prose.py` (`I3`).

To make `P19` impossible by design:
- Every per-language paragraph comment/literal scanner is dispatched through `ReaderBinding` in `reading/readers.py` (and `tests/test_areas.py` forbids importing `comment_review.reading.<lang>.*` outside `reading/<lang>/` and `reading/readers.py`).
- `Fragment` retains the exact `Delimiter` identity and marker-stripped `BodyLine`s computed once during `comment_form`, so no consumer ever re-slices comment delimiters from `raw_text`.
- A single structural prose parser in `reading/prose.py` produces typed `ProseRun` sections from `BodyLine`s, and both Stage 5 wrap-equivalence (`wrap_key`) and Stage 7a `lost` (`fragment_paragraphs` / `freeform_paragraphs`) are thin projections over that single parse.

*(Dropped weak approaches during exploration: (a) patching `starts[0] += len(indent + op)` in `passes.py` and synchronizing regexes across `_section_runs` and `_fold_entries`, which leaves parallel parsers/folders able to drift again and fails Criteria 1, 3, and 5; (b) driving all delimiter/literal stripping from declarative `.toml` regexes in `reading/comment.py` without `ReaderBinding` hooks, which fails on Rust nested `/* /* */ */` block comments, `////`/`/***` ordinary-comment rules, raw strings/lifetimes, `#![...]` inner attributes vs shebangs, and Python parenthesised/backslash-continued multi-literal docstrings already handled by each language's own scanner.)*

---

## Candidate 1 (Best possible end result): `ReaderBinding` Paragraph-Capability Dispatch + Delimiter/Body-Preserving `Fragment` + Single `ProseRun` Section Grammar in `reading/prose.py`

### How it works and how it changes the machinery

1. **Per-language lexical isolation via `ReaderBinding` (`reading/source.py`, `reading/readers.py`, `reading/python/docstring.py`, `reading/comment.py`, `tests/test_areas.py`):**
   - Move `CommentSpan` into `reading/source.py` (re-exported in `reading/comment.py` for existing callers) to break the `reading/comment.py <-> reading/rust/scanner.py` circular import.
   - Move Python's literal-docstring scanning (`scan_python`, `decode_escape`, `_expression`, single-literal prefix/quote matching from `definition.rules["literals"]` and `definition.rules["documentation"]`) out of `reading/comment.py` and top-level `reading/docstring.py` into `reading/python/docstring.py`. Keep `Docstring` in `reading/comment.py` as a language-agnostic decoded-literal `Comment` subclass parameterized by its payload `spans` and a reader-supplied `reread: Callable[[str], Comment | None]` closure (removing all `[rub]*` regexes and `reading.python.*` imports from language-agnostic `reading/` modules; `reading/docstring.py` is either removed with `tests/test_paragraph_text.py` updated to import `Docstring` from `reading.comment`, or kept as a pure 1-line re-export of `Docstring` containing zero `reading.python` imports).
   - Extend `ReaderBinding` (`reading/readers.py`) with two optional paragraph-level capabilities (both defaulting to `None`):
     - `comment_scanner: Callable[[LanguageDefinition], Callable[[str], tuple[CommentSpan, ...] | None]] | None = None` -- bound to `reading.rust.scanner.comment_scanner` on `"rust-lexical"` (and optionally paired with the block-comment interior margin pattern, e.g. `*`, from the reader/definition rather than checking `op.startswith("/*")` in `comment.py`).
     - `literal_reader: Callable[[LanguageDefinition], LiteralCommentReader] | None = None` -- bound to `reading.python.docstring.literal_comment_reader` on `"python-lexical"`, returning either a multi-literal/parenthesised `Docstring`, single-literal `(opener, closer, close_at)` bounds, or `None`.
   - Update `reading/comment.py:_grammar_for(suffix)` to resolve `(definition, binding)` through `reading.readers.reader_for(Path(f"m{suffix}"))`, eliminating `value.reader == "rust-lexical"` and all imports of `reading.rust.*` and `reading.python.*` outside `reading/<lang>/` and `reading/readers.py`.
   - Extend `tests/test_areas.py` (with a self-firing negative witness and zero `KNOWN` additions) to verify that no module in `src/comment_review/` outside `reading/<lang>/` and `reading/readers.py` imports `comment_review.reading.<lang>.*`.

2. **Single source of delimiter identity and marker-stripped body lines on `Fragment` (`reading/comment.py`):**
   - Introduce frozen value types `Delimiter` and `BodyLine` on `Fragment`:
     - `Delimiter(kind: Literal["unparsed", "plain", "line", "delimited", "literal"] = "plain", opener: str = "", closer: str = "", parenthesised: bool = False, quotes: tuple[str, ...] = ())`
     - `BodyLine(indent: int, text: str)` (where `indent` is tab-expanded column indent relative to the comment body margin via `ws.expandtabs(4)`, and `text` retains the marker-stripped line text for verbatim constructs)
     - `Fragment.delimiter: Delimiter`, `Fragment.body_lines: tuple[BodyLine, ...] = ()`, and `Fragment.allow_first_hanging: bool = False`.
   - Populate `delimiter`, `body_lines`, and `allow_first_hanging` directly inside `_comment_fragment` (which already executes `starts[0] += len(indent + op)` at `comment.py:706` before computing `closing = end_at - starts[-1]`, stripping `*/` from single-line `/* ... */` and `/** ... */` comments) and inside `literal_comment_reader` (preserving `\n` line breaks from `decoded` on parenthesised and concatenated `Docstring`s, and recording `parenthesised: bool` plus exact literal opener quote spellings `quotes`, while keeping flat `Fragment.text`, `Fragment.paragraphs`, and `Fragment.positions` unchanged so `Fragment.cut`, `without_once`, and `without_raw` preserve 100% of their behavior).
   - When a reader's `comment_scanner(raw_text)` returns `None` (e.g. non-comment code tokens or unterminated delimiters), mark `Delimiter(kind="unparsed")` as distinct from valid unmarked matter directives (`Delimiter(kind="plain")`, such as a leading shebang fragment before Rust comments) so malformed edits never wrap-unify across lines.

3. **One structural prose-folding grammar in `reading/prose.py`:**
   - Replace `desk/evaluate/passes.py:_section_runs` and `reading/prose.py:_fold_entries` + raw-prefix regexes (`_OPENED_LINE0`, `_fragment_line_indent`) with one structural parser:
     `fold_sections(lines: Sequence[BodyLine], *, allow_first_hanging: bool = False) -> tuple[tuple[ProseRun, ...], ...]`
     where `ProseRun(verbatim: bool, text: str)` represents one structural unit inside a blank-line-delimited section:
     - **Fenced code blocks** (`^(`{3,}|~{3,})(.*)$`): track `in_fence: str | None` across blank lines (instead of splitting on `\n\s*\n` before fence parsing); when `in_fence is None`, single-line inline spans (`"`" in rest` for backtick fences, `fence_seq in rest` for tilde fences) do not open a fence; close only when `fence_seq[0] == opener[0]`, `len(fence_seq) >= len(opener)`, and `not rest.strip()`; emit every line from opener through closer (including blank lines inside the fence) as `ProseRun(verbatim=True, text=line.text)`.
     - **Doctests**: outside fences, `stripped.startswith(">>>")` sets `in_doctest = True` until the next blank line; any line with `in_doctest` or `stripped.startswith((">>>", "..."))` emits `ProseRun(verbatim=True, text=line.text)`.
     - **Tables**: outside fences/doctests, `stripped.startswith("|")` emits `ProseRun(verbatim=True, text=line.text)` and closes continuation.
     - **Markdown `#` headings and `:` section headers**: pre-marked Markdown headings, `^#{1,6}(?:[ \t]+.*|[ \t]*)$`, and `stripped.endswith(":")` emit a standalone `ProseRun(verbatim=False, text=normalize_prose(stripped))` and close continuation so the next line starts a new run.
     - **Bullet and numbered list items** (`^(?:[-*+]|\d+[.)])[ \t]+`) and **`:field:` entries** (`^:[A-Za-z_][A-Za-z0-9_.-]*(?:[ \t]+[A-Za-z0-9_.*-]+)*:(?:[ \t]+|$)`): always start a new foldable item run (`in_item = True, para_indent = line.indent`).
     - **Bare (`name:`) and bolded (`**name**:`, `*name*:`) entries** (`^(?:\*{0,2}[A-Za-z_][\w.]*\*{0,2})(?:[ \t]*\([^)]*\))?[ \t]*:(?:[ \t]+|$)`): start a new foldable item run whenever `para_indent is None`, immediately after a header, or `line.indent <= para_indent`; when `line.indent > para_indent` on an indented continuation line, fold into the enclosing item rather than falsely splitting a wrapped `word:` continuation.
     - **Tab-expanded indentation (`ws.expandtabs(4)`)**: item runs fold continuation lines with `line.indent >= para_indent` and break on dedent (`line.indent < para_indent`); non-item prose runs absorb a line-0 hanging indent (`allow_first_hanging`), fold on equal `line.indent == para_indent`, and start a new run when indentation shifts (preserving indented non-fenced usage blocks).
   - Both consumers project `fold_sections`:
     - **`fragment_paragraphs(fragment)` and `freeform_paragraphs(rel, text)` (`lost`)**: project `fold_sections` to `[run.text.strip() for section in sections for run in section if run.text.strip()]` (retaining a minimal `positions` fallback only when `fragment.body_lines` is empty on synthetic `Fragment(...)` test literals, and sharing `_next_fence` in `_prose_file_paragraphs` so Markdown `.md` files obey the same nested/inline fence rules).
     - **`wrap_key(comment: Comment, raw_text: str) -> tuple` (`reading/prose.py`)**: returns `("", "")` if `raw_text == ""` else `("", raw_text)` when `comment.text == ""`; returns `("unparsed", raw_text)` if any fragment has `delimiter.kind == "unparsed"`; keeps `"plain"` directive fragments line-verbatim; and otherwise returns `(first_indent, trailing_newline, comment_suffix, tuple((part.delimiter, part.suffix, tuple(tuple((r.verbatim, r.text) for r in sec) for sec in fragment_sections(part))) for part in comment.fragments))`.

4. **Removal of duplicated machinery in `desk/evaluate/passes.py`:**
   - Remove all ~260 lines of duplicated delimiter stripping and prose-run folding (`_LITERAL_OPEN` through `_docstring_fragment_opener`, `lines 520-783`) and remove imports of `cue_of`, `CommentSpan`, `Fragment`, `LanguageDefinition`, `Docstring`, `first_literal`, `INSTALLED_REGISTRY`, `documents_in_literals`, `line_comment_marker`, `comment_scanner`, and `Series` (`lines 43-53`).
   - `_wrap_key(address, anchor, text)` in `desk/evaluate/passes.py` becomes a 2-line delegation: `return wrap_key(comment_at(address, text, anchor=anchor), text)`.

### Rules, thresholds, special cases, and decisions left for the project owner

- **Tab width for intra-comment structural indentation**: Uses 4 spaces (`expandtabs(4)`), consolidating `reading/prose.py:169`'s existing tab rule across wrap evaluation as well (while `first_indent` of the comment block in the file remains raw string equality so `\t# foo` and `    # foo` do not silently unify).
- **Continuation-line `name:` disambiguation rule**: Bare/bolded `name:` starts a new entry at `indent <= para_indent` (or after a blank/header) and folds as prose when `indent > para_indent` on a hanging continuation line, whereas explicit list markers (`- `, `1. `) and Sphinx `:field:` markers always open a new item at any indent.
- **Non-item indentation shift rule**: Non-item prose lines whose tab-expanded indent changes (other than a line-0 hanging indent immediately after an inline comment/literal opener) start a new structural run rather than folding across indent levels, keeping un-fenced indented usage/code blocks (`USAGE_DOCSTRING`) un-flattened in both `lost` and `wrap_key`.
- **Owner decisions**:
  1. Whether `src/comment_review/reading/docstring.py` should be deleted outright (updating `tests/test_paragraph_text.py:13` to import `Docstring` from `comment_review.reading.comment`) or kept as a deprecated 1-line re-export of `Docstring` (with all Python scanner logic moved to `reading/python/docstring.py`).
  2. Whether Markdown `>` blockquote lines inside code comments/docstrings (common in Rust `///` CommonMark docs) should also act as structural run boundaries in `fold_sections`, matching `_prose_file_paragraphs` on `.md` files.

### What happens with the next case nobody has seen

- **Adding a third reader-backed language** (e.g., Go/TypeScript with `//` and `/* ... */`, or another literal-documented language): Absorbed without touching `reading/comment.py`, `reading/prose.py`, or `desk/evaluate/passes.py`. Only `reading/<lang>/`, `references/languages/<lang>.toml`, and `INSTALLED_BINDINGS` in `reading/readers.py` change, and `tests/test_areas.py` prevents any future shortcut from importing `reading.<lang>.*` elsewhere.
- **Multi-paragraph, fenced, or `Args:` docstrings inside Python `(...)` or implicit string concatenation**: Absorbed automatically -- `Docstring` now populates `Fragment.body_lines` from `decoded` (keeping `\n`) and records all literal quote spellings, fixing latent paragraph-break flattening inside parenthesised docstrings without extra rules.
- **Unseen prose markup conventions** (e.g., reST `::` indented literal blocks or AsciiDoc `----` listing delimiters): A reST `::` header ends with `:` and its indented block starts a separate run from surrounding prose, but two roles differing *only* in line breaks or internal spacing inside an un-fenced, uniformly-indented reST `::` code block (or `----` AsciiDoc fence) would fold those interior lines as prose unless reST `::` / AsciiDoc `----` verbatim-block state is added to `fold_sections`.

---

## Candidate 2: Uniform `ReaderBinding.read_comment` Strategy + Eager `Comment` AST with Canonical Prose-Line Projection (Reaching Toward `P22`)

### How it works and how it changes the machinery

1. **Full per-reader paragraph strategy on `ReaderBinding` (`reading/readers.py`, `reading/python/`, `reading/rust/`, `reading/comment.py`):**
   - Instead of `reading/comment.py` coordinating three comment modes (`comment_scanner` spans, `literal_reader`, and `line_comment_marker` fallback), `ReaderBinding` requires a single `read_comment(series, raw_text, anchor, definition, newline) -> Comment` method on every installed binding.
   - `reading/python/` implements `read_python_comment` using `scan_python` tokens for *both* `#` comments and `Series.DECLARED` literal docstrings; `reading/rust/` implements `read_rust_comment` using `scan_rust` tokens for `//`, `///`, `//!`, `/* */`, `/** */`, `/*! */`, and shebangs; `reading/comment.py` holds only the shared `Comment` / `Fragment` / `Delimiter` data structures, `Fragment.cut`, and an unmarked fallback for unknown file suffixes.
2. **Eager AST on `Fragment` + canonical prose serialization (`reading/comment.py`, `reading/prose.py`, `desk/evaluate/passes.py`):**
   - Each `Fragment` eagerly parses and stores `sections: tuple[tuple[ProseRun, ...], ...]` at `comment_form` time (using the same unified `fold_sections` grammar as Candidate 1) and derives `.paragraphs` and `.text` from `sections`.
   - Adds a canonical intermediate text projection on `Comment` (rendering `Delimiter` + `Verbatim` runs verbatim and `Prose` runs in canonical unwrapped/one-run-per-line form) so wrap unification and 3-way merge (`differences.compose`) can compare and merge sides in canonical prose space before formatting back to target comment syntax.

### What else would have to change to make it possible

- Running `scan_python` on every `#` comment paragraph and eagerly running `fold_sections` inside `comment_form` executes full structural regex folding on every `Paragraph.text` access during `gather` and `bind` (even for untouched files that never enter Stage 5 wrap evaluation or Stage 7a `lost`).
- Using the canonical AST projection for 3-way merge and re-rendering reaches directly into `P22` (`composed_side`, `_from_sides`, `flows/answers.py:_one_answer`, `differences.compose`), requires plumbing Stage 1's style-sheet target wrap width into `desk` (`MasterProof` / `Fold`), and requires storing per-line raw prefix templates on every `BodyLine` (so prefixes like Sphinx `#: ` in `COLON_RUN` or custom comment margins survive re-rendering) plus an explicit rule for `Process: #180` (`owed_a_say` reader consent when machine re-wrapping produces line breaks that neither proposing role literally submitted, cf. `test_single_role_rewrap_keeps_exact_text_and_differs_from_base`).

### Rules, thresholds, special cases, and decisions left for the project owner

- Inherits Candidate 1's unified `fold_sections` grammar rules (4-space tab expansion, fence matching, doctest runs, list/`:field:`/`name:` boundaries).
- Adds a per-line prefix-template rule for re-rendering canonical `ProseRun`s back to raw comment text and requires project-owner rulings on (a) structured wrap-width configuration plumbing from Stage 1 into `desk` and (b) whether machine-reflowed text counts as already seen by a proposing role under `Process: #180` or triggers a composition turn.

### What happens with the next case nobody has seen

- **Unusual language comment grammars** (e.g., Haskell `{- ... -}` nested pragmas `{-# ... #-}` or Perl POD `=head1 ... =cut`): Absorbed cleanly because each reader owns `read_comment` end-to-end without fitting into `CommentSpan` vs `literal_reader`.
- **Custom visual formatting inside comments** (e.g., un-fenced ASCII art diagrams, aligned inline comment columns, or `#: ` attribute-doc conventions): Any eager canonical re-renderer risks reflowing un-fenced visual alignment unless guarded by additional heuristics, whereas Candidate 1 only projects `ProseRun`s for equivalence grouping and `lost` sentence extraction while keeping actual reviewer-submitted raw text intact.

### Why Candidate 1 is marked as the best possible end result

Candidate 1 makes all three failure modes of `P19` (`C1` delimiter-offset divergence, `A5` per-language reader leaks, and `I3` prose-grammar divergence between wrap evaluation and `lost`) impossible by design while removing ~260 lines of duplicated parser/folder machinery, adding zero `gather`-time overhead, and preserving exact reviewer-submitted comment text under `Process: #180` -- while still exposing structured `(Delimiter, fold_sections -> ProseRun)` primitives in `reading/` that `P22` can build on directly.

---

## Notes for the Coordinator (Cross-Problem Interactions)

1. **Interaction with `P22` (`desk/evaluate/passes.py` wrap unification scope, mixed wrap-plus-word composition, and `_WRAP_WIDTH = 88`):**
   - `P19` and `P22` overlap at `src/comment_review/desk/evaluate/passes.py:519-807` and share split findings from `W9`. Candidate 1 cleanly separates their boundaries: `P19` moves delimiter identity, per-language scanning, `fold_sections` (`ProseRun`), and `wrap_key(comment, raw_text)` into `reading/`, reducing `passes.py:_wrap_key` to a 2-line call and leaving `_rep_key`, `_WRAP_WIDTH`, `composed_side`, `flows/answers.py:_one_answer`, and mixed wrap-plus-word composition in `passes.py` / `differences.py` for `P22`. Exposing structured `ProseRun(verbatim: bool, text: str)` sections in `reading/prose.py` (rather than only an opaque hash digest) gives `P22` a ready-made prose-vs-verbatim decomposition if `P22` normalizes soft-wrapped prose runs during `compose`.
2. **Boundary with `P1` and `P13` in `src/comment_review/flows/lost.py`:**
   - `P1` touches `flows/lost.py:113-138` (`_moves`) and `P13` touches `flows/lost.py:58-65` (sidecar filtering), whereas `flows/lost.py:154-167` calls `reading.prose.fragment_paragraphs` and `freeform_paragraphs`. Candidate 1 preserves the exact signatures and return contracts of `comment_form`, `fragment_paragraphs`, and `freeform_paragraphs`, so `P19` requires no conflicting edits to `flows/lost.py`.
