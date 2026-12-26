"""Addresser contracts: missing anchor sentinel and carriage-return refusal."""

import pytest
from conftest import build
from helpers import binder_of, run_command_streams
from test_compositor import lossless

from comment_review.binder.binder import bind
from comment_review.commands import addresses
from comment_review.desk.proof.mark import read_mark
from comment_review.flows.distribute import seed
from comment_review.flows.fill import fill
from comment_review.flows.verify import _unresolved
from comment_review.reading.addresser import NO_ANCHOR, cue, cue_of, folded, unflatten
from comment_review.reading.source import CodeLine


class TestAnchorNumMiss:
    def test_missing_cue_returns_no_anchor_not_module_index(self):
        cues = cue([CodeLine(1, "x = 1", None)])
        assert NO_ANCHOR != 0
        assert cues.anchor_num("a0") == 0
        assert cues.anchor_num("f0") == 0
        assert cues.anchor_num("bogus") == NO_ANCHOR
        assert cues.anchor_num("z0") == NO_ANCHOR
        assert cues.anchor_num("") == NO_ANCHOR

    def test_anchor_line_returns_none_for_missing_cue_even_if_trigger_zero_is_int(self):
        cues = cue([CodeLine(1, "x = 1", None)])
        cues.triggers[0] = 99
        assert cues.anchor_line("bogus") is None

    def test_gap_bounds_returns_zero_pair_for_missing_gap_cue(self):
        cues = cue([CodeLine(1, "x = 1", None)])
        assert cues.gap_bounds("b99") == (0, 0)

    def test_leading_paragraph_carries_no_anchor(self):
        page = build("x = 1\n\ny = 2\n", "m.py")
        leading = [p for p in page.paragraphs if not p.address]
        assert leading
        assert all(p.anchor_num == NO_ANCHOR for p in leading)


class TestCarriageReturnAddressRefusal:
    @pytest.mark.parametrize(
        "address",
        ["m.py@b1\r", "m\r.py@b1", "\rm.py@b1"],
    )
    def test_cue_of_refuses_carriage_return(self, address):
        assert cue_of(address) == ("", "")

    def test_addresses_resolve_refuses_carriage_return_by_name(
        self, monkeypatch, capsys, tmp_path
    ):
        (tmp_path / "m.py").write_text("x = 1\n", encoding="utf-8", newline="")
        got = run_command_streams(
            monkeypatch,
            capsys,
            addresses,
            "resolve",
            "m.py@c0\r",
            "--repo",
            str(tmp_path),
        )
        assert got.code == 2
        assert got.out == ""
        assert "carriage return" in got.err

    def test_mark_read_refuses_carriage_return_address_by_name(self):
        mark, why = read_mark(
            "slot",
            {
                "address": "m.py@b1\r",
                "anchor": "x = 1",
                "raw_text": "# note",
                "instruction": "clean",
                "claim": {},
                "reason": "",
                "sources": [{"cite": "m.py:1", "verbatim": "x = 1"}],
            },
        )
        assert mark is None
        assert any("carriage return" in line for line in why)

    def test_mark_read_refuses_carriage_return_in_substantive_address_by_name(self):
        mark, why = read_mark(
            "slot",
            {
                "address": "m.py@b1\r",
                "anchor": "x = 1",
                "raw_text": "# note",
                "instruction": "drop",
                "claim": {"drop": "note"},
                "reason": "unneeded",
                "sources": [{"cite": "m.py:1", "verbatim": "x = 1"}],
                "change": "",
            },
        )
        assert mark is None
        assert any("carriage return" in line for line in why)

    def test_move_destination_refuses_carriage_return_by_name(self):
        mark, why = read_mark(
            "m.py@b1",
            {
                "address": "m.py@b1",
                "anchor": "x = 1",
                "raw_text": "# note",
                "instruction": "move",
                "claim": {"from": "m.py@b1", "to": "m.py@b1\r"},
                "reason": "move elsewhere",
                "sources": [{"cite": "m.py:1", "verbatim": "x = 1"}],
                "change": "note",
            },
        )
        assert mark is None
        assert any("carriage return" in line for line in why)

    def test_verify_unresolved_refuses_carriage_return_by_name(self, tmp_path):
        (tmp_path / "m.py").write_text("x = 1\n", encoding="utf-8", newline="")
        reason = _unresolved("m.py@c0\r", ["m.py"], tmp_path, {}, {})
        assert "carriage return" in reason

    def test_fill_refuses_carriage_return_address_by_name(self, tmp_path):
        (tmp_path / "m.py").write_text("# note\nx = 1\n", encoding="utf-8", newline="")
        copy = seed(binder_of(tmp_path), "block-context")
        placed, why = fill(
            copy,
            {"address": "m.py@b0\r", "instruction": "clean"},
            tmp_path,
        )
        assert placed is None
        assert any("carriage return" in line for line in why)

    def test_clean_mark_on_normal_address_still_has_no_cr_error(self):
        mark, why = read_mark(
            "m.py@c0",
            {
                "address": "m.py@c0",
                "anchor": "x = 1",
                "raw_text": "# note",
                "instruction": "clean",
                "claim": {},
                "reason": "",
                "sources": [{"cite": "m.py:1", "verbatim": "x = 1"}],
            },
        )
        assert mark is not None and why == []


class TestCommentsAroundDocstringShareOneGap:
    @pytest.mark.parametrize(
        "source",
        [
            'def f():\n    # one\n    """Doc."""\n    # two\n    return 1\n',
            'def f():\n    # one\n\n    """Doc."""\n\n    # two\n    return 1\n',
            'def f():\n    # one\n\n    """Doc."""\n\n    # two\n\n    return 1\n',
            '\n# one\n"""Doc."""\n# two\nx = 1\n',
            '# one\n"""Doc."""\n# two\n',
        ],
    )
    def test_comments_around_docstring_gather_and_round_trip_losslessly(self, source):
        from comment_review.results import compositor

        page = build(source, "m.py")
        rendered = compositor.set_page(page)
        assert lossless(source, rendered) is None

    def test_function_comments_around_docstring_hold_one_b_gap_without_docstring(self):
        source = 'def f():\n    # one\n    """Doc."""\n    # two\n    return 1\n'
        page = build(source, "m.py")
        b1 = next(p for p in page.paragraphs if p.address == "m.py@b1")
        a1 = next(p for p in page.paragraphs if p.address == "m.py@a1")
        assert b1.raw_lines == ["    # one", "    # two"]
        assert a1.raw_lines == ['    """Doc."""']


class TestCaseFoldingPreservesSharpS:
    def test_folded_keeps_strasse_and_sharp_s_distinct(self):
        assert folded("Strasse.py") != folded("Stra\u00dfe.py")
        assert folded("Strasse.py@b1") != folded("Stra\u00dfe.py@b1")

    def test_binder_and_unflatten_keep_strasse_and_sharp_s_distinct(self):
        source = "x = 1\n# note\ny = 2\n"
        pages = [build(source, "Strasse.py"), build(source, "Stra\u00dfe.py")]
        binder = bind(pages, read_from={"root": "."})
        addresses_out = [p.address for p in binder.paragraphs if p.address]
        assert "Strasse.py@b1" in addresses_out
        assert "Stra\u00dfe.py@b1" in addresses_out
        paths = [p.path for p in binder.pages]
        assert unflatten("Strasse.py", paths) == "Strasse.py"
        assert unflatten("Stra\u00dfe.py", paths) == "Stra\u00dfe.py"
