"""Typed containers for freeform reviewer reports and stage decision records.

`FreeformReport` holds a single dispatched actor's swept line numbers and
line-addressed findings (`REL:LINE`) for freeform files in a stage.
`FreeformDecisions` holds a stage's decided non-query freeform findings,
serialized as `{"stage": "<stage>", "decisions": [...]}`.
"""

from dataclasses import dataclass

from comment_review.desk.collator import address_path_escapes, cite_address, cite_at
from comment_review.desk.marks.table import (
    FREEFORM_DECISION_INSTRUCTIONS,
    FREEFORM_INSTRUCTIONS,
    FREEFORM_QUERY_INSTRUCTION,
)
from comment_review.desk.proof.mark import QUERY_SHAPES, a_type, filled, read_text
from comment_review.desk.proof.source import Source as EvidenceSource
from comment_review.desk.proof.source import checked
from comment_review.desk.proof.source import problems as source_entry_problems
from comment_review.desk.proof.wire import surrogate_problems, unknown_field_problems
from comment_review.desk.stages import COPY_ACTORS, STAGE_ACTORS
from comment_review.reading.addresser import holds_carriage_return

_QUERY_FIELDS = ("shape", "attempted", "settles")


def parse_freeform_at(value: str) -> tuple[str, int] | None:
    """Split a repo-relative posix `REL:LINE` locator, or return None."""
    if not value or holds_carriage_return(value) or value != value.strip():
        return None
    parsed = cite_at(value)
    if parsed is None:
        return None
    rel, lineno = parsed
    if "\\" in rel or address_path_escapes(rel):
        return None
    return rel, lineno


def _read_rel_path(where: str, data: dict, key: str = "path") -> tuple[str, list[str]]:
    """Read a required non-escaping repo-relative posix path string from `data`."""
    raw = data.get(key)
    if not isinstance(raw, str) or not filled(raw):
        return "", [f"{where}: `{key}` must be a non-empty path string"]
    if holds_carriage_return(raw):
        return "", [f"{where}: `{key}` {raw!r} holds a carriage return"]
    if raw != raw.strip() or "\\" in raw or address_path_escapes(raw):
        return "", [f"{where}: `{key}` {raw!r} is not a repo-relative posix path"]
    return raw, surrogate_problems(where, ((key, raw),))


def _moved_to_problem(where: str, value: str) -> str:
    """Return a problem when non-empty `moved_to` is not a safe target locator."""
    if not value:
        return ""
    if holds_carriage_return(value) or value != value.strip() or "\\" in value:
        return f"{where}: `moved_to` {value!r} is not a valid destination locator"
    if parse_freeform_at(value) is not None:
        return ""
    addr = cite_address(value)
    if addr is not None and not address_path_escapes(addr[0]):
        return ""
    if "@" not in value and ":" not in value and not address_path_escapes(value):
        return ""
    return f"{where}: `moved_to` {value!r} is not `REL`, `REL:LINE`, or `path@cue`"


def _read_sources(
    where: str, data: dict
) -> tuple[tuple[EvidenceSource, ...], list[str]]:
    """Require plural `sources` list and explicitly reject singular `source`."""
    problems: list[str] = []
    if "source" in data:
        problems.append(f"{where}: singular `source` is rejected; use plural `sources`")
    if "sources" not in data:
        problems.append(f"{where}: missing required `sources` list")
        return (), problems
    raw = data["sources"]
    if not isinstance(raw, list):
        problems.append(f"{where}: `sources` must be a list, not {a_type(raw)}")
        return (), problems
    listed = tuple(raw)
    entry_errors = source_entry_problems(where, listed)
    problems += entry_errors
    return (checked(listed) if not entry_errors else ()), problems


def _read_optional_str(where: str, data: dict, key: str) -> tuple[str, list[str]]:
    """Read an optional string field defaulting to empty string."""
    value, problems = read_text(where, key, data.get(key))
    if problems:
        return "", problems
    return value, surrogate_problems(where, ((key, value),))


def _read_required_str(where: str, data: dict, key: str) -> tuple[str, list[str]]:
    """Read a required non-empty string field."""
    raw = data.get(key)
    if not isinstance(raw, str) or not filled(raw):
        return "", [f"{where}: `{key}` must be a non-empty string"]
    return raw, surrogate_problems(where, ((key, raw),))


def _read_stage(where: str, data: dict) -> tuple[str, list[str]]:
    stage, problems = _read_required_str(where, data, "stage")
    if stage and holds_carriage_return(stage):
        problems.append(f"{where}: `stage` {stage!r} holds a carriage return")
    return stage, problems


def _read_common_finding_fields(
    where: str,
    data: dict,
    *,
    label: str,
    allowed_fields: tuple[str, ...],
    allowed_instructions: tuple[str, ...],
) -> tuple[
    str,
    tuple[str, int] | None,
    str,
    str,
    tuple[EvidenceSource, ...],
    str,
    list[str],
]:
    """Validate fields shared by `FreeformFinding` and `DecidedFreeformFinding`."""
    sources, problems = _read_sources(where, data)
    problems += unknown_field_problems(
        where,
        label,
        {k: v for k, v in data.items() if k != "source"},
        allowed_fields,
    )
    at, why = _read_required_str(where, data, "at")
    problems += why
    locator = parse_freeform_at(at) if at else None
    if at and locator is None:
        problems.append(f"{where}: `at` {at!r} is not a repo-relative `REL:LINE`")
    instruction, why = _read_required_str(where, data, "instruction")
    problems += why
    if instruction and instruction not in allowed_instructions:
        problems.append(
            f"{where}: `instruction` {instruction!r} is not one of "
            + ", ".join(allowed_instructions)
        )
    reason, why = _read_required_str(where, data, "reason")
    problems += why
    moved_to, why = _read_optional_str(where, data, "moved_to")
    problems += why
    moved_why = _moved_to_problem(where, moved_to)
    if moved_why:
        problems.append(moved_why)
    return at, locator, instruction, reason, sources, moved_to, problems


@dataclass(frozen=True)
class FreeformFinding:
    """One line-addressed freeform finding emitted by a dispatched stage actor."""

    at: str
    instruction: str
    reason: str
    sources: tuple[EvidenceSource, ...] = ()
    shape: str = ""
    attempted: str = ""
    settles: str = ""
    moved_to: str = ""

    FIELDS = (
        "at",
        "instruction",
        "reason",
        "sources",
        "shape",
        "attempted",
        "settles",
        "moved_to",
    )

    def serialize(self) -> dict:
        """Serialize this finding to its wire dict with plural `sources`."""
        wire: dict[str, object] = {
            "at": self.at,
            "instruction": self.instruction,
            "reason": self.reason,
            "sources": list(self.sources),
        }
        if self.instruction == FREEFORM_QUERY_INSTRUCTION:
            wire["shape"] = self.shape
            wire["attempted"] = self.attempted
            wire["settles"] = self.settles
        if self.moved_to:
            wire["moved_to"] = self.moved_to
        return wire

    @classmethod
    def deserialize(
        cls, where: str, entry: object
    ) -> "tuple[FreeformFinding | None, list[str]]":
        """Read and validate one `FreeformFinding` wire object."""
        if not isinstance(entry, dict):
            return None, [f"{where}: a freeform finding must be an object"]
        data: dict = entry
        at, _locator, instruction, reason, sources, moved_to, problems = (
            _read_common_finding_fields(
                where,
                data,
                label="freeform finding",
                allowed_fields=cls.FIELDS,
                allowed_instructions=FREEFORM_INSTRUCTIONS,
            )
        )
        qvals: dict[str, str] = {}
        for key in _QUERY_FIELDS:
            val, why = _read_optional_str(where, data, key)
            problems += why
            qvals[key] = val
        if instruction == FREEFORM_QUERY_INSTRUCTION:
            if qvals["shape"] not in QUERY_SHAPES:
                problems.append(
                    f"{where}: {FREEFORM_QUERY_INSTRUCTION} needs `shape` to be one of "
                    + ", ".join(QUERY_SHAPES)
                )
            for key in ("attempted", "settles"):
                if not filled(qvals[key]):
                    problems.append(
                        f"{where}: {FREEFORM_QUERY_INSTRUCTION} needs `{key}`"
                    )
        elif instruction in FREEFORM_INSTRUCTIONS:
            for key in _QUERY_FIELDS:
                if qvals[key]:
                    problems.append(f"{where}: {instruction} takes no `{key}`")
        if problems:
            return None, problems
        return (
            cls(
                at=at,
                instruction=instruction,
                reason=reason,
                sources=sources,
                shape=qvals["shape"],
                attempted=qvals["attempted"],
                settles=qvals["settles"],
                moved_to=moved_to,
            ),
            [],
        )


@dataclass(frozen=True)
class FreeformFile:
    """One freeform file's swept line numbers and line-addressed findings."""

    path: str
    swept: tuple[int, ...]
    findings: tuple[FreeformFinding, ...]

    FIELDS = ("path", "swept", "findings")

    def serialize(self) -> dict:
        """Serialize this file entry to its wire dict."""
        return {
            "path": self.path,
            "swept": list(self.swept),
            "findings": [finding.serialize() for finding in self.findings],
        }

    @classmethod
    def deserialize(
        cls, where: str, entry: object
    ) -> "tuple[FreeformFile | None, list[str]]":
        """Read and validate one `FreeformFile` wire object."""
        if not isinstance(entry, dict):
            return None, [f"{where}: a freeform file entry must be an object"]
        data: dict = entry
        problems = unknown_field_problems(where, "freeform file", data, cls.FIELDS)
        path, path_why = _read_rel_path(where, data)
        problems += path_why
        raw_swept = data.get("swept")
        swept_set: set[int] = set()
        if not isinstance(raw_swept, list):
            problems.append(f"{where}: `swept` must be a list of positive integers")
        else:
            for i, line_no in enumerate(raw_swept, 1):
                if type(line_no) is not int or line_no < 1:
                    problems.append(
                        f"{where}: `swept` entry {i} must be an integer >= 1"
                    )
                else:
                    swept_set.add(line_no)
        raw_findings = data.get("findings")
        findings: list[FreeformFinding] = []
        if not isinstance(raw_findings, list):
            problems.append(f"{where}: `findings` must be a list")
        else:
            for i, raw in enumerate(raw_findings, 1):
                parsed, why = FreeformFinding.deserialize(f"{where}: finding {i}", raw)
                if parsed is None:
                    problems += why
                    continue
                locator = parse_freeform_at(parsed.at)
                if path and locator is not None and locator[0] != path:
                    problems.append(
                        f"{where}: finding {i} names {parsed.at!r}, not under {path!r}"
                    )
                    continue
                findings.append(parsed)
        if problems:
            return None, problems
        return cls(
            path=path, swept=tuple(sorted(swept_set)), findings=tuple(findings)
        ), []


@dataclass(frozen=True)
class FreeformReport:
    """One dispatched actor's freeform findings report for one stage."""

    role: str
    stage: str
    files: tuple[FreeformFile, ...]

    FIELDS = ("role", "stage", "files")

    def serialize(self) -> dict:
        """Serialize this report to its wire dict."""
        return {
            "role": self.role,
            "stage": self.stage,
            "files": [entry.serialize() for entry in self.files],
        }

    @classmethod
    def deserialize(
        cls, where: str, entry: object
    ) -> "tuple[FreeformReport | None, list[str]]":
        """Read and validate one `FreeformReport` wire object."""
        if not isinstance(entry, dict):
            return None, [f"{where}: a freeform report must be an object"]
        data: dict = entry
        problems = unknown_field_problems(where, "freeform report", data, cls.FIELDS)
        role, why = _read_required_str(where, data, "role")
        problems += why
        if role and role not in STAGE_ACTORS:
            problems.append(
                f"{where}: `role` {role!r} is not one of "
                + ", ".join(str(actor) for actor in STAGE_ACTORS)
            )
        stage, why = _read_stage(where, data)
        problems += why
        raw_files = data.get("files")
        files: list[FreeformFile] = []
        seen_paths: set[str] = set()
        if not isinstance(raw_files, list):
            problems.append(f"{where}: `files` must be a list")
        else:
            for i, raw in enumerate(raw_files, 1):
                parsed, why = FreeformFile.deserialize(f"{where}: file {i}", raw)
                if parsed is None:
                    problems += why
                    continue
                if parsed.path in seen_paths:
                    problems.append(f"{where}: duplicate file entry {parsed.path!r}")
                    continue
                seen_paths.add(parsed.path)
                files.append(parsed)
        if problems:
            return None, problems
        return cls(role=role, stage=stage, files=tuple(files)), []


@dataclass(frozen=True)
class DecidedFreeformFinding:
    """One decided non-query freeform finding recorded for a stage."""

    at: str
    path: str
    instruction: str
    roles: tuple[str, ...]
    reason: str
    sources: tuple[EvidenceSource, ...] = ()
    moved_from: str = ""
    moved_to: str = ""

    FIELDS = (
        "at",
        "path",
        "instruction",
        "roles",
        "reason",
        "sources",
        "moved_from",
        "moved_to",
    )

    def serialize(self) -> dict:
        """Serialize this decision to its wire dict with plural `sources`."""
        wire: dict[str, object] = {
            "at": self.at,
            "path": self.path,
            "instruction": self.instruction,
            "roles": list(self.roles),
            "reason": self.reason,
            "sources": list(self.sources),
        }
        if self.moved_from:
            wire["moved_from"] = self.moved_from
        if self.moved_to:
            wire["moved_to"] = self.moved_to
        return wire

    @classmethod
    def deserialize(
        cls, where: str, entry: object
    ) -> "tuple[DecidedFreeformFinding | None, list[str]]":
        """Read and validate one `DecidedFreeformFinding` wire object."""
        if not isinstance(entry, dict):
            return None, [f"{where}: a freeform decision must be an object"]
        data: dict = entry
        at, locator, instruction, reason, sources, moved_to, problems = (
            _read_common_finding_fields(
                where,
                data,
                label="freeform decision",
                allowed_fields=cls.FIELDS,
                allowed_instructions=FREEFORM_DECISION_INSTRUCTIONS,
            )
        )
        path, path_why = _read_rel_path(where, data)
        problems += path_why
        if path and locator is not None and locator[0] != path:
            problems.append(f"{where}: `path` {path!r} does not match `at` {at!r}")
        raw_roles = data.get("roles")
        roles: list[str] = []
        seen_roles: set[str] = set()
        if not isinstance(raw_roles, list) or not raw_roles:
            problems.append(f"{where}: `roles` must be a non-empty list of actor names")
        else:
            for i, role in enumerate(raw_roles, 1):
                if not isinstance(role, str) or role not in COPY_ACTORS:
                    problems.append(
                        f"{where}: `roles` entry {i} ({role!r}) is not one of "
                        + ", ".join(str(actor) for actor in COPY_ACTORS)
                    )
                elif role in seen_roles:
                    problems.append(f"{where}: duplicate role {role!r} in `roles`")
                else:
                    seen_roles.add(role)
                    roles.append(role)
        moved_from, why = _read_optional_str(where, data, "moved_from")
        problems += why
        if moved_from and parse_freeform_at(moved_from) is None:
            problems.append(
                f"{where}: `moved_from` {moved_from!r} is not a repo-relative"
                " `REL:LINE`"
            )
        if problems:
            return None, problems
        return (
            cls(
                at=at,
                path=path,
                instruction=instruction,
                roles=tuple(roles),
                reason=reason,
                sources=sources,
                moved_from=moved_from,
                moved_to=moved_to,
            ),
            [],
        )


@dataclass(frozen=True)
class FreeformDecisions:
    """A stage's decided freeform findings (`{"stage": ..., "decisions": [...]}`)."""

    stage: str
    decisions: tuple[DecidedFreeformFinding, ...]

    FIELDS = ("stage", "decisions")

    def serialize(self) -> dict:
        """Serialize as `{"stage": "<stage>", "decisions": [...]}`."""
        return {
            "stage": self.stage,
            "decisions": [decision.serialize() for decision in self.decisions],
        }

    @classmethod
    def deserialize(
        cls, where: str, entry: object
    ) -> "tuple[FreeformDecisions | None, list[str]]":
        """Read and validate one `FreeformDecisions` wire object."""
        if not isinstance(entry, dict):
            return None, [f"{where}: freeform decisions must be an object"]
        data: dict = entry
        problems = unknown_field_problems(where, "freeform decisions", data, cls.FIELDS)
        stage, why = _read_stage(where, data)
        problems += why
        raw_decisions = data.get("decisions")
        decisions: list[DecidedFreeformFinding] = []
        if not isinstance(raw_decisions, list):
            problems.append(f"{where}: `decisions` must be a list")
        else:
            for i, raw in enumerate(raw_decisions, 1):
                parsed, why = DecidedFreeformFinding.deserialize(
                    f"{where}: decision {i}", raw
                )
                if parsed is None:
                    problems += why
                else:
                    decisions.append(parsed)
        if problems:
            return None, problems
        return cls(stage=stage, decisions=tuple(decisions)), []
