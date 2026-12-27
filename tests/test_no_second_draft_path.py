"""Only one mechanism builds a draft tree: `flows/revise.py`'s `pull`.

`.superpowers/sdd/2026-08-28-the-mark-and-the-revise/task-12-brief.md`, delivering
`TODO/the-flow-assumes-every-role-reads-at-once.md` T7 and
`docs/plans/0.2.4-the-mark-and-the-collator.md` T2.7.

!! `commands/proof.py` CALLED `proof_setter.run` DIRECTLY UNTIL THIS TASK, beside
`flows/revise.py`'s own call -- two mechanisms assembling a draft tree, when
stage 7a must read ONE artifact: the final revise. This module pins that there
is exactly one caller left.

!! IT COUNTS CALLS, NOT TEXT, AND IT COUNTED TEXT FOR ONE COMMIT. The first
form asked `"proof_setter.run(" in p.read_text()`, which cannot tell a CALL from
a MENTION -- and `machine/repo.py`'s docstring cites the function by name while
calling nothing. MEASURED: that citation registered as a second caller, and the
docstring was REWORDED to get past the scan. ! A PROSE EDIT IN AN UNRELATED
MODULE TO SATISFY A GREP IS THE TEST BENDING THE CODE. The reword is reverted
and the question is asked of the syntax tree instead, where a citation in a
string is not a call.
"""

import ast

from conftest import ROOT as REPO


def _attr_chain(node: ast.AST) -> list[str] | None:
    """Return dotted identifiers `['a', 'b', 'c']` for `a.b.c`, else `None`."""
    parts: list[str] = []
    cur = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
        parts.reverse()
        return parts
    return None


def _calls_attr(source: str, obj: str, attr: str) -> bool:
    """Does this module CALL `obj.attr`, including via relative or package imports?"""
    tree = ast.parse(source)
    module_aliases = {obj}
    func_aliases: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == obj or alias.name.endswith(f".{obj}"):
                    if alias.asname:
                        module_aliases.add(alias.asname)
                    else:
                        module_aliases.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if mod == obj or mod.endswith(f".{obj}"):
                for alias in node.names:
                    if alias.name in (attr, "*"):
                        func_aliases.add(
                            attr if alias.name == "*" else (alias.asname or alias.name)
                        )
            else:
                for alias in node.names:
                    if alias.name == obj:
                        module_aliases.add(alias.asname or alias.name)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr == attr:
            chain = _attr_chain(func.value)
            if chain is not None:
                dotted = ".".join(chain)
                if dotted in module_aliases:
                    return True
        if isinstance(func, ast.Name) and func.id in func_aliases:
            return True
    return False


def _calls_proof_setter_run(source: str) -> bool:
    """Does this module CALL `proof_setter.run`, as against naming it?

    A mention in a docstring, a comment or any other string is not a call:
    only an `ast.Call` whose target is the attribute `run` on the name
    `proof_setter` counts.
    """
    return _calls_attr(source, "proof_setter", "run")


def test_only_one_path_builds_a_draft_tree():
    # EXPECTATION FROM docs/plans/0.2.4-the-mark-and-the-collator.md, T2.7:
    # one mechanism builds a draft tree, and it is the revise pull.
    callers = [
        p
        for p in (REPO / "src").rglob("*.py")
        if _calls_proof_setter_run(p.read_text(encoding="utf-8"))
    ]
    assert [p.name for p in callers] == ["revise.py"]


def test_only_set_proof_calls_revise_pull():
    callers = [
        p
        for p in (REPO / "src").rglob("*.py")
        if _calls_attr(p.read_text(encoding="utf-8"), "revise", "pull")
    ]
    assert [p.name for p in callers] == ["set_proof.py"]


def test_only_proof_setter_calls_compositor_set_page():
    callers = [
        p
        for p in (REPO / "src").rglob("*.py")
        if _calls_attr(p.read_text(encoding="utf-8"), "compositor", "set_page")
    ]
    assert [p.name for p in callers] == ["proof_setter.py"]


def test_naming_the_function_in_prose_is_not_calling_it():
    # ! WHAT PROVES THE CHECK ASKS THE RIGHT QUESTION. `machine/repo.py` cites
    # `proof_setter.run(alterations, binder, repo, repo)` in a measurement note
    # and calls nothing; under the substring form it read as a caller.
    cited = (
        '"""A note about proof_setter.run(alterations, binder, repo).\n'
        "\nrevise.pull(docket, repo, out) is prose too.\n"
        '\nStill prose, and still not a call.\n"""\n'
    )
    assert not _calls_proof_setter_run(cited)
    assert not _calls_attr(cited, "revise", "pull")
    assert not _calls_attr(
        "from comment_review.reading.compositor import set_page as sp\n",
        "compositor",
        "set_page",
    )
    assert _calls_proof_setter_run("proof_setter.run(docket, repo, scratch)\n")
    assert _calls_attr("revise.pull(docket, repo, out)\n", "revise", "pull")
    assert _calls_attr(
        "from comment_review.reading.compositor import set_page as sp\n"
        "sp(page, edits)\n",
        "compositor",
        "set_page",
    )
    assert _calls_attr(
        "import comment_review.flows.revise as r\nr.pull(d, repo, out)\n",
        "revise",
        "pull",
    )
    assert _calls_attr(
        "from . import revise as r\nr.pull(d, repo, out)\n",
        "revise",
        "pull",
    )
    assert _calls_attr(
        "import comment_review.flows.revise\n"
        "comment_review.flows.revise.pull(d, repo, out)\n",
        "revise",
        "pull",
    )


def test_unrelated_attribute_chains_are_not_module_calls():
    assert not _calls_attr("self.composer.run()\n", "composer", "run")
    assert not _calls_attr("self.proof_setter.run()\n", "proof_setter", "run")
    assert not _calls_attr("holder.compositor.set_page()\n", "compositor", "set_page")
    assert _calls_attr(
        "from pkg import proof_setter as ps\nps.run()\n",
        "proof_setter",
        "run",
    )
    assert _calls_attr(
        "from pkg import compositor as c\nc.set_page()\n",
        "compositor",
        "set_page",
    )
    assert _calls_attr(
        "import pkg.compositor as c\nc.set_page()\n",
        "compositor",
        "set_page",
    )
