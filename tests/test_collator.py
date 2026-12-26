"""`desk/collator.py`: source-verification -- T3.2, T3.3, and T3.4.

! T3.1 -- the address names a place the binder carries -- IS RETIRED, `Process:
#97`, and `TestAnAbsentAddressIsNotRefused` asserts the opposite.

! INPUTS FROM REALITY, `decision-log.md Vocabulary: #23`. Every mark below is
built from a real binder over this repo's own `src/comment_review/desk`, and
every `source` cites a real line of a real file in this checkout -- never a
fixture written to agree with the module under test.

!! T3.4 -- EVERY CHECK IS PROVEN ABLE TO FIRE, not only to pass.
`docs/gates.md`: not "does it pass", but "could it fail". Each
`TestEachCheckCanFire` case starts from a mark the module accepts and mutates
exactly one thing, then asserts the check refuses it and names what broke.
"""

import re
from dataclasses import replace
from pathlib import Path

from conftest import ROOT
from helpers import (
    a_correct,
    a_small_real_tree,
    a_typed_mark,
    an_add,
    binder_of,
    pages_of,
    returned,
)

from comment_review.binder.binder import known_addresses
from comment_review.desk.collator import (
    claim_verbatim_problems,
    source_problems,
    source_verification,
    verify_report,
)
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.desk.proof.mark import Instruction, Mark, read_mark
from comment_review.flows.distribute import seed
from comment_review.flows.mark_errors import mark_errors
from comment_review.flows.on_the_page import held_at
from comment_review.flows.source import line_reader
from comment_review.reading.addresser import address_for
from comment_review.reading.diagnostics import ReadFailure

DESK = ROOT / "src" / "comment_review" / "desk"

#: A real binder over `desk/` -- the same fixture-free input
#: `tests/test_distribute_flow.py` already builds this way.
BINDER = binder_of(DESK)
ROWS = BINDER.paragraphs
#: `mark.py`'s own `@a0` -- narrowed by suffix, since `desk/` holds several
#: files that each carry their own `@a0`.
ROW = next(r for r in ROWS if r.address.endswith("mark.py@a0"))
KNOWN = known_addresses(BINDER)


def line_of(path: Path, number: int) -> str:
    """Line `number` of `path`, numbered from the file's own line endings.

    !! DERIVED HERE, FROM WHAT A LINE ENDING IS -- never from the splitter the
    module under test calls. This read the file with `Path.read_text(...)` and
    `str.splitlines()` until 2026-08-29, which is the SAME defect the collator
    carried, so the suite could not disagree with it: a form feed made both
    sides count a page break as a line and both agreed on the wrong number.

    ! The three endings are CR, LF and CRLF, and nothing else. `newline=""`
    turns off universal-newline translation so a CRLF file is read as it sits.
    """
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    return re.split(r"\r\n|\r|\n", text)[number - 1]


#: A real line of a real file this checkout carries.
CITED_FILE = "src/comment_review/exceptions.py"
CITED_LINE = 56
CITED_TEXT = line_of(ROOT / CITED_FILE, CITED_LINE)


#: The paragraph the row seeded -- what T3.3 checks a quoted sentence against.
#: ! IT IS THE ROW'S, NOT THE MARK'S: `docs/the-mark.md` puts `raw_text` on the
#: seeded row and `change` on the mark, so the two can be diffed, and
#: `claim_verbatim_problems` takes it as its own argument for that reason.
RAW_TEXT = ROW.raw_text


def _entry() -> dict:
    """A `correct` entry, as a role would hand back the row `seed()` gave it.

    ! KEYED `instruction`, which is what `reviewer-brief.md` publishes. The
    code read it as `mark` until 2026-08-29.
    """
    false = RAW_TEXT.splitlines()[0]
    return {
        "address": ROW.address,
        "anchor": ROW.anchor,
        "raw_text": RAW_TEXT,
        "instruction": "correct",
        "claim": {"false": false, "true": "the corrected sentence"},
        "reason": "written for the collator test suite",
        "sources": [{"cite": f"{CITED_FILE}:{CITED_LINE}", "verbatim": CITED_TEXT}],
        "change": "# corrected",
    }


def _well_formed() -> Mark:
    """`_entry()` through the real parse -- what every check below now takes.

    !! THE COLLATOR TAKES A `Mark`, NOT A DICT, SINCE 2026-08-29. Each check
    read the entry by key until then, which is what let `INSTRUCTIONS.get(...)`
    be handed a `str` at ten sites.
    """
    mark, why = read_mark("the collator fixture", _entry())
    assert why == [], why
    assert mark is not None
    return mark


def a_mark(**overrides) -> Mark:
    """`_well_formed()` with one field replaced -- how each check is made to fire.

    ! BUILT WITH `dataclasses.replace`, not by re-parsing a broken entry. Some
    of the shapes below (a bare-string `source`) are ones `parse` refuses
    outright, and the question here is what SOURCE-VERIFICATION does when it
    meets one -- the two steps ask different questions and this file must be
    able to ask its own.
    """
    return replace(_well_formed(), **overrides)


def _texts(copy: EditCopy, binder=BINDER, root: Path = DESK) -> dict:
    """What `flows.verify.admit` hands `verify_report` for `copy`: the page's
    text at each mark's own address, off the real pages, and nothing where a
    page will not read."""
    paths = [page.path for page in binder.pages]
    out: dict[str, tuple[str, ...]] = {}
    for sheet in copy.sheets:
        for mark in sheet.marks:
            held = held_at(mark.address, paths, root, {})
            if not isinstance(held, ReadFailure):
                out.setdefault(mark.address, (held.text,))
    return out


def _ruled_places(copy) -> int:
    """How many places a role WROTE IN -- ruled marks and refused entries both.

    !! A MARK A ROLE GOT WRONG STILL COUNTS, and that is the claim, not the
    arithmetic. `desk.proof.mark.untouched`'s own docstring forbids conflating *nobody
    wrote here* with *someone wrote here and got the shape wrong*; counting only
    `marks` would report the second as a coverage gap and send a reader looking
    for a place nobody answered.

    ! IT WAS `problems_in`'s SECOND RETURN VALUE until `P52` deleted it. Nothing
    in production ever read that count -- the fold discarded it -- so it
    is derived here, from the container, where the tests that assert it live.
    """
    return sum(len(sheet.marks) + len(sheet.refused) for sheet in copy.sheets)


def _unruled(copy) -> set[str]:
    """The places the parse sorted as handed out and not ruled on."""
    return {address for sheet in copy.sheets for address in sheet.unruled}


def test_known_addresses_carries_the_real_row():
    assert ROW.address in KNOWN


class TestClaimVerbatimProblems:
    """T3.3 -- the sentence the claim rules on is really in the paragraph."""

    def test_the_false_clause_is_really_in_the_paragraph(self):
        assert claim_verbatim_problems("here", _well_formed(), (RAW_TEXT,)) == []

    def test_add_and_query_quote_nothing(self):
        """`add`'s `missing` and `query`'s `shape` are not checked this way --
        `quotes_original` is empty for both types, so neither is measured
        against the paragraph even when it names nothing in it."""
        add = a_typed_mark(Instruction.ADD, claim={"missing": "x", "anchor": "`f`"})
        query = a_typed_mark(Instruction.QUERY, claim={"shape": "outside-my-role"})
        assert claim_verbatim_problems("here", add, (RAW_TEXT,)) == []
        assert claim_verbatim_problems("here", query, (RAW_TEXT,)) == []

    def test_a_missing_claim_key_is_not_this_checks_question(self):
        """A `correct` with no `false` is refused by its own read;
        source-verification has nothing to compare and says nothing."""
        assert claim_verbatim_problems("here", a_mark(false=""), (RAW_TEXT,)) == []

    def test_a_clause_the_paragraph_holds_twice_is_refused(self):
        """A quote that occurs twice names two statements, whether the change
        was derived or supplied, so the mark is refused rather than guessed at."""
        problems = claim_verbatim_problems(
            "here", a_mark(false="same"), ("# same same",)
        )
        assert problems == [
            "here: `claim.false` occurs 2 times in the paragraph at this place --"
            " a clause names one statement"
        ]

    def test_one_text_holding_the_clause_once_names_it(self):
        """The texts are separate bases -- the page's and the one a turn sent --
        so one occurrence in each is not two, and a base holding it once is
        the statement the mark names."""
        once_each = ("# same here", "# same there")
        twice_then_once = ("# same same", "# same here")
        for texts in (once_each, twice_then_once):
            assert claim_verbatim_problems("here", a_mark(false="same"), texts) == []


class TestSourceProblems:
    """T3.2 -- every `source` resolves, `verbatim` within reach of the cite."""

    def test_a_real_citation_resolves(self):
        cache = {}
        assert source_problems("here", _well_formed(), line_reader(ROOT, cache)) == []

    def test_a_bare_string_source_is_refused_not_dropped(self):
        """`record-and-verdicts-disagree` T3: the retired reader filtered
        `sources` to dicts before its check ran, so a bare string vanished.
        This loop walks `sources` as handed.

        ! AND `Mark.sources` IS TYPED `object` FOR THIS REASON -- a parse that
        narrowed it to dicts would drop the entry before this check saw it,
        which is the same defect one step earlier."""
        bad = a_mark(sources=("src/mod.py:12 | def thing()",))
        problems = source_problems("here", bad, line_reader(ROOT, {}))
        assert problems
        assert "must be an object" in problems[0]

    def test_a_cite_into_an_unreadable_file_is_refused(self):
        bad = a_mark(
            sources=({"cite": "src/comment_review/no_such_file.py:1", "verbatim": "x"},)
        )
        problems = source_problems("here", bad, line_reader(ROOT, {}))
        assert problems
        assert "cannot be read" in problems[0]

    def test_a_verbatim_not_starting_on_the_cited_line_is_refused(self, tmp_path):
        p = tmp_path / "sample.py"
        p.write_text("a = 1\nb = 2\nc = 3\nd = 4\ne = 5\n", encoding="utf-8")
        for cite, verbatim in (
            ("sample.py:2", "a = 1"),
            ("sample.py:2", "c = 3"),
            ("sample.py:2", "d = 4"),
            ("sample.py:1", "not in this file"),
        ):
            mark = a_mark(sources=({"cite": cite, "verbatim": verbatim},))
            problems = source_problems("here", mark, line_reader(tmp_path, {}))
            assert problems, (cite, verbatim)
            assert f"does not start on {cite}" in problems[0]

    def test_a_multiline_verbatim_matches_starting_line_only(self, tmp_path):
        p = tmp_path / "multi.py"
        p.write_text(
            "x = 0\r\nhead = 1; a = 1\r\nb = 2\r\nc = 3; tail = 4\r\n",
            encoding="utf-8",
            newline="",
        )
        ok = a_mark(
            sources=({"cite": "multi.py:2", "verbatim": "a = 1\nb = 2\nc = 3"},)
        )
        assert source_problems("here", ok, line_reader(tmp_path, {})) == []
        crlf_ok = a_mark(
            sources=({"cite": "multi.py:2", "verbatim": "a = 1\r\nb = 2\r\nc = 3"},)
        )
        assert source_problems("here", crlf_ok, line_reader(tmp_path, {})) == []
        wrong_start = a_mark(
            sources=({"cite": "multi.py:1", "verbatim": "a = 1\nb = 2\nc = 3"},)
        )
        assert source_problems("here", wrong_start, line_reader(tmp_path, {}))
        past_end = a_mark(
            sources=({"cite": "multi.py:3", "verbatim": "b = 2\nc = 3\nz = 9"},)
        )
        assert source_problems("here", past_end, line_reader(tmp_path, {}))
        leading_nl = a_mark(sources=({"cite": "multi.py:2", "verbatim": "\nb = 2"},))
        assert source_problems("here", leading_nl, line_reader(tmp_path, {}))

    def test_cite_at_requires_ascii_digits_and_rejects_colon_after_at(self):
        from comment_review.desk.collator import cite_at

        assert cite_at("pkg/mod.py:12") == ("pkg/mod.py", 12)
        assert cite_at("C:/pkg/mod.py:12") == ("C:/pkg/mod.py", 12)
        for bad in (
            " m.py:12",
            "m.py :12",
            "m.py: 12",
            "m.py:12 ",
            "m.py:\u0662",
            "m.py:\u00b2",
            "m.py:0",
            "m.py@b1:2",
            "m.py@d0:2",
            "pkg:m.py@b1",
        ):
            assert cite_at(bad) is None, bad

    def test_cite_address_and_path_at_cue_citations(self, tmp_path):
        from comment_review.desk.collator import (
            ResolvedCue,
            cite_address,
            cited_problems,
        )
        from comment_review.flows.on_the_page import cue_lookup

        assert cite_address("pkg:mod.py@b1") == ("pkg:mod.py", "b1")
        for bad in ("m.py:1", "@b1", "m.py@", "m.py@b1:2", " m.py@b1", "m.py@b1 "):
            assert cite_address(bad) is None, bad

        (tmp_path / "m.py").write_bytes(b"v0 = 0\r\n# first\r\n# second\r\nx = 1\r\n")
        pages: dict = {}
        lookup = cue_lookup(["m.py"], tmp_path, pages)

        assert (
            cited_problems(
                "here",
                [{"cite": "m.py@b1", "verbatim": "# first\n# second"}],
                line_reader(tmp_path, {}),
                cue_lookup=lookup,
            )
            == []
        )
        assert (
            cited_problems(
                "here",
                [{"cite": "m.py@b1", "verbatim": "x = 1"}],
                line_reader(tmp_path, {}),
                cue_lookup=lookup,
            )
            == []
        )
        assert cited_problems(
            "here",
            [{"cite": "m.py@b1", "verbatim": "missing"}],
            line_reader(tmp_path, {}),
            cue_lookup=lookup,
        ) == ["here: source 1: `verbatim` is not at m.py@b1"]
        assert cited_problems(
            "here",
            [{"cite": "m.py@f0", "verbatim": "<module>"}],
            line_reader(tmp_path, {}),
            cue_lookup=lookup,
        ) == ["here: source 1: `verbatim` is not at m.py@f0"]
        assert (
            cited_problems(
                "here",
                [{"cite": "m.py@b1", "verbatim": "x = 1"}],
                line_reader(tmp_path, {}),
            )
            != []
        )
        escape_pages: dict = {}

        def forbidden_lookup(cite: str) -> tuple[ResolvedCue | None, str]:
            escape_pages[cite] = True
            return ResolvedCue("x", ""), ""

        escape_problems = cited_problems(
            "here",
            [{"cite": "..:outside:secret.py@b1", "verbatim": "x"}],
            line_reader(tmp_path, {}),
            cue_lookup=forbidden_lookup,
        )
        assert escape_problems and "outside the checkout" in escape_problems[0]
        assert escape_pages == {}
        assert (
            cited_problems(
                "here",
                [{"cite": "m.py@b1:2", "verbatim": "x = 1"}],
                line_reader(tmp_path, {}),
                cue_lookup=lookup,
            )
            != []
        )

    def test_an_ABSOLUTE_cite_cannot_reach_outside_the_checkout(self, tmp_path):
        """`root / path` DISCARDS `root` when `path` is absolute, so a role's
        own `cite` could name any file on the machine and have its `verbatim`
        confirmed against it.

        ! The root here is a real, empty directory the secret does not sit
        under, and the `verbatim` is the secret file's own line -- so the only
        way this passes is by refusing before the join.
        """
        root = tmp_path / "repo"
        root.mkdir()
        outside = tmp_path / "outside"
        outside.mkdir()
        secret = outside / "secrets.txt"
        secret.write_text("TOKEN=the-line-outside\n", encoding="utf-8")

        mark = a_mark(
            sources=({"cite": f"{secret}:1", "verbatim": "TOKEN=the-line-outside"},)
        )
        cache: dict = {}
        problems = source_problems("here", mark, line_reader(root, cache))
        assert problems
        assert "outside the checkout" in problems[0]
        assert cache == {}  # nothing outside the root was ever opened

    def test_a_cite_that_WALKS_UP_cannot_reach_outside_the_checkout(self, tmp_path):
        """The other shape of the same escape -- `..`, which resolves out of
        the root without ever being absolute."""
        root = tmp_path / "repo"
        root.mkdir()
        outside = tmp_path / "outside"
        outside.mkdir()
        (outside / "secrets.txt").write_text(
            "TOKEN=the-line-outside\n", encoding="utf-8"
        )

        mark = a_mark(
            sources=(
                {
                    "cite": "../outside/secrets.txt:1",
                    "verbatim": "TOKEN=the-line-outside",
                },
            )
        )
        cache: dict = {}
        problems = source_problems("here", mark, line_reader(root, cache))
        assert problems
        assert "outside the checkout" in problems[0]
        assert cache == {}

    def test_the_cache_reads_one_file_once(self):
        """Two marks citing the same file share one cache entry."""
        cache: dict = {}
        first = _well_formed()
        second = a_mark(
            sources=({"cite": f"{CITED_FILE}:{CITED_LINE + 1}", "verbatim": ""},)
        )
        source_problems("here", first, line_reader(ROOT, cache))
        source_problems("here", second, line_reader(ROOT, cache))
        assert list(cache) == [CITED_FILE]


#: A page-break character `str.splitlines()` treats as a line ending and a file
#: does not. It is the shape the collator's own splitter disagreed on; the other
#: seven are the vertical tab, the three ASCII separators, NEL, and Unicode's
#: line and paragraph separators.
PAGE_BREAK = "\x0c"
#: Four page breaks above the cited comment, so the skew is 4 -- off the
#: cited line, which is what turns a truthful citation into a refusal.
PAGED = (
    "import os\n"
    f"{PAGE_BREAK}\n"
    "def a():\n"
    "    return 1\n"
    f"{PAGE_BREAK}\n"
    "def b():\n"
    "    return 2\n"
    f"{PAGE_BREAK}\n"
    "def c():\n"
    "    return 3\n"
    f"{PAGE_BREAK}\n"
    "# the cited comment\n"
    "def d():\n"
    "    return 4\n"
)


class TestACitedFileIsNumberedTheWAYTHEBINDERNUMBERSIT:
    """A role cites the line number it was HANDED, so this must agree with it.

    !! `str.splitlines()` BREAKS ON ELEVEN CHARACTERS AND EIGHT ARE NOT LINE
    ENDINGS, which is why `machine/constants.text_lines` exists and why its
    docstring states that *"nothing in the reading or setting path calls
    `splitlines`"*. `flows.source.line_reader` preserves that guarantee.

    ! THE EXPECTATIONS BELOW ARE DERIVED FROM WHAT A LINE ENDING IS, by this
    file's own `line_of`/`re.split` -- not from `constants.text_lines`, and not
    from the collator. A test that split the file the same way the module does
    is how this survived: both sides counted a page break as a line and agreed.
    """

    def _write(self, tmp_path: Path) -> Path:
        p = tmp_path / "pages.py"
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(PAGED)
        return p

    def test_a_truthful_citation_at_the_real_line_resolves(self, tmp_path):
        """A role quotes a real sentence and cites the line it starts on."""
        self._write(tmp_path)
        lines = re.split(r"\r\n|\r|\n", PAGED)
        at = lines.index("# the cited comment") + 1
        mark = a_mark(
            sources=({"cite": f"pages.py:{at}", "verbatim": "# the cited comment"},)
        )
        assert source_problems("here", mark, line_reader(tmp_path, {})) == []

    def test_the_page_breaks_really_do_move_the_number(self, tmp_path):
        """The case has to be able to fail, or the test above proves nothing:
        the two splitters must actually disagree on this file."""
        lines = re.split(r"\r\n|\r|\n", PAGED)
        at = lines.index("# the cited comment") + 1
        assert PAGED.splitlines().index("# the cited comment") + 1 - at == 4

    def test_a_cite_past_the_real_end_of_the_file_is_refused(self, tmp_path):
        """The inflated count let a cite past EOF through the bound check and
        into a window of lines the file does not have."""
        self._write(tmp_path)
        # ! The file ends with a newline, so its last line is the one before
        # the trailing break -- `re.split` leaves an empty final element.
        real = len([ln for ln in re.split(r"\r\n|\r|\n", PAGED)[:-1]])
        mark = a_mark(sources=({"cite": f"pages.py:{real + 2}", "verbatim": "x"},))
        problems = source_problems("here", mark, line_reader(tmp_path, {}))
        assert problems
        assert "past the end of the file" in problems[0]

    def test_a_CRLF_file_is_numbered_the_same_as_an_LF_one(self, tmp_path):
        """A Windows checkout must resolve the same citations as a POSIX one.

        ! This passes under BOTH readers, and is kept as the statement of that
        agreement rather than as a gate: `LINE_BREAK` splits on the same three
        sequences universal-newline translation collapses.
        `flows.source.line_reader` says so at the read.
        """
        for name, text in (
            ("lf.py", "a = 1\nb = 2\nc = 3\n"),
            ("crlf.py", "a = 1\r\nb = 2\r\nc = 3\r\n"),
        ):
            p = tmp_path / name
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            mark = a_mark(sources=({"cite": f"{name}:2", "verbatim": "b = 2"},))
            assert source_problems("here", mark, line_reader(tmp_path, {})) == [], name


class TestSourceVerification:
    def test_a_well_formed_mark_is_clean(self):
        problems = source_verification(
            "here",
            _well_formed(),
            texts=(RAW_TEXT,),
            read_lines=line_reader(ROOT, {}),
        )
        assert problems == []


def _filled(overrides: dict) -> EditCopy:
    """A seeded edit_copy with `ROW`'s own slot filled in by `_entry()`, PARSED.

    Args:
        overrides: applied to the entry after `_entry()`, before it is written
            into the slot.

    ! THE PARSE IS PART OF THE FIXTURE SINCE `P42`, because it is part of the
    flow: `seed` writes the wire dict a role is handed, and every function in
    the middle takes the `EditCopy` `commands/collate.py` deserializes on the
    way back. A fixture stopping at the dict would be handing these functions a
    value production never gives them.
    """
    wire = seed(BINDER, "block-context")
    for page in wire["sheets"]:
        for entry in page["marks"]:
            if entry["address"] == ROW.address:
                entry.update({**_entry(), **overrides})
                return returned(wire)
    raise AssertionError(f"no seeded slot for {ROW.address}")


class TestVerifyReport:
    def test_a_freshly_seeded_sheet_has_nothing_to_refuse(self):
        """Every entry is still `instruction: None` and nothing else written
        -- `desk.proof.mark.untouched`, a coverage gap rather than a problem this
        step reports."""
        copy = returned(seed(BINDER, "block-context"))
        assert verify_report(copy, _texts(copy), line_reader(ROOT, {})) == []

    def test_one_filled_entry_is_checked_against_the_page(self):
        copy = _filled({})
        assert verify_report(copy, _texts(copy), line_reader(ROOT, {})) == []

    def test_a_broken_entry_is_reported_by_its_address(self):
        copy = _filled(
            {
                "claim": {
                    "false": "a paraphrase nowhere in the paragraph",
                    "true": "the corrected sentence",
                }
            }
        )
        problems = verify_report(copy, _texts(copy), line_reader(ROOT, {}))
        assert problems
        # !! THE ADDRESS IS A FIELD SINCE 2026-08-31, not a prefix on a
        # sentence -- `P25` gave this a production caller, and `Problem` exists
        # so a finding can be ROUTED. This asserts the same claim more strictly
        # than the `startswith` it replaces: the address is the whole value now,
        # not the opening of one.
        assert all(p.address == ROW.address for p in problems)
        assert all(p.role == copy.role for p in problems)

    def test_an_entry_THAT_DOES_NOT_PARSE_is_left_to_the_error_flow(self):
        """!! SUPERSEDED TWICE, AND THE DISTINCTION IT NAMED STILL HOLDS.

        It read `test_..._is_reported_not_skipped` and asserted `verify_report`
        contributed the per-mark rule check's messages -- right while this function
        had no production caller. `P25` put it in the flow beside the per-mark
        check, so a malformed mark came back TWICE with a byte-identical
        message. Then `P52` made `flows.mark_errors` the one assembler.

        ! WHAT 2026-08-29 FIXED IS NOT UNDONE. That defect was reading
        `mark.get("mark") is None`, which said the same thing about a slot
        nobody wrote in and a mark whose ruling key the code did not
        recognise -- and the second is still not silently folded into the
        first. It is reported once, and this asserts which of the two says it.
        """
        copy = _filled({"instruction": None})
        assert verify_report(copy, _texts(copy), line_reader(ROOT, {})) == []
        found = mark_errors([copy])
        assert any("instruction" in reason for one in found for reason in one.reasons)


class TestTheBaseIsThePages:
    """D10 -- the quote check reads the page, never a mark's own returned
    `raw_text`."""

    def test_verify_report_measures_the_claim_against_the_PAGE(self, tmp_path):
        """A mark whose `claim.false` is absent from the page's paragraph is
        reported even when the mark's own `raw_text` was rewritten to contain
        it -- the text is read off the page, never off the mark."""
        repo = a_small_real_tree(tmp_path)
        binder = binder_of(repo)
        wire = seed(binder, "block-context")
        entry = next(
            mark
            for sheet in wire["sheets"]
            for mark in sheet["marks"]
            if "@b" in mark["address"]
        )
        entry.update(a_correct(entry["address"], "a sentence nobody wrote"))
        entry["raw_text"] = "# a sentence nobody wrote"
        copy = returned(wire)
        assert any(
            mark.address == entry["address"]
            for sheet in copy.sheets
            for mark in sheet.marks
        )
        problems = verify_report(
            copy, _texts(copy, binder, repo), line_reader(repo, {})
        )
        assert any("is not in the paragraph" in p.message for p in problems)


class TestEachCheckCanFire:
    """T3.4: each check starts from a passing mark and is mutated to fail."""

    def test_t3_2_a_verbatim_never_written_by_the_file_is_refused(self):
        bad = a_mark(
            sources=(
                {
                    "cite": f"{CITED_FILE}:{CITED_LINE}",
                    "verbatim": "this text is not in exceptions.py",
                },
            )
        )
        problems = source_problems("here", bad, line_reader(ROOT, {}))
        assert problems

    def test_t3_3_a_paraphrase_of_the_false_clause_is_refused(self):
        bad = a_mark(
            false="a paraphrase, not the paragraph's own words",
            true="the corrected sentence",
        )
        problems = claim_verbatim_problems("here", bad, (RAW_TEXT,))
        assert problems
        assert "claim.false" in problems[0]


class TestAnAbsentAddressIsNotRefused:
    """`collator-defects` T33, `decision-log.md Process: #97`. The binder a role
    reads is filtered to the places holding prose, so the place an `add` cites
    is one it does not carry -- and whether the PAGE has that place is the
    write end's question, which opens the page. T3.1 asserted the refusal here
    until 2026-09-05; two live runs lost four `add`s to it."""

    def test_an_add_at_a_place_the_binder_lacks_passes_verify_report(self, tmp_path):
        repo = a_small_real_tree(tmp_path)
        binder = binder_of(repo)
        known = known_addresses(binder)
        # ! A REAL EMPTY PLACE, read off the page the binder was built from --
        # not an invented cue. The default binder carried none of these.
        page = next(p for p in pages_of(repo) if p.path == "mark.py")
        absent = next(
            address_for(page.path, c)
            for c in page.cues.places
            if address_for(page.path, c) not in known
        )
        wire = seed(binder, "block-context")
        # ! The cite is INSIDE this repo, so the one thing left to refuse the
        # mark is the address -- `an_add`'s default cites this checkout.
        cite = {"cite": "mark.py:1", "verbatim": line_of(repo / "mark.py", 1)}
        wire["sheets"][0]["marks"].append(
            {**an_add(absent, reads=""), "sources": [cite], "anchor": ""}
        )
        copy = returned(wire)
        problems = verify_report(
            copy, _texts(copy, binder, repo), line_reader(repo, {})
        )
        assert [p for p in problems if p.address == absent] == []


class TestProblemsAreRoutable:
    def test_a_malformed_entry_is_routed_by_its_role_and_its_address(self, tmp_path):
        """Roy, 2026-08-30: "the errors should be stacked and capable of being
        read off correctly so that each can be fixed or sent back to the role."
        A sentence cannot be routed; a role and an address can."""
        wire = seed(binder_of(a_small_real_tree(tmp_path)), "block-context")
        entry = wire["sheets"][0]["marks"][0]
        entry.update({"instruction": "correct", "claim": {}})
        copy = returned(wire)
        # A freshly seeded copy leaves every other place unruled, and those
        # are revisits too; this case is about the entry the role got wrong.
        found = [
            one for one in mark_errors([copy]) if one.address not in _unruled(copy)
        ]
        # An entry a role wrote and got wrong still counts as ruled, so it is
        # not reported as a place nobody answered.
        assert _ruled_places(copy) == 1
        assert [(one.role, one.address) for one in found] == [
            ("block-context", entry["address"])
        ]
        assert found[0].reasons, "a malformed entry names what it broke"
        assert all(reason for reason in found[0].reasons), found[0].reasons

    def test_every_broken_mark_in_a_sheet_is_reported_not_only_the_first(
        self, tmp_path
    ):
        # The sheet is whichever one carries two places: `a_small_real_tree`'s
        # `__init__.py` page sorts first and holds a single row.
        wire = seed(binder_of(a_small_real_tree(tmp_path)), "block-context")
        marks = next(s["marks"] for s in wire["sheets"] if len(s["marks"]) >= 2)
        for entry in marks[:2]:
            entry.update({"instruction": "correct", "claim": {}})
        copy = returned(wire)
        found = [
            one for one in mark_errors([copy]) if one.address not in _unruled(copy)
        ]
        assert _ruled_places(copy) == 2
        assert {one.address for one in found} == {e["address"] for e in marks[:2]}

    def test_an_entry_THAT_IS_NOT_AN_OBJECT_carries_an_empty_address(self, tmp_path):
        """The one copy-level `Problem` `problems_in` still raises on its own.

        !! IT REPLACES `test_a_copy_level_problem_carries_an_empty_address`,
        which deleted the copy's `role` -- a shape `EditCopy.deserialize` now
        refuses before this function can be called at all (`P42`). What that
        test asserted about a MISSING ROLE is
        `tests/test_containers.py::TestWhatItRefuses::
        test_an_edit_copy_with_no_role`; what it asserted about the empty
        `address` field is asserted here, over the case that survives.

        ! A BARE STRING IN `marks` IS DELIBERATELY NOT DROPPED. `Sheet.marks`
        was typed `tuple[object, ...]` so such an entry could be carried and
        refused by name rather than vanishing; since `P51` it is sorted into
        `Sheet.refused` at the parse, which serves the same end -- the role
        that wrote it is told, and the address is "" because there is none.
        !! AND IT MUST STILL BE FINDABLE, which the empty address alone does not
        make it. The parse carries `Refused.where` -- the page and the entry's
        position -- so a role has somewhere to look; see
        `tests/test_containers.py::TestAnAddressLessEntryIsStillFindable`.
        """
        wire = seed(binder_of(a_small_real_tree(tmp_path)), "block-context")
        wire["sheets"][0]["marks"][0] = "not an object"
        found = mark_errors([returned(wire)])
        assert any(
            one.address == "" and "must be an object" in reason
            for one in found
            for reason in one.reasons
        )


# ! MOVED FROM `tests/test_distribute_flow.py`, `decision-log.md Process: #54` --
# the set-level checks moved to this module with the rest of P24; these tests
# came with them. ! AND THEY MOVED AGAIN IN SPIRIT WITH `P52`: what they drove
# through `problems_in` they drive through `flows.mark_errors`, which is the one
# assembler now. The claims are unchanged.
def test_the_error_flow_reads_every_sheet_not_just_the_first():
    wire = seed(binder_of(DESK), "block-context")
    # A malformed mark on the LAST sheet -- a walker that stops at the first
    # sheet passes this file and misses it.
    wire["sheets"][-1]["marks"][0]["instruction"] = "correct"
    copy = returned(wire)
    assert _ruled_places(copy) == 1
    assert mark_errors([copy]), "a correct with no claim is refused wherever it sits"


#: !! `test_a_sheet_whose_read_from_is_the_wrong_SHAPE_is_refused` MOVED, and
#: did not go: `problems_in` no longer rules on the header, because
#: `EditCopy.deserialize` decides it and `P42` made that the only door. The six
#: values it drove -- `{"junk": 1}`, `{"root": 7}`, `{}`,
#: `"oops"`, `None`, `[]` -- are asserted against the parse in
#: `tests/test_containers.py::TestWhatItRefuses::
#: test_an_edit_copy_whose_read_from_is_the_wrong_SHAPE`, against the parse
#: that holds the rule.


def test_a_copy_carrying_a_code_concern_validates():
    """An EXPECTATION test, not an INPUT one -- the copy is a literal a
    human checked, per `decision-log.md Vocabulary: #23`. It carries no real
    mark to check, so nothing here needs a real binder."""
    wire = {
        "role": "block-context",
        # ! `read_from` IS PART OF A WELL-FORMED COPY since 2026-08-28 --
        # `seed` puts it there and `EditCopy.deserialize` rules on it, so a
        # literal that omits it is testing a copy no role can return.
        "read_from": {"root": "src/comment_review/desk"},
        "sheets": [],
        "code_concerns": [
            {"where": "src/m.py:12", "concern": "the guard admits a negative"}
        ],
    }
    copy = returned(wire)
    assert mark_errors([copy]) == []
    assert _ruled_places(copy) == 0
