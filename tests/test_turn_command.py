"""The `turn` command: one turn from the console, over what `collate` wrote.

! DRIVEN THROUGH `main()` AND `sys.argv`, the way `conftest.run_command` does,
and over the REAL chain: `collate --proof-out --batch-out` deals the hand, the
answers are the sent slots with their fields filled, and `turn` folds them.
`P4` of `docs/plans/0.2.4-the-turn-as-commands.md`.

! THE PROOF IS WHAT THE TURN READS. It carries the places the last fold
decided, so what a role owes, and what its answer is read against, come off
the proof rather than off the batch -- the batch is what the answers were
written on, and `answer` below reads it for that.
"""

import json

import pytest
from conftest import run_command
from helpers import (
    BASE,
    DOS,
    HAND_ROLES,
    TYPOS,
    agreed,
    answer,
    contested,
    deal,
    merged,
    patched,
    place_on,
    proof_at,
    turn,
)

# ! THE EXIT CODES ARE `commands.report`'s, and this reads them there. The
# commands that fold through the Unit of Work exit the same codes, so a test
# naming them anywhere else would be asserting a second copy of the contract.
from comment_review.commands import report
from comment_review.commands import turn as turn_command

ROLES = HAND_ROLES

#: The source a `correct` answer owes: the fixture page's first comment line.
CITED = [{"cite": "m.py:2", "verbatim": "# one"}]


@pytest.mark.parametrize("fault", ["missing", "contradictory", "installed"])
def test_saved_context_refusal_preserves_turn_artifacts(
    tmp_path, monkeypatch, capsys, fault
):
    deal(tmp_path, monkeypatch, capsys, contested("m.py@b1"))
    spec = answer(
        tmp_path, 1, "block-context", "m.py@b1", instruction="hold", reason="stands"
    )
    proof_path = tmp_path / "proof0.json"
    wire = json.loads(proof_path.read_text(encoding="utf-8"))
    if fault == "missing":
        wire.pop("page_readings")
    elif fault == "contradictory":
        wire["edit_copies"][0]["sheets"][0]["reading"]["reader"] = "another-reader"
    else:
        from conftest import install_another_reader

        install_another_reader(monkeypatch)
    proof_path.write_text(json.dumps(wire), encoding="utf-8")
    (tmp_path / "proof1.json").write_bytes(b"previous proof")
    (tmp_path / "batch2.json").write_bytes(b"previous batch")
    before = {path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()}

    def forbidden(*args, **kwargs):
        pytest.fail("refused metadata reached address work")

    monkeypatch.setattr("comment_review.flows.bus._places_on", forbidden)
    code, out = turn(tmp_path, monkeypatch, capsys, 1, spec)
    assert code == report.UNREADABLE, out
    assert {
        path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()
    } == before


class TestOneTurn:
    def test_two_corrects_that_converge_settle_the_place_and_exit_OK(
        self, tmp_path, monkeypatch, capsys
    ):
        assert deal(tmp_path, monkeypatch, capsys, contested("m.py@b1")) == 4
        code, out = turn(
            tmp_path,
            monkeypatch,
            capsys,
            1,
            answer(
                tmp_path,
                1,
                "block-context",
                "m.py@b1",
                instruction="correct",
                reason="met",
                sources=CITED,
                change=DOS,
            ),
            answer(
                tmp_path,
                1,
                "function-context",
                "m.py@b1",
                instruction="hold",
                reason="stands",
            ),
        )
        assert code == report.OK, out
        place = place_on(proof_at(tmp_path, 1), "m.py@b1")
        assert place["state"] == "agreed"
        assert place["text"] == DOS
        assert not (tmp_path / "batch2.json").exists()

    def test_each_roles_answer_lands_on_the_place_it_answered(
        self, tmp_path, monkeypatch, capsys
    ):
        """The place is the record: a turn writes each role's answer onto it
        under the turn's own number, and the next fold derives the place from
        that record."""
        deal(tmp_path, monkeypatch, capsys, contested("m.py@b1"))
        turn(
            tmp_path,
            monkeypatch,
            capsys,
            1,
            answer(
                tmp_path,
                1,
                "block-context",
                "m.py@b1",
                instruction="correct",
                reason="met",
                sources=CITED,
                change=DOS,
            ),
            answer(
                tmp_path,
                1,
                "function-context",
                "m.py@b1",
                instruction="hold",
                reason="stands",
            ),
        )
        answers = place_on(proof_at(tmp_path, 1), "m.py@b1")["answers"]
        assert sorted(answers) == ["1"]
        assert sorted(answers["1"]) == list(ROLES)
        assert answers["1"]["block-context"]["instruction"] == "correct"

    def test_two_holds_stay_contested_and_the_next_batch_is_written(
        self, tmp_path, monkeypatch, capsys
    ):
        deal(tmp_path, monkeypatch, capsys, contested("m.py@b1"))
        code, out = turn(
            tmp_path,
            monkeypatch,
            capsys,
            1,
            answer(
                tmp_path,
                1,
                "block-context",
                "m.py@b1",
                instruction="hold",
                reason="mine",
            ),
            answer(
                tmp_path,
                1,
                "function-context",
                "m.py@b1",
                instruction="hold",
                reason="mine",
            ),
        )
        assert code == report.ESCALATIONS, out
        assert "contested m.py@b1" in out
        assert place_on(proof_at(tmp_path, 1), "m.py@b1")["state"] == "contested"
        batch2 = json.loads((tmp_path / "batch2.json").read_text(encoding="utf-8"))
        assert sorted(batch2) == list(ROLES)

    def test_the_turn_number_counts_the_answers_already_on_the_places(
        self, tmp_path, monkeypatch, capsys
    ):
        deal(tmp_path, monkeypatch, capsys, contested("m.py@b1"))
        turn(
            tmp_path,
            monkeypatch,
            capsys,
            1,
            answer(
                tmp_path,
                1,
                "block-context",
                "m.py@b1",
                instruction="hold",
                reason="mine",
            ),
            answer(
                tmp_path,
                1,
                "function-context",
                "m.py@b1",
                instruction="hold",
                reason="mine",
            ),
        )
        code, out = turn(
            tmp_path,
            monkeypatch,
            capsys,
            2,
            answer(
                tmp_path,
                2,
                "block-context",
                "m.py@b1",
                instruction="correct",
                reason="met",
                sources=CITED,
                change=DOS,
            ),
            answer(
                tmp_path,
                2,
                "function-context",
                "m.py@b1",
                instruction="hold",
                reason="stands",
            ),
        )
        assert code == report.OK, out
        assert "after turn 2" in out
        place = place_on(proof_at(tmp_path, 2), "m.py@b1")
        assert sorted(place["answers"]) == ["1", "2"]
        assert place["text"] == DOS


class TestOnceDecidedAlwaysDecided:
    def test_a_place_the_first_fold_decided_still_reads_the_same_after_a_turn(
        self, tmp_path, monkeypatch, capsys
    ):
        """`Process: #91`, across two processes. The place is the record, so a
        place the first fold decided is derived again from the same marks and
        comes to the same text -- it is in no batch and no turn touches it."""
        texts = {"m.py@b1": BASE, "m.py@b2": "# four\n# five\n# six\n"}
        cinco = "# four\n# cinco\n# six\n"
        by_role = merged(
            agreed("m.py@b1"),
            contested("m.py@b2", "five", "# four\n# FIVE\n# six\n", cinco),
        )
        assert deal(tmp_path, monkeypatch, capsys, by_role, texts) == 4
        before = place_on(proof_at(tmp_path, 0), "m.py@b1")
        assert before["state"] == "agreed"
        batch1 = json.loads((tmp_path / "batch1.json").read_text(encoding="utf-8"))
        assert all(
            slot["address"] == "m.py@b2" for slots in batch1.values() for slot in slots
        )
        code, out = turn(
            tmp_path,
            monkeypatch,
            capsys,
            1,
            answer(
                tmp_path,
                1,
                "block-context",
                "m.py@b2",
                instruction="correct",
                reason="met",
                sources=CITED,
                change=cinco,
            ),
            answer(
                tmp_path,
                1,
                "function-context",
                "m.py@b2",
                instruction="hold",
                reason="stands",
            ),
        )
        assert code == report.OK, out
        after = proof_at(tmp_path, 1)
        assert place_on(after, "m.py@b1") == before
        assert place_on(after, "m.py@b2")["text"] == cinco


class TestRefusals:
    def test_an_unreadable_answer_is_BROKEN_and_nothing_is_written(
        self, tmp_path, monkeypatch, capsys
    ):
        deal(tmp_path, monkeypatch, capsys, contested("m.py@b1"))
        code, out = turn(
            tmp_path,
            monkeypatch,
            capsys,
            1,
            answer(
                tmp_path,
                1,
                "block-context",
                "m.py@b1",
                instruction="banana",
                reason="x",
            ),
            answer(
                tmp_path,
                1,
                "function-context",
                "m.py@b1",
                instruction="hold",
                reason="stands",
            ),
        )
        assert code == report.BROKEN, out
        assert "block-context m.py@b1" in out
        assert not (tmp_path / "proof1.json").exists()
        assert not (tmp_path / "batch2.json").exists()

    def test_an_unanswered_slot_is_BROKEN_and_nothing_is_written(
        self, tmp_path, monkeypatch, capsys
    ):
        """An answer nobody wrote is not a withdrawal (`Process: #22`), so the
        round is void rather than folded past: the proof would otherwise carry
        a place decided without the ruling its own record says is owed."""
        deal(tmp_path, monkeypatch, capsys, contested("m.py@b1"))
        code, out = turn(
            tmp_path,
            monkeypatch,
            capsys,
            1,
            answer(
                tmp_path,
                1,
                "function-context",
                "m.py@b1",
                instruction="hold",
                reason="stands",
            ),
        )
        assert code == report.BROKEN, out
        assert "block-context m.py@b1: unanswered" in out
        assert not (tmp_path / "proof1.json").exists()

    def test_a_slot_left_unanswered_beside_an_answered_one_is_BROKEN(
        self, tmp_path, monkeypatch, capsys
    ):
        """Both roles answer at `m.py@b1` and function-context leaves
        `m.py@b2`, a place it was put to, unanswered."""
        texts = {"m.py@b1": BASE, "m.py@b2": "# four\n# five\n# six\n"}
        by_role = merged(
            contested("m.py@b1"),
            contested("m.py@b2", "five", "# four\n# FIVE\n# six\n", "# four\n# 5\n"),
        )
        assert deal(tmp_path, monkeypatch, capsys, by_role, texts) == 4
        batch = json.loads((tmp_path / "batch1.json").read_text(encoding="utf-8"))
        held = [
            {**slot, "instruction": "hold", "reason": "mine"}
            for slot in batch["block-context"]
        ]
        assert sorted(s["address"] for s in held) == ["m.py@b1", "m.py@b2"]
        block = tmp_path / "answers1_block-context.json"
        block.write_text(json.dumps({"block-context": held}), encoding="utf-8")
        code, out = turn(
            tmp_path,
            monkeypatch,
            capsys,
            1,
            f"block-context={block}",
            answer(
                tmp_path,
                1,
                "function-context",
                "m.py@b1",
                instruction="hold",
                reason="mine",
            ),
        )
        assert code == report.BROKEN, out
        assert "function-context m.py@b2: unanswered" in out
        assert not (tmp_path / "proof1.json").exists()

    def test_a_proof_that_is_not_one_is_UNREADABLE(self, tmp_path, monkeypatch, capsys):
        deal(tmp_path, monkeypatch, capsys, contested("m.py@b1"))
        code, _out = turn(
            tmp_path,
            monkeypatch,
            capsys,
            1,
            answer(
                tmp_path, 1, "block-context", "m.py@b1", instruction="hold", reason="x"
            ),
            proof=str(tmp_path / "binder.json"),
        )
        assert code == report.UNREADABLE

    def test_answers_without_a_role_is_UNREADABLE(self, tmp_path, monkeypatch, capsys):
        deal(tmp_path, monkeypatch, capsys, contested("m.py@b1"))
        # ! A bare path where `ROLE=PATH` is owed.
        code, _out = turn(tmp_path, monkeypatch, capsys, 1, str(tmp_path / "nope.json"))
        assert code == report.UNREADABLE

    @pytest.mark.parametrize(
        "body",
        [
            [{"address": "m.py@b1", "instruction": "hold", "reason": "mine"}],
            {"address": "m.py@b1", "instruction": "hold", "reason": "mine"},
            {"function-context": []},
        ],
        ids=("bare-list", "lone-object", "wrong-role"),
    )
    def test_non_strict_answer_envelope_is_refused(
        self, tmp_path, monkeypatch, capsys, body
    ):
        deal(tmp_path, monkeypatch, capsys, contested("m.py@b1"))
        bad = tmp_path / "bad.json"
        bad.write_text(json.dumps(body), encoding="utf-8")
        code, out = turn(
            tmp_path,
            monkeypatch,
            capsys,
            1,
            f"block-context={bad}",
            answer(
                tmp_path,
                1,
                "function-context",
                "m.py@b1",
                instruction="hold",
                reason="mine",
            ),
        )
        assert code == report.BROKEN, out
        assert "block-context" in out
        assert "unanswered" not in out
        assert not (tmp_path / "proof1.json").exists()

    def test_repeated_answers_for_one_role_join_and_refuse_overlap(
        self, tmp_path, monkeypatch, capsys
    ):
        texts = {"m.py@b1": BASE, "m.py@b2": "# four\n# five\n# six\n"}
        by_role = merged(
            contested("m.py@b1"),
            contested("m.py@b2", "five", "# four\n# FIVE\n# six\n", "# four\n# 5\n"),
        )
        assert deal(tmp_path, monkeypatch, capsys, by_role, texts) == 4
        batch = json.loads((tmp_path / "batch1.json").read_text(encoding="utf-8"))
        slots = {s["address"]: s for s in batch["block-context"]}
        a1 = tmp_path / "b1.json"
        a2 = tmp_path / "b2.json"
        a1.write_text(
            json.dumps(
                {
                    "block-context": [
                        {**slots["m.py@b1"], "instruction": "hold", "reason": "mine"}
                    ]
                }
            ),
            encoding="utf-8",
        )
        a2.write_text(
            json.dumps(
                {
                    "block-context": [
                        {**slots["m.py@b2"], "instruction": "hold", "reason": "mine"}
                    ]
                }
            ),
            encoding="utf-8",
        )
        func_all = tmp_path / "func.json"
        func_all.write_text(
            json.dumps(
                {
                    "function-context": [
                        {**s, "instruction": "hold", "reason": "mine"}
                        for s in batch["function-context"]
                    ]
                }
            ),
            encoding="utf-8",
        )
        code, out = turn(
            tmp_path,
            monkeypatch,
            capsys,
            1,
            f"block-context={a1}",
            f"block-context={a2}",
            f"function-context={func_all}",
        )
        assert code == report.ESCALATIONS, out
        assert (tmp_path / "proof1.json").exists()

        # Overlapping slot key across two files for the same role is refused.
        dup = tmp_path / "dup.json"
        dup.write_text(a1.read_text(encoding="utf-8"), encoding="utf-8")
        (tmp_path / "proof1.json").unlink()
        code, out = turn(
            tmp_path,
            monkeypatch,
            capsys,
            1,
            f"block-context={a1}",
            f"block-context={dup}",
            f"function-context={func_all}",
        )
        assert code == report.BROKEN, out
        assert "m.py@b1" in out
        assert not (tmp_path / "proof1.json").exists()


class TestAHumanQuestion:
    """`decision-log.md Process: #197` and `#198`: a human question given as
    an answer stops the turn before the fold, and `--human` is the answers
    file it is read from."""

    QUERY = {
        "instruction": "query",
        "reason": "which of the two the author meant is theirs to say",
        "claim": {
            "shape": "human-review-necessary",
            "attempted": "read both texts against the code",
            "settles": "the author",
        },
    }

    def _answers(self, tmp_path, monkeypatch, capsys) -> list[str]:
        """Two patches on different lines compose, and a composition admits a
        `query` answer where an escalation does not."""
        code = deal(
            tmp_path, monkeypatch, capsys, patched("m.py@b1"), {"m.py@b1": TYPOS}
        )
        assert code == report.REREADS
        return [
            answer(tmp_path, 1, "block-context", "m.py@b1", **self.QUERY),
            answer(
                tmp_path,
                1,
                "function-context",
                "m.py@b1",
                instruction="clean",
                reason="the two read as one paragraph",
            ),
        ]

    def test_a_human_query_exits_asks_the_human_and_writes_nothing(
        self, tmp_path, monkeypatch, capsys
    ):
        answers = self._answers(tmp_path, monkeypatch, capsys)

        def must_not_fold(*args, **kwargs):
            pytest.fail("a human answer reached Fold")

        monkeypatch.setattr("comment_review.flows.bus.Fold", must_not_fold)
        code, out = turn(tmp_path, monkeypatch, capsys, 1, *answers)
        assert code == report.ASKS_THE_HUMAN, out
        assert "asks the human m.py@b1: block-context -- " in out
        assert not (tmp_path / "proof1.json").exists()
        assert not (tmp_path / "batch2.json").exists()
        assert not (tmp_path / "chief1.json").exists()

    def test_a_human_file_that_is_not_toml_is_unreadable(
        self, tmp_path, monkeypatch, capsys
    ):
        """Review Focus 3."""
        answers = self._answers(tmp_path, monkeypatch, capsys)
        human = tmp_path / "human.toml"
        human.write_text("[[answer]\nrole = ", encoding="utf-8")
        argv = [
            "--proof",
            str(tmp_path / "proof0.json"),
            "--proof-out",
            str(tmp_path / "proof1.json"),
            "--human",
            str(human),
        ]
        for one in answers:
            argv += ["--answers", one]
        code, out = run_command(
            monkeypatch, capsys, turn_command, *argv, with_stderr=True
        )
        assert code == report.UNREADABLE, out
        assert f"{human}: not TOML" in out
        assert not (tmp_path / "proof1.json").exists()

    def test_shards_skip_null_template_slots_during_overlap_check(
        self, tmp_path, monkeypatch, capsys
    ):
        from comment_review.commands import check as check_command
        from comment_review.flows.answers import load_turn_answer_shards

        marks = {
            "block-context": {
                **patched("m.py@b1")["block-context"],
                **patched("m.py@b2")["block-context"],
            },
            "function-context": {
                **patched("m.py@b1")["function-context"],
                **patched("m.py@b2")["function-context"],
            },
        }
        code = deal(
            tmp_path,
            monkeypatch,
            capsys,
            marks,
            {"m.py@b1": TYPOS, "m.py@b2": TYPOS},
        )
        assert code == report.REREADS
        batch = json.loads((tmp_path / "batch1.json").read_text(encoding="utf-8"))
        block_slots = batch["block-context"]
        func_slots = batch["function-context"]
        assert len(block_slots) == 2

        s1 = tmp_path / "block_s1.json"
        s2 = tmp_path / "block_s2.json"
        first_line = (
            (tmp_path / "repo" / "m.py").read_text(encoding="utf-8").splitlines()[1]
        )
        clean_fields = {
            "instruction": "clean",
            "reason": "composed text reads accurately",
            "sources": [{"cite": "m.py:2", "verbatim": first_line}],
        }
        s1.write_text(
            json.dumps(
                {
                    "block-context": [
                        {**block_slots[0], **clean_fields},
                        block_slots[1],
                    ]
                }
            ),
            encoding="utf-8",
        )
        s2.write_text(
            json.dumps(
                {
                    "block-context": [
                        block_slots[0],
                        {**block_slots[1], **clean_fields},
                    ]
                }
            ),
            encoding="utf-8",
        )
        by_role, unreadable, broken = load_turn_answer_shards(
            [("block-context", s1), ("block-context", s2)]
        )
        assert unreadable == [] and broken == []
        assert len(by_role["block-context"]) == 4

        # `check --answers` skips untouched sibling-shard template slots.
        shard1_batch = tmp_path / "batch1_shard1.json"
        shard1_batch.write_text(
            json.dumps({"block-context": [block_slots[0]]}), encoding="utf-8"
        )
        code, out = run_command(
            monkeypatch,
            capsys,
            check_command,
            "--answers",
            str(s1),
            "--sent",
            str(shard1_batch),
            "--role",
            "block-context",
        )
        assert code == report.OK, out

        # A filled or data-bearing unsent slot is still refused.
        bad_s1 = tmp_path / "block_s1_bad.json"
        bad_s1.write_text(
            json.dumps(
                {
                    "block-context": [
                        {**block_slots[0], **clean_fields},
                        {**block_slots[1], "reason": "stray note"},
                    ]
                }
            ),
            encoding="utf-8",
        )
        code, out = run_command(
            monkeypatch,
            capsys,
            check_command,
            "--answers",
            str(bad_s1),
            "--sent",
            str(shard1_batch),
            "--role",
            "block-context",
        )
        assert code == report.BROKEN, out
        assert "never sent to this role" in out

        # `turn` merges both template-cloned shards and closes the turn.
        func_path = tmp_path / "func.json"
        func_path.write_text(
            json.dumps(
                {"function-context": [{**slot, **clean_fields} for slot in func_slots]}
            ),
            encoding="utf-8",
        )
        code, out = turn(
            tmp_path,
            monkeypatch,
            capsys,
            1,
            f"block-context={s1}",
            f"block-context={s2}",
            f"function-context={func_path}",
        )
        assert code == report.OK, out
        assert (tmp_path / "proof1.json").exists()

    def test_turn_refuses_bogus_unsent_untouched_template(
        self, tmp_path, monkeypatch, capsys
    ):
        deal(tmp_path, monkeypatch, capsys, contested("m.py@b1"))
        batch = json.loads((tmp_path / "batch1.json").read_text(encoding="utf-8"))
        bogus = tmp_path / "block_bogus.json"
        bogus.write_text(
            json.dumps(
                {
                    "block-context": [
                        *[
                            {**slot, "instruction": "hold", "reason": "stands"}
                            for slot in batch["block-context"]
                        ],
                        {"address": "m.py@b99", "instruction": None},
                    ]
                }
            ),
            encoding="utf-8",
        )
        code, out = turn(
            tmp_path,
            monkeypatch,
            capsys,
            1,
            f"block-context={bogus}",
            answer(
                tmp_path,
                1,
                "function-context",
                "m.py@b1",
                instruction="hold",
                reason="stands",
            ),
        )
        assert code == report.BROKEN, out
        assert "m.py@b99" in out
        assert not (tmp_path / "proof1.json").exists()


class TestTheGateSeesIt:
    def test_turn_is_in_COMMANDS(self):
        from comment_review.__main__ import COMMANDS

        assert "turn" in COMMANDS


def test_turn_with_explicit_repo_from_other_cwd_refreshes_stage_proof(
    tmp_path, monkeypatch, capsys
):
    import shutil
    from pathlib import Path

    from helpers import _overlaid, a_correct_setting, a_real_binder_over, git_in

    from comment_review.commands import collate as collate_command
    from comment_review.flows.gather import gather
    from comment_review.flows.jacket import JACKET_FILE, load_jacket, put_topology
    from comment_review.flows.stage import open_stage
    from comment_review.flows.topology import compose

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"m.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / "m.py"])
    topology = compose(
        [("4c", [("block-context", 1), ("function-context", 1)])], initial.binder
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("m.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    monkeypatch.chdir(repo)
    lines, reasons = open_stage(jacket_file, "4c", Path("."))
    assert reasons == [] and lines
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    by_role = {
        "block-context": {
            "m.py@b1": a_correct_setting("m.py@b1", "two", "# one\n# UNO\n# three")
        },
        "function-context": {"m.py@b1": a_correct_setting("m.py@b1", "two", DOS)},
    }
    for stored in jacket.stages["4c"].dispatched:
        copy_path = run_dir / stored
        copy = json.loads(copy_path.read_text(encoding="utf-8"))
        _overlaid(copy, by_role[copy["role"]])
        copy_path.write_text(json.dumps(copy), encoding="utf-8")

    proof0 = run_dir / "proof0.json"
    batch1 = run_dir / "batch1.json"
    code, out = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4c",
        "--proof-out",
        str(proof0),
        "--batch-out",
        str(batch1),
        with_stderr=True,
    )
    assert code == report.ESCALATIONS, out
    proof_wire = json.loads(proof0.read_text(encoding="utf-8"))
    assert proof_wire["read_from"]["root"] == "."

    shutil.rmtree(run_dir / "proof_4c")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)

    spec_b = answer(
        run_dir,
        1,
        "block-context",
        "m.py@b1",
        instruction="correct",
        reason="met",
        sources=CITED,
        change=DOS,
    )
    spec_f = answer(
        run_dir,
        1,
        "function-context",
        "m.py@b1",
        instruction="hold",
        reason="stands",
    )
    code, out = run_command(
        monkeypatch,
        capsys,
        turn_command,
        "--proof",
        str(proof0),
        "--proof-out",
        str(run_dir / "proof1.json"),
        "--answers",
        spec_b,
        "--answers",
        spec_f,
        "--repo",
        str(repo),
        with_stderr=True,
    )
    assert code == report.OK, out
    drafted = (run_dir / "proof_4c" / "pages" / "m.py").read_text(encoding="utf-8")
    assert DOS.rstrip("\n") in drafted


def test_turn_without_checkout_root_or_repo_is_unreadable(
    tmp_path, monkeypatch, capsys
):
    from dataclasses import replace

    from comment_review.flows.proof_io import load_proof

    deal(tmp_path, monkeypatch, capsys, contested("m.py@b1"))
    proof_path = tmp_path / "proof0.json"
    loaded, why = load_proof(proof_path)
    assert loaded is not None and why == []
    monkeypatch.setattr(
        turn_command,
        "load_proof",
        lambda _path: (replace(loaded, read_from={}), []),
    )
    spec_b = answer(
        tmp_path, 1, "block-context", "m.py@b1", instruction="hold", reason="stands"
    )
    spec_f = answer(
        tmp_path, 1, "function-context", "m.py@b1", instruction="hold", reason="stands"
    )
    code, out = run_command(
        monkeypatch,
        capsys,
        turn_command,
        "--proof",
        str(proof_path),
        "--answers",
        spec_b,
        "--answers",
        spec_f,
        "--proof-out",
        str(tmp_path / "proof1.json"),
        with_stderr=True,
    )
    assert code == report.UNREADABLE, out
    assert "no checkout root in read_from; pass --repo" in out
    assert not (tmp_path / "proof1.json").exists()
