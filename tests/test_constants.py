"""Focused unit tests for surrogate and physical line-span helpers."""

from comment_review import constants
from comment_review.desk.proof.wire import surrogate_problems


def test_escape_surrogates_leaves_valid_text_and_escapes_unpaired_points() -> None:
    assert constants.escape_surrogates("plain text") == "plain text"
    assert constants.escape_surrogates("a\ud800b\udfffc") == r"a\ud800b\udfffc"
    escaped = constants.escape_surrogates("\ud800")
    assert escaped.encode("utf-8") == b"\\ud800"


def test_line_spans_splits_only_file_line_breaks() -> None:
    assert constants.line_spans("") == []
    assert constants.line_spans("one") == [(0, 3, 3)]
    assert constants.line_spans("one\n") == [(0, 3, 4)]
    assert constants.line_spans("a\r\nb\rc\nd") == [
        (0, 1, 3),
        (3, 4, 5),
        (5, 6, 7),
        (7, 8, 8),
    ]
    tricky = "a\vb\fc\u2028d\n"
    assert constants.line_spans(tricky) == [(0, len(tricky) - 1, len(tricky))]


def test_surrogate_problems_reports_only_string_fields_with_surrogates() -> None:
    fields = [
        ("ok", "hello"),
        ("bad", "x\ud800y"),
        ("num", 123),
        ("none", None),
        ("also_bad", "\udcff"),
    ]
    assert surrogate_problems("entry 1", fields) == [
        "entry 1: `bad` holds a lone UTF-16 surrogate and cannot be encoded as UTF-8",
        "entry 1: `also_bad` holds a lone UTF-16 surrogate and cannot be"
        " encoded as UTF-8",
    ]
