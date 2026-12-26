"""Freeform-only `prove_unchanged` runs without `--imprimatur`."""

from conftest import run_command


def _repo_and_draft(tmp_path, files: dict[str, bytes]):
    repo = tmp_path / "repo"
    drafts = tmp_path / "drafts"
    targets = []
    for rel, data in files.items():
        orig = repo / rel
        draft = drafts / rel
        orig.parent.mkdir(parents=True, exist_ok=True)
        draft.parent.mkdir(parents=True, exist_ok=True)
        orig.write_bytes(data)
        draft.write_bytes(data)
        targets.append(orig)
    return repo, drafts, targets


def test_freeform_only_prove_unchanged_without_imprimatur_exits_zero(
    tmp_path, monkeypatch, capsys
):
    from comment_review.commands import prove_unchanged as command

    repo, drafts, (target,) = _repo_and_draft(
        tmp_path, {"pkg/source.js": b"// before\r\n"}
    )
    (drafts / "pkg/source.js").write_bytes(b"// after\r\n")
    code, out = run_command(
        monkeypatch,
        capsys,
        command,
        "--repo",
        str(repo),
        "--drafts",
        str(drafts),
        str(target),
    )
    assert code == 0, out
    assert (
        "UNCHECKED  pkg/source.js: no reader -- formatter and compiler are the check"
        in out
    )
    assert "1 UNCHECKED (no reader)." in out
    assert "proven" not in out
    assert "FAIL" not in out


def test_mixed_python_and_freeform_without_imprimatur_exits_zero(
    tmp_path, monkeypatch, capsys
):
    from comment_review.commands import prove_unchanged as command

    repo, drafts, (py_target, js_target) = _repo_and_draft(
        tmp_path,
        {
            "pkg/source.py": b"x = 1  # old\r\n",
            "pkg/app.js": b"// old\r\n",
        },
    )
    (drafts / "pkg/source.py").write_bytes(b"x = 1  # new\r\n")
    (drafts / "pkg/app.js").write_bytes(b"// new\r\n")
    code, out = run_command(
        monkeypatch,
        capsys,
        command,
        "--repo",
        str(repo),
        "--drafts",
        str(drafts),
        str(py_target),
        str(js_target),
    )
    assert code == 0, out
    assert "PROVEN    pkg/source.py" in out
    assert "UNCHECKED  pkg/app.js" in out
    assert "1 proven, 1 UNCHECKED (no reader)." in out
