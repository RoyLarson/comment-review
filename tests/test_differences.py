"""`differences.unified`, `differences.diff3` and `differences.compose`: a
per-page diff, the base-plus-every-side merge, and the applied composition.
Nothing else.

! `apply_unified` BELOW IS TEST-ONLY, not a shipped applier -- `differences.py`
renders and nothing reverses it. It exists so this suite's own pass criterion
(`docs/plans/0.2.4-the-mark-and-the-collator.md` T5.2: "the rendered diff
applies to the original") is a CHECKED literal round trip rather than a read
of the diff's text. It is local to this file because nothing else needs it --
`tests/helpers.py`'s own header reserves that file for inputs, not assertions.

! `_parse_joined_diff3` below is the same kind of test-only reverser, for `diff3`.
It exists so the round trip (joined output parses back into its base and sides)
is a checked literal comparison rather than a read of the marker text.
"""

import re
from pathlib import Path

import pytest

from comment_review import constants
from comment_review.differences import (
    DEFAULT_WRAP_WIDTH,
    CannotCompose,
    compose,
    compose_comment,
    diff3,
    lines_keepends,
    rep_key,
    unified,
    unify_wraps,
    validate_wrap_width,
)

_REPO_ROOT = Path(__file__).resolve().parents[1]

_HUNK_HEADER = re.compile(r"^@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@")


def apply_unified(before: str, diff_lines: list[str]) -> str:
    """`before`, with every hunk in `diff_lines` applied -- a minimal patcher
    for the exact format `difflib.unified_diff` emits.

    Args:
        before: the text the diff was rendered FROM.
        diff_lines: as `unified()` returns them.

    Returns:
        `before` with each hunk's `-`/`+` lines taken in.
    """
    before_lines = lines_keepends(before)
    result: list[str] = []
    at = 0  # index into before_lines already copied into result
    i = 0
    while i < len(diff_lines):
        line = diff_lines[i]
        if line.startswith("--- ") or line.startswith("+++ "):
            i += 1
            continue
        header = _HUNK_HEADER.match(line)
        if header is None:
            i += 1
            continue
        start = int(header.group(1)) - 1
        result.extend(before_lines[at:start])
        at = start
        i += 1
        while i < len(diff_lines) and not diff_lines[i].startswith("@@"):
            hunk_line = diff_lines[i]
            next_is_no_newline = i + 1 < len(diff_lines) and diff_lines[
                i + 1
            ].startswith("\\ No newline")
            if hunk_line.startswith(" "):
                result.append(before_lines[at])
                at += 1
            elif hunk_line.startswith("-"):
                at += 1
            elif hunk_line.startswith("+"):
                added = hunk_line[1:]
                result.append(added.rstrip("\r\n") if next_is_no_newline else added)
            i += 1
    result.extend(before_lines[at:])
    return "".join(result)


def test_the_rendered_diff_reproduces_the_revise():
    # !! THE SUBSTITUTED TEXT IS REAL, GREPPED OFF THE FILE ITSELF -- `CLAUDE.md`'s
    # ruling against a hand-authored fixture. `marks/rules.py`'s `derived_change`
    # docstring reads "The quoted clause is one statement".
    rel = "src/comment_review/desk/marks/rules.py"
    before = (_REPO_ROOT / rel).read_text(encoding="utf-8")
    needle = "The quoted clause is one statement"
    assert needle in before
    after = before.replace(needle, "The quoted clause is ONE statement", 1)
    lines = unified(before, after, rel)
    assert apply_unified(before, lines) == after  # a checked literal round trip


def test_no_difference_renders_no_lines():
    text = (_REPO_ROOT / "src/comment_review/desk/marks/rules.py").read_text(
        encoding="utf-8"
    )
    assert unified(text, text, "rules.py") == []
    assert unified("", "", "m.py") == []
    assert lines_keepends("") == []


def test_the_path_names_both_sides():
    lines = unified("a\n", "b\n", "m.py")
    assert lines[0].startswith("--- m.py")
    assert lines[1].startswith("+++ m.py")


def test_three_lines_of_context_on_each_side():
    # !! PINS `n=3` DIRECTLY. `apply_unified`'s round trip above does not --
    # it reconstructs from the `-`/`+` lines and ignores how much context
    # surrounds them, so a change to `n` would pass that test unnoticed.
    before = "".join(f"{i}\n" for i in range(1, 11))
    after = before.replace("5\n", "five\n")
    lines = unified(before, after, "m.py")
    context = [line for line in lines if line.startswith(" ")]
    assert len(context) == 6  # three lines before the change, three after


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("one\ntwo\nthree", "one\ntwo\nTHREE"),
        ("one\ntwo\nthree", "one\ntwo\nthree\n"),
        ("one\ntwo\nthree\n", "one\ntwo\nthree"),
    ],
    ids=["both-unterminated", "gains-newline", "loses-newline"],
)
def test_unified_without_final_newline_emits_marker_and_round_trips(before, after):
    lines = unified(before, after, "m.py")
    joined = "".join(lines)
    assert "-three+three" not in joined.lower()
    assert "\\ No newline at end of file\n" in lines
    assert apply_unified(before, lines) == after


def test_unified_crlf_preserves_content_endings_and_marks_missing_final_newline():
    before = "one\r\ntwo\r\nthree"
    after = "one\r\ntwo\r\nTHREE"
    lines = unified(before, after, "m.py")
    assert lines == [
        "--- m.py\n",
        "+++ m.py\n",
        "@@ -1,3 +1,3 @@\n",
        " one\r\n",
        " two\r\n",
        "-three\n",
        "\\ No newline at end of file\n",
        "+THREE\n",
        "\\ No newline at end of file\n",
    ]
    assert apply_unified(before, lines) == after


@pytest.mark.parametrize(
    "sep",
    ["\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"],
    ids=["vt", "ff", "fs", "gs", "rs", "nel", "ls", "ps"],
)
def test_unified_keeps_non_line_break_separators_inside_line(sep):
    before = f"one {sep} two\nthree\n"
    after = f"ONE {sep} two\nthree\n"
    lines = unified(before, after, "m.py")
    assert "\\ No newline at end of file\n" not in lines
    assert lines == [
        "--- m.py\n",
        "+++ m.py\n",
        "@@ -1,2 +1,2 @@\n",
        f"-one {sep} two\n",
        f"+ONE {sep} two\n",
        " three\n",
    ]
    assert apply_unified(before, lines) == after


# --------------------------------------------------------------------------
# `diff3`


def _parse_joined_diff3(
    rendered: list[str], roles: list[str]
) -> tuple[str, dict[str, str]]:
    """Assert every entry ends in LF and parse `''.join(rendered)` back."""
    assert all(line.endswith("\n") for line in rendered)
    joined = "".join(rendered)
    lines = [f"{line}\n" for line in constants.text_lines(joined)]
    base_out: list[str] = []
    sides_out: dict[str, list[str]] = {role: [] for role in roles}
    i = 0
    while i < len(lines):
        line = lines[i]
        if line != "<<<<<<< conflict\n":
            base_out.append(line)
            for role in roles:
                sides_out[role].append(line)
            i += 1
            continue
        i += 1
        assert lines[i] == "||||||| base\n"
        i += 1
        base_block: list[str] = []
        while not (lines[i].startswith("=======") or lines[i] == ">>>>>>> end\n"):
            base_block.append(lines[i])
            i += 1
        base_out.extend(base_block)
        side_blocks: dict[str, list[str]] = {}
        while lines[i].startswith("======= "):
            role = lines[i][len("======= ") :].rstrip("\n")
            i += 1
            block: list[str] = []
            while not (lines[i].startswith("=======") or lines[i] == ">>>>>>> end\n"):
                block.append(lines[i])
                i += 1
            side_blocks[role] = block
        assert lines[i] == ">>>>>>> end\n"
        i += 1
        for role in roles:
            sides_out[role].extend(side_blocks.get(role, base_block))
    sides = {role: "".join(block) for role, block in sides_out.items()}
    return "".join(base_out), sides


def test_diff3_unterminated_inputs_keep_markers_on_own_lines():
    base = "# first\n# second"
    side_a = "# FIRST\n# second"
    side_b = "# first\n# SECOND"
    rendered = diff3(base, {"alpha": side_a, "beta": side_b})
    assert all(line.endswith("\n") for line in rendered)
    assert "".join(rendered) == (
        "<<<<<<< conflict\n"
        "||||||| base\n"
        "# first\n"
        "# second\n"
        "======= alpha\n"
        "# FIRST\n"
        "# second\n"
        "======= beta\n"
        "# first\n"
        "# SECOND\n"
        ">>>>>>> end\n"
    )
    parsed_base, parsed_sides = _parse_joined_diff3(rendered, ["alpha", "beta"])
    assert parsed_base == "# first\n# second\n"
    assert parsed_sides == {
        "alpha": "# FIRST\n# second\n",
        "beta": "# first\n# SECOND\n",
    }


def test_diff3_mixed_crlf_cr_lf_diffs_line_by_line():
    base = "# one\r\n# two\r# three"
    side_a = "# ONE\n# two\n# three\n"
    side_b = "# one\r\n# two\r\n# THREE\r\n"
    rendered = diff3(base, {"a": side_a, "b": side_b})
    assert all(line.endswith("\n") for line in rendered)
    assert "\r" not in "".join(rendered)
    assert rendered == [
        "<<<<<<< conflict\n",
        "||||||| base\n",
        "# one\n",
        "======= a\n",
        "# ONE\n",
        ">>>>>>> end\n",
        "# two\n",
        "<<<<<<< conflict\n",
        "||||||| base\n",
        "# three\n",
        "======= b\n",
        "# THREE\n",
        ">>>>>>> end\n",
    ]


def test_diff3_pure_insert_and_adjacent_edit_round_trip():
    base = "# line 1\n# line 2\n# line 3"
    inserted = "# line 1\n# added\n# line 2\n# line 3"
    replaced = "# line 1\n# LINE 2\n# line 3"
    rendered = diff3(base, {"a": inserted})
    assert rendered[rendered.index("||||||| base\n") + 1] == "======= a\n"
    assert _parse_joined_diff3(rendered, ["a"]) == (
        base + "\n",
        {"a": inserted + "\n"},
    )
    both = diff3(base, {"a": inserted, "b": replaced})
    parsed_base, parsed_sides = _parse_joined_diff3(both, ["a", "b"])
    assert parsed_base == base + "\n"
    assert parsed_sides == {"a": inserted + "\n", "b": replaced + "\n"}


def test_diff3_keeps_sorted_sections_for_three_and_four_roles():
    base = "# one\n# two\n# three"
    all_roles = [
        "block-context",
        "function-context",
        "module-context",
        "ownership-context",
    ]
    for count in (3, 4):
        roles = all_roles[:count]
        sides = {role: f"# {role}\n# two\n# three" for role in roles}
        rendered = diff3(base, sides)
        seen = [
            line[len("======= ") :].rstrip("\n")
            for line in rendered
            if line.startswith("======= ")
        ]
        assert seen == sorted(roles)
        parsed_base, parsed_sides = _parse_joined_diff3(rendered, roles)
        assert parsed_base == base + "\n"
        assert parsed_sides == {role: text + "\n" for role, text in sides.items()}


def test_diff3_embedded_unicode_line_separator_keeps_every_entry_terminated():
    base = "# keep\u2028here"
    side = "# KEEP\u2028here"
    rendered = diff3(base, {"a": side})
    assert all(line.endswith("\n") for line in rendered)
    parsed_base, parsed_sides = _parse_joined_diff3(rendered, ["a"])
    assert parsed_base == base + "\n"
    assert parsed_sides == {"a": side + "\n"}


@pytest.mark.parametrize("total", [199, 200])
def test_diff3_autojunk_false_at_200_line_boundary(total):
    import difflib

    repeated = "# shared\n"
    lines = [repeated for _ in range(total)]
    mid = total // 2
    other = mid + 20
    base = "".join(lines)
    right_lines = [*lines[:mid], "# MID\n", *lines[mid + 1 :]]
    left_lines = [*lines[:other], "# LEFT\n", *lines[other:]]
    right = "".join(right_lines)
    left = "".join(left_lines)

    auto = difflib.SequenceMatcher(None, lines, right_lines, autojunk=True)
    assert any(
        op[0] == "replace" and op[2] - op[1] == 100 for op in auto.get_opcodes()
    ) == (total == 200)

    rendered = diff3(base, {"left": left, "right": right})
    assert rendered.count("<<<<<<< conflict\n") == 3
    parsed_base, parsed_sides = _parse_joined_diff3(rendered, ["left", "right"])
    assert parsed_base == base
    assert parsed_sides == {"left": left, "right": right}


# --------------------------------------------------------------------------
# `compose`


class TestCompose:
    @pytest.mark.parametrize("ending", ("\n", ""))
    def test_identical_replacements_apply_once(self, ending):
        base = "# one\n# two" + ending
        side = "# ONE\n# two" + ending
        assert compose(base, {"a": side, "b": side}) == side

    def test_identical_deletions_apply_once(self):
        assert compose("# one\n# two\n", {"a": "# two\n", "b": "# two\n"}) == "# two\n"

    @pytest.mark.parametrize("base", ("", "# one\n"))
    def test_identical_insertions_apply_once(self, base):
        side = "# inserted\n" + base
        assert compose(base, {"a": side, "b": side}) == side

    def test_shared_edit_and_independent_edit_apply_once(self):
        base = "# one\n# two\n# three\n# four\n"
        assert (
            compose(
                base,
                {
                    "a": "# ONE\n# two\n# three\n# four\n",
                    "b": "# ONE\n# two\n# three\n# FOUR\n",
                },
            )
            == "# ONE\n# two\n# three\n# FOUR\n"
        )

    def test_three_equal_proposers_are_input_order_independent(self):
        sides = {role: "# inserted\n" for role in ("a", "b", "c")}
        assert compose("", sides) == "# inserted\n"
        assert compose("", dict(reversed(list(sides.items())))) == "# inserted\n"

    def test_equal_operations_keep_all_proposers_in_a_real_conflict(self):
        with pytest.raises(CannotCompose) as caught:
            compose(
                "# base\n",
                {"alpha": "# equal\n", "bravo": "# equal\n", "charlie": "# rival\n"},
            )
        named = str(caught.value).split("edited by ")[1].split(" -- ")[0]
        assert set(named.split(", ")) == {"alpha", "bravo", "charlie"}

    def test_two_edits_on_different_lines_merge(self):
        base = "# one\n# two\n# three\n"
        sides = {
            "block-context": "# ONE\n# two\n# three\n",
            "function-context": "# one\n# two\n# THREE\n",
        }
        assert compose(base, sides) == "# ONE\n# two\n# THREE\n"

    def test_two_edits_on_one_line_refuse_by_name(self):
        base = "# one\n# two\n"
        sides = {
            "block-context": "# ONE\n# two\n",
            "function-context": "# uno\n# two\n",
        }
        with pytest.raises(CannotCompose) as caught:
            compose(base, sides)
        message = str(caught.value)
        assert "block-context" in message
        assert "function-context" in message

    def test_one_side_composes_to_that_side(self):
        base = "# one\n# two\n"
        sides = {"block-context": "# ONE\n# two\n"}
        assert compose(base, sides) == "# ONE\n# two\n"

    def test_no_side_composes_to_the_base(self):
        base = "# one\n# two\n"
        assert compose(base, {}) == base

    def test_a_side_that_changed_nothing_does_not_claim_a_span(self):
        """A role that edited nothing is not a party to any span, so another
        role's lone edit still composes."""
        base = "# one\n# two\n"
        sides = {
            "block-context": "# ONE\n# two\n",
            "function-context": "# one\n# two\n",
        }
        assert compose(base, sides) == "# ONE\n# two\n"

    def test_a_pure_insert_is_carried(self):
        """An `insert` opcode has `i1 == i2`, and a half-open overlap test is
        False for every empty base range, so a pure insert is the shape to pin."""
        base = "# a\n# b\n"
        sides = {"block-context": "# a\n# INSERTED\n# b\n"}
        assert compose(base, sides) == "# a\n# INSERTED\n# b\n"

    def test_an_insert_and_a_distant_edit_compose(self):
        base = "# a\n# b\n# c\n# d\n"
        sides = {
            "block-context": "# a\n# INSERTED\n# b\n# c\n# d\n",
            "function-context": "# a\n# b\n# c\n# D\n",
        }
        assert compose(base, sides) == "# a\n# INSERTED\n# b\n# c\n# D\n"

    def test_a_line_added_after_an_unterminated_paragraph_composes_with_an_edit_above(
        self,
    ):
        """A `raw_text` ends without a newline, so a line added after it must
        read as an insert, not as a rewrite of the last line: the edit on the
        first line and the added line are on different sentences."""
        base = "# one\n# two"
        sides = {
            "correct": "# ONE\n# two",
            "add": "# one\n# two\n# TODO: three",
        }
        assert compose(base, sides) == "# ONE\n# two\n# TODO: three"

    def test_empty_delete_side_composes_with_append_on_unterminated_base(self):
        assert compose("foo", {"a": "", "b": "foo\nnew"}) == "new"

    def test_a_line_added_right_after_an_edited_last_line_composes(self):
        """`mark-defects` T28: a correct on the paragraph's last sentence and
        a TODO added right after it. An insert at the edge of another side's
        rewrite has one order, the base's, so the two do not meet."""
        base = "# one\n# two"
        sides = {
            "correct": "# one\n# TWO",
            "add": "# one\n# two\n# TODO: three",
        }
        assert compose(base, sides) == "# one\n# TWO\n# TODO: three"

    def test_a_line_added_right_before_an_edited_line_lands_before_it(self):
        base = "# one\n# two\n"
        sides = {
            "correct": "# one\n# TWO\n",
            "add": "# one\n# INSERTED\n# two\n",
        }
        assert compose(base, sides) == "# one\n# INSERTED\n# TWO\n"

    def test_two_edits_on_adjacent_lines_compose(self):
        """Edits meet only where their changed words overlap, so rewrites of
        two adjacent lines compose."""
        base = "# one\n# two\n"
        sides = {"a": "# ONE\n# two\n", "b": "# one\n# TWO\n"}
        assert compose(base, sides) == "# ONE\n# TWO\n"

    def test_two_edits_on_different_words_of_one_sentence_compose(self):
        base = "# Alpha: one and two.\n"
        sides = {"a": "# Alpha: 1 and two.\n", "b": "# Alpha: one and 2.\n"}
        assert compose(base, sides) == "# Alpha: 1 and 2.\n"

    def test_two_edits_on_two_sentences_of_one_line_compose(self):
        base = "# Alpha: one. Beta: two."
        sides = {"a": "# Alpha: 1. Beta: two.", "b": "# Alpha: one. Beta: 2."}
        assert compose(base, sides) == "# Alpha: 1. Beta: 2."

    def test_two_edits_of_one_word_refuse(self):
        base = "# Alpha: one and two.\n"
        sides = {"a": "# Alpha: 1 and two.\n", "b": "# Alpha: uno and two.\n"}
        with pytest.raises(CannotCompose):
            compose(base, sides)

    def test_an_edit_overlapping_part_of_another_refuses(self):
        base = "# Alpha: one and two.\n"
        sides = {"a": "# Alpha: 1 and two.\n", "b": "# Alpha: two.\n"}
        with pytest.raises(CannotCompose):
            compose(base, sides)

    def test_two_lines_added_at_one_position_refuse(self):
        """Two inserts at one position have no order of their own."""
        base = "# one\n# two\n"
        sides = {"a": "# one\n# A\n# two\n", "b": "# one\n# B\n# two\n"}
        with pytest.raises(CannotCompose):
            compose(base, sides)

    def test_a_line_added_between_two_rewritten_lines_composes(self):
        """An insert meets only the edit it falls inside. Between two edited
        lines it falls inside neither, and the base gives its order."""
        base = "# one\n# two\n# three\n"
        sides = {
            "rewrite": "# ONE\n# TWO\n# three\n",
            "add": "# one\n# INSERTED\n# two\n# three\n",
        }
        assert compose(base, sides) == "# ONE\n# INSERTED\n# TWO\n# three\n"

    def test_words_added_inside_another_sides_rewritten_words_refuse(self):
        base = "# alpha beta gamma\n"
        sides = {"rewrite": "# x\n", "add": "# alpha new beta gamma\n"}
        with pytest.raises(CannotCompose):
            compose(base, sides)

    def test_an_unterminated_paragraph_stays_unterminated(self):
        base = "# one\n# two"
        assert compose(base, {"correct": "# ONE\n# two"}) == "# ONE\n# two"

    def test_compose_crlf_mixed_sides_never_duplicate_sentences(self):
        base = "# keep.\r\n# second.\r\n"
        sides = {
            "lf-side": "# keep.\n# added.\n# second.\n",
            "crlf-side": "# keep.\r\n# second.\r\n# trailing.\r\n",
        }
        composed = compose(base, sides, newline="\r\n")
        assert composed == "# keep.\r\n# added.\r\n# second.\r\n# trailing.\r\n"
        assert composed.count("keep.") == 1
        assert "\n" not in composed.replace("\r\n", "")

    def test_compose_lf_normalizes_crlf_side_without_duplicating_sentences(self):
        base = "# keep.\n# second.\n"
        sides = {
            "crlf-side": "# keep.\r\n# added.\r\n# second.\r\n",
            "lf-side": "# keep.\n# second.\n# trailing.\n",
        }
        composed = compose(base, sides)
        assert composed == "# keep.\n# added.\n# second.\n# trailing.\n"
        assert "\r" not in composed

    def test_compose_zero_width_conflict_names_base_line_range(self):
        base = "# one\n# two\n"
        sides = {"a": "# one\n# A\n# two\n", "b": "# one\n# B\n# two\n"}
        with pytest.raises(CannotCompose) as caught:
            compose(base, sides)
        assert "base lines 2-2" in str(caught.value)

    @pytest.mark.parametrize(
        "sep",
        ["\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"],
        ids=["vt", "ff", "fs", "gs", "rs", "nel", "ls", "ps"],
    )
    def test_compose_keeps_non_line_break_separators_inside_line(self, sep):
        base = f"# a {sep} b\n# second\n"
        sides = {
            "a": f"# A {sep} b\n# second\n",
            "b": f"# a {sep} b\n# SECOND\n",
        }
        assert compose(base, sides) == f"# A {sep} b\n# SECOND\n"

    @pytest.mark.parametrize("total", [199, 200])
    def test_compose_autojunk_false_at_200_line_boundary(self, total):
        # At 200+ lines with a line repeated more than total // 100 + 1 times,
        # SequenceMatcher(autojunk=True) marks the repeated line as junk and
        # turns a single replacement into a 100-line replace spanning the rest
        # of the file, colliding with an independent insert inside that span.
        import difflib

        repeated = "# shared\n"
        lines = [repeated for _ in range(total)]
        mid = total // 2
        other = mid + 20
        base = "".join(lines)
        right = [*lines[:mid], "# MID\n", *lines[mid + 1 :]]
        left = [*lines[:other], "# LEFT\n", *lines[other:]]
        auto = difflib.SequenceMatcher(None, lines, right, autojunk=True)
        no_auto = difflib.SequenceMatcher(None, lines, right, autojunk=False)
        assert (auto.get_opcodes() != no_auto.get_opcodes()) == (total == 200)
        assert any(
            op[0] == "replace" and op[2] - op[1] == 100 for op in auto.get_opcodes()
        ) == (total == 200)
        expected = "".join(
            [
                *lines[:mid],
                "# MID\n",
                *lines[mid:other],
                "# LEFT\n",
                *lines[other:-1],
            ]
        )
        assert (
            compose(
                base,
                {"left": "".join(left), "right": "".join(right)},
            )
            == expected
        )


class TestWrapAndComposeComment:
    def test_validate_wrap_width_rejects_bool_and_non_positive(self):
        assert DEFAULT_WRAP_WIDTH == 88
        assert validate_wrap_width(72) == 72
        for bad in (True, False, 0, -5, "88", 88.0, None):
            with pytest.raises(ValueError, match="wrap_width"):
                validate_wrap_width(bad)

    def test_rep_key_counts_anchor_width_on_series_on_line_zero(self):
        anchor = "x = compute_something(arg_one, arg_two, arg_three, four)  "
        single = "# Short note keeping exact details."
        wrapped = "# Short note keeping\n# exact details."
        assert len(single) <= 88
        assert len(anchor) + len(single) > 88
        assert (
            max(len(anchor) + len("# Short note keeping"), len("# exact details."))
            <= 88
        )
        assert rep_key(wrapped, address="m.py@c0", anchor=anchor) < rep_key(
            single, address="m.py@c0", anchor=anchor
        )
        assert rep_key(single, address="m.py@b0", anchor=anchor) < rep_key(
            wrapped, address="m.py@b0", anchor=anchor
        )

    def test_unify_wraps_picks_representative_using_anchor_and_wrap_width(self):
        anchor = "value = compute_something(alpha, beta, gamma)  "
        single = "# Retain exact ordering across retries."
        wrapped = "# Retain exact ordering\n# across retries."
        got = unify_wraps(
            "m.py@c0",
            anchor,
            {"a": single, "b": wrapped},
            wrap_width=80,
        )
        assert got == {"a": wrapped, "b": wrapped}

    def test_compose_comment_coalesces_pure_deletions_across_soft_sep(self):
        base = "# one\n# two\n# three\n"
        result = compose_comment(
            "m.py@b1",
            "x = 1",
            base,
            {"a": "# two\n# three\n", "b": "# one\n# three\n"},
        )
        assert result == "# three\n"

    def test_compose_comment_adopts_single_donor_or_rewraps_on_overflow(self):
        base = "# alpha beta gamma delta\n"
        donor = "# alpha beta\n# gamma delta\n"
        edited = "# ALPHA beta gamma delta\n"
        assert (
            compose_comment(
                "m.py@b1", "x = 1", base, {"a": donor, "b": edited}, wrap_width=88
            )
            == "# ALPHA beta\n# gamma delta\n"
        )

        long_anchor = "very_long_identifier = call_something(first, second, third)  "
        long_base = "# one two three four five six.\n"
        side_a = "# ONE two three four five six.\n"
        side_b = "# one two three four five SIX.\n"
        wrapped = compose_comment(
            "m.py@c0",
            long_anchor,
            long_base,
            {"a": side_a, "b": side_b},
            wrap_width=80,
        )
        lines = wrapped.splitlines()
        assert len(lines) >= 2
        assert len(long_anchor) + len(lines[0]) <= 80
        assert all(len(line) <= 80 for line in lines[1:])

    def test_compose_comment_two_rewrappers_with_edits_rewrap_to_width(self):
        base = "# alpha beta gamma delta epsilon\n"
        side_a = "# ALPHA beta\n# gamma delta epsilon\n"
        side_b = "# alpha beta gamma\n# delta EPSILON\n"
        result = compose_comment(
            "m.py@b1", "x = 1", base, {"a": side_a, "b": side_b}, wrap_width=88
        )
        assert result == "# ALPHA beta gamma delta EPSILON\n"

    def test_compose_comment_refuses_conflicting_envelopes(self):
        base = '    """Old text."""\n'
        with pytest.raises(CannotCompose):
            compose_comment(
                "m.py@a1",
                "def f():",
                base,
                {"a": '    """New text."""\n', "b": "    '''Old text.'''\n"},
            )

    def test_compose_comment_falls_back_on_unparsed_and_marker_only(self):
        base = "# one\n# two\n"
        assert (
            compose_comment("m.py@b1", "x = 1", base, {"a": "", "b": "# one\n# two\n"})
            == ""
        )
        assert (
            compose_comment("m.py@b1", "x = 1", base, {"a": "# \n", "b": "# \n"})
            == "# \n"
        )
        unparsed_base = '    """One."""\n    x = 1\n'
        assert (
            compose_comment(
                "m.py@a1",
                "def f():",
                unparsed_base,
                {
                    "a": '    """ONE."""\n    x = 1\n',
                    "b": '    """One."""\n    x = 2\n',
                },
            )
            == '    """ONE."""\n    x = 2\n'
        )

    def test_compose_comment_preserves_untouched_section_and_validates_syntax(self):
        base = '    """First old line.\n\n    Second untouched line.\n    """\n'
        side_a = '    """First new line.\n\n    Second untouched line.\n    """\n'
        side_b = '    """First old line.\n\n    Second untouched line.\n    """\n'
        assert (
            compose_comment("m.py@a1", "def f():", base, {"a": side_a, "b": side_b})
            == side_a
        )
        with pytest.raises(CannotCompose):
            compose_comment(
                "m.py@a1",
                "def f():",
                '    """Alpha beta."""\n',
                {
                    "a": '    """Alpha""" beta."""\n',
                    "b": '    """Alpha BETA."""\n',
                },
            )

    def test_compose_comment_keeps_base_termination_and_newline(self):
        base = "# one\r\n# two"
        got = compose_comment(
            "m.py@b1",
            "x = 1",
            base,
            {"a": "# ONE\n# two\n", "b": "# one\r\n# TWO\r\n"},
            newline="\r\n",
        )
        assert got == "# ONE\r\n# TWO"

    def test_compose_comment_lone_editor_restores_base_termination(self):
        assert (
            compose_comment(
                "m.py@b1",
                "x = 1",
                "# alpha beta\n",
                {"a": "# ALPHA beta", "b": "# alpha beta\n"},
            )
            == "# ALPHA beta\n"
        )
        assert (
            compose_comment(
                "m.py@b1",
                "x = 1",
                "# one two",
                {"a": "# ONE two\n", "b": "# one two"},
            )
            == "# ONE two"
        )

    @pytest.mark.parametrize("token", ["!Second.", "*Second."])
    def test_compose_comment_promoted_opener_keeps_block_comment_delimiter(self, token):
        from comment_review.reading.prose import project_comment

        edited_token = token.upper()
        base = f"/* First.\n *\n * {token}\n */"
        result = compose_comment(
            "lib.rs@b1",
            "let x = 1;",
            base,
            {
                "a": f"/* {token}\n */",
                "b": f"/* First.\n *\n * {edited_token}\n */",
            },
        )
        assert result == f"/* {edited_token}\n */"
        proj = project_comment("lib.rs@b1", "let x = 1;", result)
        assert proj.valid_comment
        assert proj.fragments[0].delimiter.opener == "/*"

    @pytest.mark.parametrize("bad", [True, False, 0, -1, "88"])
    def test_rep_key_validates_wrap_width(self, bad):
        with pytest.raises(ValueError, match="wrap_width"):
            rep_key("# ok", wrap_width=bad)

    def test_compose_comment_can_splice_false_side_falls_back_to_compose(self):
        from comment_review.reading.prose import project_comment

        base = '    "One two."\n'
        escaped = '    "One\\ntwo."\n'
        edited = '    "ONE two."\n'
        base_proj = project_comment("m.py@a1", "def f():", base)
        escaped_proj = project_comment("m.py@a1", "def f():", escaped)
        assert base_proj.valid_comment and base_proj.can_splice
        assert escaped_proj.valid_comment and not escaped_proj.can_splice
        assert (
            compose_comment("m.py@a1", "def f():", base, {"a": escaped, "b": edited})
            == '    "ONE\\ntwo."\n'
        )

    def test_compose_comment_unparsed_side_with_rewrapper_validates_syntax(self):
        base = '    """First line.\n\n    Second long line."""\n'
        malformed = '    """First""" line.\n\n    Second long line."""\n'
        rewrap = '    """First line.\n\n    Second\n    long line."""\n'
        with pytest.raises(CannotCompose, match="merged comment failed syntax"):
            compose_comment("m.py@a1", "def f():", base, {"a": malformed, "b": rewrap})
        with pytest.raises(CannotCompose, match="base lines 1-1 were edited by a, b"):
            compose_comment(
                "m.py@a1",
                "def f():",
                '    """Alpha beta."""\n',
                {
                    "a": '    """Alpha-X"""-beta."""\n',
                    "b": '    """Alpha\n    beta."""\n',
                },
            )

    def test_compose_comment_two_unparsed_sides_fall_back_to_compose(self):
        base = '    """One."""\n'
        with pytest.raises(CannotCompose, match="base lines 2-2 were edited by a, b"):
            compose_comment(
                "m.py@a1",
                "def f():",
                base,
                {
                    "a": '    """One."""\n    x = 1\n',
                    "b": '    """One."""\n    x = 2\n',
                },
            )

    @pytest.mark.parametrize("wrap_width", [88, 10], ids=["fits", "overflows"])
    def test_compose_comment_refuses_mixed_verbatim_and_prose_run(self, wrap_width):
        base = "# ```\n# x\n# ```\n# word\n"
        sides = {
            "a": "# ```\n# x\n# ```\n",
            "b": "# ```\n# x\n# ```\n# word\n# extra\n",
        }
        with pytest.raises(CannotCompose, match="verbatim"):
            compose_comment("m.py@b1", "x = 1", base, sides, wrap_width=wrap_width)
