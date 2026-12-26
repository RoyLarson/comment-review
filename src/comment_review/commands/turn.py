r"""The `turn` command: one turn of a stage's fold, from the console.

    comment_review turn --proof P.json \\
        --answers block-context=a.json --answers function-context=b.json \\
        --proof-out P2.json [--batch-out B2.json] [--human answers.toml]

The work is `flows.bus`: this loads the proof and each role's answers, sends
one `AnswersReturned`, prints the events the fold produced, and saves what a
commit left behind. The master proof is the state between
turns, so a turn reads one, writes the answers onto the places it carries,
folds them again and writes the next one, with the next batch beside it while
a place is still carried forward.

The turn number is the record's and nothing here names it: a proof fresh from
`collate` has no place carrying an answer, so its first turn is 1, and a
caller cannot replay a turn under a number the places already record.

The exit codes and the report are `commands.report`'s, shared with `collate`, so
a caller branching on a code branches once; the proof and each answers file are
read through `flows.proof_io`, and the `--human` file through
`commands.report.human_ledger`, which words its own refusal.

Neither the binder nor the batch is read here. The places on the proof carry
their own base text and say who each was put to, so what a role owes is read
off the proof rather than off the batch that went out, and no page is opened.
`--repo` is the checkout an answer's own citations resolve against, which is
verified before the fold as a mark's is. `--human` is the
human's TOML ledger: a human question given as an answer rolls the turn
back until the role replaces it, and the ledger's answer to it is printed
beside it.
"""

import argparse
from pathlib import Path

from comment_review.commands.report import (
    BROKEN,
    OK,
    code_for,
    counted,
    human_ledger,
    print_report,
    refresh_proof,
    refused,
    save_next_batch,
    write_chief_copy,
)
from comment_review.flows.answers import load_turn_answer_shards, parse_role_path_specs
from comment_review.flows.bus import AnswersReturned, handle, turn_of
from comment_review.flows.proof_io import (
    load_proof,
    repo_root_of,
    save_proof,
)
from comment_review.flows.report import refusal_line


def main() -> int:
    """Fold one turn's answers into the proof, report, and say what is left.

    Returns:
        One of `commands.report`'s codes. `UNREADABLE` is a file or an argument that
        is not what it says, and nothing is read past it. `BROKEN` is a
        rollback: an answer the fold refused, a place a role left unanswered,
        or a place the fold could not decide -- nothing is written.
        `ASKS_THE_HUMAN` is a rollback holding human questions and nothing
        else, and writes nothing either. Otherwise
        `ESCALATIONS`, `REREADS` or `OK`, with the proof written and the next
        batch beside it while a place is carried forward.
    """
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--proof",
        required=True,
        help="the master proof as it stands -- `collate --proof-out`'s, or the"
        " last turn's",
    )
    ap.add_argument(
        "--answers",
        action="append",
        default=[],
        metavar="ROLE=PATH",
        help="one role's answered slots in `{role: [entries]}` shape; repeat"
        " per role or per shard",
    )
    ap.add_argument(
        "--proof-out", required=True, help="where to write the proof after this turn"
    )
    ap.add_argument(
        "--batch-out",
        metavar="PATH",
        help="where to write the next turn's batch; nothing is written when"
        " nothing is carried forward",
    )
    ap.add_argument(
        "--chief-out",
        metavar="PATH",
        help="where to write the copy chief's edit copy when the turn closes the proof",
    )
    ap.add_argument(
        "--repo",
        help="the checkout an answer's `sources` cite resolves against "
        "(default: the proof's own read_from.root)",
    )
    ap.add_argument(
        "--human",
        metavar="PATH",
        help="the human's TOML ledger ([[question]], [[code_concern]],"
        " [[matter_approval]])",
    )
    args = ap.parse_args()

    proof, why = load_proof(Path(args.proof))
    if proof is None:
        return refused(why)
    shards, spec_why = parse_role_path_specs(args.answers, "--answers")
    if spec_why:
        return refused(spec_why)
    answers, unreadable, broken = load_turn_answer_shards(shards)
    if unreadable:
        return refused(unreadable)
    if broken:
        for one in broken:
            print(refusal_line(one.role, one.address, one.message))
        return BROKEN
    human, why = human_ledger(args.human)
    if why:
        return refused(why)

    # The proof names the tree its copies were gathered from, which is the one
    # their citations were written against, so a caller that passed it to
    # `gather` does not pass it again.
    root = repo_root_of(args.repo, (proof.read_from,)) or Path(".")
    out, result = handle(AnswersReturned(proof, answers, root, human))
    if result is None:
        print_report(out)
        return code_for(out)

    turn = turn_of(result.proof)
    code = code_for(out)
    err = refresh_proof(code, args.proof_out, result.proof)
    if err is not None:
        return err
    print_report(out)
    if code == OK and args.chief_out:
        err = write_chief_copy(args.chief_out, result.proof, root)
        if err is not None:
            return err
    save_proof(Path(args.proof_out), result.proof)
    print(
        f"{args.proof_out}: the master proof after turn {turn} --"
        f" {counted(result.proof.places)}"
    )
    save_next_batch(args.batch_out, result.batch, turn + 1, result.proof.edit_copies)

    return code
