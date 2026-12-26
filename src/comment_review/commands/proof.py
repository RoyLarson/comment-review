"""The `proof` command: its argument parsing and its exit code.

    comment_review proof --jacket J.json [--only STAGE:ADDRESS] --repo . --out DIR
    comment_review proof --copy C.json --repo . --out DIR

The work is `flows.stage.replay` and `flows.revise.pull`; this is only the
console face of them.

`--jacket` sets the whole run: `flows.stage.replay` builds the manuscript's
tree and sets every stage's closed post-fold `ChiefCopy` over it in topology
order. `--only` is the author's partial approval, each accepted place named as
`<stage>:<address>`, and nothing set anywhere else. `--out` then holds one
draft per page a proof set, and `imprimatur.json`, the `a` places (docstrings)
and `f0` (approved interpreter-line changes) each page's proof admitted, which
`prove_unchanged --imprimatur` reads.

`--copy` takes a role's own edit_copy, for that role's own draft.

This file parses arguments, loads its input through `flows.proof_io`, and
prints; the order of the chain this command exposes lives in `flows/revise.py`,
and `flows/proof_setter.py` orders the per-page draft steps `revise.pull` calls
into.

`--out` is the revise root: it holds only the pages the docket schedules, as
drafted, and no other file -- the write phase copies only the files it
modifies. `pull` is what stage 7a reads, and its own `into.mkdir` requires
`--out` not to exist yet.
"""

import argparse
from pathlib import Path

from comment_review.commands import report
from comment_review.flows import proof_views, revise, transcribe
from comment_review.flows.proof_io import load_copy
from comment_review.flows.stage import UnreadableInput, replay
from comment_review.flows.verify import parse_copy


def main() -> int:
    """Read a jacket or a copy, run the chain, report what refused.

    Returns:
        0 when the drafts were written; 1 when the transcribe or the pull
        refused, or a jacket's run is not closed; 2 when an argument or an
        input file is wrong.
    """
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--repo", default=".", help="repo root the addresses resolve against"
    )
    # The two inputs are exclusive and one is required: `--jacket` sets every
    # stage's closed post-fold `ChiefCopy`, and `--copy` enters at the top of
    # the flow and transcribes one role's edit_copy.
    source = ap.add_mutually_exclusive_group(required=True)

    # The flow's first step transcribes an `edit_copy` into a docket --
    # `flows.transcribe.transcribe_copy` -- so the input is the artifact the
    # middle actually produces, and the docket is an internal value.
    source.add_argument(
        "--copy",
        help='JSON: an edit_copy -- {"role", "read_from", "sheets"} -- for a'
        " role's own draft",
    )
    source.add_argument(
        "--jacket",
        help="the run's jacket.json -- every stage's closed post-fold ChiefCopy,"
        " set in order",
    )
    # `--only` is the partial approval. The author approves some decided places
    # and not others, and what they ruled is a set of addresses over the closed
    # proofs rather than a second artifact. Repeatable, and a place it does not
    # name is left as the page has it.
    ap.add_argument(
        "--only",
        action="append",
        default=[],
        metavar="STAGE:ADDRESS",
        help="set this decided place alone; repeat for each place the author"
        " approved (requires --jacket)",
    )
    ap.add_argument(
        "--out",
        required=True,
        help="the revise root the pulled drafts are written to (must not exist yet)",
    )
    args = ap.parse_args()

    repo = Path(args.repo).resolve()
    # `--only` filters places, and only a closed post-fold `ChiefCopy` has any.
    # A copy holds marks, so the flag has nothing to filter there -- an input
    # error rather than a refusal further down, where it would read as a fact
    # about the file.
    if args.only and not args.jacket:
        print(
            "REFUSED: --only names places of the closed copy-chief edit copies,"
            " so it needs --jacket"
        )
        return 2
    out, why = revise.validate_revise_out(Path(args.out), repo)
    if out is None:
        print(f"REFUSED: --out {why}")
        return 2
    if args.jacket:
        try:
            lines, problems = replay(
                Path(args.jacket), repo, out, only=tuple(args.only) or None
            )
        except UnreadableInput as unread:
            return report.refused(unread.reasons)
        for line in problems:
            print(line)
        if problems:
            print(f"{len(problems)} refusal(s) -- nothing drafted")
            return 1
        for line in lines:
            print(line)
        return 0
    # Load through `flows.proof_io`, which reads strict UTF-8 and decodes the
    # JSON object.
    loaded, problems = load_copy(Path(args.copy))
    if problems:
        for line in problems:
            print(f"CANNOT READ THE COPY: {line} -- nothing written")
        return 2
    copy, problems = parse_copy(args.copy, loaded)
    # The transcribe folds, so it can refuse. `transcribe_copy` runs the
    # Unit of Work over the copy's own places, so a mark whose row cannot
    # read it against the page rolls the fold back and nothing is drafted.
    # A console face prints the reasons rather than handing over a
    # traceback, the same way `AddressesMoved` is reported below.
    try:
        transcription = (
            transcribe.transcribe_copy(copy, repo) if copy is not None else None
        )
        held = transcription.docket if transcription is not None else None
    # A page identity that will not admit is an input that cannot be read,
    # on stderr at 2 as every command reports one.
    except transcribe.CannotAdmit as unread:
        return report.refused(list(unread.reasons))
    except transcribe.CannotTranscribe as refused:
        print("REFUSED: the copy's own marks were sent back -- nothing written")
        for line in refused.reasons:
            print(line)
        return 1
    if held is None:
        for line in problems:
            print(f"CANNOT READ THE COPY: {line} -- nothing written")
        return 2

    # !! Routed through `revise.pull`, not `proof_setter.run` directly. `pull`
    # writes each draft into the revise root at its page's repo path and runs
    # the address gate over those pages; `proof_setter.run` alone does neither.
    # !! `AddressesMoved` is caught and reported. Letting it escape would end
    # this command on a traceback, while every other failure in this file prints
    # a reason and returns 1 or 2.
    #
    # ! The raise itself stays right, and `flows/revise.py` keeps it: a moved
    # address space is a defect to surface loudly, not a state to paper over.
    # What changes is that the console face of a flow does not hand a user a
    # stack trace -- and this is the rarest input path, which is where a
    # traceback is least actionable. `pull` has already removed the revise
    # root by the time this runs, so there is nothing to clean up here.
    try:
        pulled = revise.pull(held, repo, out)
    except revise.AddressesMoved as moved:
        print(f"REFUSED: the address space moved -- {moved}")
        print("nothing drafted -- the revise could not be trusted")
        return 1
    for stopped in pulled.refusals:
        where = stopped.path or "<the set>"
        print(f"REFUSED at {stopped.step}: {where} -- {stopped.why}")
    if pulled.refusals:
        print(f"{len(pulled.refusals)} refusal(s) -- nothing drafted")
        return 1
    try:
        proof_views.save_views(pulled.root, repo, held, transcription)
    except OSError as err:
        print(f"REFUSED: cannot write comparison views into {pulled.root}: {err}")
        return 1
    # !! LISTED FROM THE DOCKET'S OWN SCHEDULES, NOT FROM A `Drafted` LIST --
    # `pull` returns the assembled revise, not a per-page record of what it
    # drafted. `sorted` matches the order `proof_setter.run` itself drafts in.
    schedules = sorted(held.schedules, key=lambda s: s.path)
    for schedule in schedules:
        print(f"{schedule.path} -> {pulled.root / schedule.path}")
    print(f"{len(schedules)} page(s) drafted for review")
    return 0
