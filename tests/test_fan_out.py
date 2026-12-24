"""`flows/fan_out.py`: a stage's dispatches split a binder into edit_copies.

! INPUT FROM REALITY, throughout -- a real binder over `DESK` through
`binder_of`, matching `tests/test_distribute_flow.py`'s own pattern. Nothing here
hand-writes a page or a row.
"""

import os
from dataclasses import replace
from pathlib import Path

import pytest
from helpers import binder_of

from comment_review.binder.binder import Binder
from comment_review.desk.stages import Dispatch, Kind, Role, Stage
from comment_review.flows.fan_out import OverlappingShards, UncoveredPage, dealt

# !! ABSOLUTE, matching `tests/test_distribute_flow.py`'s own `DESK` -- a relative
# `Path("src/comment_review/desk")` only rglobs correctly when the suite runs
# from the repo root.
DESK = Path(__file__).resolve().parents[1] / "src" / "comment_review" / "desk"

#: The whole package, for the one case that needs a page path holding a real
#: `/` -- `DESK` alone is flat, so no pattern over it can demonstrate a glob
#: crossing a directory separator.
SRC = Path(__file__).resolve().parents[1] / "src" / "comment_review"


def _copies(binder: Binder, stage: Stage) -> list[dict]:
    """The seeded edit_copy of each dispatch `dealt` pairs with its binder."""
    return [copy for _received, copy in dealt(binder, stage)]


def test_every_page_reaches_exactly_one_shard_of_each_role():
    binder = binder_of(DESK)
    names = sorted(page.path for page in binder.pages)
    stage = Stage(
        "4c",
        Kind.EDITORIAL,
        "original",
        (
            Dispatch(Role.BLOCK_CONTEXT, (names[0],)),
            Dispatch(Role.BLOCK_CONTEXT, tuple(names[1:])),
            Dispatch(Role.MODULE_CONTEXT, ()),
        ),
    )
    copies = _copies(binder, stage)

    block = [c for c in copies if c["role"] == "block-context"]
    seen = [s["path"] for c in block for s in c["sheets"]]
    assert sorted(seen) == names  # every page, once
    assert len(seen) == len(set(seen))  # no page twice

    whole = [c for c in copies if c["role"] == "module-context"][0]
    assert sorted(s["path"] for s in whole["sheets"]) == names


def test_a_page_in_two_shards_of_one_role_is_refused():
    binder = binder_of(DESK)
    name = binder.pages[0].path
    stage = Stage(
        "4c",
        Kind.EDITORIAL,
        "original",
        (
            Dispatch(Role.BLOCK_CONTEXT, (name,)),
            Dispatch(Role.BLOCK_CONTEXT, (name,)),
        ),
    )
    with pytest.raises(OverlappingShards):
        _copies(binder, stage)


def test_a_page_no_dispatch_of_a_role_covers_is_refused():
    # A different role's dispatch reaches every page in the binder -- one
    # earlier over `paths` is deliberately narrower, so `names[1:]` never
    # reaches a `block-context` shard at all.
    binder = binder_of(DESK)
    names = sorted(page.path for page in binder.pages)
    assert len(names) > 1, "DESK must hold more than one page for this case"
    stage = Stage(
        "4c",
        Kind.EDITORIAL,
        "original",
        (
            Dispatch(Role.BLOCK_CONTEXT, (names[0],)),
            Dispatch(Role.MODULE_CONTEXT, ()),
        ),
    )
    with pytest.raises(UncoveredPage):
        _copies(binder, stage)


def test_two_different_roles_over_the_same_page_is_not_a_conflict():
    # Four roles reading one binder is the ordinary case -- no overlap guard
    # applies ACROSS roles, only within one role's own dispatches.
    binder = binder_of(DESK)
    stage = Stage(
        "4c",
        Kind.EDITORIAL,
        "original",
        (
            Dispatch(Role.BLOCK_CONTEXT, ()),
            Dispatch(Role.FUNCTION_CONTEXT, ()),
        ),
    )
    copies = _copies(binder, stage)
    assert [c["role"] for c in copies] == ["block-context", "function-context"]


def test_a_binder_that_cannot_say_which_tree_it_read_NEVER_REACHES_THE_FAN():
    """!! THE REFUSAL MOVED TO THE BOUNDARY ON 2026-08-31 -- `Process: #67`,
    and this test moved with it.

    It read `del binder["read_from"]` and expected `seed` and `fan` to raise
    `KeyError` on the same binder -- the shape an artifact read from disk could
    take, because `binder.read` never checked the field on the way in. **A
    `Binder` cannot take it**: `deserialize` refuses the artifact by name, so
    there is no such object for either function to be handed.

    ! WHAT IS ASSERTED IS THEREFORE THE BOUNDARY, and that it names the field
    rather than failing somewhere downstream. The old test's real subject --
    *fanning out must not supply a default the direct path refuses* -- is
    `test_every_shard_carries_the_binder_s_own_read_from` below, which still
    compares the two answers on one binder.
    """
    wire = binder_of(DESK).serialize()
    del wire["read_from"]
    got, problems = Binder.deserialize("b.json", wire)
    assert got is None
    assert any("carries no `read_from`" in p for p in problems)


def test_every_shard_carries_the_binder_s_own_read_from():
    binder = binder_of(DESK)
    stage = Stage(
        "4c",
        Kind.EDITORIAL,
        "original",
        (Dispatch(Role.BLOCK_CONTEXT, ()), Dispatch(Role.MODULE_CONTEXT, ())),
    )
    assert [c["read_from"] for c in _copies(binder, stage)] == [
        binder.read_from,
        binder.read_from,
    ]


def test_the_glob_matches_across_a_directory_separator():
    # `fnmatch`'s `*` is not path-aware -- documented on `fan_out.py` itself.
    # `DESK` alone is flat, so this uses the whole package, whose pages
    # include a real separator (`tests/helpers.py`'s `pages_of` stamps
    # `path.relative_to(root)` verbatim, so the separator is whatever the
    # platform writes -- `os.sep`, not assumed to be `/`).
    binder = binder_of(SRC)
    names = sorted(page.path for page in binder.pages)
    nested = [n for n in names if os.sep in n]
    assert nested, "SRC must hold at least one nested page for this case"
    stage = Stage(
        "4c",
        Kind.EDITORIAL,
        "original",
        (Dispatch(Role.BLOCK_CONTEXT, ("*.py",)),),
    )
    copies = _copies(binder, stage)
    assert sorted(s["path"] for s in copies[0]["sheets"]) == names


@pytest.mark.parametrize("cap", [0, 2])
def test_a_stage_with_a_cap_deals_no_freeform_file(cap):
    """A compacting stage condenses addressed places; stage 5 holds a freeform
    comment to the cap, so a row that sets one deals no freeform file and its
    received binder lists none."""
    binder = replace(binder_of(DESK), freeform=("notes.js",))
    stage = Stage(
        "6",
        Kind.EDITORIAL,
        "original",
        (Dispatch(Role.BLOCK_CONTEXT, ()),),
        cap=cap,
        series=("b", "c") if cap else (),
    )
    ((received, _copy),) = dealt(binder, stage)
    assert received.freeform == (() if cap else ("notes.js",))


def test_an_arrival_is_dealt_to_the_lighter_shard_per_role_without_overlap():
    binder = binder_of(DESK)
    by_weight = sorted(binder.pages, key=lambda page: (len(page.paragraphs), page.path))
    assert len(by_weight) >= 3
    light, arrived, *heavy = by_weight
    heavy_paths = tuple(page.path for page in heavy)
    assert sum(len(page.paragraphs) for page in heavy) > len(light.paragraphs)

    stage = Stage(
        "4c",
        Kind.EDITORIAL,
        "revise:4a",
        (
            Dispatch(Role.BLOCK_CONTEXT, heavy_paths),
            Dispatch(Role.BLOCK_CONTEXT, (light.path,)),
            Dispatch(Role.FUNCTION_CONTEXT, (light.path,)),
            Dispatch(Role.FUNCTION_CONTEXT, heavy_paths),
            Dispatch(Role.MODULE_CONTEXT, ()),
        ),
    )
    packets = dealt(binder, stage, arrivals=frozenset({arrived.path}))
    all_names = sorted(page.path for page in binder.pages)

    block_0, block_1, func_0, func_1, mod_0 = [received for received, _ in packets]
    assert arrived.path not in [p.path for p in block_0.pages]
    assert sorted(p.path for p in block_1.pages) == sorted([light.path, arrived.path])
    assert (
        sorted([*(p.path for p in block_0.pages), *(p.path for p in block_1.pages)])
        == all_names
    )

    assert sorted(p.path for p in func_0.pages) == sorted([light.path, arrived.path])
    assert arrived.path not in [p.path for p in func_1.pages]
    assert (
        sorted([*(p.path for p in func_0.pages), *(p.path for p in func_1.pages)])
        == all_names
    )

    assert [p.path for p in mod_0.pages] == [p.path for p in binder.pages]


def test_an_uncovered_page_outside_arrivals_is_still_refused():
    binder = binder_of(DESK)
    names = sorted(page.path for page in binder.pages)
    assert len(names) >= 3
    covered, arrived, uncovered, *rest = names
    stage = Stage(
        "4c",
        Kind.EDITORIAL,
        "revise:4a",
        (
            Dispatch(Role.BLOCK_CONTEXT, (covered,)),
            Dispatch(Role.BLOCK_CONTEXT, tuple(rest) if rest else (covered,)),
        ),
    )
    if not rest:
        stage = Stage(
            "4c",
            Kind.EDITORIAL,
            "revise:4a",
            (Dispatch(Role.BLOCK_CONTEXT, (covered,)),),
        )
    with pytest.raises(UncoveredPage) as exc_info:
        dealt(binder, stage, arrivals=frozenset({arrived}))
    assert (
        str(exc_info.value) == f"block-context: no dispatch covers -- [{uncovered!r}]"
    )


@pytest.mark.parametrize("cap", [0, 2])
def test_arrived_freeform_files_go_to_the_shard_with_fewest_files_unless_capped(cap):
    binder = replace(binder_of(DESK), freeform=("in_scope.js", "arrived.js"))
    names = sorted(page.path for page in binder.pages)
    first, *rest = names
    assert len(rest) >= 2
    stage = Stage(
        "4c",
        Kind.EDITORIAL,
        "revise:4a",
        (
            Dispatch(Role.BLOCK_CONTEXT, (*rest, "in_scope.js")),
            Dispatch(Role.BLOCK_CONTEXT, (first,)),
        ),
        cap=cap,
        series=("b", "c") if cap else (),
    )
    (shard_0, _), (shard_1, _) = dealt(
        binder, stage, arrivals=frozenset({"arrived.js"})
    )
    if cap:
        assert (shard_0.freeform, shard_1.freeform) == ((), ())
    else:
        assert shard_0.freeform == ("in_scope.js",)
        assert shard_1.freeform == ("arrived.js",)


def test_arrival_ties_break_by_total_files_then_dispatch_order():
    binder = replace(binder_of(DESK), freeform=("in_scope.js",))
    by_weight = sorted(
        binder.pages, key=lambda page: (-len(page.paragraphs), page.path)
    )
    assert len(by_weight) >= 3
    first_arrival, second_arrival, *covered = by_weight
    assert len(first_arrival.paragraphs) > 0
    stage = Stage(
        "4c",
        Kind.EDITORIAL,
        "revise:4a",
        (
            Dispatch(Role.BLOCK_CONTEXT, tuple(page.path for page in covered)),
            Dispatch(Role.BLOCK_CONTEXT, ("in_scope.js",)),
            Dispatch(Role.BLOCK_CONTEXT, ("unmatched_0.py",)),
            Dispatch(Role.BLOCK_CONTEXT, ("unmatched_1.py",)),
        ),
    )
    packets = dealt(
        binder,
        stage,
        arrivals=frozenset({first_arrival.path, second_arrival.path}),
    )
    _, shard_1, shard_2, shard_3 = [received for received, _ in packets]
    # Shards 2 and 3 start at 0 paragraphs and 0 files (fewer files than shard 1,
    # which holds `in_scope.js`), so the heavier arrival goes to shard 2 by
    # dispatch order, and the next arrival goes to shard 3 (still at 0 paragraphs).
    assert [p.path for p in shard_1.pages] == []
    assert [p.path for p in shard_2.pages] == [first_arrival.path]
    assert [p.path for p in shard_3.pages] == [second_arrival.path]
