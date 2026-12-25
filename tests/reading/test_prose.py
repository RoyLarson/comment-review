"""Direct unit tests for `comment_review.reading.prose`."""

from pathlib import Path

from comment_review.reading.comment import Fragment, comment_form
from comment_review.reading.prose import (
    fragment_paragraphs,
    freeform_paragraphs,
    normalize_prose,
    prose_sentences,
)
from comment_review.reading.series import Series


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
