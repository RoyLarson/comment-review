"""Comment form edits: re-read guard, last-paragraph drops, spaces, and breaks."""

from pathlib import Path

import pytest

from comment_review.desk.marks.rules import derived_change
from comment_review.desk.proof.mark import Instruction
from comment_review.reading.comment import comment_form
from comment_review.reading.series import Series


class TestMarkerFusionIsRefused:
    def test_rust_drop_that_would_fuse_double_slash_into_doc_comment_is_refused(self):
        form = comment_form(Path("m.rs"), Series.GAP, "//x /y")
        assert form.text == "x /y"
        assert form.without_once("x") is None

    def test_rust_drop_with_space_after_marker_keeps_comment_form(self):
        form = comment_form(Path("m.rs"), Series.GAP, "// x /y")
        assert form.without_once("x") == "// /y"

    def test_rust_drop_that_would_fuse_block_opener_into_doc_comment_is_refused(self):
        form = comment_form(Path("m.rs"), Series.GAP, "/*x *y*/")
        assert form.without_once("x") is None

    def test_rust_drop_that_would_fuse_inner_doc_marker_is_refused(self):
        form = comment_form(Path("m.rs"), Series.GAP, "//x !y")
        assert form.without_once("x") is None

    def test_rust_derived_drop_refuses_marker_fusion(self):
        changed, problems = derived_change(
            Instruction.DROP, {"drop": "x"}, "//x /y", address="m.rs@b1"
        )
        assert changed is None
        assert problems


class TestLastParagraphDropAfterBlankLine:
    def test_unindented_two_paragraph_docstring_drops_last_paragraph(self):
        raw = '"""Keep me.\n\nDrop me."""'
        form = comment_form(Path("m.py"), Series.DECLARED, raw)
        changed = form.without_once("Drop me.")
        assert changed is not None
        reread = comment_form(Path("m.py"), Series.DECLARED, changed)
        assert reread.text == "Keep me."
        assert changed.startswith('"""Keep me.')
        assert changed.endswith('"""')
        assert "\n\n" not in changed

    def test_indented_two_paragraph_docstring_drops_last_paragraph(self):
        raw = '    """Keep me.\n\n    Drop me."""'
        form = comment_form(Path("m.py"), Series.DECLARED, raw)
        changed = form.without_once("Drop me.")
        assert changed == '    """Keep me.\n    """'

    def test_indented_two_paragraph_docstring_moves_closer_up_when_it_fits(self):
        raw = '    """Keep.\n\n    Drop me."""'
        form = comment_form(Path("m.py"), Series.DECLARED, raw)
        changed = form.without_once("Drop me.")
        assert changed == '    """Keep."""'

    def test_two_paragraph_docstring_with_closer_on_its_own_line(self):
        raw = '    """\n    Keep me.\n\n    Drop me.\n    """'
        form = comment_form(Path("m.py"), Series.DECLARED, raw)
        changed = form.without_once("Drop me.")
        assert changed == '    """\n    Keep me.\n    """'

    def test_rust_block_comment_drops_last_paragraph_without_blank_star_line(self):
        raw = "/* Keep me.\n *\n * Drop me. */"
        form = comment_form(Path("m.rs"), Series.GAP, raw)
        changed = form.without_once("Drop me.")
        assert changed == "/* Keep me. */"

    def test_rust_block_comment_with_longer_first_line_drops_stranded_blank(self):
        raw = "/* Keep this line.\n *\n * Drop. */"
        form = comment_form(Path("m.rs"), Series.GAP, raw)
        changed = form.without_once("Drop.")
        assert changed is not None
        assert " *\n" not in changed
        assert comment_form(Path("m.rs"), Series.GAP, changed).text == (
            "Keep this line."
        )


class TestOriginalSpaceCharactersPreserved:
    def test_derived_drop_beside_no_break_space_keeps_no_break_space(self):
        raw = "# Keep 10\u00a0ms timeout, old clause."
        changed, problems = derived_change(
            Instruction.DROP, {"drop": ", old clause"}, raw, address="m.py@b1"
        )
        assert problems == []
        assert changed == "# Keep 10\u00a0ms timeout."

    def test_drop_word_adjacent_to_no_break_space_keeps_no_break_space(self):
        raw = "# Keep\u00a0old\u00a0value"
        form = comment_form(Path("m.py"), Series.GAP, raw)
        changed = form.without_once("old")
        assert changed == "# Keep\u00a0value"

    def test_drop_beside_double_space_keeps_double_space(self):
        raw = "# Keep  this, old."
        changed, problems = derived_change(
            Instruction.DROP, {"drop": ", old"}, raw, address="m.py@b1"
        )
        assert problems == []
        assert changed == "# Keep  this."

    @pytest.mark.parametrize(
        ("raw", "drop", "expected"),
        [
            ("# a\tb, old.", ", old", "# a\tb."),
            ("# a\tb, old clause.", ", old clause", "# a\tb."),
        ],
    )
    def test_drop_beside_tab_keeps_tab_character(self, raw, drop, expected):
        form = comment_form(Path("m.py"), Series.GAP, raw)
        assert form.without_once(drop) == expected


class TestSplitOnFileLineBreaksOnly:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("# Keep.\f note here", "# Keep."),
            ("# Keep.\f note here\n# Next.", "# Keep.\n# Next."),
            ("# \f note here\n# Next.", "# Next."),
        ],
    )
    def test_drop_after_form_feed_writes_no_stray_hash(self, raw, expected):
        form = comment_form(Path("m.py"), Series.GAP, raw)
        changed = form.without_once("note here")
        assert changed == expected

    def test_form_feed_does_not_split_line_offsets_in_comment_fragment(self):
        raw = "# First line.\n# Keep.\f note here\n"
        form = comment_form(Path("m.py"), Series.GAP, raw)
        assert form.fragments[0].rest == "# "
        changed = form.without_once("note here")
        assert changed == "# First line.\n# Keep.\n"
        assert "\n#\n" not in changed

    def test_form_feed_does_not_turn_following_hash_into_a_marker(self):
        form = comment_form(Path("m.py"), Series.GAP, "# Keep.\f# note here")
        assert form.text == "Keep. # note here"

    def test_double_form_feed_does_not_split_one_line_into_two_paragraphs(self):
        form = comment_form(Path("m.py"), Series.GAP, "# a\f\f b")
        assert form.fragments[0].paragraphs == ("a b",)

    def test_form_feed_in_block_comment_does_not_strip_star_as_continuation(self):
        form = comment_form(Path("m.rs"), Series.GAP, "/* a\f * note here */")
        assert form.text == "a * note here"
        assert form.fragments[0].rest == ""

    def test_form_feed_before_newline_keeps_one_paragraph(self):
        form = comment_form(Path("m.py"), Series.GAP, "# Keep.\f\n# note here")
        assert form.fragments[0].paragraphs == ("Keep. note here",)
