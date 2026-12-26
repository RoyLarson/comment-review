"""Fill -- place one role's ruling on its edit copy, in place.

    fill(copy, entry, root) -> (the entry as placed, []) or (None, problems)
    admitted(copy) -> (the copy's identity table, []) or ({}, problems)
    place_on_the_page(copies, address, root, imprints)
                         -> (that sheet's marks, a slot, []) or (None, {}, problems)
    marks_on(copy) -> every entry on it that parses as a mark
    quoted_sources(root, sources) -> each source with its `verbatim` read in
    withdraw(copy, address, instruction, quote) -> one placed ruling taken back
    read_at_value(value) -> `value`, or the normalized file text for `@path`

A placed ruling is admitted as `collate` admits a copy: the copy as it would
stand with the ruling on it goes through `flows.verify.admit`, and a finding at
a place the ruling touches refuses it. So the instruction is held to the copy's
own `admits`, each source is verified against the cited line, each address must
resolve, and the trial fold reads the mark's row and composes it with the
role's other marks there. `admit` is given no binder, so no place is required of
the copy and coverage is not asked; and no stage label or row, so the copy's own
`stage` and `admits` are what bind.

!! It does the placing a role would otherwise script for itself: it finds the
slot by address, sets the fields the role decided, builds `change` by
substituting the false clause inside the slot's `raw_text`, and inserts a
second entry for a second ruling. `commands/mark.py` exposes it.

!! One ruling per call, and it writes nothing until every check has passed.
The entry is built whole -- placed, derived, quoted -- and then read into its
type by `desk.proof.mark.read_mark`, the same boundary the fold applies, and
admitted; only a mark that parses and is admitted lands on the copy. A
refusal leaves the copy exactly as it was, so a role reads the reasons and
calls again.

! Where a ruling lands is decided by what the copy already holds at the address:

    an untouched slot        filled in place -- the seeded dict object itself
    a slot already ruled     a second entry, inserted right after it, seeded
                             from the first's own anchor and raw_text -- or
                             from the page, where that ruling's row wrote its
                             own raw_text and the first no longer holds the
                             paragraph as the page has it
    no slot, a real place    appended to that page's sheet with the page's own
                             anchor and raw_text at that place -- empty at an
                             empty place, which the binder does not carry, and
                             the page's prose at an `f` place, which no role
                             is handed. The base is the page's, never the
                             role's own entry -- the rule the fold holds a
                             place's base to, applied one layer up.
    no slot, no such page    refused
    no slot, no such place   refused -- the page carries every place, absent
                             and present, so a cue it does not hold names
                             nothing there

The three "no slot" rows are `place_on_the_page`, which `fill` calls where
the copy holds no slot at the address, and `_seeded_beside` calls where the
ruling already there wrote its own `raw_text`.

!! The copy is placed on and saved as a wire dict, never an `EditCopy`.
`flows.proof_io.save_wire` says why: a role's copy mid-fill holds slots nobody has
ruled on, and `Sheet.serialize` writes only the rulings, so parsing the copy to save
it would drop every null slot -- the coverage the seeded shape exists to keep. It is
read as an `EditCopy` by `admitted`, for its pages' identity, and the copy with
the ruling placed on it is read as one for `admit`.

! The flow reads the checkout and the desk does not. `desk.marks.rules.derived_change`
is the pure half -- the paragraph and the claim in, the change out -- and the
cited line is read here, through `machine.repo.read_raw`, the same reader and
the same splitter `desk.collator.source_problems` will check the result with.
"""

from collections.abc import Mapping
from pathlib import Path

from comment_review import constants
from comment_review.desk.collator import (
    Cache,
    CueLookup,
    address_path_escapes,
    cite_address,
    cite_at,
)
from comment_review.desk.marks.rules import derived_change
from comment_review.desk.marks.table import INSTRUCTIONS, Row
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.desk.proof.mark import (
    ROLE_FIELDS,
    BlankMark,
    Instruction,
    Mark,
    filled,
    mark_type,
    read_mark,
    untouched,
)
from comment_review.desk.proof.source import entry_problems
from comment_review.desk.stages import not_dealt
from comment_review.exceptions import READ_ERRORS
from comment_review.flows.on_the_page import PageCache
from comment_review.flows.on_the_page import cue_lookup as make_cue_lookup
from comment_review.flows.page_for import page_of
from comment_review.flows.read_diagnostics import format_failure
from comment_review.flows.reading_context import admit_pages
from comment_review.flows.verify import admit, matter_mark_problem
from comment_review.machine.repo import can_escape, read_raw
from comment_review.reading.addresser import (
    cue_of,
    holds_carriage_return,
    unflatten,
)
from comment_review.reading.context import Imprint
from comment_review.reading.diagnostics import ReadFailure

#: The prefix that says "read this value from a file".
FROM_FILE = "@"

#: Every known instruction name, sorted for argparse choices.
INSTRUCTION_NAMES: tuple[str, ...] = tuple(sorted(INSTRUCTIONS))

#: Every claim key any type names, in the order `docs/the-mark.md` lists the
#: instructions. Each is a flag; which ones an instruction accepts is its
#: type's `claim_all`.
CLAIM_FLAGS: tuple[str, ...] = tuple(
    dict.fromkeys(key for name in INSTRUCTIONS for key in mark_type(name).claim_all)
)


def prose_claim_flags(instruction: str | None) -> tuple[str, ...]:
    """Return prose claim flags for `instruction`, excluding locators and `shape`."""
    if not instruction or instruction not in INSTRUCTIONS:
        return ()
    spec = mark_type(Instruction(instruction))
    return tuple(
        key
        for key in spec.claim_all
        if key != spec.names_destination and key != "shape"
    )


def build_entry(
    address: str,
    instruction: str,
    claim_values: Mapping[str, str | None],
    *,
    reason: str | None = None,
    change: str | None = None,
    raw_text: str | None = None,
    sources: list[dict] | None = None,
) -> tuple[dict, list[str]]:
    """Build a ruling entry for `fill`, or report flags the row refuses."""
    kind = Instruction(instruction)
    spec = mark_type(kind)
    row = INSTRUCTIONS[kind]
    given = {key: value for key, value in claim_values.items() if value is not None}
    stray = sorted(set(given) - set(spec.claim_all))
    if stray:
        return {}, [
            f"{instruction} carries no {', '.join('--' + k for k in stray)}"
            + (
                f" -- its claim is {', '.join('--' + k for k in spec.claim_all)}"
                if spec.claim_all
                else " -- it carries no claim"
            )
        ]
    problems: list[str] = []
    if change is not None and not spec.owes_change:
        problems.append(f"{instruction} takes no --change")
    if raw_text is not None and not row.carries_raw_text:
        problems.append(f"{instruction} takes no --raw-text")
    if problems:
        return {}, problems
    entry: dict = {"address": address, "instruction": instruction}
    if given:
        entry["claim"] = given
    if reason is not None:
        entry["reason"] = reason
    if change is not None:
        entry["change"] = change
    if raw_text is not None:
        entry["raw_text"] = raw_text
    if sources:
        entry["sources"] = sources
    return entry, []


def read_at_value(value: str) -> tuple[str | None, str]:
    """Return `value`, or the normalized file text when `value` names `@path`.

    A lone `@` is kept literally; `@<path>` reads strict UTF-8 text from
    `<path>`, strips a leading UTF-8 BOM, normalizes CRLF/CR line breaks to LF
    so clauses compare against `raw_text`, and strips a single trailing LF added
    by editors. Returns `(None, reason)` when reading fails.
    """
    if not (value.startswith(FROM_FILE) and len(value) > 1):
        return value, ""
    path = Path(value[1:])
    try:
        text = read_raw(path)
    except READ_ERRORS as err:
        return None, f"cannot read {path}: {err}"
    text = constants.without_mark(text)
    text = constants.LINE_BREAK.sub("\n", text)
    if text.endswith("\n"):
        text = text[:-1]
    return text, ""


def _slots_at(copy: dict, address: str) -> tuple[list | None, list[int]]:
    """The sheet's `marks` list holding `address`, and all matching indices."""
    for sheet in copy.get("sheets", []):
        if not isinstance(sheet, dict):
            continue
        marks = sheet.get("marks")
        if not isinstance(marks, list):
            continue
        hits = [
            i
            for i, entry in enumerate(marks)
            if isinstance(entry, dict) and entry.get("address") == address
        ]
        if hits:
            return marks, hits
    return None, []


def _sheet_for(copy: dict, address: str) -> tuple[list | None, str]:
    """The `marks` list of the sheet whose page `address` names.

    Returns that sheet's own path alongside it, or `(None, "")` if no
    sheet names the page at all.
    """
    name = cue_of(address).path
    if not name:
        return None, ""
    sheets = [s for s in copy.get("sheets", []) if isinstance(s, dict)]
    by_path = {str(s.get("path", "")): s for s in sheets}
    path = unflatten(name, list(by_path))
    if not path:
        return None, ""
    marks = by_path[path].get("marks")
    return (marks if isinstance(marks, list) else None), path


def admitted(copy: dict) -> tuple[dict[str, Imprint], list[str], list[str]]:
    """The copy's identity table, admitted once for one `fill` or `withdraw`.

    The copy is read as an `EditCopy` for its sheets alone; `fill` goes on
    placing the ruling on the wire dict, which is what is saved.

    Returns:
        `(the table, [], [])`; or `({}, why the copy does not read, [])`; or
        `({}, [], why a page identity it claims will not admit)` -- an input
        that cannot be read, which `commands/mark.py` exits 2 for.
    """
    parsed, why = EditCopy.deserialize("edit_copy", copy)
    if parsed is None:
        return {}, why, []
    imprints, unadmitted = admit_pages((f"edit_copy: {parsed.role}", parsed.sheets))
    return imprints, [], [one.text for one in unadmitted]


def _place_with_lines(
    copies: list[dict],
    address: str,
    root: Path | None,
    imprints: Mapping[str, Imprint],
) -> tuple[list | None, dict, int, list[str]]:
    """Locate an unseeded place's sheet, blank slot, and counted line length."""
    if holds_carriage_return(address):
        return None, {}, 0, [f"{address!r} holds a carriage return"]
    found = next(
        (
            (marks, rel)
            for copy in copies
            for marks, rel in [_sheet_for(copy, address)]
            if marks is not None
        ),
        None,
    )
    if found is None:
        return None, {}, 0, [f"{address} names a page this copy has no sheet for"]
    marks, rel = found
    if root is None:
        return None, {}, 0, [f"{address}: no checkout to resolve its page against"]
    page = page_of(root / rel, rel=rel, reading_context=imprints[rel].reading)
    if isinstance(page, ReadFailure):
        return None, {}, 0, [f"{address}: {format_failure(page, path=rel)}"]
    cue = cue_of(address).cue
    if cue not in page.cues.places:
        return None, {}, 0, [f"{address} names no place on that page"]
    paragraph = next((p for p in page.paragraphs if cue_of(p.address).cue == cue), None)
    raw_text = paragraph.raw_text if paragraph is not None else ""
    lines = paragraph.lines if paragraph is not None else 0
    slot = BlankMark(address, page.cues.anchor_of(cue), raw_text)
    return marks, slot.serialize(), lines, []


def place_on_the_page(
    copies: list[dict],
    address: str,
    root: Path | None,
    imprints: Mapping[str, Imprint],
) -> tuple[list | None, dict, list[str]]:
    """The sheet an address with no slot belongs on, and a slot seeded from the page.

    Args:
        copies: one role's copies as wire dicts -- every caller passes one. The
            first whose sheets name the address's page is the one used.
        address: `path@cue`, a place none of `copies` holds a slot for.
        root: the checkout the page is read from, or None.
        imprints: the copy's identity table, as `admitted` returns it; the
            page is read under its sheet's admitted reading.

    Returns:
        `(that sheet's marks list, the seeded slot, [])`, the slot carrying the
        page's own anchor and `raw_text` at that place, and not yet on the
        sheet. Or `(None, {}, [messages])` where no copy has a sheet for the
        page, there is no checkout, the page cannot be read, or the page
        carries no such place.
    """
    marks, slot, _lines, why = _place_with_lines(copies, address, root, imprints)
    return marks, slot, why


def quoted_sources(
    root: Path | None,
    sources: object,
    *,
    cache: Cache | None = None,
    cue_lookup: CueLookup | None = None,
) -> tuple[list | None, list[str]]:
    """Every source with its `verbatim` filled from the cited line or cue.

    A source already carrying `verbatim` is kept as given. For `path:line`,
    `verbatim` is read from that exact starting line and stripped. For
    `path@cue`, `verbatim` is taken from the place's text, or from its
    non-sentinel anchor when the place holds no text.
    """
    if not isinstance(sources, list):
        return None, ["`sources` must be a list of `{cite, verbatim}` objects"]
    out: list = []
    line_cache: Cache = {} if cache is None else cache
    active_lookup: CueLookup | None = cue_lookup
    for i, source in enumerate(sources, 1):
        shape = entry_problems(f"source {i}", source, completing=True)
        if shape:
            return None, shape
        assert isinstance(source, dict)
        cite = source.get("cite")
        assert isinstance(cite, str)
        if filled(source.get("verbatim")):
            out.append(dict(source))
            continue
        parsed = cite_at(cite)
        if parsed is not None:
            path, lineno = parsed
            if can_escape(path):
                return None, [
                    f"source {i}: `cite` {cite!r} names a path outside the checkout"
                ]
            if root is None:
                return None, [
                    f"source {i}: `cite` {cite!r} carries no `verbatim` and there is"
                    " no checkout to read the line from"
                ]
            if path not in line_cache:
                try:
                    line_cache[path] = tuple(
                        constants.text_lines(read_raw(root / path))
                    )
                except READ_ERRORS:
                    line_cache[path] = None
            lines = line_cache[path]
            if lines is None:
                return None, [
                    f"source {i}: `cite` {cite!r} does not resolve -- the file "
                    "cannot be read"
                ]
            if lineno > len(lines):
                return None, [
                    f"source {i}: `cite` {cite!r} names a line past the end of the file"
                ]
            verbatim = lines[lineno - 1].strip()
            if not verbatim:
                return None, [
                    f"source {i}: the line {cite!r} names is blank; give `verbatim`"
                ]
            out.append({**source, "verbatim": verbatim})
            continue
        addr = cite_address(cite)
        if addr is None:
            return None, [
                f"source {i}: `cite` {cite!r} is not `path:line` or `path@cue`"
            ]
        addr_path, _cue = addr
        if address_path_escapes(addr_path):
            return None, [
                f"source {i}: `cite` {cite!r} names a path outside the checkout"
            ]
        if root is None:
            return None, [
                f"source {i}: `cite` {cite!r} carries no `verbatim` and there is no "
                "checkout to resolve the cue from"
            ]
        if active_lookup is None:
            active_lookup = make_cue_lookup([], root, {})
        resolved, why = active_lookup(cite)
        if resolved is None:
            return None, [f"source {i}: `cite` {cite!r} does not resolve -- {why}"]
        if filled(resolved.text):
            verbatim = resolved.text.strip()
        elif resolved.has_real_anchor:
            verbatim = resolved.anchor.strip()
        else:
            verbatim = ""
        if not verbatim:
            return None, [
                f"source {i}: the place {cite!r} holds no text; give `verbatim`"
            ]
        out.append({**source, "verbatim": verbatim})
    for i, source in enumerate(out, 1):
        shape = entry_problems(f"source {i}", source)
        if shape:
            return None, shape
    return out, []


def marks_on(copy: dict) -> list[Mark]:
    """Every entry on this copy that parses as a mark, in sheet then mark order.

    A slot nobody ruled on is not one, and neither is an entry the parse
    refuses -- `flows.mark_errors` is what names those, and a walk that has to
    read what a role already placed is not the place to name them again.
    """
    out: list[Mark] = []
    for sheet in copy.get("sheets", []):
        if not isinstance(sheet, dict):
            continue
        for entry in sheet.get("marks") or []:
            if untouched(entry):
                continue
            mark, _why = read_mark("", entry)
            if mark is not None:
                out.append(mark)
    return out


def _row_of(named: object):
    """The row a placed entry's `instruction` names, or None if it names none."""
    if isinstance(named, str) and named in INSTRUCTIONS:
        return INSTRUCTIONS[Instruction(named)]
    return None


def _seeded_beside(
    copy: dict,
    slot: dict,
    address: str,
    root: Path | None,
    imprints: Mapping[str, Imprint],
) -> tuple[dict | None, list[str]]:
    """A slot seeded as the place was handed out, given a ruling already there.

    The anchor and the paragraph come off the entry already at the address,
    which is where they were copied to -- except where that entry's row wrote
    its own `raw_text`, the paragraph as it will read rather than as it stands.
    Reseeding from that would give
    the next ruling at the place a base the page never held, so the page is
    read again instead.
    """
    row = _row_of(slot.get("instruction"))
    if row is not None and row.carries_raw_text:
        marks, from_page, why = place_on_the_page([copy], address, root, imprints)
        return (from_page, []) if marks is not None else (None, why)
    return BlankMark(
        address, str(slot.get("anchor") or ""), str(slot.get("raw_text") or "")
    ).serialize(), []


def _composed_text(
    row: Row, instruction: Instruction, entry: dict, seeded: dict, change: object
) -> tuple[str | None, list[str]]:
    """The `raw_text` this mark carries -- the role's, the seed's, or a refusal.

    On a row whose `carries_raw_text` is True the field is the paragraph as
    it will read, with
    the added or moved text in, and the role writes it. A row that touches a
    destination always owes one, since the paragraph it describes is at the
    other end and nothing here stands in for it. A row that does not owes one
    only where the place already holds prose -- at an empty place the snippet
    and the paragraph as it will read are the same text. On a row that does not
    carry its own `raw_text`, a `raw_text` in the entry is refused.

    Returns:
        `(the text, [])`, or `(None, [one message])`. The text is the seeded
        paragraph for every row that composes none.
    """
    if not row.carries_raw_text:
        if "raw_text" in entry and entry["raw_text"] is not None:
            return None, [f"{seeded['address']}: {instruction} takes no `raw_text`"]
        return seeded["raw_text"], []
    given = entry.get("raw_text")
    if filled(given):
        return str(given), []
    if mark_type(instruction).owes_destination:
        return None, [
            f"{seeded['address']}: {instruction} needs `raw_text` (--raw-text)"
            " -- the destination paragraph as it will read, with the moved"
            " text in"
        ]
    if filled(seeded["raw_text"]):
        return None, [
            f"{seeded['address']} holds prose, so {instruction} there needs"
            " `raw_text` (--raw-text) -- the paragraph as it will read, with"
            " the added text in, keeping every word already there"
        ]
    return change if isinstance(change, str) else "", []


def fill(
    copy: dict,
    entry: dict,
    root: Path | None,
    imprints: Mapping[str, Imprint] | None = None,
) -> tuple[dict | None, list[str]]:
    """One ruling, placed on the copy.

    Args:
        copy: a role's edit_copy as its wire dict, as `load_copy` returns it.
            Mutated on success, and only then.
        entry: what the role decided -- `address`, `instruction`, and whichever
            of `claim`, `reason`, `sources` and `change` its row owes. `change`
            may be left out where the row quotes a clause; `derived_change`
            builds it from the slot's `raw_text`. An `anchor` here is never
            read -- a slot that has to be created takes its anchor from the
            page, not from the entry.
        root: the checkout a bare `cite` is read from, or None.
        imprints: the copy's identity table, as `admitted` returns it, where
            the caller admitted the copy; None admits it here. Either way the
            copy's pages are admitted once per call: the seed reads them under
            it, and `admit` is handed it rather than admitting them again.

    Returns:
        `(mark, [])` -- the dict now on the copy -- or `(None, [messages])` with
        the copy untouched. The messages are `read_mark`'s own wording
        where the parse is what refused, so a role learns the contract from the
        refusal.

    The admission is what decides whether the ruling stands: the trial fold
    runs its row's `reads` at every place it writes, against the pages, and a
    problem there is a refusal in the row's own words. An `add` over prose
    keeps every word of that prose in order; a `move` subtracts its snippet
    from the origin exactly once and lands a destination paragraph holding
    both.
    """
    if imprints is None:
        imprints, why, unadmitted = admitted(copy)
        if why or unadmitted:
            return None, [*why, *unadmitted]
    address = entry.get("address")
    if not filled(address):
        return None, ["names no `address`"]
    if holds_carriage_return(address):
        return None, [f"{address!r} holds a carriage return"]
    named = entry.get("instruction")
    if not isinstance(named, str) or named not in INSTRUCTIONS:
        return None, [f"`instruction` must be one of {', '.join(sorted(INSTRUCTIONS))}"]
    instruction = Instruction(named)
    row = INSTRUCTIONS[instruction]

    spec = mark_type(instruction)
    dest_key = spec.names_destination
    claim_raw = entry.get("claim")
    dest = claim_raw.get(dest_key) if dest_key and isinstance(claim_raw, dict) else ""
    places = (address, dest) if isinstance(dest, str) and dest else (address,)
    matter_why = matter_mark_problem(
        str(copy.get("role") or ""),
        instruction,
        places,
        admitted_on_matter=spec.admitted_on_matter,
        is_move=row.is_move,
    )
    if matter_why:
        return None, [f"{address}: {matter_why}"]

    marks, hits = _slots_at(copy, address)
    at = hits[-1] if hits else -1
    if marks is None:
        raw_series = copy.get("series")
        copy_series = (
            tuple(str(one) for one in raw_series)
            if isinstance(raw_series, list)
            else ()
        )
        copy_stage = str(copy.get("stage") or "")
        if copy_series:
            series_why = not_dealt(copy_stage, copy_series, 0, address, 0)
            if series_why:
                return None, [series_why]
        marks, seeded, lines, why = _place_with_lines([copy], address, root, imprints)
        if marks is None:
            return None, why
        raw_cap = copy.get("cap")
        copy_cap = (
            raw_cap if isinstance(raw_cap, int) and not isinstance(raw_cap, bool) else 0
        )
        if copy_cap:
            cap_why = not_dealt(copy_stage, (), copy_cap, address, lines)
            if cap_why:
                return None, [cap_why]
        in_place = False
    else:
        seeded, why = _seeded_beside(copy, marks[at], address, root, imprints)
        if seeded is None:
            return None, why
        in_place = untouched(marks[at])

    mark: dict = {**seeded, "instruction": named}
    # `raw_text` is not a role's field: `_composed_text` reads it off the
    # entry only for a row whose `carries_raw_text` is True.
    for key in ROLE_FIELDS:
        if key in entry and entry[key] is not None:
            mark[key] = entry[key]

    if "change" not in mark:
        derived, why = derived_change(
            instruction,
            mark.get("claim"),
            seeded["raw_text"],
            address=address,
            anchor=seeded["anchor"],
        )
        if why:
            return None, why
        if derived is None:
            if mark_type(instruction).owes_change:
                return None, [
                    f"{instruction} needs `change` -- its row quotes no clause to "
                    "derive it from"
                ]
        else:
            mark["change"] = derived

    composed, why = _composed_text(row, instruction, entry, seeded, mark.get("change"))
    if composed is None:
        return None, why
    mark["raw_text"] = composed

    pages: PageCache = {}
    if "sources" in mark:
        lookup = (
            make_cue_lookup(list(imprints), root, pages, imprints=imprints)
            if root is not None
            else None
        )
        quoted, why = quoted_sources(root, mark["sources"], cue_lookup=lookup)
        if why:
            return None, why
        mark["sources"] = quoted

    parsed, why = read_mark(address, mark)
    if parsed is None:
        return None, why

    # The admission runs last, after the parse: `read_mark` is what settles a
    # destination that is not addressable at all, and a rule asked to read
    # against a place no address names has nothing to say.
    if root is None:
        return None, [f"{address}: no checkout to admit the ruling against"]
    sheet = next(
        i
        for i, one in enumerate(copy["sheets"])
        if isinstance(one, dict) and one.get("marks") is marks
    )
    target_sheet = copy["sheets"][sheet]
    scratch_marks = list(marks)
    if in_place:
        scratch_marks[at] = dict(marks[at])
    _place(scratch_marks, at, in_place, mark)
    scratch_sheets = list(copy["sheets"])
    scratch_sheets[sheet] = {**target_sheet, "marks": scratch_marks}
    scratch = {**copy, "sheets": scratch_sheets}
    placed, why = EditCopy.deserialize("edit_copy", scratch)
    if placed is None:
        return None, why
    # Only the places this mark touches are asked about: a finding the copy
    # already held elsewhere is not this ruling's doing, and refusing it here
    # would leave the role no call that lands.
    touched = frozenset(where for where, _ in row.places(parsed))
    admission = admit([placed], root, only=touched, imprints=imprints, pages=pages)
    if admission.unadmitted or admission.problems:
        return None, [
            f"{one.address or address}: {one.message}"
            for one in (*admission.unadmitted, *admission.problems)
        ]
    return _place(marks, at, in_place, mark), []


def _place(marks: list, at: int, in_place: bool, mark: dict) -> dict:
    """`mark` placed on a sheet's `marks` list, and the dict now on it.

    An untouched slot at `at` is filled in place, the seeded dict object
    itself; otherwise the mark goes in right after `at`, or at the end where
    the sheet held no slot at the address.
    """
    if in_place:
        slot = marks[at]
        slot.clear()
        slot.update(mark)
        return slot
    marks.insert(at + 1 if at >= 0 else len(marks), mark)
    return mark


def withdraw(
    copy: dict,
    address: str,
    instruction: str,
    quote: str | None = None,
    imprints: Mapping[str, Imprint] | None = None,
) -> tuple[dict | None, list[str]]:
    """One ruling the copy holds at `address`, taken back.

    The ruling is the one placed there with this instruction; where two are,
    `quote` names it. The other rulings at the address stay as they were, and
    the slot goes with the last one. Check uses the received binder to
    determine whether that place still requires a ruling.

    Args:
        copy: a role's edit_copy as its wire dict. Mutated on success, and only
            then.
        address: `path@cue`, as the slot carries it.
        instruction: which of the seven the ruling is.
        quote: the clause a `drop`, `correct` or `patch` quotes, or the
            `change` of an instruction that quotes none.
        imprints: the copy's identity table where the caller admitted the
            copy, as `fill` takes it; None admits it here.

    Returns:
        `({}, [])` on removal, or `(None, [messages])` with the copy untouched
        where the copy's saved reading context is refused, nothing is placed,
        no ruling of the instruction is, the rulings there are not one the
        quote names, or several are and no `quote` names one.
    """
    if imprints is None:
        _, why, unadmitted = admitted(copy)
        if why or unadmitted:
            return None, [*why, *unadmitted]
    marks, here = _slots_at(copy, address)
    if marks is None:
        return None, [f"{address}: this copy holds no slot there"]
    if all(untouched(marks[i]) for i in here):
        return None, [f"{address}: nothing is placed there to withdraw"]
    named = [
        i
        for i in here
        if not untouched(marks[i]) and marks[i].get("instruction") == instruction
    ]
    if not named:
        return None, [f"{address}: no {instruction} is placed there to withdraw"]
    if quote is not None:
        named = [i for i in named if _quote_of(marks[i]) == quote]
        if not named:
            return None, [f"{address}: no {instruction} there quotes {quote!r}"]
    if len(named) > 1:
        quotes = ", ".join(repr(_quote_of(marks[i])) for i in named)
        return None, [
            f"{address}: {len(named)} rulings of {instruction} are placed there"
            f" ({quotes}); name one with --quote"
        ]
    del marks[named[0]]
    return {}, []


def _quote_of(entry: dict) -> str:
    """What names one placed ruling among others of its instruction."""
    key = mark_type(Instruction(entry["instruction"])).quotes_original
    claim = entry.get("claim")
    if key and isinstance(claim, dict):
        return str(claim.get(key, ""))
    return str(entry.get("change", ""))
