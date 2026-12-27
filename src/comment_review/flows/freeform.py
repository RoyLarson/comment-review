"""Flows for writing and validating freeform findings reports and stage decisions.

Each writer loads any existing artifact, validates the update against the
binder or open jacket stage, completes and checks `--cite` evidence via
`flows.fill.quoted_sources` and `desk.collator.cited_problems`, validates the
full typed container before saving, and leaves disk untouched on any refusal.
"""

from collections.abc import Mapping
from pathlib import Path

from comment_review import constants, exceptions
from comment_review.binder.binder import Binder
from comment_review.desk.collator import CueLookup, cited_problems
from comment_review.desk.marks.table import (
    FREEFORM_DECISION_INSTRUCTIONS,
    FREEFORM_INSTRUCTIONS,
    FREEFORM_QUERY_INSTRUCTION,
)
from comment_review.desk.proof.freeform import (
    DecidedFreeformFinding,
    FreeformDecisions,
    FreeformFile,
    FreeformFinding,
    FreeformReport,
    parse_freeform_at,
)
from comment_review.desk.proof.mark import QUERY_SHAPES, filled
from comment_review.desk.stages import COPY_ACTORS, STAGE_ACTORS
from comment_review.desk.topology import read as read_topology
from comment_review.flows.fill import quoted_sources
from comment_review.flows.jacket import FREEFORM_DRAFTS, load_jacket, resolved_path
from comment_review.flows.on_the_page import PageCache
from comment_review.flows.on_the_page import cue_lookup as make_cue_lookup
from comment_review.flows.proof_io import (
    _object,
    load_binder,
    load_copy,
    save_json,
)
from comment_review.flows.reading_context import admit_pages
from comment_review.flows.source import Cache, line_reader
from comment_review.flows.verify import parse_copy
from comment_review.machine.json_object import object_of
from comment_review.machine.repo import read_raw

#: CLI instruction choices for freeform findings reports.
REPORT_INSTRUCTIONS: tuple[str, ...] = FREEFORM_INSTRUCTIONS
#: CLI instruction choices for freeform decision records.
DECISION_INSTRUCTIONS: tuple[str, ...] = FREEFORM_DECISION_INSTRUCTIONS
#: Freeform instruction name that carries query claim fields.
QUERY_INSTRUCTION: str = FREEFORM_QUERY_INSTRUCTION


def load_freeform_report(
    path: Path,
) -> tuple[FreeformReport | None, list[str], list[str]]:
    """Return `(report, broken, unreadable)` for a `FreeformReport` JSON file."""
    loaded, why = _object(path, "freeform_report")
    if loaded is None:
        return None, [], why
    report, problems = FreeformReport.deserialize(str(path), loaded)
    if report is None:
        return None, problems, []
    return report, [], []


def decode_freeform_decisions(
    path: Path, raw: bytes
) -> tuple[FreeformDecisions | None, list[str], list[str]]:
    """Return `(decisions, broken, unreadable)` from raw UTF-8 JSON bytes."""
    try:
        text = raw.decode("utf-8")
    except exceptions.READ_ERRORS as err:
        return None, [], [f"cannot read {path}: {err}"]
    loaded, problem = object_of(text, "freeform_decisions")
    if problem:
        return None, [], [f"{path} is {problem}"]
    decisions, problems = FreeformDecisions.deserialize(str(path), loaded)
    if decisions is None:
        return None, problems, []
    return decisions, [], []


def load_freeform_decisions(
    path: Path,
) -> tuple[FreeformDecisions | None, list[str], list[str]]:
    """Return `(decisions, broken, unreadable)` for a `FreeformDecisions` JSON file."""
    try:
        raw = path.read_bytes()
    except exceptions.READ_ERRORS as err:
        return None, [], [f"cannot read {path}: {err}"]
    return decode_freeform_decisions(path, raw)


def parse_swept_lines(spec: str) -> tuple[tuple[int, ...], list[str]]:
    """Parse comma-separated 1-based ASCII line numbers, or `none`/empty for zero."""
    stripped = spec.strip()
    if not stripped or stripped.lower() == "none":
        return (), []
    parts = [part.strip() for part in spec.split(",")]
    if any(not part for part in parts):
        return (
            (),
            [
                f"--swept {spec!r}: expected comma-separated positive line numbers"
                " or `none`"
            ],
        )
    lines: set[int] = set()
    for part in parts:
        if not (part.isascii() and part.isdigit()):
            return (
                (),
                [
                    f"--swept {spec!r}: {part!r} is not a positive line number"
                    " (pass `none` alone for a file with zero comments)"
                ],
            )
        number = int(part)
        if number < 1:
            return (), [f"--swept {spec!r}: line numbers must be >= 1"]
        lines.add(number)
    return tuple(sorted(lines)), []


def parse_roles(spec: str) -> tuple[tuple[str, ...], list[str]]:
    """Parse comma-separated unique actor names admitted on `FreeformDecisions`."""
    parts = [part.strip() for part in spec.split(",")]
    if not parts or any(not part for part in parts):
        return (), [f"--roles {spec!r}: expected comma-separated actor names"]
    out: list[str] = []
    seen: set[str] = set()
    for role in parts:
        if role not in COPY_ACTORS:
            allowed = ", ".join(str(actor) for actor in COPY_ACTORS)
            return (), [f"--roles: {role!r} is not one of {allowed}"]
        if role in seen:
            return (), [f"--roles: duplicate actor {role!r}"]
        seen.add(role)
        out.append(role)
    return tuple(out), []


def _line_count(root: Path, rel: str) -> tuple[int | None, str]:
    """Return total line count for repo-relative `rel` under `root`, or an error."""
    if constants.can_escape(rel) or "\\" in rel:
        return None, f"{rel!r} is not a repo-relative posix path"
    resolved_root = root.resolve()
    target = (resolved_root / rel).resolve()
    if not target.is_relative_to(resolved_root) or not target.is_file():
        return None, f"{rel}: file does not exist under {root}"
    try:
        text = read_raw(target)
    except exceptions.READ_ERRORS as err:
        return None, f"{rel}: cannot read under {root}: {err}"
    return len(constants.text_lines(text)), ""


def _cue_lookup_for(
    binder: Binder | None, root: Path
) -> tuple[CueLookup | None, list[str]]:
    """Build a `CueLookup` from admitted `binder.pages`, or return refusal reasons."""
    cache: PageCache = {}
    if binder is None or not binder.pages:
        return make_cue_lookup([], root, cache), []
    imprints, bad = admit_pages(("binder", binder.pages))
    if bad:
        return None, [one.text for one in bad]
    return make_cue_lookup(list(imprints), root, cache, imprints=imprints), []


def _resolve_and_verify_sources(
    root: Path,
    raw_sources: list[dict] | None,
    binder: Binder | None,
) -> tuple[list[dict], list[str], list[str]]:
    """Complete omitted `verbatim` quotes and verify every source against `root`."""
    if not raw_sources:
        return [], [], []
    lookup, admit_why = _cue_lookup_for(binder, root)
    if lookup is None:
        return [], [], admit_why
    cache: Cache = {}
    completed, why = quoted_sources(root, raw_sources, cache=cache, cue_lookup=lookup)
    if why or completed is None:
        return [], why, []
    problems = cited_problems(
        "sources", completed, line_reader(root, cache), cue_lookup=lookup
    )
    if problems:
        return [], problems, []
    return completed, [], []


def _load_copy_identity(
    copy_path: Path,
) -> tuple[tuple[str, str] | None, list[str], list[str]]:
    """Load `(role, stage)` from `--copy`, refusing non-actor roles or empty stage."""
    loaded, why = load_copy(copy_path)
    if why:
        return None, [], why
    copy, problems = parse_copy(str(copy_path), loaded)
    if copy is None:
        return None, problems, []
    if copy.role not in STAGE_ACTORS:
        allowed = ", ".join(str(actor) for actor in STAGE_ACTORS)
        return None, [f"{copy_path}: role {copy.role!r} is not one of {allowed}"], []
    if not filled(copy.stage):
        return None, [f"{copy_path}: copy carries no `stage`"], []
    return (copy.role, copy.stage), [], []


def _load_or_init_report(
    findings_path: Path, role: str, stage: str
) -> tuple[FreeformReport | None, list[str], list[str]]:
    """Load an existing report matching `(role, stage)` or start a blank one."""
    if not findings_path.exists() and not findings_path.is_symlink():
        return FreeformReport(role=role, stage=stage, files=()), [], []
    report, broken, unreadable = load_freeform_report(findings_path)
    if unreadable or broken or report is None:
        return None, broken, unreadable
    if report.role != role or report.stage != stage:
        return (
            None,
            [
                f"{findings_path}: belongs to {report.role!r} stage"
                f" {report.stage!r}, not {role!r} stage {stage!r}"
            ],
            [],
        )
    return report, [], []


def _replace_file(report: FreeformReport, updated: FreeformFile) -> FreeformReport:
    files = list(report.files)
    for idx, existing in enumerate(files):
        if existing.path == updated.path:
            files[idx] = updated
            return FreeformReport(
                role=report.role, stage=report.stage, files=tuple(files)
            )
    files.append(updated)
    files.sort(key=lambda entry: entry.path)
    return FreeformReport(role=report.role, stage=report.stage, files=tuple(files))


def _save_validated(
    path: Path, container: FreeformReport | FreeformDecisions
) -> list[str]:
    """Validate `container` through `deserialize` before writing JSON to `path`."""
    wire = container.serialize()
    parsed, problems = type(container).deserialize(str(path), wire)
    if parsed is None:
        return problems
    save_json(path, wire)
    return []


def _load_report_target(
    findings_path: Path,
    binder_path: Path,
    copy_path: Path,
    rel: str,
) -> tuple[tuple[Binder, FreeformReport] | None, list[str], list[str]]:
    """Load binder/report and verify actor identity and freeform scope."""
    binder, why = load_binder(binder_path)
    if binder is None:
        return None, [], why
    identity, broken, unreadable = _load_copy_identity(copy_path)
    if unreadable or broken or identity is None:
        return None, broken, unreadable
    role, stage = identity
    if rel not in binder.freeform:
        return None, [f"{rel}: not listed in {binder_path}'s `freeform` set"], []
    report, broken, unreadable = _load_or_init_report(findings_path, role, stage)
    if unreadable or broken or report is None:
        return None, broken, unreadable
    return (binder, report), [], []


def record_sweep(
    *,
    findings_path: Path,
    binder_path: Path,
    copy_path: Path,
    repo: Path,
    rel: str,
    swept_spec: str,
    replace: bool = False,
) -> tuple[str | None, list[str], list[str]]:
    """Record swept line numbers for freeform file `rel` on `findings_path`."""
    swept, why = parse_swept_lines(swept_spec)
    if why:
        return None, why, []
    target, broken, unreadable = _load_report_target(
        findings_path, binder_path, copy_path, rel
    )
    if unreadable or broken or target is None:
        return None, broken, unreadable
    _binder, report = target
    total, line_why = _line_count(repo, rel)
    if total is None:
        return None, [line_why], []
    out_of_range = [line for line in swept if line > total]
    if out_of_range:
        listed = ", ".join(str(line) for line in out_of_range)
        return None, [f"{rel}: line(s) {listed} outside 1..{total}"], []
    existing = next((entry for entry in report.files if entry.path == rel), None)
    merged_swept = (
        swept
        if replace or existing is None
        else tuple(sorted(set(existing.swept) | set(swept)))
    )
    findings = existing.findings if existing is not None else ()
    updated = FreeformFile(path=rel, swept=merged_swept, findings=findings)
    problems = _save_validated(findings_path, _replace_file(report, updated))
    if problems:
        return None, problems, []
    return (
        f"{rel}: recorded {len(merged_swept)} swept line(s) in {findings_path}",
        [],
        [],
    )


def record_mark(
    *,
    findings_path: Path,
    binder_path: Path,
    copy_path: Path,
    repo: Path,
    at: str,
    clear: bool = False,
    instruction: str | None = None,
    reason: str | None = None,
    shape: str | None = None,
    attempted: str | None = None,
    settles: str | None = None,
    moved_to: str | None = None,
    raw_sources: list[dict] | None = None,
) -> tuple[str | None, list[str], list[str]]:
    """Record or clear one line-addressed finding in `findings_path`."""
    locator = parse_freeform_at(at)
    if locator is None:
        return None, [f"{at!r}: expected repo-relative `REL:LINE`"], []
    rel, lineno = locator
    target, broken, unreadable = _load_report_target(
        findings_path, binder_path, copy_path, rel
    )
    if unreadable or broken or target is None:
        return None, broken, unreadable
    binder, report = target
    existing = next((entry for entry in report.files if entry.path == rel), None)
    if clear:
        if existing is None or not any(f.at == at for f in existing.findings):
            return None, [f"{at}: no finding recorded in {findings_path}"], []
        kept = tuple(f for f in existing.findings if f.at != at)
        updated = FreeformFile(path=rel, swept=existing.swept, findings=kept)
        problems = _save_validated(findings_path, _replace_file(report, updated))
        if problems:
            return None, problems, []
        return f"{at}: cleared from {findings_path}", [], []
    total, line_why = _line_count(repo, rel)
    if total is None:
        return None, [line_why], []
    if lineno > total:
        return None, [f"{at}: line {lineno} outside 1..{total}"], []
    if not instruction or reason is None:
        return None, ["--instruction and --reason are required"], []
    if instruction not in REPORT_INSTRUCTIONS:
        return (
            None,
            [
                f"--instruction {instruction!r} is not one of "
                + ", ".join(REPORT_INSTRUCTIONS)
            ],
            [],
        )
    if instruction == QUERY_INSTRUCTION:
        if shape not in QUERY_SHAPES:
            return (
                None,
                [f"{QUERY_INSTRUCTION} needs --shape in " + ", ".join(QUERY_SHAPES)],
                [],
            )
        if not filled(attempted) or not filled(settles):
            return None, [f"{QUERY_INSTRUCTION} needs --attempted and --settles"], []
    elif any(val is not None for val in (shape, attempted, settles)):
        return None, [f"{instruction} takes no --shape, --attempted, or --settles"], []
    sources, source_why, source_unreadable = _resolve_and_verify_sources(
        repo.resolve(), raw_sources, binder
    )
    if source_unreadable:
        return None, [], source_unreadable
    if source_why:
        return None, source_why, []
    finding_wire: dict[str, object] = {
        "at": at,
        "instruction": instruction,
        "reason": reason,
        "sources": sources,
    }
    if instruction == QUERY_INSTRUCTION:
        finding_wire["shape"] = shape or ""
        finding_wire["attempted"] = attempted or ""
        finding_wire["settles"] = settles or ""
    if moved_to:
        finding_wire["moved_to"] = moved_to
    finding, problems = FreeformFinding.deserialize(at, finding_wire)
    if finding is None:
        return None, problems, []
    kept_list = [
        f for f in (existing.findings if existing is not None else ()) if f.at != at
    ]
    kept_list.append(finding)
    swept = existing.swept if existing is not None else ()
    updated = FreeformFile(path=rel, swept=swept, findings=tuple(kept_list))
    problems = _save_validated(findings_path, _replace_file(report, updated))
    if problems:
        return None, problems, []
    return f"{at}: {instruction} recorded in {findings_path}", [], []


def _open_stage_binder(
    jacket_path: Path, stage: str
) -> tuple[Binder | None, list[str], list[str]]:
    """Load the binder for open stage `stage` in `jacket_path`."""
    jacket, why = load_jacket(jacket_path)
    if jacket is None:
        return None, [], why
    rows, topo_why = read_topology(jacket.topology)
    if topo_why:
        return None, [], [f"{jacket_path}: {topo_why}"]
    if stage not in {row.name for row in rows}:
        known = ", ".join(row.name for row in rows)
        return None, [f"stage {stage!r} is not in topology ({known})"], []
    entry = jacket.stages.get(stage)
    if entry is None:
        return None, [f"stage {stage!r} has not opened"], []
    if entry.closed is not None:
        return None, [f"stage {stage!r} has already closed"], []
    binder, why = load_binder(resolved_path(entry.binder, jacket_path))
    if binder is None:
        return None, [], why
    return binder, [], []


def record_decision(
    *,
    decided_path: Path,
    jacket_path: Path,
    stage: str,
    repo: Path,
    at: str,
    clear: bool = False,
    instruction: str | None = None,
    roles_spec: str | None = None,
    reason: str | None = None,
    moved_from: str | None = None,
    moved_to: str | None = None,
    raw_sources: list[dict] | None = None,
) -> tuple[str | None, list[str], list[str]]:
    """Record or clear one decided non-query freeform finding in `decided_path`."""
    binder, broken, unreadable = _open_stage_binder(jacket_path, stage)
    if unreadable or broken or binder is None:
        return None, broken, unreadable
    locator = parse_freeform_at(at)
    if locator is None:
        return None, [f"{at!r}: expected repo-relative `REL:LINE`"], []
    rel, lineno = locator
    if rel not in binder.freeform:
        return (
            None,
            [f"{rel}: not in stage {stage!r}'s freeform set"],
            [],
        )
    if not decided_path.exists() and not decided_path.is_symlink():
        existing = FreeformDecisions(stage=stage, decisions=())
    else:
        existing, broken, unreadable = load_freeform_decisions(decided_path)
        if unreadable or broken or existing is None:
            return None, broken, unreadable
        if existing.stage != stage:
            return (
                None,
                [
                    f"{decided_path}: belongs to stage {existing.stage!r},"
                    f" not stage {stage!r}"
                ],
                [],
            )
    if clear:
        if not any(d.at == at for d in existing.decisions):
            return None, [f"{at}: no decision recorded in {decided_path}"], []
        kept = tuple(d for d in existing.decisions if d.at != at)
        problems = _save_validated(
            decided_path, FreeformDecisions(stage=stage, decisions=kept)
        )
        if problems:
            return None, problems, []
        return f"{at}: cleared from {decided_path}", [], []
    repo_total, repo_why = _line_count(repo, rel)
    draft_root = jacket_path.parent.resolve().joinpath(*FREEFORM_DRAFTS)
    draft_total, _ = _line_count(draft_root, rel)
    if repo_total is None and draft_total is None:
        return None, [repo_why], []
    upper = max(v for v in (repo_total, draft_total) if v is not None)
    if lineno > upper:
        return None, [f"{at}: line {lineno} outside 1..{upper}"], []
    if not instruction or roles_spec is None or reason is None:
        return None, ["--instruction, --roles, and --reason are required"], []
    if instruction not in DECISION_INSTRUCTIONS:
        return (
            None,
            [
                f"--instruction {instruction!r} is not one of "
                + ", ".join(DECISION_INSTRUCTIONS)
            ],
            [],
        )
    roles, roles_why = parse_roles(roles_spec)
    if roles_why:
        return None, roles_why, []
    sources, source_why, source_unreadable = _resolve_and_verify_sources(
        repo.resolve(), raw_sources, binder
    )
    if source_unreadable:
        return None, [], source_unreadable
    if source_why:
        return None, source_why, []
    decision_wire: dict[str, object] = {
        "at": at,
        "path": rel,
        "instruction": instruction,
        "roles": list(roles),
        "reason": reason,
        "sources": sources,
    }
    if moved_from:
        decision_wire["moved_from"] = moved_from
    if moved_to:
        decision_wire["moved_to"] = moved_to
    decision, problems = DecidedFreeformFinding.deserialize(at, decision_wire)
    if decision is None:
        return None, problems, []
    kept_list = [d for d in existing.decisions if d.at != at]
    kept_list.append(decision)
    problems = _save_validated(
        decided_path, FreeformDecisions(stage=stage, decisions=tuple(kept_list))
    )
    if problems:
        return None, problems, []
    return f"{at}: {instruction} decided in {decided_path}", [], []


def validate_stage_freeform_report(
    report: FreeformReport,
    *,
    where: str,
    stage: str,
    role: str,
    freeform_paths: set[str],
    input_root: Path,
    line_counts: Mapping[str, int],
    binder: Binder | None = None,
    cue_lookup: CueLookup | None = None,
    cache: Cache | None = None,
) -> list[str]:
    """Validate a dispatched actor's `FreeformReport` against stage bounds and cites."""
    problems: list[str] = []
    if report.stage != stage:
        problems.append(f"{where}: stage {report.stage!r}, expected {stage!r}")
    if report.role != role:
        problems.append(f"{where}: role {report.role!r}, expected {role!r}")
    active_lookup = cue_lookup
    active_cache: Cache = {} if cache is None else cache
    read_lines = line_reader(input_root, active_cache)
    for entry in report.files:
        if entry.path not in freeform_paths:
            problems.append(
                f"{where}: {entry.path!r} is not in stage {stage!r}'s freeform set"
            )
            continue
        limit = line_counts.get(entry.path)
        if limit is not None:
            bad_swept = [line for line in entry.swept if line > limit]
            if bad_swept:
                listed = ", ".join(str(line) for line in bad_swept)
                problems.append(
                    f"{where}: {entry.path}: swept line(s) {listed} outside 1..{limit}"
                )
        for finding in entry.findings:
            locator = parse_freeform_at(finding.at)
            if limit is not None and locator is not None and locator[1] > limit:
                problems.append(
                    f"{where}: {finding.at}: line {locator[1]} outside 1..{limit}"
                )
            if finding.sources:
                if active_lookup is None:
                    active_lookup, admit_why = _cue_lookup_for(binder, input_root)
                    if active_lookup is None:
                        return problems + admit_why
                problems += cited_problems(
                    f"{where}: {finding.at}",
                    list(finding.sources),
                    read_lines,
                    cue_lookup=active_lookup,
                )
    return problems


def validate_stage_freeform_decisions(
    decisions: FreeformDecisions,
    *,
    where: str,
    stage: str,
    freeform_paths: set[str],
    input_root: Path,
    binder: Binder | None = None,
    cue_lookup: CueLookup | None = None,
    cache: Cache | None = None,
) -> list[str]:
    """Validate stage `FreeformDecisions` against freeform scope and cited sources."""
    problems: list[str] = []
    if decisions.stage != stage:
        problems.append(f"{where}: stage {decisions.stage!r}, expected {stage!r}")
    active_lookup = cue_lookup
    active_cache: Cache = {} if cache is None else cache
    read_lines = line_reader(input_root, active_cache)
    for decision in decisions.decisions:
        if decision.path not in freeform_paths:
            problems.append(
                f"{where}: {decision.path!r} is not in stage {stage!r}'s freeform set"
            )
            continue
        if decision.sources:
            if active_lookup is None:
                active_lookup, admit_why = _cue_lookup_for(binder, input_root)
                if active_lookup is None:
                    return problems + admit_why
            problems += cited_problems(
                f"{where}: {decision.at}",
                list(decision.sources),
                read_lines,
                cue_lookup=active_lookup,
            )
    return problems
