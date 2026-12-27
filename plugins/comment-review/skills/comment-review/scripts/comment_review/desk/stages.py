"""The MARK sequence, as data: what each stage hands back, and what follows it.

    Kind            what a stage can be, closed
    Kind.EDITORIAL  hands back marks -- verify -> fold -> revise step ->
                    pull a revise
    Role            the four editorial roles, closed, independent of any
                    run's topology
    ROLES           the companion to `Role` -- membership is asked of THIS
    Dispatch        one role dispatched within a stage, and the pages it sees
    Stage           one row: a name and a kind, plus (once a run's topology
                    names them) what it reads, what it deals and admits, and
                    its dispatches -- each dispatch names the role that runs
    deals           does this stage deal this place to the role it dispatches?

!! NO MODULE-LEVEL ALIAS OF A MEMBER, such as `EDITORIAL = Kind.EDITORIAL`.
Roy: *"aliasing like that is lazy and bad ... It allows for drift without the drift
being apparent because of shadowing. That is a horrible practice."*

! THE DRIFT IS THE ARGUMENT, NOT THE READABILITY. An alias is a SECOND name for
a value, bound once at import; nothing afterwards holds the two together. A
member renamed, a member's value changed, a second binding further down the
module, or an import that shadows the bare name -- each leaves the alias
pointing at what the member USED to be, and every call site reading the alias
goes with it. Nothing announces that: the name still resolves, the module still
imports, and `ty` still passes, because both sides are the same type.

! IT ALSO MAKES A CAPITALISED NAME UNREADABLE AS A MEMBER: a bare name reads
as a module constant, and it is one. That is the symptom; the drift is the
defect.

Every site names `Kind.EDITORIAL` in full.

`decision-log.md Process: #34`, Roy, 2026-08-28: *"it bakes in the idea that
all editorial-role agents see everything at the same time and only rule on it
once."* The skill never worked that way -- `SKILL.md` stage 4 already runs
`ownership-context` alone at 4a, settling WHERE each paragraph belongs, and
the other three at 4c, in one message, measuring a claim against the code at
their own scope.

!! ADDING A STAGE IS A ROW, NOT A BRANCH. Nothing in this module asks a
stage's or a role's NAME.

! `Kind`'s values are DERIVED from the member names via `_generate_next_value_`,
never hand-typed, following `T1.15` of `docs/plans/0.2.4-the-mark-and-the-
collator.md`. No site in this module asks membership of `Kind` itself --
`x in SomeEnum` raises `TypeError` on Python 3.11 -- so there is no companion
frozenset here; nothing in this file needs one.

!! `STAGE`'S DEFAULTED FIELDS are for `desk/topology.py` to build.
`docs/superpowers/specs/2026-08-29-the-master-proof-and-reconciliation-design.md`
section 2 specifies a `Stage` NamedTuple of its own; it EVOLVES this one in
place instead, because a second same-named type in this package is the
collision `Kind` already had to declare once. `topology.py` imports `Stage`
and `Dispatch` from here rather than defining them.

!! `roles` AND THE `STAGES` LITERAL ARE GONE. `STAGES` answered two questions
-- which roles exist, and when they run; `Role` took the first, and a run's
topology file, read by `desk/topology.py`'s `read()`, took the second.
`roles` was a second, unmaintained answer to the second question and is
removed -- `decision-log.md Process: #38`, `TODO/topology-is-a-source-edit.md`
T3. A stage's roles now come from `[d.role for d in stage.dispatches]`.
"""

from enum import StrEnum, auto
from typing import Literal, NamedTuple

from comment_review.reading.addresser import cue_of
from comment_review.reading.paragraph import Paragraph
from comment_review.reading.series import Series


class Kind(StrEnum):
    """What a stage hands back. EDITORIAL -- marks -- is the only one.

    !! DECLARED POLYSEMY, and it went undeclared until 2026-08-28. This is the
    SECOND `Kind` in this package: `reading.series.Kind` has nine members
    (DOCSTRING, INTERVAL, MARGIN, MATTER, LEADING, ...) and answers *what kind
    of PLACE is this*, and it is imported by `binder/page.py`,
    `flows/proof_setter.py`, `results/compositor.py` and each reader's
    `projection`. This one answers *what does a STAGE hand back*. ! A reader
    meeting `stage.kind` after
    `paragraph.kind` has nothing telling them the word changed subject, and a
    module needing both must alias one -- `docs/vocabulary.md` is where this
    repo records a word carrying several meanings, and the undeclared one is
    the defect.
    """

    @staticmethod
    def _generate_next_value_(
        name: str, start: int, count: int, last_values: list[str]
    ) -> str:
        return name.lower()

    EDITORIAL = auto()


class Role(StrEnum):
    """The four editorial roles -- a closed set, independent of any topology.

    !! A RUN'S TOPOLOGY MUST NOT DECIDE WHICH ROLE NAMES ARE VALID --
    `TODO/topology-is-a-source-edit.md`. A run's topology file, read by
    `desk/topology.py`'s `read()`, names which roles run together and in
    what order; `Role` names which roles EXIST at all, and that question
    does not move when the schedule does.

    ! No site in this module asks membership of `Role` itself -- `x in
    SomeEnum` raises `TypeError` on Python 3.11 -- `ROLES = tuple(Role)` below
    is the companion asked instead.
    """

    @staticmethod
    def _generate_next_value_(
        name: str, start: int, count: int, last_values: list[str]
    ) -> str:
        return name.lower().replace("_", "-")

    OWNERSHIP_CONTEXT = auto()
    BLOCK_CONTEXT = auto()
    FUNCTION_CONTEXT = auto()
    MODULE_CONTEXT = auto()


#: The companion to `Role` -- membership is asked of THIS, never of the
#: class. `SKILL.md`'s stage-4 table order: `ownership-context` alone at 4a,
#: then `block-context`, `function-context`, `module-context` at 4c.
ROLES = tuple(Role)

#: The compacting stage actor, outside the four editorial roles.
COMPACT: Literal["compact"] = "compact"
#: Roles and stage actors admitted on topology dispatches and stage openings.
StageActor = Role | Literal["compact"]
STAGE_ACTORS: tuple[StageActor, ...] = (*ROLES, COMPACT)
#: Actors whose role may appear on an `EditCopy` (includes the copy chief).
CopyActor = StageActor | Literal["copy-chief"]
COPY_ACTORS: tuple[CopyActor, ...] = (*STAGE_ACTORS, "copy-chief")


class Dispatch(NamedTuple):
    """One actor dispatched within a stage, and the pages it sees.

    Attributes:
        role: which editorial role or stage actor this dispatch runs.
        paths: the glob patterns selecting this dispatch's pages. Empty
            means every page in the binder -- `desk/topology.py` fills this
            in from a `[[stage.dispatch]]` table with no `paths` key.
    """

    role: StageActor
    paths: tuple[str, ...]


class Stage(NamedTuple):
    """One stage of MARK.

    Attributes:
        name: the stage's own label, drawn from `SKILL.md`'s stage-4 table
            (`4a`, `4c`) or, for a stage a run's topology file names, that
            file's own `name` key.
        kind: a `Kind` -- what the stage hands back. Typed as `Kind` and not
            `str`: annotated `str`, the type gate admitted
            `Stage("x", "banana", ())`, measured 2026-08-28.
        reads: what this stage reads -- `"original"`, or `"revise:<name>"`
            naming an earlier stage's pulled revise. Set by `topology.py`;
            defaults to `"original"`.
        dispatches: the `Dispatch` rows this stage runs, in the run's
            topology file order. Set by `topology.py`; defaults to `()`.
            A stage's roles are `[d.role for d in stage.dispatches]` --
            there is no separate `roles` field.
        cap: the length, in lines, a place's text must run over for this
            stage to deal it. 0 -- the default, and what an absent key reads
            as -- asks nothing about length. `decision-log.md Process: #193`.
        series: the series this stage deals, by letter. Empty deals every
            series a role is handed. A compacting stage names `b` and `c`:
            Roy, 2026-09-19, *"because trailing line comments in other
            languages can become multiline paragraphs I think we have to
            include c as well"*, and a docstring is never dealt, so nothing
            downstream has to refuse one.
        admits: the instructions this stage's roles may file, by name. Empty
            admits every one of them, which is every stage that ran before
            `#193`. `commands/mark.py` and `commands/check.py` read it off
            the copy the seed stamped it onto, and `flows.bus._on_copies`
            holds the returned marks to this row.

    The three narrow any stage, and none of them asks what it reads. `#193`
    is the use they were built for -- a compacting stage over a revise,
    dealt the `b` and `c` places over a cap -- but a stage reading the
    original may carry them too, and a stage reading a revise may carry
    none. Which tree a stage is seeded from is `reads`; which of that tree's
    places it is dealt is these.
    """

    name: str
    kind: Kind
    reads: str = "original"
    dispatches: tuple[Dispatch, ...] = ()
    # Appended rather than slotted in beside `reads`, though that is where
    # they belong by subject: a `Stage` is a NamedTuple and several callers
    # build one positionally, so an earlier field would silently become
    # their `dispatches`.
    cap: int = 0
    series: tuple[str, ...] = ()
    admits: tuple[str, ...] = ()


def deals(stage: Stage, paragraph: Paragraph) -> bool:
    """Does this stage deal this place to the role it dispatches?

    `decision-log.md Process: #193`. Two questions, each asked only where the
    row states it: is this place's series one the stage names, and does its
    text run over the stage's cap. A stage naming neither deals every place a
    role is handed, which is every stage that ran before that ruling.

    Args:
        stage: the row, as a run's topology states it.
        paragraph: one place a role would be handed -- a binder's row, or a
            page's own paragraph. Both carry the address the series is read
            off and the raw lines `Paragraph.lines` counts.

    Returns:
        Whether the seed gives this place a slot. A place holding no prose
        counts 0 lines, so it is never over a cap.
    """
    if stage.series and cue_of(paragraph.address).series not in stage.series:
        return False
    return not stage.cap or paragraph.lines > stage.cap


def not_admitted(stage: str, admits: tuple[str, ...], instruction: str) -> str:
    """Why this stage's roles may not file this instruction, or "".

    `decision-log.md Process: #193`, Roy on the compacting role: *"Then they
    only get to patch, drop, add, the edits"*. A stage that admits nothing in
    particular admits every instruction, which is every stage the topology
    says nothing more about.

    Args:
        stage: the stage the copy was dealt in, for the reason. "" where the
            copy names none.
        admits: the instruction names the stage's row carries. Empty admits
            all of them.
        instruction: the name the role filed.

    Returns:
        The one reason, naming the stage and what it admits, or "".

    It compares values and names no row. Which instructions exist is
    `desk.marks.table`'s, and a stage's row carries their names as data --
    `desk.topology` is what refuses a name that is not one of them.
    """
    if not admits or instruction in admits:
        return ""
    whose = f"stage {stage}" if stage else "this copy's stage"
    return f"{whose} admits {', '.join(admits)}, and not {instruction}"


def not_dealt(
    stage: str, series: tuple[str, ...], cap: int, address: str, lines: int
) -> str:
    """Why this stage does not deal `address` with `lines`, or "".

    A non-empty `series` restricts places to those series letters. When
    `cap > 0`, a place must run strictly over `cap` lines (`lines > cap`),
    so 0-line empty intervals are refused; `cap == 0` imposes no line floor.
    """
    got = Series.of(cue_of(address).cue)
    letter = got.value.letter if got is not None else ""
    whose = f"stage {stage}" if stage else "this copy's stage"
    if series and letter not in series:
        return (
            f"{whose} deals series {', '.join(series)}, and not"
            f" {letter or address!r} ({address})"
        )
    if cap > 0 and lines <= cap:
        return f"{whose} deals places over {cap} lines, and {address} has {lines}"
    return ""
