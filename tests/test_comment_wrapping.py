from copy import deepcopy
from pathlib import Path

import pytest
from conftest import build
from helpers import a_typed_mark, returned

from comment_review.binder.binder import Binder, bind
from comment_review.desk.marks.rules import comment_at, derived_change
from comment_review.desk.marks.table import INSTRUCTIONS
from comment_review.desk.proof.mark import Instruction, Touch, read_mark
from comment_review.flows import proof_setter
from comment_review.flows.distribute import seed
from comment_review.flows.fill import fill
from comment_review.flows.transcribe import transcribe_copy
from comment_review.results import compositor, galley


@pytest.mark.parametrize(
    "address, raw, prose",
    [
        (
            "m.py@b1",
            "    # Keep this sentence.\n    # Move this sentence.\n",
            "Keep this sentence. Move this sentence.",
        ),
        (
            "m.rs@a1",
            "    //! Keep this sentence.\n    //! Move this sentence.\n",
            "Keep this sentence. Move this sentence.",
        ),
        (
            "m.rs@b1",
            "    /*\n     * Keep this sentence.\n     * Move this sentence.\n     */",
            "Keep this sentence. Move this sentence.",
        ),
        (
            "m.rs@a1",
            "    /**\n     * Keep this sentence.\n     * Move this sentence.\n     */",
            "Keep this sentence. Move this sentence.",
        ),
        (
            "m.py@a1",
            '    """Keep this sentence.\n    Move this sentence."""',
            "Keep this sentence. Move this sentence.",
        ),
    ],
)
def test_addressed_comment_unwraps_and_restores_its_form(address, raw, prose):
    form = comment_at(address, raw)
    assert form.text == prose
    wrapped = form.without_once("Move this sentence.")
    assert wrapped is not None
    assert comment_at(address, wrapped).text == "Keep this sentence."
    assert max(map(len, wrapped.splitlines())) <= max(map(len, raw.splitlines()))
    assert wrapped.startswith(raw.splitlines()[0].split("Keep")[0])
    if raw.rstrip().endswith("*/"):
        assert wrapped.rstrip().endswith("*/")
    if raw.rstrip().endswith('"""'):
        assert wrapped.rstrip().endswith('"""')


def test_markers_inside_prose_are_kept():
    address = "m.rs@b1"
    form = comment_at(address, "// Keep // and /* as examples.\n// Keep punctuation!")
    assert form.text == "Keep // and /* as examples. Keep punctuation!"


def test_an_empty_remainder_removes_the_comment_delimiters():
    address = "m.rs@b1"
    assert (
        comment_at(address, "/* The sentence. */").without_once("The sentence.") == ""
    )


@pytest.mark.parametrize(
    "name,source",
    [
        pytest.param(
            "m.rs",
            "fn first() {}\n//! Keep this sentence. Move this\n"
            "//! sentence. Keep this one too.\nfn next() {}\n",
        ),
        (
            "m.rs",
            "const FIRST: i32 = 1;\n/**\n * Keep this sentence. Move this\n"
            " * sentence. Keep this one too.\n */\nfn next() {}\n",
        ),
        (
            "m.py",
            'def next():\n    """Keep this sentence. Move this\n'
            '    sentence. Keep this one too."""\n    return 1\n',
        ),
        (
            "m.py",
            "first = 1\n# Keep this sentence. Move this\n"
            "# sentence. Keep this one too.\nnext = 2\n",
        ),
    ],
)
def test_a_move_removes_an_unwrapped_sentence_and_preserves_its_form(name, source):
    page = build(source, name)
    paragraph = next(p for p in page if "Move this" in p.raw_text)
    row = INSTRUCTIONS[Instruction.MOVE]
    mark = a_typed_mark(
        Instruction.MOVE,
        address=paragraph.address,
        claim={
            "from": paragraph.address,
            "to": next(p.address for p in page if p.address and not p.raw_text),
        },
        change="Move this sentence.",
        raw_text="# destination",
    )
    assert row.reads(mark, Touch.ORIGIN, paragraph.raw_text) == []
    changed = row.sets(mark, Touch.ORIGIN, paragraph.raw_text)
    assert changed is not None
    assert (
        comment_at(paragraph.address, changed).text
        == "Keep this sentence. Keep this one too."
    )
    assert max(map(len, changed.splitlines())) <= max(
        map(len, paragraph.raw_text.splitlines())
    )
    assert changed.startswith(paragraph.raw_text.split("Keep")[0])
    if paragraph.raw_text.rstrip().endswith("*/"):
        assert changed.rstrip().endswith("*/")
    if name == "m.py" and "@a" in paragraph.address:
        assert changed.rstrip().endswith('"""')


@pytest.mark.parametrize(
    "snippet",
    [
        "not present.",
        "move this sentence.",
        "Move this sentence",
        "this sent",
        "Move this sentence.",
    ],
)
def test_move_matching_keeps_case_and_punctuation_and_word_boundaries(snippet):
    form = comment_at("m.py@b1", "# Move this sentence.\n# Move this sentence.\n")
    assert form.without_once(snippet) is None


def test_a_drop_in_rust_inner_documentation_rewrites_only_its_line():
    raw = "//! Kept. Remove this one.\n//! The ending also stays.\n"
    changed, problems = derived_change(
        Instruction.DROP, {"drop": " Remove this one."}, raw, address="m.rs@a1"
    )
    assert problems == []
    assert changed == "//! Kept.\n//! The ending also stays.\n"


def test_removing_a_sentence_retains_a_blank_between_paragraphs():
    form = comment_at("m.py@b1", "# Keep. Move.\n#\n# Second paragraph.\n")
    assert form.without_once("Move.") == "# Keep.\n#\n# Second paragraph.\n"


FORMS = (
    ("m.py", "# Keep. Move.\n# Ending stays."),
    ("m.rs", "// Keep. Move.\n// Ending stays."),
    ("m.rs", "/*\nKeep. Move.\nEnding stays.\n*/"),
)


@pytest.mark.parametrize("name,raw", FORMS)
def test_each_supported_form_can_be_edited_from_a_serialized_binder(name, raw):
    source = f"x = 1;\n{raw}\nx = 2;\n"
    page = build(source, name)
    binder = bind([page], read_from={"root": "."})
    loaded, problems = Binder.deserialize("test binder", binder.serialize())
    assert problems == []
    assert loaded is not None
    paragraph = next(p for p in loaded.paragraphs if "Keep." in p.raw_text)
    form = comment_at(paragraph.address, paragraph.raw_text)
    assert form.text == "Keep. Move. Ending stays."
    changed = form.without_once("Move.")
    assert changed is not None
    assert comment_at(paragraph.address, changed).text == "Keep. Ending stays."
    assert galley.reset(page, {paragraph.address.split("@")[1]: changed}) == []
    output = compositor.set_page(page)
    assert output.startswith("x = 1;\n")
    assert output.endswith("x = 2;\n")
    reread = build(output, name)
    edited = next(p for p in reread if "Keep." in p.raw_text)
    assert edited.address == paragraph.address
    assert edited.anchor == paragraph.anchor


@pytest.mark.parametrize("quote", ['"""', "'''", 'r"""', "r'''"])
def test_docstring_quotes_and_prefixes_survive_removal(quote):
    close = quote[-3:]
    page = build(
        f"def f():\n    {quote}Keep. Move.\n    Ending stays.{close}\n    return 1\n"
    )
    paragraph = next(p for p in page if "Keep." in p.raw_text)
    changed = comment_at(paragraph.address, paragraph.raw_text).without_once("Move.")
    assert changed is not None
    assert changed.startswith("    " + quote)
    assert changed.endswith(close)
    assert comment_at(paragraph.address, changed).text == "Keep. Ending stays."


def test_a_drop_in_a_docstring_continued_by_a_backslash_stays_inside_its_quotes():
    raw = '    """Keep. Move.""" \\'
    form = comment_at("m.py@a1", raw)
    assert form.without_once("Move.") == '    """Keep.""" \\'


@pytest.mark.parametrize("instruction", ["move", "drop"])
@pytest.mark.parametrize("quote", ['"""', "'''", 'r"""', "r'''"])
@pytest.mark.parametrize("closer_line", ["", "Ending stays."])
def test_docstring_edits_leave_adjacent_quoted_code_intact(
    instruction, quote, closer_line
):
    close = quote[-3:]
    literal_quote = "'" if close == '"""' else '"'
    adjacent = f"; value = {literal_quote}Move. {close}{literal_quote}"
    source = (
        f"def f():\n    {quote}Kept. Move.\n"
        f"    {closer_line}{close}{adjacent}\n    return value\n"
    )
    page = build(source, "m.py")
    paragraph = next(p for p in page if "Kept." in p.raw_text)
    form = comment_at(paragraph.address, paragraph.raw_text)
    assert form.text == " ".join(filter(None, ["Kept. Move.", closer_line]))
    if instruction == "move":
        changed = form.without_once("Move.")
    else:
        changed, problems = derived_change(
            Instruction.DROP,
            {"drop": " Move."},
            paragraph.raw_text,
            address=paragraph.address,
        )
        assert problems == []
    assert changed is not None
    assert changed.endswith(close)
    assert adjacent[2:] not in changed
    assert galley.reset(page, {paragraph.address.split("@")[1]: changed}) == []
    output = compositor.set_page(page)
    compile(output, "m.py", "exec")
    reread = build(output, "m.py")
    edited = next(p for p in reread if p.address == paragraph.address)
    assert comment_at(edited.address, edited.raw_text).text == " ".join(
        filter(None, ["Kept.", closer_line])
    )
    assert f"{close}\n    {adjacent[2:]}\n" in output
    assert output.endswith("    return value\n")


@pytest.mark.parametrize("instruction", ["move", "drop"])
@pytest.mark.parametrize("quote", ['"""', "'''", 'r"""', "r'''"])
@pytest.mark.parametrize("closing_indent", [None, "", "    "])
def test_empty_docstring_removal_leaves_valid_adjacent_code(
    instruction, quote, closing_indent
):
    close = quote[-3:]
    raw = f"    {quote}Move."
    if closing_indent is not None:
        raw += "\n" + closing_indent
    raw += close + ";  value = 1; other = 2"
    source = f"def f():\n{raw}\n    return value + other\n"
    compile(source, "m.py", "exec")
    page = build(source, "m.py")
    paragraph = next(p for p in page if "Move." in p.raw_text)
    if instruction == "move":
        changed = comment_at(paragraph.address, paragraph.raw_text).without_once(
            "Move."
        )
    else:
        changed, problems = derived_change(
            Instruction.DROP,
            {"drop": "Move."},
            paragraph.raw_text,
            address=paragraph.address,
        )
        assert problems == []
    assert changed == ""
    assert galley.reset(page, {paragraph.address.split("@")[1]: None}) == []
    output = compositor.set_page(page)
    namespace = {}
    exec(compile(output, "m.py", "exec"), namespace)
    assert namespace["f"]() == 3
    assert '"""' not in output and "'''" not in output
    assert "\n    value = 1; other = 2\n" in output
    reread = build(output, "m.py")
    assert reread.text == output


def test_a_trailing_block_keeps_its_separator_and_code():
    name = "m.rs"
    source = "let x = 1;  /* Keep. Move.\n             * Ending stays. */\nlet y = 2;\n"
    page = build(source, name)
    paragraph = next(p for p in page if "Keep." in p.raw_text)
    assert "@c" in paragraph.address
    changed = comment_at(paragraph.address, paragraph.raw_text).without_once("Move.")
    assert changed is not None and changed.startswith("  /* ")
    assert galley.reset(page, {paragraph.address.split("@")[1]: changed}) == []
    output = compositor.set_page(page)
    assert output.startswith("let x = 1;  /* ")
    assert output.endswith("let y = 2;\n")
    assert comment_at(paragraph.address, changed).text == "Keep. Ending stays."


def test_crlf_and_final_newline_survive_rewrapping_with_explicit_newline():
    form = comment_at(
        "m.rs@a1", "//! Keep. Move.\r\n//! Ending stays.\r\n", newline="\r\n"
    )
    changed = form.without_once("Move.")
    assert changed is not None
    assert changed.endswith("\r\n")
    assert "\n" not in changed.replace("\r\n", "")


def test_unterminated_crlf_block_comment_closer_moves_up_without_lone_cr():
    form = comment_at("m.rs@b1", "/* a\r\n * b\r\n * c */ /* d */", newline="\r\n")
    changed = form.without_once("c")
    assert changed == "/* a\r\n * b */ /* d */"
    assert "\r" not in changed.replace("\r\n", "")
    single = comment_at("m.rs@b1", "/* a\r\n * b\r\n * c */", newline="\r\n")
    cut = single.fragments[0].cut(4, 5)
    assert cut == "/* a\r\n * b */"


@pytest.mark.parametrize(
    "raw",
    [
        "//// x\n// y\n",
        "/*** x */\n",
        "/**/\n// z\n",
        "/** doc\n * more\n */\n",
        "// a\n\n// b\n",
        "/* a */ /* b */\n",
        "//! inner\n",
    ],
    ids=[
        "four-slashes",
        "slash-three-stars",
        "empty",
        "decorated",
        "gap",
        "one-line",
        "inner",
    ],
)
def test_rust_drop_path_reads_a_paragraph_as_the_page_does(raw):
    page = build(raw + "fn f() {}\n", "m.rs")
    for paragraph in page.paragraphs:
        if paragraph.raw_text.strip():
            form = comment_at(paragraph.address, paragraph.raw_text)
            assert form.text == paragraph.text


def test_rust_drop_keeps_four_slashes_and_two_ordinary_comments():
    raw = "//// x\n// y\n"
    changed, problems = derived_change(
        Instruction.DROP, {"drop": "y"}, raw, address="m.rs@b0"
    )
    assert problems == []
    assert changed == "//// x\n"


def test_nested_block_delimiters_in_prose_remain():
    form = comment_at("m.rs@b1", "/* Keep /* this nested note */. Move. */")
    changed = form.without_once("Move.")
    assert changed is not None
    assert "/* this nested note */" in changed
    assert changed.rstrip().endswith("*/")


@pytest.mark.parametrize("instruction", ["move", "drop"])
@pytest.mark.parametrize(
    "raw, snippet, expected",
    [
        (
            "/* Keep. Move. */\n// Ending stays here.",
            "Move.",
            "/* Keep. */\n// Ending stays here.",
        ),
        (
            "// Keep. Move.\n/* Ending stays here. */",
            "Move.",
            "// Keep.\n/* Ending stays here. */",
        ),
        (
            "/* Keep. Move. */\n/* Ending stays here. */",
            "Move.",
            "/* Keep. */\n/* Ending stays here. */",
        ),
        ("/* *ptr is kept. Move. */", "Move.", "/* *ptr is kept. */"),
        ("/* Move. */\n// Ending stays here.", "Move.", "// Ending stays here."),
    ],
)
def test_removal_keeps_each_comment_fragment(instruction, raw, snippet, expected):
    name = "m.rs"
    page = build(f"x = 1;\n{raw}\ny = 2;\n", name)
    paragraph = next(p for p in page if snippet in p.raw_text)
    if instruction == "move":
        changed = comment_at(paragraph.address, paragraph.raw_text).without_once(
            snippet
        )
    else:
        changed, problems = derived_change(
            Instruction.DROP,
            {"drop": snippet},
            paragraph.raw_text,
            address=paragraph.address,
        )
        assert problems == []
    assert changed == expected
    assert galley.reset(page, {paragraph.address.split("@")[1]: changed}) == []
    output = compositor.set_page(page)
    assert output == f"x = 1;\n{expected}\ny = 2;\n"
    reread = build(output, name)
    assert (
        next(
            p for p in reread if "Ending" in p.raw_text or "*ptr" in p.raw_text
        ).address
        == paragraph.address
    )


@pytest.mark.parametrize(
    "name, raw, snippet, expected",
    [
        (
            "m.rs",
            "/* Keep. Move. */ /* More. */\n// Ending stays.",
            "Move.",
            "/* Keep. */ /* More. */\n// Ending stays.",
        ),
        (
            "m.rs",
            "/* Keep. */ /* Move. */\n// Ending stays.",
            "Move.",
            "/* Keep. */\n// Ending stays.",
        ),
        (
            "m.rs",
            "/* Move. */ /* Keep. */\n// Ending stays.",
            "Move.",
            "/* Keep. */\n// Ending stays.",
        ),
        (
            "m.rs",
            "/* Keep.\n   Move. */ // Ending stays.",
            "Move.",
            "/* Keep. */ // Ending stays.",
        ),
    ],
    ids=[
        "rs-inside-the-first",
        "rs-the-whole-second",
        "rs-the-whole-first",
        "rs-closer-then-line",
    ],
)
def test_removal_keeps_each_comment_on_a_line(name, raw, snippet, expected):
    code = ("let x = 1;", "let y = 2;")
    page = build(f"{code[0]}\n{raw}\n{code[1]}\n", name)
    paragraph = next(p for p in page if snippet in p.raw_text)
    changed = comment_at(paragraph.address, paragraph.raw_text).without_once(snippet)
    assert changed == expected
    assert galley.reset(page, {paragraph.address.split("@")[1]: changed}) == []
    assert compositor.set_page(page) == f"{code[0]}\n{expected}\n{code[1]}\n"


@pytest.mark.parametrize(
    "name, source, expected",
    [
        (
            "m.rs",
            "const X: i32 = 1 / /* Move. */ /* Keep. */\n    2;\n",
            "const X: i32 = 1 / /* Keep. */\n    2;\n",
        ),
        (
            "m.rs",
            "const X: i32 = 1; /* Move. */ /* Keep. */\n",
            "const X: i32 = 1; /* Keep. */\n",
        ),
        (
            "m.rs",
            "fn f() {\n    /* Move. */ /* Keep. */\n    // Ending stays.\n}\n",
            "fn f() {\n    /* Keep. */\n    // Ending stays.\n}\n",
        ),
    ],
    ids=[
        "rs-after-an-operator",
        "rs-after-code",
        "rs-indented",
    ],
)
def test_removing_the_first_comment_of_a_line_keeps_the_space_before_it(
    name, source, expected
):
    page = build(source, name)
    paragraph = next(p for p in page if "Move." in p.raw_text)
    changed = comment_at(
        paragraph.address, paragraph.raw_text, anchor=paragraph.anchor
    ).without_once("Move.")
    assert galley.reset(page, {paragraph.address.split("@")[1]: changed}) == []
    output = compositor.set_page(page)
    assert output == expected
    assert proof_setter._prove(name, source, output, Path(name)) is None


@pytest.mark.parametrize(
    "source, snippet, expected",
    [
        (
            "{x} /* A. */ /* B. */ /* C. */\n{y}\n",
            "B.",
            "{x} /* A. */ /* C. */\n{y}\n",
        ),
        (
            "{x} /* A. */ /* B. */ /* C. */\n{y}\n",
            "C.",
            "{x} /* A. */ /* B. */\n{y}\n",
        ),
        (
            "{x}\n    /* A. */ /* B. */ /* C. */\n{y}\n",
            "B.",
            "{x}\n    /* A. */ /* C. */\n{y}\n",
        ),
    ],
    ids=["the-middle", "the-last", "the-middle-of-a-whole-line"],
)
def test_removing_one_of_three_comments_on_a_line_keeps_the_others_apart(
    source, snippet, expected
):
    name = "m.rs"
    x = "const X: i32 = 1;"
    y = "const Y: i32 = 2;"
    source = source.format(x=x, y=y)
    page = build(source, name)
    paragraph = next(p for p in page if snippet in p.raw_text)
    changed = comment_at(
        paragraph.address, paragraph.raw_text, anchor=paragraph.anchor
    ).without_once(snippet)
    assert galley.reset(page, {paragraph.address.split("@")[1]: changed}) == []
    output = compositor.set_page(page)
    assert output == expected.format(x=x, y=y)
    assert proof_setter._prove(name, source, output, Path(name)) is None


@pytest.mark.parametrize(
    "raw, snippet, expected",
    [
        (
            "/* a */ /* b */ /* c */\n// next\n",
            "b c",
            "/* a */\n// next\n",
        ),
        (
            "/* a */ /* b */ /* c */",
            "b c",
            "/* a */",
        ),
        (
            "    /* a */ /* b */\n    // next\n",
            "a b",
            "    // next\n",
        ),
    ],
    ids=["two-emptied-end-the-line", "at-the-end-of-the-text", "whole-line-emptied"],
)
def test_two_emptied_comments_leave_the_lines_around_them(raw, snippet, expected):
    address = "m.rs@b1"
    assert comment_at(address, raw).without_once(snippet) == expected


@pytest.mark.parametrize("instruction", ["move", "drop"])
def test_removal_keeps_blank_lines_between_comment_forms(instruction):
    address = "m.rs@b1"
    raw = "/* Keep. Move. */\n\n// Ending stays here."
    if instruction == "move":
        changed = comment_at(address, raw).without_once("Move.")
    else:
        changed, problems = derived_change(
            Instruction.DROP, {"drop": "Move."}, raw, address=address
        )
        assert problems == []
    assert changed == "/* Keep. */\n\n// Ending stays here."


def test_move_matches_across_fragment_boundaries():
    address = "m.rs@b1"
    raw = "/* Keep. Move this */\n// sentence. Ending stays."
    changed = comment_at(address, raw).without_once("Move this sentence.")
    assert changed == "/* Keep. */\n// Ending stays."


def test_drop_uses_the_raw_location_when_unwrapped_prose_repeats():
    address = "m.rs@b1"
    raw = "/* Same. */\n// Same."
    changed, problems = derived_change(
        Instruction.DROP, {"drop": "/* Same. */"}, raw, address=address
    )
    assert problems == []
    assert changed == "// Same."
    assert comment_at(address, raw).without_once("Same.") is None


def test_wrapping_after_a_blank_keeps_the_line_comment_marker():
    name = "m.rs"
    raw = "/* Kept. */\n\n// Move. Ending stays here.\n// More retained prose."
    form = comment_at(f"{name}@b1", raw)
    assert form.text == "Kept. Move. Ending stays here. More retained prose."
    changed = form.without_once("Move.")
    assert changed is not None
    page = build(f"x = 1;\n{raw}\ny = 2;\n", name)
    paragraph = next(p for p in page if "Move." in p.raw_text)
    assert galley.reset(page, {paragraph.address.split("@")[1]: changed}) == []
    output = compositor.set_page(page)
    reread = build(output, name)
    assert reread.cues.reading == page.cues.reading
    assert "// Ending stays here." in output


@pytest.mark.parametrize("instruction", ["move", "drop"])
@pytest.mark.parametrize(
    "name,raw,snippet,expected",
    [
        pytest.param(
            "m.rs",
            "/// Keep. Move.\n// Ending stays.",
            "Move.",
            "/// Keep.\n// Ending stays.",
        ),
        ("m.rs", "/*\n*ptr is kept. Move.\n*/", "*ptr is kept.", "/*\nMove.\n*/"),
        (
            "m.py",
            "# Keep. Move.\n#\n#\n# Ending stays.",
            "Move.",
            "# Keep.\n#\n#\n# Ending stays.",
        ),
    ],
)
def test_removal_respects_marker_and_closer_boundaries(
    instruction, name, raw, snippet, expected
):
    page = build(f"x = 1;\n{raw}\ny = 2;\n", name)
    paragraph = next(p for p in page if snippet in p.raw_text)
    if instruction == "move":
        changed = comment_at(paragraph.address, paragraph.raw_text).without_once(
            snippet
        )
    else:
        changed, problems = derived_change(
            Instruction.DROP,
            {"drop": snippet},
            paragraph.raw_text,
            address=paragraph.address,
        )
        assert problems == []
    assert changed == expected


def test_removal_retains_unmarked_blanks_between_line_comments():
    raw = "// Keep. Move.\n\n\n// Ending stays."
    assert comment_at("m.rs@b1", raw).without_once("Move.") == (
        "// Keep.\n\n\n// Ending stays."
    )


@pytest.mark.parametrize("instruction", ["move", "drop"])
@pytest.mark.parametrize("blank", [" ", "\t", "  \n\t"])
def test_block_removal_retains_padded_separators(instruction, blank):
    name = "m.rs"
    raw = f"/* Keep. Move. */\n{blank}\n// Ending stays."
    page = build(f"x = 1;\n{raw}\ny = 2;\n", name)
    paragraph = next(p for p in page if "Move." in p.raw_text)
    form = comment_at(paragraph.address, paragraph.raw_text)
    assert form.text == "Keep. Move. Ending stays."
    if instruction == "move":
        changed = form.without_once("Move.")
    else:
        changed, problems = derived_change(
            Instruction.DROP,
            {"drop": "Move."},
            paragraph.raw_text,
            address=paragraph.address,
        )
        assert problems == []
    assert changed == f"/* Keep. */\n{blank}\n// Ending stays."


@pytest.mark.parametrize("empty", ["/**/", "/* */", "/** */"])
def test_empty_blocks_do_not_interrupt_a_snippet(empty):
    name = "m.rs"
    raw = f"// Move this\n{empty}\n// sentence. Ending."
    page = build(f"x = 1;\n{raw}\ny = 2;\n", name)
    paragraph = next(p for p in page if "Move this" in p.raw_text)
    form = comment_at(paragraph.address, paragraph.raw_text)
    assert form.text == "Move this sentence. Ending."
    assert form.without_once("Move this sentence.") == "// Ending."


@pytest.mark.parametrize("instruction", ["move", "drop"])
def test_literal_bullets_survive_removal(instruction):
    name = "m.py"
    source = 'def f():\n    """\n    * Keep. Move.\n    """\n    return 1\n'
    expected = '    """\n    * Keep.\n    """'
    page = build(source, name)
    paragraph = next(p for p in page if "Move." in p.raw_text)
    if instruction == "move":
        changed = comment_at(paragraph.address, paragraph.raw_text).without_once(
            "Move."
        )
    else:
        changed, problems = derived_change(
            Instruction.DROP,
            {"drop": "Move."},
            paragraph.raw_text,
            address=paragraph.address,
        )
        assert problems == []
    assert changed == expected
    assert galley.reset(page, {paragraph.address.split("@")[1]: changed}) == []
    reread = build(compositor.set_page(page), name)
    remainder = next(p for p in reread if "Keep." in p.raw_text)
    assert remainder.address == paragraph.address
    assert comment_at(remainder.address, remainder.raw_text).text == "* Keep."


def test_removal_keeps_a_long_word_intact():
    raw = "# abcdefghijklmnopqrstuvwxyz\n# Move. End."
    assert comment_at("pkg:m.py@b1", raw).without_once("Move.") == (
        "# abcdefghijklmnopqrstuvwxyz\n# End."
    )


def test_an_emptied_block_with_padded_separators_leaves_no_delimiters():
    address = "m.rs@b1"
    raw = "/* Move. */\n \n\t\n// Ending stays."
    assert comment_at(address, raw).without_once("Move.") == "// Ending stays."
    changed, problems = derived_change(
        Instruction.DROP, {"drop": "Move."}, raw, address=address
    )
    assert problems == [] and changed == "// Ending stays."


def test_a_raw_drop_spanning_an_empty_block_keeps_only_the_remaining_prose():
    address = "m.rs@b1"
    raw = "// Move this\n/**/\n// sentence. Ending."
    changed, problems = derived_change(
        Instruction.DROP,
        {"drop": "Move this\n/**/\n// sentence."},
        raw,
        address=address,
    )
    assert problems == [] and changed == "// Ending."


def test_trailing_rewrapping_counts_the_carried_code_anchor():
    name = "m.rs"
    source = (
        "let value = 100; /* Kept. Move.\n * Longer ending stays here. */\nlet y = 2;\n"
    )
    page = build(source, name)
    paragraph = next(p for p in page if "Move." in p.raw_text)
    form = comment_at(paragraph.address, paragraph.raw_text, anchor=paragraph.anchor)
    changed = form.without_once("Move.")
    assert changed is not None
    assert galley.reset(page, {paragraph.address.split("@")[1]: changed}) == []
    output = compositor.set_page(page)
    assert max(map(len, output.splitlines())) <= max(map(len, source.splitlines()))


def _assert_wrapped_sentence_round_trip(
    tmp_path,
    *,
    role,
    instruction,
    name,
    raw,
    quote,
    dest,
    placement,
):
    if placement == "a":
        source = (
            f"def f():\n    {raw}\n    return 0\ny = 1\n"
            f"{dest} Destination stays.\nz = 2\n"
        )
        expected_anchors = ["def f():", "    return 0", "y = 1", "z = 2"]
    elif placement == "c":
        source = f"x = 0 {raw}\ny = 1\n{dest} Destination stays.\nz = 2\n"
        expected_anchors = ["x = 0", "y = 1", "z = 2"]
    elif placement == "f":
        source = f"x = 0\n{dest} Destination stays.\ny = 1\nz = 2\n{raw}\n"
        expected_anchors = ["x = 0", "y = 1", "z = 2"]
    else:
        source = f"x = 0\n{raw}\ny = 1\n{dest} Destination stays.\nz = 2\n"
        expected_anchors = ["x = 0", "y = 1", "z = 2"]
    (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / name).write_text(source, encoding="utf-8", newline="\n")
    page = build(source, name)
    binder = bind([page], read_from={"root": str(tmp_path)})
    loaded, problems = Binder.deserialize("binder", binder.serialize())
    assert problems == [] and loaded is not None
    origin = next(p for p in loaded.paragraphs if "Move this" in p.raw_text)
    if placement != "b":
        assert f"@{placement}" in origin.address
    destination = next(p for p in loaded.paragraphs if "Destination" in p.raw_text)
    copy = seed(loaded, role)
    entry = {
        "address": origin.address,
        "instruction": instruction,
        "reason": "This sentence belongs at the destination.",
        "sources": [{"cite": f"{name}:1"}],
    }
    if instruction == "move":
        entry.update(
            claim={"from": origin.address, "to": destination.address},
            change="Move this sentence.",
            raw_text=f"{dest} Destination stays. Move this sentence.",
        )
    else:
        entry["claim"] = {"drop": quote}
    placed, problems = fill(copy, entry, tmp_path)
    assert problems == [] and placed is not None
    mark, problems = read_mark(origin.address, placed)
    assert problems == [] and mark is not None
    docket = transcribe_copy(returned(copy), tmp_path).docket
    drafted, refused = proof_setter.run(
        docket, tmp_path, tmp_path.parent / (tmp_path.name + "-draft")
    )
    assert refused == [] and len(drafted) == 1
    output = drafted[0].draft.read_text(encoding="utf-8")
    again = build(output, name)
    remainder = next(p for p in again if p.address == origin.address)
    assert (
        comment_at(remainder.address, remainder.raw_text).text == "Kept. Ending stays."
    )
    assert [p.anchor for p in again if "@c" in p.address] == expected_anchors
    assert (tmp_path / name).read_text(encoding="utf-8") == source


@pytest.mark.parametrize("instruction", ["move", "drop"])
@pytest.mark.parametrize(
    "name,raw,quote,dest,placement",
    [
        (
            "m.py",
            "# Kept. Move this\n# sentence. Ending stays.",
            " Move this\n# sentence.",
            "#",
            "b",
        ),
        pytest.param(
            "m.rs",
            "// Kept. Move this\n// sentence.\n\n\n/// Ending stays.",
            " Move this\n// sentence.",
            "//",
            "b",
        ),
        pytest.param(
            "one/m.rs",
            "// Kept. Move this\n// sentence. Ending stays.",
            " Move this\n// sentence.",
            "//",
            "b",
        ),
        pytest.param(
            "two/m.rs",
            "//! Kept. Move this\n//! sentence. Ending stays.",
            " Move this\n//! sentence.",
            "//",
            "b",
        ),
        (
            "m.py",
            '"""Kept. Move this\n    sentence. Ending stays."""',
            " Move this\n    sentence.",
            "#",
            "a",
        ),
        (
            "three/m.rs",
            "/* Kept. Move this\n * sentence. */\n// Ending stays.",
            " Move this\n * sentence.",
            "//",
            "b",
        ),
        (
            "four/m.rs",
            "/* Kept. Move this\n * sentence. Ending stays. */",
            " Move this\n * sentence.",
            "//",
            "c",
        ),
    ],
)
def test_mark_check_and_proof_agree_for_wrapped_sentences(
    tmp_path, instruction, name, raw, quote, dest, placement
):
    _assert_wrapped_sentence_round_trip(
        tmp_path,
        role="block-context",
        instruction=instruction,
        name=name,
        raw=raw,
        quote=quote,
        dest=dest,
        placement=placement,
    )


def test_ownership_context_wrapped_move_on_f_place_agrees_across_mark_check_and_proof(
    tmp_path,
):
    _assert_wrapped_sentence_round_trip(
        tmp_path,
        role="ownership-context",
        instruction="move",
        name="m.py",
        raw="# Kept. Move this\n# sentence. Ending stays.",
        quote="Move this\n# sentence.",
        dest="#",
        placement="f",
    )


def test_drop_on_f_place_is_refused(tmp_path):
    name = "m.py"
    raw = "# Kept. Move this\n# sentence. Ending stays."
    source = f"x = 0\n# Destination stays.\ny = 1\nz = 2\n{raw}\n"
    (tmp_path / name).write_text(source, encoding="utf-8", newline="\n")
    page = build(source, name)
    binder = bind([page], read_from={"root": str(tmp_path)})
    copy = seed(binder, "block-context")
    origin = next(p for p in binder.paragraphs if "Move this" in p.raw_text)
    assert "@f" in origin.address
    placed, problems = fill(
        copy,
        {
            "address": origin.address,
            "instruction": "drop",
            "reason": "Testing f-place refusal.",
            "sources": [{"cite": f"{name}:1"}],
            "claim": {"drop": " Move this\n# sentence."},
        },
        tmp_path,
    )
    assert placed is None
    assert any("not admitted on an f place" in line for line in problems), problems


@pytest.mark.parametrize(
    "origin_name,dest_name",
    [
        pytest.param("m.py", "m.rs"),
        pytest.param("m.rs", "m.py"),
    ],
)
@pytest.mark.parametrize("existing", [False, True])
def test_cross_language_move_sets_the_supplied_destination_form(
    tmp_path, origin_name, dest_name, existing
):
    def source_for(name, raw):
        if name.endswith(".rs"):
            return f"fn main() {{\n    let x = 1;\n{raw}    let y = 2;\n}}\n"
        return f"x = 1\n{raw}y = 2\n"

    origin_marker = "//" if origin_name.endswith(".rs") else "#"
    dest_marker = "//" if dest_name.endswith(".rs") else "#"
    origin_source = source_for(origin_name, f"{origin_marker} Kept. Move.\n")
    dest_source = source_for(
        dest_name, f"{dest_marker} Destination stays.\n" if existing else ""
    )
    supplied = (
        "/* Destination stays. Move. */"
        if dest_name.endswith(".rs")
        else "# Destination stays. Move."
    )
    for name, source in [(origin_name, origin_source), (dest_name, dest_source)]:
        (tmp_path / name).write_text(source, encoding="utf-8", newline="\n")
    pages = [build(origin_source, origin_name), build(dest_source, dest_name)]
    binder = bind(pages, read_from={"root": str(tmp_path)})
    loaded, problems = Binder.deserialize("binder", binder.serialize())
    assert problems == [] and loaded is not None
    origin = next(p for p in loaded.paragraphs if "Kept." in p.raw_text)
    destination = next(
        p
        for p in pages[1]
        if "@b" in p.address and ("let y" in p.anchor or p.anchor == "y = 2")
    )
    assert bool(destination.raw_text) is existing
    copy = seed(loaded, "block-context")
    placed, problems = fill(
        copy,
        {
            "address": origin.address,
            "instruction": "move",
            "reason": "This sentence belongs at the destination.",
            "sources": [{"cite": f"{origin_name}:1"}],
            "claim": {"from": origin.address, "to": destination.address},
            "change": "Move.",
            "raw_text": supplied,
        },
        tmp_path,
    )
    assert problems == [] and placed is not None
    drafted, refused = proof_setter.run(
        transcribe_copy(returned(copy), tmp_path).docket,
        tmp_path,
        tmp_path.parent / (tmp_path.name + "-draft"),
    )
    assert refused == [] and len(drafted) == 2
    outputs = {p.draft.name: p.draft.read_text(encoding="utf-8") for p in drafted}
    assert outputs[origin_name] == source_for(origin_name, f"{origin_marker} Kept.\n")
    reread = build(outputs[dest_name], dest_name)
    edited = next(p for p in reread if p.address == destination.address)
    assert edited.raw_text == supplied
    assert [p.anchor for p in reread if "@c" in p.address] == [
        p.anchor for p in pages[1] if "@c" in p.address
    ]
    for name, original in [(origin_name, origin_source), (dest_name, dest_source)]:
        assert (tmp_path / name).read_text(encoding="utf-8") == original


@pytest.mark.parametrize("prose", ["Kept.", "Move. Move."])
def test_refused_move_leaves_the_edit_copy_unchanged(tmp_path, prose):
    source = f"x = 1\n# {prose}\ny = 2\n# Destination stays.\nz = 3\n"
    (tmp_path / "m.py").write_text(source, encoding="utf-8")
    page = build(source, "m.py")
    binder = bind([page], read_from={"root": str(tmp_path)})
    copy = seed(binder, "block-context")
    before = deepcopy(copy)
    origin = next(p for p in page if p.raw_text == f"# {prose}")
    destination = next(p for p in page if "Destination stays." in p.raw_text)
    placed, problems = fill(
        copy,
        {
            "address": origin.address,
            "instruction": "move",
            "reason": "This sentence belongs at the destination.",
            "sources": [{"cite": "m.py:1"}],
            "claim": {"from": origin.address, "to": destination.address},
            "change": "Move.",
            "raw_text": "# Destination stays. Move.",
        },
        tmp_path,
    )
    assert placed is None
    assert any("snippet is not in the origin's paragraph" in p for p in problems)
    assert copy == before
    assert (tmp_path / "m.py").read_text(encoding="utf-8") == source


# `0.2.4-a-mark-lands-as-written` P1, mark-defects T35: a removal rewrites only
# the lines it touches. The 2026-11-08 self-run lost an `Args:` section, an
# indented usage block and a `#:` run's prefixes to a whole-paragraph rewrap.

ARGS_DOCSTRING = (
    '    """Summary line of the function.\n'
    "\n"
    "    A rule paragraph that stays. A sentence that goes away.\n"
    "\n"
    "    Args:\n"
    "        name: what it is, and any constraint the signature\n"
    "            cannot express.\n"
    '    """'
)


def test_a_drop_in_a_docstring_keeps_its_args_section():
    changed, problems = derived_change(
        Instruction.DROP,
        {"drop": " A sentence that goes away."},
        ARGS_DOCSTRING,
        address="m.py@a1",
    )
    assert problems == []
    assert changed == ARGS_DOCSTRING.replace(" A sentence that goes away.", "")


USAGE_DOCSTRING = (
    '"""The `mark` command: one ruling, placed from the console.\n'
    "\n"
    "    comment_review mark --edit-copy COPY --address ADDRESS \\n"
    '        --reason "..." --cite pkg/mod.py:12\n'
    "\n"
    "The flow is `flows.fill`. A rule paragraph, with history. It parses the\n"
    "console.\n"
    '"""'
)


def test_a_drop_beside_a_usage_block_leaves_the_block_byte_identical():
    changed, problems = derived_change(
        Instruction.DROP,
        {"drop": " A rule paragraph, with history."},
        USAGE_DOCSTRING,
        address="m.py@a0",
    )
    assert problems == []
    kept, rest = USAGE_DOCSTRING.split("The flow is", 1)
    assert changed is not None
    assert changed.startswith(kept)
    assert changed.endswith('"""')
    assert comment_at("m.py@a0", changed).text.endswith(
        "The flow is `flows.fill`. It parses the console."
    )


COLON_RUN = (
    "#: Exit codes a caller branches on. A sentence of history goes. The\n"
    "#: second line stays as it is.\n"
    "#: And so does the third.\n"
)


def test_a_drop_in_a_colon_comment_run_keeps_every_prefix():
    changed, problems = derived_change(
        Instruction.DROP,
        {"drop": " A sentence of history goes."},
        COLON_RUN,
        address="m.py@b1",
    )
    assert problems == []
    assert changed is not None
    lines = changed.splitlines()
    assert all(line.startswith("#: ") for line in lines)
    assert lines[1:] == COLON_RUN.splitlines()[1:]
    assert lines[0] == "#: Exit codes a caller branches on. The"


def test_a_removal_rewritten_across_lines_keeps_crlf_with_explicit_newline():
    raw = (
        "# The first sentence here stays. Remove this one. The\r\n"
        "# second line runs on to a long and wordy end of the comment.\r\n"
    )
    changed = comment_at("m.py@b1", raw, newline="\r\n").without_once(
        "Remove this one. The second"
    )
    assert changed is not None
    assert changed.count("\n") == changed.count("\r\n")
    assert comment_at("m.py@b1", changed, newline="\r\n").text == (
        "The first sentence here stays. line runs on to a long and wordy end of the"
        " comment."
    )


def test_comment_form_does_not_guess_crlf_without_newline_argument():
    from pathlib import Path

    from comment_review.reading.comment import comment_form
    from comment_review.reading.series import Series

    raw = '    """first\r\n    second"""; x = 1\r\n'
    inferred = comment_form(Path("m.py"), Series.DECLARED, raw)
    assert inferred.fragments[0].suffix == "\n    x = 1\r\n"
    explicit = comment_form(Path("m.py"), Series.DECLARED, raw, newline="\r\n")
    assert explicit.fragments[0].suffix == "\r\n    x = 1\r\n"


def test_a_drop_of_a_block_comments_first_line_brings_the_next_line_up():
    raw = "/* Gone.\n * Kept here.\n * And here. */\n"
    changed = comment_at("m.rs@b1", raw).without_once("Gone.")
    assert changed == "/* Kept here.\n * And here. */\n"


def test_a_drop_of_a_block_comments_first_line_takes_the_blank_below_it():
    raw = "/* Gone.\n *\n * Kept. */\n"
    changed = comment_at("m.rs@b1", raw).without_once("Gone.")
    assert changed == "/* Kept. */\n"


def test_a_drop_of_a_docstrings_last_paragraph_takes_the_blank_above_it():
    raw = '    """Head.\n\n    Tail paragraph.\n    """\n'
    changed = comment_at("m.py@a1", raw).without_once("Tail paragraph.")
    assert changed == '    """Head.\n    """\n'


def test_a_drop_of_a_comments_last_paragraph_takes_the_blank_above_it():
    changed = comment_at("m.py@b1", "# Kept.\n#\n# Gone.\n").without_once("Gone.")
    assert changed == "# Kept.\n"


def test_a_drop_of_a_comments_first_paragraph_takes_the_blank_below_it():
    changed = comment_at("m.py@b1", "# Gone.\n#\n# Kept.\n").without_once("Gone.")
    assert changed == "# Kept.\n"
