# Solution Candidates for P19 (`P19-agent-2`)

## Impossible by design

Three structural choices allow P19 to happen today:
1. **`comment_form` parses and discards.** `reading/comment.py:_comment_fragment` and `reading/docstring.py:_concatenated_or_first` scan delimiters, strip markers, and extract suffixes into local variables, then flatten `Fragment` back to joined `text` + unparsed `raw_text`. Every consumer needing delimiter identity or stripped line structure (`reading/prose.py:fragment_paragraphs` and `desk/evaluate/passes.py:_wrap_key`) is forced to re-parse `Fragment.raw_text` from scratch.
2. **`ReaderBinding` binds whole-file reading but not snippet reading.** Because `reading/readers.py:ReaderBinding` exposes only `read` and `validate`, paragraph-snippet comment/literal scanning bypassed the registry and was hardcoded as `reader == "rust-lexical"`, `r"(?i)[rub]*(\"\"\"|'''|\"|')"`, and `;` checks in `reading/comment.py` and `desk/evaluate/passes.py`.
3. **Two consumers fold stripped lines into incompatible return types.** `reading/prose.py` folds lines into `list[str]` (losing verbatim vs soft-wrapped distinction), so `desk/evaluate/passes.py` wrote a second line folder (`_section_runs`) to preserve verbatim code-fence, doctest, and table whitespace.

P19 becomes **impossible by design** when:
- Every reader-backed language provides its paragraph-snippet lexical scanner through `ReaderBinding` in `reading/readers.py` (implemented inside `reading/<lang>/` from its `LanguageDefinition`).
- `Comment` and `Fragment` parse once at construction and retain immutable `delimiter` identity and typed `ProseRun` blocks derived from the already-stripped body lines -- no downstream module ever strips delimiters from `Fragment.raw_text` again.
- One two-phase CommonMark-style block transducer in `reading/prose.py` folds stripped lines into typed `ProseRun` blocks (`verbatim` vs folded prose/heading/item), from which `Comment.wrap_key()` and `lost` (`fragment_paragraphs` / `freeform_paragraphs`) are pure projections.

### Dropped approaches
- **Patching `starts[0] += len(indent + op)` in `passes.py:672` or moving `_wrap_key` into `reading/comment.py` as a post-hoc re-parser of `Fragment.raw_text`:** Leaves two to three delimiter-stripping implementations (`_comment_fragment`, `_fragment_opener_and_body`, and `prose.py:_OPENED_LINE0` / `_LINE_COMMENT`) and two prose folders able to drift again. Dropped.
- **Third-party CommonMark / docstring AST parser dependency:** Violates the repository's shipped stdlib-only constraint (`pyproject.toml:61-65`, `.claude/rules/shipped.md`), and still requires language-specific comment/literal delimiter stripping before parsing prose blocks. Dropped.

---

## Candidate 1 (Best Possible End Result): Unified `ReaderBinding` Paragraph Scanner + Read-Once Parsed `Fragment` + Single Two-Phase Block Transducer in `reading/prose.py`

### How it works and how it changes the machinery

1. **Move `CommentSpan` to `reading/source.py` and bind per-language paragraph lexing on `ReaderBinding` (`reading/readers.py`, `reading/rust/`, `reading/python/`):**
   - Place `CommentSpan` in `reading/source.py` (re-exported in `reading/comment.py` for compatibility), enriched with reader-supplied delimiter traits derived from `LanguageDefinition`:
     - `start: int`, `end: int`, `opener: str`, `closer: str`
     - `delimiter_kind: Literal["line", "delimited", "literal"] = "line"` (or inferred/explicit)
     - `margin: str = ""` (`"*"` for `block_comment = ["/*", "*/"]` in `rust.toml`; `""` for literal docstrings)
     - `suffix_separator: str = ""` (`";"` from `python.toml` `layout.statement_separator` for first-statement literals)
     - `literal_indent_suffix: bool = False` (`True` for first-statement literals)
   - Add an optional hook on `ReaderBinding` (`reading/readers.py:36-57`):
     ```python
     scan_paragraph: Callable[[LanguageDefinition], ParagraphScanner] | None = None
     ```
     Defaulting to `None` preserves existing `ReaderBinding(reader=..., capabilities=..., read=..., validate=...)` call sites in `tests/test_language_definitions.py:173-184`; `__post_init__` validates `callable(self.scan_paragraph)` when not `None`.
   - **Rust (`reading/rust/scanner.py`):** Bind `scan_paragraph` on `"rust-lexical"` to `comment_scanner(definition)`, returning `tuple[CommentSpan, ...] | None` with `delimiter_kind="delimited"`, `margin="*"` on delimited spans and `delimiter_kind="line"` on `//`, `///`, `//!` spans. `reading/rust/scanner.py` imports `CommentSpan` from `reading/source.py` rather than `reading/comment.py`.
   - **Python (`reading/python/docstring.py`, with `reading/docstring.py` kept as a thin re-export shim for `Docstring`):** Bind `scan_paragraph` on `"python-lexical"` to a factory reading `python.toml`'s `[rules.comments]`, `[rules.documentation]`, `[rules.literals]`, and `[rules.layout]`:
     - On `Series.DECLARED`: runs `scan_python` once.
       - For parenthesized or multi-literal docstring expressions (`len(strings) >= 2 or source.startswith("(")`): decodes escapes, builds character payload `spans` for `Docstring.without_raw`, records `delimiter = ("literal", parenthesized, tuple(dict.fromkeys(openers)))`, preserves the uncollapsed `decoded` multi-line body (rather than only flattened single-line `prose`) to fold `Fragment.runs` via `reading.prose.fold_prose_lines`, and returns `Docstring`.
       - For a single unparenthesized literal docstring: extracts `(opener, closer)` using `definition.rules["literals"]` (`prefixes`, `triple_quotes`, `short_quotes`, `case_insensitive_prefixes`) -- eliminating hardcoded `r"(?i)[rub]*(\"\"\"|'''|\"|')"` -- and returns `(CommentSpan(start, end, opener, closer, delimiter_kind="literal", suffix_separator=separator, literal_indent_suffix=True),)` (or `None` if invalid tokens leak outside).
     - On all other series (or non-literal `Series.DECLARED`): scans `#` line comments from `definition.rules["comments"]["marker"]` (preserving line-0 `#!` shebangs on `Series.COVERS` as leading plain matter).
   - **`reading/comment.py` becomes 100% language-agnostic:**
     - `_grammar_for(suffix)` resolves `reader_for(Path(f"m{suffix}"))` from `reading/readers.py` and builds `_Grammar` from the bound `scan_paragraph` (falling back to `line_comment_marker` only if a binding defines `scan_paragraph=None`).
     - Removes `"rust-lexical"`, `from comment_review.reading.rust.scanner import comment_scanner`, `from comment_review.reading.docstring import ...`, hardcoded `[rub]*` regexes, hardcoded `;` stripping, and hardcoded `op.startswith("/*")` from `reading/comment.py`.
     - Unifies `Comment._reread_matches` (`reading/comment.py:387-441`) onto a single span/delimiter verification path across all reader-backed languages.
   - **Area gate (`tests/test_areas.py`):** Extend `crossings` / area rules so modules outside `reading/readers.py` and `reading/<lang>/` (including `desk/`, `binder/`, `docket/`, `results/`, `flows/`, `commands/`, and `reading/comment.py` / `reading/prose.py`) are barred from importing `comment_review.reading.python.*` or `comment_review.reading.rust.*` (with zero `KNOWN` additions).

2. **Establish one two-phase structural prose-block transducer in `reading/prose.py`:**
   - `reading/prose.py` drops its import of `Fragment` (sitting purely beneath `reading/comment.py`, importing only `constants` and stdlib) and defines:
     - `ProseLine(indent: int, raw: str, is_heading: bool = False)` -- `indent` is tab-expanded column offset (`len(ws.expandtabs(4))`, relative to the comment/docstring margin; may be negative if a continuation line dedents left of `base_indent`), while `raw` keeps the line's post-margin whitespace and characters (with trailing `\r\n` stripped) so verbatim lines retain exact tabs/spaces.
     - `ProseRun(verbatim: bool, text: str)` (frozen dataclass).
     - `fold_prose_lines(lines: Sequence[ProseLine], *, allow_first_hanging: bool = False) -> tuple[ProseRun, ...]`:
       - **Fenced code blocks (`_FENCE = re.compile(r"^(`{3,}|~{3,})(.*)$")`):**
         - When `in_fence is None`: opens a fence `opener = fence_seq` only when the line is not a single-line inline code span (`"`" not in rest` for backtick fences; `fence_seq not in rest` for tilde fences). Single-line inline spans like `` ```example``` `` at the start of a wrapped line remain ordinary prose and neither open a fence nor split the paragraph.
         - While `in_fence is not None`: **every** line (including blank lines inside the fence and shorter nested fences like `` ```python `` inside `` ````markdown ``) is emitted as `ProseRun(verbatim=True, text=line.raw)`, preserving exact relative indentation (tabs vs spaces, including negative dedents) and internal spacing, until a line matching `fence_seq[0] == opener[0] and len(fence_seq) >= len(opener) and not rest.strip()` closes `in_fence = None`. (Evaluating over the whole fragment stream before section splitting prevents blank lines inside a fenced code block from tearing fence state in half.)
       - **Doctest runs:** `stripped.startswith(">>>")` sets `in_doctest = True` until a blank line; any line with `in_doctest` or `stripped.startswith((">>>", "..."))` emits `ProseRun(verbatim=True, text=line.raw)`.
       - **Pipe-table rows (`stripped.startswith("|")`):** emit `ProseRun(verbatim=True, text=line.raw)` and reset open paragraph state (`prev_header = True`).
       - **Markdown `#` headings (`line.is_heading` or `_MD_HEADING.match(stripped)`):** emit standalone `ProseRun(verbatim=False, text=stripped)` and reset paragraph state (`prev_header = True`).
       - **Bullet/numbered list items and field entries (`name:`, `*args:`, `**name**:`, `*name*:`, `:field:`):**
         Matched by one unified pattern requiring whitespace or end-of-line after `:` (so Rust paths like `std::io::Error` and URLs like `https://...` on wrapped lines never match as `name:` entries, and closing `**` before `:` in `**name**:` is matched):
         - Bullet / ordered items: `[-*+][ \t]+` or `\d+[.)][ \t]+`
         - Field / label entries: `(?:\*{1,2}[A-Za-z_][\w.]*(?:\s*\([^)]*\))?\*{1,2}(?:\s*\([^)]*\))?|\*{0,2}[A-Za-z_][\w.]*(?:\s*\([^)]*\))?|:[\w][\w .-]*):(?:[ \t]+|$)`
         Starts a new `ProseRun(verbatim=False, ...)`, setting `para_indent = line.indent`, `in_item = not stripped.endswith(":")`, and `prev_header = stripped.endswith(":")`.
       - **Lines ending in `:` (`stripped.endswith(":")`):** Even when ending a multi-line introductory sentence (`Please verify the\nfollowing items:`), setting `prev_header = True` after appending forces whatever follows the colon onto a new run (keeping `Returns:\n    The value.` distinct from `Returns: The value.`).
       - **Blank lines outside fences:** Reset `para_indent = None`, `in_item = False`, `prev_header = False`, `hanging = False`, `in_doctest = False`.
       - **Soft-wrap continuation & first-line hanging indent:**
         - On index `0` when `allow_first_hanging and not is_item and not prev_header`, `hanging = True`; if line `1` has `line.indent > para_indent`, it folds into run `0` and adopts `para_indent = line.indent`, `hanging = False`.
         - Otherwise, while `in_item` is `True`, non-structural lines with `line.indent >= para_indent` fold into the current item run; while `in_item` is `False`, non-structural lines with `line.indent == para_indent` fold into the current prose run, and `line.indent != para_indent` starts a new run.
       - Non-verbatim runs normalize internal whitespace via `normalize_prose(" ".join(parts))`.

3. **Store `delimiter` and `runs` on `Fragment`, expose `Comment.wrap_key()`, and delete duplicated parsers (`reading/comment.py`, `reading/prose.py`, `desk/evaluate/passes.py`):**
   - `Fragment` (`reading/comment.py:47-59`) keeps `raw_text`, `text`, `paragraphs`, `rest`, `ending`, `anchor_width`, `positions`, `suffix`, `newline` untouched (preserving `Fragment.cut`, `without_once`, and `without_raw` byte-for-byte) and adds:
     - `delimiter: tuple[object, ...] = ()` -- `("line", opener)`, `("delimited", opener, closer)`, `("literal", parenthesized, unique_openers)`, or `("plain", "")`.
     - `runs: tuple[ProseRun, ...] = ()` -- computed once in `_comment_fragment` (and `Docstring`) from the stripped `body` lines:
       - On `*`-margin delimited continuations, strip at most **one** space/tab after `*` (`^[ \t]*\*(?:[ \t]|$)` rather than greedy `[ \t]+`), preserving relative indentation inside fenced code blocks, doctests, and lists within `/* ... */` and `/** ... */` comments.
       - On line comments (`#`, `//`, `///`, `//!`), strip `marker` plus at most one optional separator space/tab (`[ \t]?`), preserving relative indentation of the rest of the line.
       - On delimited/literal comments without `*` margins, compute each continuation line's indent relative to `base_indent = _indent_width(indent)`, aligning single-line `"""Summary."""`, inline-opened `"""Summary\n    continued."""`, and multi-line `"""\n    Summary continued.\n    """`.
   - `Comment.wrap_key(self) -> tuple[object, ...]` (on `Comment` in `reading/comment.py`):
     - If `self.text == ""`: returns `("", "")` when `self.raw_text == ""` else `("", self.raw_text)` (preserving `""` vs `"# \n"` distinction).
     - Otherwise computes `first_indent` (leading `" \t"` on line 0 of `self.raw_text`), `trailing_newline = self.raw_text.endswith(("\n", "\r"))`, `comment_suffix = getattr(self, "suffix", "")`, and returns:
       ```python
       (
           first_indent,
           trailing_newline,
           tuple((part.delimiter, (comment_suffix, part.suffix), part.runs) for part in self.fragments),
       )
       ```
   - `reading/prose.py`:
     - `fragment_paragraphs(fragment)` simply returns `[normalize_prose(run.text) for run in fragment.runs if run.text.strip()]` when `fragment.runs` is populated (falling back to `[fragment.text]` only for empty-`runs` synthetic test `Fragment(...)` literals such as `tests/reading/test_prose.py:54-63`), deleting `_OPENED_LINE0`, `_fragment_line_indent`, and raw-offset line-indent reconstruction.
     - `freeform_paragraphs(rel, text)` feeds its extracted prose/blockquote/comment `ProseLine`s into `fold_prose_lines(...)` and returns `[normalize_prose(run.text) for run in runs if run.text.strip()]` (retaining `#`-stripped `_heading_entry` on Markdown freeform prose files so `freeform_paragraphs("notes.md", "# Heading\n...")` continues returning `["Heading", ...]`).
   - `desk/evaluate/passes.py`:
     - Deletes lines `520-783` (~265 lines: `_LITERAL_OPEN`, `_DOC_STAR`, `_SECTION_SPLIT`, `_STRUCTURAL_START`, `_NAME_ENTRY`, `_FENCE`, `_starts_new_run`, `_next_fence`, `_section_runs`, `_scanned_delimiter`, `_literal_delimiter`, `_delimited_body`, `_line_comment_body`, `_fragment_opener_and_body`, `_docstring_fragment_opener`) and removes imports of `CommentSpan`, `Fragment`, `LanguageDefinition`, `Docstring`, `first_literal`, `INSTALLED_REGISTRY`, `documents_in_literals`, `line_comment_marker`, `comment_scanner`, `Series`, and `cue_of`.
     - `_wrap_key(address, anchor, text)` becomes `return comment_at(address, text, anchor=anchor).wrap_key()`.

### Rules, thresholds, special cases, and owner decisions

- **Rules / thresholds / special cases added (net reduction -- consolidates two diverging rule sets into one):**
  1. Single-space marker-separator rule across both line comments (`#`, `//`, `///`, `//!`) and `*`-margin block comments (`^[ \t]*\*(?:[ \t]|$)`): strips at most one separator space/tab after the comment marker so subsequent columns measure real content indentation.
  2. Tab-expansion width `4` (`expandtabs(4)`, already in `reading/prose.py:169`) is used uniformly for structural continuation indent comparisons, while `ProseRun(verbatim=True, ...)` retains raw leading whitespace characters after the margin so tab- vs space-indented code fences remain distinct in wrap evaluation.
  3. Fallback branch in `fragment_paragraphs` (`if not fragment.runs and fragment.text:`) kept solely for synthetic `Fragment(...)` unit-test literals constructed directly without `comment_form`.
- **Decisions left for the project owner:**
  1. **Concatenated docstring wrap equivalence:** Whether wrapping a parenthesized single-quoted docstring across 2 vs 3 adjacent string literals of the same quote kind (e.g. `("foo "\n "bar")` vs `("foo "\n "baz")` / `("foo "\n "bar ")`) should share `delimiter = ("literal", True, ('"',))` (using unique opener sequence `tuple(dict.fromkeys(openers))`, so re-wrapping across more/fewer adjacent literals of the same quote unifies while mixed or changed quotes stay distinct) or record literal count `tuple(openers)` (keeping 2-literal vs 3-literal concatenations distinct). Candidate 1 defaults to `tuple(dict.fromkeys(openers))`.
  2. **Tab stop width (`4` vs language `tab_width`):** `reading/prose.py:169` currently expands tabs to `4` columns (`expandtabs(4)`), whereas `python.toml:47` declares `tab_width = 8` for Python code indentation. Whether prose-indent tab expansion stays `4` across all prose/comments or reads an optional tab width is an owner policy choice (4 works consistently across freeform and reader-backed comments).
  3. **`reading/docstring.py` module path:** Whether to keep a thin re-export module at `src/comment_review/reading/docstring.py` pointing to `reading/python/docstring.py` (preserving `from comment_review.reading.docstring import Docstring` in `tests/test_paragraph_text.py:13`) or update that test import directly (both belong to the `backend` lane).

### What happens with the next case nobody has seen

- **A third reader-backed language (e.g., Go, TypeScript, C, SQL, or a Lisp/Elixir-like language with non-Python literal docstrings):** Absorbed without touching `reading/comment.py`, `reading/prose.py`, or `desk/evaluate/passes.py`. Adding the language requires only `reading/<lang>/`, `references/languages/<lang>.toml`, and one `ReaderBinding` entry in `INSTALLED_BINDINGS` (`reading/readers.py`), enforced by `tests/test_areas.py`.
- **Fenced code block containing blank lines (`x = 1\n\ny = 2`) or indented code inside a Rust `/** ... */` block comment:** Absorbed automatically -- running `fold_prose_lines` across the whole fragment keeps `in_fence` intact across blank lines, and non-greedy `\*(?:[ \t]|$)` preserves code-fence indentation inside `/* ... */` comments.
- **Inline triple-backtick code span (` ```example``` `) or Rust path (`std::io::Error`) or URL (`https://...`) landing at the start of a soft-wrapped line:** Absorbed automatically -- inline fenced spans do not open multi-line fences, and `:` followed by non-whitespace (`::`, `//`) does not trigger a `name:` field break.
- **Multi-paragraph / `Args:` parenthesized Python docstring:** Absorbed automatically in both wrap evaluation and `lost` because `Docstring` builds `Fragment.runs` from uncollapsed `decoded` lines rather than single-line flattened `prose`.
- **Unseen prose markup conventions (e.g., AsciiDoc `.Title` block titles or reST `.. directive::` blocks without blank lines):** Would require adding a block-start production in one place (`reading/prose.py:fold_prose_lines`), after which both wrap evaluation and `lost` inherit it automatically.

---

## Candidate 2: Minimal `ReaderBinding.comment_scanner` Hook + Parsed `Fragment` (`delimiter` + `ProseRun`s) + Shared `reading/prose.py` Grammar

### How it works and how it changes the machinery

- Identical to Candidate 1 in `Fragment` (`delimiter` + `runs: tuple[ProseRun, ...]`), `Comment.wrap_key()`, `reading/prose.py:fold_prose_lines`, and deleting all 265 lines of duplicated delimiter/prose folding in `desk/evaluate/passes.py`.
- Narrower at the `reading/readers.py` boundary:
  - Adds only `comment_scanner: Callable[[LanguageDefinition], Callable[[str], tuple[CommentSpan, ...] | None]] | None = None` to `ReaderBinding` (`"rust-lexical"` binds `reading.rust.scanner.comment_scanner`; `"python-lexical"` leaves `comment_scanner=None`).
  - `reading/comment.py:_grammar_for` resolves `binding.comment_scanner(definition)` through `reader_for` (removing `"rust-lexical"` and `reading.rust.scanner` imports from `reading/comment.py` and `desk/`).
  - Keeps `reading/docstring.py` at top-level `reading/` and keeps the `if grammar.in_literals and series is Series.DECLARED:` branch in `reading/comment.py`, delegating single-literal `(opener, closer, close_at)` and `statement_separator` extraction to `reading/docstring.py` (driven by `definition.rules["literals"]` and `definition.rules["layout"]`) rather than moving Python docstring lexing behind `ReaderBinding`.

### Rules, thresholds, special cases, and owner decisions

- Same prose-folding rules and owner decisions (1 and 2) as Candidate 1.
- Retains one architectural special case in `reading/comment.py`: `documents_in_literals(path)` (`documentation.position == "first-statement"`) continues to route implicitly to `reading/docstring.py` (which internally calls `reading.python.scanner.scan_python`) rather than dispatching through `ReaderBinding`.

### What happens with the next case nobody has seen

- **A third language with line/block comments (Go, C, TypeScript, Java, SQL):** Absorbed cleanly by adding `reading/<lang>/`, `<lang>.toml`, and `ReaderBinding(..., comment_scanner=...)` in `reading/readers.py`.
- **A future non-Python language declaring `documentation.position = "first-statement"` (e.g., Clojure, Elixir, Julia):** Needs another rule/refactoring in `reading/comment.py` and `reading/readers.py`, because `reading/docstring.py` is backed by `scan_python`. That limitation is why **Candidate 1** is marked as the best possible end result.

---

## Notes for the Coordinator (Interactions & Adjacent Observations)

1. **Interaction with `P22` (shared finding `W9`):** `P19` and `P22` meet at `desk/evaluate/passes.py:_wrap_key` / `_unify_wraps`. Candidate 1 and Candidate 2 both keep `_unify_wraps` and `_rep_key`'s signature intact while storing structured `delimiter` and `runs: tuple[ProseRun, ...]` directly on `Fragment` (with `Comment.wrap_key()` as a thin tuple projection). That gives `P22` direct access to parsed fragment delimiters and per-run `ProseRun` units (rather than only an opaque hash string) if `P22` unifies wraps across `composed_side`, `flows/answers.py:_one_answer`, or run-level 3-way composition, without touching `P19`'s `reading/` parser. (`_WRAP_WIDTH = 88` and composition call-site placement were intentionally left untouched here as `P22`'s scope.)
2. **Interaction with `P1` and `P13` in `flows/lost.py`:** `flows/lost.py` calls `comment_form(...).text` on move snippets (`line 128`, adjacent to `P1`), discovers drafted files in overlays (`lines 58-65`, `P13`), and extracts sentences via `fragment_paragraphs` and `freeform_paragraphs` (`lines 151, 163, 166`, `P19`). Preserving `comment_form(...).text`, `fragment_paragraphs(fragment)`, and `freeform_paragraphs(rel, text)` keeps `P19` orthogonal to both `P1` and `P13`.
3. **Four latent defects in the existing split parsers automatically eliminated by Candidate 1's unified design:**
   - Splitting on `_SECTION_SPLIT` (`\n\s*\n`) before `_section_runs` (`passes.py:758, 779`) broke fence tracking whenever a fenced code block contained an internal blank line.
   - Greedy `^\s*\*(?:[ \t]+|$)` (`comment.py:739`, `passes.py:521`) stripped all indentation spaces after `*`, erasing code-fence and list indentation inside `/* ... */` and `/** ... */` block comments.
   - `reading/prose.py:73` omitted closing `\*{0,2}` before `:` (`\*{0,2}[A-Za-z_][A-Za-z0-9_.]*...:\s+`), failing to match Markdown bold `**name**: description` entries, while `passes.py:524` omitted trailing whitespace/EOL after `:`, matching `std::...` and `https://...` at the start of wrapped lines as `name:` entries.
   - `reading/docstring.py:141-158` collapsed `decoded` newlines into single-line `paragraphs = (prose,)` on parenthesized/concatenated `Docstring`s, losing paragraph breaks and `Args:` boundaries in both `_wrap_key` and `lost`.
