"""Every shipped agent declares `tools:` matching its role's sanctioned tools.

Writer agents keep the seven tools settled by `docs/decision-log.md Process: #351`:
`Read`, `Grep`, `Glob`, `Bash`, `Write`, `Edit`, and `LSP`.
The Proofreader (`comment-review-review.md`) reads the set proof and moves
nothing, so it declares only the five read-only tools (`Write` and `Edit`
forbidden).

    uv run pytest -q tests/gates/test_agent_tools.py
"""

import json
import re
import unittest
from pathlib import Path

from conftest import ROOT

AGENTS_DIR = ROOT / "src" / "plugin" / "agents"
WRITER_TOOLS = ("Read", "Grep", "Glob", "Bash", "Write", "Edit", "LSP")
WRITER_TOOL_SET = frozenset(WRITER_TOOLS)
READ_ONLY_TOOLS = ("Read", "Grep", "Glob", "Bash", "LSP")
READ_ONLY_TOOL_SET = frozenset(READ_ONLY_TOOLS)
WRITE_TOOLS = frozenset({"Write", "Edit"})
READ_ONLY_AGENTS = frozenset({"comment-review-review.md"})

FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.S)
TOOLS_KEY_RE = re.compile(r"^tools\s*:(.*)$")
TOP_LEVEL_KEY_RE = re.compile(r"^[A-Za-z0-9_-]+\s*:")
LIST_ITEM_RE = re.compile(r"^\s*-\s+(.+?)\s*$")


def agent_files(agents_dir: Path = AGENTS_DIR) -> list[Path]:
    """Every shipped agent Markdown definition under `src/plugin/agents/`."""
    return sorted(agents_dir.glob("*.md"))


def _unquote_scalar(token: str) -> str | None:
    """Strip matching surrounding quotes from a scalar token, or None if invalid."""
    item = token.strip()
    if not item:
        return None
    if item[0] in {'"', "'"}:
        if len(item) < 2 or item[-1] != item[0]:
            return None
        inner = item[1:-1].strip()
        return inner or None
    if item[-1] in {'"', "'"} or any(ch.isspace() for ch in item):
        return None
    return item


def _parse_inline_array(raw: str, label: str) -> tuple[list[str], list[str]]:
    if not raw.endswith("]"):
        return [], [f"{label}: malformed `tools:` array {raw!r}"]
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        inner = raw[1:-1].strip()
        if not inner:
            return [], [f"{label}: `tools:` list is empty"]
        items: list[str] = []
        for part in inner.split(","):
            val = _unquote_scalar(part)
            if val is None:
                return [], [f"{label}: malformed `tools:` item {part!r}"]
            items.append(val)
        return items, []

    if not isinstance(parsed, list):
        return [], [f"{label}: `tools:` must be a list, got {type(parsed).__name__}"]
    if not parsed:
        return [], [f"{label}: `tools:` list is empty"]
    out: list[str] = []
    for elem in parsed:
        if not isinstance(elem, str) or not elem.strip():
            return [], [f"{label}: invalid `tools:` entry {elem!r}"]
        out.append(elem.strip())
    return out, []


def _parse_comma_tools(raw: str, label: str) -> tuple[list[str], list[str]]:
    if raw in {'""', "''"}:
        return [], [f"{label}: `tools:` value is empty"]
    items: list[str] = []
    for part in raw.split(","):
        val = _unquote_scalar(part)
        if val is None:
            return [], [f"{label}: malformed `tools:` item {part!r}"]
        items.append(val)
    return items, []


def parse_agent_tools(text: str, label: str = "<agent>") -> tuple[list[str], list[str]]:
    """Extract the `tools:` list from an agent file's YAML frontmatter."""
    match = FRONTMATTER_RE.match(text)
    if match is None:
        return [], [f"{label}: missing YAML frontmatter block"]

    lines = match.group(1).splitlines()
    key_indices = [i for i, line in enumerate(lines) if TOOLS_KEY_RE.match(line)]
    if not key_indices:
        return [], [f"{label}: missing `tools:` key in YAML frontmatter"]
    if len(key_indices) > 1:
        return [], [f"{label}: duplicate `tools:` key in YAML frontmatter"]

    idx = key_indices[0]
    m = TOOLS_KEY_RE.match(lines[idx])
    assert m is not None
    raw_inline = m.group(1).strip()

    if raw_inline:
        if raw_inline.startswith("["):
            return _parse_inline_array(raw_inline, label)
        return _parse_comma_tools(raw_inline, label)

    block_items: list[str] = []
    for next_line in lines[idx + 1 :]:
        if not next_line.strip():
            continue
        if TOP_LEVEL_KEY_RE.match(next_line):
            break
        item_match = LIST_ITEM_RE.match(next_line)
        if item_match is None:
            return [], [f"{label}: malformed `tools:` list line {next_line!r}"]
        val = _unquote_scalar(item_match.group(1))
        if val is None:
            return [], [f"{label}: malformed `tools:` list item {next_line!r}"]
        block_items.append(val)

    if not block_items:
        return [], [f"{label}: `tools:` key has no entries"]
    return block_items, []


def agent_tools_errors(
    text: str, label: str = "<agent>", *, read_only: bool | None = None
) -> list[str]:
    """Return error messages if `text` does not declare its role's exact tools."""
    tools, parse_errors = parse_agent_tools(text, label)
    if parse_errors:
        return parse_errors

    is_read_only = (
        Path(label).name in READ_ONLY_AGENTS if read_only is None else read_only
    )
    allowed = READ_ONLY_TOOL_SET if is_read_only else WRITER_TOOL_SET

    errors: list[str] = []
    seen: set[str] = set()
    duplicates: list[str] = []
    for tool in tools:
        if tool in seen and tool not in duplicates:
            duplicates.append(tool)
        seen.add(tool)
    if duplicates:
        errors.append(f"{label}: duplicate tool(s) in `tools:`: {duplicates}")

    if is_read_only:
        forbidden_write = sorted(seen & WRITE_TOOLS)
        if forbidden_write:
            errors.append(
                f"{label}: read-only agent may not declare write tool(s): "
                f"{forbidden_write}"
            )
        extra = sorted(seen - allowed - WRITE_TOOLS)
        if extra:
            errors.append(f"{label}: tool(s) outside allowed five: {extra}")
    else:
        extra = sorted(seen - allowed)
        if extra:
            errors.append(f"{label}: tool(s) outside allowed seven: {extra}")

    missing = sorted(allowed - seen)
    if missing:
        errors.append(f"{label}: missing required tool(s): {missing}")

    return errors


class TestEveryShippedAgentDeclaresExactTools(unittest.TestCase):
    def test_there_are_agent_files_to_check(self):
        # An empty glob would make the check below vacuous.
        files = agent_files()
        self.assertGreaterEqual(len(files), 6)
        self.assertLessEqual(READ_ONLY_AGENTS, {path.name for path in files})

    def test_every_shipped_agent_declares_exact_tools(self):
        for path in agent_files():
            rel = path.relative_to(ROOT).as_posix()
            text = path.read_text(encoding="utf-8")
            with self.subTest(agent=path.name):
                self.assertEqual(agent_tools_errors(text, rel), [])


class TestTheCheckItselfFires(unittest.TestCase):
    """Prove the gate fails RED on missing, extra, omitted, or malformed `tools:`."""

    @staticmethod
    def _agent_with_frontmatter(*extra_lines: str) -> str:
        body = "\n".join(
            [
                "---",
                "name: comment-review-example",
                "description: Example agent.",
                "model: inherit",
                *extra_lines,
                "---",
                "",
                "Body text.",
                "",
            ]
        )
        return body

    def test_missing_tools_key_is_rejected(self):
        text = self._agent_with_frontmatter()
        errors = agent_tools_errors(text, "example.md")
        self.assertTrue(errors)
        self.assertIn("missing `tools:`", errors[0])

    def test_missing_frontmatter_is_rejected(self):
        errors = agent_tools_errors("No frontmatter here.\n", "example.md")
        self.assertTrue(errors)
        self.assertIn("missing YAML frontmatter", errors[0])

    def test_adding_notebook_edit_is_rejected(self):
        text = self._agent_with_frontmatter(
            'tools: ["Read", "Grep", "Glob", "Bash", '
            '"Write", "Edit", "LSP", "NotebookEdit"]'
        )
        errors = agent_tools_errors(text, "example.md")
        self.assertTrue(errors)
        self.assertIn("NotebookEdit", " ".join(errors))

    def test_omitting_a_tool_is_rejected(self):
        text = self._agent_with_frontmatter(
            'tools: ["Read", "Grep", "Glob", "Bash", "Write", "Edit"]'
        )
        errors = agent_tools_errors(text, "example.md")
        self.assertTrue(errors)
        self.assertIn("LSP", " ".join(errors))

    def test_wildcard_tools_is_rejected(self):
        for line in ('tools: "*"', 'tools: ["*"]', "tools: *"):
            with self.subTest(line=line):
                text = self._agent_with_frontmatter(line)
                errors = agent_tools_errors(text, "example.md")
                self.assertTrue(errors)

    def test_duplicate_tool_is_rejected(self):
        text = self._agent_with_frontmatter(
            'tools: ["Read", "Read", "Grep", "Glob", "Bash", "Write", "Edit", "LSP"]'
        )
        errors = agent_tools_errors(text, "example.md")
        self.assertTrue(errors)
        self.assertIn("duplicate", " ".join(errors))

    def test_duplicate_tools_key_is_rejected(self):
        text = self._agent_with_frontmatter(
            'tools: ["Read", "Grep", "Glob", "Bash", "Write", "Edit", "LSP"]',
            'tools: ["Read", "Grep", "Glob", "Bash", "Write", "Edit", "LSP"]',
        )
        errors = agent_tools_errors(text, "example.md")
        self.assertTrue(errors)
        self.assertIn("duplicate `tools:` key", " ".join(errors))

    def test_empty_or_malformed_tools_is_rejected(self):
        for line in ("tools:", "tools: []", 'tools: ["Read"', "tools: [1, 2]"):
            with self.subTest(line=line):
                text = self._agent_with_frontmatter(line)
                errors = agent_tools_errors(text, "example.md")
                self.assertTrue(errors)

    def test_yaml_list_and_comma_forms_are_parsed_and_checked(self):
        yaml_valid = self._agent_with_frontmatter(
            "tools:",
            *[f"  - {tool}" for tool in WRITER_TOOLS],
        )
        self.assertEqual(agent_tools_errors(yaml_valid, "example.md"), [])

        yaml_extra = self._agent_with_frontmatter(
            "tools:",
            *[f"  - {tool}" for tool in (*WRITER_TOOLS, "NotebookEdit")],
        )
        self.assertIn(
            "NotebookEdit", " ".join(agent_tools_errors(yaml_extra, "example.md"))
        )

        comma_valid = self._agent_with_frontmatter("tools: " + ", ".join(WRITER_TOOLS))
        self.assertEqual(agent_tools_errors(comma_valid, "example.md"), [])

    def test_proofreader_granting_write_or_edit_is_rejected(self):
        label = "src/plugin/agents/comment-review-review.md"
        valid = self._agent_with_frontmatter(
            'tools: ["Read", "Grep", "Glob", "Bash", "LSP"]'
        )
        self.assertEqual(agent_tools_errors(valid, label), [])

        with_write = self._agent_with_frontmatter(
            'tools: ["Read", "Grep", "Glob", "Bash", "Write", "LSP"]'
        )
        write_errors = agent_tools_errors(with_write, label)
        self.assertTrue(write_errors)
        self.assertIn("Write", " ".join(write_errors))

        with_edit = self._agent_with_frontmatter(
            'tools: ["Read", "Grep", "Glob", "Bash", "Edit", "LSP"]'
        )
        edit_errors = agent_tools_errors(with_edit, label)
        self.assertTrue(edit_errors)
        self.assertIn("Edit", " ".join(edit_errors))

        with_both = self._agent_with_frontmatter(
            'tools: ["Read", "Grep", "Glob", "Bash", "Write", "Edit", "LSP"]'
        )
        both_errors = agent_tools_errors(with_both, label)
        self.assertTrue(both_errors)
        self.assertIn("Edit", " ".join(both_errors))
        self.assertIn("Write", " ".join(both_errors))

        missing_lsp = self._agent_with_frontmatter(
            'tools: ["Read", "Grep", "Glob", "Bash"]'
        )
        lsp_errors = agent_tools_errors(missing_lsp, label)
        self.assertTrue(lsp_errors)
        self.assertIn("LSP", " ".join(lsp_errors))
