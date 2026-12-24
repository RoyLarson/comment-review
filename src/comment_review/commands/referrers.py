"""The `referrers` command: its argument parsing and its exit code.

    python -m comment_review referrers --repo D [--out PATH] <targets...>

The work is `concordance.referrers.tokens_for` and
`flows.referrers.files_naming`; this is only the console face of it.

It writes nothing but the `--out` file, and exits 0 whenever its arguments parse and
that file can be opened; an `--out` it cannot open raises. It is an input to a
review. Every file it lists is a candidate -- a file that names a token is a file to
read, and stays outside what an instruction may target.
"""

import argparse
import io
from collections import defaultdict
from contextlib import redirect_stdout
from pathlib import Path

from comment_review import exceptions
from comment_review.concordance.referrers import tokens_for
from comment_review.constants import without_mark
from comment_review.flows.referrers import files_naming
from comment_review.machine.repo import git_ls_files, walk_files


def main() -> int:
    """Print the REFERENCE ONLY candidates for the named targets."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("targets", nargs="+")
    ap.add_argument("--repo", default=".", help="repo root")
    ap.add_argument(
        "--out", metavar="PATH", help="write the report to PATH, not stdout"
    )
    args = ap.parse_args()

    # ! WRITES ITS OWN FILE, for the reason `commands/gather.py`'s `--out` carries: a
    # worktree-isolated harness REFUSES a command carrying a shell redirect,
    # and the REFERENCE ONLY list is what stage 3 keeps -- so the only route to
    # holding it was unrunnable in the session type the skill is written for.
    # Written only on exit 0, so a refusal leaves no file for a later stage.
    if args.out:
        printed = io.StringIO()
        with redirect_stdout(printed):
            code = _report(args)
        if code == 0:
            Path(args.out).write_text(printed.getvalue(), encoding="utf-8", newline="")
        return code
    return _report(args)


def _report(args: argparse.Namespace) -> int:
    """Everything the run prints, so `--out` can wrap it in one place."""
    repo = Path(args.repo).resolve()
    tracked = git_ls_files(repo)
    if tracked is None:
        print("NO GIT INDEX -- cannot resolve referrers. Say so in the stage 3 report.")
        return 0

    under_review: set[str] = set()
    for raw in args.targets:
        raw_path = Path(raw)
        candidate = (raw_path if raw_path.is_absolute() else repo / raw_path).resolve()
        if not candidate.is_relative_to(repo):
            print(f"  skipped {raw}: outside --repo")
            continue
        if candidate.is_dir():
            for found in walk_files(candidate):
                try:
                    under_review.add(found.resolve().relative_to(repo).as_posix())
                except ValueError:
                    print(f"  skipped {found}: outside --repo")
        else:
            under_review.add(candidate.relative_to(repo).as_posix())

    all_tokens: set[str] = set()
    unreadable: list[str] = []
    for rel in sorted(under_review):
        target = repo / rel
        try:
            text = without_mark(target.read_text(encoding="utf-8"))
        except exceptions.READ_ERRORS as e:
            text = ""
            unreadable.append(f"{rel} ({type(e).__name__})")
        all_tokens.update(tokens_for(Path(rel), text))

    hits: dict[str, set[str]] = defaultdict(set)
    dropped: list[tuple[str, int]] = []
    # A set, so two targets sharing a token print it once.
    unsearched: set[str] = set()
    total_tracked = len(tracked)
    threshold = total_tracked // 10 if total_tracked >= 10 else None
    if all_tokens:
        found_by_token, reason = files_naming(repo, all_tokens)
        if found_by_token is None:
            for token in all_tokens:
                # The search never completed, so a real referrer for this token
                # may exist unreported. A different state from zero matches.
                unsearched.add(f"token {token!r} could not be searched ({reason})")
        else:
            for token in sorted(all_tokens):
                matched = [f for f in found_by_token[token] if f not in under_review]
                count = len(matched)
                if threshold is not None and count > threshold:
                    dropped.append((token, count))
                    continue
                for f in matched:
                    hits[f].add(token)

    print(f"REFERENCE ONLY candidates for {len(under_review)} file(s) under review")
    print(
        "Every line is a file to READ. None of them may be the target of "
        "an instruction.\n"
    )
    if not hits:
        if unsearched:
            # A weaker claim than the plain-absence line below: some searches
            # did not run at all, so a real referrer may sit behind one of them.
            print(
                "  none among the tokens that could be searched -- but some\n"
                "  searches did not complete; see NOT CHECKED below before\n"
                "  treating this as a complete result."
            )
        elif dropped:
            print(
                "  none kept -- every matching token exceeded the 1/10 threshold;\n"
                "  see DROPPED below."
            )
        else:
            print("  none -- nothing tracked names these files.")
    for f in sorted(hits):
        print(f"  {f}\n      names: {', '.join(sorted(hits[f]))}")
    if dropped:
        print(
            f"\nDROPPED -- matched more than 1/10 of {total_tracked}"
            f" tracked files (> {threshold}):"
        )
        for token, count in sorted(dropped):
            print(f"    {token} ({count} files)")
    if unreadable or unsearched:
        print("\nNOT CHECKED -- these are gaps, not passes:")
        for u in unreadable:
            print(f"    {u}")
        for u in sorted(unsearched):
            print(f"    {u}")
        if unreadable:
            print(
                "    !! Path and stem tokens for these were still searched; their\n"
                "      public top-level definitions were NOT harvested. The candidate\n"
                "      list for them is incomplete until this list is empty."
            )
        if unsearched:
            print(
                "    !! A token whose search could not complete may have real\n"
                "      referrers this report never saw. The candidate list is\n"
                "      incomplete for these tokens until this list is empty."
            )
    print(
        "\n! CANDIDATES, not findings. A file here is REFERENCE ONLY unless it is "
        "also under review."
    )
    return 0
