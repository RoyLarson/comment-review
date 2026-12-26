"""The middle's artifacts on disk: the shared loads and saves, and nothing between.

    load_binder(path)   -> (Binder | None, problems)
    load_copy(path)     -> (the edit_copy wire dict, problems)
    decode_copy(path, raw) -> (EditCopy | None, problems)
    load_proof(path)    -> (MasterProof | None, problems)
    load_topology(path) -> (list[Stage] | None, problems)
    load_human_ledger(path) -> (HumanLedger, problems)
    decode_proof(path, raw) -> (MasterProof | None, problems)
    load_batch(path)    -> (role -> slots, problems)
    load_value(path)    -> (any JSON value, problems)      a role's answers, the rulings
    load_text(path)     -> (the text | None, problems)     the jacket's text
    repo_root_of(repo, read_froms) -> Path | None
    format_json(data, *, indent=2, default=None) -> str
    save_text(path, text)   UTF-8 text through `write_raw`, endings untouched
    save_json(path, data)   two-space JSON through `save_text`, endings untouched
    save_proof(path, proof), save_batch(path, batch)
    save_wire(path, copy)   a role's copy mid-fill, every slot kept

Raw JSON exists at the load and the save only, and each load is three steps: the read
is this module's, the decode is `machine.json_object.object_of`'s, and whether the
object is the artifact it claims is the container's. `load_value` decodes with
`json.loads` itself, because its value need not be an object. A command that reads
through here refuses a file in one wording, and a change to the read is one edit.
"""

import json
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any, TypeVar

from comment_review import exceptions
from comment_review.binder.binder import Binder
from comment_review.desk.proof.chief_copy import ChiefCopy
from comment_review.desk.proof.edit_copy import EditCopy
from comment_review.desk.proof.master_proof import MasterProof
from comment_review.desk.stages import Stage
from comment_review.desk.topology import read as read_topology
from comment_review.flows.human import HumanLedger, read_human_ledger
from comment_review.machine.json_object import object_of
from comment_review.machine.repo import write_raw


def _read_utf8(path: Path) -> tuple[str | None, Exception | None]:
    """Read UTF-8 text from `path`, returning `(None, err)` on `READ_ERRORS`."""
    try:
        return path.read_text(encoding="utf-8"), None
    except exceptions.READ_ERRORS as err:
        return None, err


def load_text(path: Path) -> tuple[str | None, list[str]]:
    """The file's text, or the one reason there is none."""
    text, err = _read_utf8(path)
    if text is None:
        return None, [f"cannot read {path}: {err}"]
    return text, []


def _object(path: Path, noun: str) -> tuple[dict | None, list[str]]:
    """The file as a JSON object, or every reason it is not one -- read, then decode."""
    text, why = load_text(path)
    if text is None:
        return None, why
    loaded, problem = object_of(text, noun)
    if problem:
        return None, [f"{path} is {problem}"]
    return loaded, []


def load_value(path: Path) -> tuple[object, list[str]]:
    """The file as any JSON value, or the reason there is none.

    A role's answered batch and the chief's rulings are lists, which
    `object_of` refuses by design; the shape is the caller's question.
    """
    text, why = load_text(path)
    if text is None:
        return None, why
    try:
        return json.loads(text), []
    except ValueError as err:
        return None, [f"{path} is not JSON: {err}"]


def load_binder(path: Path) -> tuple[Binder | None, list[str]]:
    """One binder off disk, or every reason it is not one."""
    loaded, why = _object(path, "binder")
    if loaded is None:
        return None, why
    return Binder.deserialize(str(path), loaded)


def load_copy(path: Path) -> tuple[dict, list[str]]:
    """One edit_copy off disk as its wire dict, or `({}, why)`.

    ! A copy loads as its wire dict, not as an `EditCopy`. `commands/collate.py`
    parses the copies itself and reports each refusal beside the role that owes
    it, and `flows.fill` mutates the dicts in place; a loader that parsed them
    here would parse them twice and refuse them once, in the wrong place.
    """
    loaded, why = _object(path, "edit_copy")
    return (loaded, []) if loaded is not None else ({}, why)


def load_chief_copy(path: Path) -> tuple[ChiefCopy | None, list[str]]:
    """One post-fold `ChiefCopy` off disk, or every reason it is not one."""
    loaded, why = _object(path, "chief_copy")
    if loaded is None:
        return None, why
    return ChiefCopy.deserialize(str(path), loaded)


_T = TypeVar("_T")


def _decode(
    path: Path,
    raw: bytes,
    noun: str,
    deserialize: Callable[[str, object], tuple[_T | None, list[str]]],
) -> tuple[_T | None, list[str]]:
    """Decode raw UTF-8 bytes as a JSON object and validate with `deserialize`."""
    try:
        text = raw.decode("utf-8")
    except exceptions.READ_ERRORS as err:
        return None, [f"cannot read {path}: {err}"]
    loaded, problem = object_of(text, noun)
    if problem:
        return None, [f"{path} is {problem}"]
    return deserialize(str(path), loaded)


def decode_chief_copy(path: Path, raw: bytes) -> tuple[ChiefCopy | None, list[str]]:
    """Decode raw UTF-8 bytes as a post-fold `ChiefCopy` at `path`, or problems."""
    return _decode(path, raw, "chief_copy", ChiefCopy.deserialize)


def load_proof(path: Path) -> tuple[MasterProof | None, list[str]]:
    """One master proof off disk, or every reason it is not one."""
    loaded, why = _object(path, "master_proof")
    if loaded is None:
        return None, why
    return MasterProof.deserialize(str(path), loaded)


def decode_copy(path: Path, raw: bytes) -> tuple[EditCopy | None, list[str]]:
    """Decode raw UTF-8 bytes as an edit copy at `path`, or return problems."""
    return _decode(path, raw, "edit_copy", EditCopy.deserialize)


def decode_proof(path: Path, raw: bytes) -> tuple[MasterProof | None, list[str]]:
    """Decode raw UTF-8 bytes as a master proof at `path`, or return problems."""
    return _decode(path, raw, "master_proof", MasterProof.deserialize)


def load_batch(path: Path) -> tuple[dict[str, list], list[str]]:
    """A turn's batch off disk -- role -> its slots, as the fold wrote them.

    Returns:
        `(batch, [])`, or `({}, [why])` when the file is not an object or
        names no role's slots. A role whose value is not a list is left out.
    """
    loaded, why = _object(path, "batch")
    if loaded is None:
        return {}, why
    batch = {
        role: list(slots) for role, slots in loaded.items() if isinstance(slots, list)
    }
    if not batch:
        return {}, [f"{path} names no role's slots"]
    return batch, []


def load_topology(path: Path) -> tuple[list[Stage] | None, list[str]]:
    """One topology TOML file off disk, or every reason it will not load."""
    text, err = _read_utf8(path)
    if text is None:
        return None, [f"{path}: cannot be read: {err}"]
    stages, problem = read_topology(text)
    if problem:
        return None, [f"reads  {problem}"]
    return stages, []


def load_human_ledger(path: Path) -> tuple[HumanLedger, list[str]]:
    """The three-table TOML `human.toml` ledger off disk, or read problems."""
    text, err = _read_utf8(path)
    if text is None:
        if isinstance(err, OSError) and err.filename:
            return HumanLedger(), [str(err)]
        return HumanLedger(), [f"cannot read {path}: {err}"]
    ledger, problems = read_human_ledger(text, str(path))
    if problems:
        return HumanLedger(), problems
    return ledger, []


def repo_root_of(repo: str | None, read_froms: Iterable[object] = ()) -> Path | None:
    """Return `Path(repo)`, else the first non-empty `root` in `read_froms`."""
    if repo:
        return Path(repo)
    for read_from in read_froms:
        if isinstance(read_from, Mapping):
            root = read_from.get("root")
            if isinstance(root, str) and root:
                return Path(root)
    return None


def save_text(path: Path, text: str) -> None:
    """Write UTF-8 text through `write_raw`, endings untouched."""
    write_raw(path, text)


def format_json(
    data: object,
    *,
    indent: int = 2,
    default: Callable[[Any], Any] | None = None,
) -> str:
    """Render `data` as indented JSON through the one shared encoder."""
    return json.dumps(data, indent=indent, default=default)


def save_json(path: Path, data: object) -> None:
    """The one dump: two-space JSON through `save_text`, endings untouched."""
    save_text(path, format_json(data))


def save_proof(path: Path, proof: MasterProof) -> None:
    """The proof as JSON at `path` -- the container's own `serialize`, dumped here."""
    save_json(path, proof.serialize())


def save_batch(path: Path, batch: dict[str, list[dict]]) -> None:
    """A turn's batch as JSON at `path` -- role -> slots, as the fold shaped them."""
    save_json(path, batch)


def save_wire(path: Path, copy: dict) -> None:
    """A role's copy as its wire dict at `path`, every slot kept.

    ! The dict, not a parsed `EditCopy`. `EditCopy.serialize` writes each sheet through
    `Sheet.serialize`, which writes only the rulings -- a copy mid-fill holds slots
    nobody has ruled on yet, and parsing it to save it would drop every one.
    `commands/mark.py` writes the dict `load_copy` returned, with one ruling placed on
    it or withdrawn from it.
    """
    save_json(path, copy)
