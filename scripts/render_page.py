"""What a page could LOOK like, and what each rendering costs.

    uv run python scripts/render_page.py <paths...>
    uv run python scripts/render_page.py --show margin <path>

An INPUT to a ruling, not a gate: it always exits 0 and nothing consumes its
output. `TODO/the-census-is-mostly-intervals-nobody-rules-on.md` holds the
proposal and is where the decision lies. This exists so the question is answered
against renderings of a real file rather than against descriptions of them.

! IT NAMES THE TODO AND NOT A PLAN BOX. It cited one for the first hour of its
life; the box was superseded the same day and the citation rotted immediately.
A plan is a scope that closes -- the backlog is what outlives it.

Three renderings, and the file itself as the floor:

  ROWS    what ships today -- one numbered row per place, each carrying its
          anchor as a parenthetical. No code context: a reviewer reads N
          disconnected fragments.
  MARGIN  the file, every line, with each place's cue in the left margin. A
          gap gets its own rule between the lines it separates, so the place an
          `add` cites is visible as a position rather than a name.
  PROSE   the same, annotating ONLY the places that hold prose. The empty ones
          are listed under the page, which is cheaper and drops the position --
          the whole of what an empty place is for.

!! MEASURED 2026-08-21 over 26 files -- every shipped script, this repo's own
`scripts/`, plus `corpora/cpython/Objects/listobject.c` and
`corpora/sentry/eslint.config.ts` so the spread is not all Python:

    rows    1,635,544 bytes
    margin  1,088,304          -33%, and smaller on 23 of the 26
    prose   1,029,443          -37%

!! THE TWO FORMATS COST DIFFERENT THINGS, which is what decides where each
wins: ROWS pays per PLACE and MARGIN pays per LINE. A file with much code and
little prose has an empty place between every pair of statements, each costing a
row with its anchor repeated -- `listobject.c` -50%, `eslint.config.ts` -51%,
`todo_tool.py` -45%. ! The three files the margin LOSES on are prose-dense with
few code lines: `addresser.py` +7%, `desk.py` +9%, `page.py` level.

! A ONE-FILE MEASUREMENT SAID 17% AND IS SUPERSEDED. `check_vocabulary.py`
alone is -20%, which happened to sit near neither end of the real range.

! WHAT IT DOES NOT RENDER IS THE MARKS. Roy, 2026-08-21: *"the records though
also need to be potentially explicitly shown or retrievable. Because they are
supposed to mark on the records what is supposed to happen."* A page showing
addresses and not the records against them is a proof with no editorial marks
on it, and that half is unbuilt.

! The gutter glyphs were invented here and match nothing else in the tree.
"""

import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from comment_review.constants import text_lines  # noqa: E402
from comment_review.exceptions import READ_ERRORS  # noqa: E402
from comment_review.flows.page_for import page_of  # noqa: E402
from comment_review.flows.read_diagnostics import format_failure  # noqa: E402
from comment_review.machine import repo as repo_mod  # noqa: E402
from comment_review.reading.diagnostics import ReadFailure  # noqa: E402
from comment_review.reading.language import INSTALLED_REGISTRY  # noqa: E402

# ! The margin is wide enough for a cue and a series letter; a page with more
# than four digits of places is past the point this rendering answers anything.
MARGIN = 8
#: The row a place PAST THE END is drawn on -- one past the last line, so
#: `margin` reaches it after every line of the file and before nothing.
_PAST_THE_END = -1


def _places(pg) -> tuple[dict[int, list[str]], dict[int, list[str]]]:
    """Where each place would be CITED from: on a line, or in a gap above one.

    A place holding prose is cited at the prose. An empty `b` is cited in the
    gap it holds, which sits above the line that closes it. An empty `a` or `c`
    is cited at its anchor, since both have one.

    Returns:
        `(at_line, gap_above)`, each `line -> cues`.
    """
    at_line: dict[int, list[str]] = {}
    gap_above: dict[int, list[str]] = {}
    for b in pg.paragraphs:
        # !! A `d` ANSWERS WITH ITS SYMBOL, because it has no address -- leading
        # names no place. Roy, 2026-08-22, ruling that the symbol survives the
        # cut: *"the page/symbol map has really helped in understanding what
        # each line is, so that we maintain the cover."* This margin IS that
        # map, so reading `address` alone left every run of blank lines blank.
        cue = (b.address or "").split("@")[-1] or b.symbol
        if not cue:
            continue
        if b.original_start:
            at_line.setdefault(b.original_start, []).append(cue)
            continue
        # ! An EMPTY place, marked so a reader can tell it from a filled one --
        # it is a place a verdict can still cite, and nothing occupies it.
        if cue[0] == "b":
            low, high = pg.cues.gap_bounds(cue)
            gap_above.setdefault(high or low + 1, []).append(f"{cue}*")
            continue
        anchored = pg.cues.anchor_line(cue)
        if anchored:
            at_line.setdefault(anchored, []).append(f"{cue}*")
            continue
        # !! A PLACE WITH NO LINE SITS AT THE HEAD OR AT THE FOOT, and the
        # ORDINAL is what tells them apart -- the ANCHOR cannot, because `a0`
        # and both `f` places all answer `<module>`. `f1` was drawn at line 1
        # with `f0`, so the file's own FOOT was rendered at its HEAD.
        #
        # ! ZERO IS THE HEAD AND ANYTHING ELSE IS PAST THE END, which is what
        # `anchor_num` already means: 0 is *no anchor*, and the foot answers one
        # past every line of CODE. ! A first pass compared that ordinal against
        # the count of FILE lines -- 58 against 205 on `repo.py` -- so the foot
        # kept rendering at the head. Two units, one comparison.
        if pg.cues.anchor_num(cue):
            gap_above.setdefault(_PAST_THE_END, []).append(f"{cue}*")
        else:
            gap_above.setdefault(1, []).append(f"{cue}*")
    return at_line, gap_above


def margin(pg, text: str) -> str:
    """The file with every place in the margin, gaps included."""
    at_line, gap_above = _places(pg)
    out = []
    for n, line in enumerate(text_lines(text), 1):
        for cue in gap_above.get(n, []):
            out.append(f"{'':>{MARGIN}} .. {cue}")
        out.append(f"{' '.join(at_line.get(n, [])):>{MARGIN}} | {line}")
    # ! The foot of the page, drawn after every line of it -- see `_PAST_THE_END`.
    for cue in gap_above.get(_PAST_THE_END, []):
        out.append(f"{'':>{MARGIN}} .. {cue}")
    return "\n".join(out)


def prose_only(pg, text: str) -> str:
    """The file with only the places that HOLD prose in the margin."""
    held = {
        b.original_start: (b.address or "").split("@")[-1]
        for b in pg.paragraphs
        if b.original_start and (b.text or "").strip()
    }
    empty = sorted(
        (
            (b.address or "").split("@")[-1]
            for b in pg.paragraphs
            if (b.address or "") and not (b.text or "").strip()
        ),
        key=lambda f: (f[0], int(f[1:] or 0)),
    )
    body = "\n".join(
        f"{held.get(n, ''):>{MARGIN}} | {line}"
        for n, line in enumerate(text_lines(text), 1)
    )
    return f"{body}\n\nEMPTY PLACES ({len(empty)}): {' '.join(empty)}"


def rows(path: Path) -> str:
    """What ships today, by RUNNING the census rather than rebuilding it.

    !! IT SHELLS OUT ON PURPOSE. `census.py` exposes only `_report(args)`, which
    prints; reproducing its format here would be a second implementation of the
    artifact this is measuring, and the untested one would be mine. A comparison
    against a rebuild measures the rebuild.
    """
    tool = REPO / "src/census.py"
    done = subprocess.run(
        [sys.executable, str(tool), "--repo", str(REPO), str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return done.stdout


def render(path: Path, show: str | None) -> None:
    """Print one file's three renderings, or just the one asked for."""
    try:
        src = repo_mod.read_source(path)
    except READ_ERRORS as exc:
        print(f"  SKIP {path} -- {exc}")
        return
    text = src.text
    definition = INSTALLED_REGISTRY.for_path(path)
    if definition is None:
        print(f"  SKIP {path} -- no language record for {path.suffix!r}")
        return
    pg = page_of(path, rel=path.as_posix(), source=src)
    if isinstance(pg, ReadFailure):
        print(f"  SKIP {path} -- {format_failure(pg, path=path.as_posix())}")
        return
    built = {
        "rows": rows(path),
        "margin": margin(pg, text),
        "prose": prose_only(pg, text),
    }
    lines = len(text_lines(text))
    print(
        f"\n== {path}  --  {definition.language}, {lines} lines,"
        f" {len(pg.paragraphs)} places"
    )
    floor = len(text)
    for name in ("rows", "margin", "prose"):
        size = len(built[name])
        share = size / max(floor, 1)
        print(f"   {name:<7} {size:>8,} bytes   {share:>6.0%} of the file")
    print(f"   {'file':<7} {floor:>8,} bytes")
    if show:
        print()
        print(built[show])


def main(argv: list[str] | None = None) -> int:
    """Size every rendering of each path given, and print one in full on request."""
    parser = argparse.ArgumentParser(
        description="What a page could LOOK like, and what each rendering costs."
    )
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument(
        "--show",
        choices=("rows", "margin", "prose"),
        help="also print this rendering in full; sizes alone are printed without it",
    )
    args = parser.parse_args(argv)
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8", errors="replace")
    for path in args.paths:
        render(path, args.show)
    # ! An INPUT, ruled 2026-08-21 for `dead_sweep.py` and applied here: *"I
    # don't think it deserves a gating. I do think it is a genuinely good idea
    # to run every now and then."* Nothing here can fail.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
