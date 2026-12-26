r"""The `disposition` command: apply one chief ruling or emit a closed chief copy.

    comment_review disposition --proof P.json --proof-out P_NEXT.json \
        [--out CHIEF.json] --address ADDR [--to DEST] \
        --ruling {taken_in,recast} \
        [--side ROLE_OR_ORIGINAL] [--prose TEXT_OR_AT_PATH] \
        --reason TEXT_OR_AT_PATH \
        [--cite PATH:LINE [--verbatim TEXT] [--ran CMD]]... \
        [--repo ROOT] [--human H.toml]

    comment_review disposition --proof CLOSED.json --out CHIEF.json [--repo ROOT]

The work is `flows.bus` and `flows.chief_copy`: each invocation applies one
ruling while preserving prior rulings on `--proof`. While other carried-forward
places or open moves remain, `--proof-out` is written, remaining items are
printed as put to `copy-chief`, `--out` is withheld, and the command exits
`REREADS` or `ESCALATIONS`. Once the proof closes, `--out` receives the
synthesized `EditCopy(role="copy-chief")` and the command exits `OK`.
"""

import argparse
from pathlib import Path

from comment_review.commands.report import (
    BROKEN,
    OK,
    SourceAction,
    code_for,
    counted,
    expand_args,
    human_ledger,
    print_report,
    refresh_proof,
    refused,
    write_chief_copy,
)
from comment_review.flows.bus import (
    RULING_NAMES,
    RULING_TAKEN_IN,
    DispositionsWritten,
    handle,
    turn_of,
)
from comment_review.flows.fill import quoted_sources
from comment_review.flows.on_the_page import proof_cue_lookup
from comment_review.flows.proof_io import (
    load_proof,
    repo_root_of,
    save_proof,
)

#: String-valued options whose `@path` values are resolved after `parse_args`.
_VALUE_FIELDS = ("address", "to", "side", "prose", "reason", "repo")


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--proof", required=True, help="the master proof as the last fold wrote it"
    )
    ap.add_argument(
        "--proof-out",
        help="where to write the updated proof (required when applying a ruling)",
    )
    ap.add_argument(
        "--out",
        help="where to write EditCopy(role='copy-chief') once the proof closes",
    )
    ap.add_argument(
        "--address", help="the place to rule on, or a move's origin address"
    )
    ap.add_argument("--to", help="a move's destination address (placement ruling)")
    ap.add_argument(
        "--ruling",
        choices=RULING_NAMES,
        help="the chief's ruling at --address",
    )
    ap.add_argument("--side", help="side to take in (role id or 'original')")
    ap.add_argument("--prose", help="recast prose, or @path (empty drops paragraph)")
    ap.add_argument("--reason", help="why, in prose, or @path")
    ap.add_argument(
        "--cite",
        dest="sources",
        action=SourceAction,
        metavar="PATH:LINE|PATH@CUE",
        help="one source for a recast (exact starting line or canonical path@cue)",
    )
    ap.add_argument(
        "--verbatim",
        dest="sources",
        action=SourceAction,
        help="the text at the last --cite",
    )
    ap.add_argument(
        "--ran",
        dest="sources",
        action=SourceAction,
        help="the command that settled it",
    )
    ap.add_argument(
        "--repo",
        help="checkout a --cite or chief copy resolves against "
        "(default: the proof's own read_from.root)",
    )
    ap.add_argument(
        "--human",
        metavar="PATH",
        help="the human's TOML ledger ([[question]], [[code_concern]],"
        " [[matter_approval]])",
    )
    return ap


def _validate_args(ap: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if not args.address:
        stray = any(
            getattr(args, key) is not None
            for key in ("to", "ruling", "side", "prose", "reason")
        ) or bool(args.sources)
        if stray:
            ap.error("ruling flags require --address")
        if not args.out:
            ap.error(
                "pass --address to apply a ruling, or --out for a closed"
                " copy-chief edit copy"
            )
        return
    if not args.proof_out:
        ap.error("--proof-out is required when applying a ruling")
    if not args.ruling or args.reason is None:
        ap.error("--address requires --ruling and --reason")
    if args.ruling == RULING_TAKEN_IN:
        if args.side is None:
            ap.error("taken_in requires --side")
        if args.prose is not None or args.sources:
            ap.error("taken_in takes neither --prose nor --cite")
        return
    if args.side is not None:
        ap.error("recast takes no --side")
    if args.to is not None:
        ap.error("recast takes no --to")
    if args.prose is None:
        ap.error("recast requires --prose")


def _ruling_entry(
    args: argparse.Namespace, root: Path | None, proof=None
) -> tuple[dict | None, int]:
    entry: dict = {
        "address": args.address,
        "answer": args.ruling,
        "reason": args.reason,
        "to": args.to or "",
    }
    if args.ruling == RULING_TAKEN_IN:
        entry["side"] = args.side
        return entry, OK
    entry["prose"] = args.prose
    if args.sources:
        lookup = proof_cue_lookup(proof, root) if proof is not None else None
        quoted, why = quoted_sources(root, args.sources, cue_lookup=lookup)
        if why or quoted is None:
            for line in why:
                print(line)
            return None, BROKEN
        entry["sources"] = quoted
    return entry, OK


def main() -> int:
    """Apply one chief ruling incrementally, or emit the closed chief edit copy."""
    ap = _build_parser()
    args = ap.parse_args()
    why = expand_args(args, _VALUE_FIELDS)
    if why:
        return refused(why)
    _validate_args(ap, args)

    proof, why = load_proof(Path(args.proof))
    if proof is None:
        return refused(why)
    human, why = human_ledger(args.human)
    if why:
        return refused(why)
    root = repo_root_of(args.repo, (proof.read_from,))

    if not args.address:
        out, result = handle(DispositionsWritten(proof, [], human, root=root))
        if result is None:
            print_report(out)
            return code_for(out)
        code = code_for(out)
        if args.proof_out:
            err = refresh_proof(code, args.proof_out, result.proof)
            if err is not None:
                return err
        print_report(out)
        if code == OK and args.out:
            err = write_chief_copy(args.out, result.proof, root)
            if err is not None:
                return err
        if args.proof_out:
            save_proof(Path(args.proof_out), result.proof)
        return code

    entry, status = _ruling_entry(args, root, proof)
    if entry is None:
        return status

    out, result = handle(DispositionsWritten(proof, [entry], human, root=root))
    if result is None:
        print_report(out)
        return code_for(out)

    code = code_for(out)
    err = refresh_proof(code, args.proof_out, result.proof)
    if err is not None:
        return err
    print_report(out)
    if code == OK and args.out:
        err = write_chief_copy(args.out, result.proof, root)
        if err is not None:
            return err
    save_proof(Path(args.proof_out), result.proof)
    turn, held = turn_of(result.proof), counted(result.proof.places)
    if code == OK:
        print(f"{args.proof_out}: the proof closed at turn {turn} -- {held}")
    else:
        print(
            f"{args.proof_out}: the proof at turn {turn} is not closed -- {held};"
            " rule what it carries and run disposition again on it"
        )
    return code
