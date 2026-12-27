"""The bus: one message in, the fold's events and what the stage saves out."""

from copy import deepcopy
from dataclasses import replace

import pytest
from helpers import (
    TYPOS,
    a_clean,
    a_correct,
    a_correct_citing,
    a_correct_setting,
    a_move,
    a_patch,
    a_query,
    a_real_binder_over,
    a_source,
    an_add,
    chief_docket_of,
    copies_over,
    patched,
    returned,
)

from comment_review.binder.page import Page
from comment_review.desk import report as events
from comment_review.desk.proof.answer import Question
from comment_review.desk.proof.mark import BlankMark, MoveMark, Shape, Touch
from comment_review.desk.proof.master_proof import MasterProof
from comment_review.desk.proof.place import Place
from comment_review.desk.proof.sheet import Sheet
from comment_review.desk.proof.state import State
from comment_review.desk.stages import COMPACT, Dispatch, Kind, Role, Stage
from comment_review.flows.bus import (
    AnswersReturned,
    CopiesReturned,
    DispositionsWritten,
    handle,
    turn_of,
)
from comment_review.flows.human import HumanLedger, QuestionRecord
from comment_review.flows.page_for import page_of
from comment_review.flows.proof_io import load_proof, save_proof
from comment_review.flows.revise import pull

BASE = "# one\n# two\n# three"
OTHER = "# four\n# five\n# six"
CORRECTED = "# one\n# TWO\n# three"


@pytest.mark.parametrize("route", ["answers", "dispositions"])
@pytest.mark.parametrize(
    "fault",
    ["sheet", "contradictory", "installed", "destination-changed"],
)
def test_resumed_context_refusal_precedes_addresses_without_mutation(
    tmp_path, monkeypatch, route, fault
):
    proof = _collated(tmp_path).proof
    if fault in ("sheet", "contradictory"):
        copy = proof.edit_copies[0]
        context = copy.sheets[0].reading
        sheet = replace(
            copy.sheets[0],
            reading=None
            if fault == "sheet"
            else replace(context, reader="another-reader"),
        )
        proof = replace(
            proof, edit_copies=(replace(copy, sheets=(sheet,)), *proof.edit_copies[1:])
        )
    elif fault == "installed":
        from conftest import install_another_reader

        install_another_reader(monkeypatch)
    else:
        context = proof.page_readings["m.py"]
        proof = replace(
            proof,
            page_shas={"extra.py": "unchanged"},
            page_readings={
                **proof.page_readings,
                "extra.py": replace(context, reader="another-reader"),
            },
        )
    answers = _both_hold()
    rulings = [
        {"address": PLACE, "answer": "recast", "prose": RECAST, "reason": "combined"}
    ]
    message = (
        AnswersReturned(proof, answers, tmp_path / "repo")
        if route == "answers"
        else DispositionsWritten(proof, rulings)
    )
    before = deepcopy(message)
    source = tmp_path / "repo" / "m.py"
    source_before = source.read_bytes()

    def forbidden(*args, **kwargs):
        pytest.fail("saved metadata was not admitted before address work")

    for name in (
        "_places_on",
        "_moves_on",
        "moves_in",
        "turn_of",
        "answers_of",
        "read_disposition",
        "Fold",
    ):
        monkeypatch.setattr(f"comment_review.flows.bus.{name}", forbidden)
    out, result = handle(message)
    assert result is None
    assert any("regather" in why for _, _, why in _refusals(out))
    assert message == before
    assert source.read_bytes() == source_before


@pytest.mark.parametrize("target", ["copy", "stage", "received"])
@pytest.mark.parametrize("fault", ["missing", "changed"])
def test_initial_context_refusal_precedes_address_work(
    tmp_path, monkeypatch, target, fault
):
    binder = a_real_binder_over(tmp_path, {"m.py@b1": BASE})
    copies = [
        returned(wire)
        for wire in copies_over(
            binder, {"block-context": {"m.py@b1": a_clean("m.py@b1")}}
        )
    ]
    received = binder
    context = binder.pages[0].reading
    changed = None if fault == "missing" else replace(context, reader="another-reader")
    if target == "copy":
        copies[0] = replace(
            copies[0], sheets=(replace(copies[0].sheets[0], reading=changed),)
        )
    elif target == "stage":
        binder = replace(binder, pages=(replace(binder.pages[0], reading=changed),))
    else:
        received = replace(
            received, pages=(replace(received.pages[0], reading=changed),)
        )
    message = CopiesReturned("4c", copies, binder, tmp_path, binders=(received,))
    before = repr(message)

    def forbidden(*args, **kwargs):
        pytest.fail("address-dependent work preceded context admission")

    for name in (
        "verify_report",
        "_texts_at",
        "_resolution_problems",
        "_required_places",
        "_coverage_problems",
        "_received_problems",
        "bases_and_anchors",
        "held_at",
        "places_of",
        "Fold",
    ):
        monkeypatch.setattr(f"comment_review.flows.verify.{name}", forbidden)
    out, result = handle(message)
    assert result is None
    owner = "" if target == "stage" else "block-context"
    assert any(
        role == owner and "regather" in why and "m.py" in why
        for role, _, why in _refusals(out)
    )
    assert repr(message) == before


@pytest.mark.parametrize("target", ["stage", "received"])
def test_initial_context_admits_binders_without_copies(tmp_path, monkeypatch, target):
    binder = a_real_binder_over(tmp_path, {"m.py@b1": BASE})
    invalid = replace(binder, pages=(replace(binder.pages[0], reading=None),))
    message = CopiesReturned(
        "4c",
        [],
        invalid if target == "stage" else replace(binder, pages=()),
        tmp_path,
        binders=(invalid,) if target == "received" else (),
    )

    def forbidden(*args, **kwargs):
        pytest.fail("empty-copy metadata refusal reached address work")

    monkeypatch.setattr("comment_review.flows.verify._required_places", forbidden)
    monkeypatch.setattr("comment_review.flows.verify.Fold", forbidden)
    out, result = handle(message)
    assert result is None
    assert any("m.py" in why and "regather" in why for _, _, why in _refusals(out))


def test_initial_context_refuses_an_installed_change_with_unchanged_source(
    tmp_path, monkeypatch
):
    from conftest import install_another_reader

    binder = a_real_binder_over(tmp_path, {"m.py@b1": BASE})
    copies = [
        returned(wire)
        for wire in copies_over(
            binder, {"block-context": {"m.py@b1": a_clean("m.py@b1")}}
        )
    ]
    install_another_reader(monkeypatch)

    def forbidden(*args, **kwargs):
        pytest.fail("changed installed metadata reached source verification")

    monkeypatch.setattr("comment_review.flows.verify.verify_report", forbidden)
    monkeypatch.setattr("comment_review.flows.verify._required_places", forbidden)
    out, result = handle(CopiesReturned("4c", copies, binder, tmp_path))
    assert result is None
    assert any("differs" in why and "regather" in why for _, _, why in _refusals(out))


def test_initial_context_accepts_mixed_languages_empty_sources_and_no_copies(tmp_path):
    from comment_review.binder.binder import bind
    from comment_review.flows.distribute import seed

    other = "n.rs"

    (tmp_path / "m.py").write_text("", encoding="utf-8")
    (tmp_path / other).write_text("const value = 1;\n", encoding="utf-8")
    pages: list[Page] = []
    for path in ("m.py", other):
        page = page_of(tmp_path / path, path)
        assert isinstance(page, Page)
        pages.append(page)
    binder = bind(pages, {"root": str(tmp_path)})
    copy = returned(seed(binder, "block-context"))
    out, result = handle(
        CopiesReturned("4c", [copy], binder, tmp_path, binders=(binder,))
    )
    assert result is not None, _refusals(out)
    assert result.proof.places == ()
    empty = replace(binder, pages=())
    out, result = handle(CopiesReturned("4c", [], empty, tmp_path, binders=()))
    assert result is not None, _refusals(out)


@pytest.mark.parametrize("reverse", (False, True))
def test_two_moves_keep_both_origins_and_one_arrival_after_proof_reload(
    tmp_path, reverse
):
    root = tmp_path / "repo"
    paragraphs = {
        "m.py@b1": "# one\n# first",
        "m.py@b2": "# two\n# second",
        "m.py@b3": "# destination",
    }
    binder = a_real_binder_over(root, paragraphs)
    arrival = "# first\n# second\n# destination"
    marks = {
        "m.py@b1": a_move("m.py@b1", "m.py@b3", change="# first", reads=arrival),
        "m.py@b2": a_move("m.py@b2", "m.py@b3", change="# second", reads=arrival),
        "m.py@b3": a_clean("m.py@b3"),
    }
    if reverse:
        marks = dict(reversed(list(marks.items())))
    copies = [returned(wire) for wire in copies_over(binder, {"block-context": marks})]
    out, result = handle(CopiesReturned("4c", copies, binder, root, None))
    assert result is not None, _refusals(out)
    # One role read both moves, so each waits on the chief's placement ruling.
    rulings = [
        {
            "address": origin,
            "to": "m.py@b3",
            "answer": "taken_in",
            "side": "block-context",
            "reason": "as filed",
        }
        for origin in ("m.py@b1", "m.py@b2")
    ]
    out, result = handle(DispositionsWritten(result.proof, rulings))
    assert result is not None, _refusals(out)
    reloaded, why = MasterProof.deserialize("proof", result.proof.serialize())
    assert reloaded is not None, why
    assert {move.key for move in reloaded.moves} == {
        "m.py@b1 -> m.py@b3",
        "m.py@b2 -> m.py@b3",
    }
    destination = next(place for place in reloaded.places if place.address == "m.py@b3")
    arrivals = [one for one in destination.filed if one.touch is Touch.DESTINATION]
    assert len(arrivals) == 2
    assert {
        one.mark.address: one.mark.change
        for one in arrivals
        if isinstance(one.mark, MoveMark)
    } == {
        "m.py@b1": "# first",
        "m.py@b2": "# second",
    }
    for one in arrivals:
        assert one.source is not None
        copy, sheet, mark = one.source
        assert (
            one.mark is reloaded.edit_copies[copy - 1].sheets[sheet - 1].marks[mark - 1]
        )
    schedules = chief_docket_of(reloaded, root).schedules
    assert {
        one.cue: one.text for schedule in schedules for one in schedule.alterations
    } == {"b1": "# one", "b2": "# two", "b3": arrival}


@pytest.mark.parametrize("reverse", (False, True))
@pytest.mark.parametrize("shape", ("outside-my-role", "unable-to-determine"))
def test_two_moves_and_composition_deferral_reasks_bystander(tmp_path, reverse, shape):
    root = tmp_path / "repo"
    paragraphs = {
        "m.py@b1": "# one\n# first",
        "m.py@b2": "# two\n# second",
        "m.py@b3": "# destination",
        "m.py@b4": BASE,
    }
    binder = a_real_binder_over(root, paragraphs)
    original_bytes = (root / "m.py").read_bytes()
    arrival = "# first\n# second\n# destination"
    by_role = {
        "block-context": {
            "m.py@b1": a_move("m.py@b1", "m.py@b3", change="# first", reads=arrival),
            "m.py@b2": a_move("m.py@b2", "m.py@b3", change="# second", reads=arrival),
            "m.py@b3": a_clean("m.py@b3"),
            "m.py@b4": a_correct_setting("m.py@b4", "one", "# ONE\n# two\n# three"),
        },
        "function-context": {
            **{address: a_clean(address) for address in paragraphs},
            "m.py@b4": a_correct_setting("m.py@b4", "three", "# one\n# two\n# THREE"),
        },
        "module-context": {address: a_clean(address) for address in paragraphs},
    }
    if reverse:
        by_role = {
            role: dict(reversed(list(marks.items())))
            for role, marks in reversed(list(by_role.items()))
        }
    out, result = handle(
        CopiesReturned(
            "4c",
            [returned(wire) for wire in copies_over(binder, by_role)],
            binder,
            root,
            None,
        )
    )
    assert result is not None and result.batch is not None, out
    assert len(result.proof.moves) == 2
    answers = {}
    for role, slots in result.batch.items():
        answers[role] = []
        for slot in slots:
            defer = role == "block-context" and slot["address"] == "m.py@b4"
            entry = _answer(
                slot["address"],
                "query"
                if defer
                else "agree"
                if slot["question"] == "placement"
                else "clean",
                "defer" if defer else "accept",
                **({"to": slot["to"]} if "to" in slot else {}),
                **(
                    {
                        "claim": {
                            "shape": shape,
                            "attempted": "read",
                            "settles": "function-context",
                        }
                    }
                    if defer
                    else {}
                ),
            )
            answers[role].append(entry)
    out, placed = handle(AnswersReturned(result.proof, answers, root))
    assert placed is not None and placed.batch is not None, out
    path = tmp_path / "proof.json"
    save_proof(path, placed.proof)
    reloaded, why = load_proof(path)
    assert reloaded is not None, why
    deferred = next(place for place in reloaded.places if place.address == "m.py@b4")
    assert deferred.sides == {"function-context": "# one\n# two\n# THREE"}
    assert deferred.text == "# one\n# two\n# THREE"
    assert deferred.owed == ("module-context",)
    assert deferred.answers[1]["block-context"].serialize()["claim"]["shape"] == shape
    assert {slot["address"] for slots in placed.batch.values() for slot in slots} == {
        "m.py@b1",
        "m.py@b2",
        "m.py@b3",
        "m.py@b4",
    }
    clean_answers = {
        role: [_answer(slot["address"], "clean", "accept") for slot in slots]
        for role, slots in placed.batch.items()
    }
    out, closed = handle(AnswersReturned(reloaded, clean_answers, root))
    assert closed is not None and closed.batch is None, out
    save_proof(path, closed.proof)
    proof, why = load_proof(path)
    assert proof is not None, why
    assert {move.key for move in proof.moves} == {
        "m.py@b1 -> m.py@b3",
        "m.py@b2 -> m.py@b3",
    }
    pulled = pull(chief_docket_of(proof, root), root, tmp_path / "revise")
    assert pulled.refusals == []
    expected = (
        b"v0 = 0\n# one\nv1 = 1\n# two\nv2 = 2\n"
        b"# first\n# second\n# destination\nv3 = 3\n"
        b"# one\n# two\n# THREE\nv4 = 4\n"
    )
    assert (pulled.root / "m.py").read_bytes() == expected
    assert (root / "m.py").read_bytes() == original_bytes


def _message(tmp_path, by_role):
    root = tmp_path / "repo"
    binder = a_real_binder_over(root, {"m.py@b1": BASE, "m.py@b2": OTHER})
    copies = [returned(wire) for wire in copies_over(binder, by_role)]
    return CopiesReturned("4c", copies, binder, root, None)


TWO_ROLES = {
    "block-context": {
        "m.py@b1": a_correct_setting("m.py@b1", "two", CORRECTED),
        "m.py@b2": a_clean("m.py@b2"),
    },
    "function-context": {
        "m.py@b1": a_clean("m.py@b1"),
        "m.py@b2": a_clean("m.py@b2"),
    },
}


def test_a_committed_fold_says_what_it_settled_and_what_it_carries(tmp_path):
    """`decision-log.md Process: #180`: the place the other role read but has
    not seen a text for is carried to it; the place they both cleaned settles
    on the paragraph as it stands."""
    out, result = handle(_message(tmp_path, TWO_ROLES))
    assert events.Decided("m.py@b2") in out
    assert (
        events.CarriedForward(
            "m.py@b1", State.COMPOSED, Question.COMPOSITION, ("function-context",)
        )
        in out
    )
    assert events.Committed() in out
    assert result is not None


def test_a_committed_fold_carries_its_places_on_the_proof(tmp_path):
    _out, result = handle(_message(tmp_path, TWO_ROLES))
    assert result is not None
    assert len(result.proof.places) == 2
    for entry in result.proof.places:
        place, why = Place.deserialize(
            "a place", entry.serialize(), result.proof.edit_copies
        )
        assert place is not None, why
        assert place == entry


def test_the_proof_holds_a_proposal_awaiting_another_role(tmp_path):
    _out, result = handle(_message(tmp_path, TWO_ROLES))
    assert result is not None
    place = next(p for p in result.proof.places if p.address == "m.py@b1")
    assert place.state == "composed"
    assert place.text == CORRECTED


COMPOSE_ROLES = {
    "block-context": {
        "m.py@b1": a_correct_setting("m.py@b1", "one", "# ONE\n# two\n# three"),
        "m.py@b2": a_clean("m.py@b2"),
    },
    "function-context": {
        "m.py@b1": a_correct_setting("m.py@b1", "three", "# one\n# two\n# THREE"),
        "m.py@b2": a_clean("m.py@b2"),
    },
}
COMPOSED = "# ONE\n# two\n# THREE"


def test_the_proof_holds_the_composed_text(tmp_path):
    out, result = handle(_message(tmp_path, COMPOSE_ROLES))
    assert result is not None
    assert (
        events.CarriedForward(
            "m.py@b1",
            State.COMPOSED,
            Question.COMPOSITION,
            ("block-context", "function-context"),
        )
        in out
    )
    place = next(p for p in result.proof.places if p.address == "m.py@b1")
    assert place.state == "composed"
    assert place.text == COMPOSED


def test_a_copy_from_another_tree_rolls_the_fold_back(tmp_path):
    """`decision-log.md Process: #178`: copies gathered from different trees
    share no address space, so there is no fold between them."""
    message = _message(
        tmp_path,
        {
            "block-context": {
                "m.py@b1": a_correct_setting("m.py@b1", "two", CORRECTED),
                "m.py@b2": a_clean("m.py@b2"),
            },
            "function-context": {
                "m.py@b1": a_clean("m.py@b1"),
                "m.py@b2": a_clean("m.py@b2"),
            },
        },
    )
    odd = message.copies[1]
    message.copies[1] = replace(odd, read_from={"root": "somewhere/else"})
    out, result = handle(message)
    assert result is None
    refused = [one for one in out if isinstance(one, events.Refused)]
    assert [one.role for one in refused] == ["function-context"]
    assert refused[0].address == ""
    assert "somewhere/else" in refused[0].reasons[0]
    assert any(isinstance(one, events.RolledBack) for one in out)
    assert not any(isinstance(one, events.Decided) for one in out)


#: A stage dealt the `b` places over a cap of two lines, admitting the edit
#: instructions without `add`.
COMPACTING = Stage(
    name="6",
    kind=Kind.EDITORIAL,
    reads="revise:4",
    dispatches=(Dispatch(COMPACT, ()),),
    cap=2,
    series=("b",),
    admits=("patch", "drop", "clean", "query"),
)


def _dealt(
    tmp_path,
    by_role,
    admits=("patch", "drop", "clean", "query"),
    stage="6",
    series=COMPACTING.series,
    cap=COMPACTING.cap,
):
    """One copy of a compacting stage, as a role hand-edits it before returning."""
    message = _message(tmp_path, by_role)
    message.copies[0] = replace(
        message.copies[0],
        role=COMPACT,
        stage=stage,
        admits=admits,
        series=series,
        cap=cap,
    )
    return message._replace(stage=COMPACTING.name, topology=COMPACTING)


#: One role's marks over a page of two places, one of them an instruction the
#: compacting stage does not admit.
A_CORRECT = {
    "block-context": {
        "m.py@b1": a_correct_setting("m.py@b1", "two", CORRECTED),
        "m.py@b2": a_clean("m.py@b2"),
    }
}


def test_a_copy_that_widened_its_own_admits_is_refused_at_the_fold(tmp_path):
    """What a stage admits is the topology's row, not the copy's."""
    out, result = handle(_dealt(tmp_path, A_CORRECT, admits=("patch", "correct")))
    assert result is None
    refused = [one for one in out if isinstance(one, events.Refused)]
    assert [one.address for one in refused] == ["", "m.py@b1"]
    assert all(one.role == COMPACT for one in refused)
    assert "correct" in refused[0].reasons[0] and "6" in refused[0].reasons[0]
    assert "and not correct" in refused[1].reasons[0]
    assert any(isinstance(one, events.RolledBack) for one in out)


def test_a_copy_that_cleared_its_own_admits_is_refused_at_the_fold(tmp_path):
    """Clearing `admits` on the copy is caught against the topology row."""
    out, result = handle(_dealt(tmp_path, A_CORRECT, admits=()))
    assert result is None
    refused = [one for one in out if isinstance(one, events.Refused)]
    assert [one.address for one in refused] == ["", "m.py@b1"]


def test_a_copy_that_tampered_with_series_or_cap_is_refused_at_the_fold(tmp_path):
    hand = {
        "block-context": {
            "m.py@b1": a_patch("m.py@b1", "two", "2", "# one\n# 2\n# three"),
            "m.py@b2": a_clean("m.py@b2"),
        }
    }
    out, result = handle(_dealt(tmp_path, hand, series=("a", "b")))
    assert result is None
    assert any(
        isinstance(one, events.Refused)
        and "every series" not in one.reasons[0]
        and "a, b" in one.reasons[0]
        for one in out
    )
    out, result = handle(_dealt(tmp_path, hand, cap=0))
    assert result is None
    assert any(
        isinstance(one, events.Refused) and "cap is 0" in one.reasons[0] for one in out
    )


def test_a_copy_that_agrees_with_the_row_folds(tmp_path):
    """The control: the same hand, with the marks the row admits, commits."""
    hand = {
        "block-context": {
            "m.py@b1": a_patch("m.py@b1", "two", "2", "# one\n# 2\n# three"),
            "m.py@b2": a_clean("m.py@b2"),
        }
    }
    out, result = handle(_dealt(tmp_path, hand))
    assert result is not None, [one for one in out if isinstance(one, events.Refused)]


def test_master_proof_deserialize_refuses_admits_mismatch_and_turn_enforces_admits(
    tmp_path,
):
    two_role = Stage(
        name="6",
        kind=Kind.EDITORIAL,
        reads="revise:4",
        dispatches=(Dispatch(COMPACT, ()), Dispatch(Role.FUNCTION_CONTEXT, ())),
        cap=2,
        series=("b",),
        admits=("patch", "drop", "clean", "query"),
    )
    hand = {
        COMPACT: {
            "m.py@b1": a_patch("m.py@b1", "two", "2", "# one\n# 2\n# three"),
            "m.py@b2": a_clean("m.py@b2"),
        },
        Role.FUNCTION_CONTEXT: {
            "m.py@b1": a_patch("m.py@b1", "two", "II", "# one\n# II\n# three"),
            "m.py@b2": a_clean("m.py@b2"),
        },
    }
    message = _message(tmp_path, hand)
    copies = [
        replace(
            copy,
            stage="6",
            admits=two_role.admits,
            series=two_role.series,
            cap=two_role.cap,
        )
        for copy in message.copies
    ]
    out, collated = handle(
        message._replace(copies=copies, stage=two_role.name, topology=two_role)
    )
    assert collated is not None, out
    assert collated.proof.admits == two_role.admits
    tampered = collated.proof.serialize()
    tampered["admits"] = ["patch", "correct"]
    bad, why = MasterProof.deserialize("6", tampered)
    assert bad is None and any("admits" in one and "disagrees" in one for one in why), (
        why
    )

    assert collated.batch is not None
    (slot,) = collated.batch[COMPACT]
    assert slot["admits"] == list(two_role.admits)
    root = message.root
    answer_out, answer_res = handle(
        AnswersReturned(
            collated.proof,
            {
                COMPACT: [
                    {
                        "address": "m.py@b1",
                        "instruction": "correct",
                        "reason": "disallowed in stage 6",
                        "change": "# one\n# TWO\n# three",
                        "sources": [{"cite": "m.py:1", "verbatim": "# one"}],
                    }
                ],
                Role.FUNCTION_CONTEXT: [
                    {
                        "address": "m.py@b1",
                        "instruction": "hold",
                        "reason": "keep mine",
                    }
                ],
            },
            root,
        )
    )
    assert answer_res is None
    assert any(
        isinstance(one, events.Refused) and "and not correct" in one.reasons[0]
        for one in answer_out
    ), answer_out


def test_without_a_topology_the_copys_own_admits_still_binds(tmp_path):
    """Without a row, the copy's own `admits` still binds."""
    message = _message(tmp_path, A_CORRECT)
    message.copies[0] = replace(
        message.copies[0],
        role=COMPACT,
        stage="6",
        admits=("patch", "drop", "clean", "query"),
        series=COMPACTING.series,
        cap=COMPACTING.cap,
    )
    out, result = handle(message._replace(stage="6"))
    assert result is None
    refused = [one for one in out if isinstance(one, events.Refused)]
    assert [one.address for one in refused] == ["m.py@b1"]
    assert "and not correct" in refused[0].reasons[0]


@pytest.mark.parametrize("topology", [None, COMPACTING])
def test_a_copy_dealt_in_another_stage_is_refused_by_name(tmp_path, topology):
    """A copy folds only in the stage it was dealt in."""
    hand = {
        "block-context": {
            "m.py@b1": a_patch("m.py@b1", "two", "2", "# one\n# 2\n# three"),
            "m.py@b2": a_clean("m.py@b2"),
        }
    }
    message = _message(tmp_path, hand)
    message.copies[0] = replace(
        message.copies[0],
        role=COMPACT,
        stage="6",
        admits=("patch", "drop", "clean", "query"),
        series=COMPACTING.series if topology is not None else (),
        cap=COMPACTING.cap if topology is not None else 0,
    )
    out, result = handle(message._replace(topology=topology))
    assert result is None
    refused = [one for one in out if isinstance(one, events.Refused)]
    assert [(one.role, one.address) for one in refused] == [(COMPACT, "")]
    assert "stage '6'" in refused[0].reasons[0] and "4c" in refused[0].reasons[0]


def test_an_ordinary_stage_admits_every_instruction(tmp_path):
    """A copy carrying no `admits`, under a row carrying none, admits all."""
    ordinary = COMPACTING._replace(
        cap=0,
        series=(),
        admits=(),
        name="4",
        reads="original",
        dispatches=(Dispatch(Role.BLOCK_CONTEXT, ()),),
    )
    message = _message(tmp_path, A_CORRECT)._replace(topology=ordinary)
    _out, result = handle(message)
    assert result is not None


def test_a_correct_that_drops_an_unnamed_word_is_advised_and_the_fold_commits(tmp_path):
    """`decision-log.md Process: #177`, through the handler."""
    out, result = handle(
        _message(
            tmp_path,
            {
                "block-context": {
                    "m.py@b1": a_correct_setting("m.py@b1", "two", "# one\n# TWO"),
                    "m.py@b2": a_clean("m.py@b2"),
                }
            },
        )
    )
    assert result is not None
    advised = [one for one in out if isinstance(one, events.Advised)]
    assert [(one.role, one.address) for one in advised] == [
        ("block-context", "m.py@b1")
    ]
    assert advised[0].notes == (
        "its change drops 'three', which its claim never names",
    )
    # The one role's change is carried to the chief, beside its note.
    assert (
        events.CarriedForward(
            "m.py@b1", State.COMPOSED, Question.COMPOSITION, ("copy-chief",)
        )
        in out
    )
    assert (
        next(p.text for p in result.proof.places if p.address == PLACE)
        == "# one\n# TWO"
    )


def test_a_cite_that_resolves_against_nothing_rolls_the_fold_back(tmp_path):
    out, result = handle(
        _message(
            tmp_path,
            {
                "block-context": {
                    "m.py@b1": a_correct_citing("m.py@b1", "nowhere.py:1"),
                    "m.py@b2": a_clean("m.py@b2"),
                }
            },
        )
    )
    assert result is None
    refused = [one for one in out if isinstance(one, events.Refused)]
    assert refused
    assert refused[0].role == "block-context"
    assert refused[0].address == "m.py@b1"
    assert any(isinstance(one, events.RolledBack) for one in out)


# -- the turn and the chief's rulings, over what a committed collate left -------

DOS = "# one\n# dos\n# three"
DROPPING = "# one\n# TWO"
RECAST = "# one\n# both ways\n# three"
PLACE = "m.py@b1"

#: Two roles correcting one sentence two ways, a third reading the page and
#: marking it clean: the fold contests the place and asks the two sides.
TWO_SIDES = {
    "block-context": {
        PLACE: a_correct_setting(PLACE, "two", CORRECTED),
        "m.py@b2": a_clean("m.py@b2"),
    },
    "function-context": {
        PLACE: a_correct_setting(PLACE, "two", DOS),
        "m.py@b2": a_clean("m.py@b2"),
    },
    "module-context": {
        PLACE: a_clean(PLACE),
        "m.py@b2": a_clean("m.py@b2"),
    },
}

#: The two sides alone, with no third role reading the page: what the two
#: settle between them settles, since nobody else is owed a say (`#180`).
JUST_THE_TWO = {
    role: marks for role, marks in TWO_SIDES.items() if role != "module-context"
}


def _collated(tmp_path, by_role=None):
    """What a committed `CopiesReturned` left, which a turn reads."""
    out, result = handle(_message(tmp_path, by_role or TWO_SIDES))
    assert result is not None, out
    return result


def _answer(address, instruction, reason, **fields):
    """One role's answer entry, as a role writes one: no `question` on it.
    A `clean` or `patch` carries the source it owes."""
    return {
        "address": address,
        "instruction": instruction,
        "reason": reason,
        **_owed(instruction),
        **fields,
    }


def _owed(instruction):
    """The `sources` an answer of `instruction` owes, as fields."""
    return {"sources": a_source()} if instruction in ("clean", "patch") else {}


def _both_hold(address=PLACE):
    return {
        "block-context": [_answer(address, "hold", "mine reads correctly")],
        "function-context": [_answer(address, "hold", "so does mine")],
    }


def _state_at(proof, address):
    """The state the proof records for one place."""
    for entry in proof.places:
        if entry.address == address:
            return entry.state
    raise AssertionError(f"{address} is not on the proof")


def _answers_at(proof, address):
    """The turns the proof records answers at, for one place."""
    for entry in proof.places:
        if entry.address == address:
            return entry.serialize()["answers"]
    raise AssertionError(f"{address} is not on the proof")


def _refusals(out):
    return [
        (one.role, one.address, reason)
        for one in out
        if isinstance(one, events.Refused)
        for reason in one.reasons
    ]


def _held_and_withdrawn():
    return {
        "block-context": [_answer(PLACE, "hold", "mine reads correctly")],
        "function-context": [_answer(PLACE, "withdraw", "theirs is better")],
    }


def test_a_hold_and_a_withdraw_leave_one_side_and_it_goes_to_the_role_that_cleaned(
    tmp_path,
):
    """`decision-log.md Process: #180`: the role that withdrew has had its
    say; the role that was clean at the first fold has seen no text, and the
    one side left is put to it."""
    collated = _collated(tmp_path)
    out, result = handle(
        AnswersReturned(collated.proof, _held_and_withdrawn(), tmp_path / "repo")
    )
    assert result is not None, out
    assert _state_at(result.proof, PLACE) == "composed"
    assert result.batch is not None
    assert sorted(result.batch) == ["module-context"]
    assert result.batch["module-context"][0]["raw_text"] == CORRECTED


def test_two_role_hold_and_withdraw_routes_to_chief(tmp_path):
    collated = _collated(tmp_path, JUST_THE_TWO)
    out, result = handle(
        AnswersReturned(collated.proof, _held_and_withdrawn(), tmp_path / "repo")
    )
    assert result is not None, out
    assert (
        events.CarriedForward(
            PLACE, State.COMPOSED, Question.COMPOSITION, ("copy-chief",)
        )
        in out
    )
    assert _state_at(result.proof, PLACE) == "composed"
    assert next(p.text for p in result.proof.places if p.address == PLACE) == CORRECTED
    assert result.batch == {}


def test_hold_and_agree_beside_clean_bystander_closes_agreed(tmp_path):
    collated = _collated(tmp_path, TWO_SIDES)
    answers = {
        "block-context": [_answer(PLACE, "hold", "mine reads correctly")],
        "function-context": [
            _answer(
                PLACE,
                "agree",
                "adopts theirs",
                claim={"side": "block-context"},
            )
        ],
    }
    out, result = handle(AnswersReturned(collated.proof, answers, tmp_path / "repo"))
    assert result is not None, out
    assert _state_at(result.proof, PLACE) == "agreed"
    assert next(p.text for p in result.proof.places if p.address == PLACE) == CORRECTED
    assert result.batch is None


def test_two_patches_at_one_slot_compose_and_route_to_chief_on_other_withdraw(tmp_path):
    collated = _collated(tmp_path, JUST_THE_TWO)
    answers = {
        "block-context": [
            _answer(PLACE, "patch", "first", change="# ONE\n# TWO\n# three"),
            _answer(PLACE, "patch", "third", change="# one\n# TWO\n# THREE"),
        ],
        "function-context": [_answer(PLACE, "withdraw", "theirs is better")],
    }
    out, result = handle(AnswersReturned(collated.proof, answers, tmp_path / "repo"))
    assert result is not None, out
    assert (
        events.CarriedForward(
            PLACE, State.COMPOSED, Question.COMPOSITION, ("copy-chief",)
        )
        in out
    )
    assert (
        next(p.text for p in result.proof.places if p.address == PLACE)
        == "# ONE\n# TWO\n# THREE"
    )
    assert _state_at(result.proof, PLACE) == "composed"
    assert result.batch == {}


def test_a_recast_at_a_still_contested_place_puts_the_chiefs_prose_on_its_copy(
    tmp_path,
):
    collated = _collated(tmp_path)
    out, held = handle(AnswersReturned(collated.proof, _both_hold(), tmp_path / "repo"))
    assert held is not None, out
    assert _state_at(held.proof, PLACE) == "contested"
    out, closed = handle(
        DispositionsWritten(
            held.proof,
            [
                {
                    "address": PLACE,
                    "answer": "recast",
                    "prose": RECAST,
                    "reason": "neither side says what the code does",
                }
            ],
        )
    )
    assert closed is not None, out
    assert next(p for p in closed.proof.places if p.address == PLACE).text == RECAST
    assert _state_at(closed.proof, PLACE) == "stands"


def test_escalation_and_composition_turn_batch_slots_embed_diff3(tmp_path):
    collated = _collated(tmp_path, TWO_SIDES)
    assert collated.batch is not None
    slot = collated.batch["block-context"][0]
    assert slot["question"] == "escalation"
    assert "diff3" in slot
    rendered = slot["diff3"]
    assert "<<<<<<< conflict\n||||||| base\n" in rendered
    assert "# two\n" in rendered
    assert "======= block-context\n" in rendered
    assert "======= function-context\n" in rendered
    assert ">>>>>>> end\n" in rendered
    composition = _collated(tmp_path, TWO_ROLES)
    assert composition.batch is not None
    comp_slot = composition.batch["function-context"][0]
    assert comp_slot["question"] == "composition"
    assert comp_slot["raw_text"] == CORRECTED
    assert "diff3" in comp_slot
    assert "<<<<<<< conflict\n||||||| base\n" in comp_slot["diff3"]
    assert "======= block-context\n" in comp_slot["diff3"]
    assert ">>>>>>> end\n" in comp_slot["diff3"]


def test_unterminated_paragraph_diff3_keeps_every_marker_on_its_own_line(tmp_path):
    # Replace the final line of an unterminated paragraph so `diff3` emits
    # `======= <role>` and `>>>>>>> end` right after the final content line.
    by_role = {
        "block-context": {
            PLACE: a_correct_setting(PLACE, "three", "# one\n# two\n# THREE"),
            "m.py@b2": a_clean("m.py@b2"),
        },
        "function-context": {
            PLACE: a_correct_setting(PLACE, "three", "# one\n# two\n# tres"),
            "m.py@b2": a_clean("m.py@b2"),
        },
    }
    collated = _collated(tmp_path, by_role)
    assert collated.batch is not None
    rendered = collated.batch["block-context"][0]["diff3"]
    for line in rendered.splitlines():
        if any(
            marker in line
            for marker in ("<<<<<<< ", "||||||| ", "======= ", ">>>>>>> ")
        ):
            assert line.startswith(("<<<<<<< ", "||||||| ", "======= ", ">>>>>>> ")), (
                rendered
            )
    assert rendered.endswith(">>>>>>> end\n")


def test_escalation_agree_round_trips_through_bus(tmp_path):
    collated = _collated(tmp_path, JUST_THE_TWO)
    answers = {
        "block-context": [
            _answer(
                PLACE,
                "agree",
                "adopts function-context",
                claim={"side": "function-context"},
            )
        ],
        "function-context": [_answer(PLACE, "hold", "keeps mine")],
    }
    out, result = handle(AnswersReturned(collated.proof, answers, tmp_path / "repo"))
    assert result is not None, out
    place = next(p for p in result.proof.places if p.address == PLACE)
    assert place.state == "agreed"
    assert place.text == DOS
    assert place.answers[1]["block-context"].serialize()["claim"] == {
        "side": "function-context"
    }
    bad = {
        "block-context": [
            _answer(PLACE, "agree", "bad side", claim={"side": "nobody"})
        ],
        "function-context": [_answer(PLACE, "hold", "keeps mine")],
    }
    out, rejected = handle(AnswersReturned(collated.proof, bad, tmp_path / "repo"))
    assert rejected is None
    assert any("nobody" in why for _, _, why in _refusals(out))


@pytest.mark.parametrize("side", ["block-context", "function-context", "original"])
def test_mutual_withdrawal_carries_to_copy_chief_and_accepts_taken_in(tmp_path, side):
    collated = _collated(tmp_path, JUST_THE_TWO)
    answers = {
        "block-context": [_answer(PLACE, "withdraw", "withdrawing")],
        "function-context": [_answer(PLACE, "withdraw", "withdrawing too")],
    }
    out, carried = handle(AnswersReturned(collated.proof, answers, tmp_path / "repo"))
    assert carried is not None, out
    assert (
        events.CarriedForward(
            PLACE, State.CONTESTED, Question.ESCALATION, ("copy-chief",)
        )
        in out
    )
    assert carried.batch == {}
    out, closed = handle(
        DispositionsWritten(
            carried.proof,
            [_ruling(PLACE, "taken_in", side=side)],
        )
    )
    assert closed is not None, out
    place = next(p for p in closed.proof.places if p.address == PLACE)
    assert place.state == "stands"
    expected = {"block-context": CORRECTED, "function-context": DOS, "original": None}
    assert place.text == expected[side]


#: block-context moves b1's middle line to b2, which reads with it at the end;
#: function-context corrects b2, contesting the destination's words, and is
#: owed a say on the move's placement.
A_CONTESTED_MOVE = {
    "block-context": {
        PLACE: a_move(PLACE, "m.py@b2", change="# two\n", reads=OTHER + "# two\n"),
        "m.py@b2": a_clean("m.py@b2"),
    },
    "function-context": {
        PLACE: a_clean(PLACE),
        "m.py@b2": a_correct_setting("m.py@b2", "five", "# four\n# 5\n# six"),
    },
}
#: The origin's paragraph with the moved line taken out of it.
REMAINDER = "# one\n# three"
MOVED_TO = OTHER + "# two\n"
CHIEFS_OWN = OTHER + "# two, as the chief words it\n"


def _ruling(address, name, **fields):
    return {"address": address, "answer": name, "reason": "the chief's", **fields}


def _stetted(tmp_path):
    """`A_CONTESTED_MOVE` after one turn: function-context stets the move's
    placement and takes the origin's remainder, and both roles hold at the
    destination. The move is contested, so the chief rules its two ends."""
    collated = _collated(tmp_path, A_CONTESTED_MOVE)
    answers = {
        role: [
            _answer(
                slot["address"],
                {"placement": "stet", "composition": "clean"}.get(
                    slot["question"], "hold"
                ),
                "r",
                **({"to": slot["to"]} if "to" in slot else {}),
            )
            for slot in slots
        ]
        for role, slots in collated.batch.items()
    }
    out, turned = handle(AnswersReturned(collated.proof, answers, tmp_path / "repo"))
    assert turned is not None, out
    assert [m.placement for m in turned.proof.moves] == ["contested"]
    return turned


@pytest.mark.parametrize("shape", ("outside-my-role", "unable-to-determine"))
def test_a_mover_deferral_is_not_redispatched_after_proof_reload(tmp_path, shape):
    result = _stetted(tmp_path)
    assert result.batch is not None
    answers = {
        role: [
            _answer(
                slot["address"],
                "query" if role == "block-context" else "stet",
                "defer" if role == "block-context" else "keep it",
                to=slot["to"],
                **(
                    {
                        "claim": {
                            "shape": shape,
                            "attempted": "read",
                            "settles": "function-context",
                        }
                    }
                    if role == "block-context"
                    else {}
                ),
            )
            for slot in slots
        ]
        for role, slots in result.batch.items()
    }
    out, deferred = handle(AnswersReturned(result.proof, answers, tmp_path / "repo"))
    assert deferred is not None and deferred.batch is not None, out
    path = tmp_path / "proof.json"
    save_proof(path, deferred.proof)
    reloaded, why = load_proof(path)
    assert reloaded is not None, why
    (move,) = reloaded.moves
    assert move.placement is not None and move.owed == ("function-context",)
    assert set(deferred.batch) == {"function-context"}
    assert move.answers[2]["block-context"].serialize()["claim"]["shape"] == shape
    for place in reloaded.places:
        assert any(
            one.role == "block-context" and isinstance(one.mark, MoveMark)
            for one in place.filed
        )
    out, next_turn = handle(
        AnswersReturned(
            reloaded,
            {
                "function-context": [
                    _answer(slot["address"], "stet", "keep it", to=slot["to"])
                    for slot in deferred.batch["function-context"]
                ]
            },
            tmp_path / "repo",
        )
    )
    assert next_turn is not None and next_turn.batch is not None, out
    assert set(next_turn.batch) == {"function-context"}
    assert next_turn.proof.moves[0].owed == ("function-context",)


def test_an_undecided_moves_ends_are_to_come_and_ask_nothing(tmp_path):
    """A move's placement is decided before the marks around it, so neither
    end of an undecided move is asked about its words: the one question put
    to the roles is the placement."""
    collated = _collated(tmp_path, A_CONTESTED_MOVE)
    assert _state_at(collated.proof, PLACE) == "to-come"
    assert _state_at(collated.proof, "m.py@b2") == "to-come"
    assert collated.batch is not None
    slots = [slot for slots in collated.batch.values() for slot in slots]
    assert {slot["question"] for slot in slots} == {"placement"}


#: block-context moves b1's middle line to b2; function-context corrects b1's
#: last line, which reads differently with the move taken out.
A_MOVE_BESIDE_A_CORRECTION = {
    "block-context": {
        PLACE: a_move(PLACE, "m.py@b2", change="# two\n", reads=OTHER + "# two\n"),
        "m.py@b2": a_clean("m.py@b2"),
    },
    "function-context": {
        PLACE: a_correct_setting(PLACE, "three", "# one\n# two\n# 3"),
        "m.py@b2": a_clean("m.py@b2"),
    },
}


def _turn(result, root, answer_for):
    """One turn: every slot the batch holds answered by `answer_for(role, slot)`."""
    assert result.batch is not None
    answers = {
        role: [
            _answer(
                slot["address"],
                answer_for(role, slot),
                "r",
                **({"to": slot["to"]} if "to" in slot else {}),
            )
            for slot in slots
        ]
        for role, slots in result.batch.items()
    }
    out, turned = handle(AnswersReturned(result.proof, answers, root))
    assert turned is not None, out
    return turned


@pytest.mark.parametrize("shape", ("outside-my-role", "unable-to-determine"))
def test_composition_deferral_invalidates_precomposed_text_and_survives_reload(
    tmp_path, shape
):
    by_role = dict(COMPOSE_ROLES)
    by_role["module-context"] = {PLACE: a_clean(PLACE), "m.py@b2": a_clean("m.py@b2")}
    collated = _collated(tmp_path, by_role)
    out, turned = handle(
        AnswersReturned(
            collated.proof,
            {
                "block-context": [
                    _answer(
                        PLACE,
                        "query",
                        "defer",
                        claim={
                            "shape": shape,
                            "attempted": "read",
                            "settles": "function-context",
                        },
                    )
                ],
                "function-context": [_answer(PLACE, "clean", "accept")],
                "module-context": [_answer(PLACE, "clean", "accept")],
            },
            tmp_path / "repo",
        )
    )
    assert turned is not None and turned.batch is not None, out
    path = tmp_path / "proof.json"
    save_proof(path, turned.proof)
    reloaded, why = load_proof(path)
    assert reloaded is not None, why
    place = next(p for p in reloaded.places if p.address == PLACE)
    assert place.sides == {"function-context": "# one\n# two\n# THREE"}
    assert place.answers[1]["block-context"].name == "query"
    assert place.owed == ("module-context",)
    assert sorted(turned.batch) == ["module-context"]
    out, settled = handle(
        AnswersReturned(
            reloaded,
            {"module-context": [_answer(PLACE, "clean", "accept")]},
            tmp_path / "repo",
        )
    )
    assert settled is not None, out
    assert settled.batch is None
    assert _state_at(settled.proof, PLACE) == "agreed"
    assert (
        next(p.text for p in settled.proof.places if p.address == PLACE)
        == "# one\n# two\n# THREE"
    )


def test_composition_all_proposers_withdraw_stands_on_base(tmp_path):
    by_role = dict(COMPOSE_ROLES)
    by_role["module-context"] = {PLACE: a_clean(PLACE), "m.py@b2": a_clean("m.py@b2")}
    collated = _collated(tmp_path, by_role)
    out, turned = handle(
        AnswersReturned(
            collated.proof,
            {
                "block-context": [_answer(PLACE, "withdraw", "dropping")],
                "function-context": [_answer(PLACE, "withdraw", "dropping")],
                "module-context": [_answer(PLACE, "clean", "accept")],
            },
            tmp_path / "repo",
        )
    )
    assert turned is not None, out
    assert _state_at(turned.proof, PLACE) == "stands"
    place = next(p for p in turned.proof.places if p.address == PLACE)
    assert place.text is None
    assert place.sides == {}
    assert turned.batch is None


def test_composition_bystander_withdraw_rolls_back(tmp_path):
    collated = _collated(tmp_path, TWO_ROLES)
    out, result = handle(
        AnswersReturned(
            collated.proof,
            {"function-context": [_answer(PLACE, "withdraw", "cannot withdraw")]},
            tmp_path / "repo",
        )
    )
    assert result is None
    assert any(
        role == "function-context" and address == PLACE and "holding a side" in why
        for role, address, why in _refusals(out)
    )


@pytest.mark.parametrize("human_question", ("composition", "placement"))
def test_mixed_answers_route_human_queries_before_the_production_fold(
    tmp_path, monkeypatch, human_question
):
    root = tmp_path / "repo"
    binder = a_real_binder_over(
        root, {"m.py@b1": BASE, "m.py@b2": OTHER, "m.py@b3": BASE}
    )
    by_role = {
        "block-context": {
            "m.py@b1": a_move(
                "m.py@b1", "m.py@b2", change="# two\n", reads=OTHER + "\n# two"
            ),
            "m.py@b2": a_clean("m.py@b2"),
            "m.py@b3": a_correct_setting("m.py@b3", "one", "# ONE\n# two\n# three"),
        },
        "function-context": {
            address: a_clean(address) for address in ("m.py@b1", "m.py@b2", "m.py@b3")
        },
    }
    out, collated = handle(
        CopiesReturned(
            "4c",
            [returned(wire) for wire in copies_over(binder, by_role)],
            binder,
            root,
            None,
        )
    )
    assert collated is not None and collated.batch is not None, out
    slots = collated.batch["function-context"]
    assert {slot["question"] for slot in slots} == {"composition", "placement"}
    answers = {
        "function-context": [
            _answer(
                slot["address"],
                "query"
                if slot["question"] == human_question
                else "agree"
                if slot["question"] == "placement"
                else "clean",
                "ask" if slot["question"] == human_question else "accept",
                **({"to": slot["to"]} if "to" in slot else {}),
                **(
                    {
                        "claim": {
                            "shape": "human-review-necessary",
                            "attempted": "read",
                            "settles": "author",
                        }
                    }
                    if slot["question"] == human_question
                    else {}
                ),
            )
            for slot in slots
        ]
    }
    from comment_review.flows import bus

    def must_not_fold(self):
        pytest.fail("a human query reached the production fold")

    monkeypatch.setattr(bus.Fold, "run", must_not_fold)
    out, result = handle(AnswersReturned(collated.proof, answers, root))
    assert result is None
    asks = [one for one in out if isinstance(one, events.AsksTheHuman)]
    expected_at = "m.py@b1 -> m.py@b2" if human_question == "placement" else "m.py@b3"
    assert asks == [events.AsksTheHuman("function-context", expected_at, "ask", "")]
    assert not any(isinstance(one, events.Committed) for one in out)


def test_a_withdrawn_moves_origin_is_put_to_the_role_that_has_not_seen_it(tmp_path):
    """While the move is open its origin asks nothing, so no role accepts a
    text the move's outcome may change. Once the mover withdraws, the origin
    holds the correction alone, and the mover has never been shown it: the
    place is carried to that role, not settled on an answer to another text."""
    root = tmp_path / "repo"
    collated = _collated(tmp_path, A_MOVE_BESIDE_A_CORRECTION)
    words = {"composition": "clean", "escalation": "hold"}
    stetted = _turn(
        collated,
        root,
        lambda role, slot: words.get(slot["question"], "stet"),
    )
    withdrawn = _turn(
        stetted,
        root,
        lambda role, slot: words.get(
            slot["question"], "withdraw" if role == "block-context" else "stet"
        ),
    )
    assert [m.placement for m in withdrawn.proof.moves] == ["withdrawn"]
    assert _state_at(withdrawn.proof, PLACE) == "composed"
    (origin,) = [p for p in withdrawn.proof.places if p.address == PLACE]
    assert origin.owed == ("block-context",)


def test_the_chief_rules_a_moves_placement_then_its_ends(tmp_path):
    """The chief rules an undecided move once, for the pair; the move is
    agreed, and an end that then needs words is carried back to the chief, who rules
    it on the proof the placement ruling wrote. The snippet lands once."""
    turned = _stetted(tmp_path)
    out, placed = handle(
        DispositionsWritten(
            turned.proof,
            [_ruling(PLACE, "taken_in", to="m.py@b2", side="block-context")],
        )
    )
    assert placed is not None, out
    assert [m.placement for m in placed.proof.moves] == ["agreed"]
    carried = sorted(
        one.address for one in out if isinstance(one, events.CarriedForward)
    )
    # Both ends now hold texts the agreed move sets, which function-context
    # has not seen, so each is carried back to the chief for its words.
    assert carried == [PLACE, "m.py@b2"]
    out, closed = handle(
        DispositionsWritten(
            placed.proof,
            [
                _ruling(PLACE, "taken_in", side="block-context"),
                _ruling("m.py@b2", "recast", prose=CHIEFS_OWN),
            ],
        )
    )
    assert closed is not None, out
    ruled = {p.address: p.disposition for p in closed.proof.places}
    assert events.Decided(PLACE, ruled[PLACE]) in out
    assert events.Decided("m.py@b2", ruled["m.py@b2"]) in out
    texts_by_address = {p.address: p.text for p in closed.proof.places}
    assert texts_by_address[PLACE] == REMAINDER
    assert texts_by_address["m.py@b2"] == CHIEFS_OWN
    texts = texts_by_address.values()
    assert sum(text.count("# two") for text in texts if text) == 1


def test_a_ruling_at_an_end_of_an_undecided_move_is_refused(tmp_path):
    """An end's words are ruled against its move's outcome, so a ruling at an
    end whose move is still undecided has nothing to close."""
    turned = _stetted(tmp_path)
    out, closed = handle(
        DispositionsWritten(
            turned.proof,
            [
                _ruling(PLACE, "taken_in", to="m.py@b2", side="block-context"),
                _ruling("m.py@b2", "taken_in", side="block-context"),
            ],
        )
    )
    assert closed is None
    assert (
        "copy-chief",
        "m.py@b2",
        "an end of an undecided move -- rule the move's placement,"
        " and this end's words once it is placed",
    ) in _refusals(out)


def _placed(tmp_path):
    """`_stetted` with the move agreed, both its ends carried to the chief."""
    turned = _stetted(tmp_path)
    out, placed = handle(
        DispositionsWritten(
            turned.proof,
            [_ruling(PLACE, "taken_in", to="m.py@b2", side="block-context")],
        )
    )
    assert placed is not None, out
    return placed


@pytest.mark.parametrize(
    "second",
    [
        _ruling(PLACE, "taken_in", side="block-context"),
        _ruling(PLACE, "recast", prose=REMAINDER),
    ],
    ids=["identical", "contradictory"],
)
def test_a_second_ruling_at_one_place_is_refused_and_neither_applies(tmp_path, second):
    placed = _placed(tmp_path)
    before = deepcopy(placed.proof)
    out, closed = handle(
        DispositionsWritten(
            placed.proof,
            [
                _ruling(PLACE, "taken_in", side="block-context"),
                second,
                _ruling("m.py@b2", "recast", prose=CHIEFS_OWN),
            ],
        )
    )
    assert closed is None
    assert _refusals(out) == [
        ("copy-chief", PLACE, "ruled more than once in this message")
    ]
    assert placed.proof == before


def test_a_second_ruling_on_one_move_is_refused_and_neither_applies(tmp_path):
    turned = _stetted(tmp_path)
    before = deepcopy(turned.proof)
    out, placed = handle(
        DispositionsWritten(
            turned.proof,
            [
                _ruling(PLACE, "taken_in", to="m.py@b2", side="block-context"),
                _ruling(PLACE, "taken_in", to="m.py@b2", side="original"),
            ],
        )
    )
    assert placed is None
    assert _refusals(out) == [
        ("copy-chief", f"{PLACE} -> m.py@b2", "ruled more than once in this message")
    ]
    assert turned.proof == before


def test_rulings_at_two_distinct_places_both_apply(tmp_path):
    out, closed = handle(
        DispositionsWritten(
            _placed(tmp_path).proof,
            [
                _ruling(PLACE, "taken_in", side="block-context"),
                _ruling("m.py@b2", "recast", prose=CHIEFS_OWN),
            ],
        )
    )
    assert closed is not None, out
    ruled = {
        p.address: p.disposition.name for p in closed.proof.places if p.disposition
    }
    assert ruled[PLACE] == "taken_in"
    assert ruled["m.py@b2"] == "recast"


def test_an_undecided_move_with_no_placement_ruling_is_refused_by_name(tmp_path):
    turned = _stetted(tmp_path)
    out, closed = handle(DispositionsWritten(turned.proof, []))
    assert closed is None
    assert (
        "copy-chief",
        f"{PLACE} -> m.py@b2",
        "the placement of this move is contested and not ruled on",
    ) in _refusals(out)


def test_a_placement_ruling_of_original_keeps_the_paragraph_where_it_is(tmp_path):
    turned = _stetted(tmp_path)
    out, placed = handle(
        DispositionsWritten(
            turned.proof,
            [_ruling(PLACE, "taken_in", to="m.py@b2", side="original")],
        )
    )
    assert placed is not None, out
    assert [m.placement for m in placed.proof.moves] == ["withdrawn"]


def test_an_answer_at_a_place_no_turn_carried_is_refused(tmp_path):
    collated = _collated(tmp_path)
    answers = _both_hold()
    answers["block-context"].append(_answer("m.py@b2", "hold", "and this one"))
    out, result = handle(AnswersReturned(collated.proof, answers, tmp_path / "repo"))
    assert result is None
    assert ("block-context", "m.py@b2", "not carried forward") in _refusals(out)


def test_an_answer_from_a_role_the_place_was_not_put_to_is_refused(tmp_path):
    collated = _collated(tmp_path)
    answers = _both_hold()
    answers["module-context"] = [_answer(PLACE, "hold", "reading over their shoulder")]
    out, result = handle(AnswersReturned(collated.proof, answers, tmp_path / "repo"))
    assert result is None
    refused = [one for one in _refusals(out) if one[0] == "module-context"]
    assert [(role, address) for role, address, _why in refused] == [
        ("module-context", PLACE)
    ]
    assert "not put to" in refused[0][2]


def test_a_role_that_was_asked_and_answered_nothing_is_refused(tmp_path):
    collated = _collated(tmp_path)
    out, result = handle(
        AnswersReturned(
            collated.proof,
            {"block-context": [_answer(PLACE, "hold", "mine reads correctly")]},
            tmp_path / "repo",
        )
    )
    assert result is None
    assert ("function-context", PLACE, "unanswered") in _refusals(out)


def test_an_answer_whose_cite_does_not_resolve_is_refused(tmp_path):
    """`decision-log.md Process: #181`: an answer's evidence is verified as a
    mark's is, before the fold, so a turn never folds over a citation that
    resolves against nothing."""
    collated = _collated(tmp_path)
    answers = _both_hold()
    answers["block-context"] = [
        _answer(
            PLACE,
            "correct",
            "the line I read says so",
            change=CORRECTED,
            sources=[{"cite": "nowhere.py:1", "verbatim": "x = 1"}],
        )
    ]
    out, result = handle(AnswersReturned(collated.proof, answers, tmp_path / "repo"))
    assert result is None
    refused = [one for one in _refusals(out) if one[0] == "block-context"]
    assert [(role, address) for role, address, _why in refused] == [
        ("block-context", PLACE)
    ]
    assert "does not resolve" in refused[0][2]


def test_an_answer_whose_cite_resolves_is_taken(tmp_path):
    collated = _collated(tmp_path)
    answers = _both_hold()
    answers["block-context"] = [
        _answer(
            PLACE,
            "correct",
            "the line I read says so",
            change=CORRECTED,
            sources=[{"cite": "m.py:2", "verbatim": "# one"}],
        )
    ]
    out, result = handle(AnswersReturned(collated.proof, answers, tmp_path / "repo"))
    assert result is not None, out


def test_a_role_this_turn_asked_nothing_of_is_refused_by_name(tmp_path):
    collated = _collated(tmp_path)
    answers = _both_hold()
    answers["module-context"] = []
    out, result = handle(AnswersReturned(collated.proof, answers, tmp_path / "repo"))
    assert result is None
    assert ("module-context", "", "no slots were sent to this role") in _refusals(out)


def test_a_second_turn_reads_both_turns_and_agrees_or_routes_to_chief(tmp_path):
    collated = _collated(tmp_path, JUST_THE_TWO)
    _out, held = handle(
        AnswersReturned(collated.proof, _both_hold(), tmp_path / "repo")
    )
    assert held is not None
    out, result = handle(
        AnswersReturned(
            held.proof,
            {
                "block-context": [
                    _answer(
                        PLACE,
                        "agree",
                        "theirs reads better",
                        claim={"side": "function-context"},
                    )
                ],
                "function-context": [_answer(PLACE, "hold", "mine stands")],
            },
            tmp_path / "repo",
        )
    )
    assert result is not None, out
    assert _state_at(result.proof, PLACE) == "agreed"
    assert next(p.text for p in result.proof.places if p.address == PLACE) == DOS
    assert sorted(_answers_at(result.proof, PLACE)) == ["1", "2"]


def test_a_second_turn_withdraw_routes_to_chief_and_records_both_turns(tmp_path):
    collated = _collated(tmp_path, JUST_THE_TWO)
    _out, held = handle(
        AnswersReturned(collated.proof, _both_hold(), tmp_path / "repo")
    )
    assert held is not None
    out, result = handle(
        AnswersReturned(
            held.proof,
            {
                "block-context": [_answer(PLACE, "withdraw", "theirs reads better")],
                "function-context": [_answer(PLACE, "hold", "mine stands")],
            },
            tmp_path / "repo",
        )
    )
    assert result is not None, out
    assert _state_at(result.proof, PLACE) == "composed"
    assert next(p.text for p in result.proof.places if p.address == PLACE) == DOS
    assert sorted(_answers_at(result.proof, PLACE)) == ["1", "2"]
    assert result.batch == {}


def test_a_disposition_at_a_place_the_answers_settled_is_refused(tmp_path):
    settled = _settled(tmp_path)
    out, result = handle(
        DispositionsWritten(
            settled,
            [
                {
                    "address": PLACE,
                    "answer": "taken_in",
                    "side": "block-context",
                    "reason": "ruling on a place the roles closed",
                }
            ],
        )
    )
    assert result is None
    assert (
        "copy-chief",
        PLACE,
        "not carried forward -- a place the roles decided takes only a recast",
    ) in _refusals(out)


#: The chief's reason for recasting a settled place: the style-sheet entry.
STYLE = "the style sheet: one sentence per line"


def _settled(tmp_path):
    collated = _collated(tmp_path, JUST_THE_TWO)
    _out, settled = handle(
        AnswersReturned(
            collated.proof,
            {
                "block-context": [_answer(PLACE, "hold", "mine stands")],
                "function-context": [
                    _answer(
                        PLACE,
                        "agree",
                        "adopts theirs",
                        claim={"side": "block-context"},
                    )
                ],
            },
            tmp_path / "repo",
        )
    )
    assert settled is not None
    assert _state_at(settled.proof, PLACE) == "agreed"
    return settled.proof


def test_answer_and_recast_accept_path_at_cue_citations(tmp_path):
    collated = _collated(tmp_path, JUST_THE_TWO)
    answers = {
        "block-context": [
            _answer(
                PLACE,
                "correct",
                "evidence by cue",
                change=CORRECTED,
                sources=[{"cite": "m.py@b1", "verbatim": "# one"}],
            )
        ],
        "function-context": [_answer(PLACE, "hold", "mine stands")],
    }
    out, bad = handle(
        AnswersReturned(
            collated.proof,
            {
                **answers,
                "block-context": [
                    _answer(
                        PLACE,
                        "correct",
                        "bad evidence",
                        change=CORRECTED,
                        sources=[{"cite": "m.py@b1", "verbatim": "absent"}],
                    )
                ],
            },
            tmp_path / "repo",
        )
    )
    assert bad is None and any(
        "is not at m.py@b1" in why for _, _, why in _refusals(out)
    )

    out, held = handle(AnswersReturned(collated.proof, answers, tmp_path / "repo"))
    assert held is not None, out
    out, closed = handle(
        DispositionsWritten(
            held.proof,
            [
                {
                    "address": PLACE,
                    "answer": "recast",
                    "prose": RECAST,
                    "reason": STYLE,
                    "sources": [{"cite": "m.py@b1", "verbatim": "# one"}],
                }
            ],
            root=tmp_path / "repo",
        )
    )
    assert closed is not None, out


def test_a_recast_at_a_place_the_answers_settled_sets_the_chiefs_prose(tmp_path):
    """`decision-log.md Process: #310`: the chief brings a settled place into
    line with the style sheet, and the mark it writes carries its reason
    (`#307`)."""
    out, closed = handle(
        DispositionsWritten(
            _settled(tmp_path),
            [{"address": PLACE, "answer": "recast", "prose": RECAST, "reason": STYLE}],
        )
    )
    assert closed is not None, out
    assert _state_at(closed.proof, PLACE) == "stands"
    (place,) = [one for one in closed.proof.places if one.address == PLACE]
    assert place.text == RECAST
    assert place.disposition is not None
    assert place.disposition.reason == STYLE


def test_a_recast_repeating_the_settled_text_is_refused(tmp_path):
    out, result = handle(
        DispositionsWritten(
            _settled(tmp_path),
            [
                {
                    "address": PLACE,
                    "answer": "recast",
                    "prose": CORRECTED,
                    "reason": STYLE,
                }
            ],
        )
    )
    assert result is None
    assert (
        "copy-chief",
        PLACE,
        "nothing to recast -- the prose is the text the roles decided",
    ) in _refusals(out)


def test_a_recast_at_a_place_riding_to_the_human_is_refused(tmp_path):
    """A committed proof holds no refused place, since a human query rolls
    the stage back; the state is planted to show the ruling still cannot
    reach one."""
    proof = deepcopy(_settled(tmp_path))
    for place in (*proof.places, *proof.role_places):
        if place.address == PLACE:
            place.state = State.REFUSED
            place.reasons = (
                "block-context: human query must be replaced before folding",
            )
    out, result = handle(
        DispositionsWritten(
            proof,
            [{"address": PLACE, "answer": "recast", "prose": RECAST, "reason": STYLE}],
        )
    )
    assert result is None
    assert ("copy-chief", PLACE, "not carried forward") in _refusals(out)


@pytest.mark.parametrize("prose", [RECAST, ""])
def test_sourceless_recast_without_message_root_is_refused(tmp_path, prose):
    proof = deepcopy(_settled(tmp_path))
    assert proof.read_from.get("root")
    for place in (*proof.places, *proof.role_places):
        if place.address == PLACE:
            place.filed = []
            place.answers = {}
            place.state = State.CONTESTED
            place.owed = ()
            place.text = None
    out, result = handle(
        DispositionsWritten(
            proof,
            [{"address": PLACE, "answer": "recast", "prose": prose, "reason": STYLE}],
        )
    )
    assert result is None
    assert (
        "copy-chief",
        PLACE,
        "recast needs --cite when this place has no contributing sources",
    ) in _refusals(out)


def test_a_human_question_answered_at_a_place_rolls_the_turn_back(tmp_path):
    """`decision-log.md Process: #197`: a human-review query is asked before
    the fold, whether a role raises it on its first reading or in a turn. The
    turn rolls back naming the role, the place and the question."""
    collated = _collated(
        tmp_path,
        {
            "block-context": {
                PLACE: a_correct_setting(PLACE, "one", "# ONE\n# two\n# three"),
                "m.py@b2": a_clean("m.py@b2"),
            },
            "function-context": {
                PLACE: a_correct_setting(PLACE, "three", "# one\n# two\n# THREE"),
                "m.py@b2": a_clean("m.py@b2"),
            },
        },
    )
    assert _state_at(collated.proof, PLACE) == "composed"
    out, result = handle(
        AnswersReturned(
            collated.proof,
            {
                "block-context": [
                    _answer(
                        PLACE,
                        "query",
                        "which of the two the author meant is theirs to say",
                        claim={
                            "shape": "human-review-necessary",
                            "attempted": "read both texts against the code",
                            "settles": "human",
                        },
                    )
                ],
                "function-context": [
                    _answer(PLACE, "clean", "the two read as one paragraph")
                ],
            },
            tmp_path / "repo",
        )
    )
    assert result is None
    assert [e for e in out if isinstance(e, events.AsksTheHuman)] == [
        events.AsksTheHuman(
            "block-context",
            PLACE,
            "which of the two the author meant is theirs to say",
        )
    ]
    assert out[-1] == events.RolledBack()


def test_an_advisory_note_is_reported_again_after_a_turn(tmp_path):
    """`decision-log.md Process: #177`: a note is a fact about a mark, so a
    fold that re-derives the place from its record derives the note with it."""
    collated = _collated(
        tmp_path,
        {
            "block-context": {
                PLACE: a_correct_setting(PLACE, "two", DROPPING),
                "m.py@b2": a_clean("m.py@b2"),
            },
            "function-context": {
                PLACE: a_correct_setting(PLACE, "two", DOS),
                "m.py@b2": a_clean("m.py@b2"),
            },
        },
    )
    out, result = handle(
        AnswersReturned(collated.proof, _both_hold(), tmp_path / "repo")
    )
    assert result is not None, out
    advised = [one for one in out if isinstance(one, events.Advised)]
    assert [(one.role, one.address) for one in advised] == [("block-context", PLACE)]
    assert advised[0].notes == (
        "its change drops 'three', which its claim never names",
    )


# -- the fold's base is the page's text (`decision-log.md Process: #187`) ------

#: The paragraph at `n.py@b1`, a file the run did not gather: the binder holds
#: no row for it, so the page is the only thing that knows what is there.
UNGATHERED = "# seven\n# eight"


def _ungathered_page(tmp_path, text=UNGATHERED):
    """`n.py`, written beside the binder's pages and not gathered.

    Laid out the way `a_real_binder_over` lays a page, so its one comment is
    at `b1` and sits above `v1 = 1`.
    """
    root = tmp_path / "repo"
    root.mkdir(parents=True, exist_ok=True)
    (root / "n.py").write_text(
        f"v0 = 0\n{text}\nv1 = 1\n", encoding="utf-8", newline="\n"
    )


def _moved_into_n(tmp_path, reads):
    """block-context moves b1's middle line into `n.py@b1`, reading `reads`."""
    message = _message(
        tmp_path,
        {
            "block-context": {
                PLACE: a_move(PLACE, "n.py@b1", change="# two\n", reads=reads),
                "m.py@b2": a_clean("m.py@b2"),
            }
        },
    )
    _ungathered_page(tmp_path)
    return message


def test_a_move_into_an_ungathered_file_that_drops_a_word_is_refused(tmp_path):
    """The destination text is measured against the page's paragraph there,
    not against the empty string a binder without that file would give."""
    out, result = handle(_moved_into_n(tmp_path, "# seven\n# two\n"))
    assert result is None
    assert (
        "block-context",
        "n.py@b1",
        "the destination text does not keep 'eight'",
    ) in _refusals(out)
    assert any(isinstance(one, events.RolledBack) for one in out)


def test_a_move_into_an_ungathered_file_that_keeps_every_word_folds(tmp_path):
    """The control: the same move, keeping the paragraph already there. The
    destination carries the page's anchor, which no mark there supplies."""
    out, result = handle(_moved_into_n(tmp_path, "# seven\n# eight\n# two"))
    assert result is not None, _refusals(out)
    place = next(one for one in result.proof.places if one.address == "n.py@b1")
    assert place.base == UNGATHERED
    assert place.anchor == "v1 = 1"


def test_extra_destination_records_the_page_it_read(tmp_path, monkeypatch):
    """The proof keeps the sha, reading and base of the ungathered page the
    move lands in, as that page read when the collate ran."""
    from comment_review.flows import bus

    commit = bus._commit
    turns = []

    def record(proof, fold):
        assert not fold.recorded
        turns.append(fold.turn)
        return commit(proof, fold)

    monkeypatch.setattr(bus, "_commit", record)
    message = _moved_into_n(tmp_path, "# seven\n# eight\n# two")
    page = page_of(message.root / "n.py", rel="n.py")
    assert isinstance(page, Page)
    out, result = handle(message)
    assert result is not None, _refusals(out)
    assert turns == [0]
    assert result.proof.page_shas["n.py"] == page.sha
    assert result.proof.page_readings["n.py"] == page.reading
    destination = next(p for p in result.proof.places if p.address == "n.py@b1")
    assert destination.base == next(
        p.raw_text for p in page.paragraphs if p.address == "n.py@b1"
    )


@pytest.mark.parametrize("marked", [False, True])
def test_extra_returned_sheet_survives_collation_and_admission(tmp_path, marked):
    from comment_review.flows.reading_context import admit_proof

    message = _message(
        tmp_path,
        {"block-context": {PLACE: a_clean(PLACE), "m.py@b2": a_clean("m.py@b2")}},
    )
    _ungathered_page(tmp_path)
    page = page_of(message.root / "n.py", rel="n.py")
    assert isinstance(page, Page)
    marks = (
        [
            dict(
                a_correct("n.py@b1", UNGATHERED),
                anchor="v1 = 1",
                raw_text=UNGATHERED,
                change="# seven\n# EIGHT",
            )
        ]
        if marked
        else []
    )
    sheet, why = Sheet.deserialize(
        "extra", Sheet.seed("n.py", page.sha, marks, reading=page.reading)
    )
    assert sheet is not None, why
    copy = message.copies[0]
    message.copies[0] = replace(copy, sheets=(*copy.sheets, sheet))
    out, result = handle(message)
    assert result is not None, _refusals(out)
    assert result.proof.page_readings["n.py"] == page.reading
    assert admit_proof(result.proof)[1] == []
    saved = tmp_path / "extra-proof.json"
    save_proof(saved, result.proof)
    loaded, why = load_proof(saved)
    assert loaded == result.proof, why


def test_extra_returned_sheet_sha_disagreement_refuses_before_fold(
    tmp_path, monkeypatch
):
    message = _message(
        tmp_path,
        {"block-context": {PLACE: a_clean(PLACE), "m.py@b2": a_clean("m.py@b2")}},
    )
    _ungathered_page(tmp_path)
    page = page_of(message.root / "n.py", rel="n.py")
    assert isinstance(page, Page)
    sheet = Sheet("n.py", page.sha, (), reading=page.reading)
    copy = message.copies[0]
    message.copies[:] = [
        replace(copy, sheets=(*copy.sheets, sheet)),
        replace(copy, sheets=(*copy.sheets, replace(sheet, sha="other-original"))),
    ]

    def forbidden(*args, **kwargs):
        pytest.fail("conflicting original shas reached fold")

    monkeypatch.setattr("comment_review.flows.bus.Fold", forbidden)
    out, result = handle(message)
    assert result is None
    assert any("n.py: sha disagrees" in reason for _, _, reason in _refusals(out)), (
        _refusals(out)
    )


@pytest.mark.parametrize("route", ["load", "decode"])
@pytest.mark.parametrize("marks_only", [False, True])
def test_missing_both_destination_records_refuses_before_saved_work(
    tmp_path, monkeypatch, route, marks_only
):
    message = _moved_into_n(tmp_path, "# seven\n# eight\n# two")
    out, result = handle(message)
    assert result is not None, _refusals(out)
    proof = replace(
        result.proof,
        page_readings={
            p: c for p, c in result.proof.page_readings.items() if p != "n.py"
        },
        page_shas={p: s for p, s in result.proof.page_shas.items() if p != "n.py"},
    )
    if marks_only:
        proof = replace(proof, places=(), moves=())
        move = next(
            mark
            for sheet in proof.serialize()["edit_copies"][0]["sheets"]
            for mark in sheet["marks"]
            if mark["instruction"] == "move"
        )
        assert move["claim"]["to"] == "n.py@b1"
        assert "to" not in move
    before = deepcopy(proof)
    source = (message.root / "n.py").read_bytes()

    def forbidden(*args, **kwargs):
        pytest.fail(
            "missing destination metadata reached saved address/fold/chief work"
        )

    for name in ("_places_on", "_moves_on", "Fold"):
        monkeypatch.setattr(f"comment_review.flows.bus.{name}", forbidden)
    if route == "load":
        saved = tmp_path / "missing-destination.json"
        save_proof(saved, proof)
        monkeypatch.setattr(
            "comment_review.desk.proof.master_proof._places_in", forbidden
        )
        loaded, why = load_proof(saved)
        assert loaded is None
    else:
        monkeypatch.setattr(
            "comment_review.desk.proof.master_proof._places_in", forbidden
        )
        if marks_only:
            monkeypatch.setattr(
                "comment_review.desk.proof.master_proof.EditCopy.deserialize", forbidden
            )
        decoded, why = MasterProof.deserialize("saved", proof.serialize())
        assert decoded is None
    assert any("n.py" in reason and "regather" in reason for reason in why)
    assert proof == before
    assert (message.root / "n.py").read_bytes() == source


def test_destination_context_is_captured_before_installed_rules_change(
    tmp_path, monkeypatch
):
    from dataclasses import replace

    from comment_review.flows import on_the_page, verify
    from comment_review.reading.diagnostics import ReadFailure

    message = _moved_into_n(tmp_path, "# seven\n# eight\n# two")
    acquire = on_the_page.source_of
    reads = []

    def counted(path):
        reads.append(path.name)
        return acquire(path)

    monkeypatch.setattr(on_the_page, "source_of", counted)
    bases = verify.bases_and_anchors
    context_for = on_the_page.context_for
    captured = []

    def changed_after_base(copies, held):
        result = bases(copies, held)
        captured.append(context_for(message.root / "n.py"))

        def changed(path):
            context = context_for(path)
            assert not isinstance(context, ReadFailure)
            return replace(context, reader="another-reader")

        monkeypatch.setattr(on_the_page, "context_for", changed)
        return result

    monkeypatch.setattr(verify, "bases_and_anchors", changed_after_base)
    out, result = handle(message)
    assert result is not None, _refusals(out)
    assert reads.count("n.py") == 1
    assert result.proof.page_readings["n.py"] == captured[0]


def test_an_add_over_prose_in_an_ungathered_file_that_drops_a_word_is_refused(
    tmp_path,
):
    """An `add` at a place the binder does not hold, on a sheet the copy
    carries for that page, is held to the prose the page has there."""
    message = _message(
        tmp_path,
        {
            "block-context": {
                PLACE: a_clean(PLACE),
                "m.py@b2": a_clean("m.py@b2"),
            }
        },
    )
    _ungathered_page(tmp_path)
    add = {
        **BlankMark("n.py@b1", "v1 = 1", "").serialize(),
        **an_add("n.py@b1", reads="# seven\n# a new line"),
        "change": "# a new line",
    }
    copy = message.copies[0]
    page = page_of(tmp_path / "repo" / "n.py", rel="n.py")
    assert isinstance(page, Page)
    sheet, why = Sheet.deserialize(
        "n.py",
        Sheet.seed("n.py", "", [add], reading=page.reading),
    )
    assert sheet is not None, why
    message.copies[0] = replace(copy, sheets=(*copy.sheets, sheet))
    out, result = handle(message)
    assert result is None
    assert (
        "block-context",
        "n.py@b1",
        "the text does not keep 'eight'",
    ) in _refusals(out)


def test_a_move_and_an_add_into_one_ungathered_place_compose_on_different_sentences(
    tmp_path,
):
    """Each role's text keeps the paragraph there and adds a different line,
    so the two compose against the page's paragraph. Measured against
    nothing, every line of each would be new and the two would contest."""
    message = _message(
        tmp_path,
        {
            "block-context": {
                PLACE: a_move(
                    PLACE, "n.py@b1", change="# two\n", reads="# two\n" + UNGATHERED
                ),
                "m.py@b2": a_clean("m.py@b2"),
            },
            "function-context": {
                PLACE: a_clean(PLACE),
                "m.py@b2": a_clean("m.py@b2"),
            },
        },
    )
    _ungathered_page(tmp_path)
    add = {
        **BlankMark("n.py@b1", "v1 = 1", "").serialize(),
        **an_add("n.py@b1", reads=UNGATHERED + "\n# six"),
        "change": "# six",
    }
    page = page_of(tmp_path / "repo" / "n.py", rel="n.py")
    assert isinstance(page, Page)
    sheet, why = Sheet.deserialize(
        "n.py",
        Sheet.seed("n.py", "", [add], reading=page.reading),
    )
    assert sheet is not None, why
    copy = message.copies[1]
    message.copies[1] = replace(copy, sheets=(*copy.sheets, sheet))
    out, result = handle(message)
    assert result is not None, _refusals(out)
    assert _state_at(result.proof, "n.py@b1") != "contested"


def test_a_move_into_a_file_this_checkout_does_not_hold_is_refused_by_name(
    tmp_path,
):
    """A page a mark touches that cannot be read is refused before the fold
    opens, naming the page, in the one wording every reader of a page uses."""
    message = _message(
        tmp_path,
        {
            "block-context": {
                PLACE: a_move(PLACE, "gone.py@b1", change="# two\n", reads="# two"),
                "m.py@b2": a_clean("m.py@b2"),
            }
        },
    )
    out, result = handle(message)
    assert result is None
    reasons = [reason for _role, address, reason in _refusals(out) if address == PLACE]
    assert any("no page can be read at gone.py" in reason for reason in reasons), (
        reasons
    )


# -- a move's placement, asked once for its pair (`Process: #195`) ------------

MOVED_FROM = "# one\n# two\n# three"
ARRIVAL = "# four\n# two\n# five\n# six"


def _a_move_two_roles_read(tmp_path):
    root = tmp_path / "repo"
    binder = a_real_binder_over(root, {"m.py@b1": MOVED_FROM, "m.py@b2": OTHER})
    by_role = {
        "block-context": {
            "m.py@b1": a_move("m.py@b1", "m.py@b2", change="# two\n", reads=ARRIVAL),
            "m.py@b2": a_clean("m.py@b2"),
        },
        "module-context": {
            "m.py@b1": a_clean("m.py@b1"),
            "m.py@b2": a_clean("m.py@b2"),
        },
    }
    copies = [returned(wire) for wire in copies_over(binder, by_role)]
    return CopiesReturned("4c", copies, binder, root, None), root


def _answering(batch_slots, answer_for):
    out = []
    for slot in batch_slots:
        name = answer_for(slot)
        out.append({**slot, "instruction": name, "reason": "r", **_owed(name)})
    return out


def _slots_of(result):
    """A committed result's batch, which these cases expect to hold slots."""
    assert result is not None and result.batch is not None
    return result.batch


def _answered(result, answer_for):
    """Every slot of `result`'s batch, answered by `answer_for`."""
    return {
        role: _answering(slots, answer_for) for role, slots in _slots_of(result).items()
    }


def _placement_or_clean(placement):
    """An answer-for that answers each placement `placement` and the rest `clean`."""
    return lambda s: placement if s["question"] == "placement" else "clean"


class TestAMovesPlacementIsAskedOnce:
    """`decision-log.md Process: #195`, board P1."""

    def test_the_other_reader_is_sent_one_placement_slot(self, tmp_path):
        message, _root = _a_move_two_roles_read(tmp_path)
        _out, result = handle(message)
        assert result is not None
        batch = _slots_of(result)
        slots = [s for s in batch["module-context"] if s["question"] == "placement"]
        assert [(s["address"], s["to"]) for s in slots] == [("m.py@b1", "m.py@b2")]
        assert slots[0]["movers"] == [
            {"role": "block-context", "snippet": "# two\n", "raw_text": ARRIVAL}
        ]
        assert "block-context" not in batch or not [
            s for s in batch["block-context"] if s["question"] == "placement"
        ]
        assert [m.placement for m in result.proof.moves] == ["open"]

    def test_agree_and_clean_land_the_paragraph_once(self, tmp_path):
        """The placement is agreed first; each end's text is then put to the
        reader that has not seen it, and its `clean` settles both."""
        message, root = _a_move_two_roles_read(tmp_path)
        _out, first = handle(message)
        assert first is not None
        answers = _answered(first, _placement_or_clean("agree"))
        out, agreed = handle(AnswersReturned(first.proof, answers, root))
        assert agreed is not None, out
        assert [m.placement for m in agreed.proof.moves] == ["agreed"]
        answers = _answered(agreed, _placement_or_clean("agree"))
        out, result = handle(AnswersReturned(agreed.proof, answers, root))
        assert result is not None, out
        texts = {p.address: p.text for p in result.proof.places}
        assert texts["m.py@b1"] == "# one\n# three"
        assert texts["m.py@b2"] == ARRIVAL

    def test_every_mover_of_a_move_is_in_its_placement_slot(self, tmp_path):
        """Two roles move text between the same two places, each taking its
        own snippet (`Process: #196`). The one slot puts both to the reader,
        not the lowest-named mover's alone."""
        root = tmp_path / "repo"
        binder = a_real_binder_over(root, {"m.py@b1": MOVED_FROM, "m.py@b2": OTHER})
        also = "# four\n# three\n# five\n# six"
        by_role = {
            "block-context": {
                "m.py@b1": a_move(
                    "m.py@b1", "m.py@b2", change="# two\n", reads=ARRIVAL
                ),
                "m.py@b2": a_clean("m.py@b2"),
            },
            "function-context": {
                "m.py@b1": a_move("m.py@b1", "m.py@b2", change="# three", reads=also),
                "m.py@b2": a_clean("m.py@b2"),
            },
            "module-context": {
                "m.py@b1": a_clean("m.py@b1"),
                "m.py@b2": a_clean("m.py@b2"),
            },
        }
        copies = [returned(wire) for wire in copies_over(binder, by_role)]
        out, result = handle(CopiesReturned("4c", copies, binder, root, None))
        assert result is not None, out
        (slot,) = [
            s
            for s in _slots_of(result)["module-context"]
            if s["question"] == "placement"
        ]
        assert slot["movers"] == [
            {"role": "block-context", "snippet": "# two\n", "raw_text": ARRIVAL},
            {"role": "function-context", "snippet": "# three", "raw_text": also},
        ]

    def test_a_stet_puts_it_to_the_mover_and_the_stetter(self, tmp_path):
        message, root = _a_move_two_roles_read(tmp_path)
        _out, first = handle(message)
        assert first is not None
        answers = _answered(first, _placement_or_clean("stet"))
        _out, result = handle(AnswersReturned(first.proof, answers, root))
        assert result is not None
        batch = _slots_of(result)
        assert [m.placement for m in result.proof.moves] == ["contested"]
        for role in ("block-context", "module-context"):
            assert [s["to"] for s in batch[role] if s["question"] == "placement"] == [
                "m.py@b2"
            ]

    @pytest.mark.parametrize("placement", [True, False])
    def test_turn_checks_against_the_slots_written_in_the_batch(
        self, tmp_path, monkeypatch, placement
    ):
        from comment_review.flows import bus
        from comment_review.flows.answers import Slot, slot_key

        message, root = _a_move_two_roles_read(tmp_path)
        _out, first = handle(message)
        assert first is not None and first.batch is not None
        if not placement:
            agreeing = _answered(first, _placement_or_clean("agree"))
            out, first = handle(AnswersReturned(first.proof, agreeing, root))
            assert first is not None and first.batch is not None, out
        assert all(
            (slot["question"] == "placement") == placement
            for slots in first.batch.values()
            for slot in slots
        )
        proof_path = tmp_path / "round-trip.json"
        save_proof(proof_path, first.proof)
        proof, why = load_proof(proof_path)
        assert not why and proof is not None

        validate = bus.answers_of
        batch = first.batch

        def check_slots(role, sent, *args):
            written = {slot_key(slot): slot for slot in batch[role]}
            assert sent.keys() == written.keys()
            for key, slot in sent.items():
                assert isinstance(slot, Slot)
                assert slot.key == key
                context = slot.answer_context()
                assert context == {field: written[key][field] for field in context}
            return validate(role, sent, *args)

        monkeypatch.setattr(bus, "answers_of", check_slots)
        answers = _answered(first, _placement_or_clean("stet"))
        out, second = handle(AnswersReturned(proof, answers, root))
        assert second is not None, out

    def test_a_turn_that_asks_only_placements_is_counted(self, tmp_path):
        """The second turn's slots are the contested move's alone, so its
        answers are recorded on the move and on no place; the proof stands at
        that turn all the same."""
        message, root = _a_move_two_roles_read(tmp_path)
        _out, first = handle(message)
        assert first is not None
        answers = _answered(first, _placement_or_clean("stet"))
        _out, second = handle(AnswersReturned(first.proof, answers, root))
        batch = _slots_of(second)
        assert {s["question"] for slots in batch.values() for s in slots} == {
            "placement"
        }
        assert second is not None
        answers = _answered(second, lambda s: "stet")
        out, third = handle(AnswersReturned(second.proof, answers, root))
        assert third is not None, out
        assert turn_of(third.proof) == 2

    def test_a_placement_answer_from_a_role_not_asked_is_refused(self, tmp_path):
        """Review Focus 4."""
        message, root = _a_move_two_roles_read(tmp_path)
        _out, first = handle(message)
        assert first is not None
        answers = _answered(first, _placement_or_clean("agree"))
        stray = {
            "address": "m.py@b1",
            "to": "m.py@b2",
            "instruction": "agree",
            "reason": "r",
        }
        answers.setdefault("block-context", []).append(stray)
        out, result = handle(AnswersReturned(first.proof, answers, root))
        assert result is None
        assert (
            "block-context",
            "m.py@b1 -> m.py@b2",
            "not put to block-context -- this move is put to module-context",
        ) in _refusals(out)


def _taken_in(*addresses):
    """The chief's ruling at each of `addresses`, taking block-context's text."""
    return [
        {"address": a, "answer": "taken_in", "side": "block-context", "reason": "r"}
        for a in addresses
    ]


class TestAnOpenMoveIsNotTranscribed:
    """A move whose placement is undecided closes only on the chief's
    placement ruling. The write end reads the proof's moves and refuses one
    that is still open, so the paragraph cannot land at one end while the
    other keeps it."""

    def _ruled(self, tmp_path):
        """A contested move the chief takes in, then its two ends' words."""
        message, root = _a_move_two_roles_read(tmp_path)
        _out, first = handle(message)
        assert first is not None
        answers = _answered(first, _placement_or_clean("stet"))
        out, second = handle(AnswersReturned(first.proof, answers, root))
        assert second is not None, out
        placement = {
            "address": "m.py@b1",
            "to": "m.py@b2",
            "answer": "taken_in",
            "side": "block-context",
            "reason": "r",
        }
        out, placed = handle(DispositionsWritten(second.proof, [placement]))
        assert placed is not None, out
        out, closed = handle(
            DispositionsWritten(placed.proof, _taken_in("m.py@b1", "m.py@b2"))
        )
        assert closed is not None, out
        return closed.proof, root

    def test_a_contested_move_the_chief_ruled_is_transcribed(self, tmp_path):
        proof, root = self._ruled(tmp_path)
        assert [m.placement for m in proof.moves] == ["agreed"]
        (schedule,) = chief_docket_of(proof, root).schedules
        assert [(one.cue, one.text) for one in schedule.alterations] == [
            ("b1", "# one\n# three"),
            ("b2", ARRIVAL),
        ]

    def test_a_move_that_will_not_read_is_refused(self, tmp_path):
        proof, _root = self._ruled(tmp_path)
        wire = proof.serialize()
        wire["moves"] = [{"origin": "m.py@b1"}]
        got, why = MasterProof.deserialize("p.json", wire)
        assert got is None
        assert why == ["p.json: move 1: a move needs its `destination`"]


# -- a human question is asked before the fold (`Process: #197`) -------------


def _with_a_human_query(tmp_path):
    root = tmp_path / "repo"
    binder = a_real_binder_over(root, {"m.py@b1": BASE, "m.py@b2": OTHER})
    by_role = {
        "block-context": {
            "m.py@b1": a_query("m.py@b1", Shape.HUMAN_REVIEW_NECESSARY),
            "m.py@b2": a_clean("m.py@b2"),
        },
        "module-context": {
            "m.py@b1": a_clean("m.py@b1"),
            "m.py@b2": a_clean("m.py@b2"),
        },
    }
    copies = [returned(wire) for wire in copies_over(binder, by_role)]
    return binder, root, copies


class TestAHumanQuestionIsAskedBeforeTheFold:
    """`decision-log.md Process: #197`: no human question reaches a fold."""

    @pytest.mark.parametrize("at", ["m.py@b1", "m.py@b2"])
    def test_a_human_query_at_either_move_end_never_folds(
        self, tmp_path, monkeypatch, at
    ):
        root = tmp_path / "repo"
        binder = a_real_binder_over(root, {"m.py@b1": BASE, "m.py@b2": OTHER})
        by_role = {
            "block-context": {
                "m.py@b1": a_move(
                    "m.py@b1", "m.py@b2", change=BASE, reads=BASE + "\n" + OTHER
                ),
                "m.py@b2": a_clean("m.py@b2"),
            },
            "module-context": {
                "m.py@b1": a_clean("m.py@b1"),
                "m.py@b2": a_clean("m.py@b2"),
                at: {
                    **a_query(at, Shape.HUMAN_REVIEW_NECESSARY),
                    "reason": "Where does this belong?",
                },
            },
        }
        copies = [returned(wire) for wire in copies_over(binder, by_role)]

        def must_not_fold(*args, **kwargs):
            pytest.fail("a human query at a move end reached Fold")

        monkeypatch.setattr("comment_review.flows.bus.Fold", must_not_fold)
        out, result = handle(CopiesReturned("4c", copies, binder, root, None))
        assert result is None
        assert [
            (e.role, e.at, e.question)
            for e in out
            if isinstance(e, events.AsksTheHuman)
        ] == [("module-context", at, "Where does this belong?")]
        assert not any(isinstance(e, events.Committed) for e in out)

    def test_an_unanswered_human_query_rolls_the_stage_back_naming_it(
        self, tmp_path, monkeypatch
    ):
        binder, root, copies = _with_a_human_query(tmp_path)

        def must_not_fold(*args, **kwargs):
            pytest.fail("a human query reached Fold")

        monkeypatch.setattr("comment_review.flows.bus.Fold", must_not_fold)
        out, result = handle(CopiesReturned("4c", copies, binder, root, None))
        assert result is None
        asks = [e for e in out if isinstance(e, events.AsksTheHuman)]
        assert [(e.role, e.at, e.answer) for e in asks] == [
            ("block-context", "m.py@b1", "")
        ]
        assert isinstance(out[-1], events.RolledBack)
        assert not any(isinstance(e, events.Refused) for e in out)

    def test_an_answered_query_still_rolls_back_and_carries_the_answer(self, tmp_path):
        binder, root, copies = _with_a_human_query(tmp_path)
        asked = a_query("m.py@b1", Shape.HUMAN_REVIEW_NECESSARY)["reason"]
        human = HumanLedger(
            questions=(QuestionRecord("block-context", "m.py@b1", asked, "Keep it."),)
        )
        out, result = handle(CopiesReturned("4c", copies, binder, root, None, human))
        assert result is None
        (ask,) = [e for e in out if isinstance(e, events.AsksTheHuman)]
        assert ask.answer == "Keep it."

    def test_once_the_role_replaces_its_query_the_stage_folds(self, tmp_path):
        root = tmp_path / "repo"
        binder = a_real_binder_over(root, {"m.py@b1": BASE, "m.py@b2": OTHER})
        by_role = {
            role: {"m.py@b1": a_clean("m.py@b1"), "m.py@b2": a_clean("m.py@b2")}
            for role in ("block-context", "module-context")
        }
        copies = [returned(wire) for wire in copies_over(binder, by_role)]
        human = HumanLedger(
            questions=(QuestionRecord("block-context", "m.py@b1", "q", "Keep it."),)
        )
        _out, result = handle(CopiesReturned("4c", copies, binder, root, None, human))
        assert result is not None

    def test_a_human_answer_in_a_turn_rolls_the_turn_back_naming_its_move(
        self, tmp_path, monkeypatch
    ):
        """Review Focus 1. A human question answered at a placement slot is
        named by the move's key, and one at a composition slot by the place's
        address -- the second asked once the move is agreed, since an end of
        an open move is `to-come` and asks nothing."""
        message, root = _a_move_two_roles_read(tmp_path)
        _out, first = handle(message)
        assert first is not None and first.batch is not None
        human_query = {
            "shape": "human-review-necessary",
            "attempted": "read both",
            "settles": "the author",
        }

        def asking(question):
            def answer_for(slot):
                if slot["question"] == question:
                    return {
                        **slot,
                        "instruction": "query",
                        "reason": "ask the author",
                        "claim": human_query,
                    }
                return {**slot, "instruction": "clean", "reason": "r", **_owed("clean")}

            return answer_for

        def asks_in(result, question):
            assert result.batch is not None
            answer_for = asking(question)
            answers = {
                role: [answer_for(s) for s in slots]
                for role, slots in result.batch.items()
            }
            with monkeypatch.context() as guard:

                def must_not_fold(*args, **kwargs):
                    pytest.fail("a human answer reached Fold")

                guard.setattr("comment_review.flows.bus.Fold", must_not_fold)
                out, turned = handle(AnswersReturned(result.proof, answers, root))
            assert turned is None
            assert not any(isinstance(e, events.Committed) for e in out)
            return [(e.role, e.at) for e in out if isinstance(e, events.AsksTheHuman)]

        assert asks_in(first, "placement") == [("module-context", "m.py@b1 -> m.py@b2")]
        answers = _answered(first, _placement_or_clean("agree"))
        out, agreed = handle(AnswersReturned(first.proof, answers, root))
        assert agreed is not None, out
        assert asks_in(agreed, "composition") == [
            ("module-context", "m.py@b1"),
            ("module-context", "m.py@b2"),
        ]

    def test_stage_report_keeps_pre_fold_questions_and_refusals(
        self, tmp_path, monkeypatch
    ):
        """Review Focus 4."""
        binder, root, copies = _with_a_human_query(tmp_path)
        broken = [
            returned(w)
            for w in copies_over(
                binder,
                {
                    "module-context": {
                        "m.py@b1": a_correct("m.py@b1", "a sentence that is not there"),
                        "m.py@b2": a_clean("m.py@b2"),
                    }
                },
            )
        ]

        def must_not_fold(*args, **kwargs):
            pytest.fail("a human query beside a refusal reached Fold")

        monkeypatch.setattr("comment_review.flows.bus.Fold", must_not_fold)
        out, result = handle(
            CopiesReturned("4c", [copies[0], *broken], binder, root, None)
        )
        assert result is None
        assert any(isinstance(e, events.Refused) for e in out)
        assert any(isinstance(e, events.AsksTheHuman) for e in out)
        assert not any(isinstance(e, events.Committed) for e in out)
        assert isinstance(out[-1], events.RolledBack)


class TestExactAddressMatchingOnBus:
    def test_answers_returned_refuses_wrong_case_path_half(self, tmp_path):
        root = tmp_path / "repo"
        binder = a_real_binder_over(root, {"m.py@b1": TYPOS})
        copies = [returned(w) for w in copies_over(binder, patched("m.py@b1"))]
        _, result = handle(CopiesReturned("4c", copies, binder, root, None))
        assert result is not None and result.batch
        answers = {
            role: [
                {
                    **slot,
                    "address": "M.py@b1",
                    "instruction": "hold",
                    "reason": "stands",
                }
                for slot in slots
            ]
            for role, slots in result.batch.items()
        }
        out, turned = handle(AnswersReturned(result.proof, answers, root))
        assert turned is None
        reasons = _refusals(out)
        assert any(
            addr == "M.py@b1" and "not carried forward" in why
            for _, addr, why in reasons
        ), reasons
        assert any(
            addr == "m.py@b1" and "unanswered" in why for _, addr, why in reasons
        ), reasons

    def test_dispositions_written_refuses_wrong_case_path_half(self, tmp_path):
        root = tmp_path / "repo"
        binder = a_real_binder_over(root, {"m.py@b1": BASE})
        copies = [
            returned(w)
            for w in copies_over(
                binder,
                {
                    "block-context": {"m.py@b1": a_correct("m.py@b1", "# two")},
                    "function-context": {"m.py@b1": a_clean("m.py@b1")},
                },
            )
        ]
        _, result = handle(CopiesReturned("4c", copies, binder, root, None))
        assert result is not None
        out, closed = handle(
            DispositionsWritten(
                result.proof,
                [
                    {
                        "address": "M.py@b1",
                        "answer": "taken_in",
                        "side": "original",
                        "reason": "keep",
                    }
                ],
            )
        )
        assert closed is None
        reasons = _refusals(out)
        assert any(
            addr == "M.py@b1" and "not carried forward" in why
            for _, addr, why in reasons
        ), reasons


class TestCrossStageAndMoveFlipDispositions:
    @pytest.mark.parametrize(
        "side,expected",
        [("block-context", "agreed"), ("original", "withdrawn")],
    )
    def test_cross_stage_move_closes_on_dispositions_written(
        self, tmp_path, side, expected
    ):
        root = tmp_path / "repo"
        binder = a_real_binder_over(root, {"m.py@b1": MOVED_FROM, "m.py@b2": OTHER})
        move = a_move("m.py@b1", "m.py@b2", change="# two\n", reads=ARRIVAL)
        copies = [
            returned(wire)
            for wire in copies_over(
                binder,
                {
                    "block-context": {
                        "m.py@b1": move,
                        "m.py@b2": a_clean("m.py@b2"),
                    },
                    "function-context": {
                        "m.py@b1": move,
                        "m.py@b2": a_clean("m.py@b2"),
                    },
                },
            )
        ]
        out, collated = handle(
            CopiesReturned(
                "4c",
                copies,
                binder,
                root,
                prior_settled={"m.py@b1": ("4a", "ownership settled")},
            )
        )
        assert collated is not None, out
        assert [m.placement for m in collated.proof.moves] == ["contested"]
        assert collated.proof.moves[0].owed == ()

        out, closed = handle(
            DispositionsWritten(
                collated.proof,
                [
                    _ruling("m.py@b1", "taken_in", to="m.py@b2", side=side),
                ],
            )
        )
        assert closed is not None, out
        assert [m.placement for m in closed.proof.moves] == [expected]
        if side == "block-context":
            by_addr = {p.address: p for p in closed.proof.places}
            assert by_addr["m.py@b1"].state is State.COMPOSED
            assert by_addr["m.py@b2"].state is State.COMPOSED
            assert by_addr["m.py@b1"].owed == ("function-context",)
            assert by_addr["m.py@b2"].owed == ("function-context",)
        else:
            by_addr = {p.address: p for p in closed.proof.places}
            assert by_addr["m.py@b1"].state is State.STANDS
            assert by_addr["m.py@b2"].state is State.STANDS

    def test_same_message_move_flip_and_endpoint_ruling_is_refused(self, tmp_path):
        root = tmp_path / "repo"
        binder = a_real_binder_over(
            root,
            {"m.py@b1": BASE, "m.py@b2": OTHER, "n.py@b1": "# dest"},
        )
        copies = [
            returned(wire)
            for wire in copies_over(
                binder,
                {
                    "block-context": {
                        "m.py@b1": a_move(
                            "m.py@b1",
                            "n.py@b1",
                            change="# two",
                            reads="# dest\n# two",
                        ),
                        "m.py@b2": a_clean("m.py@b2"),
                        "n.py@b1": a_patch("n.py@b1", "dest", "DEST", "# DEST\n"),
                    },
                    "function-context": {
                        "m.py@b1": a_clean("m.py@b1"),
                        "m.py@b2": a_correct_setting(
                            "m.py@b2", "five", "# four\n# FIVE\n# six"
                        ),
                        "n.py@b1": a_clean("n.py@b1"),
                    },
                },
            )
        ]
        out, collated = handle(CopiesReturned("4c", copies, binder, root))
        assert collated is not None, out
        out, placed = handle(
            DispositionsWritten(
                collated.proof,
                [_ruling("m.py@b1", "taken_in", to="n.py@b1", side="block-context")],
            )
        )
        assert placed is not None, out

        # Flipping the move to `original` while ruling either endpoint in the
        # same message must be refused before `row.reads` runs on stale state.
        out, refused_flip = handle(
            DispositionsWritten(
                placed.proof,
                [
                    _ruling("m.py@b1", "taken_in", to="n.py@b1", side="original"),
                    _ruling("n.py@b1", "recast", prose="# dest\n"),
                    _ruling("m.py@b1", "taken_in", side="original"),
                ],
                root=root,
            )
        )
        assert refused_flip is None
        reasons = _refusals(out)
        for endpoint in ("m.py@b1", "n.py@b1"):
            assert any(
                addr == endpoint and "placement changes in this message" in why
                for _, addr, why in reasons
            ), reasons
        assert not any("nothing to recast" in why for _, _, why in reasons), reasons

        # Restating the same `taken_side` is not a flip and permits ruling ends.
        out, ok_same_side = handle(
            DispositionsWritten(
                placed.proof,
                [
                    _ruling("m.py@b1", "taken_in", to="n.py@b1", side="block-context"),
                    _ruling("n.py@b1", "taken_in", side="block-context"),
                ],
            )
        )
        assert ok_same_side is not None, out
        assert [m.placement for m in ok_same_side.proof.moves] == ["agreed"]

        # Flipping from `ok_same_side.proof` alongside an unrelated place ruling
        # commits and clears the now-stale `n.py@b1` endpoint disposition.
        out, ok_unrelated = handle(
            DispositionsWritten(
                ok_same_side.proof,
                [
                    _ruling("m.py@b1", "taken_in", to="n.py@b1", side="original"),
                    _ruling("m.py@b2", "taken_in", side="function-context"),
                ],
            )
        )
        assert ok_unrelated is not None, out
        assert [m.placement for m in ok_unrelated.proof.moves] == ["withdrawn"]
        by_addr = {p.address: p for p in ok_unrelated.proof.places}
        assert by_addr["n.py@b1"].disposition is None
