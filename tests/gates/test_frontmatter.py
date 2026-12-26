"""Every shipped frontmatter parses as YAML, so no metadata is silently dropped.

!! Measured 2026-08-17, by `claude plugin validate`: `SKILL.md` and
`comment-review-block-context.md` both failed to parse, and had failed since at
least v0.2.0. The runtime does not report it -- a skill loads with EMPTY
metadata and an agent loads with its name taken from the filename and every
other field dropped. The visible symptom was that block-context's description
read "Agent from comment-review plugin" in the agent registry while the other
five read their own, so the one text that tells a model when to reach for that
reviewer was missing from every session.

The cause is a `: ` INSIDE an unquoted value. YAML ends a plain scalar at
colon-space, so `description: three kinds of claim: state and ...` is not a
string -- it is a parse error. Confirmed against the real validator with eight
one-construct probes: `?`, `"`, `--` and `()` mid-value all parse; colon-space
does not, in any position.
"""

import re
import unittest

from conftest import ROOT

ROOT = ROOT
SHIPPED = ROOT / "src" / "plugin"
OPENING_FENCE = re.compile(r"\A---(?:\r?\n|\Z)")
BLOCK_SCALAR_HEADER = re.compile(r"[|>](?:[+-]?[1-9]?|[1-9]?[+-]?)")
MAPPING_LINE = re.compile(r"^([^:\s][^:]*?):(?: (.*)|)$")
RESERVED_LEADING = frozenset("@`%!&*{}[],?:")


INLINE_COMMENT = re.compile(r"[ \t]#")


def _strip_inline_comment(value: str) -> str:
    """Drop a YAML inline comment (` #...` or `\\t#...`) from a plain scalar."""
    match = INLINE_COMMENT.search(value)
    return value[: match.start()].rstrip() if match is not None else value


def _trailing_after(text: str, pos: int) -> str:
    """Return trailing non-comment text after a closing delimiter, or ''."""
    tail = text[pos:]
    if not tail:
        return ""
    if not tail[0].isspace():
        return tail.strip()
    stripped = tail.lstrip()
    if not stripped or stripped.startswith("#"):
        return ""
    return stripped


def _scan_quoted(text: str, start: int) -> tuple[int | None, str | None]:
    """Return `(end_index_exclusive, error)` for a quoted YAML scalar."""
    quote = text[start]
    i = start + 1
    while i < len(text):
        ch = text[i]
        if quote == '"' and ch == "\\":
            i += 2
            continue
        if quote == "'" and ch == "'":
            if i + 1 < len(text) and text[i + 1] == "'":
                i += 2
                continue
            return i + 1, None
        if quote == '"' and ch == '"':
            return i + 1, None
        i += 1
    label = "double" if quote == '"' else "single"
    return None, f"unclosed {label} quote"


def _scan_flow(text: str, start: int, depth: int) -> tuple[int, int, str | None]:
    """Advance through a YAML flow array segment; return `(pos, depth, err)`."""
    i = start
    while i < len(text):
        ch = text[i]
        if ch in {'"', "'"}:
            end, err = _scan_quoted(text, i)
            if err is not None:
                return len(text), depth, "unclosed quote in flow array"
            assert end is not None
            i = end
            continue
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth < 0:
                return i + 1, depth, "unbalanced closing `]` in flow array"
            if depth == 0:
                return i + 1, depth, None
        elif ch == "#":
            if i == start or text[i - 1].isspace():
                return len(text), depth, None
        i += 1
    return i, depth, None


def _validate_scalar(
    lineno: int, key: str, value: str
) -> tuple[list[str], int, str | None]:
    """Validate a YAML scalar or flow array; return `(errors, flow_depth, kind)`."""
    if not value:
        return [], 0, "empty"
    if BLOCK_SCALAR_HEADER.fullmatch(value):
        return [], 0, "block_scalar"
    if value[0] in {'"', "'"}:
        end, err = _scan_quoted(value, 0)
        if err is not None:
            return [f"line {lineno}: `{key}` has an {err}"], 0, "quoted"
        assert end is not None
        tail = _trailing_after(value, end)
        if tail:
            return (
                [
                    f"line {lineno}: `{key}` has trailing content after closing "
                    f"quote: {tail!r}"
                ],
                0,
                "quoted",
            )
        return [], 0, "quoted"
    if value[0] == "[":
        end, depth, err = _scan_flow(value, 0, 0)
        if err is not None:
            return [f"line {lineno}: `{key}` {err}"], depth, "flow"
        if depth == 0:
            tail = _trailing_after(value, end)
            if tail:
                return (
                    [
                        f"line {lineno}: `{key}` has trailing content after "
                        f"`]`: {tail!r}"
                    ],
                    0,
                    "flow",
                )
        return [], depth, "flow"
    if value[0] in RESERVED_LEADING or value == "-" or value.startswith("- "):
        return (
            [
                f"line {lineno}: `{key}` starts with reserved YAML indicator "
                f"{value[0]!r}"
            ],
            0,
            "plain",
        )
    if value[0] in {"|", ">"}:
        return (
            [f"line {lineno}: `{key}` has malformed block scalar indicator {value!r}"],
            0,
            "plain",
        )
    plain = _strip_inline_comment(value)
    if ": " in plain:
        return (
            [
                f"line {lineno}: `{key}` holds unquoted `: `, which ends a "
                "plain YAML scalar"
            ],
            0,
            "plain",
        )
    if plain.endswith(":"):
        return [f"line {lineno}: `{key}` ends with an unquoted `:`"], 0, "plain"
    return [], 0, "plain"


def frontmatter_errors(text: str) -> list[str]:
    """Validate a Markdown document's leading YAML frontmatter block using stdlib."""
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return ["missing opening frontmatter fence `---`"]
    close_idx = next((idx for idx in range(1, len(lines)) if lines[idx] == "---"), None)
    if close_idx is None:
        return ["unclosed frontmatter fence `---`"]

    errors: list[str] = []
    seen_keys: set[str] = set()
    in_block_scalar: int | None = None
    block_list_parent_indent: int | None = None
    block_list_item_indent: int | None = None
    in_flow_depth = 0
    flow_key = ""

    for lineno, line in enumerate(lines[1:close_idx], start=2):
        leading = line[: len(line) - len(line.lstrip(" \t"))]
        if "\t" in leading:
            errors.append(f"line {lineno}: tab indentation is invalid in YAML")
            continue
        indent = len(leading)
        stripped = line[indent:]

        if in_block_scalar is not None:
            if not stripped or indent > in_block_scalar:
                continue
            in_block_scalar = None

        if not stripped or stripped.startswith("#"):
            continue

        if in_flow_depth > 0:
            end, in_flow_depth, err = _scan_flow(stripped, 0, in_flow_depth)
            if err is not None:
                errors.append(f"line {lineno}: `{flow_key}` {err}")
                in_flow_depth = 0
            elif in_flow_depth == 0:
                tail = _trailing_after(stripped, end)
                if tail:
                    errors.append(
                        f"line {lineno}: `{flow_key}` has trailing content after "
                        f"`]`: {tail!r}"
                    )
            continue

        if stripped == "-" or stripped.startswith("- "):
            if block_list_parent_indent is None:
                errors.append(
                    f"line {lineno}: unexpected block list item without a parent key"
                )
                continue
            if indent < block_list_parent_indent:
                errors.append(
                    f"line {lineno}: block list item is indented less than its parent"
                )
                continue
            if block_list_item_indent is None:
                block_list_item_indent = indent
            elif indent != block_list_item_indent:
                errors.append(
                    f"line {lineno}: inconsistent block list indentation "
                    f"({indent} spaces; expected {block_list_item_indent})"
                )
                continue
            item_val = stripped[2:].strip() if stripped.startswith("- ") else ""
            item_errors, depth, kind = _validate_scalar(lineno, "-", item_val)
            errors.extend(item_errors)
            if kind == "flow" and depth > 0:
                in_flow_depth = depth
                flow_key = "-"
            continue

        if indent > 0:
            errors.append(f"line {lineno}: unexpected indentation")
            continue

        block_list_parent_indent = None
        block_list_item_indent = None
        if re.match(r"^[^:\s][^:]*?:\t", line):
            errors.append(f"line {lineno}: tab after `:` is invalid in YAML")
            continue
        match = MAPPING_LINE.match(line)
        if match is None:
            errors.append(f"line {lineno}: expected `key: value` mapping entry")
            continue
        key = match.group(1)
        if key[0] in RESERVED_LEADING:
            errors.append(
                f"line {lineno}: key `{key}` starts with reserved YAML indicator"
            )
        if key in seen_keys:
            errors.append(f"line {lineno}: duplicate key `{key}`")
            continue
        seen_keys.add(key)

        raw_value = (match.group(2) or "").strip()
        if raw_value.startswith("#"):
            raw_value = ""
        val_errors, depth, kind = _validate_scalar(lineno, key, raw_value)
        errors.extend(val_errors)
        if kind == "block_scalar":
            in_block_scalar = indent
        elif kind == "empty":
            block_list_parent_indent = indent
            block_list_item_indent = None
        elif kind == "flow" and depth > 0:
            in_flow_depth = depth
            flow_key = key

    if in_flow_depth > 0:
        errors.append(f"`{flow_key}` has an unbalanced flow array `[...]`")
    return errors


def frontmatter_files():
    """Every shipped Markdown file that opens with a frontmatter fence."""
    return sorted(
        p for p in SHIPPED.rglob("*.md") if OPENING_FENCE.match(p.read_text("utf-8"))
    )


class TestShippedFrontmatterParses(unittest.TestCase):
    def test_there_are_files_to_check(self):
        # A glob that matched nothing would make every test below vacuous.
        self.assertGreaterEqual(len(frontmatter_files()), 7)

    def test_every_shipped_frontmatter_is_valid_yaml(self):
        for path in frontmatter_files():
            errors = frontmatter_errors(path.read_text("utf-8"))
            with self.subTest(file=path.name):
                self.assertEqual(
                    errors,
                    [],
                    f"{path.relative_to(ROOT).as_posix()}: invalid frontmatter: "
                    f"{errors}",
                )


class TestTheCheckItselfFires(unittest.TestCase):
    def test_unclosed_fence_fails(self):
        self.assertTrue(
            any("unclosed" in e for e in frontmatter_errors("---\nname: demo\n"))
        )

    def test_unclosed_double_quote_fails(self):
        self.assertTrue(
            any(
                "unclosed double quote" in e
                for e in frontmatter_errors('---\nname: "demo\n---\n')
            )
        )

    def test_unclosed_single_quote_fails(self):
        self.assertTrue(
            any(
                "unclosed single quote" in e
                for e in frontmatter_errors("---\nname: 'demo\n---\n")
            )
        )

    def test_unquoted_colon_space_fails(self):
        self.assertTrue(
            any(
                "unquoted `: `" in e
                for e in frontmatter_errors("---\ndescription: a: b\n---\n")
            )
        )

    def test_tab_indentation_fails(self):
        self.assertTrue(
            any(
                "tab indentation" in e
                for e in frontmatter_errors("---\nname: demo\n\tmodel: inherit\n---\n")
            )
        )

    def test_duplicate_key_fails(self):
        self.assertTrue(
            any(
                "duplicate key" in e
                for e in frontmatter_errors("---\nname: one\nname: two\n---\n")
            )
        )

    def test_unbalanced_flow_array_fails(self):
        self.assertTrue(
            any(
                "unbalanced flow array" in e
                for e in frontmatter_errors('---\ntools: ["Read", "Grep"\n---\n')
            )
        )

    def test_reserved_leading_indicator_fails(self):
        for bad in ("@foo", "`foo", "%foo", "!tag", "*alias", "{a: 1}"):
            with self.subTest(value=bad):
                self.assertTrue(
                    any(
                        "reserved YAML indicator" in e
                        for e in frontmatter_errors(f"---\nname: {bad}\n---\n")
                    )
                )

    def test_inconsistent_block_list_indentation_fails(self):
        doc = "---\ntags:\n  - one\n - two\n---\n"
        self.assertTrue(
            any(
                "inconsistent block list indentation" in e
                for e in frontmatter_errors(doc)
            )
        )

    def test_hash_without_preceding_whitespace_fails_as_trailing_content(self):
        for doc in (
            '---\nname: "hello"#bad\n---\n',
            '---\ntools: ["Read", "Grep"]#bad\n---\n',
        ):
            with self.subTest(doc=doc):
                self.assertTrue(
                    any("trailing content" in e for e in frontmatter_errors(doc))
                )

    def test_valid_inline_comments_pass(self):
        doc = (
            "---\n"
            "empty: # a: b\n"
            'quoted: "hello" # ok\n'
            'tabbed: "hello"\t# ok\n'
            "plain: foo\t# a: b\n"
            'tools: ["Read"] # ok\n'
            "---\n"
        )
        self.assertEqual(frontmatter_errors(doc), [])

    def test_valid_block_list_block_scalar_and_flow_array_pass(self):
        doc = (
            "---\n"
            "name: demo\n"
            'description: "quoted: ok"\n'
            "note: |\n"
            "  first line: ok\n"
            "  second line\n"
            "tags:\n"
            "  - one\n"
            "  - 'two''s'\n"
            "tools: [\n"
            '  "Read",\n'
            '  "Grep",\n'
            "]\n"
            "---\n"
            "# Body\n"
        )
        self.assertEqual(frontmatter_errors(doc), [])
