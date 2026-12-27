"""Renders the difference between two texts, and composes them where disjoint.

    unified(before, after, path)   the unified diff, one side against another
    diff3(base, sides)             the base with every edited span wrapped
    compose(base, sides)           the base with every side's edit applied,
                                    refused where two sides' edits meet
    rep_key(...)                   deterministic wrap-representative order key
    unify_wraps(...)               collapse wrap-equivalent sides to one text
    compose_comment(...)           wrap-aware three-way comment composition

`diff3` renders and `compose` / `compose_comment` act, and the pair is the
reason all live here. `diff3` wraps every span at least one side edited, even
where only one side touched it, so a person can read what each side did.
`compose` and `compose_comment` apply the edits and refuse where edits meet.

The top-level `comment_review.differences` leaf renders and composes texts
without file I/O. It is shared by the middle and the command line.
"""

import bisect
import difflib
import re
import textwrap
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, cast

from comment_review import constants
from comment_review.reading.addresser import cue_of
from comment_review.reading.prose import (
    CommentProjection,
    FragmentLayout,
    ProjectedToken,
    RunLayout,
    envelope_core,
    project_comment,
    wrap_key_of,
)
from comment_review.reading.series import Series

DEFAULT_WRAP_WIDTH = 88

_NO_NEWLINE = "\\ No newline at end of file\n"


def wrap_width_problem(value: object) -> str:
    """Return why `value` is not a valid `wrap_width`, or empty string."""
    if type(value) is not int or value < 1:
        return f"`wrap_width` must be a positive integer, not {value!r}"
    return ""


def validate_wrap_width(value: object) -> int:
    """Return `value` when it is an integer >= 1 (bool rejected)."""
    problem = wrap_width_problem(value)
    if problem:
        raise ValueError(problem)
    return cast(int, value)


def lines_keepends(text: str) -> list[str]:
    """Split `text` into lines keeping only `constants.LINE_BREAK` endings."""
    if not text:
        return []
    lines: list[str] = []
    start = 0
    for match in constants.LINE_BREAK.finditer(text):
        end = match.end()
        lines.append(text[start:end])
        start = end
    if start < len(text):
        lines.append(text[start:])
    return lines


def _terminate_lf(text: str) -> str:
    """Normalize line breaks to LF and ensure non-empty text ends in LF."""
    if not text:
        return ""
    normalized = constants.LINE_BREAK.sub("\n", text)
    return normalized if normalized.endswith("\n") else f"{normalized}\n"


def _finish_comment(rendered: str, base: str, newline: str) -> str:
    """Restore `base`'s trailing-newline termination and convert to `newline`."""
    if rendered and base:
        terminated = base.endswith(("\n", "\r"))
        if terminated and not rendered.endswith(("\n", "\r")):
            rendered += "\n"
        elif not terminated:
            rendered = rendered.rstrip("\r\n")
    return _apply_newline(rendered, newline)


def _anchor_width_for(address: str, anchor: str) -> int:
    """Width added to line 0 for trailing `Series.ON` (`@c<N>`) comments."""
    if address and Series.of(cue_of(address).cue) is Series.ON:
        return len(anchor)
    return 0


def unified(before: str, after: str, path: str) -> list[str]:
    r"""The unified diff from `before` to `after`, naming `path` on both sides.

    !! NO GIT PROCESS. A revise root is a temp copy `flows.revise.pull` made and
    need not be a repo -- `difflib.unified_diff` reads two strings, not two
    commits.

    Headers and the missing-final-newline marker use `\n`; content lines keep
    their own line endings, matching `git diff`. A hunk line lacking a trailing
    line break is terminated with `\n` and followed by
    `\ No newline at end of file\n` so concatenating the returned lines never
    runs adjacent `-`/`+` lines together.

    Args:
        before: the page's text before the revise.
        after: the page's text after the revise.
        path: printed on the `---`/`+++` lines. The original and the revise
            root name the same page at the same relative path, so one string
            serves both sides.

    Returns:
        The diff lines, ready to concatenate or write directly to a patch file
        without re-adding separators.
    """
    out: list[str] = []
    in_hunk = False
    for line in difflib.unified_diff(
        lines_keepends(before),
        lines_keepends(after),
        fromfile=path,
        tofile=path,
        n=3,
        lineterm="\n",
    ):
        if line.startswith("@@"):
            in_hunk = True
            out.append(line)
        elif in_hunk and not line.endswith(("\n", "\r")):
            out.append(line + "\n")
            out.append(_NO_NEWLINE)
        else:
            out.append(line)
    return out


#: `difflib.SequenceMatcher.get_opcodes()`'s own element shape --
#: `(tag, i1, i2, j1, j2)`, `i` into the base sequence and `j` into the other.
_Opcode = tuple[Literal["replace", "delete", "insert", "equal"], int, int, int, int]


def diff3(base: str, sides: dict[str, str]) -> list[str]:
    r"""The base paragraph plus every role's edit, in `diff3` form.

    This is n-way, not three-way: `sides` may carry any number of sides, and
    each is diffed against `base`.

    Args:
        base: the paragraph's `raw_text` before any of these edits.
        sides: side name -> that side's proposed `change`, both whole
            paragraphs as raw text. Rendered sorted by side name, so the same
            inputs render byte-identically every call.

    Returns:
        `base`, with every span at least one side edited wrapped in a
        conflict span naming each differing side; a span no side touched
        renders as plain text, unmarked. A conflict span reads:

            <<<<<<< conflict
            ||||||| base
            <base's lines for this span>
            ======= <role>
            <that role's lines for this span>
            ======= <another role, sorted after the first>
            <that role's lines for this span>
            >>>>>>> end

        For a pure insert, no base lines sit between `||||||| base` and the
        first `======= <role>` line, so the `||||||| base` section is
        legitimately empty rather than a truncated render.

        Only sides that differ from `base` at that span appear -- a side left
        unchanged there is implied by its absence. Line breaks in `base` and
        every side are normalized to LF and non-empty text is terminated with
        LF, so every string returned ends in `\n` and conflict markers never
        attach mid-line when joined.
    """
    base_lines = [f"{line}\n" for line in constants.text_lines(_terminate_lf(base))]
    roles = sorted(sides)
    sides_lines = {
        role: [f"{line}\n" for line in constants.text_lines(_terminate_lf(sides[role]))]
        for role in roles
    }
    opcodes: dict[str, list[_Opcode]] = {
        role: difflib.SequenceMatcher(
            None, base_lines, sides_lines[role], autojunk=False
        ).get_opcodes()
        for role in roles
    }

    out: list[str] = []
    at = 0
    for start, end in _conflict_spans(opcodes, roles):
        out.extend(base_lines[at:start])
        out.append("<<<<<<< conflict\n")
        out.append("||||||| base\n")
        out.extend(base_lines[start:end])
        for role in _touching_roles(opcodes, roles, start, end):
            out.append(f"======= {role}\n")
            out.extend(
                _side_slice(base_lines, sides_lines[role], opcodes[role], start, end)
            )
        out.append(">>>>>>> end\n")
        at = end
    out.extend(base_lines[at:])
    return out


def rep_key(
    text: str,
    *,
    address: str = "",
    anchor: str = "",
    wrap_width: int = DEFAULT_WRAP_WIDTH,
) -> tuple[bool, int, str]:
    """Order key preferring wraps within `wrap_width` and fewer lines.

    Line 0 adds `len(anchor)` when `address` is `Series.ON` (`@c<N>`).
    """
    validate_wrap_width(wrap_width)
    anchor_width = _anchor_width_for(address, anchor)
    lines = constants.text_lines(text)
    max_width = max(
        (
            len(line) + (anchor_width if index == 0 else 0)
            for index, line in enumerate(lines)
        ),
        default=0,
    )
    too_wide = max_width > wrap_width
    return (too_wide, max_width if too_wide else len(lines), text)


def unify_wraps(
    address: str,
    anchor: str,
    sides: Mapping[str, str],
    *,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
) -> dict[str, str]:
    """Replace wrap-equivalent side texts with one deterministic representative."""
    validate_wrap_width(wrap_width)
    if len(set(sides.values())) <= 1:
        return dict(sides)
    groups: dict[tuple[object, ...], list[str]] = {}
    keys: dict[str, tuple[object, ...]] = {}
    for role, side in sides.items():
        key = wrap_key_of(project_comment(address, anchor, side))
        keys[role] = key
        groups.setdefault(key, []).append(side)
    representatives = {
        key: min(
            candidates,
            key=lambda text: rep_key(
                text, address=address, anchor=anchor, wrap_width=wrap_width
            ),
        )
        for key, candidates in groups.items()
    }
    return {role: representatives[keys[role]] for role in sides}


def _has_content(proj: CommentProjection) -> bool:
    """Whether `proj` holds any word or verbatim token."""
    return any(tok.semantic[0] in ("WORD", "VERBATIM") for tok in proj.tokens)


@dataclass(frozen=True)
class _SemanticEdit:
    """One deduplicated semantic edit over `base_proj.tokens`."""

    roles: frozenset[str]
    i1: int
    i2: int
    sem_repl: tuple[tuple[str, ...], ...]
    raw_repl: tuple[str, ...]
    multi_raw: bool = False


def _semantic_meet(a: _SemanticEdit, b: _SemanticEdit) -> bool:
    """Whether two semantic edits conflict (ignoring pure-deletion SOFT_SEP overlap)."""
    a1, a2, b1, b2 = a.i1, a.i2, b.i1, b.i2
    if a1 == a2 and b1 == b2:
        return a1 == b1
    if a1 == a2:
        return b1 < a1 < b2
    if b1 == b2:
        return a1 < b1 < a2
    return a1 < b2 and b1 < a2


def _coalesce_pure_deletions(
    edits: list[_SemanticEdit],
    base_sem: tuple[tuple[str, ...], ...],
) -> list[_SemanticEdit]:
    """Merge pure deletions whose overlap consists solely of `SOFT_SEP` tokens."""
    deletes = sorted(
        (edit for edit in edits if edit.i1 < edit.i2 and edit.sem_repl == ()),
        key=lambda edit: (edit.i1, edit.i2),
    )
    others = [edit for edit in edits if not (edit.i1 < edit.i2 and edit.sem_repl == ())]
    if not deletes:
        return edits
    merged: list[_SemanticEdit] = [deletes[0]]
    for current in deletes[1:]:
        prev = merged[-1]
        if current.i1 < prev.i2 and all(
            tok == ("SOFT_SEP",) for tok in base_sem[current.i1 : prev.i2]
        ):
            merged[-1] = _SemanticEdit(
                roles=prev.roles | current.roles,
                i1=prev.i1,
                i2=max(prev.i2, current.i2),
                sem_repl=(),
                raw_repl=(),
            )
        else:
            merged.append(current)
    return [*merged, *others]


def _base_run_key(token: ProjectedToken) -> tuple[int, int, int] | None:
    """Run identity `(fragment_index, section_index, run_index)` for run tokens."""
    if token.section_index >= 0 and token.run_index >= 0:
        return (token.fragment_index, token.section_index, token.run_index)
    return None


@dataclass
class _MergedToken:
    """One token in the composed stream with provenance for layout selection."""

    semantic: tuple[str, ...]
    raw: str
    origin_run: tuple[int, int, int] | None
    from_edit: bool


def _token_line_numbers(base_proj: CommentProjection) -> list[int]:
    """Map each token index in `base_proj.tokens` to its 1-based base line."""
    run_starts: dict[tuple[int, int, int], int] = {}
    runs_by_frag_sec: dict[tuple[int, int], list[RunLayout]] = {}
    for run in base_proj.runs:
        runs_by_frag_sec.setdefault((run.fragment_index, run.section_index), []).append(
            run
        )
    line = 1
    for layout in base_proj.fragments:
        if layout.opener_alone:
            line += 1
        line += len(layout.leading_blank_lines)
        sec_indices = sorted(
            s_idx for f_idx, s_idx in runs_by_frag_sec if f_idx == layout.index
        )
        for pos, s_idx in enumerate(sec_indices):
            if pos > 0:
                gap_idx = s_idx - 1
                if 0 <= gap_idx < len(layout.section_gap_lines):
                    line += len(layout.section_gap_lines[gap_idx])
                else:
                    line += 1
            for run in runs_by_frag_sec[(layout.index, s_idx)]:
                run_starts[(run.fragment_index, run.section_index, run.run_index)] = (
                    line
                )
                line += len(run.raw_lines)
        line += len(layout.trailing_blank_lines)
        if layout.closer_alone:
            line += 1
        tail = layout.suffix if layout.suffix else layout.ending
        if tail:
            line += max(0, tail.count("\n") - (1 if tail.endswith("\n") else 0))

    tok_lines: list[int] = []
    cur_run: tuple[int, int, int] | None = None
    cur_line = 1
    for tok in base_proj.tokens:
        rk = _base_run_key(tok)
        if rk is not None and rk != cur_run:
            cur_run = rk
            cur_line = run_starts.get(rk, cur_line)
        tok_lines.append(cur_line)
        if tok.semantic == ("SOFT_SEP",):
            cur_line += tok.raw.count("\n")
        elif tok.semantic[0] == "VERBATIM":
            cur_line += 1
    return tok_lines


def _merge_projection_streams(
    base_proj: CommentProjection,
    side_projs: Mapping[str, CommentProjection],
    roles_to_merge: list[str],
) -> tuple[
    list[_MergedToken],
    set[tuple[int, int, int]],
    set[tuple[int, int, int]],
    set[tuple[int, int, int]],
]:
    """Diff and merge semantic streams for `roles_to_merge` against `base_proj`."""
    base_tokens = base_proj.tokens
    base_sem = tuple(tok.semantic for tok in base_tokens)
    by_op: dict[
        tuple[int, int, tuple[tuple[str, ...], ...]],
        tuple[set[str], tuple[str, ...], bool],
    ] = {}
    sep_changes: dict[int, set[tuple[str, str]]] = {}
    crossed_runs: set[tuple[int, int, int]] = set()
    edited_runs: set[tuple[int, int, int]] = set()

    for role in roles_to_merge:
        side_tokens = side_projs[role].tokens
        side_sem = tuple(tok.semantic for tok in side_tokens)
        matcher = difflib.SequenceMatcher(None, base_sem, side_sem, autojunk=False)
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                for offset in range(i2 - i1):
                    if base_sem[i1 + offset] == ("SOFT_SEP",):
                        s_raw = side_tokens[j1 + offset].raw
                        b_raw = base_tokens[i1 + offset].raw
                        if s_raw != b_raw:
                            sep_changes.setdefault(i1 + offset, set()).add(
                                (role, s_raw)
                            )
                continue
            sem_repl = side_sem[j1:j2]
            raw_repl = tuple(tok.raw for tok in side_tokens[j1:j2])
            op_key = (i1, i2, sem_repl)
            existing = by_op.get(op_key)
            if existing is None:
                by_op[op_key] = ({role}, raw_repl, False)
            else:
                roles_set, prev_raw, multi = existing
                roles_set.add(role)
                if raw_repl != prev_raw:
                    multi = True
                by_op[op_key] = (roles_set, prev_raw, multi)
            if sem_repl and i1 < i2:
                for idx in range(i1, i2):
                    rk = _base_run_key(base_tokens[idx])
                    if rk is not None and base_tokens[idx].semantic == ("SOFT_SEP",):
                        if "\n" in base_tokens[idx].raw:
                            crossed_runs.add(rk)

    raw_edits = [
        _SemanticEdit(frozenset(roles), i1, i2, sem_repl, raw_repl, multi)
        for (i1, i2, sem_repl), (roles, raw_repl, multi) in by_op.items()
    ]
    edits = _coalesce_pure_deletions(raw_edits, base_sem)

    tok_lines: list[int] | None = None
    for idx, edit_a in enumerate(edits):
        for edit_b in edits[idx + 1 :]:
            if len(edit_a.roles | edit_b.roles) > 1 and _semantic_meet(edit_a, edit_b):
                if tok_lines is None:
                    tok_lines = _token_line_numbers(base_proj)
                all_roles = ", ".join(sorted(edit_a.roles | edit_b.roles))
                if tok_lines:
                    lo_idx = min(min(edit_a.i1, edit_b.i1), len(tok_lines) - 1)
                    hi_idx = min(
                        max(max(edit_a.i2, edit_b.i2) - 1, lo_idx), len(tok_lines) - 1
                    )
                    first = tok_lines[lo_idx]
                    last = max(first, tok_lines[hi_idx])
                    where = f"base lines {first}-{last}"
                else:
                    where = (
                        f"tokens {min(edit_a.i1, edit_b.i1)}-"
                        f"{max(edit_a.i2, edit_b.i2)}"
                    )
                raise CannotCompose(
                    f"{where} were edited by {all_roles} -- no composition"
                )

    multi_rewrap_runs: set[tuple[int, int, int]] = set()
    sep_by_run: dict[tuple[int, int, int], dict[str, set[str]]] = {}
    chosen_sep: dict[int, str] = {}
    for tok_idx, changes in sep_changes.items():
        rk = _base_run_key(base_tokens[tok_idx])
        if rk is not None:
            edited_runs.add(rk)
            by_role = sep_by_run.setdefault(rk, {})
            for role, s_raw in changes:
                by_role.setdefault(role, set()).add(s_raw)
        distinct_raws = {s_raw for _, s_raw in changes}
        if len(distinct_raws) == 1:
            chosen_sep[tok_idx] = next(iter(distinct_raws))
        elif rk is not None:
            multi_rewrap_runs.add(rk)
    for rk, by_role in sep_by_run.items():
        if len(by_role) >= 2:
            multi_rewrap_runs.add(rk)

    def owning_run_for_index(pos: int) -> tuple[int, int, int] | None:
        if 0 <= pos < len(base_tokens):
            rk = _base_run_key(base_tokens[pos])
            if rk is not None:
                return rk
        if pos > 0 and pos - 1 < len(base_tokens):
            return _base_run_key(base_tokens[pos - 1])
        return None

    edits.sort(key=lambda edit: (edit.i1, edit.i1 != edit.i2))
    stream: list[_MergedToken] = []
    at = 0
    for edit in edits:
        for pos in range(at, edit.i1):
            b_tok = base_tokens[pos]
            rk = _base_run_key(b_tok)
            raw_val = chosen_sep.get(pos, b_tok.raw)
            stream.append(_MergedToken(b_tok.semantic, raw_val, rk, False))
        origin_rk = owning_run_for_index(edit.i1)
        if origin_rk is not None:
            edited_runs.add(origin_rk)
            if edit.multi_raw:
                multi_rewrap_runs.add(origin_rk)
        for pos in range(edit.i1, edit.i2):
            rk = _base_run_key(base_tokens[pos])
            if rk is not None:
                edited_runs.add(rk)
                if edit.multi_raw:
                    multi_rewrap_runs.add(rk)
        for sem, raw_val in zip(edit.sem_repl, edit.raw_repl, strict=True):
            stream.append(_MergedToken(sem, raw_val, origin_rk, True))
        at = edit.i2
    for pos in range(at, len(base_tokens)):
        b_tok = base_tokens[pos]
        rk = _base_run_key(b_tok)
        raw_val = chosen_sep.get(pos, b_tok.raw)
        stream.append(_MergedToken(b_tok.semantic, raw_val, rk, False))
    return stream, edited_runs, crossed_runs, multi_rewrap_runs


def _trim_and_collapse_seps(items: list[_MergedToken]) -> list[_MergedToken]:
    """Drop leading/trailing `SOFT_SEP` tokens and collapse adjacent separators."""
    start = 0
    end = len(items)
    while start < end and items[start].semantic == ("SOFT_SEP",):
        start += 1
    while end > start and items[end - 1].semantic == ("SOFT_SEP",):
        end -= 1
    out: list[_MergedToken] = []
    for item in items[start:end]:
        if item.semantic == ("SOFT_SEP",) and out and out[-1].semantic == ("SOFT_SEP",):
            if "\n" in item.raw and "\n" not in out[-1].raw:
                out[-1] = item
            continue
        out.append(item)
    return out


def _promoted_opener_lead(layout: FragmentLayout, items: list[_MergedToken]) -> str:
    """Opener plus separator so promoted text cannot mutate `/*` into doc markers."""
    sep = layout.opener_sep
    if not sep and layout.delimiter.kind == "delimited":
        first_word = next(
            (item.raw for item in items if item.semantic[0] == "WORD"), ""
        )
        if layout.opener_raw.endswith("/*") and first_word.startswith(("*", "!")):
            sep = " "
    return layout.opener_raw + sep


def _render_prose_run(
    run_items: list[_MergedToken],
    layout: FragmentLayout,
    base_layout: RunLayout | None,
    *,
    is_first_in_frag: bool,
    is_last_in_frag: bool,
    is_fragment_zero: bool,
    anchor_width: int,
    wrap_width: int,
    touched: bool,
    force_rewrap: bool,
) -> list[str]:
    """Render one prose run, preserving untouched lines or rewrapping when needed."""
    items = _trim_and_collapse_seps(run_items)
    if not items:
        return []
    is_enclosed = layout.delimiter.kind in ("delimited", "literal")
    has_opener = is_enclosed and not layout.opener_alone and is_first_in_frag
    has_closer = (
        is_enclosed
        and bool(layout.closer_raw)
        and not layout.closer_alone
        and is_last_in_frag
    )
    if base_layout is not None:
        same_edges = (
            base_layout.first_line_has_opener == has_opener
            and base_layout.last_line_has_closer == has_closer
        )
        if not touched and same_edges:
            lines = list(base_layout.raw_lines)
            if has_closer and lines:
                lines[-1] = lines[-1] + layout.closer_raw
            return lines
        if base_layout.first_line_has_opener == has_opener:
            lead = base_layout.first_prefix
        elif has_opener:
            lead = _promoted_opener_lead(layout, items)
        else:
            lead = layout.continuation
        follow = base_layout.subsequent_prefix
    else:
        lead = (
            _promoted_opener_lead(layout, items) if has_opener else layout.continuation
        )
        follow = layout.continuation
    closer_tail = (layout.closer_sep + layout.closer_raw) if has_closer else ""
    if not force_rewrap:
        raw_parts = [lead]
        for item in items:
            raw_parts.append(item.raw)
        if closer_tail:
            raw_parts.append(closer_tail)
        candidate_lines = "".join(raw_parts).split("\n")
        overflows = any(
            len(line)
            + (anchor_width if is_fragment_zero and is_first_in_frag and i == 0 else 0)
            > wrap_width
            for i, line in enumerate(candidate_lines)
        )
        if not overflows:
            return candidate_lines
    words = [item.raw for item in items if item.semantic[0] == "WORD"]
    text = " ".join(words)
    pad = " " * anchor_width if is_fragment_zero and is_first_in_frag else ""
    effective_width = max(
        wrap_width - len(closer_tail),
        len(pad) + len(lead) + 1,
        len(follow) + 1,
    )
    wrapped = textwrap.wrap(
        text,
        width=effective_width,
        initial_indent=pad + lead,
        subsequent_indent=follow,
        expand_tabs=False,
        replace_whitespace=False,
        break_long_words=False,
        break_on_hyphens=False,
    ) or [pad + lead + text]
    if pad:
        wrapped[0] = wrapped[0][len(pad) :]
    if closer_tail:
        wrapped[-1] = wrapped[-1] + closer_tail
    return wrapped


def _split_stream_by_structure(
    stream: list[_MergedToken],
) -> list[list[list[list[_MergedToken]]]]:
    """Split merged token stream into `[fragment][section][run]` token lists."""
    fragments: list[list[list[list[_MergedToken]]]] = [[[[]]]]
    for item in stream:
        kind = item.semantic[0]
        if kind == "FRAG_BREAK":
            fragments.append([[[]]])
        elif kind == "SEC_BREAK":
            fragments[-1].append([[]])
        elif kind == "RUN_BREAK":
            fragments[-1][-1].append([])
        else:
            fragments[-1][-1][-1].append(item)
    return fragments


def _render_projected_fragments(
    base_proj: CommentProjection,
    stream: list[_MergedToken],
    edited_runs: set[tuple[int, int, int]],
    crossed_runs: set[tuple[int, int, int]],
    multi_rewrap_runs: set[tuple[int, int, int]],
    *,
    address: str,
    anchor: str,
    wrap_width: int,
) -> tuple[str, tuple[tuple[str, str, str], ...]]:
    """Render a merged projection token stream back into comment raw text."""
    grouped = _split_stream_by_structure(stream)
    if len(grouped) != len(base_proj.fragments):
        raise CannotCompose("merged fragment structure disagrees with base")
    run_map = {
        (run.fragment_index, run.section_index, run.run_index): run
        for run in base_proj.runs
    }
    anchor_width = _anchor_width_for(address, anchor)
    rendered_fragments: list[str] = []
    expected_openers: list[tuple[str, str, str]] = []
    any_content = False
    base_run_frags = {run.fragment_index for run in base_proj.runs}
    for f_idx, sections in enumerate(grouped):
        layout = base_proj.fragments[f_idx]
        nonempty_sections: list[tuple[int, list[list[_MergedToken]]]] = []
        for s_idx, runs in enumerate(sections):
            kept_runs = [
                run_items
                for run_items in runs
                if any(item.semantic != ("SOFT_SEP",) for item in run_items)
            ]
            if kept_runs:
                nonempty_sections.append((s_idx, kept_runs))
        if not nonempty_sections:
            if layout.delimiter.kind == "plain" and f_idx not in base_run_frags:
                expected_openers.append(
                    (
                        layout.delimiter.kind,
                        layout.delimiter.opener,
                        layout.delimiter.closer,
                    )
                )
                rendered_fragments.append(
                    layout.suffix if layout.suffix else layout.ending
                )
            elif layout.suffix:
                raise CannotCompose(
                    "cannot empty a fragment carrying a trailing suffix"
                )
            continue
        any_content = True
        expected_openers.append(
            (layout.delimiter.kind, layout.delimiter.opener, layout.delimiter.closer)
        )
        total_runs = sum(len(kept_runs) for _, kept_runs in nonempty_sections)
        lines_out: list[str] = []
        if layout.opener_alone:
            lines_out.append(layout.opener_line)
        lines_out.extend(layout.leading_blank_lines)
        emitted_run_idx = 0
        for pos, (s_idx, kept_runs) in enumerate(nonempty_sections):
            if pos > 0:
                gap_idx = s_idx - 1
                if (
                    0 <= gap_idx < len(layout.section_gap_lines)
                    and layout.section_gap_lines[gap_idx]
                ):
                    lines_out.extend(layout.section_gap_lines[gap_idx])
                else:
                    lines_out.append(layout.blank_line)
            for run_items in kept_runs:
                is_first = emitted_run_idx == 0
                is_last = emitted_run_idx == total_runs - 1
                origin_runs = {
                    item.origin_run for item in run_items if item.origin_run is not None
                }
                base_rk = next(iter(origin_runs)) if len(origin_runs) == 1 else None
                base_layout = run_map.get(base_rk) if base_rk is not None else None
                is_verbatim = all(item.semantic[0] == "VERBATIM" for item in run_items)
                if is_verbatim:
                    v_lines = [item.raw for item in run_items]
                    if (
                        is_last
                        and layout.delimiter.kind in ("delimited", "literal")
                        and layout.closer_raw
                        and not layout.closer_alone
                    ):
                        v_lines[-1] = v_lines[-1] + layout.closer_raw
                    lines_out.extend(v_lines)
                elif any(item.semantic[0] == "VERBATIM" for item in run_items):
                    raise CannotCompose(
                        "cannot mix verbatim and prose tokens in one run"
                    )
                else:
                    touched = (
                        len(origin_runs) != 1
                        or any(item.from_edit for item in run_items)
                        or any(rk in edited_runs for rk in origin_runs)
                    )
                    force_rewrap = any(
                        rk in crossed_runs or rk in multi_rewrap_runs
                        for rk in origin_runs
                    )
                    lines_out.extend(
                        _render_prose_run(
                            run_items,
                            layout,
                            base_layout,
                            is_first_in_frag=is_first,
                            is_last_in_frag=is_last,
                            is_fragment_zero=(f_idx == 0),
                            anchor_width=anchor_width,
                            wrap_width=wrap_width,
                            touched=touched,
                            force_rewrap=force_rewrap,
                        )
                    )
                emitted_run_idx += 1
        lines_out.extend(layout.trailing_blank_lines)
        if layout.closer_alone:
            lines_out.append(layout.closer_line)
        tail = layout.suffix if layout.suffix else layout.ending
        rendered_fragments.append("\n".join(lines_out) + tail)
    if not any_content:
        return "", ()
    return "".join(rendered_fragments), tuple(expected_openers)


def _apply_newline(text: str, newline: str) -> str:
    """Convert line breaks in `text` to `newline`, keeping termination."""
    normalized = constants.LINE_BREAK.sub("\n", text)
    return normalized if newline == "\n" else normalized.replace("\n", newline)


def compose_comment(
    address: str,
    anchor: str,
    base: str,
    sides: Mapping[str, str],
    *,
    wrap_width: int = DEFAULT_WRAP_WIDTH,
    newline: str = "\n",
) -> str:
    """Wrap-aware three-way merge over projected comment token streams.

    Unifies wrap-equivalent sides first via `unify_wraps`, adopts a single
    rewrapping donor when lines fit within `wrap_width`, coalesces pure
    deletions overlapping only on `SOFT_SEP` tokens, and falls back to
    line-based `compose` when `base` or an active side cannot be spliced.
    """
    validate_wrap_width(wrap_width)
    if not sides:
        return base
    unified = unify_wraps(address, anchor, sides, wrap_width=wrap_width)
    if len(set(unified.values())) == 1:
        return _finish_comment(next(iter(unified.values())), base, newline)
    if base == "":
        return compose(base, unified, newline=newline)

    base_proj = project_comment(address, anchor, base)
    base_key = wrap_key_of(base_proj)
    side_projs = {
        role: project_comment(address, anchor, text) for role, text in unified.items()
    }
    side_keys = {role: wrap_key_of(proj) for role, proj in side_projs.items()}
    if not base_proj.valid_comment or not base_proj.can_splice:
        return compose(base, unified, newline=newline)
    if any(
        text == ""
        or (side_projs[role].valid_comment and not _has_content(side_projs[role]))
        for role, text in unified.items()
    ):
        return compose(base, unified, newline=newline)

    edited_roles = [role for role in sorted(unified) if side_keys[role] != base_key]
    rewrappers = [
        role
        for role in sorted(unified)
        if side_keys[role] == base_key and unified[role] != base
    ]
    if len(edited_roles) == 1 and not rewrappers:
        return _finish_comment(unified[edited_roles[0]], base, newline)
    base_env = envelope_core(base_proj)
    valid_edited_envs = {
        envelope_core(side_projs[role])
        for role in edited_roles
        if side_projs[role].valid_comment
    }
    if any(env != base_env for env in valid_edited_envs):
        parties = ", ".join(sorted({*edited_roles, *rewrappers}))
        raise CannotCompose(f"conflicting comment envelopes from {parties}")
    if any(
        not side_projs[role].valid_comment or not side_projs[role].can_splice
        for role in edited_roles
    ):
        fallback = compose(base, unified, newline=newline)
        if fallback and not project_comment(address, anchor, fallback).valid_comment:
            raise CannotCompose("merged comment failed syntax projection")
        return fallback

    merge_roles = sorted({*edited_roles, *rewrappers})
    stream, edited_runs, crossed_runs, multi_rewrap_runs = _merge_projection_streams(
        base_proj, side_projs, merge_roles
    )
    rendered, expected_openers = _render_projected_fragments(
        base_proj,
        stream,
        edited_runs,
        crossed_runs,
        multi_rewrap_runs,
        address=address,
        anchor=anchor,
        wrap_width=wrap_width,
    )
    result = _finish_comment(rendered, base, newline)
    if result:
        result_proj = project_comment(address, anchor, result)
        if not result_proj.valid_comment:
            raise CannotCompose("merged comment failed syntax projection")
        result_openers = tuple(
            (layout.delimiter.kind, layout.delimiter.opener, layout.delimiter.closer)
            for layout in result_proj.fragments
        )
        if result_openers != expected_openers:
            raise CannotCompose("merged comment changed delimiter opener")
    return result


# TODO: hand the message to the place the refusal is recorded on, or stop
# building it -- both catches in `desk/evaluate/passes.py` discard it.
class CannotCompose(Exception):
    """Two sides' edits met under the rule `compose` states, so no composition exists.

    !! RAISED, NOT RETURNED AS A SENTINEL, so a caller cannot mistake a refusal
    for text. A composed paragraph and "no composition" are different kinds of
    answer, and an empty string is a legal paragraph -- `drop`'s.

    The message names the base lines the meeting edits span and their proposers.
    `desk/evaluate/passes.py` catches the refusal without reading the message;
    only the tests read it.
    """


def compose(base: str, sides: dict[str, str], *, newline: str = "\n") -> str:
    """The base with each distinct edit applied once, unless edits compete.

    ! A SIDE THAT CHANGED NOTHING AT A SPAN IS NOT A PARTY TO IT. Only a side's
    non-`equal` opcodes are its edits, so three roles of which one edited
    compose to that one's text.

    Args:
        base: the paragraph before any of these edits. !! IT MUST BE THE TEXT
            THE RUN SEEDED, never a `raw_text` that came back on a mark -- a
            check that reads its base off the thing it is checking cannot
            disagree with it.
        sides: a name for each side -> that side's proposed text, a whole
            paragraph as raw text: a role's `change`, or one mark's text when
            a role's own marks compose.
        newline: the line ending written on every break of the composed result.
            Line breaks in `base` and every side are normalised to LF before
            diffing so mixed inputs never produce phantom CR token edits.

    Returns:
        The composed paragraph. An empty `sides` returns `base` unchanged --
        nothing was proposed, so nothing is applied.

    ! AN EDIT IS A SPAN OF WORDS. Each side is diffed against the base by
    line, and each run of rewritten lines again by token -- a line end, a
    run of other whitespace, a word, or one other character -- so an edit is
    the base tokens it replaces and the tokens it puts there. A line added or
    removed whole stays one edit at a line's edge. Only the texts are read, so
    edits compose alike whoever filed them.

    Equal edits share a base span and replacement tokens. They apply once;
    their proposer names remain available if a different edit conflicts.

    ! TWO DIFFERENT EDITS MEET where the base tokens they change overlap,
    where two inserts sit at one position, or where one inserts strictly
    inside the tokens the other changes. Two inserts at one position have no
    order; anywhere else the base gives the order, so edits on neighbouring
    words or lines compose.

    ! AN UNTERMINATED PARAGRAPH IS DIFFED AS IF TERMINATED. A `raw_text` ends
    without a newline, so a line added after it would otherwise read as a
    rewrite of the last line, and meet an edit on the line above it. The
    newline is added to the base and to every side for the diff, and taken off
    the composed paragraph again.

    Raises:
        CannotCompose: different edits met, naming the base lines the first
            meeting pair spans and every proposer of those edits.
    """
    if not sides:
        return base
    base = constants.LINE_BREAK.sub("\n", base)
    sides = {role: constants.LINE_BREAK.sub("\n", side) for role, side in sides.items()}
    terminated = not base or base.endswith("\n")
    if not terminated:
        base += "\n"
        sides = {role: (side + "\n" if side else "") for role, side in sides.items()}
    composed = _compose_tokens(base, sides)
    if not terminated:
        composed = composed.removesuffix("\n")
    return composed if newline == "\n" else composed.replace("\n", newline)


#: A token, as `compose` diffs rewritten lines: a line end, a run of other
#: whitespace, a word, or one other character. Every character of a text
#: falls in exactly one, so joining a text's tokens gives the text back.
_TOKEN = re.compile(r"\n|[^\S\n]+|\w+|[^\w\s]")

#: One distinct edit: its proposers, base token span, and replacement tokens.
_Edit = tuple[frozenset[str], int, int, tuple[str, ...]]


def _meet(a: _Edit, b: _Edit) -> bool:
    """Whether two sides' edits meet, under the rule `compose` states."""
    _, a1, a2, _ = a
    _, b1, b2, _ = b
    if a1 == a2 and b1 == b2:
        return a1 == b1
    if a1 == a2:
        return b1 < a1 < b2
    if b1 == b2:
        return a1 < b1 < a2
    return a1 < b2 and b1 < a2


def _compose_tokens(base: str, sides: dict[str, str]) -> str:
    """`compose` over a base whose every line ends in a newline, the last included."""
    base_lines = lines_keepends(base)
    base_tokens = _TOKEN.findall(base)
    # The token index each base line starts at, and one past the last line.
    starts = [0]
    for line in base_lines:
        starts.append(starts[-1] + len(_TOKEN.findall(line)))
    by_operation: dict[tuple[int, int, tuple[str, ...]], set[str]] = {}
    for role in sorted(sides):
        side_lines = lines_keepends(sides[role])
        # `autojunk=False` keeps SequenceMatcher from dropping repeated lines or
        # tokens at 200+ items and widening disjoint edits into false conflicts.
        lines = difflib.SequenceMatcher(None, base_lines, side_lines, autojunk=False)
        for tag, i1, i2, j1, j2 in lines.get_opcodes():
            if tag == "equal":
                continue
            tokens = _TOKEN.findall("".join(side_lines[j1:j2]))
            at = starts[i1]
            if tag != "replace":
                operation = (at, starts[i2], tuple(tokens))
                by_operation.setdefault(operation, set()).add(role)
                continue
            words = difflib.SequenceMatcher(
                None, base_tokens[at : starts[i2]], tokens, autojunk=False
            )
            for word_tag, a1, a2, b1, b2 in words.get_opcodes():
                if word_tag != "equal":
                    operation = (at + a1, at + a2, tuple(tokens[b1:b2]))
                    by_operation.setdefault(operation, set()).add(role)
    edits: list[_Edit] = [
        (frozenset(roles), i1, i2, tokens)
        for (i1, i2, tokens), roles in by_operation.items()
    ]
    for i, a in enumerate(edits):
        for b in edits[i + 1 :]:
            if len(a[0] | b[0]) > 1 and _meet(a, b):
                first = bisect.bisect_right(starts, min(a[1], b[1])) - 1
                last = bisect.bisect_right(starts, max(a[2], b[2]) - 1) - 1
                raise CannotCompose(
                    f"base lines {first + 1}-{max(first, last) + 1} were edited by "
                    f"{', '.join(sorted(a[0] | b[0]))} -- no composition"
                )
    # An insert at a position goes before a rewrite that starts there.
    edits.sort(key=lambda edit: (edit[1], edit[1] != edit[2]))
    out: list[str] = []
    at = 0
    for _role, i1, i2, tokens in edits:
        out.extend(base_tokens[at:i1])
        out.extend(tokens)
        at = i2
    out.extend(base_tokens[at:])
    return "".join(out)


def _conflict_spans(
    opcodes: dict[str, list[_Opcode]], roles: list[str]
) -> list[tuple[int, int]]:
    """Every base-line span at least one side edits, merged where they touch.

    One side's edited span can overlap another's without the two agreeing on
    where it starts or ends; merging keeps `_side_slice` from ever having to
    cut a non-`equal` opcode in half, since every span this returns is grown
    to the full extent of every opcode that falls inside it.
    """
    spans = [
        (i1, i2)
        for role in roles
        for tag, i1, i2, _j1, _j2 in opcodes[role]
        if tag != "equal"
    ]
    if not spans:
        return []
    spans.sort()
    merged = [list(spans[0])]
    for start, end in spans[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(start, end) for start, end in merged]


def _touching_roles(
    opcodes: dict[str, list[_Opcode]], roles: list[str], start: int, end: int
) -> list[str]:
    """Roles that edit the base span from `start` to `end`, in `roles` order.

    A non-`equal` opcode counts when it overlaps the half-open range
    `[start, end)`; an insert counts at any position from `start` to `end`
    inclusive.

    A role missing from the result left this span identical to `base` -- its
    content there is the base text, so the conflict span says nothing about
    it and a reader reconstructing that role's side uses `base`.
    """
    touching = []
    for role in roles:
        for tag, i1, i2, _j1, _j2 in opcodes[role]:
            if tag == "equal":
                continue
            if i1 == i2:
                if start <= i1 <= end:
                    touching.append(role)
                    break
            elif i1 < end and i2 > start:
                touching.append(role)
                break
    return touching


def _side_slice(
    base_lines: list[str],
    side_lines: list[str],
    opcodes: list[_Opcode],
    start: int,
    end: int,
) -> list[str]:
    """One role's content for base span `[start, end)`.

    Walks that role's own opcodes -- which partition the whole base range --
    keeping only the ones overlapping this span. An `equal` opcode is safe to
    clip to an arbitrary sub-range, since it is a line-for-line
    correspondence with `base`; a non-`equal` opcode is never partial here,
    because `_conflict_spans` already grew `[start, end)` to the full extent
    of every opcode inside it.

    An `insert` opcode has `i1 == i2` and is tested the way `_touching_roles`
    tests it -- `start <= i1 <= end`, the closed test a zero-width position
    needs. The half-open test the other opcodes take (`i2 <= start or
    i1 >= end`) would skip an insert at either edge of the span, and a span
    that holds only an insert is all edge.

    The two tests cannot meet at one span's edge: `_conflict_spans` merges
    whenever `start <= merged[-1][1]`, so no two spans it returns are adjacent,
    and an insert at a shared boundary cannot be claimed by both.
    """
    out = []
    for tag, i1, i2, j1, j2 in opcodes:
        if tag == "equal":
            if i2 <= start or i1 >= end:
                continue
            out.extend(base_lines[max(i1, start) : min(i2, end)])
            continue
        if i1 == i2:
            if not start <= i1 <= end:
                continue
        elif i2 <= start or i1 >= end:
            continue
        out.extend(side_lines[j1:j2])
    return out
