"""The read-middle-write chain, driven end to end by commands and nothing else.

The chain runs `gather -> topology -> stage open -> mark -> collate -> stage close
-> proof` through each command's own `main()` over `sys.argv` via
`conftest.run_command`, so argparse flags and exit codes are exercised as the
console runs them. Every seeded slot in the stage's edit copies is ruled
through `commands.mark` rather than by editing copy JSON directly.

! It is a `backend` test. `docs/lanes.md` files a test under the lane that owns
what it asks, and this asks whether these commands compose -- not whether a role
behaves, which is `agents`', nor how well a run scores, which is `testing`'s.
"""

import json

from conftest import SAMPLE, run_command
from helpers import git_in

from comment_review.commands import collate as collate_command
from comment_review.commands import gather as gather_command
from comment_review.commands import mark as mark_command
from comment_review.commands import proof as proof_command
from comment_review.commands import stage as stage_command
from comment_review.commands import topology as topology_command

#: The four editorial roles, in the order stage 4 dispatches them -- one alone,
#: then three. This test runs the all-at-once topology, where a single stage
#: carries all four, because it is the one shape needing no stage tree built
#: between stages.
ROLES = (
    "ownership-context",
    "block-context",
    "function-context",
    "module-context",
)


class TestTheChainRunsOnCommandsAlone:
    def test_commands_drive_gather_open_mark_collate_close_and_proof(
        self, tmp_path, monkeypatch, capsys
    ):
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / "m.py").write_text(SAMPLE, encoding="utf-8", newline="")
        # The run's pre-edit commit: the jacket records it and `proof` builds
        # its tree from it.
        git_in(repo, "init", "-q")
        git_in(repo, "config", "core.autocrlf", "false")
        git_in(repo, "add", "-A")
        git_in(repo, "commit", "-q", "-m", "fixture")
        run = tmp_path / "run"
        jacket = run / "jacket.json"

        # 1 Gather -- the binder every copy is seeded from.
        binder_path = tmp_path / "binder.json"
        code, out = run_command(
            monkeypatch,
            capsys,
            gather_command,
            "--repo",
            str(repo),
            "--out",
            str(binder_path),
            "m.py",
            with_stderr=True,
        )
        assert code == 0, out

        # 2 Topology and stage open -- the row into the jacket, then one seeded
        # copy per role.
        code, out = run_command(
            monkeypatch,
            capsys,
            topology_command,
            "--build",
            "--binder",
            str(binder_path),
            "--run",
            str(run),
            "--repo",
            str(repo),
            "--ref",
            "HEAD",
            "m.py",
            "--stage",
            f"4c={','.join(ROLES)}",
            with_stderr=True,
        )
        assert code == 0, out
        code, out = run_command(
            monkeypatch,
            capsys,
            stage_command,
            "open",
            "--jacket",
            str(jacket),
            "--stage",
            "4c",
            "--repo",
            str(repo),
            with_stderr=True,
        )
        assert code == 0, out
        copies = sorted((run / "copies").glob("*.json"))
        assert len(copies) == len(ROLES), out

        # 3 Mark -- every role rules on every seeded slot via `commands.mark`.
        # One `b` or `c` slot takes the same `correct` ruling across all four
        # copies so they agree at the first fold; every remaining slot is `clean`.
        first_doc = json.loads(copies[0].read_text(encoding="utf-8"))
        comment_slots = [
            slot
            for sheet in first_doc["sheets"]
            for slot in sheet["marks"]
            if slot["address"].split("@")[-1][0] in "bc"
        ]
        assert comment_slots, "stage open seeded no b or c slot to correct"
        target_address = comment_slots[0]["address"]

        for one in copies:
            document = json.loads(one.read_text(encoding="utf-8"))
            for sheet in document["sheets"]:
                for slot in sheet["marks"]:
                    address = slot["address"]
                    if address == target_address:
                        false_clause = slot["raw_text"].strip().splitlines()[0]
                        code, out = run_command(
                            monkeypatch,
                            capsys,
                            mark_command,
                            "--edit-copy",
                            str(one),
                            "--address",
                            address,
                            "--instruction",
                            "correct",
                            "--false",
                            false_clause,
                            "--true",
                            "# the corrected sentence",
                            "--reason",
                            "set by the chain test",
                            "--cite",
                            "m.py:1",
                            "--repo",
                            str(repo),
                            with_stderr=True,
                        )
                    else:
                        code, out = run_command(
                            monkeypatch,
                            capsys,
                            mark_command,
                            "--edit-copy",
                            str(one),
                            "--address",
                            address,
                            "--instruction",
                            "clean",
                            "--cite",
                            "m.py:1",
                            "--repo",
                            str(repo),
                            with_stderr=True,
                        )
                    assert code == 0, out

        # 4 Collate and stage close -- fold the copies, synthesize the chief
        # copy, and close stage 4c with its set proof.
        proof_out = tmp_path / "closed.json"
        chief_out = tmp_path / "chief.json"
        code, out = run_command(
            monkeypatch,
            capsys,
            collate_command,
            "--jacket",
            str(jacket),
            "--stage",
            "4c",
            "--proof-out",
            str(proof_out),
            "--chief-out",
            str(chief_out),
            with_stderr=True,
        )
        assert code == 0, out
        assert chief_out.is_file()
        code, out = run_command(
            monkeypatch,
            capsys,
            stage_command,
            "close",
            "--jacket",
            str(jacket),
            "--stage",
            "4c",
            "--chief",
            str(chief_out),
            "--repo",
            str(repo),
            with_stderr=True,
        )
        assert code == 0, out
        assert (run / "proof_4c" / "pages" / "m.py").is_file()
        assert (run / "proof_4c" / "views" / "m.py.diff").is_file()

        # 5 Proof -- transcribe and set every closed stage over the manuscript.
        drafts_out = tmp_path / "r1"
        code, out = run_command(
            monkeypatch,
            capsys,
            proof_command,
            "--jacket",
            str(jacket),
            "--repo",
            str(repo),
            "--out",
            str(drafts_out),
            with_stderr=True,
        )
        assert code == 0, out

        # !! The page must have changed, not merely exist. `pull` copies the
        # whole tree before it sets anything, so asserting the file is present
        # would pass over an empty docket.
        drafted = (drafts_out / "pages" / "m.py").read_text(encoding="utf-8")
        assert drafted != SAMPLE
        # ! And the checkout is untouched, which is the whole promise of a draft.
        assert (repo / "m.py").read_text(encoding="utf-8") == SAMPLE
