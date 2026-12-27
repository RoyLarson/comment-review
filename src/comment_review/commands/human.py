"""The `human` command: inspect pending prompts and record `human.toml`.

    comment_review human (--jacket J --stage S | --from-copy C... | --from-proof P)
        [--human H.toml] --show
    comment_review human --sent BATCH.json --from-answers ROLE=ANS.json...
        [--from-proof P] [--human H.toml] --show
    comment_review human --human H.toml --at ADDR --answer TEXT_OR_AT_PATH
        [--kind {question,code_concern,matter_approval}]
        [--role ROLE] [--question TEXT_OR_AT_PATH]
        (--jacket J --stage S | --from-copy C... | --from-proof P |
         --sent BATCH.json --from-answers ROLE=ANS.json... [--from-proof P])

Prompt resolution, matching, formatting, and TOML round-trip verification live
in `flows.human`; this parses the console, expands `@path` values before
validating arguments, loads the single selected `PromptSource`, and maps
outcomes to `commands.report` exit codes (`OK`, `BROKEN`, `UNREADABLE`).
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from comment_review.commands.report import (
    BROKEN,
    OK,
    _safe_print,
    code_for,
    expand_args,
    print_report,
    refused,
)
from comment_review.flows.answers import (
    answers_of,
    batch_slots_of,
    load_turn_answer_shards,
    parse_role_path_specs,
    slot_key,
)
from comment_review.flows.human import (
    PROMPT_KINDS,
    EditCopiesSource,
    HumanLedger,
    PromptSource,
    StageCopiesSource,
    StandaloneProofSource,
    TurnAnswersSource,
    format_human_ledger,
    format_prompts,
    kind_of_prompt,
    match_prompt,
    resolve_round_prompts,
    upsert_ledger,
)
from comment_review.flows.proof_io import (
    load_batch,
    load_copy,
    load_human_ledger,
    load_proof,
    repo_root_of,
    save_text,
)
from comment_review.flows.report import refusal_line, rollback_refusals
from comment_review.flows.stage import UnreadableInput, stage_of
from comment_review.flows.verify import parse_copies

#: Options whose `@path` values are expanded before `_validate_args`.
_AT_FIELDS = ("answer", "question")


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
        "--from-proof",
        metavar="PATH",
        help="master proof JSON file (standalone, or read_from fallback with"
        " --sent/--from-answers)",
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
        help="returned turn answers JSON for a role or shard; repeatable",
    )
    ap.add_argument("--human", metavar="PATH", help="three-table human.toml ledger")
    ap.add_argument(
        "--show",
        action="store_true",
        help="print discovered human prompts and exit without writing",
    )
    ap.add_argument("--at", help="address of the prompt to answer")
    ap.add_argument(
        "--kind",
        choices=PROMPT_KINDS,
        help="prompt kind filter when multiple kinds share --at",
    )
    ap.add_argument("--role", help="role filter when multiple prompts share --at")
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
    if args.from_answers and (args.jacket or args.from_copy):
        ap.error(
            "--sent/--from-answers cannot be combined with --jacket/--stage or"
            " --from-copy; use --from-proof only for read_from fallback"
        )
    has_source = (
        bool(args.jacket)
        or bool(args.from_copy)
        or bool(args.from_proof)
        or bool(args.from_answers)
    )
    if not has_source:
        ap.error(
            "supply a prompt source: --jacket/--stage, --from-copy, --from-proof,"
            " or --sent/--from-answers"
        )
    if args.show:
        if args.answer is not None:
            ap.error("--show reads prompts; it takes no --answer")
        return
    if not args.human or not args.at or args.answer is None:
        ap.error("recording requires --human, --at, and --answer")


def _load_existing_ledger(path_str: str | None) -> tuple[HumanLedger, list[str]]:
    """Read an existing `--human` file; absent file returns an empty ledger."""
    if not path_str:
        return HumanLedger(), []
    path = Path(path_str)
    if not path.exists() and not path.is_symlink():
        return HumanLedger(), []
    return load_human_ledger(path)


def _load_copies(paths: Sequence[Path]) -> tuple[list, int | None]:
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
    return copies, None


def _load_turn_source(
    sent_path: str,
    specs: Sequence[str],
    proof_path: str | None,
) -> tuple[TurnAnswersSource | None, list[str], int | None]:
    proof = None
    default_read_froms: list[object] = []
    if proof_path:
        proof, why = load_proof(Path(proof_path))
        if proof is None:
            return None, [], refused(why)
        default_read_froms.append(proof.read_from)
    batch, why = load_batch(Path(sent_path))
    if why:
        return None, [], refused(why)
    shards, spec_why = parse_role_path_specs(specs, "--from-answers")
    if spec_why:
        return None, [], refused(spec_why)
    by_role, unreadable, broken = load_turn_answer_shards(
        shards, batch=batch, sent_label=sent_path
    )
    if unreadable:
        return None, [], refused(unreadable)
    if broken:
        for one in broken:
            print(refusal_line(one.role, one.address, one.message))
        return None, [], BROKEN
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
            (*(slot.get("read_from") for slot in sent.values()), *default_read_froms),
        )
        if root is None:
            return (
                None,
                [],
                refused(
                    [f"{sent_path}: no checkout root in batch slots; pass --from-proof"]
                ),
            )
        answers, problems = answers_of(
            role, sent, returned, _never_sent, root, allow_unsent_templates=True
        )
        given[role] = answers
        notes.extend(
            refusal_line(one.role, one.address or "(the batch)", one.message)
            for one in problems
        )
    return TurnAnswersSource(given, proof=proof), notes, None


def _load_prompt_source(
    args: argparse.Namespace,
) -> tuple[PromptSource | None, list[str], int | None]:
    """Load the single mutually exclusive `PromptSource` selected on `args`."""
    if args.from_answers:
        return _load_turn_source(args.sent, args.from_answers, args.from_proof)
    if args.jacket:
        try:
            stage, why = stage_of(Path(args.jacket), args.stage)
        except UnreadableInput as unread:
            return None, [], refused(unread.reasons)
        if stage is None:
            return None, [], refused(why)
        returned_paths: list[Path] = []
        notes: list[str] = []
        for one in stage.dispatched:
            if one.copy.is_file():
                returned_paths.append(one.copy)
            else:
                notes.append(f"not returned {one.copy}: {one.role}")
        copies, err = _load_copies(returned_paths)
        if err is not None:
            return None, [], err
        return StageCopiesSource(tuple(copies)), notes, None
    if args.from_copy:
        copies, err = _load_copies([Path(path) for path in args.from_copy])
        if err is not None:
            return None, [], err
        return EditCopiesSource(tuple(copies)), [], None
    proof, why = load_proof(Path(args.from_proof))
    if proof is None:
        return None, [], refused(why)
    return StandaloneProofSource(proof), [], None


def main() -> int:
    """Show pending prompts, or record/update one decision in `human.toml`."""
    ap = _build_parser()
    args = ap.parse_args()
    why = expand_args(args, _AT_FIELDS)
    if why:
        return refused(why)
    _validate_args(ap, args)
    if not args.show and not args.answer.strip():
        print("--answer must not be empty or whitespace")
        return BROKEN
    if args.question is not None and not args.question.strip():
        print("--question must not be empty or whitespace")
        return BROKEN

    existing, why = _load_existing_ledger(args.human)
    if why:
        return refused(why)

    source, notes, err = _load_prompt_source(args)
    if source is None:
        return err if err is not None else BROKEN

    resolved = resolve_round_prompts(source, existing)
    if args.show:
        for note in notes:
            _safe_print(note, file=sys.stderr)
        print(format_prompts(resolved))
        return BROKEN if notes else OK

    chosen, problem = match_prompt(
        resolved.prompts,
        at=args.at,
        role=args.role,
        question=args.question,
        kind=args.kind,
    )
    if chosen is None:
        print(problem)
        for note in notes:
            print(note)
        return BROKEN

    updated = upsert_ledger(existing, chosen, args.answer)
    serialized, why = format_human_ledger(updated, args.human)
    if serialized is None:
        return refused(why)
    save_text(Path(args.human), serialized)
    print(f"{args.human}: recorded {kind_of_prompt(chosen)} decision at {chosen.at}")
    return OK
