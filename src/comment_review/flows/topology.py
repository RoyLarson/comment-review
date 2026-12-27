"""TOPOLOGY -- does a topology fit a binder, and write one that does.

    fit(stages, binder)          every way the topology does not fit, or []
    compose(directives, binder)  a topology's TEXT that fits by construction

! WHY A FLOW AND NOT `desk/topology.py`: `read` takes text and has no binder,
so it cannot ask whether a dispatch reaches a page; `fit` needs the binder and
`flows.fan_out.partition`, and the middle may import neither.
"""

import json
from glob import escape
from typing import NamedTuple

from comment_review.binder.binder import Binder
from comment_review.desk.stages import STAGE_ACTORS, Stage
from comment_review.desk.topology import read as _read_topology
from comment_review.flows.fan_out import OverlappingShards, UncoveredPage, partition


def read_topology(text: str) -> tuple[list[Stage], str]:
    """Parse topology TOML text through `desk.topology.read`."""
    return _read_topology(text)


#: A stage's name and, in order, `(role, ways)` -- how many shards the role is
#: split into. `ways == 1` is one dispatch over every page.
Directive = tuple[str, list[tuple[str, int]]]


class Misfit(NamedTuple):
    """One way a topology does not fit a binder.

    Attributes:
        kind: `overlap` (a page in two shards of one role), `uncovered` (a
            page no shard of a role reaches), never `reads`, the label
            `commands.topology` prints `read`'s refusal under.
        stage: the stage's name.
        detail: what to look at -- the role, the pages, and, on an
            `uncovered`, the stage's globs.
    """

    kind: str
    stage: str
    detail: str


def fit(stages: list[Stage], binder: Binder) -> list[Misfit]:
    """Every misfit between these stages and this binder; `[]` when it fits.

    ! The guards are `fan_out.partition`'s, not a second copy. `fit` runs the
    same partition `fan` will run and turns its two refusals into misfits, so a
    topology `fit` passes is one `fan` will not refuse. A glob that matches no
    page is not a third kind: it either leaves a page uncovered, which the guard
    names, or costs nothing, and the agent that wrote it reads the result. What
    `fit` adds is the stage's globs on an `uncovered` detail, so that agent sees
    which glob missed.

    ! One misfit per stage at most: `partition` raises on the first role that
    fails, and the caller fixes the topology and runs it again.
    """
    out: list[Misfit] = []
    for stage in stages:
        globs = ", ".join(repr(p) for d in stage.dispatches for p in d.paths) or "none"
        try:
            partition(binder, stage)
        except OverlappingShards as exc:
            out.append(Misfit("overlap", stage.name, str(exc)))
        except UncoveredPage as exc:
            out.append(
                Misfit("uncovered", stage.name, f"{exc} -- the stage's globs: {globs}")
            )
    return out


def _toml_string(s: str) -> str:
    # ! JSON's string escaping is a subset of TOML's basic-string escaping for
    # every character in the Basic Multilingual Plane; one above it is escaped
    # as a surrogate pair, which TOML refuses, and the stdlib has a JSON encoder
    # and no TOML one. A test round-trips a quote through `read`.
    return json.dumps(s)


#: A stage's `cap`, `series` and `admits` keys, by stage name, as `compose`
#: writes them onto that stage's row. `read` checks the values.
RowKeys = dict[str, dict[str, int | list[str]]]


def compose(
    directives: list[Directive], binder: Binder, keys: RowKeys | None = None
) -> str:
    """A topology, as text, that `read` accepts and `fit` passes for `binder`.

    Every stage is `editorial`; the first reads `original` and each later one
    reads the revise of the stage before it. A role split `ways` > 1 gets
    `ways` dispatches, each carrying explicit paths -- see `_deal` -- so it
    fits by construction rather than by a glob that happens to match. `keys`
    adds a stage's `cap`, `series` or `admits` to its row, which is how a
    compacting stage is written.

    Each stage names at least one role and no role twice; neither is refused
    here, and the text built from either fails -- an empty stage in `read`, a
    repeated role in `fit`, as an `overlap`.

    Raises:
        ValueError: a role outside the closed set, a split below one way or
            above the binder's file count, `keys` naming no directive's stage,
            or a boolean value in `keys`.
    """
    keys = keys or {}
    unknown = sorted(set(keys) - {name for name, _ in directives})
    if unknown:
        raise ValueError(f"stage {unknown[0]!r} has keys and no --stage")
    paths = sorted([*(page.path for page in binder.pages), *binder.freeform])
    shards: dict[int, list[list[str]]] = {}
    lines: list[str] = []
    previous: str | None = None
    for name, roles in directives:
        lines += ["[[stage]]", f"name = {_toml_string(name)}", 'kind = "editorial"']
        lines.append(
            f'reads = "revise:{previous}"' if previous else 'reads = "original"'
        )
        for key, value in keys.get(name, {}).items():
            if isinstance(value, bool):
                raise ValueError(
                    f"stage {name!r}: key {key!r} is a bool ({value!r}), not an int"
                )
            if isinstance(value, int):
                lines.append(f"{key} = {value}")
            else:
                listed = ", ".join(_toml_string(one) for one in value)
                lines.append(f"{key} = [{listed}]")
        for role, ways in roles:
            if role not in STAGE_ACTORS:
                raise ValueError(f"stage {name!r}: {role!r} is not a known role")
            if ways < 1 or ways > len(paths):
                where = f"stage {name!r}: {role!r}"
                raise ValueError(f"{where} split {ways} ways over {len(paths)} files")
            for i in range(ways):
                lines += ["  [[stage.dispatch]]", f"  role = {_toml_string(role)}"]
                if ways > 1:
                    if ways not in shards:
                        shards[ways] = _deal(binder, ways)
                    dealt = shards[ways][i]
                    shard = ", ".join(_toml_string(escape(p)) for p in dealt)
                    lines.append(f"  paths = [{shard}]")
        lines.append("")
        previous = name
    return "\n".join(lines)


def _deal(binder: Binder, ways: int) -> list[list[str]]:
    """The binder's files dealt into `ways` shards holding near-equal places.

    Pages go heaviest first, each to the shard holding the fewest places, ties
    to the one holding the fewest files. A freeform file holds no place, so
    each goes after the pages to the shard holding the fewest files. Every
    shard gets a file when `ways` is at most the file count.
    """
    places = [0] * ways
    dealt: list[list[str]] = [[] for _ in range(ways)]
    pages = sorted(binder.pages, key=lambda page: (-len(page.paragraphs), page.path))
    for page in pages:
        i = min(range(ways), key=lambda n: (places[n], len(dealt[n])))
        places[i] += len(page.paragraphs)
        dealt[i].append(page.path)
    for path in sorted(binder.freeform):
        dealt[min(range(ways), key=lambda n: len(dealt[n]))].append(path)
    return [sorted(shard) for shard in dealt]
