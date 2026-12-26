"""DISTRIBUTE -- hand each role an edit_copy to fill.

    seed(binder, role)            one entry per row, ADDRESS ALREADY WRITTEN
    seed(binder, role, stage)     one entry per row that stage DEALS

!! NAMED FOR THE ACT, NOT THE ARTIFACT, since 2026-08-30. Roy: *"a flow named
mark reads like it is doing something that it is probably not doing"* -- and
*"the broadcasting part seems like distribute, the bringin back together seems
like collate."* `flows/bus.py` is the other half of the round.

!! AND THE CHECK IS NO LONGER HERE. The set-level checks moved
to `desk/collator.py` -- `decision-log.md Process: #54`: a mark answers for
itself, and everything about the SET is the collator's.

!! THE EDIT_COPY IS SEEDED BECAUSE THE ADDRESS IS THE PART ROLES GET WRONG.
MEASURED 2026-08-27: with a one-file binder every fanned-out agent wrote a bare
cue -- 62 of 78 marks -- despite the row carrying the full address and the packet
saying to copy it. With one file in play the path READS as redundant. **A bare
cue collides on merge: `a0` then means four different places**, and the fan-out
results showed zero overlap with the full rounds until the differing form was
noticed. ! Seeding removes the transcription rather than instructing against it.

! A seeded entry's `instruction` is `None` -- not ruled yet. A place left `None`
when the edit_copy comes back is a COVERAGE GAP, which is a different thing from
`clean`: `clean` says a role read this and had nothing to report.

!! AND A COVERAGE GAP IS NOT THE SAME AS A MARK THAT NAMES NO INSTRUCTION.
`desk.proof.mark.untouched` is what tells them apart, and this flow read
`mark.get("mark") is None` until 2026-08-29 -- which said YES to both, so a
filled-in mark whose ruling key the code did not recognise was dropped before
`parse` saw it and recounted as a place nobody looked at.

!! WHAT THIS FLOW DOES NOT DO IS CHECK A CLAIM AGAINST THE PAGE. Whether
`claim.false` appears VERBATIM in the paragraph, whether a `move`'s destination
is addressable -- both need the page the role read, and both belong to
SOURCE-VERIFICATION in `collator`. A mark's own read, `desk.proof.mark.read_mark`,
checks the half that needs no page.
"""

from dataclasses import replace
from pathlib import Path

from comment_review.binder.addresses import handed
from comment_review.binder.binder import Binder
from comment_review.binder.page import RedactedPage
from comment_review.desk.marks.table import EMPTY_DROP_INSTRUCTION, make_empty_drop
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.desk.proof.mark import BlankMark
from comment_review.desk.proof.sheet import Sheet
from comment_review.desk.stages import ROLES as ROLES
from comment_review.desk.stages import Stage, deals
from comment_review.differences import DEFAULT_WRAP_WIDTH
from comment_review.exceptions import Refused
from comment_review.flows.reading_context import admit_pages
from comment_review.reading.paragraph import Paragraph
from comment_review.reading.series import Kind


class IncompatibleBinder(Refused):
    """Saved binder metadata cannot be used to distribute addresses."""


def admit_binder(binder: Binder) -> None:
    """Refuse incompatible saved metadata before distribution uses addresses.

    It runs once per binder loaded: `commands/distribute.py` runs it before
    `seed`, and `flows.fan_out.dealt` before it shards. `seed` and
    `assigned_binder` admit nothing.
    """
    _, problems = admit_pages(("binder", binder.pages))
    if problems:
        raise IncompatibleBinder("\n".join(one.text for one in problems))


def assigned_binder(binder: Binder, stage: Stage | None = None) -> Binder:
    """The binder containing the review places assigned by this stage."""
    return replace(
        binder,
        pages=tuple(
            RedactedPage(
                path=page.path,
                sha=page.sha,
                reading=page.reading,
                paragraphs=[
                    b
                    for b in handed(page.paragraphs)
                    if stage is None or deals(stage, b)
                ],
            )
            for page in binder.pages
        ),
    )


def seed(
    binder: Binder,
    role: str,
    stage: Stage | None = None,
    *,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
) -> dict:
    """A fillable edit_copy for one role, one sheet per page in the binder.

    Args:
        binder: the deserialized binder, as the command's load produced it.
        role: the editorial role this edit_copy is for.
        stage: the stage being seeded, where the caller has the row. A stage
            that names a cap or a series is dealt those places alone --
            `desk.stages.deals` is that rule, and `decision-log.md Process:
            #193` is why a compacting stage sees nothing else. None deals
            every place the role is handed, which is every stage the topology
            states nothing more about.
        wrap_width: column wrap width stamped onto the seeded edit copy.

    Returns:
        `{"role": ..., "read_from": ..., "sheets": [...]}` -- `read_from` is
        copied from the binder as-is, naming the root and the stage this
        edit_copy was gathered from. Each entry in `sheets` carries one page's `path`
        and `sha`, plus its `marks` -- one per row on that page, holding the
        `address`, `anchor` and `raw_text` copied from the row, and
        `instruction: None` for the role to fill -- except a comment or
        docstring whose prose is empty, which receives a seeded `drop` mark
        when the stage admits `drop` (or names no `admits`). ! THE SLOT IS
        BUILT BY `desk.proof.mark.BlankMark` or `desk.marks.table.make_empty_drop`,
        from their own field names, so a renamed field breaks there rather
        than leaving this module writing the old key.

    !! ABSENT IS REFUSED AT THE BOUNDARY, AND WAS DEFAULTED TO `{}` UNTIL
    2026-08-28. `bind` refuses a binder that cannot say which root it read; this
    function read the same key with a `{}` fallback, so a binder that reached it
    by any other path -- an artifact read from disk, a hand-built dict --
    produced an edit_copy whose `read_from` was empty. ! THAT IS THE AMBIGUITY
    THE FIELD WAS ADDED TO REMOVE: a role holding an empty `read_from` cannot
    tell a stage's tree from the checkout, which is the whole question
    `decision-log.md Process: #34` turns on.

    ! IT RAISED `KeyError` UNTIL 2026-08-31 AND NOW CANNOT. `Binder.deserialize`
    will not build a binder whose `read_from` is absent or misshapen, so by the
    time one is in hand the field is there -- which is what a container is FOR.
    The refusal did not weaken; it moved to the boundary and gained a name.

    !! NESTED BY PAGE SINCE 2026-08-29. A flat row list is what let a fanned-out
    edit_copy lose which page a mark belonged to; this walks the binder's own
    pages so each mark rides inside its own page's sheet, carrying that page's
    `sha`.
    """
    # ! WRITTEN THROUGH THE TYPES, NOT AS LITERALS, since 2026-08-31 --
    # `decision-log.md Process: #64`. `EditCopy.seed` copies `read_from` rather
    # than aliasing it, and `Sheet.seed` normalizes a null `sha`; both rules
    # used to be stated here as well as at the parse, and a rule in two places
    # is a rule that will disagree with itself.
    #
    # !! THE ADDRESS IS THE ROW'S OWN, AND WAS RECOMPOSED HERE UNTIL 2026-08-31.
    # This read `address_for(page["path"], row["cue"])` -- the identical
    # composition a `Paragraph` already carries. A second site computing an
    # address is the defect the binder's own prose records the compositor being
    # MEASURED on for 2026-08-22, and the container is what leaves only one.
    #
    # !! ONE SLOT PER PLACE A ROLE IS HANDED, and `handed` is the one definition
    # of that -- the coverage count in `flows.verify` reads the same one, so
    # the two cannot disagree about the `f` series.
    #
    # And the stage narrows that set, never widens it: `deals` is asked of
    # the places `handed` already allows, so a stage cannot deal the file's
    # own matter by naming its series.
    #
    # A page the stage deals nothing on keeps its sheet, holding no slot.
    # The sheet records the page and the sha it was read at, which the proof
    # reads back; dropping the page here would leave the run unable to say
    # what it was cut from.
    return EditCopy.seed(
        role=role,
        read_from=binder.read_from,
        stage=stage.name if stage else "",
        admits=list(stage.admits) if stage else [],
        cap=stage.cap if stage else 0,
        series=list(stage.series) if stage else [],
        wrap_width=wrap_width,
        sheets=[
            Sheet.seed(
                path=page.path,
                sha=page.sha,
                reading=page.reading,
                marks=[
                    _seeded_slot(b, stage)
                    for b in handed(page.paragraphs)
                    if stage is None or deals(stage, b)
                ],
            )
            for page in binder.pages
        ],
    )


def _seeded_slot(paragraph: Paragraph, stage: Stage | None) -> dict:
    """A blank slot, or a seeded `drop` for an empty comment or docstring."""
    admits_drop = (
        stage is None or not stage.admits or EMPTY_DROP_INSTRUCTION in stage.admits
    )
    if (
        admits_drop
        and not Kind.holds_no_prose(paragraph.kind)
        and paragraph.raw_text.strip()
        and not paragraph.text
        and paragraph.original_start is not None
    ):
        line_offset, verbatim = next(
            (i, line.strip())
            for i, line in enumerate(paragraph.raw_lines)
            if line.strip()
        )
        cite_path = Path(paragraph.path).as_posix()
        return make_empty_drop(
            address=paragraph.address,
            anchor=paragraph.anchor,
            raw_text=paragraph.raw_text,
            reason=f"empty {paragraph.kind} holds no prose",
            sources=(
                {
                    "cite": f"{cite_path}:{paragraph.original_start + line_offset}",
                    "verbatim": verbatim,
                },
            ),
            drop=paragraph.raw_text.strip(),
        )
    return BlankMark(
        paragraph.address, paragraph.anchor, paragraph.raw_text
    ).serialize()
