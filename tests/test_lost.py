"""`lost`: the removed sentences found at no place they were sent."""

from helpers import git_in

from comment_review.__main__ import main
from comment_review.binder.page import Page
from comment_review.desk.proof.chief_copy import (
    CHIEF_COPY_FORMAT,
    ChiefCopy,
    ChiefMove,
    ChiefSheet,
)
from comment_review.desk.proof.disposition import CHIEF
from comment_review.desk.proof.move import Placement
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
        empty = ChiefCopy(
            format=CHIEF_COPY_FORMAT,
            stage="4a",
            dispatched=(),
            sheets=(),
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
    moves = ()
    if placement is Placement.AGREED:
        moves = (
            ChiefMove(
                origin=moved.address,
                destination=to.address,
                snippet=moved.raw_text,
                roles=(CHIEF,),
                reason="moved",
            ),
        )
    chief = ChiefCopy(
        format=CHIEF_COPY_FORMAT,
        stage="4a",
        dispatched=(),
        sheets=(
            ChiefSheet(
                path="mod.py", sha=origin.sha, places=(), reading=origin.reading
            ),
            ChiefSheet(
                path="other.py",
                sha=destination.sha,
                places=(),
                reading=destination.reading,
            ),
        ),
        moves=moves,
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
    got = capsys.readouterr()
    assert got.out == ""
    assert "not a directory" in got.err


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


def test_overlay_with_non_repo_file_exits_2_on_stderr(tmp_path, capsys):
    repo = _repo(tmp_path, {"mod.py": MODULE, "other.py": OTHER})
    bundle = _draft(tmp_path / "proof_4a", "imprimatur.json", "{}\n")
    views = bundle / "views"
    views.mkdir()
    (views / "mod.py.diff").write_text("--- a\n", encoding="utf-8")
    jacket = _jacket(tmp_path, _move_proof(tmp_path, repo, Placement.WITHDRAWN))
    assert _exit(repo, jacket, bundle) == 2
    err = capsys.readouterr().err
    assert "imprimatur.json" in err
    assert "views/mod.py.diff" in err
    assert "<bundle>/pages" in err


def test_lost_runs_without_a_git_index(tmp_path, capsys):
    repo = tmp_path / "plain_repo"
    repo.mkdir()
    (repo / "mod.py").write_text(MODULE, encoding="utf-8", newline="")
    proof = _draft(tmp_path / "proof", "mod.py", DROPPED)
    assert _lost(capsys, repo, proof) == [
        "mod.py\tThe cache holds one entry per page.",
        "1 sentences in no file",
    ]


def test_identical_sentence_in_unrelated_cue_does_not_mask_dropped_sentence(
    tmp_path, capsys
):
    before = (
        "def f():\n"
        "    # Duplicate note.\n"
        "    x = 1\n"
        "    # Duplicate note.\n"
        "    return x\n"
    )
    after = "def f():\n    x = 1\n    # Duplicate note.\n    return x\n"
    repo = _repo(tmp_path, {"mod.py": before})
    proof = _draft(tmp_path / "proof", "mod.py", after)
    assert _lost(capsys, repo, proof) == [
        "mod.py\tDuplicate note.",
        "1 sentences in no file",
    ]


def test_same_file_move_saves_only_at_destination_cue(tmp_path, capsys):
    before = "def f():\n    # Moved note.\n    x = 1\n    y = 2\n    return x + y\n"
    moved_right = (
        "def f():\n    x = 1\n    # Moved note.\n    y = 2\n    return x + y\n"
    )
    moved_wrong = (
        "def f():\n    x = 1\n    y = 2\n    # Moved note.\n    return x + y\n"
    )
    repo = _repo(tmp_path, {"mod.py": before})
    page = _page(repo, "mod.py")
    origin = next(p for p in page.paragraphs if "Moved note." in p.text)
    dest = next(
        p
        for p in page.paragraphs
        if p.anchor.strip() == "y = 2" and p.address.rsplit("@", 1)[-1].startswith("b")
    )
    chief = ChiefCopy(
        format=CHIEF_COPY_FORMAT,
        stage="4a",
        dispatched=(),
        sheets=(
            ChiefSheet(path="mod.py", sha=page.sha, places=(), reading=page.reading),
        ),
        moves=(
            ChiefMove(
                origin=origin.address,
                destination=dest.address,
                snippet=origin.raw_text,
                roles=(CHIEF,),
                reason="moved",
            ),
        ),
    )
    chief_path = tmp_path / "same_file_move.json"
    save_json(chief_path, chief.serialize())
    jacket = _jacket(tmp_path, chief_path)

    right_drafts = _draft(tmp_path / "right", "mod.py", moved_right)
    assert _lost(capsys, repo, "--jacket", jacket, right_drafts) == [
        "0 sentences in no file"
    ]

    wrong_drafts = _draft(tmp_path / "wrong", "mod.py", moved_wrong)
    assert _lost(capsys, repo, "--jacket", jacket, wrong_drafts) == [
        "mod.py\tMoved note.",
        "1 sentences in no file",
    ]


def test_transitive_two_stage_move_saves_at_final_destination_cue(tmp_path, capsys):
    a_before = "def f():\n    # Chained note.\n    return 1\n"
    b_before = "def g():\n    x = 1\n    return x\n"
    c_before = "def h():\n    y = 2\n    return y\n"
    a_after = "def f():\n    return 1\n"
    c_after = "def h():\n    # Chained note.\n    y = 2\n    return y\n"
    repo = _repo(tmp_path, {"a.py": a_before, "b.py": b_before, "c.py": c_before})
    page_a = _page(repo, "a.py")
    page_b = _page(repo, "b.py")
    page_c = _page(repo, "c.py")
    origin_a = next(p for p in page_a.paragraphs if "Chained note." in p.text)
    mid_b = next(
        p
        for p in page_b.paragraphs
        if p.anchor.strip() == "x = 1" and p.address.rsplit("@", 1)[-1].startswith("b")
    )
    end_c = next(
        p
        for p in page_c.paragraphs
        if p.anchor.strip() == "y = 2" and p.address.rsplit("@", 1)[-1].startswith("b")
    )
    chief_4a = ChiefCopy(
        format=CHIEF_COPY_FORMAT,
        stage="4a",
        dispatched=(),
        sheets=(
            ChiefSheet(path="a.py", sha=page_a.sha, places=(), reading=page_a.reading),
            ChiefSheet(path="b.py", sha=page_b.sha, places=(), reading=page_b.reading),
        ),
        moves=(
            ChiefMove(
                origin=origin_a.address,
                destination=mid_b.address,
                snippet=origin_a.raw_text,
                roles=(CHIEF,),
                reason="hop 1",
            ),
        ),
    )
    chief_4c = ChiefCopy(
        format=CHIEF_COPY_FORMAT,
        stage="4c",
        dispatched=(),
        sheets=(
            ChiefSheet(path="b.py", sha=page_b.sha, places=(), reading=page_b.reading),
            ChiefSheet(path="c.py", sha=page_c.sha, places=(), reading=page_c.reading),
        ),
        moves=(
            ChiefMove(
                origin=mid_b.address,
                destination=end_c.address,
                snippet=origin_a.raw_text,
                roles=(CHIEF,),
                reason="hop 2",
            ),
        ),
    )
    p4a = tmp_path / "chief_4a.json"
    p4c = tmp_path / "chief_4c.json"
    save_json(p4a, chief_4a.serialize())
    save_json(p4c, chief_4c.serialize())
    topology = (
        '[[stage]]\nname = "4a"\nkind = "editorial"\nreads = "original"\n'
        '  [[stage.dispatch]]\n  role = "ownership-context"\n'
        '[[stage]]\nname = "4c"\nkind = "editorial"\nreads = "revise:4a"\n'
        '  [[stage.dispatch]]\n  role = "block-context"\n'
    )
    jacket = tmp_path / "run" / "jacket.json"
    jacket.parent.mkdir(exist_ok=True)
    save_jacket(
        jacket,
        Jacket(
            "0" * 40,
            ("a.py", "b.py", "c.py"),
            topology,
            {
                "4a": StageEntry(
                    "root",
                    "b4a.json",
                    (),
                    Closed(stored_path(p4a, jacket), sha256_hex(p4a.read_bytes())),
                ),
                "4c": StageEntry(
                    "root4c",
                    "b4c.json",
                    (),
                    Closed(stored_path(p4c, jacket), sha256_hex(p4c.read_bytes())),
                ),
            },
        ),
    )
    drafts = _draft(tmp_path / "drafts", "a.py", a_after)
    _draft(drafts, "c.py", c_after)
    assert _lost(capsys, repo, "--jacket", jacket, drafts) == ["0 sentences in no file"]

    bad_drafts = _draft(tmp_path / "bad_drafts", "a.py", a_after)
    assert _lost(capsys, repo, "--jacket", jacket, bad_drafts) == [
        "a.py\tChained note.",
        "1 sentences in no file",
    ]


def _jacket_with_freeform_decisions(tmp_path, proof, decisions_path):
    """A one-stage closed jacket carrying both `proof` and `decisions_path`."""
    jacket = tmp_path / "run" / "jacket.json"
    jacket.parent.mkdir(exist_ok=True)
    closed = Closed(
        stored_path(proof, jacket),
        sha256_hex(proof.read_bytes()),
        freeform_decided=stored_path(decisions_path, jacket),
        freeform_decided_sha256=sha256_hex(decisions_path.read_bytes()),
    )
    entry = StageEntry("root", "binder.json", (), closed)
    save_jacket(jacket, Jacket("0" * 40, ("a.js", "b.js"), TOPOLOGY, {"4a": entry}))
    return jacket


def test_freeform_moved_to_another_freeform_file_survives_only_at_destination(
    tmp_path, capsys
):
    from comment_review.desk.proof.freeform import (
        DecidedFreeformFinding,
        FreeformDecisions,
    )

    a_before = "// Relocated note.\nconst a = 1;\n"
    b_before = "// Existing note.\nconst b = 2;\n"
    c_before = "// Relocated note.\nconst c = 3;\n"
    repo = _repo(tmp_path, {"a.js": a_before, "b.js": b_before, "c.js": c_before})
    empty = ChiefCopy(format=CHIEF_COPY_FORMAT, stage="4a", dispatched=(), sheets=())
    proof = tmp_path / "empty.json"
    save_json(proof, empty.serialize())
    decisions = FreeformDecisions(
        stage="4a",
        decisions=(
            DecidedFreeformFinding(
                at="a.js:1",
                path="a.js",
                instruction="patch",
                roles=(CHIEF,),
                reason="moved to b.js",
                moved_to="b.js:1",
            ),
        ),
    )
    dec_path = tmp_path / "decided_4a.json"
    save_json(dec_path, decisions.serialize())
    jacket = _jacket_with_freeform_decisions(tmp_path, proof, dec_path)

    kept = _draft(tmp_path / "kept", "a.js", "const a = 1;\n")
    _draft(kept, "b.js", b_before + "// Relocated note.\n")
    assert _lost(capsys, repo, "--jacket", jacket, kept) == ["0 sentences in no file"]

    # Sentence in unrelated c.js does not save it when moved_to names b.js
    missing = _draft(tmp_path / "missing", "a.js", "const a = 1;\n")
    assert _lost(capsys, repo, "--jacket", jacket, missing) == [
        "a.js\tRelocated note.",
        "1 sentences in no file",
    ]


def test_freeform_moved_to_reader_cue_survives_only_at_named_cue(tmp_path, capsys):
    from comment_review.desk.proof.freeform import (
        DecidedFreeformFinding,
        FreeformDecisions,
    )

    a_before = "// Cross-file note.\nconst a = 1;\n"
    m_before = "def f():\n    x = 1\n    y = 2\n    return x + y\n"
    repo = _repo(tmp_path, {"a.js": a_before, "m.py": m_before})
    page = _page(repo, "m.py")
    target = next(
        p
        for p in page.paragraphs
        if p.anchor.strip() == "x = 1" and p.address.rsplit("@", 1)[-1].startswith("b")
    )
    empty = ChiefCopy(format=CHIEF_COPY_FORMAT, stage="4a", dispatched=(), sheets=())
    proof = tmp_path / "empty.json"
    save_json(proof, empty.serialize())
    decisions = FreeformDecisions(
        stage="4a",
        decisions=(
            DecidedFreeformFinding(
                at="a.js:1",
                path="a.js",
                instruction="patch",
                roles=(CHIEF,),
                reason="moved to python cue",
                moved_to=target.address,
            ),
        ),
    )
    dec_path = tmp_path / "decided_4a.json"
    save_json(dec_path, decisions.serialize())
    jacket = _jacket_with_freeform_decisions(tmp_path, proof, dec_path)

    right = _draft(tmp_path / "right", "a.js", "const a = 1;\n")
    _draft(
        right,
        "m.py",
        "def f():\n    # Cross-file note.\n    x = 1\n    y = 2\n    return x + y\n",
    )
    assert _lost(capsys, repo, "--jacket", jacket, right) == ["0 sentences in no file"]

    wrong = _draft(tmp_path / "wrong", "a.js", "const a = 1;\n")
    _draft(
        wrong,
        "m.py",
        "def f():\n    x = 1\n    # Cross-file note.\n    y = 2\n    return x + y\n",
    )
    assert _lost(capsys, repo, "--jacket", jacket, wrong) == [
        "a.js\tCross-file note.",
        "1 sentences in no file",
    ]


def test_tampered_freeform_decisions_are_refused_by_lost(tmp_path, capsys):
    from comment_review.desk.proof.freeform import FreeformDecisions

    repo = _repo(tmp_path, {"a.js": "// Note.\nconst a = 1;\n"})
    empty = ChiefCopy(format=CHIEF_COPY_FORMAT, stage="4a", dispatched=(), sheets=())
    proof = tmp_path / "empty.json"
    save_json(proof, empty.serialize())
    dec_path = tmp_path / "decided_4a.json"
    save_json(dec_path, FreeformDecisions(stage="4a", decisions=()).serialize())
    jacket = _jacket_with_freeform_decisions(tmp_path, proof, dec_path)
    dec_path.write_bytes(dec_path.read_bytes() + b"\n")
    drafts = _draft(tmp_path / "drafts", "a.js", "const a = 1;\n")
    assert _exit(repo, jacket, drafts) == 1
    assert "changed since it closed" in capsys.readouterr().out


def test_unparseable_reader_backed_draft_raises_unreadable_overlay(tmp_path, capsys):
    import pytest

    from comment_review.flows.lost import UnreadableOverlay, lost_sentences

    repo = _repo(tmp_path, {"mod.py": MODULE})
    bad_draft = _draft(tmp_path / "bad_draft", "mod.py", "def f(:\n")
    with pytest.raises(UnreadableOverlay) as exc:
        lost_sentences(repo, [bad_draft])
    assert "mod.py" in str(exc.value)
    assert "lex/" in str(exc.value) or "place/" in str(exc.value)

    empty = ChiefCopy(format=CHIEF_COPY_FORMAT, stage="4a", dispatched=(), sheets=())
    save_json(tmp_path / "empty.json", empty.serialize())
    jacket = _jacket(tmp_path, tmp_path / "empty.json")
    assert _exit(repo, jacket, bad_draft) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "mod.py" in captured.err

    bin_draft = tmp_path / "bin_draft"
    bin_draft.mkdir()
    (bin_draft / "mod.py").write_bytes(b"\xff\xfe")
    with pytest.raises(UnreadableOverlay) as exc_bin:
        lost_sentences(repo, [bin_draft])
    assert "invalid-utf8" in str(exc_bin.value)


def test_freeform_moved_to_saves_only_sentences_from_moved_comment_block(
    tmp_path, capsys
):
    from comment_review.desk.proof.freeform import (
        DecidedFreeformFinding,
        FreeformDecisions,
    )

    body = "".join(f"const v{i} = {i};\n" for i in range(1, 19))
    a_before = f"// Relocated note.\n{body}// See config.\nconst cfg = 2;\n"
    b_before = "// See config.\nconst b = 2;\n"
    repo = _repo(tmp_path, {"a.js": a_before, "b.js": b_before})
    empty = ChiefCopy(format=CHIEF_COPY_FORMAT, stage="4a", dispatched=(), sheets=())
    proof = tmp_path / "empty.json"
    save_json(proof, empty.serialize())
    decisions = FreeformDecisions(
        stage="4a",
        decisions=(
            DecidedFreeformFinding(
                at="a.js:1",
                path="a.js",
                instruction="drop",
                roles=(CHIEF,),
                reason="moved to b.js",
                moved_to="b.js:1",
            ),
        ),
    )
    dec_path = tmp_path / "decided_4a.json"
    save_json(dec_path, decisions.serialize())
    jacket = _jacket_with_freeform_decisions(tmp_path, proof, dec_path)

    drafts = _draft(tmp_path / "drafts", "a.js", f"{body}const cfg = 2;\n")
    _draft(drafts, "b.js", b_before + "// Relocated note.\n")
    assert _lost(capsys, repo, "--jacket", jacket, drafts) == [
        "a.js\tSee config.",
        "1 sentences in no file",
    ]


def test_freeform_transitive_move_checks_each_hops_origin_comment(tmp_path, capsys):
    from comment_review.desk.proof.freeform import (
        DecidedFreeformFinding,
        FreeformDecisions,
    )

    a_before = "// Hop note.\nconst a = 1;\n// Existing in c.\nconst x = 2;\n"
    b_before = "const b = 1;\n"
    c_before = "// Existing in c.\nconst c = 1;\n"
    b_after_4a = "// Hop note.\nconst b = 1;\n// Other note.\nconst y = 2;\n"
    repo = _repo(tmp_path, {"a.js": a_before, "b.js": b_before, "c.js": c_before})
    topology = (
        '[[stage]]\nname = "4a"\nkind = "editorial"\nreads = "original"\n'
        '  [[stage.dispatch]]\n  role = "ownership-context"\n'
        '[[stage]]\nname = "4c"\nkind = "editorial"\nreads = "revise:4a"\n'
        '  [[stage.dispatch]]\n  role = "block-context"\n'
    )
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    manuscript = run_dir / "manuscript"
    manuscript.mkdir()
    for rel, text in (("a.js", a_before), ("b.js", b_before), ("c.js", c_before)):
        (manuscript / rel).write_text(text, encoding="utf-8", newline="")
    snap_4a = run_dir / "freeform" / "snapshots" / "4a"
    snap_4a.mkdir(parents=True)
    (snap_4a / "b.js").write_text(b_after_4a, encoding="utf-8", newline="")

    c4a = ChiefCopy(format=CHIEF_COPY_FORMAT, stage="4a", dispatched=(), sheets=())
    c4c = ChiefCopy(format=CHIEF_COPY_FORMAT, stage="4c", dispatched=(), sheets=())
    p4a, p4c = tmp_path / "c4a.json", tmp_path / "c4c.json"
    save_json(p4a, c4a.serialize())
    save_json(p4c, c4c.serialize())
    dec4a = FreeformDecisions(
        stage="4a",
        decisions=(
            DecidedFreeformFinding(
                at="a.js:1",
                path="a.js",
                instruction="drop",
                roles=(CHIEF,),
                reason="hop 1",
                moved_to="b.js:1",
            ),
        ),
    )
    dec4c = FreeformDecisions(
        stage="4c",
        decisions=(
            DecidedFreeformFinding(
                at="b.js:1",
                path="b.js",
                instruction="drop",
                roles=(CHIEF,),
                reason="hop 2",
                moved_to="c.js:1",
            ),
        ),
    )
    dp4a, dp4c = tmp_path / "d4a.json", tmp_path / "d4c.json"
    save_json(dp4a, dec4a.serialize())
    save_json(dp4c, dec4c.serialize())
    jacket = run_dir / "jacket.json"

    def write_jacket() -> None:
        save_jacket(
            jacket,
            Jacket(
                "0" * 40,
                ("a.js", "b.js", "c.js"),
                topology,
                {
                    "4a": StageEntry(
                        "root",
                        "b4a.json",
                        (),
                        Closed(
                            stored_path(p4a, jacket),
                            sha256_hex(p4a.read_bytes()),
                            freeform_decided=stored_path(dp4a, jacket),
                            freeform_decided_sha256=sha256_hex(dp4a.read_bytes()),
                            freeform_snapshot={
                                "b.js": sha256_hex(b_after_4a.encode("utf-8"))
                            },
                        ),
                    ),
                    "4c": StageEntry(
                        "root4c",
                        "b4c.json",
                        (),
                        Closed(
                            stored_path(p4c, jacket),
                            sha256_hex(p4c.read_bytes()),
                            freeform_decided=stored_path(dp4c, jacket),
                            freeform_decided_sha256=sha256_hex(dp4c.read_bytes()),
                        ),
                    ),
                },
            ),
        )

    write_jacket()
    drafts = _draft(tmp_path / "drafts", "a.js", "const a = 1;\nconst x = 2;\n")
    _draft(drafts, "c.js", c_before + "// Hop note.\n")
    assert _lost(capsys, repo, "--jacket", jacket, drafts) == [
        "a.js\tExisting in c.",
        "1 sentences in no file",
    ]

    # Moving an unrelated line (b.js:3) into c.js does not carry a.js:1's note.
    dec4c_other = FreeformDecisions(
        stage="4c",
        decisions=(
            DecidedFreeformFinding(
                at="b.js:3",
                path="b.js",
                instruction="drop",
                roles=(CHIEF,),
                reason="unrelated hop",
                moved_to="c.js:1",
            ),
        ),
    )
    save_json(dp4c, dec4c_other.serialize())
    write_jacket()
    assert _lost(capsys, repo, "--jacket", jacket, drafts) == [
        "a.js\tHop note.",
        "a.js\tExisting in c.",
        "2 sentences in no file",
    ]


def test_freeform_add_with_moved_from_uses_origin_comment_line(tmp_path, capsys):
    from comment_review.desk.proof.freeform import (
        DecidedFreeformFinding,
        FreeformDecisions,
    )

    a_before = "// Moved via add.\nconst a = 1;\n// Dropped other.\n"
    b_before = "// Dropped other.\nconst b = 1;\n"
    repo = _repo(tmp_path, {"a.js": a_before, "b.js": b_before})
    empty = ChiefCopy(format=CHIEF_COPY_FORMAT, stage="4a", dispatched=(), sheets=())
    proof = tmp_path / "empty.json"
    save_json(proof, empty.serialize())
    decisions = FreeformDecisions(
        stage="4a",
        decisions=(
            DecidedFreeformFinding(
                at="b.js:1",
                path="b.js",
                instruction="add",
                roles=(CHIEF,),
                reason="moved via add",
                moved_from="a.js:1",
                moved_to="b.js:1",
            ),
        ),
    )
    dec_path = tmp_path / "decided_4a.json"
    save_json(dec_path, decisions.serialize())
    jacket = _jacket_with_freeform_decisions(tmp_path, proof, dec_path)

    drafts = _draft(tmp_path / "drafts", "a.js", "const a = 1;\n")
    _draft(drafts, "b.js", b_before + "// Moved via add.\n")
    assert _lost(capsys, repo, "--jacket", jacket, drafts) == [
        "a.js\tDropped other.",
        "1 sentences in no file",
    ]


def test_freeform_delimited_comment_move_scopes_to_paragraph(tmp_path, capsys):
    from comment_review.desk.proof.freeform import (
        DecidedFreeformFinding,
        FreeformDecisions,
    )

    a_before = "/*\n * Moved para.\n *\n * Unrelated para.\n */\nint a = 1;\n"
    b_before = "/* Unrelated para. */\nint b = 1;\n"
    repo = _repo(tmp_path, {"a.c": a_before, "b.c": b_before})
    empty = ChiefCopy(format=CHIEF_COPY_FORMAT, stage="4a", dispatched=(), sheets=())
    proof = tmp_path / "empty.json"
    save_json(proof, empty.serialize())
    decisions = FreeformDecisions(
        stage="4a",
        decisions=(
            DecidedFreeformFinding(
                at="a.c:2",
                path="a.c",
                instruction="drop",
                roles=(CHIEF,),
                reason="moved para",
                moved_to="b.c:1",
            ),
        ),
    )
    dec_path = tmp_path / "decided_4a.json"
    save_json(dec_path, decisions.serialize())
    jacket = _jacket_with_freeform_decisions(tmp_path, proof, dec_path)

    drafts = _draft(tmp_path / "drafts", "a.c", "int a = 1;\n")
    _draft(drafts, "b.c", b_before + "/* Moved para. */\n")
    assert _lost(capsys, repo, "--jacket", jacket, drafts) == [
        "a.c\tUnrelated para.",
        "1 sentences in no file",
    ]
