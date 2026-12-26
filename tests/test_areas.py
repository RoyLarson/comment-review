"""The areas import in one direction, and nothing reaches across.

Roy, 2026-08-31, in two sentences: *"The flows can reach into the other
containers to either create them or have them create themselves. This keeps
things from having import circles and keeps a single definition for what a thing
is."* And the rule those serve: *"No direct coupling inside of ends and middle,
flows are neither they run the steps."*

    LEAF        reading, differences,   other leaves only
                constants, exceptions,
                read_from
    MACHINE     machine                 exceptions only
    INDEX       concordance             a leaf
    READ END    binder                  a leaf
    MIDDLE      desk                    a leaf
    WRITE END   docket, results         a leaf
    FLOW        flows                   anything -- they run the steps
    COMMAND     commands                commands siblings, flows, and the leaves

!! THE QUIET HALF IS WHAT THIS CHECKS, NOT THE LOUD ONE. A cycle announces
itself at import, and this tree has none -- measured 2026-08-31 by walking every
`ImportFrom`. The failure with no symptom is the DEFINITION: a module reaching
across has to know the other area's rules, so the rules end up stated twice and
one copy goes stale.

!! IT ASSERTS AN EXACT SET, NOT AN EMPTY ONE, BECAUSE THREE CROSSINGS ARE STILL
OPEN. A test demanding zero would fail for reasons this branch is not fixing,
and would then be relaxed rather than read -- which `docs/conventions.md` names
as the one crossing this repo has no tolerance for. Naming them makes a NEW
crossing fail while an old one stays visible and countable.

! IT IS A `backend` TEST DESPITE READING LIKE A GATE. `docs/lanes.md` files a
test under the lane that owns what it ASKS, and this asks whether the Python's
own areas hold -- not whether a release still installs. `tests/gates/` is
`systems`'.
"""

import ast
from pathlib import Path

import pytest
from conftest import ROOT

SRC = ROOT / "src" / "comment_review"

#: Each area, and the areas it may NOT name. A LEAF is absent because it may
#: import nothing above it and names no area at all; `flows` is absent because
#: it may reach anywhere -- it runs the steps. `commands` may import sibling
#: command modules, `flows`, and the leaves only.
FORBIDDEN = {
    "binder": ("desk", "docket", "results"),
    "desk": ("binder", "docket", "results"),
    "docket": ("binder", "desk", "results"),
    "results": ("binder", "desk", "docket"),
    "commands": ("machine", "binder", "desk", "docket", "results", "concordance"),
}

#: The crossings that EXIST and are not yet repaired, measured 2026-08-31 and
#: recorded in `docs/conventions.md`. Each is a real defect; this set is what
#: keeps them visible rather than asserted away.
#:
#: !! A ROW LEAVES THIS SET WHEN THE IMPORT GOES, NEVER TO MAKE A TEST PASS.
#: `desk/collator.py -> comment_review.docket.docket` was the fourth and left at
#: `P55`: the middle no longer builds the write end's artifact, because
#: `flows/transcribe.py::transcribe_copy` does.
KNOWN = {
    # WRITE END -> READ END. `results/compositor.py` reads `Page` and `page_for`.
    "results/compositor.py: comment_review.binder.page",
}


def crossings(forbidden: dict | None = None) -> set[str]:
    """Every import a module makes into an area that module may not name."""
    found = set()
    for area, may_not in (forbidden or FORBIDDEN).items():
        area_path = SRC / area
        paths = [area_path] if area_path.is_file() else sorted(area_path.rglob("*.py"))
        for path in paths:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            rel = path.relative_to(SRC).as_posix()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        parts = alias.name.split(".")
                        if (
                            len(parts) > 1
                            and parts[0] == "comment_review"
                            and parts[1] in may_not
                        ):
                            found.add(f"{rel}: {alias.name}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    parts = node.module.split(".")
                    if parts[0] != "comment_review":
                        continue
                    if len(parts) > 1 and parts[1] in may_not:
                        found.add(f"{rel}: {node.module}")
                    elif len(parts) == 1:
                        for alias in node.names:
                            if alias.name in may_not:
                                found.add(f"{rel}: comment_review.{alias.name}")
    return found


@pytest.fixture(scope="module")
def found() -> set[str]:
    """`crossings()` over the real `FORBIDDEN`, computed once for this file.

    ! IT PARSES 19 FILES, and two tests ask the same question of them. The walk
    is pure -- same tree, same map, same answer -- so running it per test was an
    exact duplication of a pure function's input rather than two measurements.
    The witness below cannot share it: it passes a different map, which is the
    whole point of it.
    """
    return crossings()


def test_a_leaf_file_crossing_is_detected(tmp_path, monkeypatch):
    (tmp_path / "differences.py").write_text(
        "from comment_review.desk.proof.place import Place\n", encoding="utf-8"
    )
    monkeypatch.setitem(crossings.__globals__, "SRC", tmp_path)
    assert crossings({"differences.py": ("desk",)}) == {
        "differences.py: comment_review.desk.proof.place"
    }


def test_a_commands_crossing_is_detected(tmp_path, monkeypatch):
    """`commands` catches `from`, `import`, and bare-package crossings alike,
    while allowing sibling `commands`, `flows`, and leaf imports."""
    commands = tmp_path / "commands"
    commands.mkdir()
    (commands / "sample.py").write_text(
        "\n".join(
            [
                "from comment_review import constants",
                "from comment_review.commands import report",
                "from comment_review.flows import verify",
                "from comment_review.desk.proof.edit_copy import EditCopy",
                "import comment_review.machine.repo",
                "from comment_review import binder",
                "",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setitem(crossings.__globals__, "SRC", tmp_path)
    assert crossings({"commands": FORBIDDEN["commands"]}) == {
        "commands/sample.py: comment_review.desk.proof.edit_copy",
        "commands/sample.py: comment_review.machine.repo",
        "commands/sample.py: comment_review.binder",
    }


@pytest.mark.parametrize(
    "leaf", ("differences", "constants", "exceptions", "read_from")
)
def test_pure_helpers_reach_no_higher_area(leaf):
    assert (SRC / f"{leaf}.py").is_file()
    assert (
        crossings(
            {
                f"{leaf}.py": (
                    "machine",
                    "binder",
                    "desk",
                    "docket",
                    "results",
                    "flows",
                    "commands",
                    "concordance",
                )
            }
        )
        == set()
    )


def test_no_area_reaches_across_except_known_crossings(found):
    assert found == KNOWN


def test_the_middle_no_longer_builds_the_write_ends_artifact(found):
    """`P55`. The one crossing this branch removed, asserted by name so a
    re-introduction fails here rather than only widening the set above."""
    assert not any(
        one.startswith("desk/") and "comment_review.docket" in one for one in found
    )


def test_the_walker_can_see_a_crossing():
    """!! THE CHECK'S OWN WITNESS -- `docs/gates.md`: *"does the check pass" is
    not the question; "could the check fail" is.* Run over a map that forbids an
    import the tree really makes, the walker must report it. Without this, a
    walker that silently read no files would pass every assertion above.
    """
    # `desk` legitimately imports the `reading` LEAF; forbidding it here proves
    # the walk reaches real `ImportFrom` nodes.
    assert crossings({"desk": ("reading",)}), "the walker found nothing at all"


def _module_identity(rel: str) -> tuple[str, tuple[str, ...]]:
    """Return `(module_name, package_parts)` for `rel` under `comment_review`."""
    parts = list(Path(rel).with_suffix("").parts)
    if parts[-1] == "__init__":
        pkg_parts = ("comment_review", *parts[:-1])
        module_name = ".".join(pkg_parts)
    else:
        pkg_parts = ("comment_review", *parts[:-1])
        module_name = ".".join(("comment_review", *parts))
    return module_name, pkg_parts


def _imported_targets(node: ast.AST, pkg_parts: tuple[str, ...]) -> list[str]:
    """Resolve absolute and relative imports made by `node`."""
    targets: list[str] = []
    if isinstance(node, ast.Import):
        targets.extend(alias.name for alias in node.names)
    elif isinstance(node, ast.ImportFrom):
        if node.level == 0:
            base_module = node.module or ""
        else:
            drop = node.level - 1
            if drop > len(pkg_parts):
                return []
            base = pkg_parts[: len(pkg_parts) - drop]
            if node.module:
                base_module = ".".join((*base, *node.module.split(".")))
            else:
                base_module = ".".join(base)
        if not base_module:
            return []
        if base_module == "comment_review.reading":
            targets.extend(f"{base_module}.{alias.name}" for alias in node.names)
        else:
            targets.append(base_module)
    return targets


def language_crossings(root: Path = SRC) -> set[tuple[str, str]]:
    """Imports of `comment_review.reading.<lang>` outside `readers` and `<lang>`."""
    reading_dir = root / "reading"
    if not reading_dir.is_dir():
        return set()
    languages = {
        entry.name
        for entry in reading_dir.iterdir()
        if entry.is_dir() and not entry.name.startswith("_")
    }
    found: set[tuple[str, str]] = set()
    for path in sorted(root.rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        module_name, pkg_parts = _module_identity(rel)
        module_parts = module_name.split(".")
        if module_name == "comment_review.reading.readers":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            for target in _imported_targets(node, pkg_parts):
                parts = target.split(".")
                if (
                    len(parts) >= 3
                    and parts[0] == "comment_review"
                    and parts[1] == "reading"
                    and parts[2] in languages
                ):
                    if module_parts[:3] == ["comment_review", "reading", parts[2]]:
                        continue
                    found.add((rel, target))
    return found


@pytest.mark.parametrize("area", sorted(FORBIDDEN))
def test_every_area_in_the_map_exists(area):
    """! A TYPO IN `FORBIDDEN` WOULD MAKE THIS CHECK ASK LESS AND STILL PASS,
    because `rglob` over a missing directory yields nothing."""
    assert (SRC / area).is_dir(), f"{area} is not an area of src/comment_review"


def test_no_module_outside_readers_and_language_package_imports_a_language_reader():
    assert language_crossings() == set()


def test_language_crossings_catches_direct_and_relative_reader_imports(tmp_path):
    (tmp_path / "reading" / "python").mkdir(parents=True)
    (tmp_path / "reading" / "rust").mkdir(parents=True)
    (tmp_path / "desk").mkdir(parents=True)
    (tmp_path / "reading" / "python" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "reading" / "rust" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "reading" / "readers.py").write_text(
        "from comment_review.reading.python.docstring import scan_python_paragraph\n"
        "from comment_review.reading.rust.scanner import scan_rust_paragraph\n",
        encoding="utf-8",
    )
    (tmp_path / "reading" / "python" / "ok.py").write_text(
        "from . import docstring\n", encoding="utf-8"
    )
    (tmp_path / "reading" / "comment.py").write_text(
        "from .python.docstring import scan_python_paragraph\n", encoding="utf-8"
    )
    (tmp_path / "desk" / "bad.py").write_text(
        "from comment_review.reading.rust.scanner import scan_rust_paragraph\n",
        encoding="utf-8",
    )
    (tmp_path / "reading" / "python" / "cross.py").write_text(
        "from ..rust.scanner import scan_rust_paragraph\n", encoding="utf-8"
    )
    assert language_crossings(tmp_path) == {
        ("desk/bad.py", "comment_review.reading.rust.scanner"),
        ("reading/comment.py", "comment_review.reading.python.docstring"),
        ("reading/python/cross.py", "comment_review.reading.rust.scanner"),
    }
