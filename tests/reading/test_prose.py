"""Direct unit tests for `comment_review.reading.prose`."""

from pathlib import Path

from comment_review.reading.comment import Fragment, comment_form
from comment_review.reading.prose import (
    CommentProjection,
    FragmentLayout,
    ProjectedToken,
    ProseRun,
    fold_sections,
    fragment_paragraphs,
    freeform_comment_block_at,
    freeform_paragraphs,
    normalize_prose,
    project_comment,
    prose_sentences,
    wrap_key,
)
from comment_review.reading.series import Series
from comment_review.reading.source import BodyLine


def test_fragment_paragraphs_folds_docstring_and_field_boundaries():
    raw = (
        '    """The cache holds one entry\n'
        "    per page in memory.\n\n"
        "    Args:\n"
        "        limit: maximum pages\n"
        "            kept in cache.\n"
        '    """'
    )
    comment = comment_form(Path("m.py"), Series.of("a0"), raw, "def f(limit):")
    paragraphs = [
        p for fragment in comment.fragments for p in fragment_paragraphs(fragment)
    ]
    assert paragraphs == [
        "The cache holds one entry per page in memory.",
        "Args:",
        "limit: maximum pages kept in cache.",
    ]


def test_fragment_paragraphs_folds_rust_line_and_block_comments():
    raw = (
        "/// The cache holds one entry\n"
        "/// per page in memory.\n"
        "/*\n"
        " * Secondary note wrapped\n"
        " * across two lines.\n"
        " */"
    )
    comment = comment_form(Path("lib.rs"), Series.of("a1"), raw, "fn f() -> i32 { 1 }")
    paragraphs = [
        p for fragment in comment.fragments for p in fragment_paragraphs(fragment)
    ]
    assert paragraphs == [
        "The cache holds one entry per page in memory.",
        "Secondary note wrapped across two lines.",
    ]


def test_fragment_paragraphs_returns_whole_text_when_positions_differ():
    fragment = Fragment(
        raw_text='"a" "b"',
        text="ab",
        paragraphs=("ab",),
        rest="",
        positions=(1,),
    )
    assert fragment_paragraphs(fragment) == ["ab"]


def test_freeform_paragraphs_folds_markdown_prose_headings_quotes_and_comments():
    text = (
        "# Heading\n\n"
        "The cache holds one entry\n"
        "per page in memory.\n\n"
        "> Quoted note wrapped\n"
        "> across two lines.\n\n"
        "<!-- HTML note\n"
        "     wrapped across lines. -->\n"
    )
    assert freeform_paragraphs("notes.md", text) == [
        "Heading",
        "The cache holds one entry per page in memory.",
        "Quoted note wrapped across two lines.",
        "HTML note wrapped across lines.",
    ]


def test_freeform_paragraphs_handles_named_prose_files_and_fences():
    text = "First line\nsecond line.\n\n```\ncode\nline\n```\n"
    assert freeform_paragraphs("README", text) == [
        "First line second line.",
        "```",
        "code",
        "line",
        "```",
    ]


def test_freeform_paragraphs_extracts_line_and_delimited_comments():
    c_text = (
        "#include <stdio.h>\n"
        "/* The cache holds one\n"
        "   entry per page. */\n"
        "/**/\n"
        "int x = 1; // Inline note.\n"
    )
    assert freeform_paragraphs("cache.c", c_text) == [
        "The cache holds one entry per page.",
        "Inline note.",
    ]
    sh_text = "#!/bin/sh\n# Keep one entry\n# per page.\necho ok\n"
    assert freeform_paragraphs("run.sh", sh_text) == ["Keep one entry per page."]
    sql_text = "-- Store one entry\n-- per page.\nSELECT 1;\n"
    assert freeform_paragraphs("query.sql", sql_text) == ["Store one entry per page."]


def test_prose_sentences_and_normalize_prose():
    assert normalize_prose("  one\n\t two   three.  ") == "one two three."
    assert prose_sentences(["First\tsentence.   Second sentence!  Third?", "   "]) == [
        "First sentence.",
        "Second sentence!",
        "Third?",
    ]


def test_fold_sections_treats_inline_triple_backtick_span_as_prose():
    lines = (
        BodyLine(0, "```example``` is an"),
        BodyLine(0, "inline span."),
    )
    sections = fold_sections(lines)
    assert sections == (
        (ProseRun(verbatim=False, text="```example``` is an inline span."),),
    )
    assert sections[0][0].lines == lines


def test_fold_sections_keeps_nested_four_backtick_fence_and_blank_line_verbatim():
    lines = (
        BodyLine(0, "````markdown"),
        BodyLine(0, "```python"),
        BodyLine(0, "x = 1"),
        BodyLine(0, ""),
        BodyLine(0, "```"),
        BodyLine(0, "````"),
    )
    sections = fold_sections(lines)
    expected_text = "````markdown\n```python\nx = 1\n\n```\n````"
    assert sections == ((ProseRun(verbatim=True, text=expected_text),),)
    assert sections[0][0].lines == lines


def test_fold_sections_folds_tab_indented_hanging_bullet_continuation():
    raw = "# - first item\n# \tcontinues here.\n"
    comment = comment_form(Path("m.py"), Series.GAP, raw)
    fragment = comment.fragments[0]
    sections = fold_sections(fragment.body_lines)
    assert sections == (
        (ProseRun(verbatim=False, text="- first item continues here."),),
    )
    assert sections[0][0].lines == fragment.body_lines


def test_body_line_preserves_negative_outdent_and_lossless_prefix():
    raw = '    """Summary.\n\n  Outdented.\n    Normal.\n    """'
    comment = comment_form(Path("m.py"), Series.DECLARED, raw)
    lines = comment.fragments[0].body_lines
    outdented = next(line for line in lines if "Outdented." in line.raw)
    normal = next(line for line in lines if "Normal." in line.raw)
    assert outdented.indent == -2
    assert outdented.raw_prefix + outdented.raw == "  Outdented."
    assert normal.indent == 0
    assert normal.raw_prefix + normal.raw == "    Normal."


def test_fold_sections_splits_prose_returning_after_indented_verbatim_run():
    lines = (
        BodyLine(0, "Lead prose."),
        BodyLine(4, "    code()"),
        BodyLine(0, "Trailing prose."),
    )
    sections = fold_sections(lines)
    assert sections == (
        (
            ProseRun(verbatim=False, text="Lead prose."),
            ProseRun(verbatim=True, text="    code()"),
            ProseRun(verbatim=False, text="Trailing prose."),
        ),
    )


def test_fold_sections_standalone_ellipsis_does_not_latch_doctest():
    lines = (
        BodyLine(0, "..."),
        BodyLine(0, "Ordinary prose after ellipsis."),
    )
    sections = fold_sections(lines)
    assert sections == (
        (
            ProseRun(verbatim=True, text="..."),
            ProseRun(verbatim=False, text="Ordinary prose after ellipsis."),
        ),
    )


def test_python_docstring_with_trailing_code_on_next_line_is_unparsed():
    for raw in ('    """Doc."""\n    x = 1\n', '    "First " "second."\n    x = 1\n'):
        comment = comment_form(Path("m.py"), Series.DECLARED, raw)
        assert comment.fragments[0].delimiter.kind == "unparsed"
        assert comment.fragments[0].can_splice is False


def test_python_docstring_with_leading_blank_line_extracts_prose():
    raw = '\n    """Doc."""\n'
    comment = comment_form(Path("m.py"), Series.DECLARED, raw)
    assert comment.text == "Doc."
    literal = next(p for p in comment.fragments if p.text)
    assert literal.delimiter.kind == "literal"
    assert literal.delimiter.opener == '"""'
    assert literal.delimiter.closer == '"""'
    assert literal.can_splice is True


def test_single_literal_escape_controls_can_splice():
    escaped = comment_form(Path("m.py"), Series.DECLARED, '    """First.\\nSecond."""')
    assert escaped.fragments[0].can_splice is False
    quoted = comment_form(Path("m.py"), Series.DECLARED, '    "Say \\"hi\\"."')
    assert quoted.fragments[0].can_splice is False
    raw_lit = comment_form(Path("m.py"), Series.DECLARED, '    r"""First.\\nSecond."""')
    assert raw_lit.fragments[0].can_splice is True
    plain = comment_form(Path("m.py"), Series.DECLARED, '    """Plain doc."""')
    assert plain.fragments[0].can_splice is True


def test_rust_double_slash_colon_keeps_double_slash_opener():
    comment = comment_form(Path("lib.rs"), Series.GAP, "//: note\n//: more\n")
    fragment = comment.fragments[0]
    assert fragment.delimiter.kind == "line"
    assert fragment.delimiter.opener == "//"


def test_project_comment_exposes_layout_tokens_and_wrap_key():
    raw = '    """First line\n    second line.\n    """\n'
    proj = project_comment("m.py@a1", "def f():", raw)
    assert isinstance(proj, CommentProjection)
    assert proj.valid_comment is True
    assert proj.can_splice is True
    assert len(proj.fragments) == 1
    assert isinstance(proj.fragments[0], FragmentLayout)
    assert all(isinstance(tok, ProjectedToken) for tok in proj.tokens)
    semantics = [tok.semantic for tok in proj.tokens]
    assert semantics == [
        ("WORD", "First"),
        ("SOFT_SEP",),
        ("WORD", "line"),
        ("SOFT_SEP",),
        ("WORD", "second"),
        ("SOFT_SEP",),
        ("WORD", "line."),
    ]
    rewrapped = '    """First\n    line second line.\n    """\n'
    assert wrap_key("m.py@a1", "def f():", raw) == wrap_key(
        "m.py@a1", "def f():", rewrapped
    )


def test_project_comment_marks_empty_and_unparsed_invalid_and_escaped_unspliceable():
    empty = project_comment("m.py@b1", "x = 1", "")
    assert empty.valid_comment is False
    assert empty.can_splice is False
    assert wrap_key("m.py@b1", "x = 1", "") == ("RAW", "")

    unparsed_raw = '    """Doc."""\n    x = 1\n'
    unparsed = project_comment("m.py@a1", "def f():", unparsed_raw)
    assert unparsed.valid_comment is False
    assert unparsed.can_splice is False
    assert wrap_key("m.py@a1", "def f():", unparsed_raw) == ("RAW", unparsed_raw)

    escaped = project_comment("m.py@a1", "def f():", '    """Line\\nTwo."""\n')
    assert escaped.valid_comment is True
    assert escaped.can_splice is False


def test_project_comment_preserves_unicode_space_separator_alignment():
    proj = project_comment("m.py@b1", "x = 1", "# alpha\u00a0beta gamma\n")
    assert [tok.semantic for tok in proj.tokens] == [
        ("WORD", "alpha"),
        ("SOFT_SEP",),
        ("WORD", "beta"),
        ("SOFT_SEP",),
        ("WORD", "gamma"),
    ]
    assert [tok.raw for tok in proj.tokens if tok.semantic == ("SOFT_SEP",)] == [
        "\u00a0",
        " ",
    ]


def test_freeform_comment_block_at_scopes_line_delimited_and_prose_blocks():
    js_text = (
        "// First wrapped\n"
        "// sentence.\n"
        "//\n"
        "// Second sentence.\n"
        "const x = 1; // Inline note.\n"
    )
    assert freeform_comment_block_at("a.js", js_text, 1) == "First wrapped sentence."
    assert freeform_comment_block_at("a.js", js_text, 2) == "First wrapped sentence."
    assert freeform_comment_block_at("a.js", js_text, 3) == ""
    assert freeform_comment_block_at("a.js", js_text, 4) == "Second sentence."
    assert freeform_comment_block_at("a.js", js_text, 5) == "Inline note."
    assert freeform_comment_block_at("a.js", js_text, 99) == ""

    c_text = "/*\n * Moved para.\n *\n * Other para.\n */\nint a = 1;\n"
    assert freeform_comment_block_at("a.c", c_text, 1) == "Moved para.\0Other para."
    assert freeform_comment_block_at("a.c", c_text, 2) == "Moved para."
    assert freeform_comment_block_at("a.c", c_text, 3) == ""
    assert freeform_comment_block_at("a.c", c_text, 4) == "Other para."

    md_text = "# Heading\n\nFirst para.\n\n> Quoted\n> line.\n\n<!-- HTML note. -->\n"
    assert freeform_comment_block_at("notes.md", md_text, 3) == "First para."
    assert freeform_comment_block_at("notes.md", md_text, 5) == "Quoted line."
    assert freeform_comment_block_at("notes.md", md_text, 8) == "HTML note."


def test_hash_comment_masks_angle_bracket_comment_opener():
    sh_text = (
        "echo ok # trailing note with <!-- literal\n"
        "# full-line note with <!-- literal\n"
        "/* Real block comment. */\n"
    )
    assert freeform_paragraphs("run.sh", sh_text) == [
        "full-line note with <!-- literal",
        "Real block comment.",
    ]
    assert freeform_comment_block_at("run.sh", sh_text, 1) == ""
    assert (
        freeform_comment_block_at("run.sh", sh_text, 2)
        == "full-line note with <!-- literal"
    )
    assert freeform_comment_block_at("run.sh", sh_text, 3) == "Real block comment."

    css_text = "body { color: #fff; /* Dropped note. */ }\n"
    assert freeform_paragraphs("style.css", css_text) == ["Dropped note."]
    assert freeform_comment_block_at("style.css", css_text, 1) == "Dropped note."
