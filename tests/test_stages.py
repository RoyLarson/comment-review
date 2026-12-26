"""The MARK sequence, checked against SKILL.md's own stage table.

! EXPECTATIONS HERE COME FROM `SKILL.md:544-583`, THE SHIPPED PROSE -- NEVER
FROM THE MODULE UNDER TEST. `decision-log.md Vocabulary: #23` forbids a test
whose expectation is derived from `stages.py` itself; the table below is the
same one two agent files (`SKILL.md`'s stage-4 table, `reviewer-brief.md`)
already state, transcribed by hand.

    4a   ownership-context, ALONE                    settles WHERE a
                                                       paragraph belongs
    4c   block-context, function-context,             measure a claim
         module-context, in ONE message               against the code

! THE SCHEDULE ITSELF IS READ FROM `tests/fixtures/topologies/4a-then-4c.toml`
through `desk/topology.py`'s `read()` -- `desk/stages.py` holds no `STAGES`
literal to read it from (`TODO/topology-is-a-source-edit.md` T3).
"""

from dataclasses import replace
from pathlib import Path

from conftest import build

from comment_review.desk.stages import ROLES, Kind, Stage, deals
from comment_review.desk.topology import read as read_topology
from comment_review.reading.addresser import cue_of
from comment_review.reading.paragraph import Paragraph

FIXTURE = Path(__file__).parent / "fixtures" / "topologies" / "4a-then-4c.toml"


def _stages() -> list[Stage]:
    stages, why = read_topology(FIXTURE.read_text(encoding="utf-8"))
    assert why == "", why
    return stages


def test_the_four_roles_are_a_closed_set_independent_of_any_topology():
    # EXPECTATION FROM `SKILL.md`'s stage-4 table, transcribed by hand.
    assert [str(r) for r in ROLES] == [
        "ownership-context",
        "block-context",
        "function-context",
        "module-context",
    ]


def test_ownership_context_runs_alone_and_first():
    stages = _stages()
    assert tuple(d.role for d in stages[0].dispatches) == ("ownership-context",)
    assert stages[0].kind == Kind.EDITORIAL


def test_the_other_three_share_one_stage():
    # ! THE ORDER AND THE NAME ARE ASSERTED, and only the SET was until
    # 2026-08-28. `Stage.roles` used to be documented as the roles "in
    # `SKILL.md`'s order" and `Stage.name` as drawn from that file's stage-4
    # table, so a set comparison passed under any permutation and under any
    # name at all, leaving the table transcribed in this file's own
    # docstring free to go stale with the suite green.
    stages = _stages()
    later = [s for s in stages if "block-context" in {d.role for d in s.dispatches}][0]
    assert later.name == "4c"
    # A role's dispatches fan out (block-context is split across two path
    # globs, per `docs/superpowers/specs/2026-08-29-the-master-proof-and-
    # reconciliation-design.md` section 2), so the roles a stage runs are
    # the DISTINCT roles across its dispatches, in first-seen order.
    assert tuple(dict.fromkeys(d.role for d in later.dispatches)) == (
        "block-context",
        "function-context",
        "module-context",
    )


#: A page holding one place of each series the deal asks about: a module
#: docstring of three lines, a comment run of three, a comment run of one, and
#: a trailing comment. The input is the real page builder's, so what a
#: paragraph says about its own lines is what the page says.
SOURCE = (
    '"""One subject.\n\nStated over three lines.\n"""\n'
    "x = 1\n"
    "# one\n"
    "# two\n"
    "# three\n"
    "y = 2\n"
    "# short\n"
    "z = 3  # beside\n"
)

#: The stage a compacting run declares -- `decision-log.md Process: #193`: the
#: `b` and `c` places whose text runs over a cap of two lines.
COMPACTING = Stage(
    name="6",
    kind=Kind.EDITORIAL,
    reads="revise:4",
    cap=2,
    series=("b", "c"),
    admits=("patch", "drop", "clean", "query"),
)


def _places() -> dict[str, Paragraph]:
    """The page's prose paragraphs, by the cue each sits at."""
    page = build(SOURCE)
    return {
        cue_of(p.address).cue: p for p in page.paragraphs if p.address and p.raw_text
    }


def test_an_ordinary_stage_deals_every_place():
    """A stage naming no cap and no series is every stage that ran before
    #193, and it deals what a role is handed."""
    ordinary = Stage(name="4", kind=Kind.EDITORIAL)
    assert all(deals(ordinary, place) for place in _places().values())


def test_a_place_over_the_cap_in_a_named_series_is_dealt():
    places = _places()
    over = places["b1"]
    assert deals(COMPACTING, over)


def test_a_place_at_or_under_the_cap_is_not_dealt():
    """Roy, 2026-09-19: only the places over the length limit are touched,
    and all the others are automatically clean for this role."""
    under = _places()["b2"]
    assert not deals(COMPACTING, under)


def test_a_docstring_is_never_dealt_however_long_it_runs():
    """`a` is not in the stage's series, so no docstring is dealt and nothing
    downstream has to refuse one."""
    doc = _places()["a0"]
    assert not deals(COMPACTING, doc)


def test_a_trailing_comment_over_the_cap_is_dealt():
    """Roy, the same day: a trailing line comment in another language can
    become a multiline paragraph, so `c` is dealt by the same rule. Python
    writes one on a single line, so the three-line case is that paragraph
    with the lines another language's would hold."""
    beside = _places()["c2"]
    assert not deals(COMPACTING, beside)
    spanning = replace(beside, raw_lines=["# one", "# two", "# three"])
    assert deals(COMPACTING, spanning)


def test_a_cap_with_no_series_asks_only_the_length():
    capped = Stage(name="6", kind=Kind.EDITORIAL, cap=2)
    dealt = {cue for cue, place in _places().items() if deals(capped, place)}
    assert dealt == {"a0", "b1"}


def test_a_series_with_no_cap_asks_only_the_series():
    listed = Stage(name="6", kind=Kind.EDITORIAL, series=("c",))
    dealt = {cue for cue, place in _places().items() if deals(listed, place)}
    assert dealt == {"c2"}


def test_stage_actors_include_compact_and_not_dealt_checks_series_and_cap():
    from comment_review.desk.stages import (
        COMPACT,
        COPY_ACTORS,
        STAGE_ACTORS,
        not_dealt,
    )

    assert COMPACT == "compact"
    assert len(ROLES) == 4
    assert COMPACT not in ROLES
    assert COMPACT in STAGE_ACTORS
    assert "copy-chief" in COPY_ACTORS
    assert not_dealt("6", ("b", "c"), 2, "m.py@a0", 5) != ""
    assert not_dealt("6", ("b", "c"), 2, "m.py@b1", 2) != ""
    assert not_dealt("6", ("b", "c"), 2, "m.py@b1", 3) == ""
    assert not_dealt("4a", ("b", "c"), 0, "m.py@b2", 0) == ""
    assert not_dealt("6", ("b", "c"), 2, "m.py@b2", 0) != ""
