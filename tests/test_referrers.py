"""Repo-anchored CLI paths and batched, filtered `referrers`."""

import subprocess
import sys

from conftest import SRC, run_command
from helpers import git_in

from comment_review.commands import compare as compare_command
from comment_review.commands import compositor as compositor_command
from comment_review.commands import prove_unchanged as prove_unchanged_command
from comment_review.commands import referrers as referrers_command
from comment_review.flows import referrers as referrers_flow


def _checkout(root, files):
    """Create a git checkout at `root` tracking `files`."""
    root.mkdir(parents=True, exist_ok=True)
    git_in(root, "init", "-q")
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="")
    git_in(root, "add", "-A")
    return root


def test_multi_token_referrers_runs_one_batched_git_grep(tmp_path, monkeypatch, capsys):
    files = {
        "pkg/alpha.py": (
            "def alpha_one():\n    pass\n\n"
            "def alpha_two():\n    pass\n\n"
            "def alpha_three():\n    pass\n\n"
            "def alpha_four():\n    pass\n"
        ),
        "pkg/beta.py": (
            "def beta_one():\n    pass\n\n"
            "def beta_two():\n    pass\n\n"
            "def beta_three():\n    pass\n\n"
            "def beta_four():\n    pass\n"
        ),
        "docs/nested.md": "Call alpha_one(beta_two()) and see pkg/alpha.py.\n",
        "docs/attr.md": "See mod.alpha_three.beta_four() and `alpha_four`.\n",
        "docs/beta.md": "See `beta_one` and `beta_three` and pkg/beta.py.\n",
    }
    for i in range(85):
        files[f"filler/f{i:02d}.md"] = "Unrelated note.\n"
    repo = _checkout(tmp_path / "repo", files)

    grep_calls: list[tuple[str, ...]] = []
    real_git = referrers_flow.git

    def spy_git(root, *args, timeout=30):
        if args and args[0] == "grep":
            grep_calls.append(args)
        return real_git(root, *args, timeout=timeout)

    monkeypatch.setattr(referrers_flow, "git", spy_git)
    status, out = run_command(
        monkeypatch,
        capsys,
        referrers_command,
        "--repo",
        str(repo),
        "pkg/alpha.py",
        "pkg/beta.py",
    )
    assert status == 0, out
    assert len(grep_calls) == 1
    assert "-e" in grep_calls[0]
    pattern = grep_calls[0][grep_calls[0].index("-e") + 1]
    assert pattern == "alpha|beta" or pattern == "beta|alpha"
    assert (
        "docs/nested.md\n      names: alpha.py, alpha_one, beta_two, pkg/alpha.py"
        in out
    )
    assert "docs/attr.md\n      names: alpha_four, alpha_three, beta_four" in out
    assert (
        "docs/beta.md\n      names: beta.py, beta_one, beta_three, pkg/beta.py" in out
    )


def test_batched_files_naming_matches_single_token_on_overlaps(tmp_path):
    repo = _checkout(
        tmp_path / "repo",
        {
            "nested.md": "run(bar())\n",
            "chain.md": "foo.bar.baz()\n",
            "path.md": "See comment_review/flows/gather.py here.\n",
            "suffix.md": "See my_gather.py.bak and .gitignore.\n",
        },
    )
    tokens = [
        "run",
        "bar",
        "baz",
        "foo",
        "gather.py",
        "flows/gather.py",
        ".gitignore",
    ]
    batched, why = referrers_flow.files_naming(repo, tokens)
    assert why == ""
    assert batched is not None
    for token in tokens:
        single, single_why = referrers_flow.files_naming(repo, token)
        assert single_why == ""
        assert batched[token] == single


def test_high_frequency_token_is_dropped_and_reported(tmp_path, monkeypatch, capsys):
    files = {
        "target.py": "def common_fn():\n    pass\n\ndef rare_fn():\n    pass\n",
        "mirror_a.md": "See `rare_fn` here.\n",
        "mirror_b.md": "Also `rare_fn` here.\n",
    }
    for i in range(10):
        files[f"use_{i:02d}.py"] = "common_fn()\n"
    for i in range(13):
        files[f"other_{i:02d}.md"] = "Unrelated.\n"
    repo = _checkout(tmp_path / "repo", files)

    status, out = run_command(
        monkeypatch,
        capsys,
        referrers_command,
        "--repo",
        str(repo),
        "target.py",
    )
    assert status == 0, out
    assert "DROPPED -- matched more than 1/10 of 26 tracked files (> 2):" in out
    assert "    common_fn (10 files)" in out
    assert "use_00.py" not in out
    assert "mirror_a.md\n      names: rare_fn" in out
    assert "mirror_b.md\n      names: rare_fn" in out


def test_directory_target_expands_via_walk_files(tmp_path, monkeypatch, capsys):
    repo = _checkout(
        tmp_path / "repo",
        {
            "pkg/mod.py": "def unique_target_fn():\n    pass\n",
            "pkg/sub/helper.py": "def sub_helper_fn():\n    pass\n",
            "docs/ref.md": "Calls unique_target_fn() and sub_helper_fn().\n",
        },
    )
    status, out = run_command(
        monkeypatch,
        capsys,
        referrers_command,
        "--repo",
        str(repo),
        "pkg",
    )
    assert status == 0, out
    assert "candidates for 2 file(s) under review" in out
    assert "docs/ref.md\n      names: sub_helper_fn, unique_target_fn" in out
    assert "NOT CHECKED" not in out


def test_commands_resolve_relative_paths_against_repo_from_outside_cwd(
    tmp_path, monkeypatch, capsys
):
    repo = _checkout(
        tmp_path / "repo",
        {
            "pkg/mod.py": "def exported_name():\n    return 1\n",
            "docs/note.md": "Calls exported_name().\n",
        },
    )
    drafts = tmp_path / "drafts"
    (drafts / "pkg").mkdir(parents=True)
    (drafts / "pkg" / "mod.py").write_text(
        "# note\ndef exported_name():\n    return 1\n",
        encoding="utf-8",
        newline="",
    )
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.chdir(outside)

    code, out = run_command(
        monkeypatch,
        capsys,
        referrers_command,
        "--repo",
        str(repo),
        "pkg/mod.py",
    )
    assert code == 0, out
    assert "docs/note.md\n      names: exported_name" in out

    code, out = run_command(
        monkeypatch,
        capsys,
        prove_unchanged_command,
        "--repo",
        str(repo),
        "--drafts",
        str(drafts),
        "pkg/mod.py",
    )
    assert code == 0, out
    assert "PROVEN    pkg/mod.py" in out

    code, out = run_command(
        monkeypatch,
        capsys,
        compositor_command,
        "--repo",
        str(repo),
        "pkg/mod.py",
    )
    assert code == 0, out
    assert "1 identical, 0 normalised, 0 LOSSY" in out

    code, out = run_command(
        monkeypatch,
        capsys,
        compare_command,
        "--original",
        str(repo),
        "--revise",
        str(drafts),
        "pkg/mod.py",
    )
    assert code == 0, out
    assert "--- pkg/mod.py" in out
    assert "+# note" in out

    code, out = run_command(
        monkeypatch,
        capsys,
        compare_command,
        "--original",
        str(repo),
        "--revise",
        str(drafts),
        str(repo / "pkg" / "mod.py"),
    )
    assert code == 0, out
    assert "--- pkg/mod.py" in out
    assert "+# note" in out

    code, out = run_command(
        monkeypatch,
        capsys,
        compare_command,
        "--original",
        str(repo),
        "--revise",
        str(drafts),
        "../outside/x.py",
        with_stderr=True,
    )
    assert code == 0, out
    assert "NOT COMPARED ../outside/x.py: outside --original" in out

    proc = subprocess.run(
        [
            sys.executable,
            str(SRC / "comment-review.py"),
            "referrers",
            "--repo",
            str(repo),
            "pkg/mod.py",
        ],
        cwd=outside,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "docs/note.md" in proc.stdout


def test_files_naming_ignores_user_grep_display_config(tmp_path):
    repo = _checkout(
        tmp_path / "repo",
        {
            "docs/ref.md": "See `harvested` and flows/gather.py.\n",
        },
    )
    for key, value in (
        ("color.grep", "always"),
        ("grep.lineNumber", "true"),
        ("grep.column", "true"),
        ("grep.heading", "true"),
        ("grep.break", "true"),
    ):
        git_in(repo, "config", key, value)

    found, why = referrers_flow.files_naming(repo, ["harvested", "flows/gather.py"])
    assert why == ""
    assert found == {
        "harvested": ["docs/ref.md"],
        "flows/gather.py": ["docs/ref.md"],
    }


def test_harvest_tokens_reports_unreadable_file_and_keeps_path_tokens(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "bad_mod.py").write_bytes(b"\xff\xfe")
    (repo / "good_mod.py").write_text(
        "def exported_helper():\n    pass\n", encoding="utf-8"
    )
    tokens, unreadable = referrers_flow.harvest_tokens(
        repo, ["bad_mod.py", "good_mod.py"]
    )
    assert unreadable == ["bad_mod.py (UnicodeDecodeError)"]
    assert "bad_mod" in tokens
    assert "bad_mod.py" in tokens
    assert "exported_helper" in tokens


def test_files_naming_matches_non_ascii_identifier_citations_only(tmp_path):
    ident = "caf\u00e9_fn"
    assert ident.isidentifier() and not ident.isascii()
    repo = _checkout(
        tmp_path / "repo",
        {
            "backtick.md": f"See `{ident}` here.\n",
            "call.py": f"result = {ident}(1)\n",
            "attr.py": f"value = mod.{ident}\n",
            "plain_word.md": f"Mentions {ident} without citation.\n",
            "prefix_sub.py": f"my_{ident}(1)\n",
            "suffix_sub.py": f"mod.{ident}_extra\n",
        },
    )
    batched, why = referrers_flow.files_naming(repo, [ident])
    assert why == ""
    assert batched == {ident: ["attr.py", "backtick.md", "call.py"]}
    single, single_why = referrers_flow.files_naming(repo, ident)
    assert single_why == ""
    assert single == ["attr.py", "backtick.md", "call.py"]
