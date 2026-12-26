"""The `mark` command: one ruling placed on a copy from the console.

! Driven through `main()` and `sys.argv` via `conftest.run_command`, so every
flag is parsed by the command's own argparse. Inputs are real -- a binder
from `a_binder_over`, a copy from the real `seed`, a checkout under
`tmp_path`.

! Where the expectations come from: Roy's rulings of 2026-09-07 --
one invocation per ruling, `@path` for a value that spans lines, `--cite`
repeatable with `--ran` binding to the cite before it, and no bulk pass.
"""

import json

import pytest
from conftest import run_command
from helpers import a_binder_over

from comment_review.commands import mark as command
from comment_review.desk.proof.mark import read_mark
from comment_review.flows.distribute import seed

BASE = "# one\n# two\n# three\n"
PAGE = "x = 1\n# one\n# two\n# three\ny = 2\n"


class _Run:
    """A copy and a checkout on disk. Calling it runs `mark` with the flags
    given and returns `(exit code, stdout)`; `copy()` reads the copy as it
    now stands."""

    def __init__(self, tmp_path, monkeypatch, capsys):
        self.dir = tmp_path
        self._monkeypatch = monkeypatch
        self._capsys = capsys
        (tmp_path / "m.py").write_text(PAGE, encoding="utf-8")
        self.copy_path = tmp_path / "copy.json"
        binder = a_binder_over({"m.py@b1": BASE, "m.py@b5": BASE})
        self.copy_path.write_text(
            json.dumps(seed(binder, "block-context")), encoding="utf-8"
        )

    def __call__(self, *flags: str):
        return run_command(
            self._monkeypatch,
            self._capsys,
            command,
            "--edit-copy",
            str(self.copy_path),
            "--repo",
            str(self.dir),
            *flags,
        )

    def copy(self) -> dict:
        return json.loads(self.copy_path.read_text(encoding="utf-8"))


@pytest.fixture
def run(tmp_path, monkeypatch, capsys) -> _Run:
    return _Run(tmp_path, monkeypatch, capsys)


@pytest.mark.parametrize("withdraw", [False, True])
@pytest.mark.parametrize("reading", [None, [], "incompatible"])
def test_mark_context_refusal_leaves_exact_file_bytes(
    run, monkeypatch, withdraw, reading
):
    from comment_review.flows import fill as flow

    copy = run.copy()
    if reading == "incompatible":
        copy["sheets"][0]["reading"]["reader"] = "another-reader"
    else:
        copy["sheets"][0]["reading"] = reading
    run.copy_path.write_text(json.dumps(copy), encoding="utf-8")
    before = run.copy_path.read_bytes()

    def forbidden(*args):
        pytest.fail("address lookup before context admission")

    monkeypatch.setattr(flow, "_slots_at", forbidden)
    withdrawing = ("--address", "m.py@b1", "--withdraw", "--instruction", "correct")
    flags = withdrawing if withdraw else CORRECT
    if reading == "incompatible":
        # A page identity that will not admit is an input that cannot be read
        # (#401): exit 2 on stderr, never sent back to the role.
        code, printed = run_command(
            monkeypatch,
            run._capsys,
            command,
            "--edit-copy",
            str(run.copy_path),
            "--repo",
            str(run.dir),
            *flags,
            with_stderr=True,
        )
        assert code == command.UNREADABLE, printed
        assert "regather" in printed and "block-context" in printed
    else:
        # A sheet whose reading will not decode is a copy that will not read.
        code, out = run(*flags)
        assert code == command.BROKEN
        assert "regather" in out and "block-context" in out
    assert run.copy_path.read_bytes() == before


CORRECT: tuple[str, ...] = (
    "--address",
    "m.py@b1",
    "--instruction",
    "correct",
    "--false",
    "two",
    "--true",
    "2",
    "--reason",
    "the count moved",
    "--cite",
    "m.py:5",
)


#: What a compacting stage admits -- `decision-log.md Process: #193`, Roy:
#: *"Then they only get to patch, drop, add, the edits"*, and `clean` for a
#: dealt paragraph the role cannot condense without cutting evidence.
ADMITTED = ("patch", "drop", "clean", "query")


class TestAStageAdmitsSomeInstructionsAndNotOthers:
    """A stage's row says what its roles may file, and the copy carries it.

    `mark` refuses the rest as it places, so a role learns the rule from the
    refusal rather than from the fold, three commands later.
    """

    @pytest.fixture
    def dealt(self, tmp_path, monkeypatch, capsys) -> _Run:
        run = _Run(tmp_path, monkeypatch, capsys)
        copy = run.copy()
        run.copy_path.write_text(
            json.dumps({**copy, "stage": "6", "admits": list(ADMITTED)}),
            encoding="utf-8",
        )
        return run

    def test_an_instruction_the_stage_does_not_admit_is_refused_by_name(self, dealt):
        code, out = dealt(*CORRECT)
        assert code == command.BROKEN, out
        assert "correct" in out
        assert "6" in out
        for admitted in ADMITTED:
            assert admitted in out

    def test_nothing_is_placed_by_a_refused_ruling(self, dealt):
        dealt(*CORRECT)
        assert dealt.copy()["sheets"][0]["marks"][0]["instruction"] is None

    def test_an_instruction_it_admits_is_placed(self, dealt):
        code, out = dealt(
            "--address",
            "m.py@b1",
            "--instruction",
            "patch",
            "--from",
            "# one\n# two\n# three",
            "--to",
            "# one and two",
            "--reason",
            "three lines where one says it",
            "--cite",
            "m.py:1",
            "--change",
            "# one and two",
        )
        assert code == command.OK, out
        assert dealt.copy()["sheets"][0]["marks"][0]["instruction"] == "patch"

    def test_a_copy_naming_no_stage_admits_every_instruction(self, run):
        """An ordinary stage's copy carries no `admits`, and the seven
        instructions are what its role may file, as before."""
        code, out = run(*CORRECT)
        assert code == command.OK, out


class TestARulingIsPlaced:
    def test_a_correct_lands_with_its_change_derived_and_its_line_quoted(self, run):
        code, out = run(*CORRECT)
        assert code == command.OK, out
        assert "m.py@b1" in out and "correct" in out
        slot = run.copy()["sheets"][0]["marks"][0]
        assert slot["instruction"] == "correct"
        assert slot["change"] == "# one\n# 2\n# three\n"
        assert slot["sources"] == [{"cite": "m.py:5", "verbatim": "y = 2"}]
        mark, why = read_mark("m.py@b1", slot)
        assert why == [] and mark is not None

    def test_the_other_slot_is_still_null(self, run):
        run(*CORRECT)
        assert run.copy()["sheets"][0]["marks"][1]["instruction"] is None

    def test_a_value_spelled_at_path_is_read_from_that_file(self, run):
        (run.dir / "true.txt").write_text("two and\n# three", encoding="utf-8")
        flags = list(CORRECT)
        flags[flags.index("two")] = "two\n# three"
        flags[flags.index("2")] = "@" + str(run.dir / "true.txt")
        code, out = run(*flags)
        assert code == command.OK, out
        assert (
            run.copy()["sheets"][0]["marks"][0]["change"]
            == "# one\n# two and\n# three\n"
        )

    def test_a_value_spelled_flag_equals_at_path_is_read_from_that_file(self, run):
        """`mark-defects` T23. argparse takes `--true=@f` as it takes `--true
        @f`, but an `@path` was expanded only as a token of its own, so the
        literal path was saved as the clause and inside the derived change --
        measured 2026-09-14, module-context 1 saved eight marks that way and
        `check` passed them."""
        (run.dir / "true.txt").write_text("2", encoding="utf-8")
        flags = list(CORRECT)
        at = flags.index("--true")
        flags[at : at + 2] = ["--true=@" + str(run.dir / "true.txt")]
        code, out = run(*flags)
        assert code == command.OK, out
        slot = run.copy()["sheets"][0]["marks"][0]
        assert slot["claim"]["true"] == "2"
        assert slot["change"] == "# one\n# 2\n# three\n"

    def test_a_flag_equals_at_path_that_cannot_be_read_exits_two(self, run):
        flags = list(CORRECT)
        at = flags.index("--true")
        flags[at : at + 2] = ["--true=@" + str(run.dir / "missing.txt")]
        code, _ = run(*flags)
        assert code == command.UNREADABLE

    @pytest.mark.parametrize(
        ("content", "expected"),
        [
            ("\ufeffhello\r\n", "hello"),
            ("\ufeffhello\n", "hello"),
            ("two\n", "two"),
        ],
    )
    def test_at_path_strips_bom_and_one_trailing_newline(self, run, content, expected):
        """`mark-defects` T59: editor BOM and single trailing newline are stripped."""
        (run.dir / "true.txt").write_bytes(content.encode("utf-8"))
        flags = list(CORRECT)
        flags[flags.index("2")] = "@" + str(run.dir / "true.txt")
        code, out = run(*flags)
        assert code == command.OK, out
        slot = run.copy()["sheets"][0]["marks"][0]
        assert slot["claim"]["true"] == expected
        assert slot["change"] == f"# one\n# {expected}\n# three\n"

    def test_at_path_holding_only_bom_and_newline_strips_to_empty(self, run):
        """`mark-defects` T59: a file holding only UTF-8 BOM + newline reads as ''."""
        (run.dir / "empty.txt").write_bytes("\ufeff\n".encode("utf-8"))
        code, out = run(
            "--address",
            "m.py@b1",
            "--instruction",
            "drop",
            "--drop",
            "# one\n# two\n# three",
            "--change",
            "@" + str(run.dir / "empty.txt"),
            "--reason",
            "whole paragraph is untrue",
            "--cite",
            "m.py:5",
        )
        assert code == command.OK, out
        assert run.copy()["sheets"][0]["marks"][0]["change"] == ""

    def test_at_path_preserves_false_clause_without_trailing_newline(self, run):
        """`mark-defects` T59 (M28): `--false @f.txt` holding 'two\\n' matches 'two'."""
        (run.dir / "false.txt").write_text("two\n", encoding="utf-8")
        flags = list(CORRECT)
        flags[flags.index("two")] = "@" + str(run.dir / "false.txt")
        code, out = run(*flags)
        assert code == command.OK, out
        slot = run.copy()["sheets"][0]["marks"][0]
        assert slot["claim"]["false"] == "two"
        assert slot["change"] == "# one\n# 2\n# three\n"

    @pytest.mark.parametrize(
        ("flag_builder", "prose"),
        [
            (lambda path: ("--change", f"@{path}"), "--leading-dash-prose"),
            (lambda path: (f"--change=@{path}",), "--leading-dash-prose"),
            (lambda path: ("--change", f"@{path}"), "-bullet"),
            (lambda path: (f"--change=@{path}",), "-- leading dash prose"),
        ],
    )
    def test_dash_led_at_path_change_is_read_as_a_value(self, run, flag_builder, prose):
        """`mark-defects` T60: dash-led content in `@path` does not trip argparse."""
        reason_file = run.dir / "reason.txt"
        reason_file.write_text(prose + "\n", encoding="utf-8")
        commented = f"# {prose}"
        change_file = run.dir / "change.txt"
        change_file.write_text(commented + "\n", encoding="utf-8")
        code, out = run(
            "--address",
            "m.py@b1",
            "--instruction",
            "patch",
            "--from",
            "# one\n# two\n# three",
            "--to",
            f"@{change_file}",
            "--reason",
            f"@{reason_file}",
            "--cite",
            "m.py:5",
            *flag_builder(change_file),
        )
        assert code == command.OK, out
        saved = run.copy()["sheets"][0]["marks"][0]
        assert saved["reason"] == prose
        assert saved["claim"]["to"] == commented
        assert saved["change"] == commented

    def test_dash_led_at_path_drop_is_read_as_a_value(
        self, tmp_path, monkeypatch, capsys
    ):
        """`mark-defects` T60: `--drop @file` with '-bullet' is read as a value."""
        (tmp_path / "m.py").write_text("x = 1\n# -bullet\ny = 2\n", encoding="utf-8")
        copy_path = tmp_path / "copy.json"
        binder = a_binder_over({"m.py@b1": "# -bullet"})
        copy_path.write_text(
            json.dumps(seed(binder, "block-context")), encoding="utf-8"
        )
        drop_file = tmp_path / "drop.txt"
        drop_file.write_text("-bullet\n", encoding="utf-8")
        code, out = run_command(
            monkeypatch,
            capsys,
            command,
            "--edit-copy",
            str(copy_path),
            "--repo",
            str(tmp_path),
            "--address",
            "m.py@b1",
            "--instruction",
            "drop",
            "--drop",
            f"@{drop_file}",
            "--reason",
            "bullet is untrue",
            "--cite",
            "m.py:3",
        )
        assert code == command.OK, out
        saved = json.loads(copy_path.read_text(encoding="utf-8"))
        assert saved["sheets"][0]["marks"][0]["claim"]["drop"] == "-bullet"

    def test_dash_led_at_filename_with_dash_content_is_read(self, run, monkeypatch):
        """`mark-defects` T60 (M41): `--true @-x.txt` reads the file as a value."""
        monkeypatch.chdir(run.dir)
        (run.dir / "-x.txt").write_text("-x\n", encoding="utf-8")
        flags = list(CORRECT)
        flags[flags.index("2")] = "@-x.txt"
        code, out = run(*flags)
        assert code == command.OK, out
        slot = run.copy()["sheets"][0]["marks"][0]
        assert slot["claim"]["true"] == "-x"
        assert slot["change"] == "# one\n# -x\n# three\n"

    def test_withdraw_takes_a_placed_mark_back(self, run):
        """`mark-defects` T24, through the command: the slot is handed back as
        it was seeded, and the role places its ruling again."""
        run(*CORRECT)
        code, out = run(
            "--address", "m.py@b1", "--withdraw", "--instruction", "correct"
        )
        assert code == command.OK, out
        assert "m.py@b1" in out and "withdrawn" in out
        assert all(
            mark["address"] != "m.py@b1" for mark in run.copy()["sheets"][0]["marks"]
        )

    def test_withdraw_where_nothing_is_placed_is_refused(self, run):
        code, out = run(
            "--address", "m.py@b1", "--withdraw", "--instruction", "correct"
        )
        assert code == command.BROKEN
        assert "nothing is placed" in out

    def test_withdraw_passes_its_quote_through(self, run):
        run(*CORRECT)
        code, out = run(
            "--address",
            "m.py@b1",
            "--withdraw",
            "--instruction",
            "correct",
            "--quote",
            "not in any mark",
        )
        assert code == command.BROKEN
        assert "'not in any mark'" in out

    def test_withdraw_without_an_instruction_is_a_usage_error(self, run):
        with pytest.raises(SystemExit) as exited:
            run("--address", "m.py@b1", "--withdraw")
        assert exited.value.code == 2

    @pytest.mark.parametrize(
        "placing",
        [("--reason", "why"), ("--false", "two"), ("--cite", "m.py:5")],
    )
    def test_withdraw_with_a_placing_flag_is_a_usage_error(self, run, placing):
        run(*CORRECT)
        before = run.copy()
        with pytest.raises(SystemExit) as exited:
            run(
                "--address",
                "m.py@b1",
                "--withdraw",
                "--instruction",
                "correct",
                *placing,
            )
        assert exited.value.code == 2
        assert run.copy() == before

    def test_ran_binds_to_the_cite_before_it(self, run):
        code, out = run(*CORRECT, "--cite", "m.py:1", "--ran", "rg -n x m.py")
        assert code == command.OK, out
        assert run.copy()["sheets"][0]["marks"][0]["sources"] == [
            {"cite": "m.py:5", "verbatim": "y = 2"},
            {"cite": "m.py:1", "verbatim": "x = 1", "ran": "rg -n x m.py"},
        ]

    def test_a_verbatim_starting_on_the_cited_line_overrides_the_read(self, run):
        code, out = run(*CORRECT, "--verbatim", "= 2")
        assert code == command.OK, out
        assert run.copy()["sheets"][0]["marks"][0]["sources"] == [
            {"cite": "m.py:5", "verbatim": "= 2"}
        ]

    def test_a_verbatim_off_by_two_lines_is_refused(self, run):
        before = run.copy()
        code, out = run(*CORRECT, "--verbatim", "# three")
        assert code == command.BROKEN, out
        assert "does not start on m.py:5" in out
        assert run.copy() == before

    def test_a_path_at_cue_cite_completes_and_verifies(self, run):
        code, out = run(
            "--address",
            "m.py@b1",
            "--instruction",
            "correct",
            "--false",
            "two",
            "--true",
            "2",
            "--reason",
            "citing cue directly",
            "--cite",
            "m.py@b1",
        )
        assert code == command.OK, out
        sources = run.copy()["sheets"][0]["marks"][0]["sources"]
        assert sources == [{"cite": "m.py@b1", "verbatim": "# one\n# two\n# three"}]

    def test_a_verbatim_the_cite_does_not_hold_is_refused(self, run):
        before = run.copy()
        code, out = run(*CORRECT, "--verbatim", "y = 2  # given")
        assert code == command.BROKEN, out
        assert "m.py@b1" in out and "`verbatim`" in out, out
        assert run.copy() == before


#: An `add` at `m.py@b1`, which already holds `BASE` -- so the paragraph as it
#: will read is owed (`decision-log.md Process: #176`).
ADD_OVER_PROSE: tuple[str, ...] = (
    "--address",
    "m.py@b1",
    "--instruction",
    "add",
    "--missing",
    "nothing says why the count is three",
    "--anchor",
    "`three`",
    "--reason",
    "the run of three is unexplained",
    "--cite",
    "m.py:5",
    "--change",
    "# and that is all of them\n",
)


class TestAnAddAndAMoveCarryTheParagraphAsItWillRead:
    """`decision-log.md Process: #175` and `#176`, through the console."""

    def test_an_add_over_prose_reads_stripped_raw_text_from_at_path(self, run):
        reads = "# one\n# two\n# three\n# and that is all of them"
        (run.dir / "reads.txt").write_text(reads + "\n", encoding="utf-8")
        code, out = run(*ADD_OVER_PROSE, "--raw-text", "@" + str(run.dir / "reads.txt"))
        assert code == command.OK, out
        slot = run.copy()["sheets"][0]["marks"][0]
        assert slot["raw_text"] == reads
        assert slot["change"] == "# and that is all of them\n"

    def test_a_raw_text_flag_equals_at_path_reads_stripped_file(self, run):
        reads = "# one\n# two\n# three\n# and that is all of them"
        (run.dir / "reads.txt").write_text(reads + "\n", encoding="utf-8")
        code, out = run(*ADD_OVER_PROSE, "--raw-text=@" + str(run.dir / "reads.txt"))
        assert code == command.OK, out
        assert run.copy()["sheets"][0]["marks"][0]["raw_text"] == reads

    def test_an_add_over_prose_with_no_raw_text_is_refused(self, run):
        before = run.copy()
        code, out = run(*ADD_OVER_PROSE)
        assert code == command.BROKEN
        assert "--raw-text" in out and "m.py@b1" in out
        assert run.copy() == before

    def test_a_move_places_its_snippet_and_its_destination_text(self, run):
        code, out = run(
            "--address",
            "m.py@b1",
            "--instruction",
            "move",
            "--from",
            "m.py@b1",
            "--to",
            "m.py@b2",
            "--change",
            "# two\n",
            "--raw-text",
            "# two\n",
            "--reason",
            "the note belongs beside the code it describes",
            "--cite",
            "m.py:5",
        )
        assert code == command.OK, out
        slot = run.copy()["sheets"][0]["marks"][0]
        assert slot["change"] == "# two\n"
        assert slot["raw_text"] == "# two\n"

    def test_a_move_into_a_code_file_the_run_did_not_gather_is_placed(self, run):
        """The brief's `move` section sends prose that belongs in an ungathered
        code file there, so `mark` must take that destination."""
        (run.dir / "n.py").write_text("v0 = 0\n# four\nv1 = 1\n", encoding="utf-8")
        code, out = run(
            "--address",
            "m.py@b1",
            "--instruction",
            "move",
            "--from",
            "m.py@b1",
            "--to",
            "n.py@b1",
            "--change",
            "# two\n",
            "--raw-text",
            "# four\n# two\n",
            "--reason",
            "the note describes n.py",
            "--cite",
            "m.py:5",
        )
        assert code == command.OK, out
        assert run.copy()["sheets"][0]["marks"][0]["claim"]["to"] == "n.py@b1"


class TestARefusalWritesNothing:
    def test_a_claim_flag_the_row_does_not_carry(self, run):
        before = run.copy()
        code, out = run(*CORRECT, "--drop", "two")
        assert code == command.BROKEN
        assert "--drop" in out and "correct" in out
        assert run.copy() == before

    def test_a_clause_not_in_the_paragraph(self, run):
        before = run.copy()
        flags = list(CORRECT)
        flags[flags.index("two")] = "four"
        code, out = run(*flags)
        assert code == command.BROKEN
        assert "`claim.false`" in out
        assert run.copy() == before

    def test_a_missing_reason_is_named_by_the_parse(self, run):
        flags = [f for f in CORRECT if f not in ("--reason", "the count moved")]
        code, out = run(*flags)
        assert code == command.BROKEN
        assert "reason" in out

    def test_ran_before_any_cite_is_a_usage_error(self, run):
        with pytest.raises(SystemExit) as raised:
            run("--address", "m.py@b1", "--instruction", "correct", "--ran", "rg")
        assert raised.value.code == 2

    def test_a_copy_that_is_not_json_exits_two(self, tmp_path, monkeypatch, capsys):
        path = tmp_path / "copy.json"
        path.write_text("not json", encoding="utf-8")
        code, out = run_command(
            monkeypatch,
            capsys,
            command,
            "--edit-copy",
            str(path),
            *CORRECT,
            with_stderr=True,
        )
        assert code == command.UNREADABLE
        assert out

    def test_an_at_path_that_cannot_be_read_exits_two(self, run):
        flags = list(CORRECT)
        flags[flags.index("2")] = "@" + str(run.dir / "missing.txt")
        code, _ = run(*flags)
        assert code == command.UNREADABLE


def test_mark_is_in_COMMANDS():
    from comment_review.__main__ import COMMANDS

    assert "mark" in COMMANDS


def test_mark_value_fields_exclude_non_prose_flags():
    for name in ("edit_copy", "address", "shape", "to", "repo"):
        assert name not in command._VALUE_FIELDS


def test_mark_expands_to_at_path_on_patch_but_not_on_move(
    tmp_path, monkeypatch, capsys
):
    repo = tmp_path / "repo"
    repo.mkdir()
    src = repo / "m.py"
    src.write_text("x = 1\n# old note\ny = 2\n", encoding="utf-8")
    binder = a_binder_over({"m.py@b1": "# old note"})
    copy_path = tmp_path / "copy.json"
    save_json = json.dumps(seed(binder, "block-context"))
    copy_path.write_text(save_json, encoding="utf-8")

    to_file = tmp_path / "to.txt"
    to_file.write_text("new note\n", encoding="utf-8")
    code, out = run_command(
        monkeypatch,
        capsys,
        command,
        "--edit-copy",
        str(copy_path),
        "--repo",
        str(repo),
        "--address",
        "m.py@b1",
        "--instruction",
        "patch",
        "--from",
        "old note",
        "--to",
        f"@{to_file}",
        "--reason",
        "reword",
        "--cite",
        "m.py:2",
    )
    assert code == command.OK, out
    slot = json.loads(copy_path.read_text(encoding="utf-8"))["sheets"][0]["marks"][0]
    assert slot["claim"]["to"] == "new note"

    # On `move`, `--to` is a destination locator and must NOT expand `@path`.
    move_copy = tmp_path / "move_copy.json"
    move_copy.write_text(save_json, encoding="utf-8")
    missing_dest = tmp_path / "no-such-dest.txt"
    monkeypatch.setattr(
        "sys.argv",
        [
            "mark",
            "--edit-copy",
            str(move_copy),
            "--repo",
            str(repo),
            "--address",
            "m.py@b1",
            "--instruction",
            "move",
            "--from",
            "# old note",
            "--to",
            f"@{missing_dest}",
            "--change",
            "# old note",
            "--raw-text",
            "# old note",
            "--reason",
            "relocate",
            "--cite",
            "m.py:2",
        ],
    )
    code = command.main()
    got = capsys.readouterr()
    assert code == command.BROKEN, (got.out, got.err)
    assert got.err == ""
    assert repr(f"@{missing_dest}") in got.out


def test_mark_without_repo_resolves_cite_from_copy_read_from(
    tmp_path, monkeypatch, capsys
):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "m.py").write_text(PAGE, encoding="utf-8")
    binder = a_binder_over({"m.py@b1": BASE})
    copy = seed(binder, "block-context")
    copy["read_from"] = {"root": str(repo)}
    copy_path = tmp_path / "copies" / "copy.json"
    copy_path.parent.mkdir()
    copy_path.write_text(json.dumps(copy), encoding="utf-8")
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.chdir(outside)

    code, out = run_command(
        monkeypatch,
        capsys,
        command,
        "--edit-copy",
        str(copy_path),
        "--address",
        "m.py@b1",
        "--instruction",
        "patch",
        "--from",
        "# one\n# two\n# three",
        "--to",
        "# one and two",
        "--reason",
        "shorter",
        "--cite",
        "m.py:5",
    )
    assert code == command.OK, out
    saved = json.loads(copy_path.read_text(encoding="utf-8"))
    assert saved["sheets"][0]["marks"][0]["sources"] == [
        {"cite": "m.py:5", "verbatim": "y = 2"}
    ]
