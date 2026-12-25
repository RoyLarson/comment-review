"""The docket: every alteration the write chain is asked to make.

`Docket` is an in-memory container built by `flows.transcribe.transcribe_copy`
(and `flows.transcribe.docket_of_proof`) and consumed by `flows.revise.pull`
and `flows.proof_setter.run`. It is never written to disk.

Its three levels mirror the binder's:

    level       read                    write
    one place   a Paragraph             an alteration -- a cue, its text, its anchor
    one file    a Page / RedactedPage   a schedule: path, sha, alterations
    the whole   a Binder                a docket: its schedules

A docket in print production is the instruction paperwork that travels with a
job, which is what this is: what the desk hands the chain that sets type.

The nesting removes two couplings. A flat docket, one map from address to text,
would have to derive the per-page grouping by splitting every address, and the
path an address carries is flattened (`pkg:a:util.py`), so something else would
have to turn it back.

    flat    address -> text     grouping derived; path flattened; sha from the binder
    nested  pages -> schedule   grouping structural; path real; sha on the page

So the gathered binder does not reach the write chain; `flows.revise` binds the
pages it pulled only for its address gate. The docket carries the sha and the
real path, the two facts of the binder the write chain reads.

The sha is recorded, never recomputed. The file may change between the gather
and the write, so the sha is read from the docket. A sha taken from the file at
write time would ask whether the file equals itself, which cannot fail.
"""

import posixpath
from dataclasses import dataclass, field

from comment_review.reading.context import ReadingContext


def canonical_schedule_path(path: str) -> str:
    """Lexical duplicate-page key for a schedule path, preserving `path` itself.

    `Schedule.path` keeps its original spelling so `flows.proof_setter` still
    sees segments such as `..` through `can_escape`. This key folds separator,
    dot-segment, repeated-slash, and case differences without touching disk.
    """
    return posixpath.normpath(path.replace("\\", "/")).lower()


@dataclass(frozen=True)
class Alteration:
    """One place, and what the chain is to set there.

    Attributes:
        cue: the place on the page -- `b1`, `c0`.
        text: the replacement, or None to delete.
        anchor: the page's anchor at this place, as the docket's writer took
            it -- `flows.transcribe.transcribe_copy` takes a mark's own, and the
            page's at a move's destination -- or None where a docket carries
            none. The write end refuses one that is not the page's anchor
            here, and refuses None.

    `None` is the delete and an empty patch is refused. Were `""` the delete, a
    key whose value failed to convert would arrive looking like a deliberate
    deletion. A replacement is measured with its white space removed, so `"   "`
    is the same empty patch as `""`.
    """

    cue: str
    text: str | None
    anchor: str | None = None


@dataclass(frozen=True)
class Schedule:
    """One page's alterations, and the page they are checked against.

    `role` is optional and, when present, one per page: the role of the
    `edit_copy` this docket was transcribed from. `flows.transcribe.transcribe_copy`
    writes it, and `flows.revise._set_by` reads it back into `address -> role`,
    the provenance a reversal pairs against. A role's own copy names that role
    on every schedule; the copy chief's names `copy-chief`, because the fold set
    those places.

    Attributes:
        path: as the repo sees it -- `pkg/a/util.py`, not flattened. It is
            joined to the checkout and to the draft directory, so it is the one
            field a containment guard has to rule on.
        sha: of the page's text when the agents read it. `proof_setter` compares
            it against the file it is about to set.
        alterations: one `Alteration` per place, in the order the docket lists
            them.
        reading: the original context that assigned the saved cues.
        role: the role whose mark decided every alteration here, or "" when
            the docket carries none. `proof_setter` does not read this --
            `flows.revise._set_by` does.
    """

    path: str
    sha: str
    alterations: tuple[Alteration, ...]
    reading: ReadingContext
    role: str = ""

    @property
    def edits(self) -> dict[str, str | None]:
        """Cue -> the replacement text, or None to delete.

        What `flows.proof_setter._one` consumes. It sets places by cue and never
        asks about order, so the mapping is built once here rather than by every
        caller. `flows.proof_setter.run` refuses a schedule holding a repeated
        cue, through `repeated`, before this is read.
        """
        return {one.cue: one.text for one in self.alterations}

    @property
    def repeated(self) -> dict[str, tuple[Alteration, ...]]:
        """Each cue holding more than one alteration, with the alterations there.

        `flows.transcribe.transcribe_copy` builds its schedules directly, so the
        write end checks this before it sets a page.
        """
        at: dict[str, list[Alteration]] = {}
        for one in self.alterations:
            at.setdefault(one.cue, []).append(one)
        return {cue: tuple(ones) for cue, ones in at.items() if len(ones) > 1}

    @property
    def anchors(self) -> dict[str, str]:
        """Cue -> the anchor the alteration there carries, for each one with one.

        What `flows.proof_setter._one` checks against the page's own anchors.
        """
        return {
            one.cue: one.anchor for one in self.alterations if one.anchor is not None
        }


@dataclass(frozen=True)
class Docket:
    """Every alteration the write chain is asked to make.

    Attributes:
        schedules: one `Schedule` per page, in the order the docket lists them.

    The field is `schedules` rather than `pages` because `Binder.pages` holds
    pages whereas a docket holds schedules: what to do to a page, which is not
    a page.
    """

    schedules: tuple[Schedule, ...] = field(default_factory=tuple)
