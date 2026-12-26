"""Every shipped CLI writes UTF-8, whatever console it lands on.

! Measured 2026-08-17, on a live run against another repo. `vocabulary.py` was
the one shipped CLI missing the guard, and it is the one whose whole output is
PASTED VERBATIM into a reviewer's prompt. On a `cp1252` console it corrupted
every em dash and **exited 0**; through a PowerShell redirect it wrote UTF-16,
which `grep` reports as a binary file. The run dispatched three reviewers
instead of four and nothing said why.

Silent corruption is the failure mode this file exists to stop. A crash would
have been visible.
"""

import ast
import re
import tempfile
import unittest
from pathlib import Path

from conftest import PKG, ROOT

ROOT = ROOT

# A shipped CLI is a script under `scripts/` that argparse's and runs itself.
# The modules -- `repo.py`, `code_names.py` -- write nothing and are
# excluded by that test rather than by a hand-kept list that would go stale.
ENTRY = re.compile(r'^if __name__ == "__main__":', re.M)


# !! TWO SHAPES, ONE GUARD, since 2026-08-22. The shipped scripts share ONE
# definition -- `constants.utf8_console` -- because ten byte-identical copies
# drifted into three rationales with five carrying none. Roy: *"the guard lives
# in a constants.py file. The test verifies no readers or printers are missing
# the guard."*
#
# ! THE INLINE FORM IS STILL LEGAL AND IS NOT A LEFTOVER. This gate covers
# `scripts/`, `evals/` and `evidence/ga/` as well, and none of those may import
# from inside the plugin -- `constants.py` SHIPS and they do not. A program that
# prints is a program that prints, wherever it lives, and it guards its output
# with whichever of the two it can reach.
def _has_utf8_replace_kwargs(call: ast.Call) -> bool:
    """True when `call` passes `encoding='utf-8'` and `errors='replace'`."""
    values: dict[str, object] = {}
    for kw in call.keywords:
        if kw.arg in ("encoding", "errors") and isinstance(kw.value, ast.Constant):
            values[kw.arg] = kw.value.value
    return values.get("encoding") == "utf-8" and values.get("errors") == "replace"


def has_utf8_console_guard(source: str) -> bool:
    """Return True when `source` calls `utf8_console()` or `reconfigure(...)` in AST.

    Accepts:
    - `utf8_console()` or `<mod>.utf8_console()`
    - `<stream>.reconfigure(encoding="utf-8", errors="replace")`
    - `<name>(encoding="utf-8", errors="replace")` where `<name>` is bound from
      `getattr(<stream>, "reconfigure", ...)`
    """
    tree = ast.parse(source)
    bound_reconfigure: set[str] = set()
    candidate_names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == "utf8_console":
                return True
            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "utf8_console"
            ):
                return True
            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "reconfigure"
                and _has_utf8_replace_kwargs(node)
            ):
                return True
            if isinstance(node.func, ast.Name) and _has_utf8_replace_kwargs(node):
                candidate_names.add(node.func.id)
            continue
        target = None
        value = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target, value = node.targets[0], node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            target, value = node.target, node.value
        if (
            isinstance(target, ast.Name)
            and isinstance(value, ast.Call)
            and isinstance(value.func, ast.Name)
            and value.func.id == "getattr"
            and len(value.args) >= 2
            and isinstance(value.args[1], ast.Constant)
            and value.args[1].value == "reconfigure"
        ):
            bound_reconfigure.add(target.id)
    return bool(candidate_names & bound_reconfigure)


def shipped_clis(pkg: Path = PKG):
    """Every .py that runs as a program, in each directory that holds one.

    !! NOT just the shipped ones. This globbed `plugins/.../scripts/` alone, so
    the root `scripts/` and `evals/` were outside the gate -- and
    `fetch_corpora.py` was found by review on 2026-08-17 with a U+26A0 in its
    own docstring and no guard, so `--help` died inside `argparse.print_help`
    on a cp1252 console and the same fault hit mid-run with corpora already
    cloned. A program that prints is a program that prints, wherever it lives.

    !! `evidence/ga/` IS ONE OF THOSE PLACES. The first widening said "wherever
    it lives" and then listed three directories, leaving `ground_truth.py` and
    `score.py` -- both argparse programs, both carrying a U+26A0 -- outside the
    gate the sentence claimed covered them. Measured 2026-08-17: neither had
    the guard.

    !! `PKG` is swept recursively (`rglob`) alongside the launcher
    `src/comment-review.py`, because `src/comment_review/__main__.py` and any
    nested module with a `__main__` guard live inside subdirectories of `PKG`.

    ! `tests/` is deliberately absent. Its files run as programs, but they
    write results through `unittest` to stderr, which this guard does not
    reconfigure -- including them would gate a stream nothing here protects.
    """
    candidates = [
        ROOT / "src" / "comment-review.py",
        *pkg.rglob("*.py"),
        *(
            p
            for root in (ROOT / "scripts", ROOT / "evals", ROOT / "evidence" / "ga")
            for p in root.glob("*.py")
        ),
    ]
    return sorted(
        {
            p
            for p in candidates
            if p.is_file() and ENTRY.search(p.read_text(encoding="utf-8"))
        }
    )


class TestEveryShippedCliGuardsItsOutput(unittest.TestCase):
    def test_there_are_clis_to_check(self):
        # A glob that matched nothing would make every test below vacuous.
        self.assertTrue(shipped_clis())

    def test_launcher_and_package_entry_are_collected(self):
        found = set(shipped_clis())
        self.assertIn(ROOT / "src" / "comment-review.py", found)
        self.assertIn(PKG / "__main__.py", found)

    def test_nested_package_cli_is_collected(self):
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp)
            nested = pkg / "nested" / "tool.py"
            nested.parent.mkdir(parents=True)
            nested.write_text(
                'if __name__ == "__main__":\n    pass\n', encoding="utf-8"
            )
            self.assertIn(nested, shipped_clis(pkg=pkg))

    def test_each_one_reconfigures_stdout(self):
        for path in shipped_clis():
            with self.subTest(script=path.name):
                self.assertTrue(
                    has_utf8_console_guard(path.read_text(encoding="utf-8")),
                    f"{path.name} writes to stdout without the UTF-8 guard;"
                    " a console whose encoding lacks an em dash will corrupt it",
                )


class TestTheEncodingCheckItselfFires(unittest.TestCase):
    def test_comment_only_utf8_console_fails(self):
        self.assertFalse(has_utf8_console_guard("# utf8_console()\nprint('hi')\n"))

    def test_string_literal_only_utf8_console_fails(self):
        self.assertFalse(has_utf8_console_guard('DOC = "utf8_console()"\n'))

    def test_def_without_call_fails(self):
        self.assertFalse(has_utf8_console_guard("def utf8_console():\n    pass\n"))

    def test_unbound_reconfigure_call_fails(self):
        self.assertFalse(
            has_utf8_console_guard('reconfigure(encoding="utf-8", errors="replace")\n')
        )

    def test_wrong_encoding_kwarg_fails(self):
        source = (
            'import sys\nsys.stdout.reconfigure(encoding="latin-1", errors="replace")\n'
        )
        self.assertFalse(has_utf8_console_guard(source))

    def test_direct_utf8_console_call_passes(self):
        self.assertTrue(has_utf8_console_guard("utf8_console()\n"))
        self.assertTrue(has_utf8_console_guard("constants.utf8_console()\n"))

    def test_direct_reconfigure_call_passes(self):
        self.assertTrue(
            has_utf8_console_guard(
                'sys.stdout.reconfigure(encoding="utf-8", errors="replace")\n'
            )
        )

    def test_getattr_bound_reconfigure_call_passes(self):
        source = (
            'reconfigure = getattr(sys.stdout, "reconfigure", None)\n'
            "if callable(reconfigure):\n"
            '    reconfigure(encoding="utf-8", errors="replace")\n'
        )
        self.assertTrue(has_utf8_console_guard(source))


class TestWhatShipsIsAscii(unittest.TestCase):
    """Nothing under `src/`, which is what ships, holds a character outside ASCII.

    The guard above keeps a non-ASCII character from being MANGLED on the way
    out. This keeps one from being there at all, which is the stronger property
    and the cheaper one: a plugin is copied onto a machine whose console
    encoding nobody here chose, and prose that is ASCII cannot be corrupted by
    any of them.

    Measured 2026-08-17, before the sweep that made this pass: 11,589 non-ASCII
    characters across the tree, 2,126 of them the U+26A0 that opened a warning
    and 6,956 em dashes. `unicodedata.normalize("NFKD", ...)` was rejected as
    the way to remove them -- it DELETES a character with no compatibility
    decomposition rather than transliterating it, which is 11,085 of those, and
    it turns U+2260 (not equal) into `=`.

    ! This gates what SHIPS, not the whole repo. A file under `evidence/` is a
    captured record and a file under `docs/` is read here; neither is copied
    onto anyone else's machine, which is the reason this rule exists.
    """

    def test_no_shipped_file_holds_a_non_ascii_character(self):
        for path in sorted((ROOT / "src").rglob("*")):
            if not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for i, line in enumerate(text.splitlines(), 1):
                bad = {c for c in line if ord(c) > 127}
                if bad:
                    rel = path.relative_to(ROOT).as_posix()
                    self.fail(
                        f"{rel}:{i} holds {sorted(hex(ord(c)) for c in bad)} -- "
                        "write it as an escape if a program needs the "
                        "character, or in ASCII if a reader does"
                    )
