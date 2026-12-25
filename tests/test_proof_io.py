"""`flows.proof_io`: the middle's artifacts on disk, raw JSON at the ends only.

`Process: #65`, `#67`. What a save writes its load reads back equal, and every
way a file fails to be the artifact it claims is named rather than raised --
in one wording, since every command reads through here (T17 of
`TODO/no-command-for-the-middle.md`).
"""

import json
from dataclasses import replace
from pathlib import Path

import pytest
from helpers import (
    REPO,
    a_binder_over,
    a_correct,
    a_master_proof,
    copies_over,
)

from comment_review.binder.binder import Binder
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.flows.proof_io import (
    format_json,
    load_answers,
    load_batch,
    load_binder,
    load_copy,
    load_docket,
    load_proof,
    load_topology,
    load_value,
    repo_root_of,
    save_batch,
    save_json,
    save_proof,
    save_text,
    save_wire,
)


def a_proof(tmp_path):
    return a_master_proof(
        tmp_path / "repo", {"block-context": {"m.py@b1": a_correct("m.py@b1")}}
    )


@pytest.mark.parametrize("changed", [False, True])
def test_a_saved_proof_loads_and_is_admitted_by_its_reader(
    tmp_path, monkeypatch, changed
):
    from conftest import install_another_reader

    from comment_review.desk.proof.place import Place
    from comment_review.flows import reading_context
    from comment_review.reading.context import ReadingContext

    proof = a_proof(tmp_path)
    context = reading_context.context_for(Path("m.py"))
    assert isinstance(context, ReadingContext)
    copies = tuple(
        replace(
            copy, sheets=tuple(replace(sheet, reading=context) for sheet in copy.sheets)
        )
        for copy in proof.edit_copies
    )
    proof = replace(
        proof,
        edit_copies=copies,
        page_readings={"m.py": context, "extra.py": context},
        page_shas={"extra.py": "original-sha"},
    )
    path = tmp_path / "proof.json"
    save_proof(path, proof)
    before = path.read_bytes()
    decoded = []
    deserialize = Place.deserialize

    def decode(*args, **kwargs):
        decoded.append(True)
        return deserialize(*args, **kwargs)

    monkeypatch.setattr(Place, "deserialize", decode)
    if changed:
        install_another_reader(monkeypatch)
    # The load decodes the container; the installed reader is the question of
    # the entry point that reads the proof, asked once there.
    loaded, why = load_proof(path)
    assert loaded is not None, why
    assert loaded == proof, why
    assert decoded
    assert loaded.page_readings["extra.py"] == context
    _, why = reading_context.admit_proof(loaded)
    if changed:
        assert any("regather" in one.text and "differs" in one.text for one in why)
    else:
        assert why == []
    assert path.read_bytes() == before


def test_load_copy_keeps_partial_copy_with_missing_metadata_raw(tmp_path):
    path = tmp_path / "partial.json"
    value = {"role": "block-context", "sheets": [{"path": "m.py", "marks": []}]}
    path.write_text(json.dumps(value), encoding="utf-8")
    before = path.read_bytes()
    assert load_copy(path) == (value, [])
    assert path.read_bytes() == before


class TestTheRoundTrip:
    def test_what_save_writes_load_reads_back_equal(self, tmp_path):
        proof = a_proof(tmp_path)
        save_proof(tmp_path / "p.json", proof)
        got, why = load_proof(tmp_path / "p.json")
        assert why == []
        assert got == proof

    def test_a_read_proof_saves_to_the_same_file(self, tmp_path):
        """Each mark is stored once and each place points at it, so reading a
        proof and saving it again writes the file it was read from, byte for
        byte."""
        save_proof(tmp_path / "p.json", a_proof(tmp_path))
        got, why = load_proof(tmp_path / "p.json")
        assert why == [] and got is not None
        save_proof(tmp_path / "again.json", got)
        assert (tmp_path / "again.json").read_bytes() == (
            tmp_path / "p.json"
        ).read_bytes()

    def test_the_file_is_the_containers_own_wire(self, tmp_path):
        """No second shape: what is on disk is `MasterProof.serialize`."""
        import json

        proof = a_proof(tmp_path)
        save_proof(tmp_path / "p.json", proof)
        on_disk = json.loads((tmp_path / "p.json").read_text(encoding="utf-8"))
        assert on_disk == proof.serialize()


class TestEveryFailureIsNamed:
    @pytest.mark.parametrize("kind", ["place", "move"])
    @pytest.mark.parametrize("with_asking", [False, True])
    def test_a_human_held_proof_is_rejected_by_name_state_and_address(
        self, tmp_path, kind, with_asking
    ):
        wire = a_proof(tmp_path).serialize()
        if kind == "place":
            wire["places"][0]["state"] = "unsettlable"
            old_state = "unsettlable"
        else:
            wire["moves"] = [
                {"origin": "m.py@b1", "destination": "m.py@b2", "placement": "held"}
            ]
            old_state = "held"
        if with_asking:
            wire["places" if kind == "place" else "moves"][0]["asking"] = [
                "block-context: Who owns this?"
            ]
        source = tmp_path / "old-proof.json"
        source.write_text(json.dumps(wire), encoding="utf-8")
        got, why = load_proof(source)
        assert got is None
        assert any(
            "old-proof.json" in one and "m.py@b1" in one and repr(old_state) in one
            for one in why
        )

    @pytest.mark.parametrize("kind", ["place", "move"])
    def test_a_retired_asking_lifecycle_is_not_silently_reinterpreted(
        self, tmp_path, kind
    ):
        wire = a_proof(tmp_path).serialize()
        if kind == "place":
            wire["places"][0]["asking"] = ["block-context: Who owns this?"]
        else:
            wire["moves"] = [
                {
                    "origin": "m.py@b1",
                    "destination": "m.py@b2",
                    "placement": "agreed",
                    "asking": ["block-context: Who owns this?"],
                }
            ]
        source = tmp_path / "old-proof.json"
        source.write_text(json.dumps(wire), encoding="utf-8")
        got, why = load_proof(source)
        assert got is None
        assert any(
            "old-proof.json" in one and "m.py@b1" in one and "asking" in one
            for one in why
        )

    def test_a_missing_file(self, tmp_path):
        got, why = load_proof(tmp_path / "nope.json")
        assert got is None
        assert len(why) == 1 and "nope.json" in why[0]

    def test_text_that_is_not_an_object(self, tmp_path):
        (tmp_path / "p.json").write_text("[1, 2]", encoding="utf-8")
        got, why = load_proof(tmp_path / "p.json")
        assert got is None
        assert len(why) == 1 and "p.json" in why[0]

    def test_an_object_that_is_not_a_proof_is_the_containers_refusal(self, tmp_path):
        (tmp_path / "p.json").write_text('{"stage": "4c"}', encoding="utf-8")
        got, why = load_proof(tmp_path / "p.json")
        assert got is None
        assert any("edit_copies" in one for one in why)


class TestTheOtherArtifacts:
    """The binder, a copy, a batch and any value -- the same three steps each."""

    def test_a_binder_round_trips_through_the_container(self, tmp_path):
        binder = a_binder_over({"m.py@b1": "# one\n"})
        (tmp_path / "b.json").write_text(
            json.dumps(binder.serialize()), encoding="utf-8"
        )
        got, why = load_binder(tmp_path / "b.json")
        assert why == []
        assert isinstance(got, Binder)
        assert got.serialize() == binder.serialize()

    def test_a_binder_that_is_not_one_is_refused_by_the_container(self, tmp_path):
        (tmp_path / "b.json").write_text('{"pages": "oops"}', encoding="utf-8")
        got, why = load_binder(tmp_path / "b.json")
        assert got is None
        assert why

    def test_a_copy_loads_as_its_wire_dict_and_save_wire_writes_the_same(
        self, tmp_path
    ):
        binder = a_binder_over({"m.py@b1": "# one\n"})
        (wire,) = copies_over(
            binder, {"block-context": {"m.py@b1": a_correct("m.py@b1")}}
        )
        copy, why = EditCopy.deserialize("c", wire)
        assert copy is not None, why
        save_wire(tmp_path / "c.json", copy.serialize())
        loaded, why = load_copy(tmp_path / "c.json")
        assert why == []
        assert loaded == copy.serialize()

    def test_a_copy_that_is_not_an_object_is_named(self, tmp_path):
        (tmp_path / "c.json").write_text("[]", encoding="utf-8")
        loaded, why = load_copy(tmp_path / "c.json")
        assert loaded == {}
        assert len(why) == 1 and "c.json" in why[0]

    def test_a_batch_round_trips_and_a_non_list_role_is_left_out(self, tmp_path):
        save_batch(tmp_path / "b.json", {"block-context": [{"address": "m.py@b1"}]})
        batch, why = load_batch(tmp_path / "b.json")
        assert why == []
        assert batch == {"block-context": [{"address": "m.py@b1"}]}
        (tmp_path / "b.json").write_text('{"block-context": "nope"}', encoding="utf-8")
        batch, why = load_batch(tmp_path / "b.json")
        assert batch == {}
        assert any("names no role" in one for one in why)

    def test_any_value_loads_and_a_non_json_file_is_named(self, tmp_path):
        (tmp_path / "v.json").write_text("[1, {}]", encoding="utf-8")
        assert load_value(tmp_path / "v.json") == ([1, {}], [])
        (tmp_path / "v.json").write_text("{nope", encoding="utf-8")
        value, why = load_value(tmp_path / "v.json")
        assert value is None
        assert any("not JSON" in one for one in why)

    def test_the_root_a_binder_carries_is_what_the_commands_resolve_against(self):
        binder = a_binder_over({"m.py@b1": "# one\n"})
        assert str(binder.root) == binder.read_from["root"]
        assert REPO.exists()

    def test_load_docket_round_trips_and_names_every_failure(self, tmp_path):
        from helpers import a_docket_over, a_small_real_tree

        from comment_review.docket.docket import Docket

        original = a_docket_over(a_small_real_tree(tmp_path), ["mark.py"])
        path = tmp_path / "docket.json"
        save_json(path, original.serialize())
        docket, why = load_docket(path)
        assert why == []
        assert isinstance(docket, Docket)
        assert docket == original

        missing, why = load_docket(tmp_path / "missing.json")
        assert missing is None
        assert len(why) == 1 and "missing.json" in why[0]

        bad_utf8 = tmp_path / "bad-utf8.json"
        bad_utf8.write_bytes(b"\xff\xfe")
        got, why = load_docket(bad_utf8)
        assert got is None
        assert len(why) == 1 and "bad-utf8.json" in why[0]

        not_obj = tmp_path / "list.json"
        not_obj.write_text("[]", encoding="utf-8")
        got, why = load_docket(not_obj)
        assert got is None
        assert len(why) == 1 and "docket" in why[0]

        not_docket = tmp_path / "wrong.json"
        not_docket.write_text('{"other": 1}', encoding="utf-8")
        got, why = load_docket(not_docket)
        assert got is None
        assert why

    def test_load_topology_reads_valid_and_reports_read_and_schema_errors(
        self, tmp_path
    ):
        valid = tmp_path / "t.toml"
        save_text(
            valid,
            '[[stage]]\nname = "4a"\nkind = "editorial"\n'
            '  [[stage.dispatch]]\n  role = "block-context"\n',
        )
        stages, why = load_topology(valid)
        assert why == []
        assert stages is not None and [s.name for s in stages] == ["4a"]

        missing = tmp_path / "missing.toml"
        stages, why = load_topology(missing)
        assert stages is None
        assert len(why) == 1 and f"{missing}: cannot be read" in why[0]

        bad_utf8 = tmp_path / "bad.toml"
        bad_utf8.write_bytes(b"\xff\xfe")
        stages, why = load_topology(bad_utf8)
        assert stages is None
        assert len(why) == 1 and f"{bad_utf8}: cannot be read" in why[0]

        bad_toml = tmp_path / "broken.toml"
        bad_toml.write_text("[[stage]\n", encoding="utf-8")
        stages, why = load_topology(bad_toml)
        assert stages is None
        assert len(why) == 1 and why[0].startswith("reads  ")

    def test_load_answers_handles_read_errors_and_names_missing_once(self, tmp_path):
        valid = tmp_path / "answers.toml"
        save_text(
            valid,
            '[[answer]]\nrole = "block-context"\nat = "m.py@b1"\n'
            'question = "q"\nanswer = "a"\n',
        )
        answers, why = load_answers(valid)
        assert why == []
        assert len(answers) == 1 and answers[0].answer == "a"

        missing = tmp_path / "missing.toml"
        answers, why = load_answers(missing)
        assert answers == ()
        assert len(why) == 1 and why[0].count("missing.toml") == 1

        bad_utf8 = tmp_path / "bad.toml"
        bad_utf8.write_bytes(b"\xff\xfe")
        answers, why = load_answers(bad_utf8)
        assert answers == ()
        assert len(why) == 1 and "bad.toml" in why[0]

    def test_repo_root_of_prefers_explicit_repo_then_first_valid_read_from(self):
        assert repo_root_of("explicit", ({"root": "ignored"},)) == Path("explicit")
        assert repo_root_of(
            None, (None, "bad", {"root": 7}, {"root": ""}, {"root": "chosen"})
        ) == Path("chosen")
        assert repo_root_of(None, (None, {"root": ""})) is None

    def test_format_json_and_save_text_preserve_endings(self, tmp_path):
        rendered = format_json({"a": Path("x")}, indent=1, default=str)
        assert rendered == '{\n "a": "x"\n}'
        target = tmp_path / "nested" / "out.txt"
        save_text(target, "one\r\ntwo\n")
        assert target.read_bytes() == b"one\r\ntwo\n"
