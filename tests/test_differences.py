"""`differences.unified`, `differences.diff3` and `differences.compose`: a
per-page diff, the base-plus-every-side merge, and the applied composition.
Nothing else.

! `apply_unified` BELOW IS TEST-ONLY, not a shipped applier -- `differences.py`
renders and nothing reverses it. It exists so this suite's own pass criterion
(`docs/plans/0.2.4-the-mark-and-the-collator.md` T5.2: "the rendered diff
applies to the original") is a CHECKED literal round trip rather than a read
of the diff's text. It is local to this file because nothing else needs it --
`tests/helpers.py`'s own header reserves that file for inputs, not assertions.

! `parse_diff3` below is the same kind of test-only reverser, for `diff3`.
It exists so the round trip (the output parses back into its base and sides)
is a checked literal comparison rather than a read of the marker text.
"""

import re
from pathlib import Path

import pytest
from helpers import a_small_real_tree, binder_of

from comment_review.differences import CannotCompose, compose, diff3, unified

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
    before_lines = before.splitlines(True)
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


# --------------------------------------------------------------------------
# `diff3`


def _three_line_row(repo: Path) -> str:
    """A real paragraph's `raw_text`, three non-blank lines exactly -- found
    by scanning `repo` (built by `a_small_real_tree`), not hand-picked, so
    the fixture is real source.
    """
    binder = binder_of(repo)
    for row in binder.paragraphs:
        lines = row.raw_text.splitlines()
        if len(lines) == 3 and all(line.strip() for line in lines):
            return row.raw_text
    raise AssertionError("no three-line row found in a_small_real_tree")


def _edit_line(raw_text: str, index: int, marker: str) -> str:
    """`raw_text` with `marker` appended to line `index`, before its newline.

    A mechanical edit of real text -- nothing about the other lines moves,
    so two calls on the same `raw_text` at different indices differ from
    each other only where they were each told to.
    """
    lines = raw_text.splitlines(True)
    line = lines[index]
    if line.endswith("\n"):
        lines[index] = line[:-1] + marker + "\n"
    else:
        lines[index] = line + marker
    return "".join(lines)


def _insert_line(raw_text: str, index: int, added: str) -> str:
    """`raw_text` with `added` as a whole new line before line `index`.

    A replace leaves the base line count alone, so `SequenceMatcher` never
    emits an `insert` opcode for one. `add` is one of the seven instructions,
    and it is prose that was not there.
    """
    lines = raw_text.splitlines(True)
    lines.insert(index, added + "\n")
    return "".join(lines)


def parse_diff3(lines: list[str], roles: list[str]) -> tuple[str, dict[str, str]]:
    """`diff3`'s own inverse, for `roles` it is known to carry.

    Args:
        lines: as `diff3()` returns them.
        roles: every role name the render may carry a `======= <role>`
            section for.

    Returns:
        `(base, sides)` -- `base` the whole base text `diff3` was given,
        `sides` every named role's whole reconstructed text. A role absent
        from a conflict block contributed nothing there, so that span comes
        from `base` in its reconstruction.
    """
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


def test_diff3_round_trip_recovers_base_and_every_side(tmp_path):
    repo = a_small_real_tree(tmp_path)
    base = _three_line_row(repo)
    side_a = _edit_line(base, 0, " -- EDITED BY block-context")
    side_b = _edit_line(base, 2, " -- EDITED BY function-context")

    roles = ["block-context", "function-context"]
    rendered = diff3(base, {"block-context": side_a, "function-context": side_b})
    parsed_base, parsed_sides = parse_diff3(rendered, roles)

    assert parsed_base == base
    assert parsed_sides == {"block-context": side_a, "function-context": side_b}


def test_diff3_shows_disjoint_edits_the_two_sided_form_does_not(tmp_path):
    # Two edits on different lines of one paragraph must render disjoint,
    # and the same pair rendered two-sided (no base) must not.
    repo = a_small_real_tree(tmp_path)
    base = _three_line_row(repo)
    side_a = _edit_line(base, 0, " -- EDITED BY block-context")
    side_b = _edit_line(base, 2, " -- EDITED BY function-context")

    rendered = diff3(base, {"block-context": side_a, "function-context": side_b})
    # Two separate conflict blocks, one per edited line, with base's untouched
    # middle line sitting as plain text between them.
    assert rendered.count("<<<<<<< conflict\n") == 2
    first_close = rendered.index(">>>>>>> end\n")
    second_open = rendered.index("<<<<<<< conflict\n", first_close)
    between = rendered[first_close + 1 : second_open]
    assert between == [base.splitlines(True)[1]]

    # The two-sided form: `side_a` diffed straight against `side_b`, no base.
    # With one unchanged line between two one-line edits, `unified`'s default
    # context (n=3) folds both into one hunk -- the two edits are no longer
    # distinguishable as separate, disjoint changes.
    two_sided = unified(side_a, side_b, "paragraph")
    hunks = [line for line in two_sided if line.startswith("@@")]
    assert len(hunks) == 1


def test_diff3_renders_a_pure_insert_a_role_proposed(tmp_path):
    """A role that adds a line must appear under its own `======= <role>` header.

    Unlike `TestCompose.test_a_pure_insert_is_carried`, this checks the artifact
    a human reads (`diff3`, N roles, every touching side rendered) rather than
    the text `compose` produces.
    """
    repo = a_small_real_tree(tmp_path)
    base = _three_line_row(repo)
    side = _insert_line(base, 1, "# ADDED BY block-context")

    rendered = diff3(base, {"block-context": side})
    assert "# ADDED BY block-context\n" in rendered
    parsed_base, parsed_sides = parse_diff3(rendered, ["block-context"])
    assert parsed_base == base
    assert parsed_sides == {"block-context": side}


def test_diff3_pure_insert_leaves_base_section_empty(tmp_path):
    """For a pure insert, `||||||| base` is immediately followed by `======= <role>`."""
    repo = a_small_real_tree(tmp_path)
    base = _three_line_row(repo)
    side = _insert_line(base, 1, "# ADDED BY block-context")

    rendered = diff3(base, {"block-context": side})
    base_marker = rendered.index("||||||| base\n")
    assert rendered[base_marker + 1] == "======= block-context\n"
    parsed_base, parsed_sides = parse_diff3(rendered, ["block-context"])
    assert parsed_base == base
    assert parsed_sides == {"block-context": side}


def test_diff3_keeps_an_insert_beside_another_role_s_edit(tmp_path):
    """With a second role editing the same span, the inserting role's section
    must still carry the inserted line rather than matching base."""
    repo = a_small_real_tree(tmp_path)
    base = _three_line_row(repo)
    inserted = _insert_line(base, 1, "# ADDED BY block-context")
    replaced = _edit_line(base, 1, " -- EDITED BY module-context")

    roles = ["block-context", "module-context"]
    rendered = diff3(base, {"block-context": inserted, "module-context": replaced})
    parsed_base, parsed_sides = parse_diff3(rendered, roles)
    assert parsed_base == base
    assert parsed_sides == {"block-context": inserted, "module-context": replaced}
    assert parsed_sides["block-context"] != base


def test_diff3_keeps_every_side_when_several_roles_conflict_at_one_place(tmp_path):
    # Three, then four, conflicting marks at one place render without losing any.
    repo = a_small_real_tree(tmp_path)
    base = _three_line_row(repo)
    role_names = [
        "block-context",
        "function-context",
        "module-context",
        "ownership-context",
    ]

    for count in (3, 4):
        roles = role_names[:count]
        sides = {role: _edit_line(base, 0, f" -- EDITED BY {role}") for role in roles}

        rendered = diff3(base, sides)
        assert rendered.count("<<<<<<< conflict\n") == 1
        seen = [
            line[len("======= ") :].rstrip("\n")
            for line in rendered
            if line.startswith("======= ")
        ]
        assert seen == sorted(roles)

        parsed_base, parsed_sides = parse_diff3(rendered, roles)
        assert parsed_base == base
        assert parsed_sides == sides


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
    # With autojunk=False, right splits into an insert at mid and a delete at
    # the tail, keeping left's insert at other separate (3 conflict spans
    # instead of collapsing into 1 at 200 lines).
    assert rendered.count("<<<<<<< conflict\n") == 3
    parsed_base, parsed_sides = parse_diff3(rendered, ["left", "right"])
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
