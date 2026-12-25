import importlib.util
import subprocess
import sys
from pathlib import Path
from types import ModuleType

from conftest import ROOT
from helpers import git_in

EVAL_SCRIPT = ROOT / "evals" / "generator_split.py"


def _load_generator_split() -> ModuleType:
    spec = importlib.util.spec_from_file_location("generator_split", EVAL_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _row_for(output: str, bucket: str) -> list[str]:
    for line in output.splitlines():
        parts = line.split()
        if parts and parts[0] == bucket:
            return parts
    raise AssertionError(f"missing {bucket!r} row in:\n{output}")


def test_split_counts_human_assisted_and_mixed_commits(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git_in(repo, "init", "-q")

    module_path = repo / "m.py"
    module_path.write_text(
        '"""Module doc."""\n\n\n# Human note.\ndef f():\n    return 1\n',
        encoding="utf-8",
        newline="\n",
    )
    git_in(repo, "add", "m.py")
    git_in(repo, "commit", "-q", "-m", "Add initial module")

    module_path.write_text(
        '"""Module doc."""\n'
        "\n"
        "\n"
        "# Human note.\n"
        "# Assisted continuation.\n"
        "def f():\n"
        "    return 1\n"
        "\n"
        "\n"
        "# Line one.\n"
        "# Line two.\n"
        "# Line three.\n"
        "# Line four.\n"
        "# Line five.\n"
        "# Line six.\n"
        "# Line seven.\n"
        "def g():\n"
        "    return 2\n",
        encoding="utf-8",
        newline="\n",
    )
    git_in(repo, "add", "m.py")
    git_in(
        repo,
        "commit",
        "-q",
        "-m",
        "Extend module\n\nCo-Authored-By: Claude <noreply@anthropic.com>",
    )

    mod = _load_generator_split()
    monkeypatch.setattr(sys, "argv", [str(EVAL_SCRIPT), str(repo)])
    exit_code = mod.main()
    captured = capsys.readouterr()
    assert exit_code == 0, captured.err

    for out in (
        captured.out,
        subprocess.run(
            [sys.executable, str(EVAL_SCRIPT), str(repo)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        ),
    ):
        if isinstance(out, subprocess.CompletedProcess):
            assert out.returncode == 0, out.stderr
            text = out.stdout
        else:
            text = out
        assert "1 files, 2 commits touching them" in text
        assert "1 of 2 carry an assistant trailer" in text
        assert _row_for(text, "human")[:4] == ["human", "1", "1.0", "0"]
        assert _row_for(text, "assisted")[:4] == ["assisted", "1", "7.0", "1"]
        assert _row_for(text, "mixed")[:4] == ["mixed", "1", "2.0", "0"]


def test_git_passes_core_quotepath_false_for_utf8_paths(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git_in(repo, "init", "-q")

    utf8_name = "caf\u00e9.py"
    (repo / utf8_name).write_text(
        "# Non-ASCII path comment.\nx = 1\n",
        encoding="utf-8",
        newline="\n",
    )
    git_in(repo, "add", utf8_name)
    git_in(repo, "commit", "-q", "-m", "Add utf8 file")

    mod = _load_generator_split()
    commands: list[list[str]] = []
    real_run = subprocess.run

    def spy_run(cmd, *args, **kwargs):
        commands.append(list(cmd))
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(mod.subprocess, "run", spy_run)
    monkeypatch.setattr(sys, "argv", [str(EVAL_SCRIPT), str(repo)])
    exit_code = mod.main()
    captured = capsys.readouterr()

    assert exit_code == 0, captured.err
    assert _row_for(captured.out, "human")[:2] == ["human", "1"]
    assert commands
    for cmd in commands:
        assert "-c" in cmd and "core.quotePath=false" in cmd


def test_coalesced_comment_around_docstring_excludes_docstring_blame(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git_in(repo, "init", "-q")

    module_path = repo / "m.py"
    module_path.write_text(
        'def f():\n    """human doc"""\n    return 1\n',
        encoding="utf-8",
        newline="\n",
    )
    git_in(repo, "add", "m.py")
    git_in(repo, "commit", "-q", "-m", "Add human docstring")

    module_path.write_text(
        'def f():\n    # top\n    """human doc"""\n    # bottom\n    return 1\n',
        encoding="utf-8",
        newline="\n",
    )
    git_in(repo, "add", "m.py")
    git_in(
        repo,
        "commit",
        "-q",
        "-m",
        "Add comment around docstring\n\n"
        "Co-Authored-By: Claude <noreply@anthropic.com>",
    )

    mod = _load_generator_split()
    monkeypatch.setattr(sys, "argv", [str(EVAL_SCRIPT), str(repo)])
    exit_code = mod.main()
    captured = capsys.readouterr()

    assert exit_code == 0, captured.err
    assert _row_for(captured.out, "human")[:2] == ["human", "1"]
    assert _row_for(captured.out, "assisted")[:2] == ["assisted", "1"]
    assert all(not line.startswith("mixed ") for line in captured.out.splitlines()), (
        captured.out
    )
