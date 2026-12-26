"""Nothing outside the tables and row types names a row.

The three tables state what each instruction, answer and ruling does at a
place; `desk/proof/mark.py` states what each instruction's mark is,
`desk/proof/answer.py` what each answer is and `desk/proof/disposition.py` what
each ruling is, one type per name and the one `match` that picks it
(`decision-log.md Process: #206`).

This gate visits the AST of every module under `src/comment_review/` outside
`TABLES` in one pass, skipping module, class, and function docstrings:
- Across all of `src/comment_review/`: catches `Instruction.<X>` and
  `Answer.<X>` enum accesses (including `ImportFrom` aliases), concrete
  `*Mark`, `*Answer`, `Rewrite`, and `*Ruling` subclass references, and
  unambiguous turn/disposition literals (`UNAMBIGUOUS_ROW_LITERALS`).
- Across `desk/` and `flows/`: catches all row string literals in `ROW_NAMES`.
"""

import ast
import unittest

from conftest import PKG

from comment_review.desk.answers.table import ANSWERS
from comment_review.desk.dispositions.table import DISPOSITIONS
from comment_review.desk.marks.table import INSTRUCTIONS
from comment_review.desk.proof.answer import Answer
from comment_review.desk.proof.disposition import Disposition
from comment_review.desk.proof.mark import Mark

TABLES = {
    PKG / "desk" / "marks" / "table.py",
    PKG / "desk" / "answers" / "table.py",
    PKG / "desk" / "dispositions" / "table.py",
    PKG / "desk" / "proof" / "mark.py",
    PKG / "desk" / "proof" / "answer.py",
    PKG / "desk" / "proof" / "disposition.py",
}
STRICT_LITERAL_DIRS = {PKG / "desk", PKG / "flows"}


def _all_subclasses(base: type) -> set[str]:
    names: set[str] = set()
    for sub in base.__subclasses__():
        names.add(sub.__name__)
        names.update(_all_subclasses(sub))
    return names


ROW_CLASSES = frozenset(
    _all_subclasses(Mark) | _all_subclasses(Answer) | _all_subclasses(Disposition)
)
ROW_NAMES = frozenset(
    {str(key) for key in INSTRUCTIONS}
    | {name for _, name in ANSWERS}
    | {str(key) for key in DISPOSITIONS}
)
UNAMBIGUOUS_ROW_LITERALS = frozenset({"taken_in", "recast", "stet", "hold", "withdraw"})
ROW_ENUMS = frozenset({"Instruction", "Answer"})


class _RowNameVisitor(ast.NodeVisitor):
    """Single-pass AST scan skipping docstrings and tracking enum aliases."""

    def __init__(self, literals: frozenset[str]) -> None:
        self.literals = literals
        self.offenders: list[tuple[int, str, str]] = []
        self.enum_aliases: dict[str, str] = {}

    def _visit_body_skipping_docstring(self, body: list[ast.stmt]) -> None:
        start = 0
        if (
            body
            and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)
        ):
            start = 1
        for stmt in body[start:]:
            self.visit(stmt)

    def visit_Module(self, node: ast.Module) -> None:
        self._visit_body_skipping_docstring(node.body)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for dec in node.decorator_list:
            self.visit(dec)
        for base in node.bases:
            self.visit(base)
        for kw in node.keywords:
            self.visit(kw)
        self._visit_body_skipping_docstring(node.body)

    def _visit_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        for dec in node.decorator_list:
            self.visit(dec)
        self.visit(node.args)
        if node.returns is not None:
            self.visit(node.returns)
        self._visit_body_skipping_docstring(node.body)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_function(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            if alias.name in ROW_CLASSES:
                self.offenders.append((node.lineno, "import", alias.name))
            if alias.name in ROW_ENUMS and alias.asname is not None:
                self.enum_aliases[alias.asname] = alias.name
                self.offenders.append(
                    (node.lineno, "import", f"{alias.name} as {alias.asname}")
                )

    def visit_Attribute(self, node: ast.Attribute) -> None:
        owner = node.value
        if isinstance(owner, ast.Name):
            enum_name = (
                owner.id if owner.id in ROW_ENUMS else self.enum_aliases.get(owner.id)
            )
            if enum_name is not None:
                self.offenders.append((node.lineno, "enum", f"{enum_name}.{node.attr}"))
        elif isinstance(owner, ast.Attribute) and owner.attr in ROW_ENUMS:
            self.offenders.append((node.lineno, "enum", f"{owner.attr}.{node.attr}"))
        if node.attr in ROW_CLASSES:
            self.offenders.append((node.lineno, "class", node.attr))
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        if node.id in ROW_CLASSES:
            self.offenders.append((node.lineno, "class", node.id))

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str) and node.value in self.literals:
            self.offenders.append((node.lineno, "literal", repr(node.value)))


def row_name_offenders(
    source: str, *, literals: frozenset[str] = ROW_NAMES
) -> list[tuple[int, str, str]]:
    """Return `(line, kind, detail)` for row names, enums, and concrete types."""
    visitor = _RowNameVisitor(literals)
    visitor.visit(ast.parse(source))
    return sorted(visitor.offenders)


class TestOnlyTheTablesNameARow(unittest.TestCase):
    def test_no_module_outside_the_tables_names_a_row(self):
        offenders: dict[str, list[tuple[int, str, str]]] = {}
        for path in sorted(PKG.rglob("*.py")):
            if path in TABLES:
                continue
            rel = path.relative_to(PKG)
            in_strict_dir = (
                len(rel.parts) > 1 and (PKG / rel.parts[0]) in STRICT_LITERAL_DIRS
            )
            literals = ROW_NAMES if in_strict_dir else UNAMBIGUOUS_ROW_LITERALS
            found = row_name_offenders(
                path.read_text(encoding="utf-8"), literals=literals
            )
            if found:
                offenders[rel.as_posix()] = found
        self.assertEqual(offenders, {})


class TestTheRowTableGateItselfFires(unittest.TestCase):
    def test_recast_ruling_isinstance_and_single_quoted_agree_fire(self):
        source = (
            "def f(d):\n"
            "    if isinstance(d, RecastRuling):\n"
            "        return 'agree'\n"
            "    return ''\n"
        )
        found = row_name_offenders(source)
        self.assertEqual(
            found,
            [(2, "class", "RecastRuling"), (3, "literal", "'agree'")],
        )

    def test_enum_accesses_imports_and_row_attributes_fire(self):
        source = (
            "from x import MoveMark as M\n"
            "def f(mod):\n"
            "    return (Instruction.CLEAN, Answer.HOLD, mod.Rewrite, 'recast')\n"
        )
        found = row_name_offenders(source)
        self.assertEqual(
            found,
            [
                (1, "import", "MoveMark"),
                (3, "class", "Rewrite"),
                (3, "enum", "Answer.HOLD"),
                (3, "enum", "Instruction.CLEAN"),
                (3, "literal", "'recast'"),
            ],
        )

    def test_aliased_enum_import_and_attribute_fire(self):
        source = "from x import Instruction as Inst\ndef f():\n    return Inst.CLEAN\n"
        found = row_name_offenders(source)
        self.assertEqual(
            found,
            [
                (1, "import", "Instruction as Inst"),
                (3, "enum", "Instruction.CLEAN"),
            ],
        )

    def test_unambiguous_literal_scope_allows_git_add_and_catches_withdraw(self):
        self.assertEqual(
            row_name_offenders("cmd = 'add'\n", literals=UNAMBIGUOUS_ROW_LITERALS), []
        )
        self.assertEqual(
            row_name_offenders("cmd = 'withdraw'\n", literals=UNAMBIGUOUS_ROW_LITERALS),
            [(1, "literal", "'withdraw'")],
        )

    def test_docstrings_blank_mark_and_base_types_are_allowed(self):
        source = (
            '"""agree recast move clean patch."""\n'
            "class C:\n"
            '    """clean"""\n'
            "    def f(self, m: Mark, a: Answer, d: Disposition, b: BlankMark):\n"
            '        """patch"""\n'
            "        return (m, a, d, b)\n"
        )
        self.assertEqual(row_name_offenders(source), [])
