"""`scripts/smoke_fixture.py`: `fib.py`'s fixture yields every series, with
more than one member in each -- a series of one never exercises its ordinals --
the landing table agrees with all four fixture files, and the plant writers
emit only `.txt` and fixture source files for the CLI smoke script.

The series are read off the real page builder, `flows/page_for.page_of` --
see `docs/superpowers/specs/2026-09-08-the-middle-chain-smoke-design.md`,
"The fixture" and "What it yields".
"""

import ast
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from conftest import ROOT

sys.path.insert(0, str(ROOT / "scripts"))
import smoke_fixture  # noqa: E402
from smoke_fixture import write_second_plant as smoke_second_plant  # noqa: E402

from comment_review.desk.answers.table import ANSWERS as ANSWER_ROWS  # noqa: E402
from comment_review.desk.dispositions.table import (  # noqa: E402
    DISPOSITIONS as DISPOSITION_ROWS,
)
from comment_review.desk.marks.rules import (  # noqa: E402
    derived_change,
    first_word_dropped,
)
from comment_review.desk.marks.table import INSTRUCTIONS  # noqa: E402
from comment_review.desk.proof.answer import Question  # noqa: E402
from comment_review.desk.proof.disposition import ORIGINAL  # noqa: E402
from comment_review.desk.proof.edit_copy import EditCopy  # noqa: E402
from comment_review.desk.proof.mark import Instruction, Mark, Shape  # noqa: E402
from comment_review.flows.page_for import page_of  # noqa: E402
from comment_review.reading.diagnostics import ReadFailure  # noqa: E402


def _marks_on(copy: dict) -> list[Mark]:
    """Every entry on `copy` that parses as a mark, in sheet then mark order."""
    parsed, problems = EditCopy.deserialize("smoke copy", copy)
    assert parsed is not None, problems
    return [mark for sheet in parsed.sheets for mark in sheet.marks]


def cue_of(paragraph) -> str:
    """The cue half of a paragraph's address -- `a0` -- from `fib.py@a0`."""
    return (paragraph.address or "").split("@")[-1]


class TestTheFixtureYieldsEverySeries(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        path = smoke_fixture.write_fixture(self.root)
        page = page_of(path, rel="fib.py")
        assert not isinstance(page, ReadFailure), page
        self.page = page

    def tearDown(self):
        self.tmp.cleanup()

    def test_write_fixture_returns_the_path_it_wrote(self):
        path = smoke_fixture.write_fixture(self.root)
        self.assertEqual(path, self.root / "fib.py")
        self.assertTrue(path.exists())

    def test_every_series_is_present_with_no_d(self):
        # d is not a series in cues.places -- leading takes a symbol and
        # never a place, so it appears in page.leading, not here.
        series = {cue[0] for cue in self.page.cues.places}
        self.assertEqual(series, {"a", "b", "c", "f"})

    def test_the_series_counts(self):
        counts: dict[str, int] = {}
        for cue in self.page.cues.places:
            counts[cue[0]] = counts.get(cue[0], 0) + 1
        self.assertEqual(counts, {"a": 4, "b": 18, "c": 17, "f": 2})

    def test_a2_is_wrapper_with_no_docstring(self):
        self.assertEqual(self.page.cues.places["a2"], "    def wrapper(n):")
        by_cue = {cue_of(p): p for p in self.page.paragraphs if p.text}
        self.assertNotIn("a2", by_cue)

    def test_the_prose_holding_paragraphs(self):
        by_cue = {cue_of(p): p for p in self.page.paragraphs if p.text}
        self.assertEqual(
            set(by_cue),
            {"a0", "a1", "a3", "b1", "b9", "b14", "c1", "c6", "c12"},
        )
        for addr in ("a0", "a1", "a3"):
            self.assertEqual(by_cue[addr].kind, "docstring")
        for addr in ("b1", "b9", "b14"):
            self.assertEqual(by_cue[addr].kind, "comment")
        for addr in ("c1", "c6", "c12"):
            self.assertEqual(by_cue[addr].kind, "trailing-comment")

    def test_f0_and_f1_hold_no_prose(self):
        by_cue = {cue_of(p): p for p in self.page.paragraphs if p.text}
        self.assertNotIn("f0", by_cue)
        self.assertNotIn("f1", by_cue)

    def test_leading_holds_seven_runs_d0_to_d6(self):
        self.assertEqual(len(self.page.leading), 7)
        self.assertEqual(set(self.page.leading.values()), {f"d{i}" for i in range(7)})


#: The instruction a `Landing.claim` is the claim of, keyed by its keys in
#: `mark`'s flag order.
DERIVED_BY: dict[tuple[str, ...], Instruction] = {
    ("false", "true"): Instruction.CORRECT,
    ("from", "to"): Instruction.PATCH,
}

#: The landings whose text is wider than their claim, and the word each drops
#: beyond it -- written out by hand from the plant, never from the fold. One
#: entry: `store.py@c5`, where the `mark` call carries its own `--change`.
WIDER = {"store.py@c5": "wants"}


class TestTheLandingTableAgreesWithTheFixture(unittest.TestCase):
    """`LANDINGS` against the pages built from `FIXTURE` and `RATE_FIXTURE`:
    a landing carrying a `claim` has as its `Landing.marked`, or else its
    `Landing.text`, what `desk.marks.rules.derived_change` makes of its fixture's
    paragraph at that address, and a landing at an empty place names the
    line its place is set against -- so the table cannot drift from what the
    fixtures hold.
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.texts = {
            "fib.py": smoke_fixture.FIXTURE,
            "rate.py": smoke_fixture.RATE_FIXTURE,
            "store.py": smoke_fixture.STORE_FIXTURE,
            "tally.py": smoke_fixture.TALLY_FIXTURE,
        }
        self.pages = {}
        for path in (
            smoke_fixture.write_fixture(root),
            smoke_fixture.write_rate_fixture(root),
            smoke_fixture.write_store_fixture(root),
            smoke_fixture.write_tally_fixture(root),
        ):
            page = page_of(path, rel=path.name)
            assert not isinstance(page, ReadFailure), page
            self.pages[path.name] = page

    def tearDown(self):
        self.tmp.cleanup()

    def test_rate_holds_comments_at_b1_and_b5_and_a_trailing_comment_at_c3(self):
        by_cue = {cue_of(p): p for p in self.pages["rate.py"].paragraphs if p.text}
        self.assertEqual(
            {cue: p.kind for cue, p in by_cue.items()},
            {"b1": "comment", "c3": "trailing-comment", "b5": "comment"},
        )

    def test_the_dropped_b5_owns_a_leading(self):
        """The drop at `rate.py@b5` reaches the compositor's leading rule only
        while the blank line below it is a leading `b5` owns."""
        self.assertIn("b5", self.pages["rate.py"].leading)

    def test_each_claimed_landing_is_the_fixture_with_its_claim_applied(self):
        claimed = []
        for address, landing in smoke_fixture.LANDINGS.items():
            if landing.claim is None:
                continue
            claimed.append(address)
            path, cue = address.split("@")
            by_cue = {cue_of(p): p for p in self.pages[path].paragraphs if p.text}
            changed, why = derived_change(
                DERIVED_BY[tuple(landing.claim)],
                landing.claim,
                by_cue[cue].raw_text,
                address=address,
            )
            self.assertEqual(why, [], address)
            if address in WIDER:
                continue
            self.assertEqual(changed, landing.marked or landing.text, address)
        self.assertEqual(
            set(claimed),
            {
                "fib.py@a1",
                "fib.py@c6",
                "fib.py@c1",
                "rate.py@c3",
                "store.py@b7",
                "store.py@c5",
            },
        )

    def test_the_wider_landing_drops_the_word_its_claim_never_names(self):
        """`WIDER`'s one entry: the role wrote its own change rather than
        leaving the claim to derive one, so the change is not what the claim
        implies, and what it drops beyond the claim is the word named there --
        the advisory the fold reports and rolls nothing back for
        (`decision-log.md Process: #177`)."""
        for address, word in WIDER.items():
            landing = smoke_fixture.LANDINGS[address]
            assert landing.claim is not None
            path, cue = address.split("@")
            by_cue = {cue_of(p): p for p in self.pages[path].paragraphs if p.text}
            base = by_cue[cue].raw_text
            changed, why = derived_change(
                DERIVED_BY[tuple(landing.claim)], landing.claim, base, address=address
            )
            self.assertEqual(why, [], address)
            self.assertNotEqual(changed, landing.text, address)
            rest = base.replace(landing.claim["false"], "", 1)
            dropped = first_word_dropped(rest, landing.text or "")
            self.assertEqual(dropped, word, address)

    def test_the_compacting_plants_places_are_where_the_fixture_puts_them(self):
        """`decision-log.md Process: #193`. The compacting stage is dealt the
        places over its cap and no other, so the plant's own table has to
        agree with the fixture about which places those are -- and about the
        paragraph its one `patch` quotes, which it spells out to pass by
        `@path`."""
        # The stage's binder holds the whole scope (`Process: #402`). Every
        # place the deal reaches is one the first stage leaves as the fixture
        # has it, so the fixture's pages answer for the revise's.
        dealt = {
            f"{path}@{cue_of(p)}"
            for path, page in self.pages.items()
            for p in page.paragraphs
            if p.text
            and cue_of(p)[0] in ("b", "c")
            and p.lines > smoke_fixture.COMPACTING_CAP
        }
        self.assertEqual(dealt, set(smoke_fixture.DEALT))
        by_cue = {cue_of(p): p for p in self.pages["store.py"].paragraphs if p.text}
        self.assertEqual(
            {f"store.py@{cue}" for cue in by_cue} & set(smoke_fixture.UNTOUCHED),
            set(smoke_fixture.UNTOUCHED),
        )
        self.assertEqual(
            {smoke_fixture.PATCHED, smoke_fixture.KEPT, smoke_fixture.RATE_KEPT},
            set(smoke_fixture.DEALT),
        )
        patched = by_cue[smoke_fixture.PATCHED.split("@")[1]]
        self.assertEqual(patched.raw_text, smoke_fixture.OVER_THE_CAP)
        self.assertLessEqual(
            len(smoke_fixture.CONDENSED.splitlines()), smoke_fixture.COMPACTING_CAP
        )

    def test_each_landing_at_an_empty_place_names_the_line_it_is_set_against(self):
        """A landing names a `line` exactly where its fixture left its place
        empty, and it is the line the place's anchor sits on in the page built
        from that fixture -- or, for a place with no anchor line (the closing
        gap), the file's last."""
        for address, landing in smoke_fixture.LANDINGS.items():
            path, cue = address.split("@")
            page = self.pages[path]
            filled = {cue_of(p) for p in page.paragraphs if p.text}
            empty = cue not in filled
            self.assertEqual(landing.line is not None, empty, address)
            if landing.line is None:
                continue
            last = len(self.texts[path].splitlines())
            anchor = page.cues.anchor_line(cue)
            self.assertEqual(landing.line, last if anchor is None else anchor, address)


class TestEveryRowOfTheThreeTablesIsPlanted(unittest.TestCase):
    """The marks table, the answers table and the dispositions table against
    the plant's own tables: every row one of them carries has a scenario in
    `LANDINGS`, `ANSWERS` or `DISPOSITIONS`.

    ! IT READS THE PLANT'S TABLES AND NOT THE SCRIPT. A row named nowhere in
    them is a row the smoke cannot be driving, whatever `smoke_middle.ps1`
    types; what holds those tables to what the script places is the smoke
    itself, and `TestTheCopiesFileWhatTheLandingTableSays` below, over the
    copies one run leaves behind.
    """

    def test_every_instruction_is_filed_at_some_place(self):
        planted = {
            instruction
            for landing in smoke_fixture.LANDINGS.values()
            for instruction in landing.filed
        }
        self.assertEqual(planted, {str(one) for one in INSTRUCTIONS})

    def test_every_answer_is_given_under_the_question_it_answers(self):
        """The first turn's answers, and the second turn's placements: a
        placement is answered by move in either turn, so `question_at` reads
        its question off the key, while a place's question in the second turn
        is whatever the first left it carried as, which `ESCALATED` does not
        record."""
        planted = {
            (smoke_fixture.question_at(key), str(fields["instruction"]))
            for table in (smoke_fixture.ANSWERS, smoke_fixture.ANSWERS2)
            for given in table.values()
            for key, fields in given.items()
            if table is smoke_fixture.ANSWERS or smoke_fixture.MOVE_KEY in key
        }
        # The `clean`s `answers_for` fills in are not in `ANSWERS` itself.
        planted.add(("composition", "clean"))
        self.assertEqual(planted, {(str(q), name) for q, name in ANSWER_ROWS})

    def test_each_placement_is_keyed_by_a_move_the_plant_files(self):
        """A placement answer's key names a move some role files: its origin
        is a place whose `filed` holds a `move`, and so is its destination."""
        keys = {
            key
            for table in (smoke_fixture.ANSWERS, smoke_fixture.ANSWERS2)
            for given in table.values()
            for key in given
            if smoke_fixture.question_at(key) == str(Question.PLACEMENT)
        }
        self.assertTrue(keys)
        for key in keys:
            origin, destination = key.split(smoke_fixture.MOVE_KEY)
            for end in (origin, destination):
                self.assertIn("move", smoke_fixture.LANDINGS[end].filed, key)

    def test_every_query_shape_is_answered(self):
        """A `query` is one answer row and two effects, which the shape
        decides: human-review-necessary holds the place for the person and
        the other two abstain. Each is planted, so both effects are reached.
        """
        planted = {
            str(fields["claim"]["shape"])
            for given in smoke_fixture.ANSWERS.values()
            for fields in given.values()
            if fields["instruction"] == "query"
        }
        self.assertEqual(planted, {str(one) for one in Shape})

    def test_every_human_question_is_answered_and_replaced(self):
        """Each question `HUMAN` answers is one the plant asks -- a
        human-review query in `ANSWERS` or at a place the mark stage queries
        -- and each is replaced once answered, in `REPLACED_MARKS` or
        `REPLACED_ANSWERS`, so no query reaches the fold (`decision-log.md
        Process: #197`)."""
        human = [one for asked in smoke_fixture.HUMAN.values() for one in asked]
        asked_in_answers = {
            (role, key)
            for role, given in smoke_fixture.ANSWERS.items()
            for key, fields in given.items()
            if fields.get("claim", {}).get("shape") == str(Shape.HUMAN_REVIEW_NECESSARY)
        }
        replaced = {
            (smoke_fixture.ASKER, address) for address in smoke_fixture.REPLACED_MARKS
        } | {
            (role, key)
            for role, given in smoke_fixture.REPLACED_ANSWERS.items()
            for key in given
        }
        answered = {(one["role"], one["at"]) for one in human}
        self.assertEqual(answered, replaced)
        self.assertLessEqual(asked_in_answers, answered)
        for address in smoke_fixture.REPLACED_MARKS:
            self.assertIn("query", smoke_fixture.LANDINGS[address].filed, address)

    def test_every_disposition_is_ruled_and_taken_in_takes_both_sides(self):
        ruled = {str(one["answer"]) for one in smoke_fixture.DISPOSITIONS}
        self.assertEqual(ruled, set(DISPOSITION_ROWS))
        sides = {
            str(one["side"])
            for one in smoke_fixture.DISPOSITIONS
            if one["answer"] == "taken_in"
        }
        self.assertIn(ORIGINAL, sides)
        self.assertTrue(sides - {ORIGINAL}, "taken_in is never ruled for a role's side")


def normalized(text: str) -> str:
    """Prose with its comment markers dropped and its whitespace collapsed,
    lowercased, so a sentence reads the same however a paragraph wraps it."""
    return " ".join(text.replace("#", " ").split()).lower()


class TestTheChiefRulesAPlacementForItsMoverThenItsEnds(unittest.TestCase):
    """`decision-log.md Process: #195` item 4 and `#201`: an undecided move
    reaches the chief as a placement, ruled once with `to`; taken in for a
    mover it is agreed, and each end is then ruled in a second `disposition`
    call. The plant carries one such move, and these read its tables.

    A move only its mover read is ruled the same way but was never put to a
    role, and the one ruling decides both its ends (`Process: #385`, `#388`);
    the plant carries two, and the last test here reads those."""

    def setUp(self):
        placements = [
            one
            for one in smoke_fixture.DISPOSITIONS
            if "to" in one and one["side"] != ORIGINAL
        ]
        asked = {
            key
            for answers in (smoke_fixture.ANSWERS, smoke_fixture.ANSWERS2)
            for given in answers.values()
            for key in given
        }

        def key(one):
            return str(one["address"]) + smoke_fixture.MOVE_KEY + str(one["to"])

        self.moves = [one for one in placements if key(one) in asked]
        self.lone = [one for one in placements if key(one) not in asked]

    def test_a_lone_moves_one_ruling_decides_both_its_ends(self):
        """No `ENDS` entry rules an end of a lone move, and each end lands what
        the move sets there: the origin's remainder, the destination's text."""
        self.assertTrue(self.lone, "no lone move is ruled for its mover")
        ends = {one["address"] for one in smoke_fixture.ENDS}
        for one in self.lone:
            for end in (str(one["address"]), str(one["to"])):
                self.assertNotIn(end, ends, end)
                self.assertEqual(smoke_fixture.LANDINGS[end].route, "disposition")
            self.assertIn("move", smoke_fixture.LANDINGS[str(one["address"])].filed)

    def test_a_placement_is_taken_in_for_a_mover_of_a_contested_move(self):
        """Contested when the turns are spent: some role stets its placement
        in the last turn, and the side taken in is a role that answered it."""
        self.assertTrue(self.moves, "no placement is ruled for a mover")
        for one in self.moves:
            key = str(one["address"]) + smoke_fixture.MOVE_KEY + str(one["to"])
            last = {
                role: str(given[key]["instruction"])
                for role, given in smoke_fixture.ANSWERS2.items()
                if key in given
            }
            self.assertIn("stet", last.values(), key)
            origin = smoke_fixture.LANDINGS[str(one["address"])]
            self.assertIn("move", origin.filed, key)

    def test_ends_rules_both_ends_of_each_such_move_and_nothing_else(self):
        """The second call rules exactly the ends the first one agreed, and
        the first call rules neither -- a ruling at a to-come end is refused."""
        ends = {one["address"] for one in smoke_fixture.ENDS}
        split = {end for one in self.moves for end in (one["address"], one["to"])}
        self.assertEqual(ends, split)
        first = {
            one["address"] for one in smoke_fixture.DISPOSITIONS if "to" not in one
        }
        self.assertFalse(ends & first)
        for one in smoke_fixture.ENDS:
            self.assertNotIn("to", one)

    def test_the_snippet_lands_once_and_each_end_as_the_chief_ruled_it(self):
        """The moved sentence leaves the origin and reads once on the page,
        and each end's landing is what `ENDS` makes of it."""
        expected = {"tally.py": smoke_fixture.TALLY_EXPECTED}
        for one in self.moves:
            origin = smoke_fixture.LANDINGS[str(one["address"])]
            destination = smoke_fixture.LANDINGS[str(one["to"])]
            page = expected[str(one["address"]).split("@")[0]]
            assert origin.marked is not None and origin.text is not None
            assert destination.text is not None
            snippet = normalized(origin.marked).removeprefix("a ")
            self.assertEqual(normalized(page).count(snippet), 1, one["address"])
            self.assertNotIn(snippet, normalized(origin.text))
            self.assertIn(origin.text + "\n", page)
            self.assertIn(destination.text + "\n", page)
            recast = {
                r["address"]: r["prose"]
                for r in smoke_fixture.ENDS
                if r["answer"] == "recast"
            }
            self.assertEqual(recast.get(one["to"], destination.text), destination.text)


class TestTheCopiesFileWhatTheLandingTableSays(unittest.TestCase):
    """`LANDINGS`' `filed` against the copies one real plant leaves behind.

    The row-coverage gate above reads that field to say which rows of the
    three tables the smoke reaches, and a field nothing checks would say so
    whether or not the `mark` calls still place them. The copies are what the
    calls placed. It ran beside the old fold's differential until that was
    deleted with the fold; the run is the same one, stopped after `mark`,
    because the copies are all this question reads. Whether the chain runs
    end to end is `TestTheWholeSmokeRuns`' question, not this one's.
    """

    @classmethod
    def setUpClass(cls):
        if shutil.which("pwsh") is None:
            raise unittest.SkipTest("pwsh is not on PATH")
        done = subprocess.run(
            [
                "pwsh",
                "-NoProfile",
                "-File",
                str(ROOT / "scripts" / "smoke_middle.ps1"),
                "-Stop",
                "mark",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=str(ROOT),
        )
        assert done.returncode == 0, done.stdout + done.stderr
        lines = [line.strip() for line in done.stdout.splitlines() if line.strip()]
        assert lines, done.stdout + done.stderr
        cls.run_dir = Path(lines[-1])

    def test_the_copies_file_what_the_landing_table_says_they_do(self):
        placed: dict[str, set] = {}
        for path in sorted((self.run_dir / "copies").glob("*.json")):
            copy = json.loads(path.read_text(encoding="utf-8"))
            for mark in _marks_on(copy):
                for address, _touch in INSTRUCTIONS[mark.instruction].places(mark):
                    placed.setdefault(address, set()).add(str(mark.instruction))
        # A landing with nothing filed is a place only a replacement files,
        # after the mark stage this run stops at -- and only that.
        replaced = {
            one["address"]
            for marks in smoke_fixture.REPLACED_MARKS.values()
            for one in marks
        }
        unfiled = {
            address
            for address, landing in smoke_fixture.LANDINGS.items()
            if not landing.filed
        }
        self.assertLessEqual(unfiled, replaced)
        said = {
            address: set(landing.filed)
            for address, landing in smoke_fixture.LANDINGS.items()
            if landing.filed
        }
        self.assertEqual(placed, said)


class TestTheWholeSmokeRuns(unittest.TestCase):
    """`scripts/smoke_middle.ps1` with no `-Stop`, gather through set_proof.

    The smoke is the check that the stages work together, whatever each
    command's own tests say. Exit 0 alone would also pass a script that
    dropped a section, so the run must print `section passed: <name>` once
    for every section, in order -- the script prints that line only after a
    section's block returns, and any failed stage exits before it.
    """

    SECTIONS = (
        "fixture",
        "gather",
        "topology",
        "open",
        "mark",
        "check",
        "draft",
        "collate",
        "turn",
        "turn2",
        "disposition",
        "diff",
        "second",
        "compacting",
        "proof",
        "partial",
        "set_proof",
        "multi_concern",
        "freeform",
        "cross_stage",
    )

    def test_every_section_runs_and_the_run_exits_0(self):
        if shutil.which("pwsh") is None:
            raise unittest.SkipTest("pwsh is not on PATH")
        done = subprocess.run(
            [
                "pwsh",
                "-NoProfile",
                "-File",
                str(ROOT / "scripts" / "smoke_middle.ps1"),
            ],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(ROOT),
        )
        tail = "\n".join(done.stdout.splitlines()[-40:]) + done.stderr
        self.assertEqual(done.returncode, 0, tail)
        passed = tuple(
            line.strip().removeprefix("section passed: ")
            for line in done.stdout.splitlines()
            if line.strip().startswith("section passed: ")
        )
        self.assertEqual(passed, self.SECTIONS, tail)


class TestTheSecondStageRulesTheRevisesOwnPlaces(unittest.TestCase):
    """`SECOND_CORRECT` and `SECOND_CLEAN` against the page built from
    `EXPECTED`, which is the revise the first stage pulls: the second stage
    rules every prose place that revise carries and no other, so `check`
    cannot refuse its copy for a place it left alone, and the addresses are
    the revise's rather than the original's."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        path = root / "fib.py"
        path.write_text(smoke_fixture.EXPECTED, encoding="utf-8", newline="\n")
        page = page_of(path, rel="fib.py")
        assert not isinstance(page, ReadFailure), page
        self.page = page

    def tearDown(self):
        self.tmp.cleanup()

    def test_it_rules_every_prose_place_the_revise_carries_and_no_other(self):
        prose = {p.address for p in self.page.paragraphs if p.text}
        ruled = {smoke_fixture.SECOND_CORRECT, *smoke_fixture.SECOND_CLEAN}
        self.assertEqual(ruled, prose)
        self.assertEqual(len(smoke_fixture.SECOND_CLEAN), len(prose) - 1)

    def test_the_corrected_place_is_one_the_first_stage_changed(self):
        """The point of the stage: the correction is measured against the
        revised text, so the clause it quotes is one only the revise holds."""
        false = smoke_fixture.SECOND_CLAIM["false"]
        self.assertIn(false, smoke_fixture.EXPECTED)
        self.assertNotIn(false, smoke_fixture.FIXTURE)

    def test_write_second_plant_writes_the_clauses_and_the_clean_list(self):
        """The stage writes only `.txt` inputs: clause files for `mark` and
        one address per line in `second-clean.txt`."""
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            paths = smoke_second_plant(run)
            self.assertEqual(set(paths), {*smoke_fixture.SECOND_CLAIM, "clean"})
            for key, value in smoke_fixture.SECOND_CLAIM.items():
                self.assertEqual(paths[key], run / f"second-a0-{key}.txt", key)
                self.assertEqual(paths[key].read_bytes().decode("utf-8"), value, key)
            self.assertEqual(paths["clean"], run / "second-clean.txt")
            listed = paths["clean"].read_text(encoding="utf-8").splitlines()
            self.assertEqual(listed, list(smoke_fixture.SECOND_CLEAN))
            self.assertEqual(
                {p.name for p in run.iterdir()},
                {p.name for p in paths.values()},
            )

    def test_the_second_expected_keeps_what_the_first_stage_left_alone(self):
        """A paragraph neither stage changed is still on the page: the defect
        this stage is watching for is a revise that drops them."""
        self.assertIn("    if n < 2:  # base case\n", smoke_fixture.SECOND_EXPECTED)
        self.assertIn(smoke_fixture.SECOND_CLAIM["true"], smoke_fixture.SECOND_EXPECTED)


class TestWriteTextsWritesWhatTheScriptReads(unittest.TestCase):
    """Happy-path plant writers emit only `.txt` prose and `.py` fixture files."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run_dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_each_file_it_writes_and_what_it_holds(self):
        paths = smoke_fixture.write_texts(self.run_dir)
        landings = smoke_fixture.LANDINGS

        def clause(address: str, key: str) -> str:
            claim = landings[address].claim
            assert claim is not None, address
            return claim[key]

        clauses = {
            "fib.py@a1": ("false", "true"),
            "fib.py@c6": ("false", "true"),
            "fib.py@c1": ("false", "true"),
            "rate.py@c3": ("from", "to"),
            "store.py@b7": ("false", "true"),
            "store.py@c5": ("false", "true"),
        }
        texts = {
            f"{address}:{key}": (
                f"{address.split('.')[0]}-{address.split('@')[1]}-{key}.txt",
                clause(address, key),
            )
            for address, keys in clauses.items()
            for key in keys
        }
        carried = [
            f"fib.py@{cue}" for cue in ("b0", "a2", "b8", "b17", "b15", "c3", "c5")
        ]
        carried += [f"fib.py@{cue}" for cue in ("c12", "a0")]
        carried += [
            f"store.py@{cue}" for cue in ("b1", "b3", "b8", "b9", "b10", "b11", "b12")
        ]
        carried += [f"tally.py@{cue}" for cue in ("b1", "b3")]
        for address in carried:
            landing = landings[address]
            stem, cue = address.split(".")[0], address.split("@")[1]
            held = landing.marked or landing.text
            assert held is not None, address
            texts[address] = (f"{stem}-{cue}.txt", held)

        self.assertEqual(set(paths), set(texts))
        self.assertEqual(
            {p.name for p in self.run_dir.iterdir()},
            {name for name, _ in texts.values()},
        )
        for key, (name, text) in texts.items():
            self.assertEqual(paths[key], self.run_dir / name, key)
            self.assertEqual(paths[key].read_bytes().decode("utf-8"), text, key)

    def test_other_plant_writers_emit_only_text_and_fixture_files(self):
        repo_dir = self.run_dir / "repo"
        repo_dir.mkdir()
        run_out = self.run_dir / "run"
        run_out.mkdir()
        written = [
            *smoke_fixture.write_turn_texts(run_out).values(),
            *smoke_fixture.write_disposition_texts(run_out).values(),
            *smoke_fixture.write_compacting(run_out).values(),
            *smoke_fixture.write_approval(run_out).values(),
            *smoke_fixture.write_ungathered_notes(repo_dir, run_out).values(),
            *smoke_fixture.write_set_proof_plant(repo_dir, run_out).values(),
            *smoke_fixture.write_multi_concern_plant(repo_dir).values(),
            *smoke_fixture.write_freeform_plant(repo_dir, run_out).values(),
            *smoke_fixture.write_cross_stage_plant(repo_dir, run_out).values(),
        ]
        self.assertTrue(written)
        for path in written:
            self.assertIn(path.suffix, {".txt", ".py", ".js"}, str(path))
        self.assertEqual(
            list(run_out.glob("*.json")) + list(run_out.glob("*.toml")), []
        )

    def test_the_code_concern_is_answered_add_a_todo_and_replaced_by_a_todo(self):
        """`decision-log.md Process: #199`: the code concern is a
        human-review query whose `settles` is `code concern`, the author
        answers it `add a TODO`, and the role replaces it with a ruling on the
        paragraph and an `add` whose text is a `TODO:` comment -- which is the
        text the expected page carries."""
        concern = smoke_fixture.CODE_CONCERN
        self.assertEqual(concern["settles"], "code concern")
        self.assertEqual(concern["shape"], str(Shape.HUMAN_REVIEW_NECESSARY))
        answers = [
            one
            for asked in smoke_fixture.HUMAN.values()
            for one in asked
            if one["at"] == concern["address"]
        ]
        self.assertEqual(len(answers), 1)
        self.assertEqual(answers[0]["answer"], "add a TODO")
        self.assertEqual(answers[0]["question"], concern["reason"])
        marks = smoke_fixture.REPLACED_MARKS[concern["address"]]
        by_instruction = {one["flags"]["--instruction"]: one for one in marks}
        self.assertEqual(set(by_instruction), {"correct", "add"})
        self.assertEqual(by_instruction["correct"]["address"], concern["address"])
        add = by_instruction["add"]
        self.assertEqual(
            add["flags"]["--change"], "@" + smoke_fixture.file_for(add["address"])
        )
        todo = smoke_fixture.LANDINGS[add["address"]].text
        assert todo is not None
        self.assertTrue(todo.lstrip().startswith("# TODO: "), todo)
        self.assertIn("        global CALLS" + todo + "\n", smoke_fixture.EXPECTED)


#: Expected comparison oracle helpers in `scripts/smoke_fixture.py` allowed to
#: write exact `"imprimatur.json"` files for `git diff --no-index`, never as
#: inputs to any `comment-review.py` command and never any other `.json` file.
EXPECTED_ORACLE_HELPERS = frozenset(
    {
        "write_proof_imprimatur",
        "write_partial_expected",
        "write_role_draft",
        "write_wrap_plant",
    }
)

#: Negative-refusal tamper helpers in `scripts/smoke_fixture.py` allowed to write
#: malformed JSON inputs strictly for `-Expect 1` refusal checks.
NEGATIVE_TAMPER_HELPERS = frozenset(
    {"widen", "tamper_parity_copy", "tamper_bad_cite_answers"}
)

BANNED_TOML_HEADERS = (
    "[[answer]]",
    "[[question]]",
    "[[code_concern]]",
    "[[matter_approval]]",
    "[[stage]]",
    "[[dispatch]]",
)
_BANNED_TOML_HEADER_RE = re.compile(
    r"(?<![A-Za-z0-9_])\[\[?\s*"
    r"(?:answer|question|code_concern|matter_approval|stage|dispatch)"
    r"\s*\]\]?"
)
_ORACLE_ALLOWED_JSON = "imprimatur.json"

_PS1_CONVERT_TO_JSON = re.compile(r"\bConvertTo-Json\b", re.IGNORECASE)
_PS1_JSON_DUMP = re.compile(r"\bjson\.dumps?\b", re.IGNORECASE)
_PS1_FILE_WRITER = re.compile(
    r"\b(?:Add-Content|Set-Content|Out-File|WriteAllText)\b", re.I
)
_PS1_REDIRECT = re.compile(r"(?<![-<>])>>?(?![>&=])\s*([^;\r\n|]+)")
_PS1_CONTAINER_EXT = re.compile(r"\.(?:json|toml)\b", re.IGNORECASE)
_PS1_CONTAINER_VAR_DEF = re.compile(
    r"^\s*(\$[A-Za-z_][A-Za-z0-9_]*)\s*=.*\.(?:json|toml)(?=['\"\s]|$)",
    re.IGNORECASE,
)
_PS1_STRING_VAR_DEF = re.compile(
    r"""^\s*(\$[A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:'((?:[^']|'')*)'|"((?:[^"`]|`.)*)")\s*$"""
)
_PS1_PY_C_TOKEN = re.compile(r"(?:['\"]-c['\"]\s*,|\bpython(?:3(?:\.\d+)?)?\s+-c\s+)")
_PS1_ANY_PY_C = re.compile(r"\bpython(?:\.exe)?\b[^\r\n]*\s-c\b", re.IGNORECASE)
_PS1_LEADING_ARG = re.compile(
    r"""^\s*(?:'((?:[^']|'')*)'|"((?:[^"`]|`.)*)"|(\$[A-Za-z_][A-Za-z0-9_]*))"""
)


def _unescape_ps1_string(single: str | None, double: str | None) -> str:
    if single is not None:
        return single.replace("''", "'")
    assert double is not None
    return double.replace('`"', '"').replace("``", "`")


def _json_import_aliases(tree: ast.Module) -> tuple[set[str], set[str]]:
    """Collect module aliases for `json` and direct aliases for `dump`/`dumps`."""
    modules: set[str] = {"json"}
    funcs: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "json":
                    modules.add(alias.asname or alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module == "json":
            for alias in node.names:
                if alias.name in {"dump", "dumps"}:
                    funcs.add(alias.asname or alias.name)
    return modules, funcs


def _is_comment_review_module(name: str) -> bool:
    return name == "comment_review" or name.startswith("comment_review.")


def _dynamic_import_target(node: ast.Call) -> str | None:
    func = node.func
    is_import_call = (
        isinstance(func, ast.Name) and func.id in {"__import__", "import_module"}
    ) or (isinstance(func, ast.Attribute) and func.attr == "import_module")
    if not is_import_call:
        return None
    arg: ast.expr | None = node.args[0] if node.args else None
    if arg is None:
        for kw in node.keywords:
            if kw.arg == "name":
                arg = kw.value
                break
    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
        return arg.value
    return None


def _string_container_violation(
    value: str,
    line: int,
    scope: str | None,
    *,
    allow_oracle_imprimatur: bool,
    label: str = "smoke_fixture.py",
) -> str | None:
    lower = value.lower()
    if lower.endswith(".json"):
        if not (allow_oracle_imprimatur and value == _ORACLE_ALLOWED_JSON):
            return f"{label}:{line} ({scope or '<module>'}): .json literal {value!r}"
    if lower.endswith(".toml"):
        return f"{label}:{line} ({scope or '<module>'}): .toml literal {value!r}"
    if _BANNED_TOML_HEADER_RE.search(value):
        return (
            f"{label}:{line} ({scope or '<module>'}): raw TOML table literal {value!r}"
        )
    return None


def _scan_py_containers(
    py_text: str, *, label: str = "smoke_fixture.py", allow_helpers: bool = True
) -> list[str]:
    tree = ast.parse(py_text)
    json_modules, json_funcs = _json_import_aliases(tree)
    violations: list[str] = []

    def visit(node: ast.AST, scope: str | None) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                visit(dec, scope)
            for default in node.args.defaults:
                visit(default, scope)
            for kw_default in node.args.kw_defaults:
                if kw_default is not None:
                    visit(kw_default, scope)
            for stmt in node.body:
                visit(stmt, node.name)
            return

        if isinstance(node, ast.Import):
            for alias in node.names:
                if _is_comment_review_module(alias.name):
                    violations.append(
                        f"{label}:{node.lineno}: forbidden import {alias.name}"
                    )
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if _is_comment_review_module(mod):
                violations.append(f"{label}:{node.lineno}: forbidden import from {mod}")
        elif isinstance(node, ast.Call):
            dyn_target = _dynamic_import_target(node)
            if dyn_target is not None and _is_comment_review_module(dyn_target):
                violations.append(
                    f"{label}:{node.lineno}: forbidden dynamic import {dyn_target!r}"
                )

        if allow_helpers and scope in NEGATIVE_TAMPER_HELPERS:
            # Still recurse so a nested function does not inherit the allowlist.
            for child in ast.iter_child_nodes(node):
                visit(child, scope)
            return

        allow_oracle_imprimatur = allow_helpers and scope in EXPECTED_ORACLE_HELPERS

        if isinstance(node, ast.Call):
            func = node.func
            if (
                isinstance(func, ast.Attribute)
                and func.attr in {"dump", "dumps"}
                and isinstance(func.value, ast.Name)
                and func.value.id in json_modules
            ):
                violations.append(
                    f"{label}:{node.lineno} ({scope or '<module>'}): "
                    f"forbidden {func.value.id}.{func.attr}() call"
                )
            elif isinstance(func, ast.Name) and func.id in json_funcs:
                violations.append(
                    f"{label}:{node.lineno} ({scope or '<module>'}): "
                    f"forbidden {func.id}() call"
                )

        if isinstance(node, ast.JoinedStr):
            static_parts = "".join(
                part.value
                for part in node.values
                if isinstance(part, ast.Constant) and isinstance(part.value, str)
            )
            hit = _string_container_violation(
                static_parts,
                node.lineno,
                scope,
                allow_oracle_imprimatur=allow_oracle_imprimatur,
                label=label,
            )
            if hit is not None:
                violations.append(hit)
            for part in node.values:
                if isinstance(part, ast.FormattedValue):
                    visit(part, scope)
            return

        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            hit = _string_container_violation(
                node.value,
                node.lineno,
                scope,
                allow_oracle_imprimatur=allow_oracle_imprimatur,
                label=label,
            )
            if hit is not None:
                violations.append(hit)
            return

        for child in ast.iter_child_nodes(node):
            visit(child, scope)

    visit(tree, None)
    return violations


def _ps1_logical_lines(ps1_text: str) -> list[tuple[int, str]]:
    """Join PowerShell backtick-continued lines, returning `(1-based start, text)`."""
    raw_lines = ps1_text.splitlines()
    logical: list[tuple[int, str]] = []
    i = 0
    while i < len(raw_lines):
        start = i + 1
        text = raw_lines[i]
        while text.rstrip().endswith("`") and i + 1 < len(raw_lines):
            i += 1
            text = text.rstrip()[:-1] + " " + raw_lines[i].lstrip()
        logical.append((start, text))
        i += 1
    return logical


def _extract_ps1_python_blocks(
    logical: list[tuple[int, str]], string_vars: dict[str, str]
) -> tuple[list[tuple[int, str]], set[int]]:
    """Extract inline `python -c` code strings and their source line numbers."""
    blocks: list[tuple[int, str]] = []
    extracted_lines: set[int] = set()
    active = [
        (line_no, line)
        for line_no, line in logical
        if line.lstrip() and not line.lstrip().startswith("#")
    ]
    for idx, (line_no, line) in enumerate(active):
        for match in _PS1_PY_C_TOKEN.finditer(line):
            tail = line[match.end() :]
            arg_match = _PS1_LEADING_ARG.match(tail)
            if arg_match is None and not tail.strip() and idx + 1 < len(active):
                arg_match = _PS1_LEADING_ARG.match(active[idx + 1][1])
            if arg_match is None:
                continue
            single, double, var_name = arg_match.groups()
            if var_name is not None:
                code = string_vars.get(var_name.lower())
                if code is not None:
                    blocks.append((line_no, code))
                    extracted_lines.add(line_no)
            else:
                blocks.append((line_no, _unescape_ps1_string(single, double)))
                extracted_lines.add(line_no)
    return blocks, extracted_lines


def _targets_container(
    fragment: str, container_vars: dict[str, re.Pattern[str]]
) -> bool:
    if _PS1_CONTAINER_EXT.search(fragment):
        return True
    return any(pattern.search(fragment) for pattern in container_vars.values())


def _scan_ps1_containers(ps1_text: str) -> list[str]:
    violations: list[str] = []
    container_vars: dict[str, re.Pattern[str]] = {}
    string_vars: dict[str, str] = {}
    logical = _ps1_logical_lines(ps1_text)
    py_c_lines: list[int] = []
    for line_no, line in logical:
        stripped = line.lstrip()
        if not stripped or stripped.startswith("#"):
            continue
        var_match = _PS1_CONTAINER_VAR_DEF.match(line)
        if var_match:
            var_name = var_match.group(1).lower()
            container_vars[var_name] = re.compile(
                re.escape(var_name) + r"\b", re.IGNORECASE
            )
        string_match = _PS1_STRING_VAR_DEF.match(line)
        if string_match:
            string_vars[string_match.group(1).lower()] = _unescape_ps1_string(
                string_match.group(2), string_match.group(3)
            )
        if _PS1_CONVERT_TO_JSON.search(line):
            violations.append(f"smoke_middle.ps1:{line_no}: forbidden ConvertTo-Json")
        if _PS1_JSON_DUMP.search(line):
            violations.append(f"smoke_middle.ps1:{line_no}: forbidden json.dump(s)")
        header_match = _BANNED_TOML_HEADER_RE.search(line)
        if header_match:
            violations.append(
                f"smoke_middle.ps1:{line_no}: "
                f"forbidden raw TOML {header_match.group(0)}"
            )
        if _PS1_FILE_WRITER.search(line) and _targets_container(line, container_vars):
            violations.append(
                f"smoke_middle.ps1:{line_no}: file writer targeting .json/.toml"
            )
        for redir in _PS1_REDIRECT.finditer(line):
            if _targets_container(redir.group(1), container_vars):
                violations.append(
                    f"smoke_middle.ps1:{line_no}: redirection targeting .json/.toml"
                )
        if _PS1_ANY_PY_C.search(line):
            py_c_lines.append(line_no)
    blocks, extracted_lines = _extract_ps1_python_blocks(logical, string_vars)
    for line_no in py_c_lines:
        if line_no not in extracted_lines:
            violations.append(
                f"smoke_middle.ps1:{line_no}: unextractable python -c invocation"
            )
    for line_no, code in blocks:
        try:
            violations.extend(
                _scan_py_containers(
                    code,
                    label=f"smoke_middle.ps1:{line_no} python -c",
                    allow_helpers=False,
                )
            )
        except SyntaxError as exc:
            violations.append(
                f"smoke_middle.ps1:{line_no}: unparseable python -c block ({exc})"
            )
    return violations


def happy_path_container_violations(ps1_text: str, py_text: str) -> list[str]:
    """Violations where smoke scripts write structured containers on the happy path."""
    return [*_scan_py_containers(py_text), *_scan_ps1_containers(ps1_text)]


class TestSmokeWritesNoHappyPathContainers(unittest.TestCase):
    """Gate `smoke_middle.ps1` and `smoke_fixture.py` against container authoring."""

    def setUp(self):
        self.ps1_text = (ROOT / "scripts" / "smoke_middle.ps1").read_text(
            encoding="utf-8"
        )
        self.py_text = (ROOT / "scripts" / "smoke_fixture.py").read_text(
            encoding="utf-8"
        )

    def test_smoke_writes_no_happy_path_containers(self):
        self.assertEqual(
            happy_path_container_violations(self.ps1_text, self.py_text), []
        )

    def test_negative_tamper_helpers_exist_and_run_only_in_refusal_checks(self):
        tree = ast.parse(self.py_text)
        top_level_fns = {
            node.name for node in tree.body if isinstance(node, ast.FunctionDef)
        }
        self.assertLessEqual(NEGATIVE_TAMPER_HELPERS, top_level_fns)

        lines = self.ps1_text.splitlines()
        for helper in sorted(NEGATIVE_TAMPER_HELPERS):
            pattern = re.compile(rf"smoke_fixture import {re.escape(helper)}\b")
            call_indices = [
                idx for idx, line in enumerate(lines) if pattern.search(line)
            ]
            with self.subTest(helper=helper):
                self.assertTrue(
                    call_indices, f"{helper} is not invoked in smoke_middle.ps1"
                )
                for idx in call_indices:
                    window = "\n".join(lines[idx : idx + 35])
                    self.assertRegex(
                        window,
                        r"Invoke-Checked\b[^\n]*-Expect 1\b",
                        f"{helper} at line {idx + 1} is not followed by -Expect 1",
                    )

    def test_expected_oracle_helpers_only_target_expected_diff_dirs(self):
        tree = ast.parse(self.py_text)
        top_level_fns = {
            node.name for node in tree.body if isinstance(node, ast.FunctionDef)
        }
        self.assertLessEqual(EXPECTED_ORACLE_HELPERS, top_level_fns)

        callers: dict[str, set[str]] = {}
        for fn in tree.body:
            if not isinstance(fn, ast.FunctionDef):
                continue
            for node in ast.walk(fn):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    callers.setdefault(node.func.id, set()).add(fn.name)
        checked_helpers: set[str] = set(EXPECTED_ORACLE_HELPERS)
        pending = list(EXPECTED_ORACLE_HELPERS)
        while pending:
            callee = pending.pop()
            for caller in callers.get(callee, ()):
                if caller not in checked_helpers:
                    checked_helpers.add(caller)
                    pending.append(caller)

        lines = self.ps1_text.splitlines()
        for helper in sorted(checked_helpers):
            pattern = re.compile(rf"smoke_fixture import {re.escape(helper)}\b")
            call_indices = [
                idx for idx, line in enumerate(lines) if pattern.search(line)
            ]
            with self.subTest(helper=helper):
                self.assertTrue(
                    call_indices, f"{helper} is not invoked in smoke_middle.ps1"
                )
                for idx in call_indices:
                    arg_line = lines[idx + 1] if idx + 1 < len(lines) else ""
                    self.assertRegex(
                        arg_line,
                        r"\$[A-Za-z0-9_]*ExpectedDir\b",
                        f"{helper} at line {idx + 1} does not target an *ExpectedDir",
                    )


class TestTheContainerGateItselfFires(unittest.TestCase):
    """Prove `happy_path_container_violations` fires RED on synthetic offenders."""

    def test_comment_review_imports_are_rejected_in_py_and_ps1(self):
        for py_text in (
            "import comment_review\n",
            "import comment_review.flows.human as h\n",
            "from comment_review.desk.proof import chief_copy\n",
            'import importlib\nimportlib.import_module("comment_review.flows")\n',
            'from importlib import import_module\nimport_module("comment_review")\n',
            '__import__("comment_review")\n',
            '__import__(name="comment_review.flows")\n',
        ):
            with self.subTest(py_text=py_text):
                self.assertTrue(happy_path_container_violations("", py_text))
        for ps1_text in (
            'uv run python -c "import comment_review"\n',
            "'uv', 'run', 'python', '-c',\n'from comment_review import constants'\n",
            "$Cmd = 'import comment_review.flows'\n'uv', 'run', 'python', '-c', $Cmd\n",
            "uv run python -u -c $UnknownVar\n",
        ):
            with self.subTest(ps1_text=ps1_text):
                self.assertTrue(happy_path_container_violations(ps1_text, ""))

    def test_json_dumps_in_non_tamper_function_is_rejected(self):
        for py_text in (
            "import json\ndef write_bad(p):\n    p.write_text(json.dumps({}))\n",
            "def write_bad(p):\n    p.write_text(json.dumps({}))\n",
            "from json import dumps as jdumps\ndef write_bad(p):\n    jdumps({})\n",
            "import json as j\ndef write_bad(p, f):\n    j.dump({}, f)\n",
        ):
            with self.subTest(py_text=py_text):
                self.assertTrue(happy_path_container_violations("", py_text))

    def test_json_toml_and_table_header_literals_are_rejected(self):
        for py_text in (
            'OUT = "dispositions.json"\n',
            'def write_bad(p):\n    (p / "human.toml").write_text("x")\n',
            'def write_bad(p, name):\n    return p / f"{name}.json"\n',
            *(
                f'def write_bad():\n    return "{header}\\nrole = x"\n'
                for header in (*BANNED_TOML_HEADERS, "[[ answer ]]", "[answer]")
            ),
        ):
            with self.subTest(py_text=py_text):
                self.assertTrue(happy_path_container_violations("", py_text))

    def test_tamper_and_oracle_helpers_are_tightly_scoped(self):
        allowed_tamper = (
            "import json\ndef widen(p):\n    p.write_text(json.dumps({}))\n"
        )
        self.assertEqual(happy_path_container_violations("", allowed_tamper), [])

        nested_in_tamper = (
            "import json\n"
            "def widen(p):\n"
            "    def helper(q):\n"
            "        q.write_text(json.dumps({}))\n"
            "    helper(p)\n"
        )
        self.assertTrue(happy_path_container_violations("", nested_in_tamper))

        allowed_oracle = (
            'def write_proof_imprimatur(root):\n    return root / "imprimatur.json"\n'
        )
        self.assertEqual(happy_path_container_violations("", allowed_oracle), [])

        for bad_oracle in (
            "import json\ndef write_proof_imprimatur():\n    return json.dumps({})\n",
            'def write_proof_imprimatur(root):\n    return root / "chief.json"\n',
            'def write_proof_imprimatur(root):\n    return root / "human.toml"\n',
            'def write_proof_imprimatur():\n    return "[[question]]"\n',
        ):
            with self.subTest(bad_oracle=bad_oracle):
                self.assertTrue(happy_path_container_violations("", bad_oracle))

    def test_ps1_convert_to_json_and_inline_json_dumps_are_rejected(self):
        ps1_convert = "$body = @{ a = 1 } | ConvertTo-Json\n"
        ps1_dump = 'uv run python -c "import json; print(json.dumps({}))"\n'
        self.assertTrue(happy_path_container_violations(ps1_convert, ""))
        self.assertTrue(happy_path_container_violations(ps1_dump, ""))

    def test_ps1_file_writers_redirections_and_headers_are_rejected(self):
        for ps1_text in (
            "Set-Content -LiteralPath (Join-Path $Run 'bad.json') -Value '{}'\n",
            "Add-Content -LiteralPath (Join-Path $Run 'human.toml') -Value 'x'\n",
            "$Target = Join-Path $Run 'human.toml'\nOut-File -LiteralPath $Target\n",
            "[System.IO.File]::WriteAllText($Path, '[[answer]]')\n",
            "[System.IO.File]::WriteAllText('out.json', '{}')\n",
            "Write-Output '{}' > out.json\n",
            "$Target = Join-Path $Run 'chief.json'\nWrite-Output '{}' >> $Target\n",
            *(
                f"Write-Output '{header}'\n"
                for header in (*BANNED_TOML_HEADERS, "[[ answer ]]", "[stage]")
            ),
        ):
            with self.subTest(ps1_text=ps1_text):
                self.assertTrue(happy_path_container_violations(ps1_text, ""))

    def test_ps1_arrow_and_stderr_merge_are_not_redirection_false_positives(self):
        safe = "$x = 'store.py@b1 -> store.py@b3'\n$captured = @(& $exe @rest 2>&1)\n"
        self.assertEqual(happy_path_container_violations(safe, ""), [])
        self.assertEqual(
            happy_path_container_violations("", '"""Read `HUMAN[stage]`."""\n'), []
        )
