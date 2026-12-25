"""The `human` command: inspect pending human questions and record `human.toml`.

    comment_review human (--jacket J --stage S | --from-copy C... | --from-proof P)
        [--sent BATCH.json --from-answers ROLE=ANS.json...]
        [--recast-prose TEXT_OR_AT_PATH --reason TEXT_OR_AT_PATH --at F_ADDR]
        [--human H.toml] --show
    comment_review human --human H.toml --at ADDR --answer TEXT_OR_AT_PATH
        [--role ROLE] [--question TEXT_OR_AT_PATH]
        [--jacket J --stage S | --from-copy C... | --from-proof P]
        [--sent BATCH.json --from-answers ROLE=ANS.json...]
        [--recast-prose TEXT_OR_AT_PATH --reason TEXT_OR_AT_PATH]

The matching, formatting, and TOML round-trip verification live in `flows.human`;
this parses the console, expands `@path` values through `flows.fill.read_at_value`,
loads questions from the selected source(s), and maps outcomes to `commands.report`
exit codes (`OK`, `BROKEN`, `UNREADABLE`).
"""

import argparse
from collections.abc import Sequence
from pathlib import Path

from comment_review.commands.report import (
    BROKEN,
    OK,
    code_for,
    expand_args,
    print_report,
    refused,
)
from comment_review.flows.answers import (
    answers_of,
    batch_slots_of,
    returned_slots_of,
    slot_key,
)
from comment_review.flows.human import (
    HumanAnswer,
    HumanQuery,
    corrections_in_answers,
    format_answers,
    format_queries,
    kind_of_query,
    match_query,
    queries_in_answers,
    queries_in_copies_and_matter,
    queries_in_proof,
    recast_approval,
    upsert_answer,
)
from comment_review.flows.proof_io import (
    load_answers,
    load_batch,
    load_copy,
    load_proof,
    load_value,
    repo_root_of,
    save_text,
)
from comment_review.flows.report import refusal_line, rollback_refusals
from comment_review.flows.stage import UnreadableInput, stage_of
from comment_review.flows.verify import parse_copies

#: Options whose `@path` values are expanded after `parse_args`.
_AT_FIELDS = ("answer", "question", "recast_prose", "reason")


def _never_sent(_address: str) -> str:
    return "never sent to this role"


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    source = ap.add_mutually_exclusive_group()
    source.add_argument(
        "--jacket", metavar="PATH", help="run jacket.json (use with --stage)"
    )
    ap.add_argument("--stage", help="open stage in --jacket whose copies to read")
    source.add_argument(
        "--from-copy",
        action="append",
        default=[],
        metavar="PATH",
        help="returned edit copy JSON file; repeatable",
    )
    source.add_argument(
        "--from-proof", metavar="PATH", help="master proof JSON file to inspect"
    )
    ap.add_argument(
        "--sent",
        metavar="PATH",
        help="sent turn batch JSON (use with --from-answers)",
    )
    ap.add_argument(
        "--from-answers",
        action="append",
        default=[],
        metavar="ROLE=PATH",
        help="returned turn answers JSON for a role; repeatable",
    )
    ap.add_argument(
        "--recast-prose",
        help="proposed chief recast prose for an f place, or @path",
    )
    ap.add_argument(
        "--reason",
        help="reason for a chief recast of an f place, or @path",
    )
    ap.add_argument("--human", metavar="PATH", help="human.toml answers file")
    ap.add_argument(
        "--show",
        action="store_true",
        help="print discovered human questions and exit without writing",
    )
    ap.add_argument("--at", help="address of the question to answer or recast")
    ap.add_argument("--role", help="role filter when multiple questions share --at")
    ap.add_argument(
        "--question",
        help="exact question or unique substring filter, or @path",
    )
    ap.add_argument("--answer", help="human answer text, or @path")
    return ap


def _validate_args(ap: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if bool(args.jacket) != bool(args.stage):
        ap.error("--jacket and --stage must be given together")
    if bool(args.sent) != bool(args.from_answers):
        ap.error("--sent and --from-answers must be given together")
    has_recast = args.recast_prose is not None or args.reason is not None
    if (args.recast_prose is None) != (args.reason is None):
        ap.error("--recast-prose and --reason must be given together")
    if has_recast and not args.at:
        ap.error("--recast-prose and --reason require --at")
    has_source = (
        bool(args.jacket)
        or bool(args.from_copy)
        or bool(args.from_proof)
        or bool(args.from_answers)
        or has_recast
    )
    if not has_source:
        ap.error(
            "supply a question source: --jacket/--stage, --from-copy, --from-proof,"
            " --sent/--from-answers, or --recast-prose/--reason"
        )
    if args.show:
        if args.answer is not None:
            ap.error("--show reads questions; it takes no --answer")
        return
    if not args.human or not args.at or args.answer is None:
        ap.error("recording requires --human, --at, and --answer")


def _load_existing_human(
    path_str: str | None,
) -> tuple[tuple[HumanAnswer, ...], list[str]]:
    """Read an existing `--human` file; absent file returns empty answers."""
    if not path_str:
        return (), []
    path = Path(path_str)
    if not path.exists() and not path.is_symlink():
        return (), []
    return load_answers(path)


def _queries_from_copy_paths(
    paths: Sequence[Path],
) -> tuple[list[HumanQuery], int | None]:
    documents: list[tuple[str, dict]] = []
    for path in paths:
        document, why = load_copy(path)
        if why:
            return [], refused(why)
        documents.append((str(path), document))
    copies, refusals = parse_copies(documents)
    if refusals:
        out = rollback_refusals(refusals)
        print_report(out)
        return [], code_for(out)
    return queries_in_copies_and_matter(copies), None


def _queries_from_turn_answers(
    sent_path: str,
    specs: Sequence[str],
    default_read_froms: Sequence[object],
) -> tuple[list[HumanQuery], list[str], int | None]:
    batch, why = load_batch(Path(sent_path))
    if why:
        return [], [], refused(why)
    by_role: dict[str, list] = {}
    seen_keys: dict[str, dict[str, str]] = {}
    for spec in specs:
        role, sep, path = spec.partition("=")
        if not sep or not role or not path:
            return [], [], refused([f"--from-answers wants ROLE=PATH, got {spec!r}"])
        loaded, why = load_value(Path(path))
        if why:
            return [], [], refused(why)
        entries, err = returned_slots_of(loaded, role)
        if entries is None:
            print(refusal_line(role, "(the batch)", f"{path}: {err}"))
            return [], [], BROKEN
        if not batch_slots_of(batch, role):
            print(f"{sent_path}: no slots were sent to {role}")
            return [], [], BROKEN
        file_keys = {key for entry in entries if (key := slot_key(entry))}
        prior = seen_keys.setdefault(role, {})
        overlap = sorted(file_keys & prior.keys())
        if overlap:
            for key in overlap:
                print(
                    refusal_line(
                        role,
                        key,
                        f"answered in both {prior[key]} and {path}",
                    )
                )
            return [], [], BROKEN
        for key in file_keys:
            prior[key] = path
        by_role.setdefault(role, []).extend(entries)
    given = {}
    notes: list[str] = []
    for role, returned in sorted(by_role.items()):
        sent = {
            slot_key(slot): slot
            for slot in batch_slots_of(batch, role)
            if isinstance(slot, dict) and slot.get("address")
        }
        root = repo_root_of(
            None,
            (*default_read_froms, *(slot.get("read_from") for slot in sent.values())),
        ) or Path(".")
        answers, problems = answers_of(role, sent, returned, _never_sent, root)
        given[role] = answers
        notes.extend(
            refusal_line(one.role, one.address or "(the batch)", one.message)
            for one in problems
        )
    approvals, _ = corrections_in_answers(given, ())
    return [*queries_in_answers(given), *approvals], notes, None


def _collect_queries(
    args: argparse.Namespace,
) -> tuple[list[HumanQuery], list[str], int | None]:
    """Gather pending human queries from every source specified on `args`."""
    queries: list[HumanQuery] = []
    notes: list[str] = []
    read_froms: list[object] = []

    if args.jacket:
        try:
            stage, why = stage_of(Path(args.jacket), args.stage)
        except UnreadableInput as unread:
            return [], [], refused(unread.reasons)
        if stage is None:
            return [], [], refused(why)
        returned_paths = [one.copy for one in stage.dispatched if one.copy.is_file()]
        got, err = _queries_from_copy_paths(returned_paths)
        if err is not None:
            return [], [], err
        queries.extend(got)
    elif args.from_copy:
        got, err = _queries_from_copy_paths([Path(path) for path in args.from_copy])
        if err is not None:
            return [], [], err
        queries.extend(got)
    elif args.from_proof:
        proof, why = load_proof(Path(args.from_proof))
        if proof is None:
            return [], [], refused(why)
        read_froms.append(proof.read_from)
        queries.extend(queries_in_proof(proof))

    if args.from_answers:
        got, notes, err = _queries_from_turn_answers(
            args.sent, args.from_answers, read_froms
        )
        if err is not None:
            return [], [], err
        queries.extend(got)

    if args.recast_prose is not None:
        recast, why = recast_approval(args.at, args.reason, args.recast_prose)
        if recast is None:
            print(why)
            return [], [], BROKEN
        queries.append(recast)

    return queries, notes, None


def main() -> int:
    """Show pending human questions, or record/update one answer in `human.toml`."""
    ap = _build_parser()
    args = ap.parse_args()
    _validate_args(ap, args)
    why = expand_args(args, _AT_FIELDS)
    if why:
        return refused(why)
    if not args.show and not args.answer.strip():
        print("--answer must not be empty or whitespace")
        return BROKEN
    for flag, value in (
        ("--question", args.question),
        ("--recast-prose", args.recast_prose),
        ("--reason", args.reason),
    ):
        if value is not None and not value.strip():
            print(f"{flag} must not be empty or whitespace")
            return BROKEN

    existing, why = _load_existing_human(args.human)
    if why:
        return refused(why)

    queries, notes, err = _collect_queries(args)
    if err is not None:
        return err

    if args.show:
        print(format_queries(queries, existing))
        return OK

    chosen, problem = match_query(
        queries, at=args.at, role=args.role, question=args.question
    )
    if chosen is None:
        print(problem)
        for note in notes:
            print(note)
        return BROKEN

    updated = upsert_answer(
        existing,
        HumanAnswer(chosen.role, chosen.at, chosen.question, args.answer),
        queries=queries,
        collapse_code_concern=args.role is None and chosen.code_concern,
    )
    serialized, why = format_answers(updated, args.human)
    if serialized is None:
        return refused(why)
    save_text(Path(args.human), serialized)
    print(
        f"{args.human}: recorded answer for {chosen.role} at {chosen.at}"
        f" ({kind_of_query(chosen)})"
    )
    return OK
