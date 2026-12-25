"""Human questions: found before a fold, and the human's answers read back.

A `human-review-necessary` query -- filed as a mark, or given as an answer in a turn
-- is asked of the human before the fold runs, and the human's answer goes back to the
role that asked, which replaces its query with a real mark or answer. The answers are
one TOML file, one `[[answer]]` table per query, naming the role that asked; a query
whose `settles` reads `code concern` is answered once for its place across the roles
that raised it.

    [[answer]]
    role = "block-context"
    at = "m.py@b1"              # a place, or a move: "m.py@b1 -> m.py@b5"
    question = "..."
    answer = "..."

A query is found by what its row makes of it -- the stance a mark takes, the
effect an answer has -- so no row is named here.

`corrections_to_matter` asks a second kind of question: every proposed mark that
changes the file's own matter, an `f` place, or moves text into one, is put to the
human for approval before the fold, bound to the proposed text and cleared only on an
affirmative answer. `corrections_in_answers` asks it of a turn's rewriting answers,
and `corrections_in_rulings` of the chief's recasts.
"""

import tomllib
from typing import NamedTuple

from comment_review.desk.answers.table import asks_human
from comment_review.desk.collator import Problem
from comment_review.desk.marks.table import INSTRUCTIONS, Stance
from comment_review.desk.proof.answer import Answer, QueryAnswer, Rewrite
from comment_review.desk.proof.disposition import CHIEF, Disposition, RecastRuling
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.desk.proof.mark import Amendment, QueryMark, Touch
from comment_review.machine.repo import sha_of
from comment_review.reading.addresser import COVERS, cue_of


class HumanQuery(NamedTuple):
    """One question a role put to the human, and where it put it."""

    role: str
    at: str
    question: str
    code_concern: bool = False


class HumanAnswer(NamedTuple):
    """One section of the answers file: the human's answer to one role's question."""

    role: str
    at: str
    question: str
    answer: str


#: The keys every `[[answer]]` carries, each a string holding more than whitespace.
FIELDS = ("role", "at", "question", "answer")

#: What `claim.settles` reads on a human-review query that raises a code concern.
CODE_CONCERN = "code concern"

#: The human answers that approve a proposed change to the file's matter.
AFFIRMATIVE = frozenset({"yes", "y", "approve", "approved", "accept", "accepted", "ok"})

_MATTER_PREFIX = "approve this "
_MATTER_CLAUSE = " to the file's matter: "


def _is_code_concern(settles: str) -> bool:
    """Whether a human-review query's `settles` names a code concern."""
    return settles.strip().lower() == CODE_CONCERN


def queries_in_copies(copies: list[EditCopy]) -> list[HumanQuery]:
    """Every human question the roles filed as a mark, in copy and sheet order."""
    return [
        HumanQuery(
            copy.role,
            mark.address,
            mark.reason,
            isinstance(mark, QueryMark) and _is_code_concern(mark.settles),
        )
        for copy in copies
        for sheet in copy.sheets
        for mark in sheet.marks
        if INSTRUCTIONS[mark.instruction].pairs(mark) is Stance.UNSETTLABLE
    ]


def _in_matter(address: str) -> bool:
    """Whether `address` names an `f` place, the file's own matter."""
    addr = cue_of(address)
    return bool(addr.cue) and addr.series == COVERS


def corrections_to_matter(
    copies: list[EditCopy], human: tuple[HumanAnswer, ...]
) -> tuple[list[HumanQuery], list[Problem]]:
    """Every mark that writes an `f` place: pending approvals and declined refusals.

    Each correction to the file's matter is put to the human on its own before the
    fold, carrying a digest of the proposed text so an edit to the text, the reason
    or a move's destination asks a fresh question. An affirmative answer approves
    the mark; any other answer refuses it until the role withdraws the change. A
    query is asked by `queries_in_copies`.
    """
    out: list[HumanQuery] = []
    for copy in copies:
        for sheet in copy.sheets:
            for mark in sheet.marks:
                row = INSTRUCTIONS[mark.instruction]
                if row.pairs(mark) is not Stance.PROPOSES:
                    continue
                places = row.places(mark)
                if not any(_in_matter(where) for where, _ in places):
                    continue
                destinations = [
                    where for where, touch in places if touch is Touch.DESTINATION
                ]
                to = "".join(f" -> {where}" for where in destinations)
                name = f"{mark.instruction}{to}"
                change = mark.change if isinstance(mark, Amendment) else ""
                if destinations:
                    text = f"{change}\0{mark.raw_text}"
                elif row.carries_raw_text:
                    text = mark.raw_text
                else:
                    text = change
                out.append(_approval(copy.role, mark.address, name, mark.reason, text))
    return _unapproved(out, human)


def corrections_in_answers(
    given: dict[str, dict[str, Answer]], human: tuple[HumanAnswer, ...]
) -> tuple[list[HumanQuery], list[Problem]]:
    """Every turn answer that rewrites an `f` place: pending approvals and refusals.

    A change to the file's matter is put to the human wherever it is made, so an
    answer that owes a `change` at an `f` place asks as a mark there does. A
    placement answer is keyed by its move and owes no change; a move into an `f`
    place asked when it was marked.

    Args:
        given: role -> slot key -> answer, as `queries_in_answers` takes them.
        human: the human's answers; an affirmative match approves a query and
            any other match refuses the unwithdrawn change.
    """
    out = []
    for role in sorted(given):
        for at, answer in sorted(given[role].items()):
            if isinstance(answer, Rewrite) and _in_matter(at):
                out.append(
                    _approval(role, at, answer.name, answer.reason, answer.change)
                )
    return _unapproved(out, human)


def corrections_in_rulings(
    rulings: list[Disposition], human: tuple[HumanAnswer, ...]
) -> tuple[list[HumanQuery], list[Problem]]:
    """Every chief's `recast` of an `f` place: pending approvals and refusals.

    A `taken_in` sets a role's text, or keeps the original; a role's text at
    an `f` place asked when the role proposed it.
    """
    out = [
        _approval(CHIEF, ruling.address, ruling.name, ruling.reason, ruling.prose)
        for ruling in rulings
        if isinstance(ruling, RecastRuling) and _in_matter(ruling.address)
    ]
    return _unapproved(out, human)


def _approval(role: str, at: str, name: str, reason: str, text: str) -> HumanQuery:
    """The question that puts one change to the file's matter to the human."""
    digest = sha_of(text)[:12]
    question = f"{_MATTER_PREFIX}{name} [{digest}]{_MATTER_CLAUSE}{reason}"
    return HumanQuery(role, at, question)


def _is_matter_approval(question: str) -> bool:
    """Whether `question` asks the human to approve a change to the file's matter."""
    return question.startswith(_MATTER_PREFIX) and _MATTER_CLAUSE in question


def _is_affirmative(answer: str) -> bool:
    """Whether `answer` approves a change to the file's matter."""
    return answer.strip().rstrip(".!").strip().lower() in AFFIRMATIVE


def _unapproved(
    queries: list[HumanQuery], human: tuple[HumanAnswer, ...]
) -> tuple[list[HumanQuery], list[Problem]]:
    """Partition matter approvals into unanswered queries and declined refusals."""
    given = {(one.role, one.at, one.question): one for one in human}
    pending: list[HumanQuery] = []
    declined: list[Problem] = []
    for q in queries:
        ans = given.get((q.role, q.at, q.question))
        if ans is None:
            pending.append(q)
        elif not _is_affirmative(ans.answer):
            declined.append(
                Problem(
                    q.role,
                    q.at,
                    f"the human declined this matter change ({ans.answer!r})"
                    " -- withdraw it",
                )
            )
    return pending, declined


def queries_in_answers(given: dict[str, dict[str, Answer]]) -> list[HumanQuery]:
    """Every human question the roles gave as an answer in a turn.

    Args:
        given: role -> slot key -> answer, as `flows.bus._on_answers` holds
            them; a slot key is a place's address or a move's key.

    Returns:
        The questions, by role and then slot key, so two runs name them in
        one order.
    """
    out = []
    for role in sorted(given):
        for at, answer in sorted(given[role].items()):
            if asks_human(answer):
                out.append(
                    HumanQuery(
                        role,
                        at,
                        answer.reason,
                        isinstance(answer, QueryAnswer)
                        and _is_code_concern(answer.settles),
                    )
                )
    return out


def read_answers(text: str, where: str) -> tuple[list[HumanAnswer], list[str]]:
    """The human's answers file, read, or one problem per reason it will not read.

    Args:
        text: the file's text.
        where: how to name the file in a problem.

    Returns:
        `(the answers, [])`, or `([], problems)` where the file is not TOML,
        holds no `answer`, or `answer` is not an array of tables, or `(the good
        ones, problems)` where some sections are not tables, lack a non-blank
        string field, or answer a role, place and question an earlier section
        already answers -- the file does not say which of the two stands, so
        the later one is refused.
    """
    try:
        doc = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return [], [f"{where}: not TOML -- {exc}"]
    # A misspelt table, `[[answers]]`, would otherwise read as no answers at all.
    if "answer" not in doc:
        return [], [f"{where}: holds no [[answer]] table"]
    rows = doc["answer"]
    if not isinstance(rows, list):
        return [], [f"{where}: `answer` must be an array of tables, [[answer]]"]
    out: list[HumanAnswer] = []
    problems: list[str] = []
    first: dict[tuple[str, str, str], int] = {}
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            problems.append(f"{where}: answer {i} is not a table")
            continue
        checked: dict = row
        missing = [
            key
            for key in FIELDS
            if not isinstance(checked.get(key), str)
            or not str(checked.get(key)).strip()
        ]
        if missing:
            problems.append(f"{where}: answer {i} needs {', '.join(missing)}")
            continue
        answer = HumanAnswer(*(str(checked.get(key)) for key in FIELDS))
        key = (answer.role, answer.at, answer.question)
        if key in first:
            problems.append(
                f"{where}: answer {i} answers {answer.role} at {answer.at}"
                f" {answer.question!r}, which answer {first[key]} already answers"
            )
            continue
        first[key] = i
        out.append(answer)
    return out, problems


def _code_concern_answer(
    query: HumanQuery,
    candidates: list[HumanAnswer],
    concern_questions: set[str],
) -> HumanAnswer | None:
    """The human's answer to a code concern at `query.at`, matched by place."""
    for one in candidates:
        if one.question == query.question:
            return one
    for one in candidates:
        if one.question in concern_questions:
            return one
    for one in reversed(candidates):
        if one.role == CHIEF:
            return one
    return None


def answered(
    queries: list[HumanQuery], answers: list[HumanAnswer]
) -> list[tuple[HumanQuery, HumanAnswer | None]]:
    """Each query with the human's answer to it, or None where there is none yet.

    An ordinary query matches the section whose role, `at` and question are its
    own, so an answer to an earlier question at the same place does not answer
    a new one. A code concern matches by `at` across roles when no exact match
    exists: excluding matter approvals and sections claimed by live ordinary
    queries in `queries`, it prefers a section naming the query's own question,
    then a sibling code concern's question there, and otherwise a `copy-chief`
    section at `at`. A section for a question none of `queries` asks is left
    alone -- it is the record of a question already worked through.
    `read_answers` refuses two sections for one role, place and question, so
    each key here has one.
    """
    by = {(one.role, one.at, one.question): one for one in answers}
    non_concern_keys = {
        (q.role, q.at, q.question) for q in queries if not q.code_concern
    }
    concerns_at: dict[str, set[str]] = {}
    for q in queries:
        if q.code_concern:
            concerns_at.setdefault(q.at, set()).add(q.question)
    by_at: dict[str, list[HumanAnswer]] = {}
    if concerns_at:
        for one in answers:
            if (
                not _is_matter_approval(one.question)
                and (one.role, one.at, one.question) not in non_concern_keys
            ):
                by_at.setdefault(one.at, []).append(one)
    out: list[tuple[HumanQuery, HumanAnswer | None]] = []
    for query in queries:
        exact = by.get((query.role, query.at, query.question))
        if exact is not None or not query.code_concern:
            out.append((query, exact))
        else:
            out.append(
                (
                    query,
                    _code_concern_answer(
                        query,
                        by_at.get(query.at, []),
                        concerns_at.get(query.at, set()),
                    ),
                )
            )
    return out
