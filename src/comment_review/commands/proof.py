"""The `proof` command: its argument parsing and its exit code.

    comment_review proof --jacket J.json [--only STAGE:ADDRESS] --repo . --out DIR
    comment_review proof --copy C.json --repo . --out DIR
    comment_review proof --copy C.json --repo . --to-docket D.json
    comment_review proof --from-docket D.json --repo . --out DIR

The work is `flows.stage.replay` and `flows.revise.pull`; this is only the
console face of them.

`--jacket` sets the whole run: `flows.stage.replay` builds the manuscript's
tree and sets every stage's closed proof over it in topology order. `--only`
is the author's partial approval, each accepted place named as
`<stage>:<address>`, and nothing set anywhere else. `--out` then holds one
draft per page a proof set, and `imprimatur.json`, the `a` places (docstrings)
and `f0` (approved interpreter-line changes) each page's proof admitted, which
`prove_unchanged --imprimatur` reads.

`--copy` takes a role's own edit_copy, for that role's own draft.

`--to-docket` stops the run at the transcribe and writes the docket there;
`--from-docket` starts a run from such a docket, below the transcribe. They
are the two ends of one flow, so naming both is refused.

This file parses arguments, reads one file, prints, and with `--to-docket`
writes the docket; the order of the chain this command exposes lives in
`flows/revise.py`, and `flows/proof_setter.py` orders the per-page draft steps
`revise.pull` calls into.

`--out` is the revise root: it holds only the pages the docket schedules, as
drafted, and no other file -- the write phase copies only the files it
modifies. `pull` is what stage 7a reads, and its own `into.mkdir` requires
`--out` not to exist yet.
"""

import argparse
from pathlib import Path

from comment_review import exceptions
from comment_review.commands import report
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.docket.docket import Docket
from comment_review.flows import proof_views, revise, transcribe
from comment_review.flows.proof_io import save_json
from comment_review.flows.stage import UnreadableInput, replay
from comment_review.machine.json_object import object_of
from comment_review.machine.repo import remove_tree, undraftable


def main() -> int:
    """Read a jacket, a copy or a docket, run the chain, report what refused.

    Returns:
        0 when the drafts or the docket were written; 1 when the transcribe
        or the pull refused, or a jacket's run is not closed; 2 when an
        argument or an input file is wrong, or the docket cannot be written.
    """
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--repo", default=".", help="repo root the addresses resolve against"
    )
    # !! The three inputs are exclusive and one is required. `--jacket` sets
    # every stage's closed proof; `--copy` enters at the top of the flow and
    # transcribes; `--from-docket` enters below the transcribe, at the docket a
    # `--to-docket` run stopped on. Two together would name two inputs for one
    # run, and argparse states that itself rather than leaving it to a
    # hand-written check.
    source = ap.add_mutually_exclusive_group(required=True)

    # The flow's first step transcribes an `edit_copy` into a docket --
    # `flows.transcribe.transcribe_copy` -- so the input is the artifact the
    # middle actually produces, and the docket is an internal value.
    #
    source.add_argument(
        "--copy",
        help='JSON: an edit_copy -- {"role", "read_from", "sheets"} -- for a'
        " role's own draft",
    )
    source.add_argument(
        "--from-docket",
        help="JSON: a docket a --to-docket run wrote -- skips the transcribe",
    )
    source.add_argument(
        "--jacket",
        help="the run's jacket.json -- every stage's closed proof, set in order",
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
    # !! `--to-docket` stops the run at the transcribe. It is also what gives
    # `Docket.serialize` a production caller, so the format is exercised rather
    # than merely kept.
    ap.add_argument(
        "--to-docket",
        help="write the transcribed docket here and stop -- no revise is pulled",
    )
    # ! Not `required=True`. `--out` is the revise root, and a run that stops at
    # the docket pulls none; requiring it would make the caller name a directory
    # nothing writes to. Asked for below, where it is needed.
    ap.add_argument(
        "--out",
        help="the revise root the pulled drafts are written to (must not exist yet)",
    )
    args = ap.parse_args()

    repo = Path(args.repo).resolve()
    # ! READING A DOCKET IN ORDER TO WRITE IT BACK OUT IS NEVER THE INTENT.
    # The two flags are the two BOUNDARIES of one flow, so naming both leaves
    # no flow between them.
    if args.from_docket and args.to_docket:
        print(
            "REFUSED: --from-docket and --to-docket are the two ends of the"
            " transcribe, and naming both leaves nothing to run"
        )
        return 2
    # `--only` filters places, and only a closed proof has any. A copy holds
    # marks and a docket holds alterations already chosen, so the flag has
    # nothing to filter on either -- an input error rather than a refusal
    # further down, where it would read as a fact about the file.
    if args.only and not args.jacket:
        print("REFUSED: --only names places of the closed proofs, so it needs --jacket")
        return 2
    if args.jacket and args.to_docket:
        print(
            "REFUSED: --jacket sets one docket per stage, and --to-docket writes"
            " one -- nothing written"
        )
        return 2
    # !! ONE FORK, ASKED ONCE: is a revise being pulled, or does the run stop at
    # the docket? Every `--out` rule below belongs to the pulling path alone,
    # and `--to-docket` touches no revise root -- so they are answered inside
    # this branch rather than each re-testing the same flag. `out` stays None on
    # the stop path, which is what makes "nothing reads it" a fact the code
    # states rather than a comment a reader has to trust.
    out = None
    docket_out = None
    if not args.to_docket:
        if not args.out:
            print("REFUSED: --out is required unless --to-docket stops the run")
            return 2
        raw_out = Path(args.out)
        out = raw_out.resolve()

        # !! `--out` must be disjoint from `--repo`, and the per-file guard
        # cannot ask this. On an overlap a target lands inside `--out` by way of
        # being the source file itself.
        #
        # !! The rule is `repo.undraftable`'s and is asked in two places. Asking
        # it here as well is what keeps a bad `--out` an input error at exit 2
        # rather than a refusal at exit 1.
        #
        # ! It also answers `--out` naming a regular file, with a reason at exit
        # 2, as every other bad input here is answered.
        #
        # `--out` must not exist yet, and the check below is what refuses it:
        # `pull` makes `--out` itself with `into.mkdir`, which raises
        # `FileExistsError` on a directory that is already there -- even an
        # empty one -- so this turns that into a named reason at exit 2 rather
        # than a traceback out of `pull`. `undraftable` does not ask this: it
        # refuses a non-directory or an overlap, and a pre-existing, disjoint
        # `--out` passes it.
        why = undraftable(out, repo)
        if why:
            print(f"REFUSED: --out {why} -- nothing written")
            return 2
        if raw_out.is_symlink() or out.exists() or out.is_symlink():
            shown = raw_out if raw_out.is_symlink() else out
            print(
                f"REFUSED: --out {shown} already exists, and a revise is pulled"
                " into a directory that does not exist yet -- nothing written"
            )
            return 2
    else:
        raw_docket_out = Path(args.to_docket)
        docket_out = raw_docket_out.resolve()
        if (
            raw_docket_out.is_symlink()
            or docket_out.exists()
            or docket_out.is_symlink()
        ):
            shown = raw_docket_out if raw_docket_out.is_symlink() else docket_out
            print(f"REFUSED: --to-docket {shown} already exists -- nothing written")
            return 2
        why = undraftable(docket_out, repo)
        if why:
            print(f"REFUSED: --to-docket {why} -- nothing written")
            return 2
        for ancestor in (*raw_docket_out.parents, *docket_out.parents):
            if (ancestor.is_symlink() or ancestor.exists()) and not ancestor.is_dir():
                print(
                    f"REFUSED: --to-docket {ancestor} is not a directory"
                    " -- nothing written"
                )
                return 2
    if args.jacket:
        assert out is not None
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
    # !! The load is three steps and each fails for its own reason.
    #
    #     read_text     the file is missing, unreadable, undecodable
    #     object_of     the text is not JSON, or is JSON that is not an object
    #     deserialize   it is an object, and not the docket or copy named
    #
    # ! Both inputs take the same three steps; only the container differs. The
    # noun in each message is the flag the caller passed, so a reason names the
    # thing they handed over rather than an internal type.
    source = args.from_docket or args.copy
    noun = "DOCKET" if args.from_docket else "COPY"
    try:
        text = Path(source).read_text(encoding="utf-8")
    except exceptions.READ_ERRORS as e:
        print(f"CANNOT READ ({type(e).__name__}) -- nothing written")
        return 2

    loaded, why = object_of(text, noun.lower())
    if why:
        print(f"CANNOT READ THE {noun}: {why} -- nothing written")
        return 2

    transcription = None
    if args.from_docket:
        held, problems = Docket.deserialize(source, loaded)
    else:
        copy, problems = EditCopy.deserialize(source, loaded)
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
            print(f"CANNOT READ THE {noun}: {line} -- nothing written")
        return 2

    # !! The serialize is the container's and the dump is the command's: two-space
    # JSON through `write_raw`, the same dump `flows.proof_io.save_proof` gives
    # the master proof `commands/collate.py` saves. Raw JSON at the save and
    # nowhere between.
    #
    # ! The same fork as the `--out` branch above, and its other side. `out` is
    # None exactly when this branch is taken, so the pull below reaches it only
    # where it is a real path -- which is why the two are written as one
    # question asked twice rather than four independent flag tests.
    if out is None:
        assert docket_out is not None
        try:
            save_json(docket_out, held.serialize())
        except exceptions.READ_ERRORS as e:
            print(f"CANNOT WRITE ({type(e).__name__}) -- nothing written")
            return 2
        pages = len(held.schedules)
        print(f"{args.to_docket}: {pages} page(s) scheduled -- no revise pulled")
        return 0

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
        if transcription is not None:
            proof_views.save_copy(pulled.root, transcription)
        else:
            proof_views.save_docket(pulled.root, held, repo)
    except OSError as err:
        remove_tree(pulled.root, ignore_errors=True)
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
