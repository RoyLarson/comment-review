"""The areas import in one direction, and nothing reaches across.

Roy, 2026-08-31, in two sentences: *"The flows can reach into the other
containers to either create them or have them create themselves. This keeps
things from having import circles and keeps a single definition for what a thing
is."* And the rule those serve: *"No direct coupling inside of ends and middle,
flows are neither they run the steps."*

    MACHINE     machine                 exceptions only
    LEAF        reading, differences,   other leaves only
                constants, exceptions,
                read_from
    INDEX       concordance             a leaf
    READ END    binder                  a leaf
    MIDDLE      desk                    a leaf
    WRITE END   docket, results         a leaf
    FLOW        flows                   anything -- they run the steps
    COMMAND     commands                commands siblings, flows, and the leaves

!! THE QUIET HALF IS WHAT THIS CHECKS, NOT THE LOUD ONE. A cycle announces
itself at import, and this tree has none. The failure with no symptom is the
DEFINITION: a module reaching across has to know the other area's rules, so the
rules end up stated twice and one copy goes stale.

! Pure areas (`reading`, `concordance`, `binder`, `desk`, `docket`, `results`)
also carry no direct filesystem reads, writes, or replacements (`open`,
`Path.read_text`, `Path.read_bytes`, `Path.write_text`, `Path.write_bytes`,
`os.replace`). The single shipped-resource read in `reading/language.py` reads
bundled TOML definitions through `importlib.resources.files`, not checkout I/O.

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
_REAL_SRC = SRC

LEAVES = frozenset({"reading", "differences", "constants", "exceptions", "read_from"})
PURE_AREAS = ("reading", "concordance", "binder", "desk", "docket", "results")

#: Each area and the areas it may import (in addition to itself).
ALLOWED: dict[str, frozenset[str]] = {
    "machine": frozenset({"exceptions"}),
    "reading": LEAVES,
    "differences": LEAVES,
    "constants": LEAVES,
    "exceptions": LEAVES,
    "read_from": LEAVES,
    "concordance": LEAVES,
    "binder": LEAVES,
    "desk": LEAVES,
    "docket": LEAVES,
    "results": LEAVES,
    "flows": frozenset(),
    "commands": frozenset({"commands", "flows", *LEAVES}),
}
ALL_AREAS = frozenset(ALLOWED)
ALLOWED["flows"] = ALL_AREAS

#: Top-level modules under `src/comment_review/` and what they may import.
TOP_LEVEL_ALLOWED: dict[str, frozenset[str]] = {
    "__init__.py": frozenset(),
    "__main__.py": frozenset({"commands", *LEAVES}),
}

#: Derived negative map for every area except `flows` (which may import all).
FORBIDDEN: dict[str, frozenset[str]] = {
    area: ALL_AREAS - allowed - {area}
    for area, allowed in ALLOWED.items()
    if area != "flows"
}
for _file, _allowed in TOP_LEVEL_ALLOWED.items():
    FORBIDDEN[_file] = ALL_AREAS - _allowed

#: Zero tolerated area crossings.
KNOWN: set[str] = set()

_IO_ATTRS = frozenset({"read_text", "read_bytes", "write_text", "write_bytes"})
_SRC_AST_CACHE: dict[Path, ast.AST] | None = None


def _ast_for(path: Path, root: Path) -> ast.AST:
    """Return parsed AST for `path`, caching scans over the real `SRC` tree."""
    global _SRC_AST_CACHE
    if root != _REAL_SRC:
        return ast.parse(path.read_text(encoding="utf-8"))
    if _SRC_AST_CACHE is None:
        _SRC_AST_CACHE = {
            p: ast.parse(p.read_text(encoding="utf-8"))
            for p in sorted(_REAL_SRC.rglob("*.py"))
        }
    return _SRC_AST_CACHE[path]


def _area_target(area: str, root: Path = SRC) -> Path:
    """Resolve an area key (package dir or leaf `.py` file) under `root`."""
    py_file = root / f"{area}.py"
    if py_file.is_file():
        return py_file
    return root / area


def crossings(forbidden: dict | None = None) -> set[str]:
    """Every import a module makes into an area that module may not name."""
    found = set()
    for area, may_not in (FORBIDDEN if forbidden is None else forbidden).items():
        area_path = _area_target(area, SRC)
        paths = [area_path] if area_path.is_file() else sorted(area_path.rglob("*.py"))
        for path in paths:
            tree = _ast_for(path, SRC)
            rel = path.relative_to(SRC).as_posix()
            _module_name, pkg_parts = _module_identity(rel)
            for node in ast.walk(tree):
                if not isinstance(node, (ast.Import, ast.ImportFrom)):
                    continue
                for target in _imported_targets(node, pkg_parts):
                    parts = target.split(".")
                    if (
                        len(parts) > 1
                        and parts[0] == "comment_review"
                        and parts[1] in may_not
                    ):
                        found.add(f"{rel}: {target}")
    return found


def _collect_import_aliases(
    tree: ast.AST,
) -> tuple[set[str], set[str], set[str], set[str], set[str], set[str], set[str]]:
    """Collect module and symbol aliases used for I/O and package resource checks."""
    builtins_mods: set[str] = set()
    io_mods: set[str] = set()
    os_mods: set[str] = set()
    open_fns: set[str] = set()
    replace_fns: set[str] = set()
    files_fns: set[str] = set()
    resources_mods: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.asname or alias.name
                if alias.name == "builtins":
                    builtins_mods.add(name)
                elif alias.name == "io":
                    io_mods.add(name)
                elif alias.name == "os":
                    os_mods.add(name)
                elif alias.name == "importlib.resources":
                    resources_mods.add(name)
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                name = alias.asname or alias.name
                if node.module in ("builtins", "io") and alias.name == "open":
                    open_fns.add(name)
                elif node.module == "os" and alias.name == "replace":
                    replace_fns.add(name)
                elif node.module == "importlib.resources" and alias.name == "files":
                    files_fns.add(name)
    return (
        builtins_mods,
        io_mods,
        os_mods,
        open_fns,
        replace_fns,
        files_fns,
        resources_mods,
    )


def _is_files_call(
    node: ast.AST, files_fns: set[str], resources_mods: set[str]
) -> bool:
    """Whether `node` is `importlib.resources.files(...)` (optionally chained)."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if isinstance(func, ast.Attribute) and func.attr == "joinpath":
        return _is_files_call(func.value, files_fns, resources_mods)
    if isinstance(func, ast.Name) and func.id in files_fns:
        return True
    return (
        isinstance(func, ast.Attribute)
        and func.attr == "files"
        and isinstance(func.value, ast.Name)
        and func.value.id in resources_mods
    )


def _resource_read_calls(
    tree: ast.AST, files_fns: set[str], resources_mods: set[str]
) -> set[ast.Call]:
    """`entry.read_text(...)` calls inside `for` loops over `files(...).iterdir()`."""
    exempt: set[ast.Call] = set()
    if not files_fns and not resources_mods:
        return exempt

    def walk_scope(body: list[ast.stmt], folders: set[str], entries: set[str]) -> None:
        local_folders = set(folders)
        for stmt in body:
            if isinstance(stmt, ast.Assign) and _is_files_call(
                stmt.value, files_fns, resources_mods
            ):
                for target in stmt.targets:
                    if isinstance(target, ast.Name):
                        local_folders.add(target.id)
                continue
            if isinstance(stmt, ast.For) and isinstance(stmt.target, ast.Name):
                iter_call = stmt.iter
                if (
                    isinstance(iter_call, ast.Call)
                    and iter_call.args
                    and isinstance(iter_call.func, ast.Name)
                    and iter_call.func.id == "sorted"
                ):
                    iter_call = iter_call.args[0]
                is_resource_iter = (
                    isinstance(iter_call, ast.Call)
                    and isinstance(iter_call.func, ast.Attribute)
                    and iter_call.func.attr == "iterdir"
                    and (
                        (
                            isinstance(iter_call.func.value, ast.Name)
                            and iter_call.func.value.id in local_folders
                        )
                        or _is_files_call(
                            iter_call.func.value, files_fns, resources_mods
                        )
                    )
                )
                loop_entries = (
                    entries | {stmt.target.id}
                    if is_resource_iter
                    else entries - {stmt.target.id}
                )
                walk_scope(stmt.body, local_folders, loop_entries)
                walk_scope(stmt.orelse, local_folders, entries)
                continue
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Fresh local scope per function so a same-named variable in
                # another function is never exempted.
                walk_scope(stmt.body, set(), set())
                continue
            for node in ast.walk(stmt):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "read_text"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in entries
                ):
                    exempt.add(node)

    if isinstance(tree, ast.Module):
        walk_scope(tree.body, set(), set())
    return exempt


def direct_io(root: Path = SRC, areas: tuple[str, ...] = PURE_AREAS) -> set[str]:
    """Direct file I/O calls inside the named areas."""
    found: set[str] = set()
    for area in areas:
        area_path = _area_target(area, root)
        paths = [area_path] if area_path.is_file() else sorted(area_path.rglob("*.py"))
        for path in paths:
            tree = _ast_for(path, root)
            rel = path.relative_to(root).as_posix()
            (
                builtins_mods,
                io_mods,
                os_mods,
                open_fns,
                replace_fns,
                files_fns,
                resources_mods,
            ) = _collect_import_aliases(tree)
            exempt = _resource_read_calls(tree, files_fns, resources_mods)
            open_mods = builtins_mods | io_mods
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                if isinstance(func, ast.Name) and (
                    func.id == "open" or func.id in open_fns
                ):
                    found.add(f"{rel}:{node.lineno}: open")
                elif isinstance(func, ast.Name) and func.id in replace_fns:
                    found.add(f"{rel}:{node.lineno}: os.replace")
                elif (
                    isinstance(func, ast.Attribute)
                    and isinstance(func.value, ast.Name)
                    and func.value.id in open_mods
                    and func.attr == "open"
                ):
                    kind = "builtins" if func.value.id in builtins_mods else "io"
                    found.add(f"{rel}:{node.lineno}: {kind}.open")
                elif (
                    isinstance(func, ast.Attribute)
                    and isinstance(func.value, ast.Name)
                    and func.value.id in os_mods
                    and func.attr == "replace"
                ):
                    found.add(f"{rel}:{node.lineno}: os.replace")
                elif isinstance(func, ast.Attribute) and func.attr in _IO_ATTRS:
                    if node in exempt:
                        continue
                    found.add(f"{rel}:{node.lineno}: {func.attr}")
    return found


@pytest.fixture(scope="module")
def found() -> set[str]:
    """`crossings()` over the real `FORBIDDEN`, computed once for this file."""
    return crossings()


def test_a_leaf_file_crossing_is_detected(tmp_path, monkeypatch):
    (tmp_path / "differences.py").write_text(
        "from comment_review.desk.proof.place import Place\n", encoding="utf-8"
    )
    monkeypatch.setitem(crossings.__globals__, "SRC", tmp_path)
    assert crossings({"differences": FORBIDDEN["differences"]}) == {
        "differences.py: comment_review.desk.proof.place"
    }


def test_upward_and_relative_area_crossings_are_detected(tmp_path, monkeypatch):
    for pkg in ("machine", "desk", "results"):
        (tmp_path / pkg).mkdir()
    (tmp_path / "machine" / "bad.py").write_text(
        "from comment_review.reading import series\n", encoding="utf-8"
    )
    (tmp_path / "desk" / "bad.py").write_text(
        "from comment_review.machine.repo import read_raw\n", encoding="utf-8"
    )
    (tmp_path / "results" / "bad.py").write_text(
        "from ..binder.page import Page\n", encoding="utf-8"
    )
    monkeypatch.setitem(crossings.__globals__, "SRC", tmp_path)
    assert crossings(
        {
            "machine": FORBIDDEN["machine"],
            "desk": FORBIDDEN["desk"],
            "results": FORBIDDEN["results"],
        }
    ) == {
        "machine/bad.py: comment_review.reading.series",
        "desk/bad.py: comment_review.machine.repo",
        "results/bad.py: comment_review.binder.page",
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
    assert crossings({leaf: FORBIDDEN[leaf]}) == set()


def test_every_top_level_module_belongs_to_the_area_map():
    known = ALL_AREAS | set(TOP_LEVEL_ALLOWED)
    found_top: set[str] = set()
    for entry in SRC.iterdir():
        if entry.name == "__pycache__":
            continue
        if entry.is_dir() and any(entry.rglob("*.py")):
            found_top.add(entry.name)
        elif entry.suffix == ".py":
            stem = entry.stem
            found_top.add(stem if stem in LEAVES else entry.name)
    assert found_top == known


def test_no_area_reaches_across_except_known_crossings(found):
    assert found == KNOWN


def test_no_pure_area_performs_direct_file_io():
    assert direct_io() == set()


def test_direct_io_catches_every_banned_call(tmp_path):
    desk = tmp_path / "desk"
    desk.mkdir()
    (desk / "bad.py").write_text(
        "\n".join(
            [
                "import builtins as b",
                "import io as i",
                "import os as o",
                "from builtins import open as b_open",
                "from io import open as i_open",
                "from os import replace as os_swap",
                "from pathlib import Path",
                "open('a')",
                "b.open('a')",
                "i.open('a')",
                "b_open('a')",
                "i_open('a')",
                "Path('a').read_text()",
                "Path('a').read_bytes()",
                "Path('a').write_text('x')",
                "Path('a').write_bytes(b'x')",
                "o.replace('a', 'b')",
                "os_swap('a', 'b')",
                "",
            ]
        ),
        encoding="utf-8",
    )
    reading = tmp_path / "reading"
    reading.mkdir()
    (reading / "language.py").write_text(
        "\n".join(
            [
                "from importlib.resources import files",
                "from pathlib import Path",
                "def good():",
                "    folder = files('comment_review').joinpath('references')",
                "    for entry in sorted(folder.iterdir(), key=lambda p: p.name):",
                "        entry.read_text(encoding='utf-8')",
                "def bad():",
                "    entry = Path('a')",
                "    entry.read_text()",
                "",
            ]
        ),
        encoding="utf-8",
    )
    assert direct_io(tmp_path, ("desk", "reading")) == {
        "desk/bad.py:8: open",
        "desk/bad.py:9: builtins.open",
        "desk/bad.py:10: io.open",
        "desk/bad.py:11: open",
        "desk/bad.py:12: open",
        "desk/bad.py:13: read_text",
        "desk/bad.py:14: read_bytes",
        "desk/bad.py:15: write_text",
        "desk/bad.py:16: write_bytes",
        "desk/bad.py:17: os.replace",
        "desk/bad.py:18: os.replace",
        "reading/language.py:9: read_text",
    }


def test_direct_io_witness_sees_real_flow_io():
    assert direct_io(SRC, ("flows",)), "the direct_io walker found nothing at all"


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
        if base_module in ("comment_review", "comment_review.reading"):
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
        tree = _ast_for(path, root)
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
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
    target = _area_target(area)
    assert target.exists(), f"{area} is not an area of src/comment_review"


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
