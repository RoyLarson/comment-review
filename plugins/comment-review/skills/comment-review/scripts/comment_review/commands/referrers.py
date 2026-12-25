"""The `referrers` command: its argument parsing and its exit code.

    python -m comment_review referrers --repo D [--out PATH] <targets...>

The work is `flows.referrers.find_referrers`; this is only the console face of it.

It writes nothing but the `--out` file, and exits 0 whenever its arguments parse and
that file can be opened; an `--out` it cannot open raises. It is an input to a
review. Every file it lists is a candidate -- a file that names a token is a file to
read, and stays outside what an instruction may target.
"""

import argparse
from pathlib import Path

from comment_review.commands.report import run_with_out
from comment_review.flows.referrers import find_referrers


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
    return run_with_out(args.out, lambda: _report(args))


def _report(args: argparse.Namespace) -> int:
    """Everything the run prints, so `--out` can wrap it in one place."""
    found = find_referrers(Path(args.repo), args.targets)
    if found.no_git_index:
        print("NO GIT INDEX -- cannot resolve referrers. Say so in the stage 3 report.")
        return 0
    for line in found.skipped:
        print(line)

    print(f"REFERENCE ONLY candidates for {found.under_review} file(s) under review")
    print(
        "Every line is a file to READ. None of them may be the target of "
        "an instruction.\n"
    )
    if not found.hits:
        if found.unsearched:
            # A weaker claim than the plain-absence line below: some searches
            # did not run at all, so a real referrer may sit behind one of them.
            print(
                "  none among the tokens that could be searched -- but some\n"
                "  searches did not complete; see NOT CHECKED below before\n"
                "  treating this as a complete result."
            )
        elif found.dropped:
            print(
                "  none kept -- every matching token exceeded the 1/10 threshold;\n"
                "  see DROPPED below."
            )
        else:
            print("  none -- nothing tracked names these files.")
    for f, tokens in found.hits.items():
        print(f"  {f}\n      names: {', '.join(tokens)}")
    if found.dropped:
        print(
            f"\nDROPPED -- matched more than 1/10 of {found.total_tracked}"
            f" tracked files (> {found.threshold}):"
        )
        for token, count in found.dropped:
            print(f"    {token} ({count} files)")
    if found.unreadable or found.unsearched:
        print("\nNOT CHECKED -- these are gaps, not passes:")
        for u in found.unreadable:
            print(f"    {u}")
        for u in found.unsearched:
            print(f"    {u}")
        if found.unreadable:
            print(
                "    !! Path and stem tokens for these were still searched; their\n"
                "      public top-level definitions were NOT harvested. The candidate\n"
                "      list for them is incomplete until this list is empty."
            )
        if found.unsearched:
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
