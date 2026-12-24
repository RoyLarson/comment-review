"""`compare`: the original against the revise a role is holding.

`docs/plans/0.2.4-the-mark-and-the-collator.md` T2.6 and T5.2.
`TODO/the-flow-assumes-every-role-reads-at-once.md` T6.
"""

from helpers import a_docket_over, a_small_real_tree, binder_of

from comment_review.commands.compare import main
from comment_review.flows.revise import pull


def test_compare_prints_nothing_when_no_stage_has_set_anything(tmp_path, capsys):
    repo = a_small_real_tree(tmp_path)
    assert main(["--original", str(repo), "--revise", str(repo)]) == 0
    assert capsys.readouterr().out.strip() == ""


def test_identical_malformed_sources_are_not_compared(tmp_path, capsys):
    name = "broken.py"
    text = "def broken(:\n"
    diagnostic = "lex/unfinished-continuation"
    original = tmp_path / "original"
    revise = tmp_path / "revise"
    for root in (original, revise):
        root.mkdir()
        (root / name).write_text(text, encoding="utf-8", newline="")

    assert main(["--original", str(original), "--revise", str(revise), name]) == 0
    seen = capsys.readouterr()
    assert seen.out == ""
    assert f"NOT COMPARED {name}" in seen.err
    assert diagnostic in seen.err
    assert "addresses not compared" in seen.err


def test_identical_valid_sources_print_nothing(tmp_path, capsys):
    name = "valid.py"
    text = "value = 1\n"
    original = tmp_path / "original"
    revise = tmp_path / "revise"
    for root in (original, revise):
        root.mkdir()
        (root / name).write_text(text, encoding="utf-8", newline="")

    assert main(["--original", str(original), "--revise", str(revise), name]) == 0
    seen = capsys.readouterr()
    assert (seen.out, seen.err) == ("", "")


def test_compare_shows_a_real_revise(tmp_path, capsys):
    """A real docket, pulled through `flows.revise.pull` -- never a
    hand-authored before/after pair, per `CLAUDE.md`'s ruling on this suite."""
    repo = a_small_real_tree(tmp_path)
    pulled = pull(a_docket_over(repo, ["mark.py"]), repo, tmp_path / "r1")
    assert not pulled.refusals

    exit_code = main(["--original", str(repo), "--revise", str(pulled.root)])
    out = capsys.readouterr().out
    assert exit_code == 0
    assert "--- mark.py" in out
    assert "+++ mark.py" in out
    assert "revised by a_docket_over" in out
    # !! HONEST ABOUT THE GAP -- `flows/revise.py`'s `Pulled.set_by` maps no
    # role today (no docket field produces one); this command never receives
    # a `Pulled` at all, so it states the gap rather than printing a blank.
    assert "role not tracked" in out


def test_compare_with_no_paths_compares_only_the_pages_the_revise_holds(
    tmp_path, capsys
):
    """With no paths, compare only the pages the revise holds: a revise holds
    only the pages its docket schedules (Process 117), so a page the docket
    did not write is not the revise's to compare.
    """
    repo = a_small_real_tree(tmp_path)
    assert len(list(repo.glob("*.py"))) > 1, "one page cannot show a page left out"
    pulled = pull(a_docket_over(repo, ["mark.py"]), repo, tmp_path / "r1")
    assert not pulled.refusals

    exit_code = main(["--original", str(repo), "--revise", str(pulled.root)])
    seen = capsys.readouterr()

    assert exit_code == 0
    assert "--- mark.py" in seen.out
    assert seen.err == "", "a page the revise never held is not the revise's to compare"


def test_an_unreadable_root_is_nonzero(tmp_path, capsys):
    repo = a_small_real_tree(tmp_path)
    assert main(["--original", str(tmp_path / "nope"), "--revise", str(repo)]) == 2
    assert "CANNOT READ" in capsys.readouterr().out


def test_an_address_that_disappeared_is_listed(tmp_path, capsys):
    # !! THE COMPREHENSION WALKED `after_rows` ALONE UNTIL 2026-08-28, so an
    # address in the ORIGINAL and GONE from the revise was never listed. This
    # module's docstring promises "one line per address whose row-level text
    # differs between the two roots", and an address that stopped existing
    # differs. ! The unified diff showed the loss; the address list did not.
    repo = a_small_real_tree(tmp_path)
    revise = tmp_path / "r1"
    revise.mkdir()
    for page in repo.glob("*.py"):
        (revise / page.name).write_text(
            page.read_text(encoding="utf-8"), encoding="utf-8", newline=""
        )
    # ! A comment REMOVED from the revise -- the shape a `drop` sets.
    target = revise / "mark.py"
    kept = [
        ln
        for ln in target.read_text(encoding="utf-8").splitlines(True)
        if not ln.lstrip().startswith("# ")
    ]
    target.write_text("".join(kept), encoding="utf-8", newline="")

    # ! THE EXPECTATION COMES FROM THE BINDER, NOT FROM `compare`. Asserting
    # merely that SOME address was printed passed under the old code too --
    # removing comment lines renumbers the places below them, so other
    # addresses change anyway. What only the union can answer is the set that
    # DISAPPEARED, so that set is what is named.
    before = {r.address for r in binder_of(repo).paragraphs}
    after = {r.address for r in binder_of(revise).paragraphs}
    gone = before - after
    assert gone, "the fixture removed no address -- the test would be vacuous"

    assert main(["--original", str(repo), "--revise", str(revise)]) == 0
    out = capsys.readouterr().out
    missing = [address for address in gone if address not in out]
    assert not missing, f"addresses that disappeared were never listed: {missing}"


def test_a_page_that_cannot_be_read_is_named_not_skipped(tmp_path, capsys):
    # !! THE DEFECT THIS PINS: `source_of`'s reason was discarded into `_` and
    # the loop did a bare `continue`, so a page that could not be read produced
    # NO OUTPUT AND EXIT 0 -- which is this command's own success condition
    # above. "nothing changed" and "I could not look" were the same result.
    repo = a_small_real_tree(tmp_path)
    pulled = pull(a_docket_over(repo, ["mark.py"]), repo, tmp_path / "r1")
    # The path is named explicitly: with no paths, only the pages the revise
    # holds are compared (`Process: #117`), and an unlinked page is not one of
    # them. Naming it makes this the case where a caller asks about a page the
    # revise lacks.
    (pulled.root / "mark.py").unlink()

    exit_code = main(["mark.py", "--original", str(repo), "--revise", str(pulled.root)])
    seen = capsys.readouterr()

    # ! Exit stays 0 and STDOUT stays clean: the rule is nonzero when a ROOT is
    # unreadable, and T2.6 requires the DIFF to be empty when nothing was set.
    assert exit_code == 0
    assert "mark.py" not in seen.out
    # ! ...and the page is named on stderr, which is what makes it not a skip.
    assert "NOT COMPARED" in seen.err
    assert "mark.py" in seen.err


def test_a_page_with_no_language_record_is_named_after_its_diff(tmp_path, capsys):
    # An explicit path reaches page admission even when its suffix has no
    # language record; discovery filters unsupported suffixes out.
    repo = a_small_real_tree(tmp_path)
    revise = tmp_path / "r1"
    revise.mkdir()
    (repo / "notes.xyzzy").write_text("before\n", encoding="utf-8", newline="")
    (revise / "notes.xyzzy").write_text("after\n", encoding="utf-8", newline="")

    exit_code = main(["--original", str(repo), "--revise", str(revise), "notes.xyzzy"])
    seen = capsys.readouterr()

    # ! THE DIFF IS STILL PRINTED -- two texts differ and `differences.unified`
    # needs no language. What cannot be done is the ADDRESS comparison, and that
    # is the half that is named.
    assert "--- notes.xyzzy" in seen.out
    assert exit_code == 0
    assert "NOT COMPARED" in seen.err
    assert "addresses not compared" in seen.err


def test_compare_is_a_named_command():
    from comment_review.__main__ import COMMANDS

    assert "compare" in COMMANDS
    assert "taken_in" not in COMMANDS


def test_compare_prints_separate_lines_when_last_line_lacks_newline(tmp_path, capsys):
    original = tmp_path / "original"
    revise = tmp_path / "revise"
    for root, text in ((original, "one\ntwo\nthree"), (revise, "one\ntwo\nTHREE")):
        root.mkdir()
        (root / "m.py").write_bytes(text.encode("utf-8"))

    assert main(["--original", str(original), "--revise", str(revise), "m.py"]) == 0
    out = capsys.readouterr().out
    assert "-three+THREE" not in out
    assert "-three\n\\ No newline at end of file\n+THREE\n" in out


def test_compare_crlf_diff_applies_cleanly_with_git_apply(tmp_path):
    import subprocess
    import sys

    from conftest import ROOT

    original = tmp_path / "original"
    revise = tmp_path / "revise"
    original.mkdir()
    revise.mkdir()
    subprocess.run(["git", "-C", str(original), "init", "-q"], check=True)
    subprocess.run(
        ["git", "-C", str(original), "config", "core.autocrlf", "false"], check=True
    )
    for name, before, after in (
        ("term.py", b"x = 1  # old\r\ny = 2\r\n", b"x = 1  # new\r\ny = 2\r\n"),
        ("noterm.py", b"one\r\ntwo\r\nthree", b"one\r\ntwo\r\nTHREE"),
    ):
        (original / name).write_bytes(before)
        (revise / name).write_bytes(after)
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "src" / "comment-review.py"),
                "compare",
                "--original",
                str(original),
                "--revise",
                str(revise),
                name,
            ],
            capture_output=True,
            check=True,
        )
        # Keep only the unified diff portion before the trailing blank line and
        # address summary, preserving the last diff line's own ending.
        diff_lines: list[bytes] = []
        for raw_line in proc.stdout.splitlines(True):
            if not raw_line.strip():
                break
            diff_lines.append(raw_line)
        diff_bytes = b"".join(diff_lines)
        patch = tmp_path / f"{name}.diff"
        patch.write_bytes(diff_bytes)
        assert b"\r\r\n" not in diff_bytes
        checked = subprocess.run(
            ["git", "-C", str(original), "apply", "--check", "-p0", str(patch)],
            capture_output=True,
        )
        assert checked.returncode == 0, checked.stderr.decode("utf-8", "replace")
        applied = subprocess.run(
            ["git", "-C", str(original), "apply", "-p0", str(patch)],
            capture_output=True,
        )
        assert applied.returncode == 0, applied.stderr.decode("utf-8", "replace")
        assert (original / name).read_bytes() == after
