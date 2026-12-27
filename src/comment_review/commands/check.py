"""The `check` command: what the fold would refuse, named before a role returns it.

    comment_review check --edit-copy copy.json --binder B.json [--repo R]
        [--human answers.toml]
    comment_review check --answers answers.json --sent batch.json --role block-context
        [--human answers.toml]

A role fills its copy with `mark` and its batch answers with `diff_mark`, and
runs this over the file. It is the same boundaries the fold runs -- nothing
here decides anything the fold would not -- so a run that exits 0 here is a
file the fold reads whole, but for the three questions below whose inputs this
is not given.

!! It checks and does not write. A role places each ruling with `mark` (or
each turn answer with `diff_mark`), reading any multi-line value from an
`@path` file; either way this is the check run over the result.

For a copy: the envelope (`EditCopy.deserialize`), then `flows.verify.admit`
-- the one admission `collate` runs, and its trial fold -- given the copy, its
received binder and the human's answers. Every rule whose input those hold is
asked as `collate` asks it: each page's sha and reading against the binder's,
source verification, whether each address and each move's destination names a
place its page carries, every place the binder deals the role left unruled or
wrote unreadably, coverage, the gathered tree, the instructions the copy's own
`admits` names, and what the fold makes of the marks at each place. It is not
given the stage label, so a copy's own `stage` is not compared with the stage
it is folded in; nor the topology row, so the copy's `admits` is not held to
the row's and the dispatches owed are not counted; nor the other copies of the
stage, so received binders are not compared with each other. `collate` asks
all three.

For a batch: `flows.answers.answers_of`, the call the turn makes for each
role -- every answer paired to the slot that went out at its address, and read against
that slot's own question. So `--sent` is the batch that went out, whose slots
name the checkout their citations resolve against; nothing is saved. A slot left
unanswered, an answer at an address the batch never sent this role, an answer
the question does not admit, and a `cite` that does not resolve are each named
here, which is what the turn refuses the round for.
The shape a role hands back is strictly `{role: [entries]}`
(`flows.answers.returned_slots_of`).

In either mode a human question -- a `human-review-necessary` query, filed as
a mark or given as an answer -- is named and counted apart from what the fold
would send back. The reader here is the role that filed it, which cannot ask the
human, so an unanswered one tells it its part is done; where the human questions
are the only findings the exit is `ASKS_THE_HUMAN`, as `collate` and `turn` exit,
and not `BROKEN`, which would invite the role to turn a real question into a
`clean`. `--human` names the human's TOML ledger; a prompt it answers is
printed with its answer, as `collate` prints it.

A mark that changes the file's matter, an `f` place, or moves text into one
is counted with the human questions too
(`flows.human.corrections_to_matter`): each waits on the human's approval,
and one the `--human` ledger approves is not counted.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from comment_review import exceptions
from comment_review.commands.report import (
    ASKS_THE_HUMAN,
    BROKEN,
    OK,
    UNREADABLE,
    human_ledger,
    refused,
)
from comment_review.flows.answers import (
    answers_of,
    batch_slots_of,
    load_turn_answer_shards,
    slot_key,
)
from comment_review.flows.human import (
    EMPTY_LEDGER,
    AnsweredAsk,
    HumanLedger,
    MatterApprovalPrompt,
    TurnAnswersSource,
    resolve_round_prompts,
)
from comment_review.flows.jacket import discover_run_roots
from comment_review.flows.proof_io import (
    load_batch,
    load_binder,
    load_copy,
    repo_root_of,
)
from comment_review.flows.report import (
    answered_query_lines,
    matter_approval_lines,
    refusal_line,
)
from comment_review.flows.verify import admit, parse_copy


def _for_the_role(ask: AnsweredAsk) -> str:
    """An unanswered human question, as the role that filed it reads it.

    `collate` and `turn` print the same question for the task agent, whose
    part is to ask it and record the answer (`commands.report.lines`). The
    reader of `check` is the role, which cannot ask the human: its part ends
    at filing the question, so this line says so rather than handing it the
    task agent's instruction.
    """
    return (
        f"asks the human {ask.at}: {ask.role} -- {ask.question}; this is the"
        " role's part done -- hand the copy back, and the task agent asks it"
    )


def _asks_the_human(asks: Sequence[AnsweredAsk]) -> int:
    """Each human question, printed for the role, and how many there were.

    The stage or the turn rolls back on each one. An unanswered one is the
    role's part done (`_for_the_role`); an answered one is printed as `collate`
    prints it, which is addressed to the role -- it replaces its query with its
    mark or answer.
    """
    for ask in asks:
        if not ask.answer:
            print(_for_the_role(ask))
            continue
        for line in answered_query_lines(ask.role, ask.at, ask.question, ask.answer):
            print(line)
    return len(asks)


def _asks_matter_approval(approvals: Sequence[MatterApprovalPrompt]) -> int:
    """Print each pending `f`-series move approval without role-return prose."""
    for prompt in approvals:
        for line in matter_approval_lines(
            prompt.role, prompt.at, prompt.action, prompt.digest, prompt.reason
        ):
            print(line)
    return len(approvals)


def _exit(found: int, asked: int) -> int:
    """The exit code for what was found and how many human questions were asked.

    `BROKEN` where anything but a human question was found, `ASKS_THE_HUMAN`
    where only human questions were, and `OK` where nothing was.
    """
    if found:
        return BROKEN
    return ASKS_THE_HUMAN if asked else OK


def _check_copy(
    path: str,
    binder_path: str | None,
    repo: str | None,
    human: HumanLedger = EMPTY_LEDGER,
) -> int:
    loaded, why = load_copy(Path(path))
    if why:
        return refused(why)
    copy, problems = parse_copy(path, loaded)
    if copy is None:
        for line in problems:
            print(line)
        return BROKEN
    if not binder_path:
        return refused(["check --edit-copy needs --binder to check required rulings"])
    binder, why = load_binder(Path(binder_path))
    if binder is None:
        return refused(why)
    raw_stage = binder.read_from.get("stage")
    stage_name = raw_stage if isinstance(raw_stage, str) else ""
    try:
        discovered_stage_root, manuscript_root, _ = discover_run_roots(
            Path(path),
            binder_path=Path(binder_path),
            repo=Path(repo) if repo else None,
            stage_name=stage_name,
        )
    except exceptions.Refused as err:
        return refused([str(err)])
    if repo:
        root = Path(repo)
    elif discovered_stage_root is not None:
        root = discovered_stage_root
    elif manuscript_root is not None:
        return refused([f"stage {stage_name!r} root no longer exists"])
    else:
        root = repo_root_of(None, (binder.read_from,)) or binder.root
    admission = admit(
        [copy],
        root,
        binder=binder,
        human=human,
        manuscript_root=manuscript_root,
    )
    if admission.unadmitted:
        return refused(
            [
                refusal_line(one.role, one.address or "(the copy)", one.message)
                for one in admission.unadmitted
            ]
        )
    for one in admission.problems:
        print(refusal_line(one.role, one.address or "(the copy)", one.message))
    asked = _asks_the_human(admission.asks)
    asked += _asks_matter_approval(admission.approvals)
    found = len(admission.problems)
    print(
        f"{path}: {found} thing(s) the fold would send back, {asked} question(s)"
        " for the human"
    )
    return _exit(found, asked)


def _never_sent(address: str) -> str:
    """Why an answer at an address outside the batch is refused, for `answers_of`.

    The batch is all this command reads, so it can say only that the address
    is not among the slots this role was handed. The turn, which has the
    places in hand, says which of the two it is -- a place nothing carries
    forward, or one put to other roles.
    """
    return "never sent to this role"


def _check_answers(
    path: str,
    sent_path: str,
    role: str,
    repo: str | None,
    human: HumanLedger = EMPTY_LEDGER,
) -> int:
    batch, why = load_batch(Path(sent_path))
    if why:
        return refused(why)
    by_role, unreadable, broken = load_turn_answer_shards(
        [(role, Path(path))], batch=batch, sent_label=sent_path
    )
    if unreadable:
        return refused(unreadable)
    if broken:
        for one in broken:
            print(refusal_line(one.role, one.address, one.message))
        return BROKEN
    slots = batch_slots_of(batch, role)
    returned = by_role.get(role, [])
    sent = {
        slot_key(slot): slot
        for slot in slots
        if isinstance(slot, dict) and slot.get("address")
    }
    root = repo_root_of(repo, (slot.get("read_from") for slot in sent.values()))
    if root is None:
        return refused([f"{sent_path}: no checkout root in batch slots; pass --repo"])
    answers, problems = answers_of(
        role, sent, returned, _never_sent, root, allow_unsent_templates=True
    )
    given = {role: answers}
    resolved = resolve_round_prompts(TurnAnswersSource(given), human)
    problems += resolved.declined
    for one in problems:
        where = one.address or "(the batch)"
        print(refusal_line(one.role, where, one.message))
    asked = _asks_the_human(resolved.asks)
    asked += _asks_matter_approval(resolved.approvals)
    print(
        f"{path}: {len(answers)} answered, {len(problems)} the fold would refuse,"
        f" {asked} question(s) for the human"
    )
    return _exit(len(problems), asked)


def main() -> int:
    """Check one copy or one batch of answers, and say what the fold would refuse.

    Returns:
        `OK` when nothing would be refused or sent back; `BROKEN` when
        something would, each named on stdout; `ASKS_THE_HUMAN` when the only
        findings are human questions, each named on stdout -- the role's part
        is done; `UNREADABLE` when the file is not a JSON object or list, or
        the binder or the batch is not one, or the mode is missing a
        flag it needs (`--binder`, or `--role` and `--sent`).
    """
    ap = argparse.ArgumentParser(description=__doc__)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--edit-copy", metavar="PATH", help="a role's copy, as it stands")
    what.add_argument(
        "--answers",
        metavar="PATH",
        help="a role's answered batch slots in `{role: [entries]}` shape",
    )
    ap.add_argument("--role", help="whose answers these are (with --answers)")
    ap.add_argument(
        "--sent", metavar="PATH", help="the batch that went out (with --answers)"
    )
    ap.add_argument(
        "--binder",
        help="the received binder defining required rulings "
        "(required with --edit-copy)",
    )
    ap.add_argument(
        "--repo",
        help="the checkout a `sources` cite resolves against -- with --binder"
        " the binder's own read_from.root by default, and with --answers the"
        " one the sent slots name",
    )
    ap.add_argument(
        "--human",
        metavar="PATH",
        help="the human's TOML ledger ([[question]], [[code_concern]],"
        " [[matter_approval]]); with it, answered prompts carry their answer",
    )
    args = ap.parse_args()

    human, why = human_ledger(args.human)
    if why:
        return refused(why)
    if args.answers:
        if not args.role or not args.sent:
            print("check --answers needs --role and --sent", file=sys.stderr)
            return UNREADABLE
        return _check_answers(args.answers, args.sent, args.role, args.repo, human)
    return _check_copy(args.edit_copy, args.binder, args.repo, human)
