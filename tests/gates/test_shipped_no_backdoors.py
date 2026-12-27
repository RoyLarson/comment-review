"""Shipped files under `src/` carry none of the retired container backdoors.

Tests `src/comment_review/`, `src/comment-review.py`, and `src/plugin/` against
the retired container names and CLI flags listed in `FORBIDDEN_BACKDOORS`.

    uv run pytest -q tests/gates/test_shipped_no_backdoors.py
"""

import re
import tempfile
import unittest
from collections.abc import Iterable
from pathlib import Path

from conftest import ROOT

SHIPPED_PY_DIR = ROOT / "src" / "comment_review"
SHIPPED_LAUNCHER = ROOT / "src" / "comment-review.py"
SHIPPED_PLUGIN_DIR = ROOT / "src" / "plugin"

FORBIDDEN_BACKDOORS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("dispositions.json", re.compile(r"\bdispositions\.json\b")),
    ("--dispositions", re.compile(r"--dispositions\b")),
    ("docket_of_proof", re.compile(r"\bdocket_of_proof\b")),
    ("--from-docket", re.compile(r"--from-docket\b")),
    ("--to-docket", re.compile(r"--to-docket\b")),
    ("check --contract", re.compile(r"\bcheck\s+--contract\b")),
    ("distribute --shape", re.compile(r"\bdistribute\s+--shape\b")),
    ("distribute --seed", re.compile(r"\bdistribute\s+--seed\b")),
    ("[[answer]]", re.compile(r"\[\[\s*answer\s*\]\]")),
    ("closed.proof", re.compile(r"""['"]closed['"]\s*:\s*\{[^}]*['"]proof['"]""")),
    ("ORIGINAL ROOT", re.compile(r"\bORIGINAL ROOT\b")),
    ("6=block-context", re.compile(r"\b6=block-context\b")),
    ("<script>", re.compile(r"<script>")),
    ("[[answers]]", re.compile(r"\[\[\s*answers\s*\]\]")),
    ("_check_declined_shas", re.compile(r"\b_check_declined_shas\b")),
    ("WITHIN = 3", re.compile(r"\bWITHIN\s*=\s*3\b")),
    ("--recast-prose", re.compile(r"--recast-prose\b")),
)


def shipped_code_files() -> list[Path]:
    """Every shipped `.py` and `.toml` file under `src/comment_review/` and launcher."""
    return sorted(
        {
            SHIPPED_LAUNCHER,
            *SHIPPED_PY_DIR.rglob("*.py"),
            *SHIPPED_PY_DIR.rglob("*.toml"),
        }
    )


def shipped_plugin_files() -> list[Path]:
    """Every shipped `.md` file under `src/plugin/`."""
    return sorted(SHIPPED_PLUGIN_DIR.rglob("*.md"))


def _display_path(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def backdoor_violations(paths: Iterable[Path]) -> list[str]:
    """Return violations for any retired container/CLI backdoor token in `paths`."""
    violations: list[str] = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        label = _display_path(path)
        for token, pattern in FORBIDDEN_BACKDOORS:
            for match in pattern.finditer(text):
                line_no = text.count("\n", 0, match.start()) + 1
                violations.append(
                    f"{label}:{line_no}: forbidden retired backdoor {token!r}"
                )
    return violations


class TestShippedFilesCarryNoBackdoors(unittest.TestCase):
    def test_there_are_shipped_files_to_check(self):
        # Empty globs would make both scans vacuous.
        self.assertGreaterEqual(len(shipped_code_files()), 10)
        self.assertGreaterEqual(len(shipped_plugin_files()), 10)

    def test_shipped_python_and_toml_carry_no_retired_backdoors(self):
        self.assertEqual(backdoor_violations(shipped_code_files()), [])

    def test_shipped_plugin_prose_carries_no_retired_backdoors(self):
        self.assertEqual(backdoor_violations(shipped_plugin_files()), [])


class TestTheBackdoorGateItselfFires(unittest.TestCase):
    """Prove `backdoor_violations` fails RED on every retired backdoor token."""

    def test_each_forbidden_token_is_reported_in_py_and_md(self):
        samples = (
            ("dispositions.json", "Write rulings to dispositions.json.\n"),
            ("--dispositions", "comment-review.py stage close --dispositions d.json\n"),
            ("docket_of_proof", "from x import docket_of_proof\n"),
            ("--from-docket", "comment-review.py proof --from-docket d.json\n"),
            ("--to-docket", "comment-review.py transcribe --to-docket d.json\n"),
            ("check --contract", "Run `check --contract` for the schema.\n"),
            ("distribute --shape", "comment-review.py distribute --shape s\n"),
            ("distribute --seed", "comment-review.py distribute --seed 1\n"),
            ("[[answer]]", "Record replies in [[answer]].\n"),
            ("closed.proof", '{"closed": {"proof": "p.json"}}\n'),
            ("ORIGINAL ROOT", "Compare against ORIGINAL ROOT.\n"),
            ("6=block-context", "Build --stage 6=block-context --cap 6=5.\n"),
            ("<script>", 'Run "<python>" "<script>" check.\n'),
            ("[[answers]]", "Record replies in [[answers]].\n"),
            ("_check_declined_shas", "Call _check_declined_shas(tree).\n"),
            ("WITHIN = 3", "WITHIN = 3\n"),
            ("--recast-prose", "disposition --recast-prose foo\n"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for idx, (token, content) in enumerate(samples):
                for suffix in (".py", ".md"):
                    target = root / f"sample_{idx}{suffix}"
                    target.write_text(content, encoding="utf-8")
                    with self.subTest(token=token, suffix=suffix):
                        found = backdoor_violations([target])
                        self.assertEqual(len(found), 1, found)
                        self.assertIn(token, found[0])

    def test_wrapped_check_contract_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "wrapped.md"
            target.write_text("Run check\n  --contract now.\n", encoding="utf-8")
            found = backdoor_violations([target])
            self.assertEqual(len(found), 1, found)
            self.assertIn("check --contract", found[0])

    def test_text_without_retired_backdoors_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "current.md"
            target.write_text(
                "Run `disposition`, `diff_mark`, `human`, and `stage close --chief`.\n",
                encoding="utf-8",
            )
            self.assertEqual(backdoor_violations([target]), [])
