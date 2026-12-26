"""Publish partitioned proof bundles and apply staged dockets.

A published bundle holds three entries under `<bundle>/`:
    pages/<rel>          drafted pages only, no sidecars
    views/<rel>.diff*    comparison views beside their page paths
    imprimatur.json      approved `a*` and `f0` cues per drafted page

Bundles are staged in a temporary directory outside the source repository,
verified with `flows.prove_unchanged.run`, and swapped into place with
`os.replace`. This module is the sole caller of `flows.revise.pull`.
"""

import errno
import os
import shutil
import tempfile
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

from comment_review.docket.docket import Docket
from comment_review.flows import (
    imprimatur,
    proof_setter,
    proof_views,
    prove_unchanged,
    revise,
)
from comment_review.flows.transcribe import CopyTranscription
from comment_review.machine.repo import remove_tree, undraftable


class SetProofResult(NamedTuple):
    """Outcome of staging, proving, and publishing one proof bundle."""

    bundle: Path
    written: dict[str, tuple[str, ...]]
    refusals: list[proof_setter.Refusal]
    proof_messages: tuple[str, ...] = ()
    unproven: bool = False


def apply_docket(
    docket: Docket,
    tree: Path,
    scratch_parent: Path,
    *,
    manuscript_root: Path | None = None,
) -> tuple[list[proof_setter.Refusal], dict[str, tuple[str, ...]]]:
    """Set `docket` over `tree` through `revise.pull`, returning documented cues."""
    if not docket.schedules:
        return [], {}
    scratch = Path(tempfile.mkdtemp(prefix="pull-", dir=scratch_parent))
    try:
        pulled = revise.pull(
            docket,
            tree,
            scratch / "revise",
            manuscript_root=manuscript_root,
        )
        if pulled.refusals:
            return pulled.refusals, {}
        for schedule in docket.schedules:
            target = tree / schedule.path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(pulled.root / schedule.path, target)
        return [], pulled.documented
    finally:
        remove_tree(scratch, ignore_errors=True)


def _staging_dir(bundle: Path, *repos: Path) -> Path:
    """Stage beside `bundle`, or in system temp if `bundle.parent` overlaps a repo."""
    parent = bundle.parent
    resolved_repos = tuple(repo.resolve() for repo in repos)
    use_sibling = all(not undraftable(parent, repo) for repo in resolved_repos)
    if use_sibling:
        parent.mkdir(parents=True, exist_ok=True)
        return Path(tempfile.mkdtemp(prefix=f".{bundle.name}-staging-", dir=parent))
    return Path(tempfile.mkdtemp(prefix=f".{bundle.name}-staging-"))


def _move_dir(staged: Path, target: Path) -> None:
    """Move `staged` to `target` with `os.replace`, copying first across volumes."""
    try:
        os.replace(staged, target)
    except OSError as err:
        if err.errno != errno.EXDEV:
            raise
        sibling = Path(
            tempfile.mkdtemp(prefix=f".{target.name}-swap-", dir=target.parent)
        )
        copied = sibling / target.name
        try:
            shutil.copytree(staged, copied)
            os.replace(copied, target)
        finally:
            remove_tree(sibling, ignore_errors=True)


def _replace_dir(staged: Path, target: Path, *, require_fresh: bool) -> None:
    """Publish `staged` at `target`, preserving an existing directory on failure."""
    if require_fresh and (target.exists() or target.is_symlink()):
        raise FileExistsError(f"{target} already exists")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() and not target.is_symlink():
        _move_dir(staged, target)
        return
    backup_parent = Path(
        tempfile.mkdtemp(prefix=f".{target.name}-backup-", dir=target.parent)
    )
    backup = backup_parent / "previous"
    try:
        os.replace(target, backup)
        try:
            _move_dir(staged, target)
        except BaseException:
            os.replace(backup, target)
            raise
    finally:
        remove_tree(backup_parent, ignore_errors=True)


def _stage_views(
    views_dir: Path,
    view_repo: Path,
    views: Sequence[proof_views.StageView],
) -> None:
    views_dir.mkdir(parents=True, exist_ok=True)
    if views:
        proof_views.save_replay(views_dir, view_repo, views)


def _publish_staged(
    *,
    bundle: Path,
    staged: Path,
    pages_dir: Path,
    documented: dict[str, tuple[str, ...]],
    manuscript_root: Path,
    require_fresh: bool,
) -> SetProofResult:
    """Write `imprimatur.json`, prove `pages_dir` against `manuscript_root`, publish."""
    imprimatur.save(staged, documented)
    report = prove_unchanged.run(
        manuscript_root,
        pages_dir,
        [manuscript_root / rel for rel in sorted(documented)],
        approved=documented,
    )
    if report.failures:
        return SetProofResult(
            bundle=bundle,
            written={},
            refusals=[],
            proof_messages=report.messages,
            unproven=True,
        )
    _replace_dir(staged, bundle, require_fresh=require_fresh)
    return SetProofResult(
        bundle=bundle,
        written=documented,
        refusals=[],
        proof_messages=report.messages,
        unproven=False,
    )


def publish_views(
    target: Path,
    view_repo: Path,
    views: Sequence[proof_views.StageView],
) -> None:
    """Write stage comparison views atomically into `target` outside the worktree."""
    resolved = target.resolve()
    staging = _staging_dir(resolved, view_repo)
    staged = staging / resolved.name
    try:
        _stage_views(staged, view_repo, views)
        _replace_dir(staged, resolved, require_fresh=False)
    finally:
        remove_tree(staging, ignore_errors=True)


def publish_bundle(
    bundle: Path,
    *,
    source_tree: Path,
    written: Mapping[str, Collection[str]],
    manuscript_root: Path,
    views: Sequence[proof_views.StageView],
    view_repo: Path,
    require_fresh: bool = False,
) -> SetProofResult:
    """Stage `{pages, views, imprimatur.json}`, prove unchanged, and publish."""
    resolved_bundle = bundle.resolve()
    resolved_source = source_tree.resolve()
    resolved_ms = manuscript_root.resolve()
    if require_fresh and (resolved_bundle.exists() or resolved_bundle.is_symlink()):
        return SetProofResult(
            bundle=resolved_bundle,
            written={},
            refusals=[
                proof_setter.Refusal("draft", "", f"{resolved_bundle} already exists")
            ],
        )
    staging = _staging_dir(resolved_bundle, resolved_ms, view_repo)
    staged = staging / resolved_bundle.name
    pages_dir = staged / "pages"
    views_dir = staged / "views"
    documented = {rel: tuple(sorted(cues)) for rel, cues in sorted(written.items())}
    try:
        pages_dir.mkdir(parents=True, exist_ok=True)
        for rel in sorted(documented):
            dest = pages_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(resolved_source / rel, dest)
        _stage_views(views_dir, view_repo, views)
        return _publish_staged(
            bundle=resolved_bundle,
            staged=staged,
            pages_dir=pages_dir,
            documented=documented,
            manuscript_root=resolved_ms,
            require_fresh=require_fresh,
        )
    finally:
        remove_tree(staging, ignore_errors=True)


def publish_docket(
    docket: Docket,
    repo: Path,
    out: Path,
    *,
    manuscript_root: Path | None = None,
    ancestor_documented: Mapping[str, Collection[str]] | None = None,
    transcription: CopyTranscription | None = None,
) -> SetProofResult:
    """Pull `docket` into a staged bundle, prove against `manuscript_root`, publish."""
    resolved_out = out.resolve()
    resolved_repo = repo.resolve()
    resolved_ms = (
        manuscript_root.resolve() if manuscript_root is not None else resolved_repo
    )
    if resolved_out.exists() or resolved_out.is_symlink():
        return SetProofResult(
            bundle=resolved_out,
            written={},
            refusals=[
                proof_setter.Refusal("draft", "", f"{resolved_out} already exists")
            ],
        )
    staging = _staging_dir(resolved_out, resolved_repo, resolved_ms)
    staged = staging / resolved_out.name
    pages_dir = staged / "pages"
    views_dir = staged / "views"
    try:
        staged.mkdir(parents=True, exist_ok=True)
        pulled = revise.pull(
            docket,
            resolved_repo,
            pages_dir,
            manuscript_root=manuscript_root,
        )
        if pulled.refusals:
            return SetProofResult(
                bundle=resolved_out,
                written={},
                refusals=pulled.refusals,
            )
        prior = ancestor_documented or {}
        documented = {
            rel: tuple(sorted({*cues, *prior.get(rel, ())}))
            for rel, cues in sorted(pulled.documented.items())
        }
        views_dir.mkdir(parents=True, exist_ok=True)
        proof_views.save_views(views_dir, resolved_repo, docket, transcription)
        return _publish_staged(
            bundle=resolved_out,
            staged=staged,
            pages_dir=pages_dir,
            documented=documented,
            manuscript_root=resolved_ms,
            require_fresh=True,
        )
    finally:
        remove_tree(staging, ignore_errors=True)
