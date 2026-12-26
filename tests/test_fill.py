"""`flows.fill` -- one ruling placed on a role's copy, the way the helpers did it.

! INPUTS ARE REAL: a binder from `a_binder_over`, a copy from the real
`seed`, and a checkout under `tmp_path` holding the page the cites name.
Every expectation is a hand-written paragraph or a hand-checked message.

! WHERE THE EXPECTATIONS COME FROM: the 2026-09-06 and 2026-09-07 runs, where
every role wrote a helper that found the slot by address, substituted the
false clause inside `raw_text`, and appended a second entry for a second
ruling -- `TODO/a-role-writes-its-own-mark-tool.md`.
"""

import json
from pathlib import Path

import pytest
from conftest import SAMPLE
from helpers import a_binder_over, a_small_real_tree, binder_of

from comment_review.desk.proof.mark import read_mark, untouched
from comment_review.flows.distribute import seed
from comment_review.flows.fill import fill, read_at_value, withdraw


@pytest.mark.parametrize("operation", ["fill", "withdraw"])
@pytest.mark.parametrize("fault", ["missing", "malformed", "language", "reader"])
def test_context_refusal_precedes_address_lookup(
    copy, root, monkeypatch, operation, fault
):
    from comment_review.flows import fill as flow

    sheet = copy["sheets"][0]
    if fault == "missing":
        del sheet["reading"]
    elif fault == "malformed":
        sheet["reading"] = []
    else:
        sheet["reading"][fault] = "0" * 64
    before = json.dumps(copy)

    def forbidden(*args):
        pytest.fail("saved address consulted before context refusal")

    monkeypatch.setattr(flow, "_slots_at", forbidden)
    monkeypatch.setattr(flow, "_sheet_for", forbidden)
    if operation == "fill":
        placed, why = fill(copy, _a_correct(), root)
    else:
        placed, why = withdraw(copy, "m.py@b1", "correct")
    assert placed is None
    assert why and "regather" in " ".join(why)
    assert "block-context" in " ".join(why)
    assert json.dumps(copy) == before


BASE = "# one\n# two\n# three\n"


def test_place_on_page_transports_saved_context(copy, root, monkeypatch):
    from conftest import build

    from comment_review.flows import fill as flow
    from comment_review.flows import reading_context as metadata
    from comment_review.reading.context import ReadingContext
    from comment_review.reading.context_io import context_to_wire

    page = build(PAGE)
    saved = metadata.context_for(root / "m.py")
    assert isinstance(saved, ReadingContext)
    copy["sheets"][0]["reading"] = context_to_wire(saved)

    def read(path, *, rel, reading_context=None):
        assert path == root / "m.py" and rel == "m.py"
        assert reading_context == saved
        return page

    monkeypatch.setattr(flow, "page_of", read)
    imprints, why, unadmitted = flow.admitted(copy)
    assert why == [] and unadmitted == []
    marks, slot, why = flow.place_on_the_page([copy], "m.py@b1", root, imprints)
    assert why == [] and marks is copy["sheets"][0]["marks"]
    assert slot["raw_text"] == "# one\n# two\n# three"


#: Six real code lines so the file carries a real, empty `b3` gap (before
#: `w = 4`) for the "no slot" tests to target -- `m.py:5` still names
#: `y = 2`, which the existing cites rely on.
PAGE = "x = 1\n# one\n# two\n# three\ny = 2\nz = 3\nw = 4\n"


@pytest.fixture
def root(tmp_path) -> Path:
    (tmp_path / "m.py").write_text(PAGE, encoding="utf-8")
    return tmp_path


@pytest.fixture
def copy() -> dict:
    binder = a_binder_over({"m.py@b1": BASE, "m.py@b5": BASE})
    return seed(binder, "block-context")


def _marks(copy: dict) -> list[dict]:
    return copy["sheets"][0]["marks"]


def _a_drop(clause: str) -> dict:
    return {
        "address": "m.py@b1",
        "instruction": "drop",
        "claim": {"drop": clause},
        "reason": "the sentence is not true of the code",
        "sources": [{"cite": "m.py:5"}],
    }


def _a_correct(**overrides) -> dict:
    entry = {
        "address": "m.py@b1",
        "instruction": "correct",
        "claim": {"false": "two", "true": "2"},
        "reason": "the count moved",
        "sources": [{"cite": "m.py:5"}],
    }
    entry.update(overrides)
    return entry


class TestAnUntouchedSlotIsFilledInPlace:
    def test_the_fields_land_on_the_seeded_slot(self, copy, root):
        before = json.dumps(copy)
        placed, why = fill(copy, _a_correct(), root)
        assert why == []
        slot = _marks(copy)[0]
        assert slot is placed
        assert slot["address"] == "m.py@b1"
        assert slot["instruction"] == "correct"
        assert slot["reason"] == "the count moved"
        assert not untouched(slot)
        assert json.dumps(copy) != before

    def test_the_change_is_derived_from_the_slots_raw_text(self, copy, root):
        placed, why = fill(copy, _a_correct(), root)
        assert why == [] and placed is not None
        assert placed["change"] == "# one\n# 2\n# three\n"

    def test_a_change_given_is_taken_as_written(self, copy, root):
        placed, why = fill(copy, _a_correct(change="# one\n# 2\n# three\n"), root)
        assert why == [] and placed is not None
        assert placed["change"] == "# one\n# 2\n# three\n"

    def test_the_verbatim_is_read_from_the_cited_line(self, copy, root):
        placed, why = fill(copy, _a_correct(), root)
        assert why == [] and placed is not None
        assert placed["sources"] == [{"cite": "m.py:5", "verbatim": "y = 2"}]

    def test_a_verbatim_given_is_kept(self, copy, root):
        entry = _a_correct(
            sources=[{"cite": "m.py:5", "verbatim": "y = 2", "ran": "rg y"}]
        )
        placed, why = fill(copy, entry, root)
        assert why == [] and placed is not None
        assert placed["sources"] == [
            {"cite": "m.py:5", "verbatim": "y = 2", "ran": "rg y"}
        ]

    def test_what_lands_is_a_mark_the_parse_accepts(self, copy, root):
        placed, why = fill(copy, _a_correct(), root)
        assert why == []
        mark, problems = read_mark("m.py@b1", placed)
        assert problems == [] and mark is not None


class TestASecondRulingOnARuledSlotIsAppendedBesideIt:
    def test_the_second_entry_follows_the_first_and_carries_its_seed(self, copy, root):
        """The two rule on the paragraph's first and last lines, which compose
        -- a role's marks at one place have to (`decision-log.md Process:
        #179`)."""
        _, why = fill(copy, _a_correct(claim={"false": "one", "true": "1"}), root)
        assert why == []
        second = _a_correct(claim={"false": "three", "true": "3"})
        placed, why = fill(copy, second, root)
        assert why == []
        marks = _marks(copy)
        assert len(marks) == 3
        assert marks[1] is placed
        assert marks[1]["address"] == marks[0]["address"] == "m.py@b1"
        assert marks[1]["anchor"] == marks[0]["anchor"]
        assert marks[1]["raw_text"] == marks[0]["raw_text"] == BASE
        assert marks[1]["change"] == "# one\n# two\n# 3\n"
        assert marks[2]["address"] == "m.py@b5"


class TestASecondRulingComposesWithTheFirstOrIsRefused:
    """`decision-log.md Process: #179`: a role's marks at one place compose,
    so `mark` asks of the ruling being placed what the fold would ask of the
    pair -- and refuses in the fold's own words rather than leaving the role
    to find out at the fold."""

    def test_a_second_ruling_on_another_sentence_is_placed(self, copy, root):
        """The paragraph's first line and its last: two sentences with one
        between them, which `compose` reads as not meeting."""
        _, why = fill(copy, _a_correct(claim={"false": "one", "true": "1"}), root)
        assert why == []
        second = _a_correct(claim={"false": "three", "true": "3"})
        placed, why = fill(copy, second, root)
        assert why == [] and placed is not None

    def test_a_second_ruling_on_the_same_sentence_is_refused(self, copy, root):
        _, why = fill(copy, _a_correct(), root)
        assert why == []
        before = json.dumps(copy)
        second = _a_correct(claim={"false": "two", "true": "TWO"})
        placed, why = fill(copy, second, root)
        assert placed is None
        assert len(why) == 1, why
        assert "m.py@b1" in why[0] and "do not compose" in why[0]
        assert "withdraw one" in why[0]
        assert json.dumps(copy) == before

    def test_two_drops_on_adjacent_lines_are_both_placed(self, copy, root):
        """Two sentences on neighbouring lines, which a line-by-line
        composition reads as one edit; each drop names its own clause, so the
        pair composes (`mark-defects` T36)."""
        for clause in ("one", "two"):
            placed, why = fill(copy, _a_drop(clause), root)
            assert why == [] and placed is not None
        marks = [m for m in _marks(copy) if m["address"] == "m.py@b1"]
        assert [m["claim"] for m in marks] == [{"drop": "one"}, {"drop": "two"}]

    def test_an_add_after_the_paragraph_composes_with_a_correct_in_it(self, root):
        """`mark-defects` T28, the shape a code-concern TODO takes: a role
        corrects one sentence and adds a line after the paragraph. A seeded
        `raw_text` ends without a newline, and the added line must read as
        an insert rather than as a rewrite of the line the correct is beside."""
        base = "# one\n# two\n# three"
        copy = seed(a_binder_over({"m.py@b1": base}), "block-context")
        _, why = fill(copy, _a_correct(claim={"false": "two", "true": "2"}), root)
        assert why == []
        todo = "# TODO: count the three in one place."
        add = {
            "address": "m.py@b1",
            "instruction": "add",
            "claim": {"missing": todo, "anchor": "`y = 2`"},
            "reason": "the author asked for the concern as a TODO",
            "sources": [{"cite": "m.py:5"}],
            "change": todo,
            "raw_text": base + "\n" + todo,
        }
        placed, why = fill(copy, add, root)
        assert why == [] and placed is not None

    def test_a_pair_elsewhere_on_the_copy_does_not_refuse_this_ruling(self, copy, root):
        """Only the places this ruling touches are asked about. A pair the
        copy already held somewhere else is not this ruling's doing, and
        refusing it here would leave the role no call that lands."""
        for claim in ({"false": "two", "true": "2"}, {"false": "two", "true": "TWO"}):
            fill(copy, {**_a_correct(address="m.py@b5"), "claim": claim}, root)
        placed, why = fill(copy, _a_correct(), root)
        assert why == [] and placed is not None


class TestAWithdrawnMarkIsRemoved:
    """`mark-defects` T24. A second ruling at an address lands beside the
    first, so a role had no way to take back a mark it placed -- and SKILL.md
    sends a refused mark back to the role that wrote it. On the 2026-09-14
    self-run one role edited its copy's JSON by hand to repair eight."""

    def test_the_last_mark_withdrawn_takes_the_slot_with_it(self, copy, root):
        fill(copy, _a_correct(), root)
        left, why = withdraw(copy, "m.py@b1", "correct")
        assert why == [] and left == {}
        assert [m for m in _marks(copy) if m["address"] == "m.py@b1"] == []

    def test_of_a_correct_and_a_drop_only_the_one_named_goes(self, copy, root):
        """`decision-log.md Process: #296`. On the 2026-11-08 self-run about
        ten roles re-filed their other rulings by hand because a withdraw took
        every mark at the address."""
        kept, _ = fill(copy, _a_correct(claim={"false": "one", "true": "1"}), root)
        fill(copy, _a_drop("three"), root)
        kept_before = json.dumps(kept)
        left, why = withdraw(copy, "m.py@b1", "drop")
        assert why == [] and left == {}
        here = [m for m in _marks(copy) if m["address"] == "m.py@b1"]
        assert [json.dumps(m) for m in here] == [kept_before]

    def test_two_of_one_instruction_are_told_apart_by_the_quote(self, copy, root):
        fill(copy, _a_correct(claim={"false": "one", "true": "1"}), root)
        fill(copy, _a_correct(claim={"false": "three", "true": "3"}), root)
        left, why = withdraw(copy, "m.py@b1", "correct", quote="three")
        assert why == [] and left == {}
        here = [m for m in _marks(copy) if m["address"] == "m.py@b1"]
        assert [m["claim"] for m in here] == [{"false": "one", "true": "1"}]

    def test_two_of_one_instruction_without_a_quote_are_refused(self, copy, root):
        fill(copy, _a_correct(claim={"false": "one", "true": "1"}), root)
        fill(copy, _a_correct(claim={"false": "three", "true": "3"}), root)
        before = json.dumps(copy)
        left, why = withdraw(copy, "m.py@b1", "correct")
        assert left is None and len(why) == 1
        assert "--quote" in why[0] and "'one'" in why[0] and "'three'" in why[0]
        assert json.dumps(copy) == before

    def test_a_quote_no_mark_holds_is_refused(self, copy, root):
        fill(copy, _a_correct(), root)
        before = json.dumps(copy)
        left, why = withdraw(copy, "m.py@b1", "correct", quote="four")
        assert left is None and "'four'" in why[0]
        assert json.dumps(copy) == before

    def test_an_instruction_not_placed_there_is_refused(self, copy, root):
        fill(copy, _a_correct(), root)
        before = json.dumps(copy)
        left, why = withdraw(copy, "m.py@b1", "drop")
        assert left is None and "no drop is placed" in why[0]
        assert json.dumps(copy) == before

    def test_a_ruling_placed_again_is_the_only_one(self, copy, root):
        fill(copy, _a_correct(), root)
        withdraw(copy, "m.py@b1", "correct")
        placed, why = fill(copy, _a_correct(claim={"false": "one", "true": "1"}), root)
        assert why == []
        assert [m for m in _marks(copy) if m["address"] == "m.py@b1"] == [placed]

    def test_a_slot_the_role_created_is_removed(self, copy, root):
        entry = {
            "address": "m.py@b3",
            "instruction": "add",
            "claim": {"missing": "why y is 2", "anchor": "`y`"},
            "reason": "the constant is explained nowhere",
            "sources": [{"cite": "m.py:5"}],
            "change": "# y is 2 because the fixture says so\n",
        }
        placed, why = fill(copy, entry, root)
        assert why == [] and placed is not None
        left, why = withdraw(copy, "m.py@b3", "add")
        assert why == [] and left == {}
        assert all(m["address"] != "m.py@b3" for m in _marks(copy))

    def test_an_add_over_prose_is_removed_without_reading_the_page(self, root):
        copy = seed(binder_of(root), "block-context")
        slot = dict(_marks(copy)[0])
        added = "# y is 2 because the fixture says so\n"
        entry = {
            "address": slot["address"],
            "instruction": "add",
            "claim": {"missing": "why y is 2", "anchor": "`y`"},
            "reason": "the constant is explained nowhere",
            "sources": [{"cite": "m.py:5"}],
            "change": added,
            "raw_text": "# one, two and three.\n" + added,
        }
        placed, why = fill(copy, entry, root)
        assert why == [] and placed is not None
        (root / "m.py").unlink()
        left, why = withdraw(copy, slot["address"], "add")
        assert why == [] and left == {}
        assert all(m["address"] != slot["address"] for m in _marks(copy))

    def test_a_move_is_removed_without_reading_the_page(self, root):
        copy = seed(binder_of(root), "block-context")
        slot = dict(_marks(copy)[0])
        entry = {
            "address": slot["address"],
            "instruction": "move",
            "claim": {"from": slot["address"], "to": "m.py@b3"},
            "reason": "the sentence belongs beside the code it describes",
            "sources": [{"cite": "m.py:5"}],
            "change": "# two\n",
            "raw_text": "# four\n# two\n# five\n",
        }
        placed, why = fill(copy, entry, root)
        assert why == [] and placed is not None
        (root / "m.py").unlink()
        left, why = withdraw(copy, slot["address"], "move")
        assert why == [] and left == {}
        assert all(m["address"] != slot["address"] for m in _marks(copy))

    def test_nothing_placed_is_refused_and_the_copy_is_untouched(self, copy):
        before = json.dumps(copy)
        left, why = withdraw(copy, "m.py@b1", "correct")
        assert left is None and "nothing is placed" in why[0], why
        assert json.dumps(copy) == before


class TestAnAddressWithNoSlotIsAppendedToItsSheet:
    def test_an_add_on_an_empty_place(self, copy, root):
        entry = {
            "address": "m.py@b3",
            "instruction": "add",
            "anchor": "y = 2",
            "claim": {"missing": "why y is 2", "anchor": "`y`"},
            "reason": "the constant is explained nowhere",
            "sources": [{"cite": "m.py:5"}],
            "change": "# y is 2 because the fixture says so\n",
        }
        placed, why = fill(copy, entry, root)
        assert why == [] and placed is not None
        marks = _marks(copy)
        assert marks[-1] is placed
        assert placed["address"] == "m.py@b3"
        assert placed["anchor"] == "w = 4"
        assert placed["raw_text"] == entry["change"]
        assert placed["sources"] == [{"cite": "m.py:5", "verbatim": "y = 2"}]

    def test_the_anchor_comes_from_the_page_not_the_entry(self, copy, root):
        """The base is the system's, never the party being checked. It is
        the rule the fold holds a place's base to (`decision-log.md Process:
        #187`), one layer up: an entry's own `anchor` is what a role invented,
        not what the page carries at that place."""
        entry = {
            "address": "m.py@b3",
            "instruction": "add",
            "anchor": "a line the role invented",
            "claim": {"missing": "why y is 2", "anchor": "`y`"},
            "reason": "the constant is explained nowhere",
            "sources": [{"cite": "m.py:5"}],
            "change": "# y is 2 because the fixture says so\n",
        }
        placed, why = fill(copy, entry, root)
        assert why == [] and placed is not None
        assert placed["anchor"] != "a line the role invented"
        assert placed["anchor"] == "w = 4"
        assert placed["raw_text"] == entry["change"]

    def test_a_page_this_copy_has_no_sheet_for_is_refused(self, copy, root):
        before = json.dumps(copy)
        placed, why = fill(copy, _a_correct(address="other.py@b1"), root)
        assert placed is None
        assert len(why) == 1 and "other.py@b1" in why[0] and "no sheet" in why[0]
        assert json.dumps(copy) == before


class TestAMoveCarriesItsSnippetAndTheDestinationsText:
    """`decision-log.md Process: #172` and `#175`. A move's `change` is the
    snippet, subtracted exactly once from the origin's paragraph, and its
    `raw_text` is the destination paragraph as it will read with the snippet
    in. Both are checked against the pages before the mark is placed."""

    def _a_move(self, origin: str, **overrides) -> dict:
        entry = {
            "address": origin,
            "instruction": "move",
            "claim": {"from": origin, "to": "m.py@b3"},
            "reason": "the sentence belongs beside the code it describes",
            "sources": [{"cite": "m.py:5"}],
            "change": "# two\n",
            "raw_text": "# four\n# two\n# five\n",
        }
        entry.update(overrides)
        return entry

    def _origin(self, root) -> tuple[dict, str]:
        copy = seed(binder_of(root), "block-context")
        return copy, _marks(copy)[0]["address"]

    def test_both_texts_land_on_the_mark(self, root):
        copy, origin = self._origin(root)
        placed, why = fill(copy, self._a_move(origin), root)
        assert why == [] and placed is not None
        assert placed["change"] == "# two\n"
        assert placed["raw_text"] == "# four\n# two\n# five\n"

    def test_a_snippet_the_origin_does_not_hold_once_is_refused(self, root):
        copy, origin = self._origin(root)
        before = json.dumps(copy)
        placed, why = fill(copy, self._a_move(origin, change="# nine\n"), root)
        assert placed is None
        assert any("the snippet is not in the origin" in one for one in why), why
        assert json.dumps(copy) == before

    def test_a_destination_text_that_drops_the_snippet_is_refused(self, root):
        copy, origin = self._origin(root)
        entry = self._a_move(origin, raw_text="# four\n# five\n")
        placed, why = fill(copy, entry, root)
        assert placed is None
        assert len(why) == 1 and "does not keep" in why[0]

    def test_a_move_with_no_raw_text_is_refused(self, root):
        copy, origin = self._origin(root)
        entry = self._a_move(origin)
        del entry["raw_text"]
        placed, why = fill(copy, entry, root)
        assert placed is None
        assert len(why) == 1 and "`raw_text`" in why[0]

    def test_a_move_onto_its_own_place_in_another_case_is_refused(self, root):
        """The file system here may ignore case, so the destination names the
        origin's own paragraph; placed, the move deleted it and wrote nothing
        back."""
        copy, origin = self._origin(root)
        before = json.dumps(copy)
        entry = self._a_move(origin, claim={"from": origin, "to": origin.upper()})
        placed, why = fill(copy, entry, root)
        assert placed is None
        assert len(why) == 1 and "is this mark's own `address`" in why[0], why
        assert json.dumps(copy) == before

    def test_a_destination_in_a_file_the_copy_holds_no_sheet_for_is_read(self, root):
        """`decision-log.md Process: #187`: the destination's paragraph is read
        off the page whether or not the copy holds a sheet for it, so a move
        into a file the run did not gather is held to the words already
        there. The refusal names the destination, where the fold reads it."""
        copy, origin = self._origin(root)
        (root / "n.py").write_text(
            "v0 = 0\n# seven\n# eight\nv1 = 1\n", encoding="utf-8", newline="\n"
        )
        entry = self._a_move(
            origin,
            claim={"from": origin, "to": "n.py@b1"},
            raw_text="# seven\n# two\n",
        )
        placed, why = fill(copy, entry, root)
        assert placed is None
        assert why == ["n.py@b1: the destination text does not keep 'eight'"]


class TestAnAddAtAPlaceHoldingProseKeepsItsWords:
    """`decision-log.md Process: #132` and `#176`, `mark-defects` T20. An `add`
    where the page already holds prose adds to that paragraph, so the paragraph
    as it will read keeps every word of the prose, in order; punctuation and
    whitespace are free to move. That paragraph is the mark's `raw_text` and
    the role writes it. The copy is seeded from a binder over the real page
    `root` holds, whose `b1` holds `# one`, `# two` and `# three`."""

    def _add_at(self, address: str, change: str, **overrides) -> dict:
        entry = {
            "address": address,
            "instruction": "add",
            "claim": {"missing": "why y is 2", "anchor": "`y`"},
            "reason": "the constant is explained nowhere",
            "sources": [{"cite": "m.py:5"}],
            "change": change,
        }
        entry.update(overrides)
        return entry

    def test_an_add_whose_raw_text_drops_a_word_is_refused(self, root):
        copy = seed(binder_of(root), "block-context")
        slot = _marks(copy)[0]
        assert slot["raw_text"] == "# one\n# two\n# three"
        before = json.dumps(copy)
        added = "# y is 2 because the fixture says so\n"
        reads = "# one\n# three\n" + added
        entry = self._add_at(slot["address"], added, raw_text=reads)
        placed, why = fill(copy, entry, root)
        assert placed is None
        assert len(why) == 1, why
        assert slot["address"] in why[0] and "'two'" in why[0]
        assert json.dumps(copy) == before

    def test_an_add_whose_raw_text_reorders_the_words_is_refused(self, root):
        copy = seed(binder_of(root), "block-context")
        slot = _marks(copy)[0]
        before = json.dumps(copy)
        added = "# y is 2 because the fixture says so\n"
        reads = "# three, two, one\n" + added
        entry = self._add_at(slot["address"], added, raw_text=reads)
        placed, why = fill(copy, entry, root)
        assert placed is None
        assert len(why) == 1 and slot["address"] in why[0], why
        assert json.dumps(copy) == before

    def test_an_add_whose_raw_text_keeps_every_word_in_order_is_placed(self, root):
        copy = seed(binder_of(root), "block-context")
        slot = _marks(copy)[0]
        added = "# y is 2 because the fixture says so\n"
        reads = "# one, two and three.\n" + added
        entry = self._add_at(slot["address"], added, raw_text=reads)
        placed, why = fill(copy, entry, root)
        assert why == [] and placed is not None
        assert placed is slot
        assert placed["raw_text"] == reads
        assert placed["change"] == added

    def test_an_add_over_prose_with_no_raw_text_is_refused(self, root):
        """The paragraph as it will read is the role's, and at a place holding
        prose nothing can derive it -- so its absence is named rather than
        guessed at."""
        copy = seed(binder_of(root), "block-context")
        slot = _marks(copy)[0]
        before = json.dumps(copy)
        added = "# y is 2 because the fixture says so\n"
        placed, why = fill(copy, self._add_at(slot["address"], added), root)
        assert placed is None
        assert len(why) == 1 and "`raw_text`" in why[0], why
        assert json.dumps(copy) == before

    def test_an_add_at_an_empty_place_takes_its_change_as_its_raw_text(self, root):
        """`decision-log.md Process: #176`: at an empty place the snippet and
        the paragraph as it will read are the same text, so nothing is owed."""
        binder = binder_of(root)
        assert "m.py@b3" not in {p.address for p in binder.paragraphs}
        copy = seed(binder, "block-context")
        change = "# y is 2 because the fixture says so\n"
        placed, why = fill(copy, self._add_at("m.py@b3", change), root)
        assert why == [] and placed is not None
        assert placed["raw_text"] == change
        assert _marks(copy)[-1] is placed


class TestFSeriesAndStageScopeRefusals:
    """In-place `f` edits and non-`ownership-context` `f` moves are refused,
    and unseeded placements outside a stage's `series`/`cap` fail fast."""

    @pytest.fixture
    def front(self, tmp_path) -> Path:
        (tmp_path / "m.py").write_text(SAMPLE, encoding="utf-8", newline="")
        return tmp_path

    @pytest.mark.parametrize("role", ["block-context", "ownership-context"])
    def test_in_place_add_at_f0_is_refused(self, front, role):
        copy = seed(binder_of(front), role)
        before = json.dumps(copy)
        added = "# runs as a script\n"
        entry = {
            "address": "m.py@f0",
            "instruction": "add",
            "claim": {"missing": "what runs the module", "anchor": "`python`"},
            "reason": "the interpreter line is front matter",
            "sources": [{"cite": "m.py:1"}],
            "change": added,
            "raw_text": f"#!/usr/bin/env python\n{added}",
        }
        placed, why = fill(copy, entry, front)
        assert placed is None
        assert any("f place" in one for one in why), why
        assert json.dumps(copy) == before

    def test_non_ownership_move_touching_f0_is_refused(self, front):
        copy = seed(binder_of(front), "block-context")
        before = json.dumps(copy)
        placed, why = fill(
            copy,
            {
                "address": "m.py@f0",
                "instruction": "move",
                "claim": {"from": "m.py@f0", "to": "m.py@b3"},
                "reason": "rehome",
                "sources": [{"cite": "m.py:1"}],
                "change": "#!/usr/bin/env python\n",
                "raw_text": "#!/usr/bin/env python\n",
            },
            front,
        )
        assert placed is None
        assert any("ownership-context" in one for one in why), why
        assert json.dumps(copy) == before

    def test_ownership_context_move_from_f0_is_placed(self, front):
        copy = seed(binder_of(front), "ownership-context")
        placed, why = fill(
            copy,
            {
                "address": "m.py@f0",
                "instruction": "move",
                "claim": {"from": "m.py@f0", "to": "m.py@b3"},
                "reason": "rehome",
                "sources": [{"cite": "m.py:1"}],
                "change": "#!/usr/bin/env python\n",
                "raw_text": "#!/usr/bin/env python\n",
            },
            front,
        )
        assert why == [] and placed is not None
        assert placed["address"] == "m.py@f0"

    def test_build_entry_and_fill_refuse_unowed_change_and_raw_text(self, copy, root):
        from comment_review.flows.fill import build_entry

        _, why = build_entry("m.py@b1", "clean", {}, reason="ok", change="# nope")
        assert why and "--change" in why[0], why
        _, why = build_entry(
            "m.py@b1",
            "query",
            {"shape": "unable-to-determine", "attempted": "a", "settles": "s"},
            reason="ok",
            change="# nope",
        )
        assert why and "--change" in why[0], why
        _, why = build_entry("m.py@b1", "clean", {"false": ""}, reason="ok")
        assert why and "--false" in why[0], why
        _, why = build_entry(
            "m.py@b1", "correct", {"false": "two", "true": "2"}, raw_text="# nope"
        )
        assert why and "--raw-text" in why[0], why
        before = json.dumps(copy)
        placed, why = fill(
            copy,
            {
                "address": "m.py@b1",
                "instruction": "correct",
                "claim": {"false": "two", "true": "2"},
                "reason": "r",
                "sources": [{"cite": "m.py:1"}],
                "raw_text": "# nope",
            },
            root,
        )
        assert placed is None and any("raw_text" in one for one in why), why
        assert json.dumps(copy) == before

    def test_unseeded_mark_outside_series_or_cap_fails_fast(self, front):
        from comment_review.desk.stages import Kind, Stage

        stage = Stage(
            name="6",
            kind=Kind.EDITORIAL,
            cap=2,
            series=("b", "c"),
            admits=("patch", "drop", "clean", "query"),
        )
        copy = seed(binder_of(front), "compact", stage)
        placed, why = fill(copy, {"address": "m.py@f0", "instruction": "clean"}, front)
        assert placed is None
        assert any("series b, c" in one for one in why), why
        placed, why = fill(copy, {"address": "m.py@b3", "instruction": "clean"}, front)
        assert placed is None
        assert any("over 2 lines" in one for one in why), why


class TestARefusalWritesNothing:
    def test_a_clause_not_in_the_paragraph(self, copy, root):
        before = json.dumps(copy)
        placed, why = fill(copy, _a_correct(claim={"false": "four", "true": "4"}), root)
        assert placed is None
        assert len(why) == 1 and "`claim.false`" in why[0]
        assert json.dumps(copy) == before

    def test_a_row_that_derives_nothing_and_is_given_no_change(self, copy, root):
        entry = {
            "address": "m.py@b3",
            "instruction": "add",
            "claim": {"missing": "why y is 2", "anchor": "`y`"},
            "reason": "the constant is explained nowhere",
            "sources": [{"cite": "m.py:5"}],
        }
        placed, why = fill(copy, entry, root)
        assert placed is None
        assert len(why) == 1 and "`change`" in why[0]

    def test_a_cite_to_a_file_that_cannot_be_read(self, copy, root):
        placed, why = fill(copy, _a_correct(sources=[{"cite": "gone.py:1"}]), root)
        assert placed is None
        assert len(why) == 1 and "gone.py:1" in why[0]

    def test_a_cite_past_the_end_of_the_file(self, copy, root):
        placed, why = fill(copy, _a_correct(sources=[{"cite": "m.py:9"}]), root)
        assert placed is None
        assert len(why) == 1 and "m.py:9" in why[0] and "past the end" in why[0]

    def test_a_bare_cite_with_no_checkout_to_read(self, copy):
        placed, why = fill(copy, _a_correct(), None)
        assert placed is None
        assert len(why) == 1 and "checkout" in why[0]

    def test_a_mark_the_parse_refuses_is_refused_with_its_reasons(self, copy, root):
        before = json.dumps(copy)
        placed, why = fill(copy, _a_correct(reason=""), root)
        assert placed is None
        assert any("reason" in m for m in why)
        assert json.dumps(copy) == before

    def test_an_instruction_outside_the_seven(self, copy, root):
        placed, why = fill(copy, _a_correct(instruction="fix"), root)
        assert placed is None
        assert len(why) == 1 and "`instruction`" in why[0]


class TestACueThePageDoesNotHaveIsRefused:
    def test_a_cue_the_page_does_not_have_is_refused(self, tmp_path):
        """The page carries every place, absent and present, so a cue it does
        not have names nothing. `decision-log.md Process: #111`."""
        tree = a_small_real_tree(tmp_path)
        copy = seed(binder_of(tree), "block-context")
        entry = {"address": "mark.py@b9999", "instruction": "clean"}
        placed, why = fill(copy, entry, tree)
        assert placed is None
        assert any("names no place on that page" in reason for reason in why)

    def test_a_no_slot_address_with_no_checkout_is_refused_not_raised(self, tmp_path):
        """The cue can only be checked against a real page, so an address
        with no slot and no checkout to build one from is refused rather
        than crashing on `root / rel`."""
        tree = a_small_real_tree(tmp_path)
        copy = seed(binder_of(tree), "block-context")
        entry = {"address": "mark.py@b9999", "instruction": "clean"}
        placed, why = fill(copy, entry, None)
        assert placed is None
        assert any("no checkout" in reason for reason in why)


class TestReadAtValue:
    def test_literal_and_lone_at_are_returned_verbatim(self):
        assert read_at_value("plain") == ("plain", "")
        assert read_at_value("@") == ("@", "")

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("\ufeffhello\r\n", "hello"),
            ("\ufeffhello\n", "hello"),
            ("\ufeff\n", ""),
            ("\ufeff", ""),
            ("line1\r\nline2\n\n", "line1\nline2\n"),
            ("--leading-dash\r\n", "--leading-dash"),
        ],
    )
    def test_at_path_strips_bom_normalizes_endings_and_strips_one_trailing_lf(
        self, tmp_path, raw, expected
    ):
        target = tmp_path / "value.txt"
        target.write_bytes(raw.encode("utf-8"))
        assert read_at_value(f"@{target}") == (expected, "")

    def test_unreadable_at_path_returns_none_and_reason(self, tmp_path):
        missing = tmp_path / "missing.txt"
        value, why = read_at_value(f"@{missing}")
        assert value is None
        assert "cannot read" in why and str(missing) in why


class TestExactAddressPathHalfMatching:
    def test_at_sign_in_filename_fills_slot_and_empty_place(self, tmp_path):
        from comment_review.binder.binder import bind
        from comment_review.flows.page_for import page_of
        from comment_review.reading.diagnostics import ReadFailure

        (tmp_path / "a@b.py").write_text(PAGE, encoding="utf-8", newline="")
        page = page_of(tmp_path / "a@b.py", rel="a@b.py")
        assert not isinstance(page, ReadFailure)
        binder = bind([page], read_from={"root": str(tmp_path)})
        copy = seed(binder, "block-context")
        placed_slot, why = fill(
            copy,
            {
                "address": "a@b.py@b1",
                "instruction": "correct",
                "claim": {"false": "two", "true": "2"},
                "reason": "the count moved",
                "sources": [{"cite": "a@b.py:5"}],
            },
            tmp_path,
        )
        assert why == [] and placed_slot is not None
        assert placed_slot["address"] == "a@b.py@b1"

        placed_empty, why = fill(
            copy,
            {
                "address": "a@b.py@b3",
                "instruction": "add",
                "claim": {"missing": "why w is 4", "anchor": "`w`"},
                "reason": "undocumented",
                "sources": [{"cite": "a@b.py:5"}],
                "change": "# w is 4\n",
            },
            tmp_path,
        )
        assert why == [] and placed_empty is not None
        assert placed_empty["address"] == "a@b.py@b3"
        assert placed_empty["anchor"] == "w = 4"

    @pytest.mark.parametrize("wrong", ["M.py@b1", "M.py@b3"])
    def test_wrong_case_path_half_is_refused(self, copy, root, wrong):
        before = json.dumps(copy)
        placed, why = fill(copy, {"address": wrong, "instruction": "clean"}, root)
        assert placed is None
        assert why
        assert json.dumps(copy) == before

    def test_wrong_case_move_destination_is_refused(self, copy, root):
        before = json.dumps(copy)
        placed, why = fill(
            copy,
            {
                "address": "m.py@b1",
                "instruction": "move",
                "claim": {"from": "m.py@b1", "to": "M.py@b3"},
                "reason": "belongs elsewhere",
                "sources": [{"cite": "m.py:5"}],
                "change": "# two\n",
                "raw_text": "# two\n",
            },
            root,
        )
        assert placed is None
        assert any("'m.py@b3'" in msg for msg in why), why
        assert json.dumps(copy) == before
