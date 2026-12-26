"""Negative witnesses proving `scripts/check_shipped_syntax.py` fires."""

import ast
import sys
import unittest
from pathlib import Path

from conftest import ROOT

sys.path.insert(0, str(ROOT / "scripts"))
import check_shipped_syntax  # noqa: E402


class TestTheCheckItselfFires(unittest.TestCase):
    def test_except_tuple_literal_without_future_annotations_is_refused(self):
        source = (
            "def f():\n"
            "    try:\n"
            "        return 1\n"
            "    except (OSError, ValueError):\n"
            "        return 0\n"
        )
        found = check_shipped_syntax.runtime_defects(source)
        self.assertTrue(
            any("tuple literal" in msg and "line 4" in msg for msg in found),
            found,
        )

    def test_except_tuple_literal_with_future_annotations_is_refused(self):
        source = (
            "from __future__ import annotations\n"
            "def f():\n"
            "    try:\n"
            "        return 1\n"
            "    except (OSError, ValueError):\n"
            "        return 0\n"
        )
        found = check_shipped_syntax.runtime_defects(source)
        self.assertTrue(
            any("tuple literal" in msg and "line 5" in msg for msg in found),
            found,
        )

    def test_named_except_tuple_is_allowed(self):
        source = (
            "READ_ERRORS = (OSError, ValueError)\n"
            "def f():\n"
            "    try:\n"
            "        return 1\n"
            "    except READ_ERRORS:\n"
            "        return 0\n"
        )
        self.assertEqual(check_shipped_syntax.runtime_defects(source), [])

    def test_forward_ref_to_module_level_assign_alias_is_refused(self):
        source = "def f(x: Alias) -> int:\n    return 1\n\nAlias = int | str\n"
        found = check_shipped_syntax.runtime_defects(source)
        self.assertTrue(
            any("Alias" in msg and "line 4" in msg for msg in found),
            found,
        )

    def test_forward_ref_to_module_level_annassign_alias_is_refused(self):
        source = (
            "from typing import TypeAlias\n"
            "def f(x: Alias) -> int:\n"
            "    return 1\n"
            "\n"
            "Alias: TypeAlias = int | str\n"
        )
        found = check_shipped_syntax.runtime_defects(source)
        self.assertTrue(
            any("Alias" in msg and "line 5" in msg for msg in found),
            found,
        )

    def test_forward_ref_with_future_annotations_is_allowed(self):
        source = (
            "from __future__ import annotations\n"
            "def f(x: Alias) -> int:\n"
            "    return 1\n"
            "\n"
            "Alias = int | str\n"
        )
        self.assertEqual(check_shipped_syntax.runtime_defects(source), [])

    def test_type_alias_defined_before_use_is_allowed(self):
        source = "Alias = int | str\ndef f(x: Alias) -> int:\n    return 1\n"
        self.assertEqual(check_shipped_syntax.runtime_defects(source), [])

    def test_local_assignment_with_annotation_name_does_not_false_positive(self):
        source = (
            "def f(x: int) -> int:\n    return x\ndef g():\n    x = 1\n    return x\n"
        )
        self.assertEqual(check_shipped_syntax.runtime_defects(source), [])

    def test_shipped_tree_has_no_syntax_or_runtime_defects(self):
        root = Path(check_shipped_syntax.ROOT)
        files = sorted((root / check_shipped_syntax.SHIPPED).rglob("*.py"))
        self.assertTrue(files)
        for path in files:
            with self.subTest(path=path.relative_to(root).as_posix()):
                src = path.read_text(encoding="utf-8")
                ast.parse(src, feature_version=check_shipped_syntax.FLOOR)
                self.assertEqual(check_shipped_syntax.runtime_defects(src), [])
