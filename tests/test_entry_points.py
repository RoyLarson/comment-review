"""Entry point invariants: single CLI dispatch, single UTF-8 setup, and 3.11 floor."""

import ast
import runpy
import subprocess
import sys

import pytest
from conftest import SRC


def _has_main_guard(source: str) -> bool:
    """Whether `source` defines an `if __name__ == "__main__":` guard."""
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if not isinstance(node, ast.If):
            continue
        test = node.test
        if not isinstance(test, ast.Compare) or len(test.ops) != 1:
            continue
        if not isinstance(test.ops[0], ast.Eq) or len(test.comparators) != 1:
            continue
        left, right = test.left, test.comparators[0]
        if (
            isinstance(left, ast.Name)
            and left.id == "__name__"
            and isinstance(right, ast.Constant)
            and right.value == "__main__"
        ):
            return True
        if (
            isinstance(right, ast.Name)
            and right.id == "__name__"
            and isinstance(left, ast.Constant)
            and left.value == "__main__"
        ):
            return True
    return False


def _calls_utf8_console(source: str) -> bool:
    """Whether `source` calls `utf8_console()` directly or via attribute."""
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name) and func.id == "utf8_console":
            return True
        if isinstance(func, ast.Attribute) and func.attr == "utf8_console":
            return True
    return False


def test_only_entry_points_define_main_guard():
    """T1: Only `comment-review.py` and `__main__.py` define `__main__`."""
    all_py = sorted(SRC.rglob("*.py"))
    assert all_py, "expected Python files under src/"
    guarded = {
        path.relative_to(SRC).as_posix()
        for path in all_py
        if _has_main_guard(path.read_text(encoding="utf-8"))
    }
    assert guarded == {"comment-review.py", "comment_review/__main__.py"}


def test_commands_do_not_call_utf8_console():
    """T2: `__main__.py` owns the single `utf8_console()` call; commands do not."""
    commands_dir = SRC / "comment_review" / "commands"
    command_files = sorted(commands_dir.glob("*.py"))
    assert command_files, "expected command modules under src/comment_review/commands/"

    calling = [
        path.name
        for path in command_files
        if _calls_utf8_console(path.read_text(encoding="utf-8"))
    ]
    assert calling == []
    # Witness that the detector fires on the real owner in `__main__.py`.
    assert _calls_utf8_console(
        (SRC / "comment_review" / "__main__.py").read_text(encoding="utf-8")
    )


def test_launcher_parses_on_python_38():
    """T3: `src/comment-review.py` parses with Python 3.8 syntax so the guard runs."""
    launcher = SRC / "comment-review.py"
    ast.parse(launcher.read_text(encoding="utf-8"), feature_version=(3, 8))


def test_launcher_refuses_python_below_311(monkeypatch, capsys):
    """T3: `comment-review.py` exits 2 naming Python 3.11 before importing."""
    launcher = SRC / "comment-review.py"
    cleaned_path = [entry for entry in sys.path if entry != str(SRC)]
    monkeypatch.setattr(sys, "path", cleaned_path)
    monkeypatch.delitem(sys.modules, "comment_review.__main__", raising=False)
    monkeypatch.setattr(sys, "version_info", (3, 10, 14, "final", 0))

    with pytest.raises(SystemExit) as exc_info:
        runpy.run_path(str(launcher), run_name="__main__")

    assert exc_info.value.code == 2
    captured = capsys.readouterr()
    assert "Python 3.11" in captured.err
    assert "3.10" in captured.err
    assert "comment_review.__main__" not in sys.modules
    assert str(SRC) not in sys.path


def test_launcher_help_exits_zero():
    """T3: On Python 3.11+, `src/comment-review.py --help` exits 0."""
    proc = subprocess.run(
        [sys.executable, str(SRC / "comment-review.py"), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "usage:" in proc.stdout
