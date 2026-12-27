"""The `proof` command: its argument parsing and its exit code.

    comment_review proof --jacket J.json [--only STAGE:ADDRESS] --repo . --out DIR
    comment_review proof --copy C.json [--repo R] --out DIR

The work is `flows.stage.replay` and `flows.set_proof.publish_docket`; this is
only the console face of them.

`--jacket` sets the whole run: `flows.stage.replay` replays every stage's closed
post-fold `ChiefCopy` over the manuscript in topology order and publishes
`<out>/{pages,views,imprimatur.json}`. `--only` is the author's partial
approval, each accepted place named as `<stage>:<address>`, and nothing set
anywhere else.

`--copy` takes a single edit copy, discovers an adjacent `jacket.json` for its
stage root, manuscript root, and ancestor documented cues when present, and
publishes `<out>/{pages,views,imprimatur.json}` through `flows.set_proof`.
"""

import argparse
import sys
from pathlib import Path

from comment_review import exceptions
from comment_review.commands import report
from comment_review.flows import revise, set_proof, transcribe
from comment_review.flows.jacket import discover_run_roots
from comment_review.flows.proof_io import load_copy
from comment_review.flows.stage import UnreadableInput, replay
from comment_review.flows.verify import parse_copy


def main() -> int:
    """Read a jacket or a copy, run the chain, report what refused.

    Returns:
        0 when the bundle was written; 1 when the transcribe, pull, or
        `prove_unchanged` refused, or a jacket's run is not closed; 2 when an
        argument or an input file is wrong.
    """
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--repo",
        default=None,
        help="repo root the addresses resolve against"
        " (default: discovered stage root for --copy, or '.')",
    )
    source = ap.add_mutually_exclusive_group(required=True)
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
        help="proof bundle directory to write (must not exist yet)",
    )
    args = ap.parse_args()

    if args.only and not args.jacket:
        print(
            "REFUSED: --only names places of the closed copy-chief edit copies,"
            " so it needs --jacket",
            file=sys.stderr,
        )
        return 2
    if args.jacket:
        repo = Path(args.repo).resolve() if args.repo else Path(".").resolve()
        out, why = revise.validate_revise_out(Path(args.out), repo)
        if out is None:
            print(f"REFUSED: --out {why}", file=sys.stderr)
            return 2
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
    if args.repo:
        out, why = revise.validate_revise_out(Path(args.out), Path(args.repo).resolve())
        if out is None:
            print(f"REFUSED: --out {why}", file=sys.stderr)
            return 2
    loaded, problems = load_copy(Path(args.copy))
    if problems:
        for line in problems:
            print(f"CANNOT READ THE COPY: {line} -- nothing written", file=sys.stderr)
        return 2
    copy, problems = parse_copy(args.copy, loaded)
    if copy is None:
        for line in problems:
            print(f"REFUSED: {line} -- nothing written")
        return 1
    copy_path = Path(args.copy)
    stage_name = copy.stage
    explicit_repo = Path(args.repo) if args.repo else None
    try:
        discovered_stage_root, manuscript_root, ancestor_documented = (
            discover_run_roots(
                copy_path,
                repo=explicit_repo,
                stage_name=stage_name,
            )
        )
    except exceptions.Refused as refused:
        print(f"REFUSED: {refused}")
        return 1
    if explicit_repo is not None:
        repo = explicit_repo.resolve()
    elif discovered_stage_root is not None:
        repo = discovered_stage_root
    elif manuscript_root is not None:
        print(f"REFUSED: stage {stage_name!r} root no longer exists")
        return 1
    else:
        repo = Path(".").resolve()
    protected_roots = [repo]
    if manuscript_root is not None:
        protected_roots.append(manuscript_root.resolve())
    for protected in protected_roots:
        out, why = revise.validate_revise_out(Path(args.out), protected)
        if out is None:
            print(f"REFUSED: --out {why}", file=sys.stderr)
            return 2
    try:
        transcription = transcribe.transcribe_copy(
            copy, repo, manuscript_root=manuscript_root
        )
    except transcribe.CannotAdmit as unread:
        return report.refused(list(unread.reasons))
    except transcribe.CannotTranscribe as refused:
        print("REFUSED: the copy's own marks were sent back -- nothing written")
        for line in refused.reasons:
            print(line)
        return 1

    try:
        result = set_proof.publish_docket(
            repo,
            out,
            manuscript_root=manuscript_root,
            ancestor_documented=ancestor_documented,
            transcription=transcription,
        )
    except revise.AddressesMoved as moved:
        print(f"REFUSED: the address space moved -- {moved}")
        print("nothing drafted -- the revise could not be trusted")
        return 1
    except OSError as err:
        print(f"REFUSED: cannot write proof bundle into {out}: {err}")
        return 1
    for stopped in result.refusals:
        where = stopped.path or "<the set>"
        print(f"REFUSED at {stopped.step}: {where} -- {stopped.why}")
    if result.refusals:
        print(f"{len(result.refusals)} refusal(s) -- nothing drafted")
        return 1
    if result.unproven:
        for line in result.proof_messages:
            print(line)
        print("nothing drafted -- prove_unchanged failed")
        return 1
    schedules = sorted(transcription.docket.schedules, key=lambda s: s.path)
    for schedule in schedules:
        print(f"{schedule.path} -> {result.bundle / 'pages' / schedule.path}")
    print(f"{len(schedules)} page(s) drafted for review")
    return 0
