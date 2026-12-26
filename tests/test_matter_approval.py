"""Matter approval and refusal rules for `Series.COVERS` (`f`) places.

Only `clean`, `query`, and `ownership-context` `move` are admitted on `f`
places; in-place edits (`correct`, `patch`, `drop`, `add`), non-`ownership-context`
`f` moves, and `recast` on any `f` place are refused with exit 1 (`BROKEN`).
An `ownership-context` `f` move pauses for human matter approval and closes on
chief `taken_in` (`ownership-context` or `original`).
"""

import json
import re
from pathlib import Path

from helpers import (
    a_clean,
    a_correct_setting,
    a_move,
    copies_over,
    returned,
    run_command,
)

from comment_review.binder.binder import bind
from comment_review.binder.page import Page
from comment_review.commands import check as check_command
from comment_review.commands import disposition as disposition_command
from comment_review.commands import report
from comment_review.desk import report as events
from comment_review.flows.bus import (
    CopiesReturned,
    DispositionsWritten,
    handle,
)
from comment_review.flows.human import HumanAnswer, corrections_to_matter
from comment_review.flows.page_for import page_of
from comment_review.flows.proof_io import save_proof

F0 = "m.py@f0"
B0 = "m.py@b0"
LICENCE = "# Licensed under the example terms."
NOTE = "# one"
CITED = "src/comment_review/desk/proof/mark.py"


def _root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / CITED).parent.mkdir(parents=True)
    (root / CITED).write_bytes((Path(__file__).parents[1] / CITED).read_bytes())
    (root / "m.py").write_text(f"{LICENCE}\n\n{NOTE}\nv0 = 0\n", encoding="utf-8")
    return root


def _ownership_move() -> dict:
    return a_move(
        F0,
        B0,
        change=LICENCE,
        reads=f"{NOTE}\n{LICENCE}\n",
    )


def _asked(out) -> list[tuple[str, str, str]]:
    return [
        (e.role, e.at, e.question) for e in out if isinstance(e, events.AsksTheHuman)
    ]


def test_check_reports_pending_matter_approval_for_ownership_move(
    tmp_path, monkeypatch, capsys
):
    root = _root(tmp_path)
    page = page_of(root / "m.py", rel="m.py")
    assert isinstance(page, Page), page
    binder = bind([page], read_from={"root": str(root)})
    copy = copies_over(binder, {"ownership-context": {B0: a_clean(B0)}})[0]
    copy["sheets"][0]["marks"].append(_ownership_move())
    binder_path = tmp_path / "binder.json"
    binder_path.write_text(json.dumps(binder.serialize()), encoding="utf-8")
    copy_path = tmp_path / "copy.json"
    copy_path.write_text(json.dumps(copy), encoding="utf-8")
    args = ("--edit-copy", str(copy_path), "--binder", str(binder_path))
    code, out = run_command(monkeypatch, capsys, check_command, *args)
    assert code == report.ASKS_THE_HUMAN, out
    ([question], declined) = corrections_to_matter([returned(copy)], ())
    assert declined == []
    assert re.search(r"\[[0-9a-f]{12}\]", question.question)
    assert question.question in out

    human_path = tmp_path / "human.toml"
    human_path.write_text(
        f'[[answer]]\nrole = "{question.role}"\nat = "{question.at}"\n'
        f'question = {json.dumps(question.question)}\nanswer = "yes"\n',
        encoding="utf-8",
    )
    code, out = run_command(
        monkeypatch, capsys, check_command, *args, "--human", str(human_path)
    )
    assert code == report.OK, out

    human_path.write_text(
        f'[[answer]]\nrole = "{question.role}"\nat = "{question.at}"\n'
        f'question = {json.dumps(question.question)}\nanswer = "no"\n',
        encoding="utf-8",
    )
    code, out = run_command(
        monkeypatch, capsys, check_command, *args, "--human", str(human_path)
    )
    assert code == report.BROKEN, out
    assert "the human declined this matter change ('no') -- withdraw it" in out


def test_in_place_edit_and_non_ownership_move_on_f0_are_refused(tmp_path):
    root = _root(tmp_path)
    page = page_of(root / "m.py", rel="m.py")
    assert isinstance(page, Page), page
    binder = bind([page], read_from={"root": str(root)})

    bad_edit = copies_over(binder, {"ownership-context": {B0: a_clean(B0)}})[0]
    bad_edit["sheets"][0]["marks"].append(
        a_correct_setting(F0, "example", "# Licensed under sample terms.")
    )
    out, res = handle(CopiesReturned("4a", [returned(bad_edit)], binder, root))
    assert res is None and report.code_for(out) == report.BROKEN

    bad_move = copies_over(binder, {"block-context": {B0: a_clean(B0)}})[0]
    bad_move["sheets"][0]["marks"].append(_ownership_move())
    out, res = handle(CopiesReturned("4c", [returned(bad_move)], binder, root))
    assert res is None and report.code_for(out) == report.BROKEN


def test_approved_ownership_f0_move_closes_with_taken_in_and_refuses_recast(
    tmp_path, monkeypatch, capsys
):
    root = _root(tmp_path)
    page = page_of(root / "m.py", rel="m.py")
    assert isinstance(page, Page), page
    binder = bind([page], read_from={"root": str(root)})
    wire = copies_over(binder, {"ownership-context": {B0: a_clean(B0)}})[0]
    wire["sheets"][0]["marks"].append(_ownership_move())
    copies = [returned(wire)]
    ([question], declined) = corrections_to_matter(copies, ())
    assert declined == []
    approved = (HumanAnswer(question.role, question.at, question.question, "yes"),)
    out, collated = handle(CopiesReturned("4a", copies, binder, root, None, approved))
    assert collated is not None, out

    recast_out, recast_res = handle(
        DispositionsWritten(
            collated.proof,
            [{"address": F0, "answer": "recast", "prose": "# nope", "reason": "style"}],
        )
    )
    assert recast_res is None and report.code_for(recast_out) == report.BROKEN

    proof_path = tmp_path / "proof.json"
    save_proof(proof_path, collated.proof)
    code, printed = run_command(
        monkeypatch,
        capsys,
        disposition_command,
        "--proof",
        str(proof_path),
        "--address",
        F0,
        "--to",
        B0,
        "--ruling",
        "taken_in",
        "--side",
        "ownership-context",
        "--reason",
        "move approved",
        "--proof-out",
        str(tmp_path / "final.json"),
        "--out",
        str(tmp_path / "chief.json"),
    )
    assert code == report.OK, printed
    assert (tmp_path / "final.json").exists()
    assert (tmp_path / "chief.json").exists()

    from comment_review.desk.proof.edit_copy import EditCopy
    from comment_review.flows.proof_io import load_copy
    from comment_review.flows.transcribe import transcribe_copy

    wire, why = load_copy(tmp_path / "chief.json")
    assert why == [] and wire is not None
    chief_copy, why = EditCopy.deserialize("chief.json", wire)
    assert why == [] and chief_copy is not None
    assert chief_copy.role == "copy-chief"
    transcription = transcribe_copy(chief_copy, root)
    assert transcription.docket.schedules
