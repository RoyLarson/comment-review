"""page -> compositor: what goes in comes out, wherever that can be identified.

!! THIS IS THE INSTRUMENT THAT COULD NOT FAIL, ONCE. It scored 699 of 699 on its
first run while 157 addresses were held by two paragraphs each, because it
rebuilt each file from the line positions it had just read out of that file. It
began finding things when it was made to set from the CUES instead. So a case
here is only worth having if a broken compositor would fail it.

! THE FRONT-MATTER/`b` COLLISION IS OUT OF SCOPE -- a file whose front matter is
not on line 1. It is a ruled normalisation, and a test over it would pin the
sacrifice rather than the property.
"""

import collections
import subprocess
import sys

import pytest
from conftest import REPLACEMENT, SAMPLE, build, by_cue, cue
from helpers import FORMS

from comment_review import constants, exceptions
from comment_review.results import compositor, galley
from comment_review.results.compositor import set_page


def lossless(original: str, rendered: str) -> str | None:
    """Compare supplied text for retained lines; return None if all remain."""
    if sorted(constants.text_lines(rendered)) == sorted(constants.text_lines(original)):
        return None
    was, now = (
        collections.Counter(constants.text_lines(original)),
        collections.Counter(constants.text_lines(rendered)),
    )
    missing = list((was - now).elements())[:1]
    invented = list((now - was).elements())[:1]
    if missing:
        return f"line lost: {missing[0]!r}"
    return f"line invented: {invented[0]!r}"


def identity(original: str, rendered: str) -> str | None:
    """Compare supplied strict UTF-8 bytes and report the first difference."""
    if original.encode("utf-8") == rendered.encode("utf-8"):
        return None
    was = [original[s:b] for s, _, b in constants.line_spans(original)]
    now = [rendered[s:b] for s, _, b in constants.line_spans(rendered)]
    for n, (a, b) in enumerate(zip(was, now, strict=False), 1):
        if a != b:
            return f"line {n}: was {a!r}, set {b!r}"
    return f"{len(was)} lines in, {len(now)} out"


def test_failed_page_is_reported_before_setting(tmp_path, monkeypatch):
    from helpers import round_trip

    from comment_review.reading.diagnostics import ReadFailure

    name = "broken.rs"
    message = "unterminated comment"

    path = tmp_path / name
    path.write_text("/* open", encoding="utf-8")

    def unexpected_set(page):
        raise AssertionError("failed page reached the setter")

    monkeypatch.setattr(compositor, "set_page", unexpected_set)
    result = round_trip(path)
    assert isinstance(result, ReadFailure)
    assert result.diagnostics[0].message == message


def test_unexpected_page_exception_propagates(tmp_path, monkeypatch):
    import helpers as flow

    path = tmp_path / "sample.py"
    path.write_text("value = 1\n", encoding="utf-8")

    def broken_page(*args, **kwargs):
        raise exceptions.Refused("unexpected page error")

    monkeypatch.setattr(flow, "page_of", broken_page)
    with pytest.raises(exceptions.Refused, match="unexpected page error"):
        flow.round_trip(path)


@pytest.mark.parametrize(
    "original,rendered",
    [("a\r\n", "a\n"), ("a\n", "a"), ("\ufeffa\n", "a\n"), ("a\nb\n", "b\na\n")],
)
def test_identity_compares_literal_bytes(original, rendered):
    assert identity(original, rendered) is not None


@pytest.mark.parametrize("separator", ["\u2028", "\u2029", "\x85", "\x0b", "\x0c"])
@pytest.mark.parametrize("ending", ["\r\n", "\r", "\n"])
def test_identity_reports_physical_lines_with_literal_separators(separator, ending):
    original = f"s = '{separator}'{ending}x = 1{ending}"
    rendered = f"s = '{separator}'{ending}x = 2{ending}"
    expected = {
        "\r\n": "line 2: was 'x = 1\\r\\n', set 'x = 2\\r\\n'",
        "\r": "line 2: was 'x = 1\\r', set 'x = 2\\r'",
        "\n": "line 2: was 'x = 1\\n', set 'x = 2\\n'",
    }
    assert identity(original, rendered) == expected[ending]


@pytest.mark.parametrize(
    "original,rendered,expected",
    [
        ("a\r\n", "a\n", "line 1: was 'a\\r\\n', set 'a\\n'"),
        ("a\r", "a\n", "line 1: was 'a\\r', set 'a\\n'"),
        ("a\n", "a", "line 1: was 'a\\n', set 'a'"),
        ("a\n", "a\nb\n", "1 lines in, 2 out"),
        ("", "a\n", "0 lines in, 1 out"),
    ],
)
def test_identity_retains_line_endings_in_diagnostics(original, rendered, expected):
    assert identity(original, rendered) == expected


def test_retained_lines_are_weaker_than_identity():
    assert lossless("a\r\nb\n", "b\na\n") is None
    assert lossless("a\na\n", "a\n") == "line lost: 'a'"


def test_identity_requires_strict_utf8():
    with pytest.raises(UnicodeEncodeError):
        identity("\ud800", "\ud800")


def test_identical_literal_text_passes_both_comparisons():
    text = "\ufeffa\r\nb\n"
    assert identity(text, text) is None
    assert lossless(text, text) is None


@pytest.mark.parametrize("raw", [b"", b"x = 1\r\n"])
def test_round_trip_sets_actual_empty_and_crlf_files(tmp_path, raw):
    from helpers import RoundTrip, classify, round_trip

    path = tmp_path / "sample.py"
    path.write_bytes(raw)
    result = round_trip(path)
    assert isinstance(result, RoundTrip)
    assert classify(result) == ("identical", None)


def test_round_trip_acquires_admits_and_sets_once(tmp_path, monkeypatch):
    import helpers as flow

    path = tmp_path / "sample.py"
    path.write_bytes(b"x = 1\r\n")
    calls = []
    for name, module in [
        ("source_of", flow),
        ("page_of", flow),
        ("set_page", compositor),
    ]:
        original = getattr(module, name)

        def counted(*args, _name=name, _original=original, **kwargs):
            calls.append(_name)
            return _original(*args, **kwargs)

        monkeypatch.setattr(module, name, counted)
    flow.round_trip(path)
    assert calls == ["source_of", "page_of", "set_page"]


def test_rendering_refusal_retains_context(tmp_path, monkeypatch):
    from helpers import round_trip

    from comment_review.flows.read_diagnostics import LocatedReadFailure, format_failure

    path = tmp_path / "sample.py"
    path.write_bytes(b"x = 1\r\n")

    def refused(page):
        raise exceptions.Refused("cannot set these places")

    monkeypatch.setattr(compositor, "set_page", refused)
    result = round_trip(path)
    assert isinstance(result, LocatedReadFailure)
    assert result.text == "x = 1\r\n"
    assert result.path == path.as_posix()
    assert result.language == "python"
    assert result.diagnostics[0].span is None
    assert "place/unsupported-placement" in format_failure(result, path=path.as_posix())


def test_read_failure_reports_retained_location(tmp_path):
    from helpers import round_trip

    from comment_review.flows.read_diagnostics import format_failure
    from comment_review.reading.diagnostics import ReadFailure

    name = "sample.rs"
    raw = b"const X: i32 = 1;\r\n/* open"

    path = tmp_path / name
    path.write_bytes(raw)
    result = round_trip(path)
    assert isinstance(result, ReadFailure)
    output = format_failure(result, path=path.as_posix())
    assert "lex/unterminated-comment" in output
    assert "line 2, one-based; column 0, zero-based" in output


def test_python_bom_is_preserved_exactly(tmp_path):
    from helpers import RoundTrip, classify, round_trip

    path = tmp_path / "sample.py"
    original = b"\xef\xbb\xbfx = 1\n"
    path.write_bytes(original)
    result = round_trip(path)
    assert isinstance(result, RoundTrip)
    assert result.original.encode("utf-8") == original
    assert result.rendered.encode("utf-8") == original
    assert classify(result) == ("identical", None)
    assert path.read_bytes() == original


def test_mixed_endings_without_git_conversion_are_refused(tmp_path):
    from helpers import round_trip

    from comment_review.flows.read_diagnostics import format_failure
    from comment_review.reading.diagnostics import ReadFailure

    path = tmp_path / "sample.py"
    path.write_bytes(b"x = 1\r\ny = 2\n")
    result = round_trip(path)
    assert isinstance(result, ReadFailure)
    assert result.diagnostics[0].code == "mixed-line-endings"
    assert "decode/mixed-line-endings" in format_failure(result, path=path.as_posix())


@pytest.mark.parametrize(
    ("autocrlf", "attrs", "expected"),
    [
        ("true", None, b"x = 1\r\ny = 2\r\n"),
        ("false", "* eol=lf\n", b"x = 1\ny = 2\n"),
    ],
    ids=["autocrlf-true", "attr-eol-lf"],
)
def test_mixed_endings_in_git_repo_follow_checkout_ending(
    tmp_path, autocrlf, attrs, expected
):
    from helpers import RoundTrip, classify, git_in, round_trip

    git_in(tmp_path, "init", "-q")
    git_in(tmp_path, "config", "core.autocrlf", autocrlf)
    if attrs is not None:
        (tmp_path / ".gitattributes").write_text(attrs, encoding="utf-8")
    path = tmp_path / "sample.py"
    path.write_bytes(b"x = 1\r\ny = 2\n")
    result = round_trip(path)
    assert isinstance(result, RoundTrip)
    assert result.rendered.encode("utf-8") == expected
    status, _detail = classify(result)
    assert status == "moved"


#: Every addressed place on the sample, and the subset holding prose. Discovered
#: from the page rather than listed, so a change to the walk is visible here as
#: a change in how many cases run.
ALL_CUES = list(by_cue(build(SAMPLE)))
FILLED_CUES = [
    c for c, b in by_cue(build(SAMPLE)).items() if any(x.strip() for x in b.raw_lines)
]

FORM_CASES = pytest.mark.parametrize(
    ("name", "text"),
    [
        pytest.param(
            n,
            t,
            id=k,
        )
        for k, (n, t) in FORMS.items()
    ],
)


@FORM_CASES
def test_what_goes_in_comes_out(name, text):
    """The identity. Every other property here is a way of narrowing WHY this
    might fail; this is the property itself."""
    assert set_page(build(text, name)) == text


@FORM_CASES
def test_setting_twice_changes_nothing_further(name, text):
    """Idempotence. A normalisation that happened on the first pass and again
    on the second would mean the output is not a fixed point -- so a file
    edited twice would drift without any edit saying so."""
    once = set_page(build(text, name))
    assert set_page(build(once, name)) == once


@FORM_CASES
def test_the_line_ending_is_the_FILE_S(name, text):
    """Nothing a paragraph says can state whether the file used CRLF, so a
    compositor that guessed would rewrite every line of a Windows checkout."""
    out = set_page(build(text, name))
    if "\r\n" in text:
        assert "\r\n" in out
        assert "\n" not in out.replace("\r\n", "")
    else:
        assert "\r" not in out


@FORM_CASES
def test_the_trailing_newline_is_the_FILE_S(name, text):
    """The reader drops it, so no paragraph can state it. A file that ended in
    one is set with one; a file that did not is not."""
    assert set_page(build(text, name)).endswith("\n") == text.endswith("\n")


@pytest.mark.parametrize(
    ("name", "code", "marker"),
    [
        ("m.rs", "const X: i32 = 1;", "//"),
        ("m.py", "x = 1", "#"),
    ],
    ids=["rs", "py"],
)
@pytest.mark.parametrize(
    ("text", "where", "replacement", "expected"),
    [
        ("{code}", "a0", "{m} a\n\n", "{m} a\n\n{code}"),
        ("{code}\n{m} b", "f1", "{m} b\n\n", "{code}\n{m} b\n\n"),
        ("{code}\n{m} b", "f1", "{m} b\n\n\n", "{code}\n{m} b\n\n\n"),
        ("{code}\n{m} b", "f1", "{m} b\n{m} c", "{code}\n{m} b\n{m} c"),
    ],
    ids=["above-code", "file-ends-in-it", "two-blanks", "no-blank"],
)
def test_a_trailing_blank_stands_in_a_file_with_no_final_newline(
    text, where, replacement, expected, name, code, marker
):
    text = text.format(code=code, m=marker)
    replacement = replacement.format(m=marker)
    expected = expected.format(code=code, m=marker)
    page = build(text, name)
    galley.reset(page, {where: replacement})
    assert set_page(page) == expected


@FORM_CASES
def test_no_line_is_invented_or_lost(name, text):
    """A weaker check than the identity, and it isolates the failure: a
    mismatch here is a COUNT problem rather than a content one."""
    assert len(set_page(build(text, name)).splitlines()) == len(text.splitlines())


@pytest.mark.parametrize(
    ("name", "text", "expected"),
    [
        (
            "m.rs",
            "// a\nconst X: i32 = 1;\n\n// b\n// c\nconst Y: i32 = 2; // d\n",
            {"b1": (4, 5), "c1": (6, 6)},
        ),
        ("m.rs", "/* f\n */\nconst X: i32 = 1;\n", {"f0": (1, 2)}),
        ("m.rs", "", {}),
    ],
    ids=[
        "rs-gap-and-margin",
        "rs-matter",
        "rs-empty",
    ],
)
def test_spans_name_the_lines_each_place_is_set_on(name, text, expected):
    page = build(text, name)
    spans = compositor.spans(page)
    assert {c: spans[c] for c in expected} == expected
    lines = text.splitlines()
    for first, last in spans.values():
        assert 1 <= first <= last <= len(lines)
    assert set_page(page) == text


def test_spans_follow_a_place_that_grew():
    name = "m.rs"
    text = "fn w() {}\n// a\nfn x() {}\n// b\nfn y() {}\n"
    page = build(text, name)
    gaps = [c for c, b in by_cue(page).items() if b.raw_lines == ["// a"]]
    below = [c for c, b in by_cue(page).items() if b.raw_lines == ["// b"]]
    assert compositor.spans(page)[below[0]] == (4, 4)
    galley.reset(page, {gaps[0]: "// a\n// more"})
    assert compositor.spans(page)[below[0]] == (5, 5)


class TestLineEndings:
    def test_set_page_uses_page_newline_not_page_text(self):
        lf_page = build("x = 1\ny = 2\n")
        lf_page.newline = "\r\n"
        assert set_page(lf_page) == "x = 1\r\ny = 2\r\n"

        crlf_page = build("x = 1\r\ny = 2\r\n")
        crlf_page.newline = "\n"
        assert set_page(crlf_page) == "x = 1\ny = 2\n"

    def test_an_explicit_ending_overrides_the_page(self):
        page = build("x = 1\ny = 2\n")
        assert "\r\n" in set_page(page, newline="\r\n")

    @pytest.mark.parametrize(
        ("operation", "source", "edits"),
        [
            ("drop", "def f():\r\n    # note\r\n    return 1\r\n", {"b1": None}),
            (
                "move",
                "def f():\r\n    # first\r\n    return 1\r\n\r\n# second\r\nx = 2\r\n",
                {"b1": None, "b2": "# second\n# first"},
            ),
            (
                "patch",
                "def f():\r\n    # old\r\n    return 1\r\n",
                {"b1": "    # line one\n    # line two"},
            ),
            (
                "docstring",
                'def f(): """old"""; return 1\r\n',
                {"a1": '    """Summary.\n\n    Detail.\n    """'},
            ),
        ],
        ids=["drop", "move", "patch", "docstring"],
    )
    def test_crlf_page_sets_back_crlf_on_edits(
        self, tmp_path, operation, source, edits
    ):
        from comment_review.binder.page import Page
        from comment_review.flows.page_for import page_of

        path = tmp_path / f"{operation}.py"
        path.write_bytes(source.encode("utf-8"))
        page = page_of(path)
        assert isinstance(page, Page)
        assert page.newline == "\r\n"
        assert galley.reset(page, edits) == []
        rendered = set_page(page)
        assert "\r\n" in rendered
        assert "\n" not in rendered.replace("\r\n", "")


class TestAPageThatWasNeverBuilt:
    def test_text_with_no_places_is_REFUSED_not_emptied(self):
        """MEASURED 2026-08-21 on a real file the floor interpreter cannot
        parse: 884 lines in, 0 characters out, silently. `draft()` writes what
        this returns, and an empty draft approved by anyone not reading the
        diff is a deleted file."""
        page = build("x = 1\n")
        page.cues.reading.clear()
        with pytest.raises(exceptions.Refused):
            set_page(page)

    def test_an_EMPTY_file_is_empty_text_and_not_a_refusal(self):
        """The one case where no places is the right answer."""
        assert set_page(build("")) == ""


class TestAnEditedPageStillComposes:
    """The write path end to end: read, change, set -- then read the result and
    confirm the change is where it was put."""

    @pytest.mark.parametrize("cue", FILLED_CUES)
    def test_the_composed_file_re_reads_with_the_text_AT_ITS_CUE(self, sample, cue):
        """! `any` OVER THE PAGE WAS THE ASSERTION UNTIL 2026-08-25, so text
        landing at the WRONG cue passed. The cue is the whole claim.

        !! AND IT RAN ON ONE CUE UNTIL 2026-08-26 -- `next(...)` over the filled
        `b` places, so ONE of the sample's fourteen was ever set back. Roy asked
        for every cue position; a case that picks a representative can pick past
        the one that is broken.
        """
        from comment_review.results.galley import reset

        # !! THE INDENT IS THE PLACE'S, NOT THE SERIES'. One literal for the
        # whole `a` series re-reads as a syntax error wherever it guesses wrong:
        # measured 2026-08-26, the four-space `REPLACEMENT["a"]` put at `a0`
        # made the composed file unparseable and EVERY cue disappeared. A module
        # docstring sits at column 0 and a method's at four or eight. ! The same
        # fact an alteration has to carry --
        # `TODO/a-alteration-carries-its-own-indentation.md`.
        first = by_cue(sample)[cue].raw_lines[0]
        pad = first[: len(first) - len(first.lstrip())]
        new = pad + REPLACEMENT["a"].lstrip() if cue[0] == "a" else REPLACEMENT[cue[0]]

        reset(sample, {cue: new})
        again = by_cue(build(set_page(sample)))
        assert cue in again
        assert any("REPLACED" in line for line in again[cue].raw_lines)

    @pytest.mark.parametrize("cue", ALL_CUES)
    def test_an_edited_page_is_still_a_fixed_point(self, sample, cue):
        """Set, read back, set again -- the second pass must change nothing,
        whichever place was emptied."""
        from comment_review.results.galley import reset

        reset(sample, {cue: None})
        out = set_page(sample)
        assert set_page(build(out)) == out

    def test_the_sample_itself_round_trips_before_any_edit(self):
        assert set_page(build(SAMPLE)) == SAMPLE

    def test_a_vacated_place_loses_its_leading(self, sample):
        """`Addressing: #22` -- the compositor derives a fence from the
        place's kind, so a place a `drop` vacated does not stand over
        whatever follows it. `a0` is the sample's one FILLED place whose
        edge owns a leading (`page.leading == {"a0": "d0", "c1": "d1"}`).
        """
        from comment_review.results.galley import reset

        reset(sample, {"a0": None})
        out = set_page(sample)
        assert "#!/usr/bin/env python\n# note\n" in out
        assert '"""Doc."""' not in out

    def test_a_vacated_gap_loses_its_leading(self):
        """The same rule at a `b`, on a page with no `a` at all, so a rule
        that fired only at `a0` fails here. `b1` owns the blank below it
        (`page.leading == {"c0": "d0", "b1": "d1"}`); dropped, the two
        statements keep the one blank `c0` owns, not both."""
        from comment_review.results.galley import reset

        page = build("x = 1\n\n# note\n\ny = 2\n")
        reset(page, {"b1": None})
        assert set_page(page) == "x = 1\n\ny = 2\n"

    def test_a_dropped_c_does_not_lose_the_blank_below_its_code(self, sample):
        """A `c` sets its line of code whether or not anything sits beside
        it, so dropping the comment on it vacates nothing the code did not
        already occupy -- `c1` keeps its owned leading (`d1`)."""
        from comment_review.results.galley import reset

        reset(sample, {"c1": None})
        out = set_page(sample)
        assert "return x + 1\n\n\ndef g(y):" in out


class TestAWrappedTrailingCommentIsONEPlace:
    """!! THE SHAPE THAT SETTLED `original_column` -- `decision-log.md Process:
    #69`. Roy, 2026-08-31: those fields *"don't have a way to identify how to
    build or use a wrapped trailing comment. The Series/Cue system handles that
    case piece-of-cake."*

        const X: i32 = 1; /* this comment
              wraps onto a second line
              and a third */

    ! IT WAS IN NO TEST IN THIS SUITE UNTIL 2026-08-31. Every block-comment case
    above puts the comment on its OWN line, and the one fixture holding code
    before an opener (`tests/test_proof_setter.py`) never reaches `page_for` --
    it is a fingerprint input for an UNPROVABLE file. So the field's own
    justifying case was untested, which is why nothing could notice it had
    stopped being needed.
    """

    NAME = "m.rs"
    TEXT = (
        "const X: i32 = 1; /* this comment\n"
        "              wraps onto a second line\n"
        "              and a third */\n"
        "const Y: i32 = 2;\n"
    )

    def test_the_whole_run_is_ONE_c_place(self):
        """The cue names the place; how many lines it spans is the place's own
        business. A per-line field would have to say something about each."""
        page = build(self.TEXT, self.NAME)
        trailing = [b for b in page if b.kind == "trailing-comment"]
        assert len(trailing) == 1
        (place,) = trailing
        assert by_cue(page)[cue(place)] is place
        assert cue(place).startswith("c")
        assert len(place.raw_lines) == 3

    def test_the_lines_after_the_first_own_themselves_WHOLE(self):
        """What a single column cannot express: line 1 begins after code, and
        lines 2..N are entire lines of the file."""
        (place,) = [
            b for b in build(self.TEXT, self.NAME) if b.kind == "trailing-comment"
        ]
        lines = self.TEXT.split("\n")
        assert place.raw_lines[0] != lines[0]
        assert place.raw_lines[0] in lines[0]
        assert place.raw_lines[1:] == lines[1:3]

    def test_the_SETTER_reconstructs_it_from_the_place_alone(self):
        """! THE NECESSITY TEST, and it can fail: break the place's own lines
        and the identity goes. What it proves is that the setter needs the
        place and its lines, and nothing about where the first one started."""
        assert set_page(build(self.TEXT, self.NAME)) == self.TEXT

        broken = build(self.TEXT, self.NAME)
        (place,) = [b for b in broken if b.kind == "trailing-comment"]
        place.raw_lines = place.raw_lines[:1]
        assert set_page(broken) != self.TEXT


SHARED_LINES = pytest.mark.parametrize(
    ("shared", "broken"),
    [
        ('def fn(): "doc"; y = 42\n', 'def fn():\n    "doc"\n    y = 42\n'),
        ('def fn(): "doc"\n', 'def fn():\n    "doc"\n'),
        (
            'class C:\n  def m(self): "doc"; y = 42  # note\n',
            'class C:\n  def m(self):\n    "doc"\n    y = 42  # note\n',
        ),
        ('def f():\n\t"""Doc."""; y = 42\n', 'def f():\n\t"""Doc."""\n\ty = 42\n'),
        ('"""Mod."""; y = 42\n', '"""Mod."""\ny = 42\n'),
        (
            'def f():\r\n    """Doc.""" ; y = 42\r\n',
            'def f():\r\n    """Doc."""\r\n    y = 42\r\n',
        ),
    ],
)


class TestADocstringSharingItsLineIsSetBroken:
    """The read breaks the line, so the page sets the broken source."""

    @SHARED_LINES
    def test_the_unedited_page_sets_the_broken_source(self, shared, broken):
        assert set_page(build(shared)) == broken

    @SHARED_LINES
    def test_a_docstring_grown_to_a_template_keeps_every_other_place(
        self, shared, broken
    ):
        from comment_review.results.galley import reset

        page = build(shared)
        doc = next(b for b in page if b.kind == "docstring")
        first = doc.raw_lines[0]
        pad = first[: len(first) - len(first.lstrip())]
        template = f'{pad}"""Summary.\n\n{pad}Returns:\n{pad}    A value.\n{pad}"""'
        assert reset(page, {cue(doc): template}) == []
        out = set_page(page)
        compile(out, "m.py", "exec")
        again = build(out)
        assert {cue(b) for b in again} == {cue(b) for b in build(broken)}
        assert by_cue(again)[cue(doc)].text == "Summary. Returns: A value."
        assert [
            (b.address, b.raw_text, b.anchor) for b in again if b.kind != "docstring"
        ] == [
            (b.address, b.raw_text, b.anchor)
            for b in build(broken)
            if b.kind != "docstring"
        ]


def test_a_docstring_continued_by_a_backslash_is_set_back_with_its_continuation():
    from comment_review.results.galley import reset

    page = build('def f():\n    """D.""" \\\n    \n    return 1\n')
    doc = next(b for b in page if b.kind == "docstring")
    assert reset(page, {cue(doc): '    """New doc.""" \\'}) == []
    out = set_page(page)
    assert out == 'def f():\n    """New doc.""" \\\n    \n    return 1\n'
    compile(out, "m.py", "exec")


@pytest.mark.parametrize(
    ("place", "prose", "expected"),
    [
        (
            "f0",
            "#!/usr/bin/env node\n// Licence.",
            "#!/usr/bin/env node\n// Licence.\n{code}\n",
        ),
        (
            "a0",
            "/** Module. */",
            "#!/usr/bin/env node\n/** Module. */\n{code}\n",
        ),
    ],
    ids=["f0", "a0"],
)
def test_filling_the_head_of_a_shebang_file_keeps_the_shebang_on_line_one(
    place, prose, expected
):
    from comment_review.results.galley import reset

    name = "m.rs"
    code = "fn main() {}"

    page = build(f"#!/usr/bin/env node\n{code}\n", name)
    assert reset(page, {place: prose}) == []
    assert set_page(page) == expected.format(code=code)


@pytest.mark.parametrize(
    ("name", "text", "places", "expected"),
    [
        (
            "m.py",
            "x = 1\n",
            {"f0": "# licence", "a0": '"""Doc."""'},
            '# licence\n"""Doc."""\nx = 1\n',
        ),
        ("m.rs", "// licence\n", {"a0": "/** Doc. */"}, "// licence\n/** Doc. */\n"),
        (
            "m.rs",
            "const X: i32 = 1;\n",
            {"f0": "// licence", "a0": "/** Doc. */"},
            "// licence\n/** Doc. */\nconst X: i32 = 1;\n",
        ),
        (
            "m.rs",
            "#!/usr/bin/env run\nconst X: i32 = 1;\n",
            {"f0": "#!/usr/bin/env run\n// licence", "a0": "/** Doc. */"},
            "#!/usr/bin/env run\n// licence\n/** Doc. */\nconst X: i32 = 1;\n",
        ),
    ],
    ids=[
        "python",
        "rs-matter-only",
        "rs-code-only",
        "rs-shebang",
    ],
)
def test_the_head_places_are_filled_and_set_back_in_reading_order(
    name, text, places, expected
):
    # f0 then a0, each set where it was filled. That the written text is read
    # back at the same places is the page's, in `tests/test_page_for.py`.
    from comment_review.results.galley import reset

    page = build(text, name)
    assert reset(page, places) == []
    assert set_page(page) == expected


@pytest.mark.parametrize("ending", ["\n", "\r\n"])
@pytest.mark.parametrize(
    ("text", "places"),
    [
        ('x=f"{value # note\n}"; after()\n', ("c0",)),
        ('x=f"""{\n    # note\n    value\n}"""; after()\n', ("b1",)),
        ('x=f"""{value # first\n\n    # second\n}"""; after()\n', ("c0", "b1")),
        ('x=f"""{\n    # first\n\n    # second\n    value\n}"""; after()\n', ("b1",)),
        ('x=f"""{f\'{\n    # note\n    value\n}\'}"""; after()\n', ("b1",)),
        ('x=f"{before}{value # note\n}{after}"; work()\n', ("c0",)),
        ('x=f"{value:{width # note\n}}"; work()\n', ("c0",)),
        ('x=f"{value # note } f\' x\n}"; after()\n', ("c0",)),
    ],
)
def test_a_comment_inside_an_expression_is_set_and_edited_around_the_expression(
    ending, text, places
):
    from comment_review.results.galley import reset

    text = text.replace("\n", ending)
    assert set_page(build(text)) == text
    for place in places:
        own = ending.join(by_cue(build(text))[place].raw_lines) + ending
        start = text.index(own)
        end = start + len(own)
        replacement = own.replace("# note", "# edited").replace("# first", "# edited")
        replacement += "    # added" + ending
        page = build(text)
        assert reset(page, {place: replacement}) == []
        assert set_page(page) == text[:start] + replacement + text[end:]
        page = build(text)
        assert reset(page, {place: None}) == []
        vacated = ending if place.startswith("c") else ""
        assert set_page(page) == text[:start] + vacated + text[end:]


MARK = "\ufeff"


@pytest.mark.parametrize(
    ("name", "code", "added"),
    [
        ("a.rs", "fn f() {}", "// added"),
        ("a.py", "x = 1", "# added"),
    ],
    ids=["rs", "py"],
)
@pytest.mark.parametrize("cue", ["f0", "a0", "b0"])
def test_a_head_add_sets_the_mark_first(cue, name, code, added):
    from comment_review.results.galley import reset

    page = build(f"{MARK}{code}\n", name)
    assert reset(page, {cue: added}) == []
    text = set_page(page)
    assert text.startswith(MARK)
    assert text.count(MARK) == 1


def test_a_dropped_first_paragraph_keeps_the_mark():
    from comment_review.results.galley import reset

    name = "a.rs"
    code = "const X: i32 = 1;"

    page = build(f"{MARK}// c\n{code}\n", name)
    assert reset(page, {"f0": None}) == []
    assert set_page(page) == f"{MARK}{code}\n"


def test_a_mark_inside_a_later_string_stays():
    from comment_review.results.galley import reset

    name = "a.rs"
    text = MARK + 'const X: i32 = 1;\nconst S: &str = "' + MARK + '";\n'

    page = build(text, name)
    assert reset(page, {"f0": "// added"}) == []
    out = set_page(page)
    assert out.startswith(MARK + "// added")
    assert out.count(MARK) == 2


def test_a_patched_head_does_not_edit_a_later_paragraph_holding_a_mark():
    from comment_review.results.galley import reset

    name = "a.rs"
    x = "const X: i32 = 1;"
    y = "const Y: i32 = 2;"

    text = f"{MARK}// c\n{x}\n/* one\n{MARK}two */\n{y}\n"
    page = build(text, name)
    assert reset(page, {"f0": "// patched"}) == []
    assert set_page(page) == text.replace("// c", "// patched")


def test_an_emptied_marked_file_is_the_mark_alone():
    from comment_review.results.galley import reset

    name = "a.rs"

    page = build(MARK + "// c\n", name)
    assert reset(page, {"f0": None}) == []
    assert set_page(page) == MARK


@pytest.mark.parametrize(
    ("text", "name"),
    [
        (MARK + "// c\n" + MARK + "// d\nfn f() {}\n", "a.rs"),
        (MARK + "// c\n" + MARK + "const X: i32 = 1;\n", "a.rs"),
        (MARK + "\n" + MARK + "const X: i32 = 1;\n", "a.rs"),
        (MARK + "// c\n" + MARK + "\nconst X: i32 = 1;\n", "a.rs"),
        (MARK + "\n" + MARK + "\nconst X: i32 = 1;\n", "a.rs"),
        (MARK + "/* c */\n" + MARK + "\nconst X: i32 = 1;\n", "a.rs"),
        (MARK + "# c\n" + MARK + "x=1\n", "a.py"),
        (MARK + "# c\n" + MARK + "#\nx=1\n", "a.py"),
    ],
)
def test_a_mark_opening_a_later_code_line_stays(text, name):
    assert set_page(build(text, name)) == text


@pytest.mark.parametrize(
    ("text", "cue", "expected"),
    [
        ('def g(): """d."""\nx = 1\n', "a1", 'def g():\n    """d."""\nx = 1\n'),
        (
            'class C:\n    def g(self): """d."""\n',
            "a2",
            'class C:\n    def g(self):\n        """d."""\n',
        ),
    ],
    ids=["function", "method"],
)
def test_a_same_line_docstring_is_set_on_its_own_line_below_the_declaration(
    text, cue, expected
):
    """The one shape the identity above does not hold for, by design: the
    docstring is the declaration's `a` place and is set below it, indented."""
    page = build(text, "m.py")
    doc = [line for line in expected.splitlines() if '"""' in line]
    assert by_cue(page)[cue].raw_lines == doc
    assert set_page(page) == expected
    assert set_page(build(expected, "m.py")) == expected


def _set_after(text, edits):
    page = build(text, "m.py")
    assert galley.reset(page, edits) == []
    return set_page(page)


def test_an_add_and_drop_at_b0_returns_the_file_it_started_from():
    """The blank an added `b0` takes above it goes when the `b0` goes, so
    cycling the two grows nothing at the head of the file."""
    added = _set_after("x = 1\n", {"b0": "# c"})
    assert added == "\n# c\nx = 1\n"
    assert _set_after(added, {"b0": None}) == "x = 1\n"


def test_a_comment_added_under_a_header_then_a_blank_keeps_one_blank():
    """The blank below `class A:` is looked up at an empty `a` before the
    added `b1`, and it is the leading the added comment needs."""
    out = _set_after("class A:\n\n    x = 1\n", {"b1": "    # added"})
    assert out == "class A:\n\n    # added\n    x = 1\n"
    assert by_cue(build(out, "m.py"))["b1"].raw_lines == ["    # added"]


def test_dropping_the_back_matter_drops_the_blank_run_above_it():
    assert _set_after("x = 1\n\n# back\n", {"f1": None}) == "x = 1\n"


def test_a_b0_added_under_matter_in_a_file_with_no_code_reads_back_at_b0():
    """With no code, the added `b0` is set with a blank above it, which keeps it
    out of the front matter, and a blank below it, which keeps it out of the back."""
    out = _set_after("# licence\n", {"b0": "# added"})
    assert out == "# licence\n\n# added\n\n"
    assert by_cue(build(out, "m.py"))["b0"].raw_lines == ["# added"]


def test_an_add_to_an_empty_file_ends_with_a_line_break():
    """`decision-log.md Process: #376`."""
    out = _set_after("", {"a0": '"""Doc."""'})
    assert out == '"""Doc."""\n'
    assert by_cue(build(out, "m.py"))["a0"].raw_lines == ['"""Doc."""']


def test_adding_b1_in_function_body_omits_leading_blank_and_passes_ruff():
    source = "def f(x):\n    y = x + 1\n    return y\n"
    out = _set_after(source, {"b1": "    # explain y"})
    assert out == "def f(x):\n    # explain y\n    y = x + 1\n    return y\n"
    assert by_cue(build(out, "m.py"))["b1"].raw_lines == ["    # explain y"]
    check = subprocess.run(
        [sys.executable, "-m", "ruff", "format", "--check", "--stdin-filename", "m.py"],
        input=out,
        text=True,
        capture_output=True,
        check=False,
    )
    assert check.returncode == 0, check.stderr or check.stdout


def test_adding_b1_between_statements_omits_leading_blank():
    out = _set_after("x = 1\ny = 2\n", {"b1": "# between"})
    assert out == "x = 1\n# between\ny = 2\n"
    assert by_cue(build(out, "m.py"))["b1"].raw_lines == ["# between"]


@pytest.mark.parametrize(
    ("source", "expected", "front_matter"),
    [
        ("x = 1\n", "\n# head\nx = 1\n", None),
        ("# licence\nx = 1\n", "# licence\n\n# head\nx = 1\n", ["# licence"]),
        ("# licence\n", "# licence\n\n# head\n\n", ["# licence"]),
    ],
    ids=["empty-head", "under-front-matter", "codeless-under-matter"],
)
def test_adding_b0_keeps_head_of_file_front_matter_boundary(
    source, expected, front_matter
):
    out = _set_after(source, {"b0": "# head"})
    assert out == expected
    reread = by_cue(build(out, "m.py"))
    assert reread["b0"].raw_lines == ["# head"]
    if front_matter is not None:
        assert reread["f0"].raw_lines == front_matter


def test_adding_b0_after_module_docstring_omits_leading_blank():
    out = _set_after('"""M."""\nx = 1\n', {"b0": "# head"})
    assert out == '"""M."""\n# head\nx = 1\n'
    assert by_cue(build(out, "m.py"))["b0"].raw_lines == ["# head"]
