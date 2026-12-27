"""Tests for post-fold ChiefCopy, MasterProof baselines, CLI disposition,
cross-stage reversals, set proofs, and transcription gates."""

import ast
import json
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import pytest
from conftest import ROOT, run_command
from helpers import (
    BASE,
    DOS,
    TWO,
    a_clean,
    a_correct_setting,
    a_drop,
    a_move,
    a_patch,
    a_real_binder_over,
    copies_over,
    git_in,
    returned,
)

from comment_review.commands import collate as collate_command
from comment_review.commands import disposition as disposition_command
from comment_review.commands import report
from comment_review.commands import stage as stage_command
from comment_review.commands import turn as turn_command
from comment_review.desk.dispositions.table import DISPOSITIONS
from comment_review.desk.proof.answer import read_answer
from comment_review.desk.proof.chief_copy import (
    CHIEF_COPY_FORMAT,
    ChiefCopy,
    ChiefMove,
    ChiefPlace,
    ChiefSheet,
    PlaceOutcome,
)
from comment_review.desk.proof.disposition import CHIEF, read_disposition
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.desk.proof.mark import paragraph_problems, read_mark
from comment_review.desk.proof.master_proof import MasterProof
from comment_review.desk.proof.move import Placement
from comment_review.desk.proof.place import Place
from comment_review.desk.proof.state import State
from comment_review.flows import proof_views
from comment_review.flows.bus import (
    AnswersReturned,
    CopiesReturned,
    DispositionsWritten,
    handle,
)
from comment_review.flows.gather import gather
from comment_review.flows.jacket import (
    JACKET_FILE,
    load_jacket,
    put_topology,
    resolved_path,
)
from comment_review.flows.lost import lost_sentences
from comment_review.flows.proof_io import load_proof, save_proof
from comment_review.flows.stage import close_stage, open_stage, replay, stage_of
from comment_review.flows.topology import compose
from comment_review.flows.transcribe import (
    CannotApprove,
    CannotTranscribe,
    transcribe_chief,
    transcribe_copy,
)

TRANSCRIBE_PATH = ROOT / "src" / "comment_review" / "flows" / "transcribe.py"


def _references_master_proof(source: str) -> list[str]:
    """Return AST descriptions for imports, names, attrs, or strings of MasterProof."""
    tree = ast.parse(source)
    hits: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module and "master_proof" in node.module:
                hits.append(f"from {node.module} import ...")
            for alias in node.names:
                if alias.name == "MasterProof":
                    hits.append(f"import {alias.name}")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if "master_proof" in alias.name or alias.name == "MasterProof":
                    hits.append(f"import {alias.name}")
        elif isinstance(node, ast.Name) and node.id == "MasterProof":
            hits.append("name MasterProof")
        elif isinstance(node, ast.Attribute) and node.attr == "MasterProof":
            hits.append("attr MasterProof")
        elif (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and node.value == "MasterProof"
        ):
            hits.append("const MasterProof")
    return hits


def test_transcribe_module_has_no_master_proof_reference():
    source = TRANSCRIBE_PATH.read_text(encoding="utf-8")
    assert _references_master_proof(source) == []


def test_master_proof_gate_itself_fires():
    bad = (
        "from comment_review.desk.proof.master_proof import MasterProof\n"
        "x = MasterProof\n"
    )
    assert _references_master_proof(bad)
    assert _references_master_proof("x = mod.MasterProof\n") == ["attr MasterProof"]
    assert _references_master_proof('x = "MasterProof"\n') == ["const MasterProof"]


def _fill_copy(path: Path, marks_by_addr: dict[str, dict]) -> None:
    wire = json.loads(path.read_text(encoding="utf-8"))
    for sheet in wire["sheets"]:
        new_marks = []
        for slot in sheet["marks"]:
            addr = slot["address"]
            if addr in marks_by_addr:
                replacement = dict(marks_by_addr[addr])
                if "anchor" not in replacement:
                    replacement["anchor"] = slot["anchor"]
                if "raw_text" not in replacement:
                    replacement["raw_text"] = slot["raw_text"]
                new_marks.append(replacement)
            else:
                new_marks.append(slot)
        sheet["marks"] = new_marks
    path.write_text(json.dumps(wire), encoding="utf-8")


def _cite(repo: Path, rel: str = "m.py") -> list[dict[str, str]]:
    first = (repo / rel).read_text(encoding="utf-8").splitlines()[0].strip()
    return [{"cite": f"{rel}:1", "verbatim": first}]


def test_chief_copy_schema_round_trips_and_rejects_legacy_marks():
    chief = ChiefCopy(
        format=CHIEF_COPY_FORMAT,
        stage="4c",
        wrap_width=72,
        dispatched=("copies/4c_block-context_1.json",),
        sheets=(
            ChiefSheet(
                path="m.py",
                sha="a" * 64,
                places=(
                    ChiefPlace(
                        address="m.py@b1",
                        anchor="v0 = 0",
                        outcome=PlaceOutcome.SET,
                        base=BASE,
                        text="# ONE\n# two\n# three\n",
                        roles=("block-context",),
                        reason="updated",
                        sources=({"cite": "m.py:1", "verbatim": "v0 = 0"},),
                        composed_sides={
                            "block-context": "# ONE\n# two\n# three\n",
                            "function-context": "# one\n# two\n# THREE\n",
                        },
                    ),
                    ChiefPlace(
                        address="m.py@b2",
                        anchor="v1 = 1",
                        outcome=PlaceOutcome.STANDS,
                        base=TWO,
                        text=TWO,
                        roles=(),
                        reason="clean",
                    ),
                    ChiefPlace(
                        address="m.py@b3",
                        anchor="v2 = 2",
                        outcome=PlaceOutcome.DELETED,
                        base="# drop me\n",
                        text="",
                        roles=("block-context",),
                        reason="dropped",
                    ),
                ),
            ),
        ),
        moves=(
            ChiefMove(
                origin="m.py@b4",
                destination="n.py@b1",
                snippet="# moved\n",
                roles=("block-context",),
                reason="wrong module",
            ),
        ),
    )
    wire = json.loads(json.dumps(chief.serialize()))
    assert "marks" not in wire
    assert "role" not in wire
    back, problems = ChiefCopy.deserialize("chief.json", wire)
    assert problems == []
    assert back == chief

    _, why_marks = ChiefCopy.deserialize("chief.json", {**wire, "marks": []})
    assert why_marks and any("marks" in p for p in why_marks)

    _, why_role = ChiefCopy.deserialize("chief.json", {**wire, "role": CHIEF})
    assert why_role and any("role" in p or "EditCopy" in p for p in why_role)

    bad_sheet = deepcopy(wire)
    bad_sheet["sheets"][0]["marks"] = []
    _, why_sheet_marks = ChiefCopy.deserialize("chief.json", bad_sheet)
    assert why_sheet_marks and any("marks" in p for p in why_sheet_marks)

    bad_set = deepcopy(wire)
    bad_set["sheets"][0]["places"][0]["text"] = "x = 1\n"
    _, why_bad_set = ChiefCopy.deserialize("chief.json", bad_set)
    assert why_bad_set

    bad_stands = deepcopy(wire)
    bad_stands["sheets"][0]["places"][1]["text"] = "# changed\n"
    _, why_bad_stands = ChiefCopy.deserialize("chief.json", bad_stands)
    assert why_bad_stands

    bad_deleted = deepcopy(wire)
    bad_deleted["sheets"][0]["places"][2]["text"] = "# not empty\n"
    _, why_bad_deleted = ChiefCopy.deserialize("chief.json", bad_deleted)
    assert why_bad_deleted


def test_paragraph_problems_enforced_across_all_four_wire_readers():
    assert (
        paragraph_problems(
            "m.py@b1",
            "patch",
            "change",
            "# valid comment\n",
            "v0 = 0",
            may_empty=False,
        )
        == []
    )
    assert (
        paragraph_problems("m.py@b1", "recast", "prose", "", "v0 = 0", may_empty=True)
        == []
    )
    assert paragraph_problems(
        "m.py@b1", "recast", "prose", "   ", "v0 = 0", may_empty=True
    )
    bad_code = paragraph_problems(
        "m.py@b1", "patch", "change", "x = 1\n", "v0 = 0", may_empty=False
    )
    assert bad_code

    _, mark_why = read_mark(
        "m.py@b1",
        {
            "address": "m.py@b1",
            "anchor": "v0 = 0",
            "raw_text": "# old\n",
            "instruction": "patch",
            "claim": {"from": "old", "to": "new"},
            "reason": "fix",
            "sources": [{"cite": "m.py:1", "verbatim": "v0 = 0"}],
            "change": "x = 1\n",
        },
    )
    assert mark_why

    _, answer_why = read_answer(
        "m.py@b1 turn 1 block-context",
        {
            "address": "m.py@b1",
            "anchor": "v0 = 0",
            "question": "composition",
            "instruction": "patch",
            "reason": "fix",
            "sources": [{"cite": "m.py:1", "verbatim": "v0 = 0"}],
            "change": "x = 1\n",
        },
    )
    assert answer_why

    _, recast_why = read_disposition(
        "m.py@b1",
        {
            "address": "m.py@b1",
            "answer": "recast",
            "prose": "x = 1\n",
            "reason": "bad",
        },
    )
    assert recast_why


def test_disposition_row_encapsulates_rules():
    place_decided = Place(
        address="m.py@b1",
        anchor="v0 = 0",
        base=BASE,
        state=State.STANDS,
        text=BASE,
    )
    recast = DISPOSITIONS["recast"]
    ruling, why = read_disposition(
        "m.py@b1",
        {"address": "m.py@b1", "answer": "recast", "prose": BASE, "reason": "noop"},
    )
    assert ruling is not None and not why
    assert any("nothing to recast" in p for p in recast.reads(ruling, place_decided))
    assert recast.needs_sources(ruling, has_contributing_sources=False)
    assert not recast.needs_sources(ruling, has_contributing_sources=True)
    assert not recast.admitted_on_matter
    assert DISPOSITIONS["taken_in"].admitted_on_matter


def test_transcribe_copy_rejects_copy_chief(tmp_path: Path):
    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    wire = copies_over(binder, {CHIEF: {"m.py@b1": a_clean("m.py@b1")}})[0]
    copy, why = EditCopy.deserialize("chief.json", wire)
    assert copy is not None and not why
    with pytest.raises(CannotTranscribe, match="transcribe_chief"):
        transcribe_copy(copy, repo)


def test_master_proof_baseline_rejects_disposed_baseline_and_revises_rulings(
    tmp_path: Path,
):
    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting(
                        "m.py@b1", "one", "# ONE\n# two\n# three\n"
                    )
                },
                "function-context": {
                    "m.py@b1": a_correct_setting("m.py@b1", "one", DOS)
                },
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    assert collated.proof.baseline_places
    assert all(p.disposition is None for p in collated.proof.baseline_places)
    assert not hasattr(collated.proof, "returned")

    # Ruling 1: pick block-context.
    out, first = handle(
        DispositionsWritten(
            collated.proof,
            [
                {
                    "address": "m.py@b1",
                    "answer": "taken_in",
                    "side": "block-context",
                    "reason": "first choice",
                }
            ],
        )
    )
    assert first is not None, out
    assert {p.address: p.text for p in first.proof.places}["m.py@b1"] == (
        "# ONE\n# two\n# three\n"
    )
    assert all(p.disposition is None for p in first.proof.baseline_places)

    # Corrupting a serialized baseline place with a disposition must fail deserialize.
    bad_wire = first.proof.serialize()
    bad_wire["role_places"][0]["disposition"] = {
        "address": "m.py@b1",
        "answer": "taken_in",
        "side": "block-context",
        "reason": "illegal",
        "to": "",
        "prose": "",
    }
    loaded_bad, why_bad = MasterProof.deserialize("bad.json", bad_wire)
    assert loaded_bad is None
    assert why_bad and any("baseline" in p for p in why_bad)

    # Ruling 2: revise ruling 1 to function-context cleanly from baseline.
    out, second = handle(
        DispositionsWritten(
            first.proof,
            [
                {
                    "address": "m.py@b1",
                    "answer": "taken_in",
                    "side": "function-context",
                    "reason": "revised choice",
                }
            ],
        )
    )
    assert second is not None, out
    assert {p.address: p.text for p in second.proof.places}["m.py@b1"] == DOS


def test_flipping_move_disposition_pops_stale_endpoint_disposition(tmp_path: Path):
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"m.py@b1": BASE})
    (repo / "n.py").write_text(
        "v0 = 0\n# dest\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    # Use a two-file binder so block-context can patch n.py@b1 alongside moving into it.
    (repo / "m.py").write_text(
        "v0 = 0\n# one\n# two\n# three\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    full_binder = gather(repo.resolve(), [repo / "m.py", repo / "n.py"]).binder
    copies = [
        returned(wire)
        for wire in copies_over(
            full_binder,
            {
                "block-context": {
                    "m.py@b1": a_move(
                        "m.py@b1", "n.py@b1", change="# two", reads="# dest\n# two"
                    ),
                    "n.py@b1": a_patch("n.py@b1", "dest", "DEST", "# DEST\n"),
                }
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, full_binder, repo))
    assert collated is not None, out
    out, agreed = handle(
        DispositionsWritten(
            collated.proof,
            [
                {
                    "address": "m.py@b1",
                    "to": "n.py@b1",
                    "answer": "taken_in",
                    "side": "block-context",
                    "reason": "approve move",
                }
            ],
        )
    )
    assert agreed is not None, out
    out, ruled_dest = handle(
        DispositionsWritten(
            agreed.proof,
            [
                {
                    "address": "n.py@b1",
                    "answer": "taken_in",
                    "side": "block-context",
                    "reason": "keep dest edit",
                }
            ],
        )
    )
    assert ruled_dest is not None, out
    out, flipped = handle(
        DispositionsWritten(
            ruled_dest.proof,
            [
                {
                    "address": "m.py@b1",
                    "to": "n.py@b1",
                    "answer": "taken_in",
                    "side": "original",
                    "reason": "withdraw move",
                }
            ],
        )
    )
    assert flipped is not None, out
    assert flipped.proof.moves[0].placement is Placement.WITHDRAWN
    dest_place = {p.address: p for p in flipped.proof.places}["n.py@b1"]
    assert dest_place.disposition is None


def test_synthesize_chief_copy_covers_all_outcomes_and_round_trips(tmp_path: Path):
    from comment_review.flows.chief_copy import synthesize_chief_copy
    from comment_review.flows.page_for import page_of
    from comment_review.reading.diagnostics import ReadFailure

    repo = tmp_path / "repo"
    a_real_binder_over(
        repo,
        {
            "m.py@b1": BASE,
            "m.py@b2": TWO,
            "m.py@b3": "# drop me\n",
            "m.py@b4": "# keep me\n",
            "m.py@b5": "# move me\n",
        },
    )
    (repo / "n.py").write_text(
        "v0 = 0\n# dest\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    (repo / "m.py").write_text(
        (repo / "m.py").read_text(encoding="utf-8") + "def added():\n    return 1\n",
        encoding="utf-8",
        newline="\n",
    )
    binder = gather(repo.resolve(), [repo / "m.py"]).binder
    page = page_of(repo / "m.py", rel="m.py")
    assert not isinstance(page, ReadFailure)
    empty_cue = next(
        p.address
        for p in page.paragraphs
        if p.address.startswith("m.py@a") and not p.text
    )
    marks_b = {
        "m.py@b1": a_correct_setting("m.py@b1", "one", "# ONE\n# two\n# three\n"),
        "m.py@b2": a_patch("m.py@b2", "TWO", "two", "# one\n# two\n# three\n"),
        "m.py@b3": {**a_drop("m.py@b3", "# drop me"), "change": ""},
        "m.py@b4": a_clean("m.py@b4"),
        "m.py@b5": a_move(
            "m.py@b5", "n.py@b1", change="# move me", reads="# dest\n# move me"
        ),
        empty_cue: {
            "address": empty_cue,
            "instruction": "add",
            "claim": {"missing": "document return", "anchor": "`added`"},
            "reason": "missing docstring",
            "sources": _cite(repo),
            "change": '"""Return one."""',
            "raw_text": '"""Return one."""',
        },
    }
    marks_f = dict(marks_b)
    wires = copies_over(binder, {"block-context": marks_b, "function-context": marks_f})
    for wire in wires:
        m_sheet = next(s for s in wire["sheets"] if s["path"] == "m.py")
        m_sheet["marks"].append(dict(marks_b[empty_cue]))
    copies = [returned(wire) for wire in wires]
    out, collated = handle(
        CopiesReturned("4c", copies, binder, repo, dispatched=("a", "b"))
    )
    assert collated is not None, out
    chief = synthesize_chief_copy(collated.proof, repo)
    assert isinstance(chief, ChiefCopy)
    assert chief.stage == "4c"
    assert chief.dispatched == ("a", "b")
    assert chief.moves
    assert (chief.moves[0].origin, chief.moves[0].destination) == (
        "m.py@b5",
        "n.py@b1",
    )

    back, problems = ChiefCopy.deserialize("chief", chief.serialize())
    assert back is not None and problems == []
    transcription = transcribe_chief(back, repo)
    scheduled = {
        (s.path, a.cue): a.text
        for s in transcription.docket.schedules
        for a in s.alterations
    }
    assert scheduled[("m.py", "b1")] == "# ONE\n# two\n# three\n"
    assert scheduled[("m.py", "b2")] == "# one\n# two\n# three\n"
    assert scheduled[("m.py", "b3")] is None
    assert ("m.py", "b4") not in scheduled
    assert scheduled[("m.py", "b5")] is None
    assert scheduled[("n.py", "b1")] == "# dest\n# move me"
    assert scheduled[("m.py", empty_cue.split("@", 1)[1])] == '"""Return one."""'
    n_sheet = next(s for s in back.sheets if s.path == "n.py")
    assert n_sheet.sha == collated.proof.page_shas["n.py"]


def test_composed_sides_preserved_across_accepts_and_written_to_diff3(
    tmp_path: Path,
):
    from comment_review.flows.chief_copy import synthesize_chief_copy

    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting(
                        "m.py@b1", "one", "# ONE\n# two\n# three\n"
                    )
                },
                "function-context": {
                    "m.py@b1": a_correct_setting(
                        "m.py@b1", "three", "# one\n# two\n# THREE\n"
                    )
                },
                "module-context": {"m.py@b1": a_clean("m.py@b1")},
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    p0 = collated.proof.places[0]
    assert set(p0.composed_sides) == {"block-context", "function-context"}

    cite = _cite(repo)
    answers = {
        role: [
            {
                "address": "m.py@b1",
                "anchor": p0.anchor,
                "question": "composition",
                "instruction": "clean",
                "reason": "looks good",
                "sources": cite,
            }
        ]
        for role in ("block-context", "function-context", "module-context")
    }
    out, settled = handle(AnswersReturned(collated.proof, answers, repo))
    assert settled is not None, out
    p1 = settled.proof.places[0]
    assert p1.state is State.AGREED
    assert set(p1.composed_sides) == {"block-context", "function-context"}

    chief = synthesize_chief_copy(settled.proof, repo)
    chief_place = next(
        p for s in chief.sheets for p in s.places if p.address == "m.py@b1"
    )
    assert set(chief_place.composed_sides) == {"block-context", "function-context"}

    views_dir = tmp_path / "views"
    views_dir.mkdir()
    proof_views.save_replay(
        views_dir,
        repo,
        [
            proof_views.StageView(
                places=(chief_place,),
                only=None,
                paths={"m.py": "m.py"},
                readings={"m.py": chief.sheets[0].reading},
            )
        ],
    )
    assert (views_dir / "m.py.diff3").is_file()
    diff3_text = (views_dir / "m.py.diff3").read_text(encoding="utf-8")
    assert "block-context" in diff3_text
    assert "function-context" in diff3_text


def test_destination_recast_preserves_chief_move_for_atomicity_and_lost(
    tmp_path: Path,
):
    from comment_review.flows.chief_copy import synthesize_chief_copy

    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"m.py@b1": "# Keep.\n# Moved sentence.\n"})
    (repo / "n.py").write_text(
        "v0 = 0\n# Dest.\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    binder = gather(repo.resolve(), [repo / "m.py", repo / "n.py"]).binder
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_move(
                        "m.py@b1",
                        "n.py@b1",
                        change="# Moved sentence.",
                        reads="# Dest.\n# Moved sentence.\n",
                    ),
                    "n.py@b1": a_clean("n.py@b1"),
                }
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    out, placed = handle(
        DispositionsWritten(
            collated.proof,
            [
                {
                    "address": "m.py@b1",
                    "to": "n.py@b1",
                    "answer": "taken_in",
                    "side": "block-context",
                    "reason": "approve move",
                }
            ],
        )
    )
    assert placed is not None, out
    out, closed = handle(
        DispositionsWritten(
            placed.proof,
            [
                {
                    "address": "n.py@b1",
                    "answer": "recast",
                    "prose": "# Reworked destination.\n# Moved sentence.\n",
                    "reason": "tighten dest wording",
                    "sources": _cite(repo, "n.py"),
                }
            ],
            root=repo,
        )
    )
    assert closed is not None, out
    chief = synthesize_chief_copy(closed.proof, repo)
    assert len(chief.moves) == 1
    assert (chief.moves[0].origin, chief.moves[0].destination) == (
        "m.py@b1",
        "n.py@b1",
    )
    with pytest.raises(CannotApprove, match="both ends"):
        transcribe_chief(chief, repo, only=("m.py@b1",))
    with pytest.raises(CannotApprove, match="both ends"):
        transcribe_chief(chief, repo, only=("n.py@b1",))
    whole = transcribe_chief(chief, repo, only=("m.py@b1", "n.py@b1"))
    assert len(whole.docket.schedules) == 2

    drafts = tmp_path / "drafts"
    drafts.mkdir()
    (drafts / "m.py").write_text(
        "v0 = 0\n# Keep.\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    (drafts / "n.py").write_text(
        "v0 = 0\n# Reworked destination.\n# Moved sentence.\nv1 = 1\n",
        encoding="utf-8",
        newline="\n",
    )
    # `Moved sentence.` from m.py survives via ChiefCopy.moves despite the recast;
    # `Dest.` removed by the recast itself is still reported.
    assert lost_sentences(repo, [drafts], [chief]) == [("n.py", "Dest.")]


def test_4a_with_downstream_4c_auto_settles_except_whole_drop(tmp_path: Path):
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE, "a.py@b2": TWO, "a.py@b3": "# bye\n"})
    (repo / "n.py").write_text(
        "v0 = 0\n# dest\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / "a.py"]).binder
    topology = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [("block-context", 1), ("function-context", 1)]),
        ],
        initial,
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("a.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    lines, reasons = open_stage(jacket_file, "4a", repo)
    assert reasons == [] and lines

    stage_4a, why = stage_of(jacket_file, "4a")
    assert stage_4a is not None and not why
    assert stage_4a.downstream_readers is True

    _fill_copy(
        stage_4a.dispatched[0].copy,
        {
            "a.py@b1": a_move(
                "a.py@b1",
                "n.py@b1",
                change=BASE.rstrip("\n"),
                reads="# dest\n" + BASE.rstrip("\n"),
            ),
            "a.py@b2": a_patch("a.py@b2", "TWO", "two", "# one\n# two\n# three\n"),
            "a.py@b3": {**a_drop("a.py@b3", "# bye"), "change": ""},
        },
    )
    copies = [
        returned(json.loads(d.copy.read_text(encoding="utf-8")))
        for d in stage_4a.dispatched
    ]
    binder = gather(stage_4a.root, [stage_4a.root / "a.py"], stage="4a").binder
    out, result = handle(
        CopiesReturned(
            "4a",
            copies,
            binder,
            stage_4a.root,
            stage_4a.row,
            downstream_readers=stage_4a.downstream_readers,
        )
    )
    assert result is not None, out
    assert result.proof.downstream_readers is True
    by_addr = {p.address: p for p in result.proof.places}
    assert by_addr["a.py@b1"].state is State.STANDS
    assert by_addr["n.py@b1"].state is State.STANDS
    assert by_addr["a.py@b2"].state is State.STANDS
    assert by_addr["a.py@b3"].state is State.COMPOSED
    assert by_addr["a.py@b3"].owed == ()
    assert result.proof.moves[0].placement is Placement.AGREED


def test_cross_stage_reversal_escalates_edit_to_copy_chief_and_leaves_clean_stands(
    tmp_path: Path, monkeypatch, capsys
):
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE, "a.py@b2": TWO})
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / "a.py"]).binder
    topology = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [("block-context", 1), ("function-context", 1)]),
        ],
        initial,
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("a.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    _, reasons_4a = open_stage(jacket_file, "4a", repo)
    assert reasons_4a == []

    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    mark_b1 = a_patch("a.py@b1", "one", "ONE", "# ONE\n# two\n# three\n")
    mark_b1["reason"] = "ownership settled b1"
    mark_b2 = a_patch("a.py@b2", "TWO", "two", "# one\n# two\n# three\n")
    mark_b2["reason"] = "ownership settled b2"
    _fill_copy(
        resolved_path(jacket.stages["4a"].dispatched[0], jacket_file),
        {"a.py@b1": mark_b1, "a.py@b2": mark_b2},
    )
    chief_4a = tmp_path / "4a_chief.json"
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4a",
        "--proof-out",
        str(tmp_path / "4a_proof0.json"),
        "--chief-out",
        str(chief_4a),
        with_stderr=True,
    )
    assert code == report.OK, printed
    assert close_stage(jacket_file, "4a", chief_4a) == []

    _, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == []
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    for stored in jacket.stages["4c"].dispatched:
        _fill_copy(
            resolved_path(stored, jacket_file),
            {
                "a.py@b1": a_patch("a.py@b1", "ONE", "rev", "# rev\n# two\n# three\n"),
                "a.py@b2": a_clean("a.py@b2"),
            },
        )
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4c",
        "--proof-out",
        str(tmp_path / "4c_proof0.json"),
        with_stderr=True,
    )
    assert code == report.ESCALATIONS, printed
    assert "contested a.py@b1: copy-chief" in printed
    assert "stage 4a: ownership settled b1" in printed
    assert "decided a.py@b2" not in printed or "contested a.py@b2" not in printed
    loaded_4c, why = load_proof(tmp_path / "4c_proof0.json")
    assert loaded_4c is not None and not why
    by_addr = {p.address: p for p in loaded_4c.places}
    assert by_addr["a.py@b1"].state is State.CONTESTED
    assert by_addr["a.py@b1"].owed == ()
    assert by_addr["a.py@b2"].state is State.STANDS


def test_disposition_cli_accumulates_rulings_and_writes_chief_copy_on_close(
    tmp_path: Path, monkeypatch, capsys
):
    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE, "m.py@b2": TWO})
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting(
                        "m.py@b1", "one", "# ONE\n# two\n# three\n"
                    ),
                    "m.py@b2": a_correct_setting(
                        "m.py@b2", "TWO", "# one\n# 2\n# three\n"
                    ),
                },
                "function-context": {
                    "m.py@b1": a_correct_setting("m.py@b1", "one", DOS),
                    "m.py@b2": a_correct_setting(
                        "m.py@b2", "TWO", "# one\n# 22\n# three\n"
                    ),
                },
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    p0 = tmp_path / "p0.json"
    p1 = tmp_path / "p1.json"
    p2 = tmp_path / "p2.json"
    chief_path = tmp_path / "4c_chief.json"
    save_proof(p0, collated.proof)

    code, printed = run_command(
        monkeypatch,
        capsys,
        disposition_command,
        "--proof",
        str(p0),
        "--proof-out",
        str(p1),
        "--out",
        str(chief_path),
        "--address",
        "m.py@b1",
        "--ruling",
        "taken_in",
        "--side",
        "function-context",
        "--reason",
        "pick function-context",
    )
    assert code == report.ESCALATIONS, printed
    assert "copy-chief" in printed
    assert p1.is_file()
    assert not chief_path.exists()

    prose_file = tmp_path / "prose.txt"
    prose_file.write_text("# FINAL\n# five\n# six\n", encoding="utf-8")
    reason_file = tmp_path / "reason.txt"
    reason_file.write_text("chief recast\n", encoding="utf-8")
    first_line = (repo / "m.py").read_text(encoding="utf-8").splitlines()[0].strip()

    code, printed = run_command(
        monkeypatch,
        capsys,
        disposition_command,
        "--proof",
        str(p1),
        "--proof-out",
        str(p2),
        "--out",
        str(chief_path),
        "--address",
        "m.py@b2",
        "--ruling",
        "recast",
        "--prose",
        f"@{prose_file}",
        "--reason",
        f"@{reason_file}",
        "--cite",
        "m.py:1",
        "--verbatim",
        first_line,
        "--repo",
        str(repo),
    )
    assert code == report.OK, printed
    assert chief_path.is_file()
    closed, why = load_proof(p2)
    assert closed is not None and not why
    by_addr = {p.address: p for p in closed.places}
    assert by_addr["m.py@b1"].text == DOS
    assert by_addr["m.py@b2"].text == "# FINAL\n# five\n# six"
    chief, why = ChiefCopy.deserialize(
        str(chief_path), json.loads(chief_path.read_text(encoding="utf-8"))
    )
    assert chief is not None and not why
    assert chief.format == CHIEF_COPY_FORMAT

    # No-address `disposition --out` emits through DispositionsWritten.
    chief_again = tmp_path / "4c_chief_again.json"
    code, printed = run_command(
        monkeypatch,
        capsys,
        disposition_command,
        "--proof",
        str(p2),
        "--out",
        str(chief_again),
    )
    assert code == report.OK, printed
    assert chief_again.is_file()
    assert json.loads(chief_again.read_text(encoding="utf-8")) == chief.serialize()


def test_stage_close_builds_set_proof_and_open_writes_views_and_prints_roots(
    tmp_path: Path, monkeypatch, capsys
):
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE})
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / "a.py"]).binder
    topology = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [("block-context", 1), ("function-context", 1)]),
        ],
        initial,
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("a.py",), repo) == []
    jacket_file = run_dir / JACKET_FILE
    lines_4a, reasons_4a = open_stage(jacket_file, "4a", repo)
    assert reasons_4a == [], reasons_4a
    assert (
        f"manuscript root {repo.resolve()}; proof root {repo.resolve()}" in lines_4a[0]
    )

    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    for stored in jacket.stages["4a"].dispatched:
        _fill_copy(
            resolved_path(stored, jacket_file),
            {"a.py@b1": a_patch("a.py@b1", "one", "ONE", "# ONE\n# two\n# three\n")},
        )

    chief_4a = tmp_path / "4a_chief.json"
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4a",
        "--proof-out",
        str(tmp_path / "4a_proof0.json"),
        "--chief-out",
        str(chief_4a),
        with_stderr=True,
    )
    assert code == report.OK, printed
    assert chief_4a.is_file()

    code, printed = run_command(
        monkeypatch,
        capsys,
        stage_command,
        "close",
        "--jacket",
        str(jacket_file),
        "--stage",
        "4a",
        "--chief",
        str(chief_4a),
        with_stderr=True,
    )
    assert code == 0, printed
    proof_4a_dir = run_dir / "proof_4a"
    assert (proof_4a_dir / "pages" / "a.py").is_file()
    assert (proof_4a_dir / "views" / "a.py.diff").is_file()
    assert (proof_4a_dir / "imprimatur.json").is_file()

    lines_4c, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == [], reasons_4c
    root_4c = run_dir / "root4c"
    assert (
        f"manuscript root {repo.resolve()}; proof root {root_4c.resolve()}"
        in lines_4c[0]
    )
    assert not (root_4c / "a.py.diff").exists()
    assert (run_dir / "views4c" / "a.py.diff").is_file()
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    for stored in jacket.stages["4c"].dispatched:
        _fill_copy(
            resolved_path(stored, jacket_file),
            {"a.py@b1": a_clean("a.py@b1")},
        )
    chief_4c = tmp_path / "4c_chief.json"
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4c",
        "--proof-out",
        str(tmp_path / "4c_proof0.json"),
        "--chief-out",
        str(chief_4c),
        with_stderr=True,
    )
    assert code == report.OK, printed
    assert close_stage(jacket_file, "4c", chief_4c) == []
    assert (run_dir / "proof_4c" / "imprimatur.json").is_file()
    lines_replay, reasons_replay = replay(jacket_file, repo, tmp_path / "final_out")
    assert reasons_replay == [], reasons_replay
    assert lines_replay
    assert (tmp_path / "final_out" / "pages" / "a.py").is_file()
    assert (tmp_path / "final_out" / "views" / "a.py.diff").is_file()


def test_turn_command_emits_chief_out_when_settled(tmp_path: Path, monkeypatch, capsys):
    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting(
                        "m.py@b1", "one", "# ONE\n# two\n# three\n"
                    )
                },
                "function-context": {"m.py@b1": a_clean("m.py@b1")},
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    p0 = tmp_path / "p0.json"
    save_proof(p0, collated.proof)
    ans = tmp_path / "ans.json"
    ans.write_text(
        json.dumps(
            {
                "function-context": [
                    {
                        "address": "m.py@b1",
                        "instruction": "clean",
                        "reason": "agreed",
                        "sources": _cite(repo),
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    chief_out = tmp_path / "chief.json"
    code, printed = run_command(
        monkeypatch,
        capsys,
        turn_command,
        "--proof",
        str(p0),
        "--answers",
        f"function-context={ans}",
        "--proof-out",
        str(tmp_path / "p1.json"),
        "--chief-out",
        str(chief_out),
    )
    assert code == report.OK, printed
    assert chief_out.is_file()
    chief, why = ChiefCopy.deserialize(
        str(chief_out), json.loads(chief_out.read_text(encoding="utf-8"))
    )
    assert chief is not None and not why
    assert chief.format == CHIEF_COPY_FORMAT


def test_synthesize_chief_copy_refuses_uncited_synthetic_proof(tmp_path: Path):
    from comment_review.flows.chief_copy import synthesize_chief_copy

    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    copies = [
        returned(wire)
        for wire in copies_over(
            binder, {"block-context": {"m.py@b1": a_clean("m.py@b1")}}
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    uncited_place = deepcopy(collated.proof.places[0])
    uncited_place.filed = []
    uncited_place.answers = {}
    uncited_place.disposition = None
    uncited_place.state = State.STANDS
    uncited_place.text = "# changed without sources\n"
    synthetic = replace(collated.proof, places=(uncited_place,))
    with pytest.raises(
        CannotTranscribe,
        match=r"m\.py@b1: chief copy place has no cited sources -- rule with --cite",
    ):
        synthesize_chief_copy(synthetic, repo)


def test_synthesize_chief_copy_preserves_proof_wrap_width(tmp_path: Path):
    from comment_review.flows.chief_copy import synthesize_chief_copy

    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    copies = [
        returned({**wire, "wrap_width": 72})
        for wire in copies_over(
            binder, {"block-context": {"m.py@b1": a_clean("m.py@b1")}}
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    assert collated.proof.wrap_width == 72
    chief = synthesize_chief_copy(collated.proof, repo)
    assert chief.wrap_width == 72


def test_cross_stage_move_escalation_emits_contested_and_advised_note(
    tmp_path: Path, monkeypatch, capsys
):
    repo = tmp_path / "repo"
    a_real_binder_over(repo, {"a.py@b1": BASE})
    (repo / "n.py").write_text(
        "v0 = 0\n# dest\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    git_in(repo, "init", "-q")
    git_in(repo, "config", "core.autocrlf", "false")
    git_in(repo, "add", ".")
    git_in(repo, "commit", "-q", "-m", "fixture")

    initial = gather(repo.resolve(), [repo / "a.py", repo / "n.py"]).binder
    topology = compose(
        [
            ("4a", [("ownership-context", 1)]),
            ("4c", [("block-context", 1), ("function-context", 1)]),
        ],
        initial,
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    assert put_topology(run_dir, topology, "HEAD", ("a.py", "n.py"), repo) == []
    jacket_file = run_dir / JACKET_FILE
    _, reasons_4a = open_stage(jacket_file, "4a", repo)
    assert reasons_4a == []
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    mark_b1 = a_patch("a.py@b1", "one", "ONE", "# ONE\n# two\n# three\n")
    mark_b1["reason"] = "ownership settled move"
    _fill_copy(
        resolved_path(jacket.stages["4a"].dispatched[0], jacket_file),
        {"a.py@b1": mark_b1, "n.py@b1": a_clean("n.py@b1")},
    )
    chief_4a = tmp_path / "4a_chief.json"
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4a",
        "--proof-out",
        str(tmp_path / "4a_proof0.json"),
        "--chief-out",
        str(chief_4a),
        with_stderr=True,
    )
    assert code == report.OK, printed
    assert close_stage(jacket_file, "4a", chief_4a) == []

    _, reasons_4c = open_stage(jacket_file, "4c", repo)
    assert reasons_4c == []
    jacket, _ = load_jacket(jacket_file)
    assert jacket is not None
    move_mark = a_move(
        "a.py@b1",
        "n.py@b1",
        change="# ONE\n# two\n# three",
        reads="# dest\n# ONE\n# two\n# three\n",
    )
    for stored in jacket.stages["4c"].dispatched:
        _fill_copy(
            resolved_path(stored, jacket_file),
            {"a.py@b1": move_mark, "n.py@b1": a_clean("n.py@b1")},
        )
    code, printed = run_command(
        monkeypatch,
        capsys,
        collate_command,
        "--jacket",
        str(jacket_file),
        "--stage",
        "4c",
        "--proof-out",
        str(tmp_path / "4c_proof0.json"),
        with_stderr=True,
    )
    assert code == report.ESCALATIONS, printed
    assert "contested a.py@b1 -> n.py@b1: copy-chief (placement)" in printed
    assert "for the chief -- advisory notes:" in printed
    assert "stage 4a: ownership settled move" in printed
    loaded_4c, why = load_proof(tmp_path / "4c_proof0.json")
    assert loaded_4c is not None and not why
    assert loaded_4c.moves[0].placement is Placement.CONTESTED


def test_composed_sides_clears_when_two_roles_rewrite_to_identical_text(
    tmp_path: Path,
):
    from comment_review.flows.chief_copy import synthesize_chief_copy

    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting(
                        "m.py@b1", "one", "# ONE\n# two\n# three\n"
                    )
                },
                "function-context": {
                    "m.py@b1": a_correct_setting(
                        "m.py@b1", "three", "# one\n# two\n# THREE\n"
                    )
                },
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    p0 = collated.proof.places[0]
    assert set(p0.composed_sides) == {"block-context", "function-context"}

    cite = _cite(repo)
    same = "# ONE\n# two\n# THREE\n"
    answers = {
        role: [
            {
                "address": "m.py@b1",
                "anchor": p0.anchor,
                "question": "composition",
                "instruction": "patch",
                "reason": "align on same wording",
                "sources": cite,
                "change": same,
            }
        ]
        for role in ("block-context", "function-context")
    }
    out, settled = handle(AnswersReturned(collated.proof, answers, repo))
    assert settled is not None, out
    p1 = settled.proof.places[0]
    assert p1.state is State.AGREED
    assert p1.composed_sides == {}

    chief = synthesize_chief_copy(settled.proof, repo)
    chief_place = next(
        p for s in chief.sheets for p in s.places if p.address == "m.py@b1"
    )
    assert chief_place.composed_sides == {}
    views_dir = tmp_path / "views"
    views_dir.mkdir()
    proof_views.save_replay(
        views_dir,
        repo,
        [
            proof_views.StageView(
                places=(chief_place,),
                only=None,
                paths={"m.py": "m.py"},
                readings={"m.py": chief.sheets[0].reading},
            )
        ],
    )
    assert not (views_dir / "m.py.diff3").exists()


def test_composed_sides_populated_when_bystander_patches_single_proposer(
    tmp_path: Path,
):
    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting(
                        "m.py@b1", "one", "# ONE\n# two\n# three\n"
                    )
                },
                "function-context": {"m.py@b1": a_clean("m.py@b1")},
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out
    p0 = collated.proof.places[0]
    assert p0.composed_sides == {}

    cite = _cite(repo)
    answers = {
        "function-context": [
            {
                "address": "m.py@b1",
                "anchor": p0.anchor,
                "question": "composition",
                "instruction": "patch",
                "reason": "update line three too",
                "sources": cite,
                "change": "# one\n# two\n# THREE\n",
            }
        ]
    }
    out, turned = handle(AnswersReturned(collated.proof, answers, repo))
    assert turned is not None, out
    p1 = turned.proof.places[0]
    assert p1.state is State.COMPOSED
    assert p1.composed_sides == {
        "block-context": "# ONE\n# two\n# three\n",
        "function-context": "# one\n# two\n# THREE\n",
    }


def test_chief_place_set_refuses_anchor_line_and_allows_sentinel():
    _, why = ChiefPlace.deserialize(
        "chief.json:m.py@b1",
        {
            "address": "m.py@b1",
            "anchor": "v0 = 0",
            "outcome": "set",
            "base": "# old\n",
            "text": "# updated\nv0 = 0\n",
            "roles": ["block-context"],
            "reason": "fix",
            "sources": [{"cite": "m.py:1", "verbatim": "v0 = 0"}],
        },
    )
    assert any("anchor's own line of code" in one for one in why), why

    ok, s_why = ChiefPlace.deserialize(
        "chief.json:m.py@a0",
        {
            "address": "m.py@a0",
            "anchor": "<module>",
            "outcome": "set",
            "base": '"""Old."""\n',
            "text": '"""Documents <module> invariants."""\n',
            "roles": ["module-context"],
            "reason": "clarify",
            "sources": [{"cite": "m.py:1", "verbatim": '"""Old."""'}],
        },
    )
    assert ok is not None and s_why == []


def test_persist_round_leaves_stage_proof_untouched_when_chief_synthesis_fails(
    tmp_path: Path, capsys
):
    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"m.py@b1": BASE})
    copies = [
        returned(wire)
        for wire in copies_over(
            binder, {"block-context": {"m.py@b1": a_clean("m.py@b1")}}
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None, out

    run_dir = tmp_path / "run"
    stage_proof_dir = run_dir / "proof_4c"
    sentinel_file = stage_proof_dir / "pages" / "m.py"
    sentinel_file.parent.mkdir(parents=True)
    sentinel_text = "# prior proof\n"
    sentinel_file.write_text(sentinel_text, encoding="utf-8")

    proof_out = run_dir / "4c_proof0.json"
    chief_out = run_dir / "4c_chief.json"
    batch_out = run_dir / "4c_batch1.json"
    # Passing root=None forces chief synthesis refusal (UNREADABLE).
    code = report.persist_round(
        report.OK,
        out,
        collated.proof,
        proof_out=str(proof_out),
        chief_out=str(chief_out),
        root=None,
        batch_out=str(batch_out),
        batch={"block-context": [{"address": "m.py@b1"}]},
        summary="should not print",
    )
    got = capsys.readouterr()
    assert code == report.UNREADABLE
    assert sentinel_file.read_text(encoding="utf-8") == sentinel_text
    assert not proof_out.exists()
    assert not chief_out.exists()
    assert not batch_out.exists()
    assert got.out == ""
    assert "no checkout root to synthesize chief copy" in got.err


def test_transcribe_copy_uses_manuscript_sha_for_out_of_scope_move_arrival(
    tmp_path: Path,
):
    from comment_review.machine.repo import read_source

    manuscript = tmp_path / "manuscript"
    stage_root = tmp_path / "stage_root"
    stage_root.mkdir(parents=True)
    binder = a_real_binder_over(manuscript, {"a.py@b1": BASE})
    (manuscript / "b.py").write_text("# dest\ny = 1\n", encoding="utf-8")
    (stage_root / "a.py").write_text(
        (manuscript / "a.py").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (stage_root / "b.py").write_text("# stage mutated dest\ny = 1\n", encoding="utf-8")

    move = a_move(
        "a.py@b1",
        "b.py@b1",
        change=BASE,
        reads="# stage mutated dest\n" + BASE,
    )
    first_line = (stage_root / "a.py").read_text(encoding="utf-8").splitlines()[0]
    move["sources"] = [{"cite": "a.py:1", "verbatim": first_line}]
    wire = copies_over(
        binder,
        {"ownership-context": {"a.py@b1": move}},
    )[0]
    copy, why = EditCopy.deserialize("copy.json", wire)
    assert copy is not None and why == []

    transcription = transcribe_copy(copy, stage_root, manuscript_root=manuscript)
    by_path = {s.path: s.sha for s in transcription.docket.schedules}
    assert by_path["b.py"] == read_source(manuscript / "b.py").sha
    assert by_path["b.py"] != read_source(stage_root / "b.py").sha

    # Corrupt UTF-8 in manuscript_root / "b.py" is converted to CannotTranscribe.
    (manuscript / "b.py").write_bytes(b"\xff\xfeinvalid")
    with pytest.raises(CannotTranscribe):
        transcribe_copy(copy, stage_root, manuscript_root=manuscript)


def test_multi_mover_differing_snippets_emit_one_chief_move_each_and_preserve_lost(
    tmp_path: Path,
):
    from comment_review.flows.chief_copy import synthesize_chief_copy

    repo = tmp_path / "repo"
    binder = a_real_binder_over(
        repo,
        {
            "m.py@b1": "# Keep.\n# First moved.\n# Second moved.\n",
            "n.py@b1": "# Dest.\n",
        },
    )
    move_a = a_move(
        "m.py@b1",
        "n.py@b1",
        change="# First moved.",
        reads="# First moved.\n# Dest.\n",
    )
    move_a["reason"] = "move first sentence"
    move_b = a_move(
        "m.py@b1",
        "n.py@b1",
        change="# Second moved.",
        reads="# Dest.\n# Second moved.\n",
    )
    move_b["reason"] = "move second sentence"
    copies = [
        returned(wire)
        for wire in copies_over(
            binder,
            {
                "block-context": {"m.py@b1": move_a, "n.py@b1": a_clean("n.py@b1")},
                "function-context": {"m.py@b1": move_b, "n.py@b1": a_clean("n.py@b1")},
            },
        )
    ]
    out, collated = handle(CopiesReturned("4c", copies, binder, repo))
    assert collated is not None and collated.batch is not None, out
    cite = _cite(repo, "m.py")
    answers = {
        role: [
            {
                "address": slot["address"],
                "anchor": slot["anchor"],
                "question": slot["question"],
                "instruction": "clean",
                "reason": "accept composed",
                "sources": cite,
            }
            for slot in slots
        ]
        for role, slots in collated.batch.items()
    }
    out, closed = handle(AnswersReturned(collated.proof, answers, repo))
    assert closed is not None and closed.batch is None, out

    chief = synthesize_chief_copy(closed.proof, repo)
    assert [
        (m.origin, m.destination, m.snippet, m.roles, m.reason) for m in chief.moves
    ] == [
        (
            "m.py@b1",
            "n.py@b1",
            "# First moved.",
            ("block-context",),
            "move first sentence",
        ),
        (
            "m.py@b1",
            "n.py@b1",
            "# Second moved.",
            ("function-context",),
            "move second sentence",
        ),
    ]
    back, problems = ChiefCopy.deserialize("chief", chief.serialize())
    assert back == chief and problems == []

    with pytest.raises(CannotApprove, match="both ends") as exc_orig:
        transcribe_chief(chief, repo, only=("m.py@b1",))
    assert len(exc_orig.value.reasons) == 1
    with pytest.raises(CannotApprove, match="both ends") as exc_dest:
        transcribe_chief(chief, repo, only=("n.py@b1",))
    assert len(exc_dest.value.reasons) == 1
    whole = transcribe_chief(chief, repo, only=("m.py@b1", "n.py@b1"))
    assert len(whole.docket.schedules) == 2

    drafts = tmp_path / "drafts"
    drafts.mkdir()
    (drafts / "m.py").write_text(
        "v0 = 0\n# Keep.\nv1 = 1\n", encoding="utf-8", newline="\n"
    )
    (drafts / "n.py").write_text(
        "v0 = 0\n# First moved.\n# Dest.\n# Second moved.\nv1 = 1\n",
        encoding="utf-8",
        newline="\n",
    )
    assert lost_sentences(repo, [drafts], [chief]) == []

    (drafts / "n.py").write_text(
        "v0 = 0\n# First moved.\n# Dest.\nv1 = 1\n",
        encoding="utf-8",
        newline="\n",
    )
    assert lost_sentences(repo, [drafts], [chief]) == [("m.py", "Second moved.")]


def test_add_and_move_raw_text_refuse_target_anchor_line_at_admission(
    tmp_path: Path,
):
    from comment_review.desk.proof.mark import read_mark
    from comment_review.flows.verify import admit

    parsed_add, add_why = read_mark(
        "m.py@a1",
        {
            "address": "m.py@a1",
            "anchor": "def foo():",
            "instruction": "add",
            "claim": {"missing": "extra", "anchor": "`foo`"},
            "reason": "document foo",
            "sources": [{"cite": "m.py:1", "verbatim": "def foo():"}],
            "change": '"""Extra."""',
            "raw_text": '"""Old.\nExtra.\ndef foo():\n"""\n',
        },
    )
    assert parsed_add is None
    assert any("anchor's own line of code" in one for one in add_why), add_why

    repo = tmp_path / "repo"
    binder = a_real_binder_over(repo, {"a.py@b1": BASE})
    (repo / "b.py").write_text(
        'def foo():\n    """Old."""\n    return 1\n', encoding="utf-8"
    )
    move = a_move(
        "a.py@b1",
        "b.py@a1",
        change=BASE,
        reads='"""Old.\nMoved note.\ndef foo():\n"""\n',
    )
    first_line = (repo / "a.py").read_text(encoding="utf-8").splitlines()[0]
    move["sources"] = [{"cite": "a.py:1", "verbatim": first_line}]
    wire = copies_over(binder, {"ownership-context": {"a.py@b1": move}})[0]
    copy, why = EditCopy.deserialize("copy.json", wire)
    assert copy is not None and why == []
    admission = admit([copy], repo)
    assert any(
        "anchor's own line of code" in one.message for one in admission.problems
    ), admission.problems
