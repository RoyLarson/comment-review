"""Human prompts and the three-table `human.toml` ledger.

`human.toml` stores three distinct TOML array-of-tables sections:

    [[question]]
    role = "block-context"
    at = "m.py@b1"
    question = "..."
    answer = "..."

    [[code_concern]]
    at = "m.py@b1"
    answer = "..."
    asked = [
        { role = "block-context", question = "..." },
    ]

    [[matter_approval]]
    role = "ownership-context"
    at = "m.py@f0"
    action = "move -> m.py@b1"
    digest = "0123456789ab"
    approved = true
    note = "yes"

Each prompt carries its own type (`RoleQuestion`, `CodeConcernPrompt`, or
`MatterApprovalPrompt`), so prompt classification never parses question text.
Prompts are discovered from one mutually exclusive `PromptSource` via
`resolve_round_prompts`.
"""

import tomllib
from collections.abc import Mapping, Sequence
from typing import NamedTuple

from comment_review.desk.answers.table import asks_human
from comment_review.desk.answers.table import query_settles as answer_query_settles
from comment_review.desk.collator import Problem
from comment_review.desk.marks.table import INSTRUCTIONS, Stance
from comment_review.desk.proof.answer import Answer
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.desk.proof.mark import Touch
from comment_review.desk.proof.master_proof import MasterProof
from comment_review.machine.repo import sha_of
from comment_review.reading.addresser import is_matter


class ConcernClaim(NamedTuple):
    """One role's asking claim bound to a `[[code_concern]]` entry."""

    role: str
    question: str


class RoleQuestion(NamedTuple):
    """One ordinary question a role put to the human at `at`."""

    role: str
    at: str
    question: str


class CodeConcernPrompt(NamedTuple):
    """One or more roles' code-concern claims sharing place `at`."""

    at: str
    asked: tuple[ConcernClaim, ...]


class MatterApprovalPrompt(NamedTuple):
    """A binary approval prompt for a proposed move touching an `f` place."""

    role: str
    at: str
    action: str
    digest: str
    reason: str


HumanPrompt = RoleQuestion | CodeConcernPrompt | MatterApprovalPrompt


class QuestionRecord(NamedTuple):
    """One `[[question]]` entry in `human.toml`."""

    role: str
    at: str
    question: str
    answer: str


class CodeConcernRecord(NamedTuple):
    """One `[[code_concern]]` entry in `human.toml`."""

    at: str
    asked: tuple[ConcernClaim, ...]
    answer: str


class MatterDecision(NamedTuple):
    """One `[[matter_approval]]` entry in `human.toml`."""

    role: str
    at: str
    action: str
    digest: str
    approved: bool
    note: str = ""


class HumanLedger(NamedTuple):
    """The three-table `human.toml` ledger."""

    questions: tuple[QuestionRecord, ...] = ()
    code_concerns: tuple[CodeConcernRecord, ...] = ()
    matter_approvals: tuple[MatterDecision, ...] = ()


EMPTY_LEDGER = HumanLedger()


class AnsweredAsk(NamedTuple):
    """One role-level question or code-concern claim paired with any answer text."""

    role: str
    at: str
    question: str
    answer: str = ""
    code_concern: bool = False


class StageCopiesSource(NamedTuple):
    """Returned edit copies from an open stage named by jacket and stage."""

    copies: tuple[EditCopy, ...]


class EditCopiesSource(NamedTuple):
    """Explicit returned edit copies."""

    copies: tuple[EditCopy, ...]


class TurnAnswersSource(NamedTuple):
    """Turn answer entries; `proof` is retained solely for metadata lookup."""

    given: Mapping[str, Mapping[str, Answer]]
    proof: MasterProof | None = None


class StandaloneProofSource(NamedTuple):
    """A standalone master proof inspected without turn answer files."""

    proof: MasterProof


PromptSource = (
    StageCopiesSource | EditCopiesSource | TurnAnswersSource | StandaloneProofSource
)


class RoundPrompts(NamedTuple):
    """Prompts discovered for one source, partitioned against a `HumanLedger`."""

    prompts: tuple[HumanPrompt, ...]
    asks: tuple[AnsweredAsk, ...]
    approvals: tuple[MatterApprovalPrompt, ...]
    settled_approvals: tuple[tuple[MatterApprovalPrompt, MatterDecision], ...]
    declined: tuple[Problem, ...]
    declined_approvals: tuple[tuple[MatterApprovalPrompt, MatterDecision], ...] = ()


#: What `claim.settles` reads on a human-review query that raises a code concern.
CODE_CONCERN = "code concern"

#: Valid `--kind` selector names matching the three `human.toml` tables.
PROMPT_KINDS = ("question", "code_concern", "matter_approval")

#: Replies parsed as `approved = true` when recording a matter approval.
AFFIRMATIVE = frozenset({"yes", "y", "approve", "approved", "accept", "accepted", "ok"})

_LEGACY_TABLES = ("answer", "answers")
_HEX_DIGEST = frozenset("0123456789abcdef")
_QUESTION_KEYS = frozenset({"role", "at", "question", "answer"})
_CONCERN_KEYS = frozenset({"at", "asked", "answer"})
_CLAIM_KEYS = frozenset({"role", "question"})
_MATTER_KEYS = frozenset({"role", "at", "action", "digest", "approved", "note"})
_TOML_ESCAPES = {
    "\\": "\\\\",
    '"': '\\"',
    "\b": "\\b",
    "\t": "\\t",
    "\n": "\\n",
    "\f": "\\f",
    "\r": "\\r",
}


def _is_code_concern(settles: str) -> bool:
    """Whether a human-review query's `settles` names a code concern."""
    return settles.strip().lower() == CODE_CONCERN


def is_affirmative(answer: str) -> bool:
    """Whether `answer` approves a proposed change to the file's matter."""
    return answer.strip().rstrip(".!").strip().lower() in AFFIRMATIVE


def _group_prompts(
    questions: Sequence[RoleQuestion],
    concern_claims: Sequence[tuple[str, ConcernClaim]],
) -> list[HumanPrompt]:
    """Deduplicate ordinary questions and group code-concern claims by place."""
    seen_q: set[RoleQuestion] = set()
    out: list[HumanPrompt] = []
    for query in questions:
        if query not in seen_q:
            seen_q.add(query)
            out.append(query)
    by_at: dict[str, set[ConcernClaim]] = {}
    for at, claim in concern_claims:
        by_at.setdefault(at, set()).add(claim)
    for at, claims in by_at.items():
        out.append(CodeConcernPrompt(at, tuple(sorted(claims))))
    return out


def _scan_copies(
    copies: Sequence[EditCopy],
) -> tuple[
    list[RoleQuestion],
    list[tuple[str, ConcernClaim]],
    list[MatterApprovalPrompt],
]:
    """Scan `copies` once for questions, code-concern claims, and matter approvals."""
    questions: list[RoleQuestion] = []
    concerns: list[tuple[str, ConcernClaim]] = []
    approvals: list[MatterApprovalPrompt] = []
    seen_approvals: set[tuple[str, str, str, str, str]] = set()
    for copy in copies:
        for sheet in copy.sheets:
            for mark in sheet.marks:
                row = INSTRUCTIONS[mark.instruction]
                stance = row.pairs(mark)
                if stance is Stance.UNSETTLABLE:
                    if _is_code_concern(row.query_settles(mark)):
                        concerns.append(
                            (mark.address, ConcernClaim(copy.role, mark.reason))
                        )
                    else:
                        questions.append(
                            RoleQuestion(copy.role, mark.address, mark.reason)
                        )
                    continue
                if stance is not Stance.PROPOSES:
                    continue
                places = row.places(mark)
                if not any(is_matter(where) for where, _ in places):
                    continue
                destinations = [
                    where for where, touch in places if touch is Touch.DESTINATION
                ]
                to = "".join(f" -> {where}" for where in destinations)
                action = f"{mark.instruction}{to}"
                change = row.proposed_change(mark)
                if destinations:
                    text = f"{change}\0{mark.raw_text}"
                elif row.carries_raw_text:
                    text = mark.raw_text
                else:
                    text = change
                digest = sha_of(text)[:12]
                prompt = MatterApprovalPrompt(
                    copy.role, mark.address, action, digest, mark.reason
                )
                key = (
                    prompt.role,
                    prompt.at,
                    prompt.action,
                    prompt.digest,
                    prompt.reason,
                )
                if key not in seen_approvals:
                    seen_approvals.add(key)
                    approvals.append(prompt)
    return questions, concerns, approvals


def _raw_prompts_in_answers(
    given: Mapping[str, Mapping[str, Answer]],
) -> tuple[list[RoleQuestion], list[tuple[str, ConcernClaim]]]:
    """Collect ungrouped questions and code-concern claims from turn answers."""
    questions: list[RoleQuestion] = []
    concerns: list[tuple[str, ConcernClaim]] = []
    for role in sorted(given):
        for at, answer in sorted(given[role].items()):
            if not asks_human(answer):
                continue
            if _is_code_concern(answer_query_settles(answer)):
                concerns.append((at, ConcernClaim(role, answer.reason)))
            else:
                questions.append(RoleQuestion(role, at, answer.reason))
    return questions, concerns


def prompts_in_copies(copies: Sequence[EditCopy]) -> list[HumanPrompt]:
    """Every ordinary question and grouped code concern filed as a mark."""
    questions, concerns, _approvals = _scan_copies(copies)
    return _group_prompts(questions, concerns)


def prompts_in_answers(given: Mapping[str, Mapping[str, Answer]]) -> list[HumanPrompt]:
    """Every ordinary question and grouped code concern given as a turn answer."""
    questions, concerns = _raw_prompts_in_answers(given)
    return _group_prompts(questions, concerns)


def prompts_from_asks(asks: Sequence[AnsweredAsk]) -> list[HumanPrompt]:
    """Build grouped `HumanPrompt`s from unanswered role-level asks."""
    questions: list[RoleQuestion] = []
    concerns: list[tuple[str, ConcernClaim]] = []
    for ask in asks:
        if ask.answer:
            continue
        if ask.code_concern:
            concerns.append((ask.at, ConcernClaim(ask.role, ask.question)))
        else:
            questions.append(RoleQuestion(ask.role, ask.at, ask.question))
    return _group_prompts(questions, concerns)


def matter_approvals_in_copies(
    copies: Sequence[EditCopy],
) -> list[MatterApprovalPrompt]:
    """Every proposing mark touching an `f` place, bound to its 12-hex digest."""
    _questions, _concerns, approvals = _scan_copies(copies)
    return approvals


def partition_matter_approvals(
    approvals: Sequence[MatterApprovalPrompt],
    ledger: HumanLedger,
) -> tuple[
    list[MatterApprovalPrompt],
    list[tuple[MatterApprovalPrompt, MatterDecision]],
    list[tuple[MatterApprovalPrompt, MatterDecision]],
    list[Problem],
]:
    """Split approvals into `(pending, settled, declined_pairs, declined)`."""
    decisions = {
        (one.role, one.at, one.action, one.digest): one
        for one in ledger.matter_approvals
    }
    pending: list[MatterApprovalPrompt] = []
    settled: list[tuple[MatterApprovalPrompt, MatterDecision]] = []
    declined_pairs: list[tuple[MatterApprovalPrompt, MatterDecision]] = []
    declined: list[Problem] = []
    for prompt in approvals:
        decision = decisions.get((prompt.role, prompt.at, prompt.action, prompt.digest))
        if decision is None:
            pending.append(prompt)
        elif decision.approved:
            settled.append((prompt, decision))
        else:
            declined_pairs.append((prompt, decision))
            detail = f" ({decision.note!r})" if decision.note else ""
            declined.append(
                Problem(
                    prompt.role,
                    prompt.at,
                    f"the human declined this matter change{detail} -- withdraw it",
                )
            )
    return pending, settled, declined_pairs, declined


def corrections_to_matter(
    copies: Sequence[EditCopy], ledger: HumanLedger
) -> tuple[list[MatterApprovalPrompt], list[Problem]]:
    """Pending matter approvals and declined refusals across `copies`."""
    pending, _settled, _declined_pairs, declined = partition_matter_approvals(
        matter_approvals_in_copies(copies), ledger
    )
    return pending, declined


def _proof_turn_answers(proof: MasterProof) -> dict[str, dict[str, Answer]]:
    """Reconstruct turn answer maps from a standalone proof across all turns."""
    by_turn: dict[int, dict[str, dict[str, Answer]]] = {}
    records: list[tuple[str, Mapping[int, Mapping[str, Answer]]]] = [
        *((place.address, place.answers) for place in proof.places),
        *((move.key, move.answers) for move in proof.moves),
    ]
    for key, answers_by_turn in records:
        for turn, by_role in answers_by_turn.items():
            turn_map = by_turn.setdefault(turn, {})
            for role, answer in by_role.items():
                turn_map.setdefault(role, {})[key] = answer
    merged: dict[str, dict[str, Answer]] = {}
    for turn in sorted(by_turn):
        for role, items in by_turn[turn].items():
            merged.setdefault(role, {}).update(items)
    return merged


def _resolve_prompts(
    prompts: Sequence[HumanPrompt],
    approvals: Sequence[MatterApprovalPrompt],
    ledger: HumanLedger,
) -> RoundPrompts:
    """Pair role prompts and matter approvals against the three-table `ledger`."""
    question_map = {
        (rec.role, rec.at, rec.question): rec.answer for rec in ledger.questions
    }
    concern_map = {
        (rec.at, claim.role, claim.question): rec.answer
        for rec in ledger.code_concerns
        for claim in rec.asked
    }
    asks: list[AnsweredAsk] = []
    for prompt in prompts:
        if isinstance(prompt, RoleQuestion):
            asks.append(
                AnsweredAsk(
                    prompt.role,
                    prompt.at,
                    prompt.question,
                    question_map.get((prompt.role, prompt.at, prompt.question), ""),
                    code_concern=False,
                )
            )
        elif isinstance(prompt, CodeConcernPrompt):
            for claim in prompt.asked:
                asks.append(
                    AnsweredAsk(
                        claim.role,
                        prompt.at,
                        claim.question,
                        concern_map.get((prompt.at, claim.role, claim.question), ""),
                        code_concern=True,
                    )
                )
    pending, settled, declined_pairs, declined = partition_matter_approvals(
        approvals, ledger
    )
    return RoundPrompts(
        prompts=tuple([*prompts, *approvals]),
        asks=tuple(asks),
        approvals=tuple(pending),
        settled_approvals=tuple(settled),
        declined=tuple(declined),
        declined_approvals=tuple(declined_pairs),
    )


def resolve_round_prompts(
    source: PromptSource,
    ledger: HumanLedger = EMPTY_LEDGER,
) -> RoundPrompts:
    """Resolve prompts from one mutually exclusive `PromptSource` against `ledger`.

    `TurnAnswersSource` reads strictly `source.given` and never inspects
    `source.proof`, keeping mark-stage prompts and settled approvals isolated
    from turn-round human resolution.
    """
    if isinstance(source, (StageCopiesSource, EditCopiesSource)):
        questions, concerns, approvals = _scan_copies(source.copies)
        return _resolve_prompts(_group_prompts(questions, concerns), approvals, ledger)
    if isinstance(source, TurnAnswersSource):
        questions, concerns = _raw_prompts_in_answers(source.given)
        return _resolve_prompts(_group_prompts(questions, concerns), (), ledger)
    copy_questions, copy_concerns, approvals = _scan_copies(source.proof.edit_copies)
    turn_questions, turn_concerns = _raw_prompts_in_answers(
        _proof_turn_answers(source.proof)
    )
    return _resolve_prompts(
        _group_prompts(
            [*copy_questions, *turn_questions], [*copy_concerns, *turn_concerns]
        ),
        approvals,
        ledger,
    )


def _blank_keys(table: Mapping[str, object], keys: Sequence[str]) -> list[str]:
    return [
        key
        for key in keys
        if not isinstance(table.get(key), str) or not str(table.get(key)).strip()
    ]


def _unknown_keys(table: Mapping[str, object], allowed: frozenset[str]) -> list[str]:
    return sorted(str(key) for key in table if key not in allowed)


def _read_questions(rows: object, where: str) -> tuple[list[QuestionRecord], list[str]]:
    if not isinstance(rows, list):
        return [], [f"{where}: `question` must be an array of tables, [[question]]"]
    out: list[QuestionRecord] = []
    problems: list[str] = []
    first: dict[tuple[str, str, str], int] = {}
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            problems.append(f"{where}: question {i} is not a table")
            continue
        checked: dict = row
        extra = _unknown_keys(checked, _QUESTION_KEYS)
        if extra:
            problems.append(
                f"{where}: question {i} has unknown key(s): {', '.join(extra)}"
            )
            continue
        missing = _blank_keys(checked, ("role", "at", "question", "answer"))
        if missing:
            problems.append(f"{where}: question {i} needs {', '.join(missing)}")
            continue
        record = QuestionRecord(
            str(checked["role"]),
            str(checked["at"]),
            str(checked["question"]),
            str(checked["answer"]),
        )
        key = (record.role, record.at, record.question)
        if key in first:
            problems.append(
                f"{where}: question {i} answers {record.role} at {record.at}"
                f" {record.question!r}, which question {first[key]} already answers"
            )
            continue
        first[key] = i
        out.append(record)
    return out, problems


def _read_concern_claims(
    raw_asked: list, where: str, index: int
) -> tuple[list[ConcernClaim], list[str]]:
    claims: list[ConcernClaim] = []
    problems: list[str] = []
    local_seen: set[ConcernClaim] = set()
    for j, raw_claim in enumerate(raw_asked, 1):
        if not isinstance(raw_claim, dict):
            problems.append(f"{where}: code_concern {index} asked[{j}] must be a table")
            continue
        claim_dict: dict = raw_claim
        claim_extra = _unknown_keys(claim_dict, _CLAIM_KEYS)
        if claim_extra:
            problems.append(
                f"{where}: code_concern {index} asked[{j}] has unknown key(s):"
                f" {', '.join(claim_extra)}"
            )
            continue
        claim_missing = _blank_keys(claim_dict, ("role", "question"))
        if claim_missing:
            problems.append(
                f"{where}: code_concern {index} asked[{j}] needs"
                f" {', '.join(claim_missing)}"
            )
            continue
        claim = ConcernClaim(str(claim_dict["role"]), str(claim_dict["question"]))
        if claim in local_seen:
            problems.append(
                f"{where}: code_concern {index} lists {claim.role} {claim.question!r}"
                " more than once"
            )
            continue
        local_seen.add(claim)
        claims.append(claim)
    return claims, problems


def _read_code_concerns(
    rows: object, where: str
) -> tuple[list[CodeConcernRecord], list[str]]:
    if not isinstance(rows, list):
        return [], [
            f"{where}: `code_concern` must be an array of tables, [[code_concern]]"
        ]
    out: list[CodeConcernRecord] = []
    problems: list[str] = []
    seen_claims: dict[tuple[str, str, str], int] = {}
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            problems.append(f"{where}: code_concern {i} is not a table")
            continue
        checked: dict = row
        extra = _unknown_keys(checked, _CONCERN_KEYS)
        if extra:
            problems.append(
                f"{where}: code_concern {i} has unknown key(s): {', '.join(extra)}"
            )
            continue
        missing = _blank_keys(checked, ("at", "answer"))
        raw_asked = checked.get("asked")
        if missing:
            problems.append(f"{where}: code_concern {i} needs {', '.join(missing)}")
            continue
        if not isinstance(raw_asked, list) or not raw_asked:
            problems.append(
                f"{where}: code_concern {i} needs non-empty `asked` table list"
            )
            continue
        claims, claim_problems = _read_concern_claims(raw_asked, where, i)
        if claim_problems:
            problems.extend(claim_problems)
            continue
        at = str(checked["at"])
        duplicate = False
        for claim in claims:
            claim_key = (at, claim.role, claim.question)
            if claim_key in seen_claims:
                problems.append(
                    f"{where}: code_concern {i} claims {claim.role} at {at}"
                    f" {claim.question!r}, already answered by code_concern"
                    f" {seen_claims[claim_key]}"
                )
                duplicate = True
        if duplicate:
            continue
        for claim in claims:
            seen_claims[(at, claim.role, claim.question)] = i
        out.append(CodeConcernRecord(at, tuple(claims), str(checked["answer"])))
    return out, problems


def _is_hex_digest(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 12
        and all(ch in _HEX_DIGEST for ch in value)
    )


def _read_matter_approvals(
    rows: object, where: str
) -> tuple[list[MatterDecision], list[str]]:
    if not isinstance(rows, list):
        return [], [
            f"{where}: `matter_approval` must be an array of tables,"
            " [[matter_approval]]"
        ]
    out: list[MatterDecision] = []
    problems: list[str] = []
    first: dict[tuple[str, str, str, str], int] = {}
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            problems.append(f"{where}: matter_approval {i} is not a table")
            continue
        checked: dict = row
        extra = _unknown_keys(checked, _MATTER_KEYS)
        if extra:
            problems.append(
                f"{where}: matter_approval {i} has unknown key(s): {', '.join(extra)}"
            )
            continue
        missing = _blank_keys(checked, ("role", "at", "action"))
        if missing:
            problems.append(f"{where}: matter_approval {i} needs {', '.join(missing)}")
            continue
        if not _is_hex_digest(checked.get("digest")):
            problems.append(
                f"{where}: matter_approval {i} needs a 12-hex lowercase `digest`"
            )
            continue
        approved = checked.get("approved")
        if not isinstance(approved, bool):
            problems.append(f"{where}: matter_approval {i} needs boolean `approved`")
            continue
        raw_note = checked.get("note", "")
        if not isinstance(raw_note, str):
            problems.append(f"{where}: matter_approval {i} `note` must be a string")
            continue
        record = MatterDecision(
            str(checked["role"]),
            str(checked["at"]),
            str(checked["action"]),
            str(checked["digest"]),
            approved,
            raw_note,
        )
        key = (record.role, record.at, record.action, record.digest)
        if key in first:
            problems.append(
                f"{where}: matter_approval {i} decides {record.role} at {record.at}"
                f" {record.action!r} [{record.digest}], already decided by"
                f" matter_approval {first[key]}"
            )
            continue
        first[key] = i
        out.append(record)
    return out, problems


def read_human_ledger(text: str, where: str) -> tuple[HumanLedger, list[str]]:
    """Parse `human.toml` strictly as the three-table `HumanLedger`.

    Rejects legacy `[[answer]]` / `[[answers]]` tables, unknown top-level keys,
    empty files, unknown row keys, and duplicate claim bindings.
    """
    try:
        doc = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return HumanLedger(), [f"{where}: not TOML -- {exc}"]
    if not doc:
        return HumanLedger(), [
            f"{where}: holds no [[question]], [[code_concern]], or"
            " [[matter_approval]] table"
        ]
    problems: list[str] = []
    for key in doc:
        if key in _LEGACY_TABLES:
            problems.append(
                f"{where}: legacy [[{key}]] table is not supported; use"
                " [[question]], [[code_concern]], or [[matter_approval]]"
            )
        elif key not in PROMPT_KINDS:
            problems.append(f"{where}: unknown top-level key {key!r}")
    if problems:
        return HumanLedger(), problems

    questions: list[QuestionRecord] = []
    concerns: list[CodeConcernRecord] = []
    approvals: list[MatterDecision] = []
    if "question" in doc:
        questions, q_problems = _read_questions(doc["question"], where)
        problems.extend(q_problems)
    if "code_concern" in doc:
        concerns, c_problems = _read_code_concerns(doc["code_concern"], where)
        problems.extend(c_problems)
    if "matter_approval" in doc:
        approvals, m_problems = _read_matter_approvals(doc["matter_approval"], where)
        problems.extend(m_problems)
    return HumanLedger(tuple(questions), tuple(concerns), tuple(approvals)), problems


def kind_of_prompt(prompt: HumanPrompt) -> str:
    """The `human.toml` table name matching `prompt`."""
    if isinstance(prompt, RoleQuestion):
        return "question"
    if isinstance(prompt, CodeConcernPrompt):
        return "code_concern"
    return "matter_approval"


def _format_ask_section(role: str, at: str, kind: str, question: str, ans: str) -> str:
    return "\n".join(
        (
            f"role: {role}",
            f"at: {at}",
            f"kind: {kind}",
            f"question: {question}",
            f"answer: {ans or '(unanswered)'}",
        )
    )


def format_prompts(resolved: RoundPrompts) -> str:
    """Render discovered prompts alongside any matching decision from the ledger."""
    if not resolved.prompts:
        return "no pending human questions"
    answers = {
        (a.code_concern, a.role, a.at, a.question): a.answer for a in resolved.asks
    }
    settled_map = {
        (p.role, p.at, p.action, p.digest): d for p, d in resolved.settled_approvals
    }
    declined_map = {
        (p.role, p.at, p.action, p.digest): d for p, d in resolved.declined_approvals
    }
    sections: list[str] = []
    for prompt in resolved.prompts:
        if isinstance(prompt, RoleQuestion):
            ans = answers.get((False, prompt.role, prompt.at, prompt.question), "")
            sections.append(
                _format_ask_section(
                    prompt.role, prompt.at, "question", prompt.question, ans
                )
            )
        elif isinstance(prompt, CodeConcernPrompt):
            for claim in prompt.asked:
                ans = answers.get((True, claim.role, prompt.at, claim.question), "")
                sections.append(
                    _format_ask_section(
                        claim.role, prompt.at, "code_concern", claim.question, ans
                    )
                )
        else:
            key = (prompt.role, prompt.at, prompt.action, prompt.digest)
            decision = settled_map.get(key)
            status = "approved"
            if decision is None:
                decision = declined_map.get(key)
                status = "declined" if decision is not None else "pending"
            lines = [
                f"role: {prompt.role}",
                f"at: {prompt.at}",
                "kind: matter_approval",
                f"action: {prompt.action}",
                f"digest: {prompt.digest}",
                f"reason: {prompt.reason}",
                f"status: {status}",
            ]
            if decision is not None and decision.note:
                lines.append(f"note: {decision.note}")
            sections.append("\n".join(lines))
    return "\n\n".join(sections)


def _match_question_filter(
    prompt: HumanPrompt, question: str, *, exact: bool
) -> HumanPrompt | None:
    if isinstance(prompt, RoleQuestion):
        matched = prompt.question == question if exact else question in prompt.question
        return prompt if matched else None
    if isinstance(prompt, CodeConcernPrompt):
        claims = tuple(
            c
            for c in prompt.asked
            if (c.question == question if exact else question in c.question)
        )
        return CodeConcernPrompt(prompt.at, claims) if claims else None
    rendered = f"{prompt.action} [{prompt.digest}]: {prompt.reason}"
    if exact:
        matched = prompt.reason == question or rendered == question
    else:
        matched = question in rendered
    return prompt if matched else None


def _filter_by_kind_and_role(
    prompt: HumanPrompt, *, role: str | None, kind: str | None
) -> HumanPrompt | None:
    if kind is not None and kind_of_prompt(prompt) != kind:
        return None
    if isinstance(prompt, CodeConcernPrompt):
        claims = (
            tuple(c for c in prompt.asked if c.role == role)
            if role is not None
            else prompt.asked
        )
        return CodeConcernPrompt(prompt.at, claims) if claims else None
    if role is not None and prompt.role != role:
        return None
    return prompt


def match_prompt(
    prompts: Sequence[HumanPrompt],
    *,
    at: str,
    role: str | None = None,
    question: str | None = None,
    kind: str | None = None,
) -> tuple[HumanPrompt | None, str]:
    """Select the one prompt at `at` matching the optional filters, or refuse."""
    candidates: list[HumanPrompt] = []
    for prompt in prompts:
        if prompt.at != at:
            continue
        narrowed = _filter_by_kind_and_role(prompt, role=role, kind=kind)
        if narrowed is not None:
            candidates.append(narrowed)
    if question is not None:
        exact = [
            m
            for prompt in candidates
            if (m := _match_question_filter(prompt, question, exact=True)) is not None
        ]
        matches = (
            exact
            if exact
            else [
                m
                for prompt in candidates
                if (m := _match_question_filter(prompt, question, exact=False))
                is not None
            ]
        )
    else:
        matches = candidates
    if not matches:
        available = ", ".join(sorted({p.at for p in prompts})) or "none"
        filters = [f"at {at}"]
        if kind is not None:
            filters.append(f"kind {kind}")
        if role is not None:
            filters.append(f"role {role}")
        if question is not None:
            filters.append(f"question matching {question!r}")
        return (
            None,
            f"no human prompt matched {', '.join(filters)}"
            f" -- available at: {available}",
        )
    if len(matches) == 1:
        return matches[0], ""
    lines: list[str] = []
    for prompt in matches:
        label = kind_of_prompt(prompt)
        if isinstance(prompt, RoleQuestion):
            lines.append(f"  {prompt.role} ({label}): {prompt.question!r}")
        elif isinstance(prompt, CodeConcernPrompt):
            roles = ", ".join(c.role for c in prompt.asked)
            lines.append(f"  {roles} ({label}): {len(prompt.asked)} claim(s)")
        else:
            lines.append(
                f"  {prompt.role} ({label}): {prompt.action} [{prompt.digest}]"
            )
    return (
        None,
        f"multiple human prompts match {at}; pass --kind, --role, or --question:\n"
        + "\n".join(lines),
    )


def _upsert_by_key(existing: Sequence, entry, key_fn) -> tuple:
    target = key_fn(entry)
    out = []
    placed = False
    for one in existing:
        if key_fn(one) == target:
            out.append(entry)
            placed = True
        else:
            out.append(one)
    if not placed:
        out.append(entry)
    return tuple(out)


def upsert_ledger(ledger: HumanLedger, prompt: HumanPrompt, answer: str) -> HumanLedger:
    """Record or replace `prompt`'s decision inside its matching table only."""
    if isinstance(prompt, RoleQuestion):
        entry = QuestionRecord(prompt.role, prompt.at, prompt.question, answer)
        return ledger._replace(
            questions=_upsert_by_key(
                ledger.questions, entry, lambda r: (r.role, r.at, r.question)
            )
        )

    if isinstance(prompt, CodeConcernPrompt):
        ordered_claims = tuple(sorted(set(prompt.asked)))
        claim_set = set(ordered_claims)
        new_rec = CodeConcernRecord(prompt.at, ordered_claims, answer)
        concerns: list[CodeConcernRecord] = []
        placed = False
        for one in ledger.code_concerns:
            if one.at != prompt.at:
                concerns.append(one)
                continue
            remaining = tuple(c for c in one.asked if c not in claim_set)
            if not remaining:
                if not placed:
                    concerns.append(new_rec)
                    placed = True
            else:
                concerns.append(one._replace(asked=remaining))
        if not placed:
            concerns.append(new_rec)
        return ledger._replace(code_concerns=tuple(concerns))

    decision = MatterDecision(
        prompt.role,
        prompt.at,
        prompt.action,
        prompt.digest,
        is_affirmative(answer),
        answer,
    )
    return ledger._replace(
        matter_approvals=_upsert_by_key(
            ledger.matter_approvals,
            decision,
            lambda r: (r.role, r.at, r.action, r.digest),
        )
    )


def _toml_string(value: str) -> str:
    """Quote `value` as a TOML basic string."""
    parts: list[str] = []
    for ch in value:
        escaped = _TOML_ESCAPES.get(ch)
        if escaped is not None:
            parts.append(escaped)
        elif ord(ch) < 0x20 or ord(ch) == 0x7F:
            parts.append(f"\\u{ord(ch):04x}")
        else:
            parts.append(ch)
    return '"' + "".join(parts) + '"'


def format_human_ledger(
    ledger: HumanLedger, where: str
) -> tuple[str | None, list[str]]:
    """Serialize `ledger` as three-table TOML and verify round-trip fidelity."""
    sections: list[str] = []
    for q in ledger.questions:
        sections.append(
            "\n".join(
                (
                    "[[question]]",
                    f"role = {_toml_string(q.role)}",
                    f"at = {_toml_string(q.at)}",
                    f"question = {_toml_string(q.question)}",
                    f"answer = {_toml_string(q.answer)}",
                )
            )
        )
    for c in ledger.code_concerns:
        asked_lines = [
            "    { role = "
            + _toml_string(claim.role)
            + ", question = "
            + _toml_string(claim.question)
            + " },"
            for claim in c.asked
        ]
        sections.append(
            "\n".join(
                (
                    "[[code_concern]]",
                    f"at = {_toml_string(c.at)}",
                    f"answer = {_toml_string(c.answer)}",
                    "asked = [",
                    *asked_lines,
                    "]",
                )
            )
        )
    for m in ledger.matter_approvals:
        lines = [
            "[[matter_approval]]",
            f"role = {_toml_string(m.role)}",
            f"at = {_toml_string(m.at)}",
            f"action = {_toml_string(m.action)}",
            f"digest = {_toml_string(m.digest)}",
            f"approved = {'true' if m.approved else 'false'}",
        ]
        if m.note:
            lines.append(f"note = {_toml_string(m.note)}")
        sections.append("\n".join(lines))
    if not sections:
        return "", []
    text = "\n\n".join(sections) + "\n"
    parsed, problems = read_human_ledger(text, where)
    if problems:
        return None, problems
    if parsed != ledger:
        return None, [f"{where}: serialized TOML did not round-trip"]
    return text, []
