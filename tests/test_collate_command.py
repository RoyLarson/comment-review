"""The `collate` command's exit codes and its report.

! It runs `main()` in-process with a built argv, not a subprocess -- the same
way the rest of this suite asks a question it can ask directly.
"""

import json

import pytest
from conftest import run_command
from helpers import (
    MISSPELLINGS,
    _keeping_only,
    a_binder_over,
    a_clean,
    a_correct,
    a_correct_setting,
    a_drop,
    a_jacket_naming,
    a_misspelled_address,
    a_move,
    a_patch,
    a_query,
    a_real_binder_over,
    agreed,
    an_add,
    changes_of,
    contested,
    copies_over,
    entries_of,
    merged,
)

from comment_review.commands import collate as command
from comment_review.commands import report
from comment_review.desk import report as events
from comment_review.desk.proof.answer import Question
from comment_review.desk.proof.mark import Shape
from comment_review.desk.proof.state import State
from comment_review.flows.proof_io import load_proof

BASE = "# one\n# two\n# three\n"


@pytest.mark.parametrize("target", ["copy", "binder", "received"])
def test_loaded_initial_context_refusal_preserves_files(
    tmp_path, monkeypatch, capsys, target
):
    binder = a_real_binder_over(tmp_path / "repo", {"m.py@b1": BASE})
    binder_wire = binder.serialize()
    received_wire = binder.serialize()
    copy = copies_over(binder, {"block-context": {"m.py@b1": a_clean("m.py@b1")}})[0]
    container = {"copy": copy, "binder": binder_wire, "received": received_wire}[target]
    pages = container["sheets" if target == "copy" else "pages"]
    pages[0]["reading"]["reader"] = "another-reader"
    inputs = {"binder": binder_wire, "received": received_wire, "copy": copy}
    for name, value in inputs.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(value), encoding="utf-8")
    outputs = [tmp_path / f"{name}.json" for name in ("proof", "batch")]
    for path in outputs:
        path.write_bytes(b"existing state")
    before = {path: path.read_bytes() for path in tmp_path.glob("*.json")}
    monkeypatch.setattr(
        "sys.argv",
        [
            "collate",
            *a_jacket_naming(
                tmp_path / "binder.json",
                [tmp_path / "copy.json"],
                received=[tmp_path / "received.json"],
            ),
            "--proof-out",
            str(outputs[0]),
            "--batch-out",
            str(outputs[1]),
        ],
    )

    def forbidden(*args, **kwargs):
        pytest.fail("loaded stale context reached address-dependent work")

    monkeypatch.setattr("comment_review.flows.verify.verify_report", forbidden)
    monkeypatch.setattr("comment_review.flows.verify._required_places", forbidden)
    code = command.main()
    printed = capsys.readouterr()
    assert code in (report.BROKEN, report.UNREADABLE)
    assert "regather" in printed.out + printed.err
    assert "m.py" in printed.out + printed.err
    assert {path: path.read_bytes() for path in before} == before


def run(
    tmp_path,
    marks_by_role,
    monkeypatch,
    capsys,
    *extra,
    on_copy=None,
    places=None,
    appended=(),
    with_stderr=False,
    topology="",
):
    """`collate` over one page's copies. `on_copy` is laid over each copy as
    it is written, which is how a role hand-edits one before returning it.
    `places` is the page's paragraphs by address, one at `m.py@b1` unless a
    case names more. `appended` entries are added to each copy's first sheet,
    as a role adds a mark at a place it was not handed a slot for.
    `with_stderr` returns stderr after stdout, for a refusal printed there.
    `topology` is the jacket's rows, for `a_jacket_naming`."""
    binder = a_real_binder_over(tmp_path / "repo", places or {"m.py@b1": BASE})
    copies = copies_over(binder, marks_by_role)
    for copy in copies:
        copy["sheets"][0]["marks"].extend(appended)
    binder_path = tmp_path / "binder.json"
    binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
    paths = []
    for i, copy in enumerate(copies):
        path = tmp_path / f"copy{i}.json"
        path.write_text(json.dumps({**copy, **(on_copy or {})}), encoding="utf-8")
        paths.append(path)
    return run_command(
        monkeypatch,
        capsys,
        command,
        *a_jacket_naming(binder_path, paths, topology=topology),
        "--proof-out",
        str(tmp_path / "proof.json"),
        *extra,
        with_stderr=with_stderr,
    )


TWO_ROLES = (
    '[[stage]]\nname = "4c"\nkind = "editorial"\n'
    '  [[stage.dispatch]]\n  role = "block-context"\n'
    '  [[stage.dispatch]]\n  role = "function-context"\n'
)


class TestADecidedPlaceNamesWhatStands:
    """An unruled decided place prints what stands there: `original` where its
    text is the base, otherwise the roles holding the text."""

    def test_a_change_two_roles_read_names_its_roles_not_the_original(
        self, tmp_path, monkeypatch, capsys
    ):
        code, out = run(tmp_path, agreed("m.py@b1"), monkeypatch, capsys)
        assert code == report.OK, out
        assert "decided m.py@b1: block-context, function-context" in out
        assert "decided m.py@b1: original" not in out

    def test_an_untouched_place_names_the_original(self, tmp_path, monkeypatch, capsys):
        code, out = run(
            tmp_path,
            {
                "block-context": {"m.py@b1": a_clean("m.py@b1")},
                "function-context": {"m.py@b1": a_clean("m.py@b1")},
            },
            monkeypatch,
            capsys,
        )
        assert code == report.OK, out
        assert "decided m.py@b1: original" in out


class TestAChangeOnlyItsProposerReadGoesToTheChief:
    """`decision-log.md Process: #385`: at a stage one role reads, that role's
    change is carried to the copy chief, owed to no role, and the round exits
    for the chief's ruling with no batch written."""

    @pytest.mark.parametrize(
        "mark",
        (
            a_drop("m.py@b1", "two"),
            a_patch("m.py@b1", "two", "2", "# one\n# 2\n# three\n"),
        ),
        ids=("drop", "patch"),
    )
    def test_a_lone_change_is_carried_and_named_for_the_chief(
        self, tmp_path, monkeypatch, capsys, mark
    ):
        batch = tmp_path / "batch1.json"
        code, out = run(
            tmp_path,
            {"block-context": {"m.py@b1": mark}},
            monkeypatch,
            capsys,
            "--batch-out",
            str(batch),
        )
        assert code == report.REREADS, out
        assert "composed m.py@b1: copy-chief (composition)" in out
        assert "decided m.py@b1" not in out
        assert not batch.exists()

    def test_a_lone_move_is_open_and_named_for_the_chief(
        self, tmp_path, monkeypatch, capsys
    ):
        code, out = run(
            tmp_path,
            {
                "block-context": {
                    "m.py@b1": a_move(
                        "m.py@b1",
                        "m.py@b2",
                        change="# two\n",
                        reads="# four\n# five\n# six\n# two\n",
                    ),
                    "m.py@b2": a_clean("m.py@b2"),
                }
            },
            monkeypatch,
            capsys,
            places={"m.py@b1": BASE, "m.py@b2": "# four\n# five\n# six\n"},
        )
        assert code == report.REREADS, out
        assert "open m.py@b1 -> m.py@b2: copy-chief (placement)" in out


class TestTheDroppedList:
    """`decision-log.md Process: #163` and `#177`: the list reaches the chief
    under its own heading in the report, carries no exit code of its own, and
    settles the place it is about.

    ! It is the `correct` row's `notes` rule now, reported as an `Advised`
    event rather than as a fourth list beside the fold's own. The heading and the
    sentence a reader sees are the ones `#163` landed.

    Both roles propose the one text, so the place is decided by the roles and
    the note is the only thing left for the chief."""

    DROPPING = {
        role: {"m.py@b1": a_correct_setting("m.py@b1", "two", "# one\n# TWO\n")}
        for role in ("block-context", "function-context")
    }

    def test_a_run_whose_only_finding_is_the_list_exits_as_it_did(
        self, tmp_path, monkeypatch, capsys
    ):
        code, out = run(tmp_path, self.DROPPING, monkeypatch, capsys)
        assert code == 0, out
        assert "for the chief -- advisory notes:" in out
        assert (
            "block-context m.py@b1: its change drops 'three', which its claim never"
            " names" in out
        )

    def test_the_place_still_settles_and_the_proof_is_written(
        self, tmp_path, monkeypatch, capsys
    ):
        """A note is not a refusal: the round commits over it."""
        code, out = run(tmp_path, self.DROPPING, monkeypatch, capsys)
        assert code == report.OK, out
        assert "decided m.py@b1: block-context, function-context" in out
        proof = json.loads((tmp_path / "proof.json").read_text(encoding="utf-8"))
        assert any(
            p["address"] == "m.py@b1" and p["text"].strip() == "# one\n# TWO"
            for p in proof["places"]
        )

    def test_the_heading_is_absent_where_nothing_is_advised(
        self, tmp_path, monkeypatch, capsys
    ):
        _code, out = run(
            tmp_path,
            {"block-context": {"m.py@b1": a_clean("m.py@b1")}},
            monkeypatch,
            capsys,
        )
        assert report.FOR_THE_CHIEF not in out


class TestStageCoverage:
    """P26: a dispatch the topology named that returned no copy is reported.

    The fold is a Unit of Work, so the report routes back to the role and the
    round rolls back: a stage that is short a dispatch has not been folded.
    """

    def test_a_dispatch_that_returned_nothing_is_named_and_nothing_folds(
        self, tmp_path, monkeypatch, capsys
    ):
        binder = a_real_binder_over(tmp_path / "repo", {"m.py@b1": BASE})
        (copy,) = copies_over(
            binder, {"block-context": {"m.py@b1": a_correct("m.py@b1")}}
        )
        binder_path = tmp_path / "binder.json"
        binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
        copy_path = tmp_path / "copy0.json"
        copy_path.write_text(json.dumps(copy), encoding="utf-8")
        flags = a_jacket_naming(
            binder_path, [copy_path, tmp_path / "copy1.json"], topology=TWO_ROLES
        )
        proof = tmp_path / "proof.json"
        monkeypatch.setattr("sys.argv", ["collate", *flags, "--proof-out", str(proof)])
        code = command.main()
        out = capsys.readouterr().out
        assert code == report.NOT_RETURNED, out
        assert f"not returned {tmp_path / 'copy1.json'}: function-context" in out
        assert not proof.exists()

    def test_every_dispatch_returned_is_no_report(self, tmp_path, monkeypatch, capsys):
        code, out = run(
            tmp_path,
            # ! The two agree, so the fold settles and nothing else is reported.
            {
                "block-context": {"m.py@b1": a_correct("m.py@b1")},
                "function-context": {"m.py@b1": a_correct("m.py@b1")},
            },
            monkeypatch,
            capsys,
            topology=TWO_ROLES,
        )
        assert code == 0, out
        assert "dispatches" not in out

    def test_a_stage_the_topology_lacks_is_refused_by_name(
        self, tmp_path, monkeypatch, capsys
    ):
        binder = a_real_binder_over(tmp_path / "repo", {"m.py@b1": BASE})
        (copy,) = copies_over(
            binder, {"block-context": {"m.py@b1": a_correct("m.py@b1")}}
        )
        binder_path = tmp_path / "binder.json"
        binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
        copy_path = tmp_path / "copy0.json"
        copy_path.write_text(json.dumps(copy), encoding="utf-8")
        flags = a_jacket_naming(binder_path, [copy_path], stage="4a")
        flags[flags.index("--stage") + 1] = "4c"
        argv = ["collate", *flags, "--proof-out", str(tmp_path / "proof.json")]
        monkeypatch.setattr("sys.argv", argv)
        code = command.main()
        printed = capsys.readouterr()
        assert code == report.UNREADABLE
        assert "stage '4c' is not a row of the topology" in printed.out + printed.err


#: A compacting stage's row over the same page: dealt the `b` places over two
#: lines, admitting the edit instructions -- `decision-log.md Process: #193`.
COMPACTING = (
    '[[stage]]\nname = "4c"\nkind = "editorial"\n'
    'cap = 2\nseries = ["b"]\nadmits = ["patch", "drop", "add", "clean"]\n'
    '  [[stage.dispatch]]\n  role = "block-context"\n'
)


class TestWhatTheStageAdmits:
    """The row is what a mark is held to, and the copy is not where that is
    decided (`decision-log.md Process: #193`).

    `mark` and `check` read the copy's own `admits`, which is the field a role
    can edit; this is the door the fold opens behind, where the copies are
    already in hand together with the row they were dealt under.
    """

    def test_a_copy_that_widened_its_own_admits_is_BROKEN_by_name(
        self, tmp_path, monkeypatch, capsys
    ):
        code, out = run(
            tmp_path,
            {"block-context": {"m.py@b1": a_correct("m.py@b1")}},
            monkeypatch,
            capsys,
            topology=COMPACTING,
            on_copy={"stage": "4c", "admits": ["patch", "correct"]},
        )
        assert code == report.BROKEN, out
        assert "stage 4c admits patch, drop, add, clean, and not correct" in out
        assert "block-context (the copy):" in out
        assert not (tmp_path / "proof.json").exists()


class TestExitCodes:
    def test_everything_resolved_exits_zero(self, tmp_path, monkeypatch, capsys):
        code, _out = run(tmp_path, agreed("m.py@b1"), monkeypatch, capsys)
        assert code == 0

    def test_a_composition_exits_three(self, tmp_path, monkeypatch, capsys):
        code, out = run(
            tmp_path,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting(
                        "m.py@b1", "one", "# 1\n# two\n# three"
                    )
                },
                "function-context": {
                    "m.py@b1": a_correct_setting(
                        "m.py@b1", "three", "# one\n# two\n# 3"
                    )
                },
            },
            monkeypatch,
            capsys,
        )
        assert code == 3, out
        assert "composed m.py@b1" in out

    def test_an_escalation_exits_four(self, tmp_path, monkeypatch, capsys):
        code, _out = run(
            tmp_path,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting("m.py@b1", "two", "# a\n")
                },
                "function-context": {
                    "m.py@b1": a_correct_setting("m.py@b1", "two", "# b\n")
                },
            },
            monkeypatch,
            capsys,
        )
        assert code == 4

    def test_escalation_beats_composition_when_both_are_present(
        self, tmp_path, monkeypatch, capsys
    ):
        """Proves the order `main` checks, not just its result: the escalation
        branch of `_code_for` sits before the composition branch, so a run
        holding both reports 4, never 3.

        !! Driven through the real fold, not a hand-built event list -- a
        stage can produce both at once, on two different addresses of one
        page: at `m.py@b1` two `correct` marks replace the same clause with
        different text, which composes into nothing and contests; at
        `m.py@b2` two `correct` marks touch clauses the other left alone,
        which composes.
        """
        binder = a_real_binder_over(
            tmp_path / "repo", {"m.py@b1": BASE, "m.py@b2": "# four\n# five\n# six"}
        )
        copies = copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting("m.py@b1", "two", "# a\n"),
                    "m.py@b2": a_correct_setting(
                        "m.py@b2", "four", "# 4\n# five\n# six"
                    ),
                },
                "function-context": {
                    "m.py@b1": a_correct_setting("m.py@b1", "two", "# b\n"),
                    "m.py@b2": a_correct_setting(
                        "m.py@b2", "six", "# four\n# five\n# 6"
                    ),
                },
            },
        )
        binder_path = tmp_path / "binder.json"
        binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
        paths = []
        for i, copy in enumerate(copies):
            path = tmp_path / f"copy{i}.json"
            path.write_text(json.dumps(copy), encoding="utf-8")
            paths.append(path)
        argv = [
            "collate",
            *a_jacket_naming(binder_path, paths),
            "--proof-out",
            str(tmp_path / "proof.json"),
        ]
        monkeypatch.setattr("sys.argv", argv)
        code = command.main()
        out = capsys.readouterr().out
        # ! Both outcomes reached, so a failure of this precondition (rather
        # than of the order itself) is distinguishable from the real claim.
        assert "contested m.py@b1" in out
        assert "composed m.py@b2" in out
        assert code == 4

    def test_a_broken_mark_exits_one(self, tmp_path, monkeypatch, capsys):
        repo = tmp_path / "repo"
        binder = a_real_binder_over(repo, {"m.py@b1": BASE})
        copies = copies_over(
            binder, {"block-context": {"m.py@b1": a_correct("m.py@b1")}}
        )
        copies[0]["sheets"][0]["marks"][0]["claim"] = {}
        binder_path = tmp_path / "binder.json"
        binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
        copy_path = tmp_path / "copy.json"
        copy_path.write_text(json.dumps(copies[0]), encoding="utf-8")
        monkeypatch.setattr(
            "sys.argv",
            [
                "collate",
                *a_jacket_naming(binder_path, [copy_path], root=repo),
                "--proof-out",
                str(tmp_path / "proof.json"),
            ],
        )
        assert command.main() == 1

    def test_a_copy_with_no_role_exits_one_naming_the_reason(
        self, tmp_path, monkeypatch, capsys
    ):
        """The CLI's answer to a copy that names no role: exit 1, say so,
        write nothing.

        !! The door moved twice and this test did not. It was written against
        `desk.collator.UnnamedRole`, raised by `places()` inside `collate` --
        `problems_in` also reported a missing `role`, but nothing branched on
        that before the proof was assembled and folded, so a role-less copy reached
        `places()` and the raise aborted `collate` before it could return a
        a report at all. Then `P21` made the envelope parse report it as a
        `Problem` first, and `P42` deleted `UnnamedRole` outright. ! What the
        test asserts -- the exit code, the reason on the reader's screen, and
        no proof on disk -- is the same claim through all three, which is
        why it is a CLI test and not a test of whichever door is current.
        """
        binder = a_binder_over({"m.py@b1": BASE})
        copies = copies_over(
            binder, {"block-context": {"m.py@b1": a_correct("m.py@b1")}}
        )
        del copies[0]["role"]
        binder_path = tmp_path / "binder.json"
        binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
        copy_path = tmp_path / "copy.json"
        copy_path.write_text(json.dumps(copies[0]), encoding="utf-8")
        monkeypatch.setattr(
            "sys.argv",
            [
                "collate",
                *a_jacket_naming(binder_path, [copy_path]),
                "--proof-out",
                str(tmp_path / "proof.json"),
            ],
        )
        code = command.main()
        out = capsys.readouterr()
        assert code == 1
        # !! It moved from stderr to stdout on 2026-08-31, and the exit code did
        # not. The envelope parse reports a copy with no `role` as a `Problem`
        # rather than letting a raise carry it -- `P21`, `decision-log.md
        # Process: #57`. A refusal that raises empties the report for every
        # other role, which is what the report path fixes.
        assert "role" in out.out.lower()
        assert not (tmp_path / "proof.json").exists()

    def test_single_copy_from_a_different_tree_is_refused(
        self, tmp_path, monkeypatch, capsys
    ):
        code, out = run(
            tmp_path,
            {"block-context": {"m.py@b1": a_clean("m.py@b1")}},
            monkeypatch,
            capsys,
            on_copy={"read_from": {"root": "somewhere/else"}},
        )
        assert code == report.BROKEN, out
        assert "different gathered trees" in out
        assert "somewhere/else" in out
        assert not (tmp_path / "proof.json").exists()

    def test_mismatched_roots_exit_one_naming_the_reason(
        self, tmp_path, monkeypatch, capsys
    ):
        """`decision-log.md Process: #178`: two copies gathered from different
        trees share no address space, so the handler refuses the round.

        Each copy is compared with the binder, and the reason routes to
        the role that owes it, on stdout, like every other finding."""
        repo = tmp_path / "repo"
        binder = a_real_binder_over(repo, {"m.py@b1": BASE})
        copies = copies_over(
            binder,
            {
                "block-context": {"m.py@b1": a_correct("m.py@b1")},
                "function-context": {"m.py@b1": a_correct("m.py@b1", 2)},
            },
        )
        copies[1]["read_from"] = {"root": "somewhere/else"}
        binder_path = tmp_path / "binder.json"
        binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
        paths = []
        for i, copy in enumerate(copies):
            path = tmp_path / f"copy{i}.json"
            path.write_text(json.dumps(copy), encoding="utf-8")
            paths.append(path)
        argv = [
            "collate",
            *a_jacket_naming(binder_path, paths, root=repo),
            "--proof-out",
            str(tmp_path / "proof.json"),
        ]
        monkeypatch.setattr("sys.argv", argv)
        code = command.main()
        out = capsys.readouterr().out
        assert code == report.BROKEN
        assert "somewhere/else" in out
        assert "function-context (the copy):" in out
        assert not (tmp_path / "proof.json").exists()

    def test_every_copys_findings_are_printed_not_just_the_first(
        self, tmp_path, monkeypatch, capsys
    ):
        """Every role's findings are printed, by running the real CLI: one
        role's refusal must not block routing for every other role, so the
        errors stack and each can be fixed or sent back to the role that owes
        it. Two broken marks, one per role: each role must read its own line.
        """
        repo = tmp_path / "repo"
        binder = a_real_binder_over(repo, {"m.py@b1": BASE})
        copies = copies_over(
            binder,
            {
                "block-context": {"m.py@b1": a_correct("m.py@b1")},
                "function-context": {"m.py@b1": a_correct("m.py@b1", 2)},
            },
        )
        for copy in copies:
            copy["sheets"][0]["marks"][0]["claim"] = {}
        binder_path = tmp_path / "binder.json"
        binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
        paths = []
        for i, copy in enumerate(copies):
            path = tmp_path / f"copy{i}.json"
            path.write_text(json.dumps(copy), encoding="utf-8")
            paths.append(path)
        argv = [
            "collate",
            *a_jacket_naming(binder_path, paths, root=repo),
            "--proof-out",
            str(tmp_path / "proof.json"),
        ]
        monkeypatch.setattr("sys.argv", argv)
        code = command.main()
        out = capsys.readouterr()
        assert code == 1
        assert "block-context m.py@b1:" in out.out
        assert "function-context m.py@b1:" in out.out
        assert not (tmp_path / "proof.json").exists()

    def test_a_copy_missing_read_from_exits_one_not_a_traceback(
        self, tmp_path, monkeypatch, capsys
    ):
        """A copy with no `read_from` is refused by the envelope parse
        (`EditCopy.deserialize`) and reported on stdout with exit 1 -- a raise
        is not a refusal, so no traceback escapes `main`.
        """
        binder = a_binder_over({"m.py@b1": BASE})
        copies = copies_over(
            binder, {"block-context": {"m.py@b1": a_correct("m.py@b1")}}
        )
        del copies[0]["read_from"]
        binder_path = tmp_path / "binder.json"
        binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
        copy_path = tmp_path / "copy.json"
        copy_path.write_text(json.dumps(copies[0]), encoding="utf-8")
        monkeypatch.setattr(
            "sys.argv",
            [
                "collate",
                *a_jacket_naming(binder_path, [copy_path]),
                "--proof-out",
                str(tmp_path / "proof.json"),
            ],
        )
        code = command.main()
        out = capsys.readouterr()
        assert code == 1
        assert "read_from" in out.out
        assert not (tmp_path / "proof.json").exists()

    def test_a_short_shard_is_named_and_refuses_the_round(
        self, tmp_path, monkeypatch, capsys
    ):
        """A role whose copy does not carry every address it was handed is
        named by the addresses it is missing, and the round rolls back.

        !! It exited 6 and wrote the chief until the fold became a unit of
        work, on `Process: #63` -- a missing answer routes and does not void
        the round. The routing is unchanged: the line still names the role and
        every address it owes. What changed is that a fold commits every place
        or none, so the places that did come back are not settled over a
        question nobody answered.
        """
        root = tmp_path / "repo"
        binder = a_real_binder_over(root, {"m.py@b1": BASE, "m.py@b5": BASE})
        copies = copies_over(
            binder, {"block-context": {"m.py@b1": a_correct("m.py@b1")}}
        )
        short = _keeping_only(copies[0], ["m.py@b1"])
        binder_path = tmp_path / "binder.json"
        binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
        copy_path = tmp_path / "copy.json"
        copy_path.write_text(json.dumps(short), encoding="utf-8")
        out_path = tmp_path / "proof.json"
        monkeypatch.setattr(
            "sys.argv",
            [
                "collate",
                *a_jacket_naming(binder_path, [copy_path], root=root),
                "--proof-out",
                str(out_path),
            ],
        )
        code = command.main()
        out = capsys.readouterr().out
        assert code == report.BROKEN
        assert "missing m.py@b5" in out
        assert not out_path.exists()

    def test_an_address_less_entry_names_its_page_rather_than_the_whole_copy(
        self, tmp_path, monkeypatch, capsys
    ):
        """`(the copy)` means one thing, and meant two until 2026-09-01.

        !! Measured: a bare string in `marks` printed `block-context (the copy):
        this mark: a mark must be an object`. That rendering means *this finding
        is about the whole document* -- a missing `role`, a bad `read_from`, a
        short shard -- and here it meant *we cannot tell you where*. Two facts,
        one label, and the one that needed a locator had none.

        ! The coverage line is the other meaning and stays, which is what makes
        this a distinction rather than a rename: both appear in this run.
        """
        repo = tmp_path / "repo"
        binder = a_real_binder_over(repo, {"m.py@b1": BASE, "m.py@b5": BASE})
        copies = copies_over(binder, {"block-context": {"m.py@b1": a_clean("m.py@b1")}})
        copies[0]["sheets"][0]["marks"][0] = "not an object"
        binder_path = tmp_path / "binder.json"
        binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
        copy_path = tmp_path / "copy.json"
        copy_path.write_text(json.dumps(copies[0]), encoding="utf-8")
        monkeypatch.setattr(
            "sys.argv",
            [
                "collate",
                *a_jacket_naming(binder_path, [copy_path], root=repo),
                "--proof-out",
                str(tmp_path / "proof.json"),
            ],
        )
        command.main()
        out = capsys.readouterr().out
        assert "m.py mark 1: " in out, "the entry names the page it sits on"
        assert "(the copy): this mark" not in out
        assert "(the copy): a mark must be an object" not in out

    def test_a_place_handed_to_a_role_and_not_ruled_on_is_named_and_refuses(
        self, tmp_path, monkeypatch, capsys
    ):
        """!! Measured 2026-09-01, and it exited `OK`. A role that keeps every
        slot and fills one is complete by every check the command ran:
        `_coverage_problems` asks whether the copy came back with the binder's
        addresses, and an untouched slot still carries its address. So over a
        three-place binder with `module-context` ruling one, `got.problems` and
        `got.coverage` were both empty, a successful output was written, and stdout
        said `0 places resolved` -- **which is also what an all-`clean` round
        prints**. Nothing separated *everyone read it and had nothing to say*
        from *a role skipped two thirds of its work*.

        ! The old fold's `unruled` held the answer the whole time: it computed
        `{'module-context': ['m.py@b5', 'm.py@b7']}` and this command threw it
        away. That is why the fix is a report and a code, not a new check.

        ! It took `COVERAGE` until the fold became a unit of work, and takes
        `BROKEN` now: a place nobody ruled on is a question the fold cannot
        answer, so it refuses the round rather than settling the rest around
        it. The line a task agent reads is word for word the one it was.
        """
        root = tmp_path / "repo"
        binder = a_real_binder_over(root, {"m.py@b1": BASE, "m.py@b5": BASE})
        # ! One role, one ruling, every slot kept -- the shape `_keeping_only`
        # cannot make, since that helper removes the entry and this case needs
        # it present and unfilled.
        copies = copies_over(binder, {"block-context": {"m.py@b1": a_clean("m.py@b1")}})
        binder_path = tmp_path / "binder.json"
        binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
        copy_path = tmp_path / "copy.json"
        copy_path.write_text(json.dumps(copies[0]), encoding="utf-8")
        out_path = tmp_path / "proof.json"
        monkeypatch.setattr(
            "sys.argv",
            [
                "collate",
                *a_jacket_naming(binder_path, [copy_path], root=root),
                "--proof-out",
                str(out_path),
            ],
        )
        code = command.main()
        out = capsys.readouterr().out
        assert code == report.BROKEN
        assert code != report.OK, "a silently short round used to exit 0"
        # ! The address and the role, so the task agent can send it back.
        assert "block-context m.py@b5: handed to this role and not ruled on" in out
        # ! And the place that *was* ruled on is not named -- a report that
        # listed every address would be a list nobody reads.
        assert "m.py@b1: handed to this role" not in out
        assert not out_path.exists()

    def test_an_unruled_place_refuses_a_round_that_would_have_escalated(
        self, tmp_path, monkeypatch, capsys
    ):
        """`decision-log.md Process: #112`, `collate-command-defects` T21.

        Two roles correct `m.py@b1` to different texts, which would contest,
        and function-context leaves `m.py@b5` as it was handed, an unruled
        place. A place nobody ruled on is found before the fold opens, so the
        round rolls back and the contest is never reached: there is no round
        to carry it forward into.

        !! It exited `CARRIED_AND_UNRULED` (7) until the fold became a unit of
        work, which is what `Process: #112` asked for while a round could
        settle around a place a role still owed. It cannot now.
        """
        root = tmp_path / "repo"
        binder = a_real_binder_over(root, {"m.py@b1": BASE, "m.py@b5": BASE})
        copies = copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting("m.py@b1", "two", "# a\n"),
                    "m.py@b5": a_clean("m.py@b5"),
                },
                "function-context": {
                    "m.py@b1": a_correct_setting("m.py@b1", "two", "# b\n"),
                },
            },
        )
        binder_path = tmp_path / "binder.json"
        binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
        paths = []
        for i, copy in enumerate(copies):
            path = tmp_path / f"copy{i}.json"
            path.write_text(json.dumps(copy), encoding="utf-8")
            paths.append(path)
        argv = [
            "collate",
            *a_jacket_naming(binder_path, paths),
            "--proof-out",
            str(tmp_path / "proof.json"),
        ]
        monkeypatch.setattr("sys.argv", argv)
        code = command.main()
        out = capsys.readouterr().out
        assert "function-context m.py@b5: handed to this role and not ruled on" in out
        assert code != report.ESCALATIONS, out
        assert code == report.BROKEN
        assert "contested m.py@b1" not in out
        assert not (tmp_path / "proof.json").exists()

    def test_an_unreadable_input_exits_two(self, tmp_path, monkeypatch, capsys):
        monkeypatch.setattr(
            "sys.argv",
            [
                "collate",
                "--jacket",
                str(tmp_path / "nowhere.json"),
                "--stage",
                "4c",
                "--proof-out",
                str(tmp_path / "proof.json"),
            ],
        )
        assert command.main() == 2


class TestTheReport:
    def test_a_carried_forward_place_is_NAMED_not_counted(
        self, tmp_path, monkeypatch, capsys
    ):
        """`A-T2`: a run that settles 4 of 10 must say what became of the other
        6 rather than dropping them silently."""
        _code, out = run(
            tmp_path,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting("m.py@b1", "two", "# a\n")
                },
                "function-context": {
                    "m.py@b1": a_correct_setting("m.py@b1", "two", "# b\n")
                },
            },
            monkeypatch,
            capsys,
        )
        assert "m.py@b1" in out
        assert "block-context" in out
        assert "function-context" in out

    def test_a_resolved_run_says_so_and_names_nothing(
        self, tmp_path, monkeypatch, capsys
    ):
        _code, out = run(
            tmp_path,
            {"block-context": {"m.py@b1": a_clean("m.py@b1")}},
            monkeypatch,
            capsys,
        )
        assert "escalation" not in out.lower() or "0 escalation" in out.lower()

    def test_a_rolled_back_round_names_its_refusal_and_settles_nothing(
        self, tmp_path, monkeypatch, capsys
    ):
        """A rollback commits nothing, so no place is reported as standing.

        `m.py@b1` would settle on its own; the add at `m.py@b2` drops a word
        of the paragraph already there, which its row refuses at the fold.
        """
        dropping = an_add("m.py@b2", reads="# one\n# three\n")
        code, out = run(
            tmp_path,
            {"block-context": {"m.py@b1": a_clean("m.py@b1"), "m.py@b2": dropping}},
            monkeypatch,
            capsys,
            places={"m.py@b1": BASE, "m.py@b2": BASE},
        )
        assert code == report.BROKEN, out
        assert "block-context m.py@b2: the text does not keep 'two'" in out
        assert "decided" not in out

    def test_a_rolled_back_round_prints_its_refusals_and_nothing_else(
        self, tmp_path, monkeypatch, capsys
    ):
        """A rollback writes neither a proof nor a batch, so a
        settled and a contested place are not reported: each line would say
        something happens that does not.

        The same copies with the refused place ruled `clean` instead commit
        and print both, which is what shows the rollback withheld them.
        """
        places = {address: BASE for address in ("m.py@b1", "m.py@b2", "m.py@b3")}
        places["m.py@b4"] = BASE

        def marks(at_b4: dict) -> dict:
            return merged(
                contested("m.py@b2", one="# a\n", other="# b\n"),
                {
                    "block-context": {
                        "m.py@b1": a_clean("m.py@b1"),
                        "m.py@b3": a_clean("m.py@b3"),
                        "m.py@b4": at_b4,
                    },
                    "function-context": {
                        address: a_clean(address)
                        for address in ("m.py@b1", "m.py@b3", "m.py@b4")
                    },
                },
            )

        committed = tmp_path / "committed"
        code, out = run(
            committed,
            marks(a_clean("m.py@b4")),
            monkeypatch,
            capsys,
            places=places,
        )
        assert code == report.ESCALATIONS, out
        assert "decided m.py@b1: original" in out
        assert "contested m.py@b2" in out
        assert report.FOR_THE_CHIEF in out

        dropping = an_add("m.py@b4", reads="# one\n# three\n")
        code, out = run(tmp_path, marks(dropping), monkeypatch, capsys, places=places)
        assert code == report.BROKEN, out
        assert out.splitlines() == [
            "block-context m.py@b4: the text does not keep 'two'"
        ]
        assert not (tmp_path / "proof.json").exists()


@pytest.mark.parametrize("kind", MISSPELLINGS)
def test_an_address_spelled_otherwise_than_printed_rolls_the_round_back(
    tmp_path, monkeypatch, capsys, kind
):
    """Each misspelling is refused by name and no proof is written:
    the case slip reached the docket as a second page, and the bare cue filed
    a place with no base and no readers."""
    places, marks, appended, named = a_misspelled_address(kind)
    code, out = run(
        tmp_path,
        {"block-context": marks},
        monkeypatch,
        capsys,
        places=places,
        appended=appended,
    )
    assert code == report.BROKEN, out
    assert named in out, out
    assert not (tmp_path / "proof.json").exists()


class TestTheGateSeesIt:
    def test_collate_is_in_COMMANDS(self):
        from comment_review.__main__ import COMMANDS

        assert "collate" in COMMANDS


class TestTheStateBetweenTurnsOnDisk:
    """`P3` of `docs/plans/0.2.4-the-turn-as-commands.md`: `--proof-out` writes
    the master proof as `Process: #87`'s state between turns, `--batch-out` the
    first turn's batch -- and only when a place is carried forward."""

    #: Two roles proposing one text, so the place is decided at the first fold.
    ONE = {
        role: {"m.py@b1": a_correct("m.py@b1")}
        for role in ("block-context", "function-context")
    }
    CONTESTED = {
        "block-context": {"m.py@b1": a_correct_setting("m.py@b1", "two", "# a\n")},
        "function-context": {"m.py@b1": a_correct_setting("m.py@b1", "two", "# b\n")},
    }

    def test_proof_out_writes_a_proof_the_container_reads_back(
        self, tmp_path, monkeypatch, capsys
    ):
        proof_path = tmp_path / "proof.json"
        code, out = run(
            tmp_path, self.ONE, monkeypatch, capsys, "--proof-out", str(proof_path)
        )
        assert code == report.OK, out
        # ! The summary counts the places by what they came to. A bare place
        # count says nothing a reader can act on, which is what it said for
        # one commit.
        assert "1 places -- 1 decided, 0 carried forward, 0 to come" in out
        proof, why = load_proof(proof_path)
        assert why == []
        assert proof is not None
        assert [p.address for p in proof.places] == ["m.py@b1"]
        (place,) = proof.places
        assert place.state is State.AGREED
        assert place.text is not None

    def test_the_proof_carries_the_copies_as_they_stand(
        self, tmp_path, monkeypatch, capsys
    ):
        """So `turn` can mutate and re-fold them: the role's own mark is on the
        proof's copy, not a derived summary of it."""
        proof_path = tmp_path / "proof.json"
        run(
            tmp_path,
            self.CONTESTED,
            monkeypatch,
            capsys,
            "--proof-out",
            str(proof_path),
        )
        proof, why = load_proof(proof_path)
        assert proof is not None, why
        assert [c.role for c in proof.edit_copies] == list(self.CONTESTED)
        changes = {c.role: changes_of(entries_of(c)) for c in proof.edit_copies}
        assert changes == {"block-context": ["# a\n"], "function-context": ["# b\n"]}

    def test_batch_out_is_written_when_a_place_is_carried_forward(
        self, tmp_path, monkeypatch, capsys
    ):
        batch_path = tmp_path / "batch1.json"
        code, out = run(
            tmp_path,
            self.CONTESTED,
            monkeypatch,
            capsys,
            "--batch-out",
            str(batch_path),
        )
        assert code == report.ESCALATIONS, out
        batch = json.loads(batch_path.read_text(encoding="utf-8"))
        assert sorted(batch) == ["block-context", "function-context"]
        for slots in batch.values():
            (slot,) = slots
            assert slot["address"] == "m.py@b1"
            assert slot["question"] == str(Question.ESCALATION)
            # ! Every side on every slot, so a role reads the text it is being
            # asked about beside its own.
            assert slot["sides"] == {
                "block-context": "# a\n",
                "function-context": "# b\n",
            }

    def test_batch_out_writes_nothing_when_nothing_is_carried_forward(
        self, tmp_path, monkeypatch, capsys
    ):
        batch_path = tmp_path / "batch1.json"
        code, out = run(
            tmp_path, self.ONE, monkeypatch, capsys, "--batch-out", str(batch_path)
        )
        assert code == report.OK, out
        assert not batch_path.exists()


class TestAHumanQuestion:
    """`decision-log.md Process: #197` and `#198`: a human question stops the
    stage before the fold, and `--human` is the answers file it is read from."""

    ASKED = {
        "block-context": {"m.py@b1": a_query("m.py@b1", Shape.HUMAN_REVIEW_NECESSARY)}
    }

    def test_a_human_query_exits_asks_the_human_and_writes_nothing(
        self, tmp_path, monkeypatch, capsys
    ):
        def must_not_fold(*args, **kwargs):
            pytest.fail("a human query reached Fold")

        monkeypatch.setattr("comment_review.flows.bus.Fold", must_not_fold)
        proof_path = tmp_path / "proof.json"
        batch_path = tmp_path / "batch.json"
        code, out = run(
            tmp_path,
            self.ASKED,
            monkeypatch,
            capsys,
            "--proof-out",
            str(proof_path),
            "--batch-out",
            str(batch_path),
        )
        assert code == report.ASKS_THE_HUMAN, out
        assert "asks the human m.py@b1: block-context -- " in out
        assert not proof_path.exists()
        assert not batch_path.exists()

    def test_a_human_file_that_is_not_toml_is_unreadable(
        self, tmp_path, monkeypatch, capsys
    ):
        """Review Focus 3."""
        human = tmp_path / "human.toml"
        human.write_text("[[answer]\nrole = ", encoding="utf-8")
        code, out = run(
            tmp_path,
            self.ASKED,
            monkeypatch,
            capsys,
            "--human",
            str(human),
            with_stderr=True,
        )
        assert code == report.UNREADABLE, out
        assert f"{human}: not TOML" in out
        assert not (tmp_path / "proof.json").exists()

    def test_a_human_file_answering_one_question_twice_is_unreadable(
        self, tmp_path, monkeypatch, capsys
    ):
        section = (
            '[[question]]\nrole = "block-context"\nat = "m.py@b1"\n'
            'question = "q"\nanswer = "yes"\n'
        )
        human = tmp_path / "human.toml"
        human.write_text(section + section, encoding="utf-8")
        code, out = run(
            tmp_path,
            self.ASKED,
            monkeypatch,
            capsys,
            "--human",
            str(human),
            with_stderr=True,
        )
        assert code == report.UNREADABLE, out
        assert f"{human}: question 2 answers block-context at m.py@b1 'q'" in out
        assert not (tmp_path / "proof.json").exists()

    def test_a_human_file_that_is_missing_is_unreadable_and_named_once(
        self, tmp_path, monkeypatch, capsys
    ):
        code, out = run(
            tmp_path,
            self.ASKED,
            monkeypatch,
            capsys,
            "--human",
            str(tmp_path / "missing.toml"),
            with_stderr=True,
        )
        assert code == report.UNREADABLE, out
        assert out.count("missing.toml") == 1, out
        assert not (tmp_path / "proof.json").exists()


def test_rollback_preserves_grouped_refusals_and_human_questions():
    refused = events.Refused("block-context", "m.py@b1", ("first", "second"))
    question = events.AsksTheHuman("function-context", "m.py@b2", "which?")
    out = events.rollback([refused, question])
    assert out == [refused, question, events.RolledBack()]
    assert report.code_for(out) == report.BROKEN
    assert report.code_for(events.rollback([question])) == report.ASKS_THE_HUMAN


def test_a_human_question_prints_what_to_do_and_exits_asks_the_human():
    from comment_review.commands.report import (
        ASKS_THE_HUMAN,
        BROKEN,
        code_for,
        lines,
    )

    open_ = events.AsksTheHuman("block-context", "m.py@b1", "Is it true?")
    done = events.AsksTheHuman("block-context", "m.py@b1", "Is it true?", "Yes.")
    assert lines(open_) == [
        "asks the human m.py@b1: block-context -- Is it true?; ask it, record the"
        " answer in the answers file, and send it back to block-context"
    ]
    assert lines(done) == [
        "answered by the human m.py@b1: block-context -- Yes.; block-context"
        " replaces this query with its mark or answer"
    ]
    assert code_for([open_, events.RolledBack()]) == ASKS_THE_HUMAN
    refused = events.Refused("module-context", "m.py@b1", ("bad",))
    assert code_for([refused, open_, events.RolledBack()]) == BROKEN


def test_an_undecided_move_prints_one_line_and_sets_the_exit_code():
    from comment_review.commands.report import (
        ESCALATIONS,
        REREADS,
        code_for,
        lines,
    )
    from comment_review.desk.proof.move import Placement

    opened = events.PlacementCarried("m.py@b1", "m.py@b5", Placement.OPEN, ("b",))
    contested = events.PlacementCarried(
        "m.py@b1", "m.py@b5", Placement.CONTESTED, ("a", "b")
    )
    assert lines(opened) == ["open m.py@b1 -> m.py@b5: b (placement)"]
    assert code_for([opened, events.Committed()]) == REREADS
    assert code_for([contested, events.Committed()]) == ESCALATIONS


class TestAnFOwnershipMoveAsksTheHuman:
    """An `ownership-context` move touching an `f` place pauses for human
    approval; in-place `f` edits and non-`ownership-context` `f` moves exit
    `BROKEN`."""

    MARKS = {"ownership-context": {"m.py@b1": a_clean("m.py@b1")}}

    @staticmethod
    def _move() -> dict:
        return a_move(
            "m.py@b1",
            "m.py@f0",
            change="# one",
            reads="# one\n",
        )

    @classmethod
    def _asked_digest(cls) -> str:
        import hashlib

        move = cls._move()
        text = f"{move['change']}\0{move['raw_text']}"
        return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]

    def _human(self, tmp_path, at, digest, *, approved=True, note="yes"):
        flag = "true" if approved else "false"
        human = tmp_path / "human.toml"
        human.write_text(
            f'[[matter_approval]]\nrole = "ownership-context"\nat = "{at}"\n'
            f'action = "move -> m.py@f0"\ndigest = "{digest}"\n'
            f'approved = {flag}\nnote = "{note}"\n',
            encoding="utf-8",
        )
        return str(human)

    def test_an_ownership_move_into_f0_pauses_for_the_human(
        self, tmp_path, monkeypatch, capsys
    ):
        marks = {"ownership-context": {"m.py@b1": self._move()}}
        code, out = run(tmp_path, marks, monkeypatch, capsys)
        assert code == report.ASKS_THE_HUMAN, out
        assert "m.py@f0" in out
        assert "send it back to" not in out
        assert not (tmp_path / "proof.json").exists()

    def test_an_answer_to_another_question_does_not_approve_the_move(
        self, tmp_path, monkeypatch, capsys
    ):
        marks = {"ownership-context": {"m.py@b1": self._move()}}
        human = tmp_path / "human.toml"
        human.write_text(
            '[[question]]\nrole = "ownership-context"\nat = "m.py@b1"\n'
            'question = "Is the licence current?"\nanswer = "yes"\n',
            encoding="utf-8",
        )
        code, out = run(
            tmp_path,
            marks,
            monkeypatch,
            capsys,
            "--human",
            str(human),
        )
        assert code == report.ASKS_THE_HUMAN, out
        assert "asks matter approval" in out

    def test_an_approved_ownership_move_into_f0_is_not_asked_again(
        self, tmp_path, monkeypatch, capsys
    ):
        marks = {"ownership-context": {"m.py@b1": self._move()}}
        code, out = run(
            tmp_path,
            marks,
            monkeypatch,
            capsys,
            "--human",
            self._human(tmp_path, "m.py@b1", self._asked_digest()),
        )
        assert code != report.ASKS_THE_HUMAN, out
        assert "asks matter approval" not in out

    def test_a_declined_ownership_move_into_f0_exits_broken(
        self, tmp_path, monkeypatch, capsys
    ):
        marks = {"ownership-context": {"m.py@b1": self._move()}}
        code, out = run(
            tmp_path,
            marks,
            monkeypatch,
            capsys,
            "--human",
            self._human(
                tmp_path, "m.py@b1", self._asked_digest(), approved=False, note="no"
            ),
        )
        assert code == report.BROKEN, out
        assert "the human declined this matter change ('no') -- withdraw it" in out

    def test_an_in_place_add_at_f0_exits_broken(self, tmp_path, monkeypatch, capsys):
        mark = an_add("m.py@f0")
        mark["raw_text"] = mark["change"]
        code, out = run(
            tmp_path,
            self.MARKS,
            monkeypatch,
            capsys,
            appended=[mark],
        )
        assert code == report.BROKEN, out
        assert "f place" in out


def test_sharded_collate_deals_per_shard_batches_and_turn_joins_them(
    tmp_path, monkeypatch, capsys
):
    from comment_review.commands import check as check_command
    from comment_review.commands import diff_mark as diff_mark_command
    from comment_review.commands import turn as turn_command

    root = tmp_path / "repo"
    places = {"a.py@b1": BASE, "b.py@b1": BASE}
    binder = a_real_binder_over(root, places)
    sharded_topology = (
        '[[stage]]\nname = "4c"\nkind = "editorial"\n'
        '  [[stage.dispatch]]\n  role = "block-context"\n  paths = ["a.py"]\n'
        '  [[stage.dispatch]]\n  role = "block-context"\n  paths = ["b.py"]\n'
        '  [[stage.dispatch]]\n  role = "function-context"\n'
    )
    shard_a = copies_over(
        binder,
        {"block-context": {"a.py@b1": a_correct_setting("a.py@b1", "two", "# a\n")}},
    )[0]
    shard_a["sheets"] = [s for s in shard_a["sheets"] if s["path"] == "a.py"]
    shard_b = copies_over(
        binder,
        {"block-context": {"b.py@b1": a_correct_setting("b.py@b1", "two", "# b\n")}},
    )[0]
    shard_b["sheets"] = [s for s in shard_b["sheets"] if s["path"] == "b.py"]
    func = copies_over(
        binder,
        {
            "function-context": {
                "a.py@b1": a_correct_setting("a.py@b1", "two", "# fa\n"),
                "b.py@b1": a_correct_setting("b.py@b1", "two", "# fb\n"),
            }
        },
    )[0]
    binder_a = {
        **binder.serialize(),
        "pages": [p for p in binder.serialize()["pages"] if p["path"] == "a.py"],
    }
    binder_b = {
        **binder.serialize(),
        "pages": [p for p in binder.serialize()["pages"] if p["path"] == "b.py"],
    }
    binder_path = tmp_path / "binder.json"
    binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
    recv_a = tmp_path / "recv_a.json"
    recv_b = tmp_path / "recv_b.json"
    recv_a.write_text(json.dumps(binder_a), encoding="utf-8")
    recv_b.write_text(json.dumps(binder_b), encoding="utf-8")
    copy_a = tmp_path / "copy_a.json"
    copy_b = tmp_path / "copy_b.json"
    copy_f = tmp_path / "copy_f.json"
    copy_a.write_text(json.dumps(shard_a), encoding="utf-8")
    copy_b.write_text(json.dumps(shard_b), encoding="utf-8")
    copy_f.write_text(json.dumps(func), encoding="utf-8")
    flags = a_jacket_naming(
        binder_path,
        [copy_a, copy_b, copy_f],
        received=[recv_a, recv_b, binder_path],
        topology=sharded_topology,
        root=root,
    )
    proof_path = tmp_path / "proof0.json"
    batch_path = tmp_path / "batch1.json"
    code, out = run_command(
        monkeypatch,
        capsys,
        command,
        *flags,
        "--proof-out",
        str(proof_path),
        "--batch-out",
        str(batch_path),
    )
    assert code == report.ESCALATIONS, out
    shard1_batch = tmp_path / "batch1_block-context_1.json"
    shard2_batch = tmp_path / "batch1_block-context_2.json"
    assert batch_path.exists()
    assert shard1_batch.exists()
    assert shard2_batch.exists()
    assert not (tmp_path / "batch1_function-context_1.json").exists()
    assert f"{shard1_batch}: turn 1's shard 1/2 for block-context -- 1 slot(s)" in out
    assert f"{shard2_batch}: turn 1's shard 2/2 for block-context -- 1 slot(s)" in out

    ans1 = tmp_path / "ans_b1.json"
    ans2 = tmp_path / "ans_b2.json"
    ans_f = tmp_path / "ans_f.json"
    for sent, ans, role, addr, instr in (
        (shard1_batch, ans1, "block-context", "a.py@b1", "hold"),
        (shard2_batch, ans2, "block-context", "b.py@b1", "hold"),
        (batch_path, ans_f, "function-context", "a.py@b1", "agree"),
        (batch_path, ans_f, "function-context", "b.py@b1", "agree"),
    ):
        extra = ["--side", "block-context"] if instr == "agree" else []
        c, o = run_command(
            monkeypatch,
            capsys,
            diff_mark_command,
            "--sent",
            str(sent),
            "--answers",
            str(ans),
            "--role",
            role,
            "--address",
            addr,
            "--instruction",
            instr,
            *extra,
            "--reason",
            "settled",
        )
        assert c == report.OK, o
    for sent, ans, role in (
        (shard1_batch, ans1, "block-context"),
        (shard2_batch, ans2, "block-context"),
    ):
        c, o = run_command(
            monkeypatch,
            capsys,
            check_command,
            "--answers",
            str(ans),
            "--sent",
            str(sent),
            "--role",
            role,
            "--repo",
            str(root),
        )
        assert c == report.OK, o

    code, out = run_command(
        monkeypatch,
        capsys,
        turn_command,
        "--proof",
        str(proof_path),
        "--answers",
        f"block-context={ans1}",
        "--answers",
        f"block-context={ans2}",
        "--answers",
        f"function-context={ans_f}",
        "--proof-out",
        str(tmp_path / "proof1.json"),
    )
    assert code == report.OK, out
