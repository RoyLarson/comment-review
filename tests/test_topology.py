"""The topology file: a run's schedule of stages, as data.

! EXPECTATIONS HERE COME FROM `docs/superpowers/specs/2026-08-29-the-master-
proof-and-reconciliation-design.md` section 2, transcribed by hand -- never
from `topology.py` itself. The three fixtures under
`tests/fixtures/topologies/` are that section's own three topologies,
written out; `test_paths_fan_one_role_and_leave_the_others_whole` checks the
fan-out claim that section makes about `4a-then-4c`: block-context split two
ways, the others left whole.
"""

from pathlib import Path

import pytest
from helpers import a_binder_over

from comment_review.desk.stages import Role, Stage
from comment_review.desk.topology import read
from comment_review.flows.topology import compose

TOPOLOGIES = Path(__file__).parent / "fixtures" / "topologies"


def test_each_topology_in_the_spec_parses():
    for name in ("all-at-once", "sequential", "4a-then-4c"):
        stages, why = read((TOPOLOGIES / f"{name}.toml").read_text(encoding="utf-8"))
        assert why == "", f"{name}: {why}"
        assert stages


def test_paths_fan_one_role_and_leave_the_others_whole():
    # EXPECTATION FROM THE SPEC: block-context split two ways, the others not.
    stages, why = read((TOPOLOGIES / "4a-then-4c.toml").read_text(encoding="utf-8"))
    assert why == ""
    later = [s for s in stages if s.name == "4c"][0]
    fanned = [d for d in later.dispatches if d.role == Role.BLOCK_CONTEXT]
    assert len(fanned) == 2 and all(d.paths for d in fanned)
    others = [d for d in later.dispatches if d.role != Role.BLOCK_CONTEXT]
    assert others and all(d.paths == () for d in others)


def test_a_role_outside_the_closed_set_is_refused():
    stages, why = read(
        '[[stage]]\nname="x"\nkind="editorial"\nreads="original"\n'
        '[[stage.dispatch]]\nrole="not-a-role"\n'
    )
    assert stages == [] and "not-a-role" in why


def test_all_at_once_holds_one_stage_with_four_dispatches():
    # EXPECTATION FROM THE SPEC's table: "all four at once" -- 1 stage, 4
    # edit_copies (one dispatch per role, none fanned).
    stages, why = read((TOPOLOGIES / "all-at-once.toml").read_text(encoding="utf-8"))
    assert why == ""
    assert len(stages) == 1
    assert len(stages[0].dispatches) == 4
    assert {d.role for d in stages[0].dispatches} == set(Role)
    assert stages[0].reads == "original"


def test_sequential_holds_four_stages_each_reading_the_one_before():
    # EXPECTATION FROM THE SPEC's table: "pure sequential" -- 4 stages, 1
    # edit_copy each, each reading the revise the one before it pulled.
    stages, why = read((TOPOLOGIES / "sequential.toml").read_text(encoding="utf-8"))
    assert why == ""
    assert len(stages) == 4
    assert all(len(s.dispatches) == 1 for s in stages)
    assert [s.reads for s in stages] == ["original", "revise:1", "revise:2", "revise:3"]


def test_a_dispatch_with_no_paths_means_every_page():
    stages, why = read(
        '[[stage]]\nname="1"\nkind="editorial"\nreads="original"\n'
        '[[stage.dispatch]]\nrole="ownership-context"\n'
    )
    assert why == ""
    assert stages[0].dispatches[0].paths == ()


def test_reading_a_later_stage_is_refused():
    stages, why = read(
        '[[stage]]\nname="1"\nkind="editorial"\nreads="revise:2"\n'
        '[[stage.dispatch]]\nrole="block-context"\n'
        '[[stage]]\nname="2"\nkind="editorial"\nreads="original"\n'
        '[[stage.dispatch]]\nrole="module-context"\n'
    )
    assert stages == [] and "revise:2" in why


def test_a_stage_key_nothing_reads_is_refused_naming_the_key_and_the_stage():
    stages, why = read(
        '[[stage]]\nname="4c"\nkind="editorial"\nreads="original"\ncarries=["4a"]\n'
        '[[stage.dispatch]]\nrole="block-context"\n'
    )
    assert stages == [] and "'carries'" in why and "'4c'" in why


def test_a_top_level_key_nothing_reads_is_refused():
    stages, why = read(
        'version=1\n[[stage]]\nname="1"\nkind="editorial"\n'
        '[[stage.dispatch]]\nrole="block-context"\n'
    )
    assert stages == [] and "'version'" in why


def test_a_dispatch_key_nothing_reads_is_refused():
    stages, why = read(
        '[[stage]]\nname="1"\nkind="editorial"\n'
        '[[stage.dispatch]]\nrole="block-context"\nways=2\n'
    )
    assert stages == [] and "'ways'" in why and "'1'" in why


def test_a_kind_other_than_editorial_is_refused():
    stages, why = read(
        '[[stage]]\nname="a"\nkind="enriching"\nreads="original"\n'
        '[[stage.dispatch]]\nrole="block-context"\n'
    )
    assert stages == [] and "enriching" in why


def test_a_kind_that_is_not_a_string_is_refused():
    stages, why = read(
        '[[stage]]\nname="a"\nkind=["editorial"]\nreads="original"\n'
        '[[stage.dispatch]]\nrole="block-context"\n'
    )
    assert stages == []
    assert why == "stage 'a': key 'kind' is ['editorial'], not 'editorial'"


#: An editorial stage, and after it a stage row carrying the three keys a
#: compacting stage needs, as a run's author writes them -- `decision-log.md
#: Process: #193`. The expectation is that ruling's own words: the stage
#: reads the revise the stage before it pulled, is dealt the `b` and `c`
#: places whose text runs over the cap, and its role files the edit
#: instructions.
COMPACTING = (
    '[[stage]]\nname="4"\nkind="editorial"\nreads="original"\n'
    '[[stage.dispatch]]\nrole="ownership-context"\n'
    '[[stage]]\nname="6"\nkind="editorial"\nreads="revise:4"\n'
    "cap=2\nseries=['b','c']\nadmits=['patch','drop','clean','query']\n"
    '[[stage.dispatch]]\nrole="compact"\n'
)


def _last(text: str) -> Stage:
    stages, why = read(text)
    assert why == "", why
    return stages[-1]


def test_the_three_keys_are_read_onto_the_stage():
    stage = _last(COMPACTING)
    assert stage.reads == "revise:4"
    assert stage.cap == 2
    assert stage.series == ("b", "c")
    assert stage.admits == ("patch", "drop", "clean", "query")


def test_an_ordinary_stage_carries_none_of_them():
    """An ordinary stage deals every place a role is handed and admits every
    instruction, which is what an absent key means."""
    stage = _last(
        '[[stage]]\nname="4"\nkind="editorial"\nreads="original"\n'
        '[[stage.dispatch]]\nrole="block-context"\n'
    )
    assert (stage.cap, stage.series, stage.admits) == (0, (), ())


def test_the_three_keys_do_not_depend_on_what_the_stage_reads():
    """They narrow what a stage is dealt of the tree it was seeded from, and
    which tree that is is `reads`. A compacting stage over a revise is the
    use `#193` ruled, not the only row they fit."""
    stage = _last(
        '[[stage]]\nname="4"\nkind="editorial"\nreads="original"\n'
        "cap=2\nseries=['b']\nadmits=['patch']\n"
        '[[stage.dispatch]]\nrole="block-context"\n'
    )
    assert (stage.reads, stage.cap, stage.series, stage.admits) == (
        "original",
        2,
        ("b",),
        ("patch",),
    )


def test_a_cap_that_is_not_a_positive_whole_number_is_refused():
    for value in ('"2"', "true", "-1", "2.5"):
        stages, why = read(COMPACTING.replace("cap=2", f"cap={value}"))
        assert stages == [] and "cap" in why, value


def test_a_series_that_names_no_series_is_refused():
    stages, why = read(COMPACTING.replace("series=['b','c']", "series=['z']"))
    assert stages == [] and "'z'" in why


def test_a_series_that_is_not_a_list_of_strings_is_refused():
    stages, why = read(COMPACTING.replace("series=['b','c']", "series='b'"))
    assert stages == [] and "series" in why


def test_an_admits_naming_no_instruction_is_refused():
    stages, why = read(COMPACTING.replace("'patch'", "'condense'"))
    assert stages == [] and "condense" in why


def test_an_admits_that_is_not_a_list_of_strings_is_refused():
    stages, why = read(COMPACTING.replace("admits=['patch',", "admits=[2,"))
    assert stages == [] and "admits" in why


def test_compact_actor_is_admitted_in_topology_dispatch():
    stages, why = read(
        '[[stage]]\nname="6"\nkind="editorial"\nreads="original"\n'
        "cap=2\nseries=['b','c']\nadmits=['patch','drop','clean','query']\n"
        '[[stage.dispatch]]\nrole="compact"\n'
    )
    assert why == "" and stages[0].dispatches[0].role == "compact"


def test_compose_rejects_bool_key_value():
    binder = a_binder_over({"m.py@b1": "# note\n"})
    with pytest.raises(ValueError, match="cap"):
        compose([("6", [("compact", 1)])], binder, keys={"6": {"cap": True}})
