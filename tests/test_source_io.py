"""Exact source snapshots from filesystem bytes."""

import hashlib
import subprocess
from pathlib import Path

import pytest
from conftest import SRC  # noqa: F401

from comment_review.machine import repo
from comment_review.reading.diagnostics import ReadFailure, ReadStage

CASES = [
    (b"", ""),
    (b"\xef\xbb\xbf", "\ufeff"),
    (b"\xef\xbb\xbf# text\r\n", "\ufeff# text\r\n"),
    (b"a\nb\n", "a\nb\n"),
    (b"a\r\nb\r\n", "a\r\nb\r\n"),
    (b"a\rb\r", "a\rb\r"),
    (b"a\r\nb\rc\n\tend  \t", "a\r\nb\rc\n\tend  \t"),
    (b"caf\xc3\xa9 e\xcc\x81 \xf0\x9f\x8c\xb1", "caf\u00e9 e\u0301 \U0001f331"),
    (b"a\x00b", "a\x00b"),
]


@pytest.mark.parametrize(("raw", "text"), CASES)
def test_sources_preserve_literal_bytes_and_identity(tmp_path, raw, text):
    path = tmp_path / "source.py"
    path.write_bytes(raw)
    identity = hashlib.sha256(raw).hexdigest()[:16]
    for source in (repo.source_from_bytes_checked(raw)[0], repo.read_source(path)):
        assert source.text == text
        assert source.text.encode("utf-8") == raw
        assert source.sha == identity
    assert repo.read_raw(path) == text


@pytest.mark.parametrize("raw", [b"\xff", b"\xc3", b"\xff\xfea\x00", b"\xfe\xff\x00a"])
def test_sources_reject_invalid_utf8(tmp_path, raw):
    path = tmp_path / "source.py"
    path.write_bytes(raw)
    for read in (
        lambda: repo.source_from_bytes_checked(raw),
        lambda: repo.read_source(path),
        lambda: repo.read_raw(path),
    ):
        with pytest.raises(UnicodeDecodeError):
            read()


@pytest.mark.parametrize("reader", [repo.read_source, repo.read_raw])
def test_each_snapshot_reads_filesystem_bytes_once(tmp_path, monkeypatch, reader):
    path = tmp_path / "source.py"
    path.write_bytes(b"first\r\n")
    original = Path.read_bytes
    calls = []

    def read_bytes(self):
        calls.append(self)
        return original(self)

    monkeypatch.setattr(Path, "read_bytes", read_bytes)
    first = reader(path)
    path.write_bytes(b"second\r")
    second = reader(path)
    assert calls == [path, path]
    assert (first.text if isinstance(first, repo.Source) else first) == "first\r\n"
    assert (second.text if isinstance(second, repo.Source) else second) == "second\r"


@pytest.fixture
def revision_repo(tmp_path):
    def run(*args):
        return subprocess.run(
            ["git", "-C", str(tmp_path), *args],
            capture_output=True,
            check=True,
            timeout=30,
        )

    run("init")
    run("config", "core.autocrlf", "false")
    folder = tmp_path / "nested"
    folder.mkdir()
    for index, (raw, _) in enumerate(CASES):
        (folder / f"source-{index}.py").write_bytes(raw)
    (folder / "invalid.py").write_bytes(b"\xff\xfea\x00")
    run("add", ".")
    run(
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-m",
        "Source fixtures",
    )
    return tmp_path


def test_metadata_git_helper_stays_text_and_reports_nonzero(revision_repo):
    result = repo.git(revision_repo, "ls-files")
    assert isinstance(result.stdout, str)
    assert "nested/source-0.py" in result.stdout.splitlines()
    assert repo.git(revision_repo, "show", "missing-ref:./missing.py").returncode != 0


@pytest.mark.parametrize(("raw", "text"), CASES)
def test_write_round_trip_preserves_bytes_and_creates_parents(tmp_path, raw, text):
    path = tmp_path / "nested" / "source.py"
    assert repo.write_raw(path, text) == path
    assert path.read_bytes() == raw
    assert repo.read_raw(path) == text


def test_invalid_output_preserves_target_and_creates_no_parent(tmp_path):
    existing = tmp_path / "existing.py"
    existing.write_bytes(b"unchanged\r\n")
    absent = tmp_path / "absent" / "source.py"
    for path in (existing, absent):
        with pytest.raises(UnicodeEncodeError):
            repo.write_raw(path, "prefix\ud800")
    assert existing.read_bytes() == b"unchanged\r\n"
    assert not absent.parent.exists()


def test_source_outcomes_separate_acquisition_and_decode(tmp_path):
    from comment_review.flows.source import source_of

    path = tmp_path / "source.py"
    missing = source_of(path)
    assert isinstance(missing, ReadFailure)
    assert missing.diagnostics[0].stage == ReadStage.ACQUIRE
    assert missing.diagnostics[0].code == "io-error"
    path.write_bytes(b"caf\xc3\xa9\xff")
    invalid = source_of(path)
    assert isinstance(invalid, ReadFailure)
    diagnostic = invalid.diagnostics[0]
    assert (diagnostic.stage, diagnostic.code, diagnostic.byte_offset) == (
        ReadStage.DECODE,
        "invalid-utf8",
        5,
    )
    from comment_review.flows.read_diagnostics import format_failure

    rendered = format_failure(invalid, path="source.py")
    assert "source.py decode/invalid-utf8" in rendered
    assert "byte offset 5, zero-based" in rendered
    path.write_bytes(b"")
    assert source_of(path) == repo.source_from_bytes_checked(b"")[0]


def test_an_os_error_is_an_acquisition_failure(tmp_path, monkeypatch):
    from comment_review.flows import source

    def fail(*args):
        raise OSError("denied")

    monkeypatch.setattr(source, "read_source_checked", fail)
    result = source.source_of(tmp_path)
    assert isinstance(result, ReadFailure)
    assert result.diagnostics[0].stage == ReadStage.ACQUIRE
    assert result.diagnostics[0].code == "io-error"


@pytest.mark.parametrize("error", [ValueError("bad argument"), RuntimeError("bug")])
def test_unexpected_errors_propagate(tmp_path, monkeypatch, error):
    from comment_review.flows import source

    def fail(*args):
        raise error

    monkeypatch.setattr(source, "read_source_checked", fail)
    with pytest.raises(type(error)):
        source.source_of(tmp_path)


@pytest.mark.parametrize("offset", [-1, 3, 9])
def test_decode_offset_must_be_inside_error_bytes(tmp_path, monkeypatch, offset):
    from comment_review.flows import source

    def fail(*args):
        raise UnicodeDecodeError("utf-8", b"abc", offset, offset + 1, "invalid")

    monkeypatch.setattr(source, "read_source_checked", fail)
    result = source.source_of(tmp_path)
    assert isinstance(result, ReadFailure)
    assert result.diagnostics[0].byte_offset is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (b"", "\n"),
        (b"single line", "\n"),
        (b"a\nb\n", "\n"),
        (b"a\r\nb\r\n", "\r\n"),
    ],
    ids=["empty", "no-break", "lf", "crlf"],
)
def test_line_ending_of_unambiguous_text(raw, expected):
    text = raw.decode("utf-8")
    assert repo.line_ending_of(text) == (expected, None)
    assert repo.source_from_bytes_checked(raw)[0].newline == expected


def test_line_ending_of_lone_cr_and_mixed_without_git(tmp_path):
    from comment_review.flows.source import source_of

    lone_cr = tmp_path / "lone.py"
    lone_cr.write_bytes(b"a\rb\n")
    assert repo.line_ending_of("a\rb\n", lone_cr) == (None, "lone-cr")
    failed = source_of(lone_cr)
    assert isinstance(failed, ReadFailure)
    assert (failed.diagnostics[0].stage, failed.diagnostics[0].code) == (
        ReadStage.DECODE,
        "lone-cr",
    )

    mixed = tmp_path / "mixed.py"
    mixed.write_bytes(b"a\r\nb\n")
    assert repo.line_ending_of("a\r\nb\n", mixed) == (None, "mixed-line-endings")
    mixed_failed = source_of(mixed)
    assert isinstance(mixed_failed, ReadFailure)
    assert (mixed_failed.diagnostics[0].stage, mixed_failed.diagnostics[0].code) == (
        ReadStage.DECODE,
        "mixed-line-endings",
    )


@pytest.mark.parametrize(
    ("autocrlf", "core_eol", "attrs", "expected"),
    [
        ("true", None, None, ("\r\n", None)),
        ("true", None, "* -text\n", (None, "mixed-line-endings")),
        ("true", None, "* eol=lf\n", ("\n", None)),
        ("true", "lf", "* text\n", ("\r\n", None)),
        ("false", None, "* text eol=crlf\n", ("\r\n", None)),
        ("false", "lf", "* text\n", ("\n", None)),
        ("false", "crlf", "* text\n", ("\r\n", None)),
        ("false", "crlf", None, (None, "mixed-line-endings")),
        ("input", None, "* text\n", (None, "mixed-line-endings")),
        ("input", None, "* eol=crlf\n", ("\r\n", None)),
    ],
    ids=[
        "autocrlf-true-unspec",
        "autocrlf-true-binary",
        "autocrlf-true-eol-lf",
        "autocrlf-true-beats-core-eol-lf",
        "text-eol-crlf",
        "text-core-eol-lf",
        "text-core-eol-crlf",
        "unspec-core-eol-crlf",
        "autocrlf-input-text",
        "autocrlf-input-eol-crlf",
    ],
)
def test_mixed_line_endings_follow_git_checkout_conversion(
    tmp_path, autocrlf, core_eol, attrs, expected
):
    from helpers import git_in

    from comment_review.flows.source import source_of

    git_in(tmp_path, "init", "-q")
    git_in(tmp_path, "config", "core.autocrlf", autocrlf)
    if core_eol is not None:
        git_in(tmp_path, "config", "core.eol", core_eol)
    if attrs is not None:
        (tmp_path / ".gitattributes").write_text(attrs, encoding="utf-8")
    nested = tmp_path / "pkg"
    nested.mkdir()
    target = nested / "mixed.py"
    target.write_bytes(b"a\r\nb\n")

    assert repo.line_ending_of("a\r\nb\n", target) == expected
    assert (
        repo.line_ending_of("a\r\nb\n", Path("pkg/mixed.py"), repo=tmp_path) == expected
    )
    result = source_of(target)
    if expected[0] is None:
        assert isinstance(result, ReadFailure)
        assert result.diagnostics[0].code == expected[1]
    else:
        assert isinstance(result, repo.Source)
        assert result.newline == expected[0]


def test_ending_name_labels_line_endings():
    assert repo.ending_name("\r\n") == "CRLF"
    assert repo.ending_name("\n") == "LF"


def test_source_of_checks_line_ending_once(tmp_path, monkeypatch):
    from helpers import git_in

    from comment_review.flows import source as source_flow
    from comment_review.flows.source import source_of

    git_in(tmp_path, "init", "-q")
    git_in(tmp_path, "config", "core.autocrlf", "true")
    target = tmp_path / "mixed.py"
    target.write_bytes(b"a\r\nb\n")

    calls = 0
    real = repo.line_ending_of

    def counted(*args, **kwargs):
        nonlocal calls
        calls += 1
        return real(*args, **kwargs)

    monkeypatch.setattr(repo, "line_ending_of", counted)
    if hasattr(source_flow, "line_ending_of"):
        monkeypatch.setattr(source_flow, "line_ending_of", counted)
    result = source_of(target)
    assert isinstance(result, repo.Source)
    assert result.newline == "\r\n"
    assert calls == 1
