"""No shipped file calls the mark's field a `verdict`, or the per-role
container a `sheet`.

`decision-log.md Vocabulary: #17`, `#28`.

    uv run pytest -q tests/gates/test_vocabulary.py

`verdict` was struck 2026-08-27 in favour of `instruction` -- see
`docs/decision-log.md Vocabulary: #17`. A line citing that ruling is exempt;
everything else under `src/`, which is what ships, must not use the retired word.

! A FENCED BLOCK IS LITERAL SYNTAX, NOT PROSE, so a line inside one is skipped
-- a shell invocation, a JSON worked example and an ASCII table each spell an
exact string a reader is meant to type or match verbatim, the same reason a
real filename (`verdicts.py`, kept by `prototype/`) or a real identifier
(`TestEveryVerdictThePlacesCanEXPRESSGetsThroughTheChain`, in `tests/`) is not
reworded. `SKILL.md`'s stage 5 command names a subcommand that no longer
exists in `src/comment_review/__main__.py`'s `COMMANDS` -- tracked separately
in `TODO/the-skill-names-commands-that-moved-to-prototype.md` -- and inventing
a replacement token here would be worse than leaving the broken one legible.
"""

import ast
import io
import re
import sys
import tokenize
from pathlib import Path

from conftest import ROOT

sys.path.insert(0, str(ROOT / "scripts"))
import check_vocabulary as cv  # noqa: E402

REPO = ROOT

_SKILL_DIR = ROOT / "src" / "plugin" / "skills" / "comment-review"

#: Every skill and reference file an agent reads that may name a container --
#: matches `test_skill_commands.py`'s own `AGENT_FACING`.
AGENT_FACING = (
    _SKILL_DIR / "SKILL.md",
    _SKILL_DIR / "references" / "write.md",
    _SKILL_DIR / "references" / "review.md",
    _SKILL_DIR / "references" / "reviewer-brief.md",
    _SKILL_DIR / "references" / "compact.md",
    _SKILL_DIR / "references" / "freeform.md",
)


def test_no_shipped_file_calls_the_field_a_verdict():
    offenders = []
    for path in (REPO / "src").rglob("*"):
        if path.suffix not in {".md", ".py", ".toml"} or not path.is_file():
            continue
        fenced = False
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip().startswith("```"):
                fenced = not fenced
                continue
            if fenced:
                continue
            if "verdict" in line.lower() and "decision-log" not in line:
                offenders.append(f"{path.relative_to(REPO)}:{n}")
    assert offenders == [], offenders


#: The retired PER-ROLE-CONTAINER phrasing (`decision-log.md Vocabulary:
#: #28`) always paired `sheet` with `role` -- "Hand a role a sheet to fill",
#: "role: the editorial role this sheet is for". The PAGE-UNIT sense pairs
#: `sheet` with `page` ("one sheet per page"), and `style sheet` (declared in
#: `vocabulary.toml`, the stage-1.5 doc-convention artifact) pairs it with
#: `style`. `role` within 40 characters of `sheet`, on a line naming neither
#: `page` nor `style sheet`, is the retired sense.
_ROLE_NEAR_SHEET = re.compile(
    r"\bsheet\b.{0,40}\brole\b|\brole\b.{0,40}\bsheet\b", re.IGNORECASE
)
_SAFE_SHEET_CONTEXT = re.compile(
    r"\b(?:style sheets?|freeform sheets?|role files?)\b", re.IGNORECASE
)
_PAGE_WORD = re.compile(r"\bpages?\b", re.IGNORECASE)

#: Shipped source roots scanned for the retired per-role-container `sheet` sense:
#: - `src/plugin`: every shipped `.md` agent, skill, and reference document.
#: - `src/comment_review`: every shipped `.py` source module and `.toml` reference
#:   file, where comments, docstrings, and diagnostics are authored.
#: - `src/comment-review.py`: the shipped CLI launcher.
#:
#: `plugins/comment-review/` is deliberately out because `scripts/release.py`
#: builds it from `src/plugin/` and `src/comment_review/` at release time, so
#: scanning `plugins/` would inspect a stale build between releases or report
#: every `src/` offender twice. `docs/`, `tests/`, and `prototype/` are records,
#: checks, and historical reference rather than shipped files.
SHEET_GATE_ROOTS: tuple[Path, ...] = (
    REPO / "src" / "plugin",
    REPO / "src" / "comment_review",
    REPO / "src" / "comment-review.py",
)


def _python_prose_lines(text: str) -> list[tuple[int, str]]:
    """Extract docstrings and `#` comments from Python, falling back to raw lines."""
    try:
        tree = ast.parse(text)
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (SyntaxError, tokenize.TokenError, IndentationError):
        return list(enumerate(text.splitlines(), 1))

    lines: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(
            node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            if (
                node.body
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)
            ):
                stmt = node.body[0]
                doc_text = node.body[0].value.value
                for offset, doc_line in enumerate(doc_text.splitlines()):
                    lines.append((stmt.lineno + offset, doc_line))
    for tok in tokens:
        if tok.type == tokenize.COMMENT:
            lines.append((tok.start[0], tok.string))
    lines.sort(key=lambda pair: pair[0])
    return lines


def _prose_lines_for(path: Path) -> list[tuple[int, str]]:
    """Return prose `(line_number, text)` pairs for `.md`, `.py`, or `.toml`."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".py":
        return _python_prose_lines(text)
    if path.suffix == ".md":
        out: list[tuple[int, str]] = []
        fenced = False
        for n, line in enumerate(text.splitlines(), 1):
            if line.strip().startswith("```"):
                fenced = not fenced
                continue
            if not fenced:
                out.append((n, line))
        return out
    return list(enumerate(text.splitlines(), 1))


def sheet_as_role_container_offenders(
    roots: tuple[Path, ...] = SHEET_GATE_ROOTS,
) -> list[str]:
    """Return `<relpath>:<line>` where prose uses `sheet` as a per-role container."""
    files: list[Path] = []
    for root in roots:
        if root.is_file():
            files.append(root)
        elif root.is_dir():
            files.extend(
                p
                for p in root.rglob("*")
                if p.suffix in {".md", ".py", ".toml"} and p.is_file()
            )
    offenders: list[str] = []
    for path in sorted(set(files)):
        try:
            label = path.relative_to(REPO).as_posix()
        except ValueError:
            label = path.as_posix()
        for n, line in _prose_lines_for(path):
            if _PAGE_WORD.search(line):
                continue
            cleaned = _SAFE_SHEET_CONTEXT.sub("", line)
            if _ROLE_NEAR_SHEET.search(cleaned):
                offenders.append(f"{label}:{n}")
    return offenders


def test_no_agent_facing_file_calls_the_per_role_container_a_sheet():
    """EXPECTATION FROM `docs/vocabulary.md`'s four-container table
    (`decision-log.md Vocabulary: #28`): `sheet` names the PAGE-UNIT inside
    an `edit_copy`, never the per-role container.

    ! MEASURED 2026-08-29: every `sheet` mention in `AGENT_FACING` today is
    `style sheet` (the declared stage-1.5 term) or one of its anaphoric
    continuations ("the sheet"); none is the per-role container, so no
    rename was owed to any of these six files.
    """
    assert sheet_as_role_container_offenders(AGENT_FACING) == []


def test_no_shipped_file_calls_the_per_role_container_a_sheet():
    """No shipped file under `SHEET_GATE_ROOTS` uses `sheet` as per-role container."""
    assert sheet_as_role_container_offenders(SHEET_GATE_ROOTS) == []


def test_sheet_rename_gate_fires_on_retired_sense_in_newly_covered_python_root(
    tmp_path,
):
    """Widened `SHEET_GATE_ROOTS` flags retired `sheet` prose in `.py/.toml/.md`."""
    py_file = tmp_path / "sample.py"
    py_file.write_text(
        "# role: the editorial role this sheet is for\n"
        'def f():\n    """Hand a role a sheet to fill."""\n',
        encoding="utf-8",
    )
    md_file = tmp_path / "note.md"
    md_file.write_text("Hand a role a sheet to fill.\n", encoding="utf-8")
    toml_file = tmp_path / "cfg.toml"
    toml_file.write_text(
        "# role: the editorial role this sheet is for\n", encoding="utf-8"
    )

    offenders = sheet_as_role_container_offenders((tmp_path,))
    assert len(offenders) == 4, offenders

    py_file.write_text(
        "# role: the editorial role this edit copy is for\n"
        'def f():\n    """Hand a role an edit copy to fill."""\n',
        encoding="utf-8",
    )
    md_file.write_text("Hand a role an edit copy to fill.\n", encoding="utf-8")
    toml_file.write_text(
        "# role: the editorial role this edit copy is for\n", encoding="utf-8"
    )
    assert sheet_as_role_container_offenders((tmp_path,)) == []


def test_check_vocabulary_derives_freeform_for_its_five_roles():
    """`check_vocabulary.text_for` includes `freeform.md` for its 5 roles only."""
    freeform_text = (cv.REFERENCES / "freeform.md").read_text(encoding="utf-8")
    for role in (
        "task-agent",
        "ownership-context",
        "block-context",
        "function-context",
        "module-context",
    ):
        role_text = cv.text_for(role)
        assert role_text is not None
        assert freeform_text in role_text, role
    for role in ("compact", "review"):
        role_text = cv.text_for(role)
        assert role_text is not None
        assert freeform_text not in role_text, role
    assert cv.main() == 0
