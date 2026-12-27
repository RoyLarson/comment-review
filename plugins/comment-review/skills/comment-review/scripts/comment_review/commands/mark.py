"""The `mark` command: one ruling, placed on a role's edit copy from the console.

    comment_review mark --edit-copy COPY --address ADDRESS --instruction correct \
        --false "the clause as it stands" --true "the clause as it should read" \
        --reason "..." --cite pkg/mod.py:12 [--ran "rg -n ..."] [--repo ROOT]
    comment_review mark --edit-copy COPY --address ADDRESS --withdraw \
        --instruction drop [--quote "the clause it quotes"]

`--withdraw` takes back the one ruling of `--instruction` the copy holds at
`--address`, so a role places it again rather than editing the JSON; where two
of that instruction are placed there, `--quote` names the one. The other
rulings at the address stay. With the last one gone, `check` reads the place
from the binder as still owed (`flows.fill.withdraw`).

The flow is `flows.fill`; this parses the console and reads and writes the copy.
The ruling is admitted against `--repo`, or the checkout the copy's own
`read_from` names, as `collate` admits the copy.

One invocation per ruling, one flag per field, and prose flags may be `@path`. A
value spelled `@path` is read from that file, so a clause that wraps a comment
line or a `change` that is a whole paragraph never crosses the shell; a
one-line clause goes inline. A false clause is one statement, not several
paragraphs, so the ordinary case is inline.

! The claim's keys are flags by name -- `--false --true` for a `correct`,
`--from --to` for a `patch` or a `move`, `--drop`, `--missing --anchor` for an
`add`, `--shape --attempted --settles` for a `query`. A flag the instruction's
type does not carry is refused by name, and a missing one is named by the
type's own read, so a role learns the contract from the refusal.

A source is `--cite`, and `--verbatim` or `--ran` binds to the `--cite`
before it. A `--cite` with no `--verbatim` has the cited line read out of the
checkout by the flow.

`--change` is the text that moves or arrives and `--raw-text` is the
paragraph it lands in.
An `add` gives the snippet in `--change` and the paragraph as it will read in
`--raw-text`; a `move` gives the snippet subtracted from the origin and the
destination paragraph as it will read. `--raw-text` is owed on every `move`
and on an `add` at a place that already holds prose; at an empty place the
two are the same text and it may be left off. Every other instruction takes
its paragraph from the page, and a `--raw-text` given to it is refused.

Exits `OK` with the placed mark named on stdout, `BROKEN` with the flow's
reasons on stdout and the copy untouched, and `UNREADABLE` on stderr when the
copy or an `@path` cannot be read or a page identity the copy claims will not
admit -- the same 0, 1 and 2 as `check`.

There is no bulk pass of any kind. A flag that marks every null slot `clean`
would invite skipping the review of each paragraph; each role certifies each
paragraph under its remit, one invocation at a time.
"""

import argparse
from pathlib import Path

from comment_review.commands.report import (
    BROKEN,
    OK,
    SourceAction,
    expand_args,
    refused,
)
from comment_review.commands.report import UNREADABLE as UNREADABLE
from comment_review.flows.fill import (
    CLAIM_FLAGS,
    INSTRUCTION_NAMES,
    admitted,
    build_entry,
    fill,
    prose_claim_flags,
    withdraw,
)
from comment_review.flows.proof_io import load_copy, repo_root_of, save_wire

#: Base prose-valued options whose `@path` values are resolved after `parse_args`.
#: Claim prose flags are added per `--instruction` via `prose_claim_flags`.
_VALUE_FIELDS = ("quote", "reason", "change", "raw_text")


def _entry(args: argparse.Namespace) -> tuple[dict, list[str]]:
    """The ruling as `flows.fill` takes it, or the claim flags the type refuses."""
    return build_entry(
        args.address,
        args.instruction,
        {key: getattr(args, key) for key in CLAIM_FLAGS},
        reason=args.reason,
        change=args.change,
        raw_text=args.raw_text,
        sources=args.sources,
    )


def main() -> int:
    """Place one ruling, or withdraw one at `--address`; say so, or say why not.

    Returns:
        `OK` with the placed mark named on stdout; `BROKEN` with every reason
        on stdout and the copy untouched; `UNREADABLE` when the copy or a
        `@path` cannot be read, or a page identity it claims will not admit.
    """
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--edit-copy", required=True, metavar="PATH", help="the role's copy"
    )
    ap.add_argument(
        "--address", required=True, help="the place, as the slot carries it"
    )
    ap.add_argument(
        "--instruction",
        choices=list(INSTRUCTION_NAMES),
        help="one of the seven; with --withdraw, the one taken back",
    )
    ap.add_argument(
        "--withdraw",
        action="store_true",
        help="take back the --instruction placed at --address, and place nothing",
    )
    ap.add_argument(
        "--quote",
        help="with --withdraw, where two of --instruction are placed: the clause"
        " the one taken back quotes, or its change where it quotes none",
    )
    for key in CLAIM_FLAGS:
        ap.add_argument(f"--{key}", help=f"claim.{key}")
    ap.add_argument("--reason", help="what you derived, and why the claim is wrong")
    ap.add_argument(
        "--change",
        help="the updated paragraph as raw text; derived where the row quotes",
    )
    ap.add_argument(
        "--raw-text",
        dest="raw_text",
        help="for an add or a move: the paragraph as it will read, with the"
        " added or moved text in",
    )
    ap.add_argument(
        "--cite",
        dest="sources",
        action=SourceAction,
        metavar="PATH:LINE|PATH@CUE",
        help="one source (exact starting line or canonical path@cue)",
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
        help="the checkout a --cite is read from and the ruling admitted against"
        " (default: the copy's own read_from.root)",
    )
    args = ap.parse_args()
    if not args.instruction:
        ap.error("--instruction is required, and with --withdraw names what goes")
    claim_prose = () if args.withdraw else prose_claim_flags(args.instruction)
    why = expand_args(args, (*_VALUE_FIELDS, *claim_prose))
    if why:
        return refused(why)
    if args.quote is not None and not args.withdraw:
        ap.error("--quote names a ruling to withdraw; it takes --withdraw")
    # A withdraw places nothing, so a flag that only placing reads is refused
    # rather than ignored. An argparse group cannot say this: it would also make
    # the placing flags exclude each other.
    placing = (*CLAIM_FLAGS, "reason", "change", "raw_text")
    if args.withdraw and (
        args.sources or any(getattr(args, key) is not None for key in placing)
    ):
        ap.error("--withdraw places nothing; it takes no claim, source or text flag")

    copy_path = Path(args.edit_copy)
    copy, why = load_copy(copy_path)
    if why:
        return refused(why)
    # The copy's pages are admitted once, here: a page identity that will not
    # admit is an input that cannot be read, not a ruling to send back.
    imprints, why, unadmitted = admitted(copy)
    if unadmitted:
        return refused(unadmitted)
    if why:
        for line in why:
            print(line)
        return BROKEN
    if args.withdraw:
        _, why = withdraw(
            copy, args.address, args.instruction, args.quote, imprints=imprints
        )
        if why:
            for line in why:
                print(line)
            return BROKEN
        save_wire(copy_path, copy)
        print(f"{args.address}: withdrawn from {copy_path}")
        return OK
    entry, why = _entry(args)
    if not why:
        root = repo_root_of(args.repo, (copy.get("read_from"),))
        _, why = fill(copy, entry, root, imprints)
    if why:
        for line in why:
            print(line)
        return BROKEN
    save_wire(copy_path, copy)
    print(f"{args.address}: {args.instruction} placed on {copy_path}")
    return OK
