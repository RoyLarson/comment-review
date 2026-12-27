"""Every command an agent is told to run exists, and every flag it is given parses.

! EXPECTATION FROM `__main__.py`'s `COMMANDS` and each command's own argparse --
neither of which is the prose under test. `SKILL.md`, all five
`references/*.md` files, and all `src/plugin/agents/*.md` files are read as
prose, never imported, so a rename in the code cannot make this gate pass by
accident.

    uv run pytest -q tests/gates/test_skill_commands.py

! THE NAME HALF IS NOT ENOUGH ON ITS OWN. `galley` was the case that proved
it: the name used to resolve through an alias to `proof`, and the invocation
still could not run because it spelled flags `proof`'s parser refused. The
alias is gone (`docs/history.md`, 2026-08-28) -- every name in agent-facing
prose must now be a real entry in `COMMANDS`, with nothing standing in for it.
"""

import argparse
import functools
import importlib
import re

from conftest import ROOT

SKILL_DIR = ROOT / "src" / "plugin" / "skills" / "comment-review"
AGENTS_DIR = ROOT / "src" / "plugin" / "agents"

#: Every skill, reference, and agent file an agent reads that may name a command.
AGENT_FACING = (
    SKILL_DIR / "SKILL.md",
    SKILL_DIR / "references" / "write.md",
    SKILL_DIR / "references" / "review.md",
    SKILL_DIR / "references" / "reviewer-brief.md",
    SKILL_DIR / "references" / "compact.md",
    SKILL_DIR / "references" / "freeform.md",
    *sorted(AGENTS_DIR.glob("*.md")),
)

#: Commands present in `COMMANDS` before agent prose adopts them.
DEV_ONLY: frozenset[str] = frozenset()

#: `comment-review.py <name>` or `-m comment_review <name>` -- the name is the
#: first token after the launcher, never a flag (starts with `-`).
INVOCATION = re.compile(r'(?:comment-review\.py"?|-m\s+comment_review)\s+(\S+)')

#: The bare lowercase word after the name, continuation lines joined in: the
#: subcommand of a command that has subcommands.
WORD = re.compile(r"\s*([a-z][\w-]*)\b")

#: A long flag anywhere after the name -- `--repo`, `--out`, and so on.
FLAG = re.compile(r"--[\w-]+")

#: Fenced code block, blanked to preserve 1-based line numbers before scanning
#: for inline backtick command invocations.
FENCED_BLOCK = re.compile(r"```.*?```", re.DOTALL)

#: Unfenced inline backtick span `<cmd> <tail>` (allowing one wrapped line
#: inside the span).
INLINE_INVOCATION = re.compile(r"`([a-z_]+)\s+([^`\n]*(?:\n(?!\n)[^`\n]*)?)`")

#: At least one long flag inside an inline backtick span (`--proof`, etc.).
INLINE_FLAG = re.compile(r"--[a-z]")


@functools.cache
def _file_invocations(
    path,
) -> tuple[tuple[str, str | None, tuple[str, ...], str, int], ...]:
    """Cached invocation scan for a single Markdown file."""
    from comment_review.__main__ import COMMANDS

    raw = path.read_text(encoding="utf-8")
    lines = raw.splitlines()
    file_found: list[tuple[str, str | None, tuple[str, ...], str, int]] = []
    i = 0
    while i < len(lines):
        match = INVOCATION.search(lines[i])
        if not match:
            i += 1
            continue
        name = match.group(1)
        start = i
        text = lines[i][match.end() :]
        while lines[i].rstrip().endswith("\\") and i + 1 < len(lines):
            i += 1
            text += " " + lines[i]
        word = WORD.match(text.replace("\\", " "))
        file_found.append(
            (
                name,
                word.group(1) if word else None,
                tuple(FLAG.findall(text)),
                path.name,
                start + 1,
            )
        )
        i += 1

    unfenced = FENCED_BLOCK.sub(lambda m: "\n" * m.group(0).count("\n"), raw)
    for match in INLINE_INVOCATION.finditer(unfenced):
        if INVOCATION.search(match.group(0)):
            continue
        name, tail = match.group(1), match.group(2)
        if name not in COMMANDS or not INLINE_FLAG.search(tail):
            continue
        word = WORD.match(tail.replace("\\", " "))
        line_no = unfenced[: match.start()].count("\n") + 1
        file_found.append(
            (
                name,
                word.group(1) if word else None,
                tuple(FLAG.findall(tail)),
                path.name,
                line_no,
            )
        )

    file_found.sort(key=lambda item: item[4])
    return tuple(file_found)


def _invocations(
    paths=AGENT_FACING,
) -> list[tuple[str, str | None, list[str], str, int]]:
    """`(command name, the word after it, flags found beside it, filename,
    1-based line)` for every invocation in `paths`, the agent-facing files by
    default.

    ! A CONTINUATION LINE (ending `\\`) IS JOINED IN, so a flag on the second
    line of a two-line invocation -- `proof --repo . --jacket J.json \\` then
    `  --out DIR` -- is not missed. Also scans unfenced inline backtick spans
    `` `<cmd> ... --<flag>...` `` whose command is in `COMMANDS`.
    """
    found: list[tuple[str, str | None, list[str], str, int]] = []
    for path in paths:
        for name, word, flags, filename, line_no in _file_invocations(path):
            found.append((name, word, list(flags), filename, line_no))
    return found


@functools.cache
def _flags_of(command: str, word: str | None = None) -> frozenset[str] | None:
    """The long option strings `commands.<command>.main`'s own parser
    accepts, read from the parser itself rather than re-typed here.

    ! A COMMAND WITH SUBCOMMANDS is answered from the subcommand `word` names,
    so a flag is checked against the parser that takes it -- `addresses find
    --file` passes, and `addresses resolve --file` does not. `None` when the
    command has subcommands and `word` names none of them.

    !! CAPTURED BY MONKEYPATCHING `parse_args`, NOT BY RUNNING THE COMMAND.
    Every one of these `main()` functions builds its `ArgumentParser`, calls
    `add_argument` on it, and then calls `parse_args()` before doing anything
    else -- so patching `parse_args` to record `self` and raise stops the
    function at exactly that point, before any file is read or written.
    """
    module = importlib.import_module(f"comment_review.commands.{command}")
    captured: list[argparse.ArgumentParser] = []
    real_parse_args = argparse.ArgumentParser.parse_args

    def _capture(self, *args, **kwargs):
        captured.append(self)
        raise SystemExit(0)

    argparse.ArgumentParser.parse_args = _capture
    try:
        try:
            module.main()
        except SystemExit:
            pass
    finally:
        argparse.ArgumentParser.parse_args = real_parse_args
    assert len(captured) == 1, f"{command}.main() built {len(captured)} parsers"
    (parser,) = captured
    subcommands = [
        a for a in parser._actions if isinstance(a, argparse._SubParsersAction)
    ]
    if subcommands:
        if word not in subcommands[0].choices:
            return None
        chosen = subcommands[0].choices[word]
        assert isinstance(chosen, argparse.ArgumentParser)
        parser = chosen
    return frozenset(
        opt for opt in parser._option_string_actions if opt.startswith("--")
    )


def _unaccepted(invocations) -> list[tuple[str, str, str, int]]:
    """`(flag, command, filename, line)` for each flag its command refuses.

    A subcommand the command does not have is reported as its own row, with the
    word in place of a flag.
    """
    from comment_review.__main__ import COMMANDS

    bad = []
    for name, word, flags, path, line in invocations:
        if name not in COMMANDS:
            continue  # the other test already reports this invocation
        accepted = _flags_of(name, word)
        if accepted is None:
            bad.append((f"subcommand {word!r}", name, path, line))
            continue
        for flag in flags:
            if flag not in accepted:
                bad.append((flag, name, path, line))
    return bad


def test_every_command_named_in_agent_facing_prose_exists():
    from comment_review.__main__ import COMMANDS

    bad = [
        (name, path, line)
        for name, _word, _flags, path, line in _invocations()
        if name not in COMMANDS
    ]
    assert not bad, f"named a command not in COMMANDS: {bad}"


def test_every_flag_named_beside_it_is_accepted_by_that_command():
    bad = _unaccepted(_invocations())
    assert not bad, f"flag not accepted by its command's own parser: {bad}"


def test_a_flag_on_the_wrong_subcommand_is_refused():
    """The subcommand reading can fail: `--file` belongs to `addresses find`,
    so naming it beside `addresses resolve` is a row, and so is a subcommand
    the command does not have."""
    bad = _unaccepted(
        [
            ("addresses", "resolve", ["--file"], "probe", 1),
            ("addresses", "find", ["--file", "--line", "--series"], "probe", 2),
            ("addresses", "lookup", [], "probe", 3),
        ]
    )
    assert bad == [
        ("--file", "addresses", "probe", 1),
        ("subcommand 'lookup'", "addresses", "probe", 3),
    ]


def test_a_subcommand_on_a_continuation_line_is_read(tmp_path):
    """A command name ending its line still has its subcommand read from the
    next, as its flags are."""
    prose = tmp_path / "prose.md"
    prose.write_text(
        "python <skill>/scripts/comment-review.py addresses \\\n"
        "  find --repo <R> --file <p> --line 1 --series f\n",
        encoding="utf-8",
    )
    found = _invocations([prose])
    assert [word for _, word, *_ in found] == ["find"]
    assert _unaccepted(found) == []


def test_module_invocation_is_checked(tmp_path):
    """`-m comment_review <cmd>` cannot bypass command or flag checks."""
    prose = tmp_path / "prose.md"
    prose.write_text(
        "python -m comment_review gather --bogus-flag\n",
        encoding="utf-8",
    )
    found = _invocations([prose])
    assert [name for name, *_ in found] == ["gather"]
    assert _unaccepted(found) == [("--bogus-flag", "gather", "prose.md", 1)]


#: The files the task agent reads. Stage 7a sets pages from the run's jacket,
#: the run record every stage's closed proof is named in, so every `proof` they
#: run takes `--jacket`; `--copy` sets one role's own draft, which the brief
#: hands the reviewers.
TASK_AGENT_FILES = (
    SKILL_DIR / "SKILL.md",
    SKILL_DIR / "references" / "write.md",
)


def proof_without_the_jacket(
    paths=TASK_AGENT_FILES,
) -> list[tuple[list[str], str, int]]:
    """Every `proof` invocation in `paths` that sets pages from something
    other than the jacket: `(its flags, filename, 1-based line)`."""
    return [
        (flags, path, line)
        for name, _word, flags, path, line in _invocations(paths)
        if name == "proof" and "--jacket" not in flags
    ]


def test_the_task_agent_sets_pages_from_the_jacket():
    bad = proof_without_the_jacket()
    assert not bad, f"a task-agent `proof` that does not read --jacket: {bad}"


def test_a_proof_without_the_jacket_is_refused(tmp_path):
    """The check can fail: a `proof` reading a master proof or a copy is a
    row, and one reading the jacket is not."""
    prose = tmp_path / "SKILL.md"
    prose.write_text(
        "comment-review.py proof --proof P.json --repo . --out D\n"
        "comment-review.py proof --copy C.json --repo . --out D\n"
        "comment-review.py proof --jacket J.json --repo . --out D\n",
        encoding="utf-8",
    )
    assert proof_without_the_jacket([prose]) == [
        (["--proof", "--repo", "--out"], "SKILL.md", 1),
        (["--copy", "--repo", "--out"], "SKILL.md", 2),
    ]


#: Commands reserved for editorial roles, the condenser, or the copy chief --
#: never invoked by the managing editor (`SKILL.md`).
TASK_AGENT_FORBIDDEN: frozenset[str] = frozenset(
    {"mark", "diff_mark", "disposition", "freeform"}
)


def task_agent_forbidden_invocations(
    paths=TASK_AGENT_FILES,
) -> list[tuple[str, list[str], str, int]]:
    """Every invocation in `paths` naming a role- or chief-only command.

    Returns `(command name, flags, filename, 1-based line)` for each match in
    `TASK_AGENT_FORBIDDEN`.
    """
    return [
        (name, flags, path, line)
        for name, _word, flags, path, line in _invocations(paths)
        if name in TASK_AGENT_FORBIDDEN
    ]


def test_the_task_agent_invokes_no_editorial_role_or_chief_commands():
    bad = task_agent_forbidden_invocations()
    assert bad == [], f"task-agent SKILL.md invokes forbidden command(s): {bad}"


def test_an_editorial_command_in_skill_md_is_refused(tmp_path):
    """Every role- or chief-only command is caught in full and inline forms."""
    prose = tmp_path / "SKILL.md"
    prose.write_text(
        "comment-review.py disposition --proof P.json --out C.json\n"
        "comment-review.py mark --edit-copy C.json --withdraw\n"
        "comment-review.py diff_mark --answers A.json\n"
        "comment-review.py freeform decide --sheet S.json\n"
        "Send back `mark --edit-copy C --withdraw` and `disposition --out C`.\n"
        "Also forbid `diff_mark --answers A` and `freeform decide --out D`.\n"
        "Allow `collate --jacket J --stage 4a`.\n",
        encoding="utf-8",
    )
    assert task_agent_forbidden_invocations([prose]) == [
        ("disposition", ["--proof", "--out"], "SKILL.md", 1),
        ("mark", ["--edit-copy", "--withdraw"], "SKILL.md", 2),
        ("diff_mark", ["--answers"], "SKILL.md", 3),
        ("freeform", ["--sheet"], "SKILL.md", 4),
        ("mark", ["--edit-copy", "--withdraw"], "SKILL.md", 5),
        ("disposition", ["--out"], "SKILL.md", 5),
        ("diff_mark", ["--answers"], "SKILL.md", 6),
        ("freeform", ["--out"], "SKILL.md", 6),
    ]


def test_agent_facing_covers_skill_references_and_agents():
    """Every `references/*.md` and `src/plugin/agents/*.md` is in `AGENT_FACING`."""
    agent_mds = set(AGENTS_DIR.glob("*.md"))
    assert len(agent_mds) >= 7
    expected = {
        SKILL_DIR / "SKILL.md",
        *(SKILL_DIR / "references").glob("*.md"),
        *agent_mds,
    }
    assert len(AGENT_FACING) >= 13
    assert set(AGENT_FACING) == expected


def _unnamed_commands(
    commands,
    invocations,
    dev_only=DEV_ONLY,
) -> list[str]:
    """Sorted commands in `commands` (outside `dev_only`) absent from `invocations`.

    Asserts `set(dev_only) <= set(commands)` so a stale `DEV_ONLY` entry that
    no longer exists in `COMMANDS` also fails the gate.
    """
    command_set = {str(c) for c in commands}
    dev_set = {str(c) for c in dev_only}
    assert dev_set <= command_set, (
        f"stale dev_only entries not in commands: {sorted(dev_set - command_set)}"
    )
    named = {name for name, *_ in invocations}
    return sorted((command_set - dev_set) - named)


def test_dev_only_names_real_uninvoked_commands():
    """Every `DEV_ONLY` entry is in `COMMANDS` and uninvoked in `AGENT_FACING`."""
    from comment_review.__main__ import COMMANDS

    invoked = {name for name, *_ in _invocations()}
    assert DEV_ONLY <= set(COMMANDS)
    assert DEV_ONLY.isdisjoint(invoked)


def test_every_agent_facing_command_is_named_in_agent_facing_prose():
    """Every non-dev command in `COMMANDS` is invoked in `AGENT_FACING`."""
    from comment_review.__main__ import COMMANDS

    unnamed = _unnamed_commands(COMMANDS, _invocations())
    assert unnamed == [], f"agent-facing COMMANDS unnamed in AGENT_FACING: {unnamed}"


def test_an_added_command_left_unnamed_is_refused():
    """Adding a command to `COMMANDS` without naming it in `AGENT_FACING` fails."""
    from comment_review.__main__ import COMMANDS

    known = [(str(name), None, [], "probe", 1) for name in COMMANDS]
    assert _unnamed_commands((*COMMANDS, "new_subcommand"), known) == ["new_subcommand"]


def test_bogus_flag_in_an_agent_markdown_file_is_refused(tmp_path):
    """A bogus flag in an agent file is caught by `_invocations` + `_unaccepted`."""
    agent_md = tmp_path / "comment-review-example.md"
    agent_md.write_text(
        "comment-review.py addresses find --bogus-flag\n",
        encoding="utf-8",
    )
    found = _invocations([agent_md])
    assert _unaccepted(found) == [
        ("--bogus-flag", "addresses", agent_md.name, 1),
    ]


def test_inline_backtick_command_flags_are_checked(tmp_path):
    """Inline backticked commands in prose have their flags checked too."""
    prose = tmp_path / "SKILL.md"
    prose.write_text(
        "Fold answers with `turn --not-a-real-flag\n  --proof P.json`.\n",
        encoding="utf-8",
    )
    found = _invocations([prose])
    assert [(name, flags, line) for name, _w, flags, _p, line in found] == [
        ("turn", ["--not-a-real-flag", "--proof"], 1)
    ]
    assert _unaccepted(found) == [
        ("--not-a-real-flag", "turn", "SKILL.md", 1),
    ]


def test_quoted_script_path_invocations_are_checked(tmp_path):
    """Check quoted `"<python>"` and `"<skill>/scripts/comment-review.py"` calls."""
    prose = tmp_path / "prose.md"
    prose.write_text(
        '"<python>" "<skill>/scripts/comment-review.py" addresses \\\n'
        '  find --repo "<R>" --file "<p>" --line 1 --series f\n'
        '"<python>" "<skill>/scripts/comment-review.py" mark --edit-copy "<copy>"'
        " --not-a-real-flag\n",
        encoding="utf-8",
    )
    found = _invocations([prose])
    assert [(name, word, flags, line) for name, word, flags, _p, line in found] == [
        ("addresses", "find", ["--repo", "--file", "--line", "--series"], 1),
        ("mark", None, ["--edit-copy", "--not-a-real-flag"], 3),
    ]
    assert _unaccepted(found) == [
        ("--not-a-real-flag", "mark", "prose.md", 3),
    ]
