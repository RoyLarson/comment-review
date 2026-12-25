"""`lost`: the removed sentences found at no place they were sent."""

from helpers import git_in

from comment_review.__main__ import main
from comment_review.binder.page import Page
from comment_review.desk.proof.disposition import CHIEF
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.desk.proof.mark import MoveMark
from comment_review.desk.proof.move import Placement
from comment_review.desk.proof.sheet import Sheet
from comment_review.flows.jacket import (
    Closed,
    Jacket,
    StageEntry,
    save_jacket,
    stored_path,
)
from comment_review.flows.page_for import page_of
from comment_review.flows.proof_io import save_json
from comment_review.flows.source import source_of
from comment_review.machine.repo import Source, sha256_hex

TOPOLOGY = (
    '[[stage]]\nname = "4a"\nkind = "editorial"\n'
    '  [[stage.dispatch]]\n  role = "ownership-context"\n'
)

MODULE = (
    "def f():\n"
    "    # Kept as it stands.\n"
    "    # The cache holds one\n"
    "    # entry per page.\n"
    "    return 1\n"
)
DROPPED = "def f():\n    # Kept as it stands.\n    return 1\n"
OTHER = "def g():\n    # Reads the cache.\n    return 2\n"
CARRIED = (
    "def g():\n    # Reads the cache.\n    # The cache holds one entry per page.\n"
    "    return 2\n"
)


def _repo(tmp_path, files: dict[str, str]):
    repo = tmp_path / "repo"
    repo.mkdir()
    for rel, text in files.items():
        (repo / rel).write_text(text, encoding="utf-8", newline="")
    git_in(repo, "init", "-q")
    git_in(repo, "add", "-A")
    return repo


def _draft(root, rel: str, text: str):
    root.mkdir(exist_ok=True)
    (root / rel).write_text(text, encoding="utf-8", newline="")
    return root


def _lost(capsys, repo, *args) -> list[str]:
    """`lost`'s output lines; a run with no `--jacket` gets one with no move."""
    if "--jacket" not in args:
        tmp = repo.parent
        empty = EditCopy(
            role=CHIEF, read_from={"root": str(repo)}, sheets=(), stage="4a"
        )
        save_json(tmp / "empty.json", empty.serialize())
        args = ("--jacket", _jacket(tmp, tmp / "empty.json"), *args)
    assert main(["lost", "--repo", str(repo), *map(str, args)]) == 0
    return capsys.readouterr().out.splitlines()


def _page(repo, rel: str) -> Page:
    source = source_of(repo / rel)
    assert isinstance(source, Source)
    page = page_of(repo / rel, rel=rel, source=source)
    assert isinstance(page, Page)
    return page


def _jacket(tmp_path, proof=None):
    """A one-stage run's jacket, closed on `proof`, or open where it is None."""
    jacket = tmp_path / "run" / "jacket.json"
    jacket.parent.mkdir(exist_ok=True)
    closed = None
    if proof is not None:
        closed = Closed(stored_path(proof, jacket), sha256_hex(proof.read_bytes()))
    entry = StageEntry("root", "binder.json", (), closed)
    save_jacket(jacket, Jacket("0" * 40, ("mod.py",), TOPOLOGY, {"4a": entry}))
    return jacket


def _move_proof(tmp_path, repo, placement: Placement):
    """A closed chief copy holding one move of `mod.py`'s comment into `other.py`."""
    origin, destination = _page(repo, "mod.py"), _page(repo, "other.py")
    moved = next(p for p in origin.paragraphs if "cache holds" in p.text)
    to = next(p for p in destination.paragraphs if p.text)
    marks = ()
    if placement is Placement.AGREED:
        marks = (
            MoveMark(
                address=moved.address,
                anchor=moved.anchor,
                raw_text=to.raw_text + "\n" + moved.raw_text,
                reason="moved",
                sources=(
                    {
                        "cite": "mod.py:1",
                        "verbatim": (repo / "mod.py")
                        .read_text(encoding="utf-8")
                        .splitlines()[0]
                        .strip(),
                    },
                ),
                from_="moved",
                to=to.address,
                change=moved.raw_text,
            ),
        )
    chief = EditCopy(
        role=CHIEF,
        read_from={"root": str(repo)},
        stage="4a",
        sheets=(
            Sheet(path="mod.py", sha=origin.sha, marks=marks, reading=origin.reading),
            Sheet(
                path="other.py",
                sha=destination.sha,
                marks=(),
                reading=destination.reading,
            ),
        ),
    )
    path = tmp_path / f"chief-{placement.name}.json"
    save_json(path, chief.serialize())
    return path


def test_a_wrapped_sentence_that_survives_nowhere_is_listed_whole(tmp_path, capsys):
    repo = _repo(tmp_path, {"mod.py": MODULE})
    proof = _draft(tmp_path / "proof", "mod.py", DROPPED)
    assert _lost(capsys, repo, proof) == [
        "mod.py\tThe cache holds one entry per page.",
        "1 sentences in no file",
    ]


def test_a_line_the_draft_keeps_is_not_joined_to_the_one_it_changes(tmp_path, capsys):
    before = (
        "def f(a, b):\n"
        '    """Do it.\n\n    Args:\n        a: first\n'
        '        b: the second one holds state.\n    """\n'
    )
    repo = _repo(tmp_path, {"m.py": before})
    proof = _draft(tmp_path / "proof", "m.py", before.replace("a: first", "a: one"))
    assert _lost(capsys, repo, proof) == ["m.py\ta: first", "1 sentences in no file"]


def test_a_sentence_rewrapped_in_its_own_file_is_not_listed(tmp_path, capsys):
    repo = _repo(tmp_path, {"mod.py": MODULE})
    rewrapped = MODULE.replace(
        "    # The cache holds one\n    # entry per page.\n",
        "    # The cache holds one entry per page.\n",
    )
    proof = _draft(tmp_path / "proof", "mod.py", rewrapped)
    assert _lost(capsys, repo, proof) == ["0 sentences in no file"]


def test_a_copy_in_a_file_no_mark_named_does_not_save_it(tmp_path, capsys):
    history = "# History\n\nThe cache holds one entry per page.\n"
    repo = _repo(tmp_path, {"mod.py": MODULE, "history.md": history})
    proof = _draft(tmp_path / "proof", "mod.py", DROPPED)
    assert _lost(capsys, repo, proof)[-1] == "1 sentences in no file"


def test_a_sentence_an_agreed_move_carried_to_its_destination_survives(
    tmp_path, capsys
):
    repo = _repo(tmp_path, {"mod.py": MODULE, "other.py": OTHER})
    drafts = _draft(tmp_path / "proof", "mod.py", DROPPED)
    _draft(drafts, "other.py", CARRIED)
    agreed = _jacket(tmp_path, _move_proof(tmp_path, repo, Placement.AGREED))
    assert _lost(capsys, repo, "--jacket", agreed, drafts) == ["0 sentences in no file"]
    withdrawn = _jacket(tmp_path, _move_proof(tmp_path, repo, Placement.WITHDRAWN))
    out = _lost(capsys, repo, "--jacket", withdrawn, drafts)
    assert out[-1] == "1 sentences in no file"


def test_an_agreed_move_saves_only_what_its_origin_held(tmp_path, capsys):
    module = MODULE.replace(
        "    return 1\n", "    x = 1\n    # Stays here.\n    return x\n"
    )
    repo = _repo(tmp_path, {"mod.py": module, "other.py": OTHER})
    dropped = module.replace("    # Stays here.\n", "").replace(
        "    # The cache holds one\n    # entry per page.\n", ""
    )
    drafts = _draft(tmp_path / "proof", "mod.py", dropped)
    _draft(drafts, "other.py", CARRIED + "# Stays here.\n")
    agreed = _jacket(tmp_path, _move_proof(tmp_path, repo, Placement.AGREED))
    assert _lost(capsys, repo, "--jacket", agreed, drafts) == [
        "mod.py\tStays here.",
        "1 sentences in no file",
    ]


def _exit(repo, jacket, *overlays) -> int:
    return main(
        ["lost", "--repo", str(repo), "--jacket", str(jacket), *map(str, overlays)]
    )


def test_an_overlay_that_is_not_a_directory_is_refused(tmp_path, capsys):
    repo = _repo(tmp_path, {"mod.py": MODULE})
    assert _exit(repo, _jacket(tmp_path, None), tmp_path / "absent") == 2
    assert "not a directory" in capsys.readouterr().out


def test_a_jacket_with_an_open_stage_is_refused(tmp_path, capsys):
    repo = _repo(tmp_path, {"mod.py": MODULE})
    drafts = _draft(tmp_path / "proof", "mod.py", DROPPED)
    assert _exit(repo, _jacket(tmp_path, None), drafts) == 1
    assert "has not closed" in capsys.readouterr().out


def test_a_closed_proof_edited_since_its_stage_closed_is_refused(tmp_path, capsys):
    repo = _repo(tmp_path, {"mod.py": MODULE, "other.py": OTHER})
    drafts = _draft(tmp_path / "proof", "mod.py", DROPPED)
    proof = _move_proof(tmp_path, repo, Placement.AGREED)
    jacket = _jacket(tmp_path, proof)
    proof.write_bytes(proof.read_bytes() + b"\n")
    assert _exit(repo, jacket, drafts) == 1
    assert "changed since it closed" in capsys.readouterr().out


def test_rewrapped_python_docstring_reports_zero_lost(tmp_path, capsys):
    before = (
        "def f(limit):\n"
        '    """The cache holds one entry\n'
        "    per page in memory.\n\n"
        "    Args:\n"
        "        limit: maximum pages\n"
        "            kept in cache.\n"
        '    """\n'
        "    return limit\n"
    )
    after = (
        "def f(limit):\n"
        '    """The cache holds\n'
        "    one entry per page\n"
        "    in memory.\n\n"
        "    Args:\n"
        "        limit: maximum\n"
        "            pages kept\n"
        "            in cache.\n"
        '    """\n'
        "    return limit\n"
    )
    repo = _repo(tmp_path, {"m.py": before})
    proof = _draft(tmp_path / "proof", "m.py", after)
    assert _lost(capsys, repo, proof) == ["0 sentences in no file"]


def test_rewrapped_rust_comments_report_zero_lost(tmp_path, capsys):
    before = (
        "/// The cache holds one entry\n"
        "/// per page in memory.\n"
        "/*\n"
        " * Secondary note wrapped\n"
        " * across two lines.\n"
        " */\n"
        "fn f() -> i32 { 1 }\n"
    )
    after = (
        "/// The cache holds\n"
        "/// one entry per page\n"
        "/// in memory.\n"
        "/*\n"
        " * Secondary note\n"
        " * wrapped across\n"
        " * two lines.\n"
        " */\n"
        "fn f() -> i32 { 1 }\n"
    )
    repo = _repo(tmp_path, {"lib.rs": before})
    proof = _draft(tmp_path / "proof", "lib.rs", after)
    assert _lost(capsys, repo, proof) == ["0 sentences in no file"]


def test_rewrapped_freeform_line_comment_reports_zero_lost(tmp_path, capsys):
    before = "const limit = 1;\n// The cache holds one entry\n// per page in memory.\n"
    after = (
        "const limit = 2;\n// The cache holds\n// one entry per page\n// in memory.\n"
    )
    repo = _repo(tmp_path, {"cache.js": before})
    proof = _draft(tmp_path / "proof", "cache.js", after)
    assert _lost(capsys, repo, proof) == ["0 sentences in no file"]


def test_dropped_freeform_line_comment_reports_whole_sentence(tmp_path, capsys):
    before = "const limit = 1;\n// The cache holds one entry\n// per page in memory.\n"
    after = "const limit = 1;\n"
    repo = _repo(tmp_path, {"cache.js": before})
    proof = _draft(tmp_path / "proof", "cache.js", after)
    assert _lost(capsys, repo, proof) == [
        "cache.js\tThe cache holds one entry per page in memory.",
        "1 sentences in no file",
    ]


def test_rewrapped_freeform_block_hash_and_dash_comments_report_zero_lost(
    tmp_path, capsys
):
    c_before = (
        "/*\n * The cache holds one entry\n * per page in memory.\n */\nint x = 1;\n"
    )
    c_after = (
        "/*\n * The cache holds\n * one entry per page\n"
        " * in memory.\n */\nint x = 2;\n"
    )
    sh_before = "# Keep one entry\n# per page in memory.\necho ok\n"
    sh_after = "# Keep one\n# entry per page\n# in memory.\necho ok\n"
    sql_before = "-- Store one entry\n-- per page in memory.\nSELECT 1;\n"
    sql_after = "-- Store one\n-- entry per page\n-- in memory.\nSELECT 1;\n"
    repo = _repo(
        tmp_path,
        {"cache.c": c_before, "run.sh": sh_before, "query.sql": sql_before},
    )
    proof = _draft(tmp_path / "proof", "cache.c", c_after)
    _draft(proof, "run.sh", sh_after)
    _draft(proof, "query.sql", sql_after)
    assert _lost(capsys, repo, proof) == ["0 sentences in no file"]


def test_rewrapped_and_dropped_markdown_prose_and_blockquote(tmp_path, capsys):
    before = (
        "# Heading\n\n"
        "The cache holds one entry\n"
        "per page in memory.\n\n"
        "> Quoted note wrapped\n"
        "> across two lines.\n"
    )
    rewrapped = (
        "# Heading\n\n"
        "The cache holds\n"
        "one entry per page\n"
        "in memory.\n\n"
        "> Quoted note\n"
        "> wrapped across\n"
        "> two lines.\n"
    )
    repo = _repo(tmp_path, {"notes.md": before})
    proof = _draft(tmp_path / "proof", "notes.md", rewrapped)
    assert _lost(capsys, repo, proof) == ["0 sentences in no file"]

    dropped = "# Heading\n\n> Quoted note wrapped\n> across two lines.\n"
    proof_drop = _draft(tmp_path / "proof_drop", "notes.md", dropped)
    assert _lost(capsys, repo, proof_drop) == [
        "notes.md\tThe cache holds one entry per page in memory.",
        "1 sentences in no file",
    ]


def test_dropped_wrapped_docstring_and_field_description_reports_whole_sentences(
    tmp_path, capsys
):
    before = (
        "def f(limit):\n"
        '    """The cache holds one entry\n'
        "    per page in memory.\n\n"
        "    Args:\n"
        "        limit: maximum pages\n"
        "            kept in cache.\n"
        '    """\n'
        "    return limit\n"
    )
    after = (
        "def f(limit):\n"
        '    """The cache holds one entry per page in memory.\n\n'
        "    Args:\n"
        "        limit: count.\n"
        '    """\n'
        "    return limit\n"
    )
    repo = _repo(tmp_path, {"m.py": before})
    proof = _draft(tmp_path / "proof", "m.py", after)
    assert _lost(capsys, repo, proof) == [
        "m.py\tlimit: maximum pages kept in cache.",
        "1 sentences in no file",
    ]


def test_rewrapped_hanging_block_comment_reports_zero_lost(tmp_path, capsys):
    before = "/* The cache holds one\n   entry per page\n   in memory. */\nint x = 1;\n"
    after = "/* The cache holds one entry\n   per page in memory. */\nint x = 1;\n"
    repo = _repo(tmp_path, {"cache.c": before})
    proof = _draft(tmp_path / "proof", "cache.c", after)
    assert _lost(capsys, repo, proof) == ["0 sentences in no file"]


def test_empty_delimited_comment_does_not_swallow_following_comment(tmp_path, capsys):
    before = "/**/\nint x = 1;\n/* Kept sentence. */\n/* Dropped sentence. */\n"
    after_kept = "/**/\nint x = 2;\n/* Kept sentence. */\n/* Dropped sentence. */\n"
    after_drop = "/**/\nint x = 1;\n/* Kept sentence. */\n"
    repo = _repo(tmp_path, {"cache.c": before})
    proof_kept = _draft(tmp_path / "proof_kept", "cache.c", after_kept)
    assert _lost(capsys, repo, proof_kept) == ["0 sentences in no file"]
    proof_drop = _draft(tmp_path / "proof_drop", "cache.c", after_drop)
    assert _lost(capsys, repo, proof_drop) == [
        "cache.c\tDropped sentence.",
        "1 sentences in no file",
    ]


def test_preprocessor_shebang_and_decrement_are_not_extracted_as_prose(
    tmp_path, capsys
):
    repo = _repo(
        tmp_path,
        {
            "cache.c": "#include <stdio.h>\n#define LIMIT 1\n--count;\nint x = 1;\n",
            "cache.js": "--count;\nconst x = 1;\n",
            "run.sh": "#!/bin/sh\necho ok\n",
            "query.sql": "SELECT 1;\n",
        },
    )
    proof = _draft(tmp_path / "proof", "cache.c", "int x = 2;\n")
    _draft(proof, "cache.js", "const x = 2;\n")
    _draft(proof, "run.sh", "#!/usr/bin/env sh\necho done\n")
    _draft(proof, "query.sql", "SELECT 2;\n")
    assert _lost(capsys, repo, proof) == ["0 sentences in no file"]


def test_a_jacket_that_will_not_load_is_refused(tmp_path):
    repo = _repo(tmp_path, {"mod.py": MODULE})
    drafts = _draft(tmp_path / "proof", "mod.py", DROPPED)
    bad = tmp_path / "bad.json"
    bad.write_text("[]", encoding="utf-8")
    assert _exit(repo, bad, drafts) == 2


def test_dash_flag_lines_in_hash_comment_files_are_not_comments(tmp_path, capsys):
    sh_before = "# Keep this shell note.\ntool \\\n--flag \\\n-- option\n"
    sh_after = "# Keep this shell note.\ntool\n"
    yaml_before = "# Keep this yaml note.\nargs:\n  --flag value\n  -- option\n"
    yaml_after = "# Keep this yaml note.\nargs: []\n"
    sql_before = "-- Keep this sql note.\nSELECT 1;\n"
    sql_after = "-- Keep this sql note.\nSELECT 2;\n"
    repo = _repo(
        tmp_path,
        {"run.sh": sh_before, "conf.yaml": yaml_before, "q.sql": sql_before},
    )
    kept_comments = _draft(tmp_path / "proof_kept", "run.sh", sh_after)
    _draft(kept_comments, "conf.yaml", yaml_after)
    _draft(kept_comments, "q.sql", sql_after)
    assert _lost(capsys, repo, kept_comments) == ["0 sentences in no file"]

    dropped_comments = _draft(tmp_path / "proof_drop", "run.sh", "tool\n")
    _draft(dropped_comments, "conf.yaml", "args: []\n")
    _draft(dropped_comments, "q.sql", "SELECT 2;\n")
    assert _lost(capsys, repo, dropped_comments) == [
        "conf.yaml\tKeep this yaml note.",
        "q.sql\tKeep this sql note.",
        "run.sh\tKeep this shell note.",
        "3 sentences in no file",
    ]
