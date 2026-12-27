"""Writes the middle-chain smoke test's four fixture files, and what lands on them.

`docs/superpowers/specs/2026-09-08-the-middle-chain-smoke-design.md`, "The
fixture", names `fib.py`'s text verbatim: a short recursive Fibonacci with a
logging decorator, three trailing comments, three standalone comment runs,
two stacked decorators, a nested `def`, and a dunder-main block. `rate.py`
is the second file, beside it: `rate`, holding a three-line comment of two
sentences and a trailing comment, and `share`, holding a one-line comment
with a blank line below it -- the places a `patch`, an
`unable-to-determine` query, a composition and a `drop` of a place that
owns a leading are planted on, since every prose place in `fib.py` already
carries another row. `store.py` is the third, four one-line functions
carrying four standalone comments and a trailing one -- the places a
partial move, a move a role holds for the human, a lone proposal against
cleans and a `correct` whose change is wider than its claim are planted on,
for the same reason. `tally.py` is the fourth, two one-line functions
carrying one comment each -- the places a move the chief rules for its mover
and then rules at each end is planted on. All four structures are
fixed -- `LANDINGS`, `ANSWERS` and `DISPOSITIONS` below plant decisions
against specific addresses on them, so no text may drift from what
those tables describe.

`LANDINGS` names, per planted address, a `Landing`: what lands there and
what decides it. `ADDRESSER_ROW` is the entry the smoke script finds through
`addresses find` rather than by its address. `ANSWERS` and `ANSWERS2` are each
role's answers to the batches of the two turns the smoke script runs, passed
to `diff_mark` via `emit_turn_commands` and `.txt` files from `write_turn_texts`.
`HUMAN` is the author's answers to the human questions the roles put, recorded
through `human`, and `REPLACED_MARKS` and `REPLACED_ANSWERS` are what each
asking role files in place of its question once it is answered. `DISPOSITIONS`
is the chief's own ruling over every place the turns leave carried forward, and
`ENDS` its ruling over the ends a placement ruling in `DISPOSITIONS` agrees and
leaves carried, passed to `disposition` via `emit_disposition_commands` and
recast `.txt` files from `write_disposition_texts`. `write_texts` writes the
`.txt` files the smoke script's `mark` calls read by `@path` -- one for every
text a `mark` call carries, and one per clause where `mark` derives the change
from a claim.

`EXPECTED`, `RATE_EXPECTED`, `STORE_EXPECTED` and `TALLY_EXPECTED` are the
texts the proof's `fib.py`, `rate.py`, `store.py` and `tally.py` must read
once the chain closes, and `write_expected` writes them
for the smoke script's `diff` stage. `ROLE_DRAFT`, `ROLE_RATE_DRAFT`,
`ROLE_STORE_DRAFT` and `ROLE_TALLY_DRAFT` are
what `proof --copy` drafts from `DRAFTED_ROLE`'s own copy before the fold, and
`write_role_draft` writes them for the smoke script's `draft` stage.

`APPROVED` is the partial approval `proof --only` sets alone,
`PARTIAL_EXPECTED` is the one page that run must leave, `ONE_END` is one end of
an agreed move, whose approval alone is refused, and
`write_approval` writes those addresses as `.txt` files.

`SET_ALPHA_FIXTURE` and `SET_BETA_FIXTURE` drive the `4a -> 4c(/2) -> 6`
set-proof section of the smoke script, written with `.txt` inputs by
`write_set_proof_plant`.
"""

import difflib
import json
from pathlib import Path
from typing import NamedTuple

#: The fixture, exactly as the spec's "The fixture" section shows it. Joined
#: as lines rather than a triple-quoted block, since the text itself holds
#: `"""` docstrings -- this needs no escaping, matching `tests/conftest.py`'s
#: `SAMPLE`.
FIXTURE = (
    '"""Fibonacci, counted so the recursion can be seen."""\n'
    "\n"
    "import functools\n"
    "\n"
    "# Module state, written by the wrapper and read by the caller.\n"
    "CALLS = 0  # every entry, memoised or not\n"
    "\n"
    "\n"
    "def logged(fn):\n"
    '    """Count each call and pass it through."""\n'
    "\n"
    "    @functools.wraps(fn)\n"
    "    def wrapper(n):\n"
    "        global CALLS\n"
    "        CALLS += 1  # the decorator's whole job\n"
    "        return fn(n)\n"
    "\n"
    "    return wrapper\n"
    "\n"
    "\n"
    "# The cache sits inside the decorator stack on purpose: logged sees\n"
    "# every call, cache sees only the misses.\n"
    "@logged\n"
    "@functools.cache\n"
    "def fib(n):\n"
    '    """The nth Fibonacci number, counting from fib(0) = 0."""\n'
    "    if n < 2:  # base case\n"
    "        return n\n"
    "    # Two calls per level, which is what the counter measures.\n"
    "    return fib(n - 1) + fib(n - 2)\n"
    "\n"
    "\n"
    'if __name__ == "__main__":\n'
    "    print(fib(10), CALLS)\n"
)


def write_fixture(root: Path) -> Path:
    """Write the fixture to `root / "fib.py"` and return its path.

    Written with an explicit LF newline: the proof is set from this file,
    and the smoke script's `diff` stage compares the proof byte for byte
    with `EXPECTED`, which `write_expected` writes with LF too.
    `write_text`'s default newline translation would write CRLF on Windows.

    Args:
        root: the directory to write into. Not created here -- the caller's
            own tree, such as a smoke run's working directory, already exists.

    Returns:
        The path written.
    """
    path = root / "fib.py"
    path.write_text(FIXTURE, encoding="utf-8", newline="\n")
    return path


#: The second fixture file, `rate.py`. Its three prose places are the ones
#: the plant needs and `fib.py` cannot spare: `b1`, a comment of two
#: sentences whose first and last lines two roles each correct, with a line
#: between so the two edits do not touch; `c3`, the trailing comment a
#: `patch` rewords; and `b5`, the comment in `share` a `drop` vacates, whose
#: blank line below it is the leading `d1` it owns.
RATE_FIXTURE = (
    "def rate(hits, total):\n"
    "    # Zero calls give a zero rate: nothing\n"
    "    # was asked of the cache. The rate is\n"
    "    # hits over total, never above one.\n"
    "    if total == 0:\n"
    "        return 0.0\n"
    "    return hits / total  # share of calls the cache answered\n"
    "\n"
    "\n"
    "def share(hits, total):\n"
    "    # Kept for callers that ask for a share rather than a rate.\n"
    "\n"
    "    return rate(hits, total)\n"
)


def write_rate_fixture(root: Path) -> Path:
    """Write `RATE_FIXTURE` to `root / "rate.py"` and return its path.

    Written with an explicit LF newline, for the reason `write_fixture`
    gives.

    Args:
        root: the directory to write into, which `write_fixture` also writes
            into. Not created here.

    Returns:
        The path written.
    """
    path = root / "rate.py"
    path.write_text(RATE_FIXTURE, encoding="utf-8", newline="\n")
    return path


#: The third fixture file, `store.py`. Six one-line functions, each with a
#: standalone comment above its body, and one trailing comment. Its six prose
#: places are the ones the plant needs and the other two files cannot spare:
#: `b1`, a comment of two sentences whose second a partial move takes to `b3`,
#: leaving the first behind; `b3`, the comment that move arrives above; `b5`,
#: the comment a move sends to `b12`, which another role asks the author
#: about and then stets, so the chief rules the move's placement for the
#: original and neither end changes; `b7`,
#: the comment one role corrects and the other three clean, which carries
#: forward to those three as a composition; `c5`, the trailing comment whose
#: `correct` writes a change wider than its claim; `b9`, the comment one role
#: moves up to `b8` while another rewords it where it stands -- the move the
#: other role agrees to, so it is agreed and the chief rules the rewording
#: against the departure; and `b11`, the comment whose second sentence one
#: role moves to `b10` while another rewords that sentence where it stands --
#: the move its own filer withdraws in the second turn, so the sentence lands
#: once, in the other role's wording as the chief takes it in, at `b11`, and
#: `b10` stays empty.
STORE_FIXTURE = (
    "def kept(log):\n"
    "    # Every lookup is recorded. Entries are never removed.\n"
    "    return len(log)\n"
    "\n"
    "\n"
    "def missed(log, found):\n"
    "    # A miss is a lookup the store had no answer for.\n"
    "    return kept(log) - found\n"
    "\n"
    "\n"
    "def part(log, found):\n"
    "    # Rounded before it is printed.\n"
    "    return round(found / kept(log), 2)  # two places, as the report wants\n"
    "\n"
    "\n"
    "def empty(log):\n"
    "    # True when the store has answered nothing at all.\n"
    "    return kept(log) == 0\n"
    "\n"
    "\n"
    "def total(log):\n"
    "    # The number of lookups the store has seen.\n"
    "    return kept(log)\n"
    "\n"
    "\n"
    "def seen(log, key):\n"
    "    # True when the key is in the log. Every lookup goes through this store.\n"
    "    return key in log\n"
    "\n"
    "\n"
    "def summary(log, found):\n"
    '    """Two numbers, one line.\n'
    "\n"
    "    The report prints the count and the share, in that order.\n"
    '    """\n'
    "    # The store keeps every lookup it has ever answered, and the count\n"
    "    # is what the report prints at the end of the day. Nothing is ever\n"
    "    # removed from it, so the number only goes up.\n"
    "    counted = kept(log)\n"
    "    # Rounded twice.\n"
    "    share = part(log, found)\n"
    "    # The share is printed beside the count, and the two are read\n"
    "    # together: a count with no share says nothing about the store,\n"
    "    # and a share with no count says nothing about the day.\n"
    "    return counted, share  # both, in order\n"
)


def write_store_fixture(root: Path) -> Path:
    """Write `STORE_FIXTURE` to `root / "store.py"` and return its path.

    Written with an explicit LF newline, for the reason `write_fixture`
    gives.

    Args:
        root: the directory to write into, which `write_fixture` also writes
            into. Not created here.

    Returns:
        The path written.
    """
    path = root / "store.py"
    path.write_text(STORE_FIXTURE, encoding="utf-8", newline="\n")
    return path


#: The fourth fixture file, `tally.py`. Two one-line functions, each with a
#: standalone comment above its body. Its two prose places are the chief's
#: two-step ruling, which the other three files cannot spare a place for:
#: `b1`, a comment of two sentences whose second module-context moves to
#: `b3`, the comment in `repeats`, which function-context corrects where it
#: stands. block-context stets the move in both turns, so its placement is
#: still contested when the turns are spent; the chief takes the mover's
#: side, which agrees the move and leaves both ends carried forward, and
#: then rules each end on the proof that first ruling wrote.
TALLY_FIXTURE = (
    "def tally(log):\n"
    "    # Each key is counted once. A repeat asks for a key already counted.\n"
    "    return len(set(log))\n"
    "\n"
    "\n"
    "def repeats(log):\n"
    "    # The lookups that asked again.\n"
    "    return len(log) - tally(log)\n"
)


def write_tally_fixture(root: Path) -> Path:
    """Write `TALLY_FIXTURE` to `root / "tally.py"` and return its path.

    Written with an explicit LF newline, for the reason `write_fixture`
    gives.

    Args:
        root: the directory to write into, which `write_fixture` also writes
            into. Not created here.

    Returns:
        The path written.
    """
    path = root / "tally.py"
    path.write_text(TALLY_FIXTURE, encoding="utf-8", newline="\n")
    return path


class Landing(NamedTuple):
    """What one planted address lands as on disk, and what decides it.

    `outcome` is `"text"` where a paragraph lands, `"removed"` where the
    address holds nothing afterward (a drop, or the move's own vacated
    origin), or `"kept"` where the fixture's own wording stands (a place the
    chief rules for the original, a place every role cleans, or a query
    nothing else settles).
    `text` is set only where `outcome` is `"text"`, and holds the whole
    paragraph exactly as it will sit on disk -- a `c` place's separator and
    marker included. For an `add` or the move's destination, a role's `mark`
    call carries it as `--change`; for a correction or a patch the turn
    leaves alone, `mark` derives it from `claim`; where the chief recasts the
    place in `DISPOSITIONS`, the recast prose is the text; where the turn
    settles the place on a text of its own, or the chief takes in a role's
    answer there, it is the `change` the place's answers in `ANSWERS` carry.

    `route` says what decides the outcome, and has no default, so every
    entry states its own: `"mark"` where the fold settles the place from the
    roles' marks alone; `"turn"` where the fold settles it once the turn's
    answers are applied; `"disposition"` where the place is still carried
    forward after the turn and the chief's ruling in `DISPOSITIONS` decides
    it. No place rides to the end on a human query: each is answered before
    the fold and replaced by its role (`decision-log.md Process: #197`), so
    the route is whichever of the three decides the place after that.

    `claim` holds the clauses of a mark whose change `mark` derives, bare
    and keyed as `mark`'s flags name them -- `false` and `true` for
    `fib.py`'s corrections `c6` and `c1`, `from` and `to` for `rate.py`'s
    patch `c3`. `mark` needs both to derive the change itself
    (`desk.marks.rules.derived_change` replaces the quoted clause with the other in
    the paragraph the row seeded), and the smoke script passes each by
    `@path` from the file `write_texts` writes for it.

    `marked` is set only where something other than the first-round mark's
    change lands, and holds that change: at `c1`, what `mark` derives from
    `claim`, which the turn's answers replace; at `c12`, what the `add`'s
    `mark` call carries as `--raw-text`, which `mark` refuses because it does
    not keep the words the place already holds; at `store.py@b12`, what the
    move's `mark` call carries, which the chief's ruling keeps off the page;
    at `b8`, what the `add`'s `mark` call carries, which the chief replaces
    with a turn answer's text; at `c3`, the same, which the chief replaces
    with a recast of its own.

    `filed` names every instruction any role files at the place, once each
    and in no particular order -- what the plant reaches at that address,
    which is what `tests/gates/test_smoke_fixture.py` walks the marks table
    against. A move is named at both of the places it touches, since the row
    writes at both. `tests/test_differential_collate.py` reads the copies one
    smoke run leaves and holds this to what the `mark` calls actually placed.

    `line` is set exactly where the place was empty in its file's fixture,
    and names the 1-based fixture line the place is set against: the declaring
    line an `a` goes directly below, the line of code a `c` sits beside, the
    line of code a `b`'s gap sits directly above -- or, for the closing gap
    `b17`, which has no code below it, the file's last line, which it
    follows.
    """

    outcome: str
    route: str
    filed: tuple[str, ...] = ()
    text: str | None = None
    claim: dict[str, str] | None = None
    marked: str | None = None
    line: int | None = None


#: What the plant makes land at each planted address once the chain closes.
#: `docs/superpowers/specs/2026-09-08-the-middle-chain-smoke-design.md`'s
#: "The scenario matrix" lists paths through the middle, not addresses; each
#: of its rows is planted at one or more of these. It asks for an `add` at an
#: empty place and one fed by the addresses lookup -- `a2` and `b15` -- and the
#: plant adds at five places more: the empty `b8`, `b17` and `c3`, and the
#: filled `a0` and `c12`, where `mark` accepts `a0`'s add and refuses
#: `c12`'s. Its `patch`, `unable-to-determine` query and
#: composition rows are planted on `rate.py`, and so is a second `drop`, of
#: a place that owns a leading; its turn row is `ANSWERS`
#: below. `EXPECTED` and `RATE_EXPECTED` below are written from the two
#: fixtures, this table and `ANSWERS`.
LANDINGS: dict[str, Landing] = {
    # block-context's correction is the only one that lands at c6; the
    # other three roles mark a scope-declaring query instead of clean, so
    # no role but its proposer read the change and the chief takes it in
    # (`Process: #385`).
    "fib.py@c6": Landing(
        "text",
        route="disposition",
        filed=("correct", "query"),
        text="  # the decorator's only job",
        claim={
            "false": "the decorator's whole job",
            "true": "the decorator's only job",
        },
    ),
    # collate escalates c1: block-context and function-context each replace
    # the same `false`. In the turn block-context corrects its change to
    # this text and function-context patches its own to the same, so the two
    # sides converge and settle `State.AGREED` in turn 1.
    "fib.py@c1": Landing(
        "text",
        route="turn",
        filed=("correct", "clean"),
        text="  # every call, cached or not",
        claim={"false": "memoised or not", "true": "cached or not"},
        marked="  # every entry, cached or not",
    ),
    # the move's --change: b1's paragraph relocates to b0, unchanged. The
    # three roles that read the page defer at b1, so the move is its
    # mover's alone: its placement is open, owed to no role, and put to
    # the chief (`Process: #385`), who takes the mover's side in. That
    # ruling is the second party at both ends (`Process: #388`), so b0's
    # arrival settles with it and the move stays filed at b1 and b0
    # (`Process: #205`). b0's gap sits above `import functools`.
    "fib.py@b0": Landing(
        "text",
        route="disposition",
        filed=("move",),
        text="# Module state, written by the wrapper and read by the caller.",
        line=3,
    ),
    # function-context's add, on the absent a below `def wrapper(n):` --
    # wrapper's docstring, indented to its body's depth. In the turn
    # block-context answers with an outside-my-role query and the other two
    # roles clean it; a deferring query abstains (`Process: #121`), so the
    # add settles.
    "fib.py@a2": Landing(
        "text",
        route="turn",
        filed=("add",),
        text='        """Count each call, then pass it through."""',
        line=13,
    ),
    # collate escalates b9. In the turn block-context and module-context each
    # hold their correction, so two texts still stand at the place and it is
    # carried forward again; disposition recasts it in the chief's own words
    # -- no mark call's --true and no turn answer carries this text, so it
    # reaches the proof only via `disposition --prose @path`.
    "fib.py@b9": Landing(
        "text",
        route="disposition",
        filed=("correct", "clean"),
        text=(
            "# The cache and the counter measure different things, worth stating\n"
            "# separately. fib is cached; logged counts every call, cached or not."
        ),
    ),
    # the drop vacates b14; the other three defer there, so the chief
    # takes it in (`Process: #385`). Nothing replaces the dropped paragraph.
    "fib.py@b14": Landing("removed", route="disposition", filed=("drop", "query")),
    # the move vacates its own address: the chief's placement ruling sets
    # the empty remainder here (`Process: #388`); the text it carried now
    # lives at b0.
    "fib.py@b1": Landing("removed", route="disposition", filed=("move", "query")),
    # collate escalates a3. In turn 1 block-context withdraws, function-context
    # agrees with module-context's side, and module-context holds, so two sides
    # converge on module-context's wording and settle `State.AGREED`.
    "fib.py@a3": Landing(
        "text",
        route="turn",
        filed=("correct", "clean"),
        text='    """The nth Fibonacci number, beginning at fib(0) = 0."""',
    ),
    # the code concern, `CODE_CONCERN`: block-context's human-review query,
    # settled by `code concern`, stops `check` and `collate` until the author
    # answers it (`Process: #197`, `#199`). The answer in `HUMAN` is `add a
    # TODO`, so block-context replaces its query with the marks in
    # `REPLACED_MARKS`: this `correct`, which makes the docstring say where
    # the count goes, and the TODO at `fib.py@c5`. The other three cleaned
    # a1, so the corrected text is one none of them has seen and it is
    # carried to them as a composition; each cleans it in the turn and it
    # settles. `filed` is what the mark stage places, before the replacement.
    "fib.py@a1": Landing(
        "text",
        route="turn",
        filed=("query", "clean"),
        text='    """Count each call into CALLS and pass it through."""',
        claim={
            "false": "Count each call and",
            "true": "Count each call into CALLS and",
        },
    ),
    # the code concern's TODO, in the margin of `global CALLS` -- the one line
    # the concern is about. block-context adds it in place of its query; no
    # mark stage files it, so `filed` is empty. The other three read the
    # page, so the add is carried to them as a composition, and each cleans
    # it in the turn.
    "fib.py@c5": Landing(
        "text",
        route="turn",
        text=(
            "  # TODO: every function logged wraps adds to this one CALLS;"
            " count each on its own"
        ),
        line=14,
    ),
    # block-context's add, on an absent b above `return wrapper`, indented
    # to logged's own body depth. In the turn function-context answers the
    # composition with a correct and the other two roles clean it, so an add
    # and a correct both stand there, two texts at one place, and the place
    # is carried forward as an escalation; disposition takes in
    # function-context's text. `marked` is the add's own change, which its
    # `mark` call carries.
    "fib.py@b8": Landing(
        "text",
        route="disposition",
        filed=("add",),
        text="    # Counting finished, wrapper is handed back unchanged.",
        marked="    # Counting done, wrapper is handed back unchanged.",
        line=18,
    ),
    # module-context's add, on the absent closing gap after the dunder-main
    # block. In the turn ownership-context answers with an
    # unable-to-determine query and the other two roles clean it; a
    # deferring query abstains (`Process: #121`), so the add settles.
    "fib.py@b17": Landing(
        "text",
        route="turn",
        filed=("add",),
        text="# Nothing follows; running this module only prints one count.",
        line=34,
    ),
    # module-context's add, on the absent b above `if __name__ ==
    # "__main__":` -- `ADDRESSER_ROW`. In the turn block-context answers the
    # composition with a human-review query, which stops the turn until the
    # author answers it (`Process: #197`). The answer in `HUMAN` wants the
    # note, so block-context replaces its query with the `clean` in
    # `REPLACED_ANSWERS`, the other two roles have cleaned, and the add
    # settles.
    "fib.py@b15": Landing(
        "text",
        route="turn",
        filed=("add",),
        text="# Run directly, the module prints fib(10) and how many calls it took.",
        line=33,
    ),
    # function-context's add, on an absent c beside `@functools.wraps(fn)`.
    # In the turn module-context answers the composition with a patch and
    # the other two roles clean it, so an add and a patch both stand there,
    # two texts at one place, and the place is carried forward as an
    # escalation; disposition recasts it in the chief's own words. The add is
    # the place's first mark, so the recast carries `add`, the instruction
    # the roles filed there (`desk.dispositions`). `marked` is the
    # add's own change, which its `mark` call carries; no mark call and no
    # turn answer carries `text`, so it reaches the proof only via
    # `disposition --prose @path`.
    "fib.py@c3": Landing(
        "text",
        route="disposition",
        filed=("add",),
        text="  # copies fn's name and docstring onto wrapper",
        marked="  # keeps wrapper's name and doc matching fn's own",
        line=12,
    ),
    # ownership-context's add, on a filled c that already holds `# base case`
    # beside `if n < 2:`. The paragraph it says will read there drops `base`
    # and `case`, and an add at a place holding prose keeps every word of it
    # in order (`Process: #132` and `#176`), so `mark` refuses it;
    # ownership-context then cleans the place, as the other three roles do,
    # the fold settles it, and `# base case` stands. `marked` is that refused
    # paragraph, which its `mark` call carries as `--raw-text`.
    "fib.py@c12": Landing(
        "kept",
        route="mark",
        filed=("clean",),
        marked="  # 0 and 1 are already fibonacci numbers",
    ),
    # block-context's add, on a filled a -- the module docstring already
    # reads. The paragraph it says will read there keeps every word of that
    # docstring in order, with the full stop moved, so `mark` accepts the add
    # (`Process: #132` and `#176`), and its `mark` call carries this text as
    # `--raw-text`; in the turn all four roles clean the composition, and the
    # fold settles it as one text.
    "fib.py@a0": Landing(
        "text",
        route="turn",
        filed=("add", "clean"),
        text=(
            '"""Fibonacci, counted so the recursion can be seen -- and why it is '
            'counted."""'
        ),
    ),
    # module-context's patch is the only mark that owes a change at c3.
    # function-context marks an unable-to-determine query and the other two
    # a scope-declaring one; a query of either shape abstains, so no role
    # but its proposer read the patch and the chief takes it in
    # (`Process: #385`).
    "rate.py@c3": Landing(
        "text",
        route="disposition",
        filed=("patch", "query"),
        text="  # fraction of calls the cache answered",
        claim={"from": "share of calls", "to": "fraction of calls"},
    ),
    # the composition: block-context corrects the first sentence on the
    # paragraph's first line, function-context the second on its last, and
    # collate composes the two and carries the place forward as a re-read.
    # In the turn block-context answers the composed text with a correct and
    # function-context with a patch, each rewording the middle line the same
    # way, so the fold settles the two as one text.
    "rate.py@b1": Landing(
        "text",
        route="turn",
        filed=("correct", "clean"),
        text=(
            "    # No calls give a zero rate: nothing\n"
            "    # was put to the cache. The rate is\n"
            "    # hits over total, never more than one."
        ),
    ),
    # the drop of a place that owns a leading: block-context drops share's
    # comment, and the other three roles mark a scope-declaring query
    # instead of clean, so the chief takes it in (`Process: #385`). The
    # blank line below the comment is the leading `b5` owns, and `set_page`
    # sets no leading after a place a drop vacated, so the blank goes with
    # the comment.
    "rate.py@b5": Landing("removed", route="disposition", filed=("drop", "query")),
    # the partial move's origin: ownership-context takes the paragraph's
    # second sentence to `b3` and the first stays where it is, since a move's
    # `change` is the snippet and the origin keeps what the snippet left
    # behind (`Process: #172`). The other three roles mark a scope-declaring
    # query at both ends rather than clean, so the move is its mover's
    # alone and put to the chief (`Process: #385`), whose placement ruling
    # settles each end against it (`Process: #388`). `marked` is that
    # snippet, which the move's `mark` call carries as `--change`.
    "store.py@b1": Landing(
        "text",
        route="disposition",
        filed=("move", "query"),
        text="    # Every lookup is recorded.",
        marked="# Entries are never removed.",
    ),
    # and its destination: the paragraph `b3` already held with the snippet
    # on a line below it, which is the move's `--raw-text` -- the destination
    # text as it will read (`Process: #175`). ownership-context marks `b3`
    # clean beside its own move and the other three query, so the chief's
    # placement ruling settles it.
    "store.py@b3": Landing(
        "text",
        route="disposition",
        filed=("move", "clean", "query"),
        text=(
            "    # A miss is a lookup the store had no answer for.\n"
            "    # Entries are never removed."
        ),
    ),
    # the contested placement's origin: module-context moves the whole
    # paragraph to `b12` and block-context marks a human-review query at the
    # same place, which stops `check` and `collate` until the author answers
    # it (`Process: #197`). The answer in `HUMAN` keeps the note beside the
    # rounding, so block-context replaces its query with the `clean` in
    # `REPLACED_MARKS`, which leaves it owed a say on the placement; it
    # answers `stet` in both turns, the move is contested, and both ends are
    # to come until the chief rules the placement once, for the original
    # (`Process: #201`). The move comes off, and the origin, where nothing
    # but cleans and queries stand, keeps its paragraph. `filed` is what the
    # mark stage places, before the replacement.
    "store.py@b5": Landing("kept", route="disposition", filed=("move", "query")),
    # and its destination, the empty gap between the last two functions,
    # which stays empty for the same reason. `marked` is the paragraph the
    # move carries, which its `mark` call passes as both `--change` and
    # `--raw-text`: the whole paragraph leaves, so the two are one text. The
    # case it plants is a contested placement the chief rules, not anything
    # about the file's end -- `fib.py@b17` is the closing-gap plant.
    "store.py@b12": Landing(
        "kept",
        route="disposition",
        filed=("move",),
        marked="    # Rounded before it is printed.",
        line=31,
    ),
    # the agreed move's origin: block-context moves the whole paragraph up to
    # `b8`, the gap above the declaration it describes, and function-context
    # rewords it where it stands. function-context, a reader that does not
    # defer, is owed a say on the placement, and while it is open both ends
    # are to come and ask nothing (`Process: #200`, `#201`). It answers
    # `agree` in the first turn, so the move is agreed and stays filed here
    # and at `b8` (`Process: #205`); in the second turn the move's empty
    # remainder and the rewording stand as two texts that do not compose, the
    # place is an escalation, both roles hold, and the chief takes the
    # mover's side in, which empties the origin. `marked` is the paragraph the move
    # carries -- the whole of it leaves, so its `--change` and its
    # `--raw-text` differ only in the indentation the destination reads with.
    "store.py@b9": Landing(
        "removed",
        route="disposition",
        filed=("move", "correct", "query"),
        marked="    # The number of lookups the store has seen.",
    ),
    # and its destination, the gap above `def total`: the agreed move lands
    # the paragraph at the declaration's own indentation, the three roles
    # that have not seen it are asked it as a composition in the second
    # turn, and each cleans it, so it settles there.
    "store.py@b8": Landing(
        "text",
        route="turn",
        filed=("move",),
        text="# The number of lookups the store has seen.",
        line=21,
    ),
    # the lone proposal against cleans: module-context corrects, and the
    # other three roles clean rather than defer, so the text is one none of
    # them has seen and the place carries forward to exactly those three as a
    # composition (`Process: #180`). Each answers `clean` in the turn and the
    # fold settles it.
    "store.py@b7": Landing(
        "text",
        route="turn",
        filed=("correct", "clean"),
        text="    # True when the store has answered nothing yet.",
        claim={"false": "nothing at all", "true": "nothing yet"},
    ),
    # the `correct` whose change is wider than its claim: block-context
    # writes its own `--change` rather than letting the claim derive one, and
    # it drops a word the claim never named. The fold reports that as an
    # advisory and rolls nothing back for it (`Process: #177`), the other
    # three roles query, and the chief takes the change in (`Process:
    # #385`). `text` is what the role wrote,
    # which is not what the claim derives -- `tests/gates/
    # test_smoke_fixture.py`'s `WIDER` names the word it drops.
    "store.py@c5": Landing(
        "text",
        route="disposition",
        filed=("correct", "query"),
        text="  # two decimal places, as the report asks",
        claim={"false": "two places", "true": "two decimal places"},
    ),
    # the withdrawn move's origin: module-context takes the paragraph's second
    # sentence to `b10`, the gap above the declaration, and block-context
    # rewords that same sentence where it stands. block-context is owed a say
    # on the placement, and while it is undecided both ends are to come. It
    # answers `stet` in the first turn, so the move is contested and put
    # again to both roles; in the second the mover withdraws, and a
    # withdrawal reaches the move whole (`Process: #129`, `#195`). The origin
    # is then read as an ordinary place, where block-context's rewording is a
    # text module-context has not seen; the turns are spent, so it is carried
    # to the chief, who takes it in, and the sentence lands once, in
    # block-context's wording, where it already was. `marked` is the snippet,
    # which the move's `mark` call carries as `--change`; block-context's
    # clauses are short and its `mark` call spells them inline, so no `claim`
    # is written here.
    "store.py@b11": Landing(
        "text",
        route="disposition",
        filed=("move", "correct", "query"),
        text=(
            "    # True when the key is in the log."
            " Each lookup goes through this store."
        ),
        marked="# Every lookup goes through this store.",
    ),
    # and its destination, which stays empty: the move it was the landing of
    # is off at both ends, and no role filed anything else there, so nothing
    # is left proposing a text. `marked` is the destination text the move's `mark` call
    # carries as `--raw-text` -- the snippet as it would have read at the
    # module's own indentation.
    "store.py@b10": Landing(
        "kept",
        route="turn",
        filed=("move",),
        marked="# Every lookup goes through this store.",
        line=26,
    ),
    # `summary`'s five places, which every role cleans: length is no concern
    # of the four editorial roles (`decision-log.md Process: #193`, Roy: they
    # need the comments to be correct, true and current, and however many
    # lines that takes is what it is). They stand as the fixture has them and
    # reach the revise unchanged, which is where the compacting stage reads
    # them: `b13` and `b15` run over its cap and are dealt, and the docstring
    # `a7`, the one-line `b14` and the trailing `c15` are not.
    "store.py@a7": Landing(
        "text",
        route="turn",
        filed=("correct", "clean"),
        text=(
            '    """Two numbers, one line.\n'
            "\n"
            "    The report prints the count and share, in that order.\n"
            '    """'
        ),
    ),
    "store.py@b13": Landing("kept", route="mark", filed=("clean",)),
    "store.py@b14": Landing("kept", route="mark", filed=("clean",)),
    "store.py@b15": Landing("kept", route="mark", filed=("clean",)),
    "store.py@c15": Landing("kept", route="mark", filed=("clean",)),
    # the chief's two-step ruling, at the origin: module-context takes the
    # paragraph's second sentence to `b3`, as `store.py@b1` does, and marks
    # `b3` clean beside its own move. block-context cleans both ends, so it is
    # owed a say on the placement and stets it in both turns;
    # function-context, owed a say for its correction at `b3`, agrees in the
    # first. The placement is contested when the turns are spent and both
    # ends are to come, so the chief rules the placement first, taking
    # module-context's side: the move is agreed and stays filed here and at
    # `b3`, and its remainder here is a text the two roles that cleaned `b1`
    # have not seen, so the origin is carried forward as a composition. The
    # chief takes the mover's side in on the proof that ruling wrote. `marked` is the
    # snippet, which the move's `mark` call carries as `--change`.
    "tally.py@b1": Landing(
        "text",
        route="disposition",
        filed=("move", "clean", "query"),
        text="    # Each key is counted once.",
        marked="# A repeat asks for a key already counted.",
    ),
    # and its destination, where the move's arrival -- the paragraph with the
    # snippet on a line below it, the move's `--raw-text` -- stands beside
    # function-context's correction of the paragraph's own words. The two
    # edit different lines and compose, into a text none of block-, function-
    # and module-context has seen whole, so the place is carried forward
    # after the placement ruling; the chief recasts it in its own words,
    # holding the correction and the snippet once.
    # No `mark` call and no turn answer carries `text`, so it reaches the
    # proof only inline in `ENDS`; `marked` is the move's `--raw-text`.
    # function-context's clauses are short and its `mark` call spells them
    # inline, so no `claim` is written here.
    "tally.py@b3": Landing(
        "text",
        route="disposition",
        filed=("move", "clean", "correct", "query"),
        text=(
            "    # The lookups that asked for a key again. A repeat\n"
            "    # asks for a key already counted."
        ),
        marked=(
            "    # The lookups that asked again.\n"
            "    # A repeat asks for a key already counted."
        ),
    ),
}

#: The `LANDINGS` entry smoke_middle.ps1 marks without spelling its address:
#: it asks `addresses find` for the `b` place at this entry's `line`, and stops
#: unless the address that comes back is this one.
ADDRESSER_ROW = "fib.py@b15"

#: The places `collate` carries forward at a lone proposal, and whose
#: proposal each is. The turn's batch sends each to every other role that read
#: the page: a text settles once every role that read the place has accepted
#: it, and the role that proposed it has (`decision-log.md Process: #180`), so
#: the proposing role is not asked about its own proposal. Six are `add`s, at
#: places no other role was handed a slot for; `store.py@b7` is a `correct`
#: the other three roles cleaned, which is the same rule reaching a place they
#: all read. No move's destination is here: the ends of a move whose
#: placement is still undecided are to come and ask nothing
#: (`decision-log.md Process: #201`), and `fib.py@b0`, the destination of the
#: move ownership-context alone read, is put to the copy chief, whose ruling
#: is the second party at both ends (`Process: #385`, `#388`). The last two
#: are the marks the code concern's asker files in place of its query
#: (`REPLACED_MARKS`), a `correct` the other three had cleaned and an `add` at
#: an empty place.
PROPOSED = {
    "fib.py@a0": "block-context",
    "fib.py@b8": "block-context",
    "fib.py@c3": "function-context",
    "fib.py@a2": "function-context",
    "fib.py@b17": "module-context",
    "fib.py@b15": "module-context",
    "store.py@b7": "module-context",
    "fib.py@a1": "block-context",
    "fib.py@c5": "block-context",
}

#: The places `collate` carries forward as an escalation -- two texts at one
#: place that will not compose -- which is the question the turn asks there.
#: Every other place the plant answers is carried forward as a composition.
#: `check --answers` refuses an answer the question does not admit, so the
#: smoke is what holds this to the fold rather than this table standing alone.
#: No end of a move is here: while its placement is undecided an end is to
#: come and is sent no slot (`desk.evaluate.move.hold_ends`), and the ends a
#: turn agrees or releases are asked in the turn after, which `ANSWERS2`
#: answers by name.
ESCALATED = (
    "fib.py@c1",
    "fib.py@b9",
    "fib.py@a3",
)


#: What joins a move's origin to its destination in a key of `ANSWERS` and
#: `ANSWERS2` -- the spelling `desk.proof.move.key_of` gives a move, which
#: is how `check` and `turn` name a placement slot.
MOVE_KEY = " -> "


def question_at(address: str) -> str:
    """Which question the turn asks at one answered slot.

    Args:
        address: a place the plant answers for some role, or a move, keyed
            `origin -> destination`.

    Returns:
        `"placement"` for a move, `"escalation"` for a place in `ESCALATED`,
        else `"composition"`.
    """
    if MOVE_KEY in address:
        return "placement"
    return "escalation" if address in ESCALATED else "composition"


def slot_of(key: str, fields: dict) -> dict:
    """One answer as a role writes it, from its key in `ANSWERS` or `ANSWERS2`.

    A placement slot is sent at its move's origin and carries the move's
    destination as `to`, so an answer keyed by a move is written back with
    both; every other key is the slot's address alone.

    Args:
        key: an address, or a move keyed `origin -> destination`.
        fields: what the role fills.

    Returns:
        The answer, `{"address", ["to"], **fields}`.
    """
    origin, joined, destination = key.partition(MOVE_KEY)
    if joined:
        return {"address": origin, "to": destination, **fields}
    return {"address": key, **fields}


def page_source(address: str) -> list[dict[str, str]]:
    """The source a `clean`, `patch` or `correct` with no evidence of its own cites.

    Each owes one (`decision-log.md Process: #288`, `#306`), and the first
    line of the page the place is on is one the tree holds.

    Args:
        address: a place on one of the four fixture pages.

    Returns:
        One `{cite, verbatim}` naming that page's first line.
    """
    page = address.partition("@")[0]
    text = {
        "fib.py": FIXTURE,
        "rate.py": RATE_FIXTURE,
        "store.py": STORE_FIXTURE,
        "tally.py": TALLY_FIXTURE,
    }[page]
    return [{"cite": f"{page}:1", "verbatim": text.splitlines()[0]}]


#: Each role's answers to the batch `collate` sends for the turn, keyed by
#: address -- or by move, `origin -> destination`, for a placement -- and
#: holding only the fields the role fills; `turn` lays them over the place or
#: the move it is asking about. An escalation (`c1`, `b9`, `a3`) takes
#: `hold`, `withdraw`, `correct` or `patch`, a composition `clean`, `query`,
#: `correct` or `patch`, and a placement `agree`, `stet`, `withdraw` or
#: `query` (`decision-log.md Process: #195`); each of the twelve is planted at
#: least once here or in `ANSWERS2`, and a role answers `clean` at every
#: place in `PROPOSED` this gives it nothing for.
#: A composition `query` is planted in each of its three shapes:
#: human-review-necessary at `b15`, which stops the turn until the author
#: answers it and the role replaces it (`HUMAN`, `REPLACED_ANSWERS`), and
#: outside-my-role at `a2` and unable-to-determine at `b17`, where it
#: abstains and the add settles (`Process: #121`).
#: The first turn's placements are the four moves the fold left open, each
#: put to the readers that neither filed it nor deferred at either end:
#: function-context `agree`s to `store.py@b9`'s, so it is agreed; and
#: block-context `stet`s `store.py@b11`'s, `store.py@b5`'s and
#: `tally.py@b1`'s, so each is contested and put again in the second turn --
#: the last although function-context, the other reader owed a say there,
#: `agree`s. The eight ends of those moves are to come, so this turn sends no
#: slot at any of them; the agreed move's two ends are asked in the second
#: turn.
#: A composition `correct` and a composition `patch` are planted on
#: `rate.py@b1`, whose base is a real paragraph, and at the empty places of
#: two `add`s, `b8` and `c3`, where each quotes the add's text -- the text the
#: turn sent (`Process: #115`). What each answer makes land is in `LANDINGS`.
#:
#: A composition goes to every role that read the page, so `rate.py@b1` is
#: asked of the two roles that proposed nothing there as well. Each abstains
#: with a deferring `query`: a `clean` there would take the composed text as
#: that role's own side, against the two sides the answers reword, and the
#: place would stay contested rather than settling on the text they agree on.
#:
#: An escalation the answers leave one side standing settles on that side, so
#: the two places the chief rules -- `b9` and `a3` -- keep two sides through
#: the turn, and the withdraw planted at `a3` is one of three answers there.
ANSWERS: dict[str, dict[str, dict]] = {
    "block-context": {
        "fib.py@c1": {
            "instruction": "correct",
            "reason": "the counter counts calls, and entry says less than that",
            "sources": page_source("fib.py@c1"),
            "change": LANDINGS["fib.py@c1"].text,
        },
        "fib.py@b9": {
            "instruction": "hold",
            "reason": "watches is still the verb for what logged does",
        },
        "fib.py@a3": {
            "instruction": "withdraw",
            "reason": "the docstring already says where the count starts",
        },
        "fib.py@a2": {
            "instruction": "query",
            "claim": {
                "shape": "outside-my-role",
                "attempted": "read the added docstring against wrapper's body",
                "settles": "function-context",
            },
            "reason": "what wrapper's own docstring says is function-context's remit",
            "sources": [{"cite": "fib.py:13", "verbatim": "def wrapper(n):"}],
        },
        "fib.py@b15": {
            "instruction": "query",
            "claim": {
                "shape": "human-review-necessary",
                "attempted": "read the added comment against the dunder-main block",
                "settles": "human",
            },
            "reason": "whether the entry point wants a note is the author's call",
            "sources": [
                {"cite": "fib.py:33", "verbatim": 'if __name__ == "__main__":'}
            ],
        },
        "rate.py@b1": {
            "instruction": "correct",
            "claim": {
                "false": "was asked of the cache",
                "true": "was put to the cache",
            },
            "reason": "a call is put to the cache rather than asked of it",
            "sources": [
                {
                    "cite": "rate.py:3",
                    "verbatim": "# was asked of the cache. The rate is",
                }
            ],
            "change": LANDINGS["rate.py@b1"].text,
        },
        # The withdrawn move's placement, which this role stets -- it is the
        # one reader owed a say, the two that deferred at the origin
        # deferring on the move. Then the contested placement: the author's
        # answer keeps the note beside the rounding, so this role stets that
        # move too. Neither move's ends are asked of any role while its
        # placement is undecided.
        "store.py@b11 -> store.py@b10": {
            "instruction": "stet",
            "reason": "the sentence is about this lookup, so it stays beside it",
        },
        "store.py@b5 -> store.py@b12": {
            "instruction": "stet",
            "reason": "the author wants the note beside the rounding it describes",
        },
        "tally.py@b1 -> tally.py@b3": {
            "instruction": "stet",
            "reason": "what a repeat is belongs beside the count that ignores it",
        },
        "store.py@a7": {
            "instruction": "withdraw",
            "reason": "numbers already says what summary returns",
        },
    },
    "function-context": {
        "store.py@a7": {
            "instruction": "clean",
            "reason": "count and share reads plainly",
            "sources": page_source("store.py@a7"),
        },
        "fib.py@c1": {
            "instruction": "patch",
            "reason": "every call reads closer to what wrapper increments on",
            "sources": page_source("fib.py@c1"),
            "change": LANDINGS["fib.py@c1"].text,
        },
        "fib.py@a3": {
            "instruction": "agree",
            "claim": {"side": "module-context"},
            "reason": "beginning at matches the module docstring's wording",
        },
        "fib.py@b8": {
            "instruction": "correct",
            "claim": {"false": "Counting done", "true": "Counting finished"},
            "reason": "finished says the counting is over, which done leaves open",
            "sources": [{"cite": "fib.py:18", "verbatim": "return wrapper"}],
            "change": LANDINGS["fib.py@b8"].text,
        },
        "rate.py@b1": {
            "instruction": "patch",
            "claim": {
                "from": "was asked of the cache",
                "to": "was put to the cache",
            },
            "reason": "put to reads more plainly than asked of",
            "sources": page_source("rate.py@b1"),
            "change": LANDINGS["rate.py@b1"].text,
        },
        # The agreed move's placement, which this role agrees to, so the move
        # is agreed in this turn; its ends are asked in the next.
        "store.py@b9 -> store.py@b8": {
            "instruction": "agree",
            "reason": "what total is for is read above the declaration",
        },
        "tally.py@b1 -> tally.py@b3": {
            "instruction": "agree",
            "reason": "repeats is the function that counts what a repeat is",
        },
    },
    "module-context": {
        "fib.py@b9": {
            "instruction": "withdraw",
            "reason": "tracks and watches say the same, so mine adds nothing",
        },
        "fib.py@a3": {
            "instruction": "hold",
            "reason": "beginning at still matches the module docstring",
        },
        "fib.py@c3": {
            "instruction": "patch",
            "claim": {"from": "matching fn's own", "to": "in step with fn's own"},
            "reason": "in step with reads more plainly than matching",
            "sources": page_source("fib.py@c3"),
            "change": "  # keeps wrapper's name and doc in step with fn's own",
        },
        "rate.py@b1": {
            "instruction": "query",
            "claim": {
                "shape": "outside-my-role",
                "attempted": "read the composed paragraph against the guard below it",
                "settles": "block-context",
            },
            "reason": "how one function's guard is worded is not my remit",
            "sources": [{"cite": "rate.py:5", "verbatim": "if total == 0:"}],
        },
        "store.py@a7": {
            "instruction": "clean",
            "reason": "count and share matches the summary docstring",
            "sources": page_source("store.py@a7"),
        },
    },
    "ownership-context": {
        "store.py@a7": {
            "instruction": "clean",
            "reason": "summary owns both values",
            "sources": page_source("store.py@a7"),
        },
        "fib.py@b17": {
            "instruction": "query",
            "claim": {
                "shape": "unable-to-determine",
                "attempted": "read the added comment against the dunder-main block",
                "settles": "another role",
            },
            "reason": "the code does not say whether the module's foot wants a note",
            "sources": [{"cite": "fib.py:34", "verbatim": "print(fib(10), CALLS)"}],
        },
        "rate.py@b1": {
            "instruction": "query",
            "claim": {
                "shape": "outside-my-role",
                "attempted": "read the composed paragraph against the guard below it",
                "settles": "block-context",
            },
            "reason": "which words this paragraph uses is not my remit",
            "sources": [{"cite": "rate.py:5", "verbatim": "if total == 0:"}],
        },
    },
}

#: Each role's answers to the batch the first turn sends out, keyed the same
#: way. Every slot that batch carries is answered here by name: unlike the
#: first turn's, these are not filled in from `PROPOSED`, since what the
#: second turn asks is what the first one left open rather than a list of lone
#: proposals.
#:
#: The withdrawn move was stetted in the first turn, so its placement is put
#: again to its mover and to the role that stetted; the mover answers
#: `withdraw` here, and the move is off at both of its ends
#: (`decision-log.md Process: #129`, `#195`). Its ends are released as
#: ordinary places: the destination holds nothing, and the origin holds the
#: stetting role's rewording, which the mover has not seen, so it is carried
#: past this last turn to the chief. The stetting role answers the placement
#: with a deferring `query`, which abstains. The other two contested
#: placements are each put again to their mover and block-context, and the
#: mover `agree`s while block-context `stet`s again, so each is still
#: contested and reaches the chief.
#:
#: The move was agreed in the first turn, so its two ends are asked here:
#: its arrival at `store.py@b8` as a composition to the three roles that have
#: not seen it, each of which cleans it, and its empty remainder at
#: `store.py@b9` as an escalation against function-context's rewording, which
#: both roles hold.
#:
#: Every other place the second turn asks about is one the chief rules in
#: `DISPOSITIONS`, and each answer here keeps it carried forward so that it
#: reaches the chief: the escalations are held, and at the three compositions
#: one role proposes a text of its own rather than cleaning, which would have
#: settled the place and left the chief a ruling `disposition` refuses. What
#: those proposals say never lands -- the chief's ruling decides each of the
#: three -- so `LANDINGS` is unchanged by them.
ANSWERS2: dict[str, dict[str, dict]] = {
    "block-context": {
        "fib.py@b8": {
            "instruction": "hold",
            "reason": "the add still says what the return does, however it is worded",
        },
        "fib.py@c3": {
            "instruction": "hold",
            "reason": "what wraps copies is the point, and mine says it",
        },
        "store.py@b9": {
            "instruction": "hold",
            "reason": "the paragraph still belongs above the declaration",
        },
        "store.py@b11 -> store.py@b10": {
            "instruction": "query",
            "claim": {
                "shape": "outside-my-role",
                "attempted": "read the sentence against the store it describes",
                "settles": "module-context",
            },
            "reason": "where a note on the whole store sits is module-context's remit",
            "sources": [{"cite": "store.py:28", "verbatim": "return key in log"}],
        },
        "store.py@b5 -> store.py@b12": {
            "instruction": "stet",
            "reason": "the author's answer stands: the note stays beside the rounding",
        },
        "tally.py@b1 -> tally.py@b3": {
            "instruction": "stet",
            "reason": "the sentence still explains the set in tally's own body",
        },
    },
    "function-context": {
        "fib.py@b9": {
            "instruction": "correct",
            "claim": {"false": "logged watches", "true": "logged records"},
            "reason": "records is what the counter does; watches says nothing is kept",
            "sources": page_source("fib.py@b9"),
            "change": (
                "# The cache sits inside the decorator stack on purpose:"
                " logged records\n"
                "# every call, cache sees only the misses."
            ),
        },
        "fib.py@b8": {
            "instruction": "hold",
            "reason": "finished is still the word for counting that is over",
        },
        "fib.py@c3": {
            "instruction": "hold",
            "reason": "the add says what the decorator does to wrapper",
        },
        "store.py@b9": {
            "instruction": "hold",
            "reason": "the wording is what wants fixing, not where the note sits",
        },
        "store.py@b8": {
            "instruction": "clean",
            "reason": "the paragraph reads correctly where the move puts it",
            "sources": page_source("store.py@b8"),
        },
    },
    "module-context": {
        "store.py@a7": {
            "instruction": "clean",
            "reason": "count and share matches the summary docstring",
            "sources": page_source("store.py@a7"),
        },
        "fib.py@b8": {
            "instruction": "hold",
            "reason": "the add reads as the module's own note about the return",
        },
        "fib.py@c3": {
            "instruction": "hold",
            "reason": "in step with still reads more plainly than matching",
        },
        "store.py@b11 -> store.py@b10": {
            "instruction": "withdraw",
            "reason": "the sentence reads as the store's own note where it already is",
        },
        "store.py@b5 -> store.py@b12": {
            "instruction": "agree",
            "reason": "rounding is still the last thing the module does",
        },
        "store.py@b8": {
            "instruction": "clean",
            "reason": "what total counts reads as the declaration's own note",
            "sources": page_source("store.py@b8"),
        },
        "tally.py@b1 -> tally.py@b3": {
            "instruction": "agree",
            "reason": "a repeat is what repeats counts, so it is defined there",
        },
    },
    "ownership-context": {
        "store.py@a7": {
            "instruction": "clean",
            "reason": "summary owns both values",
            "sources": page_source("store.py@a7"),
        },
        "fib.py@b9": {
            "instruction": "clean",
            "reason": "the paragraph reads as one, whichever verb it takes",
            "sources": page_source("fib.py@b9"),
        },
        "fib.py@b8": {
            "instruction": "hold",
            "reason": "the add belongs to the block it closes",
        },
        "fib.py@c3": {
            "instruction": "hold",
            "reason": "the add belongs beside the decorator it describes",
        },
        "store.py@b8": {
            "instruction": "clean",
            "reason": "the paragraph sits above the declaration it is about",
            "sources": page_source("store.py@b8"),
        },
    },
}

#: The chief's own rulings over the seven places the two turns leave carried
#: forward and the two moves they leave undecided -- `a3`, `b9` and `c1`, each
#: left with texts no role has taken; `b8` and `c3`, each holding an `add`
#: beside another role's answer to it; `store.py@b9`, where the agreed move's
#: empty remainder stands against a rewording; `store.py@b11`, the withdrawn move's
#: origin, whose rewording the mover has not seen; and the two contested
#: placements, each ruled once for its move with its destination as `to` --
#: `LANDINGS` above names what each one makes land; this names how. A
#: carried-forward place or undecided move with no entry here is refused by
#: `disposition`, by name, and so is an entry for a place that is not carried
#: forward. `store.py@b5`'s placement is ruled for the original, and its two
#: ends settle with nothing left proposing at either; `tally.py@b1`'s is
#: ruled for its mover, which agrees it and leaves both ends carried, so
#: this call exits with places still carried and `ENDS` below closes them.
#: The entries after those rule what no turn was run for: the five changes
#: and two moves only their proposer read (`Process: #385`, `#388`).
DISPOSITIONS = [
    {
        "address": "fib.py@b9",
        "answer": "recast",
        "prose": LANDINGS["fib.py@b9"].text,
        "reason": (
            "block-context still holds watches and module-context withdrew "
            "tracks; neither verb says what the paragraph means, so it is "
            "restated"
        ),
    },
    {
        "address": "fib.py@b8",
        "answer": "taken_in",
        "side": "function-context",
        "reason": "the corrected add says the counting is finished, as the code shows",
    },
    {
        "address": "fib.py@c3",
        "answer": "recast",
        "prose": LANDINGS["fib.py@c3"].text,
        "reason": (
            "the add and the patch word one point two ways; the chief says "
            "what wraps copies instead"
        ),
    },
    # The agreed move's origin, where block-context's move sets an empty
    # remainder against function-context's rewording. The chief takes the
    # mover's side in, so the paragraph leaves the body; its arrival at
    # `store.py@b8` settled in the turn after the move was agreed, and is not
    # the chief's to rule.
    {
        "address": "store.py@b9",
        "answer": "taken_in",
        "side": "block-context",
        "reason": (
            "the paragraph says what the function is for, which is read above "
            "the declaration rather than inside it"
        ),
    },
    # The withdrawn move's origin. The move comes off in the second turn, so
    # block-context's rewording is first read there as an ordinary place, and
    # module-context, which filed only the move, has not seen it: it is
    # carried forward to that role past the last turn, and the chief takes
    # block-context's text in.
    {
        "address": "store.py@b11",
        "answer": "taken_in",
        "side": "block-context",
        "reason": (
            "the move is off, and block-context's rewording is the one text "
            "proposed where the sentence stands"
        ),
    },
    # The contested placement, ruled once for the move. block-context stetted
    # the move on the author's answer, so its placement is still undecided
    # after the turns and its two ends are to come: the chief rules the
    # placement, naming the destination as `to`, and `disposition` refuses
    # the round while it is left alone or while either end is ruled instead.
    # The original is taken in, so the move comes off and the paragraph stays
    # beside the rounding.
    {
        "address": "store.py@b5",
        "to": "store.py@b12",
        "answer": "taken_in",
        "side": "original",
        "reason": "the author wants the note beside the rounding it describes",
    },
    # The other contested placement, ruled for its mover. Taking
    # module-context's side agrees the move, and both of its ends are carried
    # forward as compositions to be ruled in `ENDS`, so this call commits its
    # proof and exits 3.
    {
        "address": "tally.py@b1",
        "to": "tally.py@b3",
        "answer": "taken_in",
        "side": "module-context",
        "reason": "a repeat is what repeats counts, so the sentence defines it there",
    },
    # The changes only their proposer read: every other role deferred there,
    # so each is put to the chief and no turn is run for it (`Process: #385`).
    # The chief takes each proposer's text in.
    {
        "address": "fib.py@c6",
        "answer": "taken_in",
        "side": "block-context",
        "reason": "the decorator does one thing, and only says so",
    },
    {
        "address": "fib.py@b14",
        "answer": "taken_in",
        "side": "ownership-context",
        "reason": "the counter's own comment already says what it measures",
    },
    {
        "address": "rate.py@b5",
        "answer": "taken_in",
        "side": "block-context",
        "reason": "share's body says it defers to rate, which the comment restates",
    },
    {
        "address": "rate.py@c3",
        "answer": "taken_in",
        "side": "module-context",
        "reason": "a fraction is what hits over total is",
    },
    {
        "address": "store.py@c5",
        "answer": "taken_in",
        "side": "block-context",
        "reason": "round's second argument is decimal places",
    },
    # The two moves only their mover read. The chief takes each mover's side
    # in, which is the second party at both ends: each end's text is exactly
    # what the move sets there, so both settle with it (`Process: #388`).
    {
        "address": "fib.py@b1",
        "to": "fib.py@b0",
        "answer": "taken_in",
        "side": "ownership-context",
        "reason": "module state is described above the imports, at the top",
    },
    {
        "address": "store.py@b1",
        "to": "store.py@b3",
        "answer": "taken_in",
        "side": "ownership-context",
        "reason": "that entries are never removed is what makes a miss final",
    },
]

#: The chief's second ruling, over the ends the placement ruling on
#: `tally.py@b1 -> tally.py@b3` agreed and left carried forward. `disposition`
#: takes it on the proof the first call wrote (`decision-log.md Process:
#: #195` item 4, `#201`): the origin takes the mover's side in -- the move's
#: remainder, keeping the first sentence -- and the destination is recast in
#: the chief's own words, holding function-context's correction and the moved
#: sentence once.
ENDS = [
    {
        "address": "tally.py@b1",
        "answer": "taken_in",
        "side": "module-context",
        "reason": "the first sentence is all that is about the count itself",
    },
    {
        "address": "tally.py@b3",
        "answer": "recast",
        "prose": LANDINGS["tally.py@b3"].text,
        "reason": (
            "the arrival and the correction together, as one sentence about "
            "what repeats counts"
        ),
    },
]


def file_for(address: str, key: str = "") -> str:
    """What `write_texts` names the file holding one address's text.

    The page's stem as well as the cue, so `fib.py@b8` and `store.py@b8` are
    two files: the plant reaches the same cue on more than one page, and a
    name taken from the cue alone would have one landing's text overwrite
    another's.

    Args:
        address: `path@cue`, as a `LANDINGS` key spells it.
        key: a `claim` key where the file holds one clause, else `""`.

    Returns:
        The file's name, `"<stem>-<cue>.txt"` or `"<stem>-<cue>-<key>.txt"`.
    """
    page, _, cue = address.partition("@")
    stem = page.rsplit(".", 1)[0]
    return f"{stem}-{cue}-{key}.txt" if key else f"{stem}-{cue}.txt"


def write_texts(run: Path) -> dict[str, Path]:
    """Write the plant's landing text files for `mark --...@path`.

    Every text a `mark` call carries gets a `.txt` file that call passes as
    `@path`: one holding the text for an `add`, a move's snippet or a move's
    destination -- `marked` where the mark carries something other than what
    lands, else `text` -- or one per `claim` key -- `<stem>-<cue>-false.txt`
    and `<stem>-<cue>-true.txt` for the three corrections,
    `<stem>-<cue>-from.txt` and `<stem>-<cue>-to.txt` for the patch
    (`rate.py`'s `c3`). `file_for` names every one of them, by the page as well
    as the cue, so two landings sharing a cue never write one file. A place
    whose text no `mark` call carries is skipped: `fib.py`'s `b9`, which the
    chief recasts via `write_disposition_texts`, and `rate.py`'s `b1`, which
    the turn settles on the `change` its answers in `ANSWERS` carry.

    Args:
        run: the run directory the smoke script writes into. Not created
            here -- the caller's own run directory already exists.

    Returns:
        one path per `.txt` file written, keyed by the address
        (`"<address>:<key>"` for each `claim` key).
    """
    paths: dict[str, Path] = {}
    recast = {d["address"] for d in DISPOSITIONS + ENDS if d["answer"] == "recast"}
    turned = {
        address
        for given in ANSWERS.values()
        for address, fields in given.items()
        if "change" in fields
    }
    # Clauses spelled inline at `mark` leave no `.txt` landing file to read.
    inline = {"fib.py@a3", "store.py@a7"}
    for address, landing in LANDINGS.items():
        if landing.claim is not None:
            for key, value in landing.claim.items():
                path = run / file_for(address, key)
                path.write_text(value, encoding="utf-8", newline="\n")
                paths[f"{address}:{key}"] = path
            continue
        carried = landing.marked
        if carried is None and address not in recast | turned | inline:
            carried = landing.text
        if carried is None:
            continue
        path = run / file_for(address)
        path.write_text(carried, encoding="utf-8", newline="\n")
        paths[address] = path
    return paths


def _slug_key(key: str) -> str:
    """Turn an address or move key into a filesystem-safe stem."""
    return (
        key.replace(MOVE_KEY, "-to-")
        .replace("/", "-")
        .replace("@", "-")
        .replace(".", "-")
    )


def write_turn_texts(run: Path) -> dict[str, Path]:
    """Write every turn answer's `change` text as a `.txt` file for `diff_mark`.

    Args:
        run: the run directory the smoke script writes into.

    Returns:
        `"<stage>:<role>:<key>"` -> the `.txt` path written.
    """
    paths: dict[str, Path] = {}
    for stage, table in (("turn1", ANSWERS), ("turn2", ANSWERS2)):
        for role, given in table.items():
            for key, fields in given.items():
                if "change" not in fields:
                    continue
                path = run / f"{stage}-{role}-{_slug_key(key)}-change.txt"
                path.write_text(str(fields["change"]), encoding="utf-8", newline="\n")
                paths[f"{stage}:{role}:{key}"] = path
    return paths


def write_disposition_texts(run: Path) -> dict[str, Path]:
    """Write every `recast` ruling's prose as a `.txt` file for `disposition`.

    Args:
        run: the run directory the smoke script writes into.

    Returns:
        `address` -> the `.txt` path written.
    """
    paths: dict[str, Path] = {}
    for entry in (*DISPOSITIONS, *ENDS):
        if entry["answer"] != "recast":
            continue
        address = str(entry["address"])
        path = run / file_for(address, "recast")
        path.write_text(str(entry["prose"]), encoding="utf-8", newline="\n")
        paths[address] = path
    return paths


#: What a role says when it adopts the text the turn sent it. Every answer
#: owes a reason, a `clean` included, so the auto-filled ones carry this.
CLEAN_REASON = "the paragraph the turn sent reads as one; I have nothing to add"


def answers_for(role: str) -> list[dict]:
    """One role's whole answer to the turn's batch, in the order it is written.

    Every place `ANSWERS` answers for that role, then a `clean` carrying
    `CLEAN_REASON` at each place in `PROPOSED` it does not -- except its own
    proposal, which it is not asked about -- one answer for each slot the
    plant expects the batch to send the role.

    Args:
        role: whose answers these are.

    Returns:
        The answers, each a `{"address", **fields}` object.
    """
    given = ANSWERS.get(role, {})
    answers = [slot_of(key, fields) for key, fields in given.items()]
    return answers + [
        {
            "address": address,
            "instruction": "clean",
            "reason": CLEAN_REASON,
            "sources": page_source(address),
        }
        for address, proposer in PROPOSED.items()
        if address not in given and role != proposer
    ]


#: The role that puts every human question in the plant.
ASKER = "block-context"

#: The one code concern the plant raises (`decision-log.md Process: #199`):
#: what the code should be, which no instruction rules on, filed as a
#: `human-review-necessary` query on the paragraph the code sits with, its
#: `settles` reading `code concern` and its `reason` the one line naming the
#: problem. `logged` is a decorator any function may take, and every function
#: it wraps adds to the one module-wide `CALLS`.
CODE_CONCERN = {
    "address": "fib.py@a1",
    "shape": "human-review-necessary",
    "attempted": "read the docstring against what logged and wrapper do",
    "settles": "code concern",
    "reason": "logged counts every function it wraps into the one module-wide CALLS",
    "cite": "fib.py:14",
}

#: The author's answer to a code concern that asks for a TODO -- one of the
#: three the reviewer brief names.
ADD_A_TODO = "add a TODO"

#: The author's answers to the human questions, as the task agent records
#: them in the TOML answers file (`decision-log.md Process: #198`), keyed by
#: the command they stop. A `human-review-necessary` query stops `check`,
#: `collate` and `turn` until its role replaces it (`Process: #197`): the two
#: filed as marks stop `collate`, and the one given as an answer stops the
#: first `turn`. Each `question` is the query's own reason, as the commands
#: print it; `at` is the place it was asked at. The code concern is answered
#: `add a TODO`.
HUMAN: dict[str, list[dict[str, str]]] = {
    "collate": [
        {
            "role": ASKER,
            "at": CODE_CONCERN["address"],
            "question": CODE_CONCERN["reason"],
            "answer": ADD_A_TODO,
        },
        {
            "role": ASKER,
            "at": "store.py@b5",
            "question": (
                "whether this note belongs beside the code or at the foot is the"
                " author's call"
            ),
            "answer": "Beside the rounding it describes -- keep it where it is.",
        },
    ],
    "turn": [
        {
            "role": ASKER,
            "at": "fib.py@b15",
            "question": ANSWERS[ASKER]["fib.py@b15"]["reason"],
            "answer": "Yes -- a reader running the module wants to know what it shows.",
        },
    ],
}

#: Where the code concern's TODO goes: the margin of `global CALLS`, the one
#: line that makes the count module-wide, since a concern about one line goes
#: in that line's margin (the reviewer brief, "The subject is the prose").
TODO_AT = "fib.py@c5"

#: What the asking role files in place of each query it filed as a mark,
#: once the author has answered it: `mark --withdraw` at the query's place,
#: then each mark here, as its `mark` flags. A flag value `@<name>` is a file
#: `write_texts` writes into the run, and `emit_replaced_marks` spells it as
#: that file's path.
#:
#: At the code concern, answered `add a TODO`: the `correct` that makes the
#: docstring true of the code as it stands -- it counts into `CALLS` -- and an
#: `add` of the `TODO:` comment at `TODO_AT`, naming the concern. At
#: `store.py@b5`, a `clean`: the words are right, and where they sit is the
#: placement's question, which the role then answers `stet` in the turn
#: (`ANSWERS`).
REPLACED_MARKS: dict[str, tuple[dict, ...]] = {
    CODE_CONCERN["address"]: (
        {
            "address": CODE_CONCERN["address"],
            "flags": {
                "--instruction": "correct",
                "--false": "@" + file_for(CODE_CONCERN["address"], "false"),
                "--true": "@" + file_for(CODE_CONCERN["address"], "true"),
                "--reason": "wrapper adds each call to the module's CALLS",
                "--cite": "fib.py:15",
            },
        },
        {
            "address": TODO_AT,
            "flags": {
                "--instruction": "add",
                "--missing": "nothing says every logged function shares one count",
                "--anchor": "`global CALLS`",
                "--change": "@" + file_for(TODO_AT),
                "--reason": "the author asked for a TODO naming the code concern",
                "--cite": "fib.py:14",
            },
        },
    ),
    "store.py@b5": (
        {
            "address": "store.py@b5",
            "flags": {"--instruction": "clean", "--cite": "store.py:1"},
        },
    ),
}

#: And what it answers in place of the query it gave in the first turn: the
#: author wants the note at `fib.py@b15`, so the role takes the add's text.
REPLACED_ANSWERS: dict[str, dict[str, dict]] = {
    ASKER: {
        "fib.py@b15": {
            "instruction": "clean",
            "reason": "the author wants the note, and it says what running prints",
            "sources": page_source("fib.py@b15"),
        },
    },
}


def mark_args(run: Path, flags: dict[str, str]) -> list[str]:
    """One replacement mark's flags as `mark` takes them, in order.

    Args:
        run: the run directory `write_texts` wrote the `@<name>` files into.
        flags: flag -> value, as `REPLACED_MARKS` holds them.

    Returns:
        `[flag, value, ...]`, with a value `@<name>` spelled `@<run>/<name>`.
    """
    args: list[str] = []
    for flag, value in flags.items():
        if value.startswith("@"):
            value = "@" + str(run / value[1:])
        args += [flag, value]
    return args


def _print_records(records: list[list[str]]) -> None:
    """Print argv token records, one token per line, blank line between records."""
    print("\n\n".join("\n".join(record) for record in records))


def emit_human_rows(stage: str) -> None:
    r"""Print `role\tat\tquestion\tanswer` lines for `HUMAN[stage]`."""
    for one in HUMAN[stage]:
        print(f"{one['role']}\t{one['at']}\t{one['question']}\t{one['answer']}")


def emit_replaced_marks(run: Path) -> None:
    """Print argv records `(query, role, address, *mark_flags)` for `REPLACED_MARKS`."""
    records: list[list[str]] = []
    for query, marks in REPLACED_MARKS.items():
        for one in marks:
            records.append(
                [query, ASKER, str(one["address"]), *mark_args(run, one["flags"])]
            )
    _print_records(records)


def _diff_mark_flags(key: str, fields: dict, change_path: Path | None) -> list[str]:
    """CLI flags for one `diff_mark` invocation from an `ANSWERS` entry."""
    origin, joined, destination = key.partition(MOVE_KEY)
    flags = ["--address", origin]
    if joined:
        flags += ["--to", destination]
    flags += ["--instruction", str(fields["instruction"])]
    claim = fields.get("claim")
    if isinstance(claim, dict):
        for claim_key in ("side", "shape", "attempted", "settles"):
            if claim_key in claim:
                flags += [f"--{claim_key}", str(claim[claim_key])]
    if change_path is not None:
        flags += ["--change", f"@{change_path}"]
    if "reason" in fields:
        flags += ["--reason", str(fields["reason"])]
    for source in fields.get("sources") or ():
        flags += ["--cite", str(source["cite"])]
        if "verbatim" in source:
            flags += ["--verbatim", str(source["verbatim"])]
    return flags


def emit_turn_commands(run: Path, stage: str) -> None:
    """Print argv records `(role, *diff_mark_flags)` for `stage`.

    Args:
        run: the run directory `write_turn_texts` wrote `.txt` files into.
        stage: `"turn1"`, `"replace-answers"`, or `"turn2"`.
    """
    records: list[list[str]] = []
    if stage == "turn1":
        for role in ANSWERS:
            for entry in answers_for(role):
                key = (
                    f"{entry['address']}{MOVE_KEY}{entry['to']}"
                    if "to" in entry
                    else str(entry["address"])
                )
                change_path = (
                    run / f"turn1-{role}-{_slug_key(key)}-change.txt"
                    if "change" in entry
                    else None
                )
                records.append([role, *_diff_mark_flags(key, entry, change_path)])
    elif stage == "replace-answers":
        for role, replaced in REPLACED_ANSWERS.items():
            for key, fields in replaced.items():
                records.append([role, *_diff_mark_flags(key, fields, None)])
    elif stage == "turn2":
        for role, given in ANSWERS2.items():
            for key, fields in given.items():
                change_path = (
                    run / f"turn2-{role}-{_slug_key(key)}-change.txt"
                    if "change" in fields
                    else None
                )
                records.append([role, *_diff_mark_flags(key, fields, change_path)])
    else:
        raise ValueError(f"unknown turn stage: {stage!r}")
    _print_records(records)


def _disposition_flags(entry: dict, run: Path) -> list[str]:
    """CLI flags for one `disposition` invocation from a ruling table entry."""
    flags = ["--address", str(entry["address"])]
    if "to" in entry:
        flags += ["--to", str(entry["to"])]
    ruling = str(entry["answer"])
    flags += ["--ruling", ruling]
    if ruling == "taken_in":
        flags += ["--side", str(entry["side"])]
    else:
        prose_path = run / file_for(str(entry["address"]), "recast")
        flags += ["--prose", f"@{prose_path}"]
    flags += ["--reason", str(entry["reason"])]
    return flags


def emit_disposition_commands(run: Path, stage: str) -> None:
    """Print argv records for `disposition` rulings in `stage`.

    Args:
        run: the run directory `write_disposition_texts` wrote `.txt` files into.
        stage: `"stage4"`, `"ends"`, `"second"`, or `"compacting"`.
    """
    tables = {
        "stage4": DISPOSITIONS,
        "ends": ENDS,
        "second": SECOND_DISPOSITIONS,
        "compacting": COMPACTING_DISPOSITIONS,
    }
    _print_records([_disposition_flags(entry, run) for entry in tables[stage]])


def emit_compacting_topology_args() -> None:
    """Print the `topology --build` flags for the compacting stage, one per line."""
    args = [
        "--stage",
        f"{COMPACTING_STAGE}={COMPACTING_ROLE}",
        "--cap",
        f"{COMPACTING_STAGE}={COMPACTING_CAP}",
        "--series",
        f"{COMPACTING_STAGE}=b,c",
        "--admits",
        f"{COMPACTING_STAGE}=patch,drop,clean,query",
    ]
    print("\n".join(args))


#: The refusal sub-plant for `decision-log.md Process: #181`: one of
#: `BAD_CITE_ROLE`'s answers has its sources replaced by this one, whose page
#: is real and whose line is past the end of it, so the cite does not resolve.
#: `check --answers` and `turn` each refuse the round for it, and the turn
#: writes nothing.
BAD_CITE = {"cite": "fib.py:999", "verbatim": "def wrapper(n):"}

#: Whose answers the sub-plant spoils, and which of them. The place is one the
#: role already answers with sources, so the only thing that changes is where
#: the evidence is cited from.
BAD_CITE_ROLE = "block-context"
BAD_CITE_ADDRESS = "fib.py@a2"


def tamper_bad_cite_answers(answers_path: Path, out_path: Path) -> Path:
    """Copy a role's `{role: [...]}` answers file with one cite past EOF.

    Negative refusal helper: starts from the real `diff_mark`-written file so
    only `BAD_CITE_ADDRESS`'s citation is tampered.

    Args:
        answers_path: the valid `{BAD_CITE_ROLE: [...]}` file from `diff_mark`.
        out_path: destination for the tampered JSON file.

    Returns:
        `out_path`.
    """
    held = json.loads(answers_path.read_text(encoding="utf-8"))
    for entry in held[BAD_CITE_ROLE]:
        if entry.get("address") == BAD_CITE_ADDRESS and not entry.get("to"):
            entry["sources"] = [dict(BAD_CITE)]
    out_path.write_text(
        json.dumps(held, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return out_path


def tamper_parity_copy(copy: Path, original_dir: Path) -> Path:
    """Tamper a copy's `fib.py@b14` slot to move to nonexistent `fib.py@b99`.

    Negative refusal helper for the `check` parity plant, where `mark` refuses
    the same move before placing it.

    Args:
        copy: the copied edit copy JSON rewritten in place.
        original_dir: checkout holding `fib.py`.

    Returns:
        `copy`.
    """
    held = json.loads(copy.read_text(encoding="utf-8"))
    line = (
        (original_dir / "fib.py").read_text(encoding="utf-8").splitlines()[28].strip()
    )
    text = "    # Two calls per level, which is what the counter measures."
    for sheet in held["sheets"]:
        for slot in sheet["marks"]:
            if slot["address"] == "fib.py@b14":
                slot.update(
                    {
                        "instruction": "move",
                        "claim": {"from": "fib.py@b14", "to": "fib.py@b99"},
                        "change": text,
                        "raw_text": text,
                        "reason": "the counting note belongs with the counter",
                        "sources": [{"cite": "fib.py:29", "verbatim": line}],
                    }
                )
    copy.write_text(json.dumps(held, indent=2) + "\n", encoding="utf-8", newline="\n")
    return copy


#: What the proof's `fib.py` must read once the chain closes, written out by
#: hand from `FIXTURE` and the decisions in `LANDINGS`, `ANSWERS` and
#: `DISPOSITIONS` -- never taken from a proof the chain produced, since an
#: expectation copied from the output agrees with it by construction
#: (`docs/gates.md`). Each text landing sits at its place, the paragraphs
#: `b14` drops and `b1` moves are gone from where they stood, and every other
#: line is `FIXTURE`'s.
#:
#: Blank lines follow `set_page` in `src/comment_review/results/compositor.py`.
#: A run of blank lines belongs to the place before it and is set where it
#: stood, so every blank line here but the last is one `FIXTURE` has. A `b`
#: added where the place before it owns blank lines sits below them and
#: directly on its own code: `b0` under the blank after `a0`, `b8` under
#: the one after `return fn(n)`, and `b15` under the two after `fib`. The
#: places the drop and the move vacate owned no blank lines, so their
#: neighbours sit as they did. A `b` added past the last line of code takes a
#: blank line below it, so the file ends with the `b17` comment and then a
#: blank line.
EXPECTED = (
    '"""Fibonacci, counted so the recursion can be seen -- and why it is '
    'counted."""\n'
    "\n"
    "# Module state, written by the wrapper and read by the caller.\n"
    "import functools\n"
    "\n"
    "CALLS = 0  # every call, cached or not\n"
    "\n"
    "\n"
    "def logged(fn):\n"
    '    """Count each call into CALLS and pass it through."""\n'
    "\n"
    "    @functools.wraps(fn)  # copies fn's name and docstring onto wrapper\n"
    "    def wrapper(n):\n"
    '        """Count each call, then pass it through."""\n'
    "        global CALLS"
    "  # TODO: every function logged wraps adds to this one CALLS;"
    " count each on its own\n"
    "        CALLS += 1  # the decorator's only job\n"
    "        return fn(n)\n"
    "\n"
    "    # Counting finished, wrapper is handed back unchanged.\n"
    "    return wrapper\n"
    "\n"
    "\n"
    "# The cache and the counter measure different things, worth stating\n"
    "# separately. fib is cached; logged counts every call, cached or not.\n"
    "@logged\n"
    "@functools.cache\n"
    "def fib(n):\n"
    '    """The nth Fibonacci number, beginning at fib(0) = 0."""\n'
    "    if n < 2:  # base case\n"
    "        return n\n"
    "    return fib(n - 1) + fib(n - 2)\n"
    "\n"
    "\n"
    "# Run directly, the module prints fib(10) and how many calls it took.\n"
    'if __name__ == "__main__":\n'
    "    print(fib(10), CALLS)\n"
    "# Nothing follows; running this module only prints one count.\n"
    "\n"
)


#: What the proof's `rate.py` must read once the chain closes, written out by
#: hand the same way from `RATE_FIXTURE`, `LANDINGS` and `ANSWERS`. `b1` and
#: `c3` each land as many lines as they held, so in `rate` four lines change:
#: the paragraph's first and last, which the two corrections touched, its
#: middle, which the turn's answers reword, and the line the patched
#: trailing comment sits on. In `share` the dropped comment is gone and so is
#: the blank line below it, the leading `b5` owned: `set_page` sets no
#: leading after a place a drop vacated. The two blank lines above `share`
#: are the leading `c3` owns, which a `c` keeps whatever sits beside it.
RATE_EXPECTED = (
    "def rate(hits, total):\n"
    "    # No calls give a zero rate: nothing\n"
    "    # was put to the cache. The rate is\n"
    "    # hits over total, never more than one.\n"
    "    if total == 0:\n"
    "        return 0.0\n"
    "    return hits / total  # fraction of calls the cache answered\n"
    "\n"
    "\n"
    "def share(hits, total):\n"
    "    return rate(hits, total)\n"
)


#: What the proof's `store.py` must read once the chain closes, written out by
#: hand the same way from `STORE_FIXTURE` and `LANDINGS`. `b1` keeps the first
#: of its two sentences and `b3` reads with the second on a line of its own --
#: the partial move, whose origin keeps what the snippet left behind. `b5`
#: stands exactly as the fixture has it: the move sending it to `b12` was
#: stetted on the author's answer and the chief ruled its placement for the
#: original, so neither end of it lands. `b7` reads with the correction three roles
#: cleaned their way to in the turn, and `c5` with the change its own role
#: wrote. `b9` is empty and `b8` holds its paragraph: the move was agreed,
#: and the chief took its mover's side in over the rewording, so the comment
#: leaves the body and stands above the declaration at the declaration's own
#: indentation -- the
#: one place here that IS vacated, which is why `def total` follows its
#: comment with no blank line between them. `b11` keeps both its sentences,
#: the second in block-context's wording, which the chief took in, and `b10`
#: is empty: the move that would have taken that sentence away was withdrawn
#: by its own filer in the second turn, so neither end of it lands either.
#: `summary` is untouched by this stage -- every role cleans its five places
#: -- and it is what the compacting stage reads out of this revise.
STORE_EXPECTED = (
    "def kept(log):\n"
    "    # Every lookup is recorded.\n"
    "    return len(log)\n"
    "\n"
    "\n"
    "def missed(log, found):\n"
    "    # A miss is a lookup the store had no answer for.\n"
    "    # Entries are never removed.\n"
    "    return kept(log) - found\n"
    "\n"
    "\n"
    "def part(log, found):\n"
    "    # Rounded before it is printed.\n"
    "    return round(found / kept(log), 2)"
    "  # two decimal places, as the report asks\n"
    "\n"
    "\n"
    "def empty(log):\n"
    "    # True when the store has answered nothing yet.\n"
    "    return kept(log) == 0\n"
    "\n"
    "\n"
    "# The number of lookups the store has seen.\n"
    "def total(log):\n"
    "    return kept(log)\n"
    "\n"
    "\n"
    "def seen(log, key):\n"
    "    # True when the key is in the log. Each lookup goes through this store.\n"
    "    return key in log\n"
    "\n"
    "\n"
    "def summary(log, found):\n"
    '    """Two numbers, one line.\n'
    "\n"
    "    The report prints the count and share, in that order.\n"
    '    """\n'
    "    # The store keeps every lookup it has ever answered, and the count\n"
    "    # is what the report prints at the end of the day. Nothing is ever\n"
    "    # removed from it, so the number only goes up.\n"
    "    counted = kept(log)\n"
    "    # Rounded twice.\n"
    "    share = part(log, found)\n"
    "    # The share is printed beside the count, and the two are read\n"
    "    # together: a count with no share says nothing about the store,\n"
    "    # and a share with no count says nothing about the day.\n"
    "    return counted, share  # both, in order\n"
)


#: What the proof's `tally.py` must read once the chain closes, written out by
#: hand from `TALLY_FIXTURE`, `LANDINGS` and `ENDS`. `b1` keeps its first
#: sentence: the chief agreed the move and then took its mover's side in.
#: `b3`
#: reads as the chief recast it, holding function-context's correction and
#: the moved sentence, which lands there once and nowhere else.
TALLY_EXPECTED = (
    "def tally(log):\n"
    "    # Each key is counted once.\n"
    "    return len(set(log))\n"
    "\n"
    "\n"
    "def repeats(log):\n"
    "    # The lookups that asked for a key again. A repeat\n"
    "    # asks for a key already counted.\n"
    "    return len(log) - tally(log)\n"
)


#: The role whose own copy the smoke drafts with `proof --copy` before the fold.
DRAFTED_ROLE = "function-context"

#: What `proof --copy` drafts of `fib.py` from `DRAFTED_ROLE`'s copy alone,
#: written out by hand from `FIXTURE` and that role's rows in the smoke
#: script's mark stage: its corrections at `c1` and `a3` and its adds at `c3`
#: and `a2` land, and every place it marked `clean` or `query` keeps the
#: fixture's prose -- a mark that proposes no text alters nothing
#: (`docket-defects` T10).
ROLE_DRAFT = (
    '"""Fibonacci, counted so the recursion can be seen."""\n'
    "\n"
    "import functools\n"
    "\n"
    "# Module state, written by the wrapper and read by the caller.\n"
    "CALLS = 0  # every entry, computed or not\n"
    "\n"
    "\n"
    "def logged(fn):\n"
    '    """Count each call and pass it through."""\n'
    "\n"
    "    @functools.wraps(fn)  # keeps wrapper's name and doc matching fn's own\n"
    "    def wrapper(n):\n"
    '        """Count each call, then pass it through."""\n'
    "        global CALLS\n"
    "        CALLS += 1  # the decorator's whole job\n"
    "        return fn(n)\n"
    "\n"
    "    return wrapper\n"
    "\n"
    "\n"
    "# The cache sits inside the decorator stack on purpose: logged sees\n"
    "# every call, cache sees only the misses.\n"
    "@logged\n"
    "@functools.cache\n"
    "def fib(n):\n"
    '    """The nth Fibonacci number, starting at fib(0) = 0."""\n'
    "    if n < 2:  # base case\n"
    "        return n\n"
    "    # Two calls per level, which is what the counter measures.\n"
    "    return fib(n - 1) + fib(n - 2)\n"
    "\n"
    "\n"
    'if __name__ == "__main__":\n'
    "    print(fib(10), CALLS)\n"
)

#: What `proof --copy` drafts of `rate.py` from the same copy: the role's
#: correction on `b1`'s last line lands, and its queries at `c3` and `b5` keep
#: the fixture's prose.
ROLE_RATE_DRAFT = (
    "def rate(hits, total):\n"
    "    # Zero calls give a zero rate: nothing\n"
    "    # was asked of the cache. The rate is\n"
    "    # hits over total, never more than one.\n"
    "    if total == 0:\n"
    "        return 0.0\n"
    "    return hits / total  # share of calls the cache answered\n"
    "\n"
    "\n"
    "def share(hits, total):\n"
    "    # Kept for callers that ask for a share rather than a rate.\n"
    "\n"
    "    return rate(hits, total)\n"
)


#: And of `store.py` from the same copy: the role's own correction at `b9`
#: lands and every other place it marked is a `clean` or a `query`, which
#: propose no text -- including `b9`'s move, which is another role's, and
#: `b11`'s, which is another role's too. The
#: comment stays inside `total`'s body here, since the draft is one role's
#: marks and the move is not among them.
ROLE_STORE_DRAFT = (
    "def kept(log):\n"
    "    # Every lookup is recorded. Entries are never removed.\n"
    "    return len(log)\n"
    "\n"
    "\n"
    "def missed(log, found):\n"
    "    # A miss is a lookup the store had no answer for.\n"
    "    return kept(log) - found\n"
    "\n"
    "\n"
    "def part(log, found):\n"
    "    # Rounded before it is printed.\n"
    "    return round(found / kept(log), 2)  # two places, as the report wants\n"
    "\n"
    "\n"
    "def empty(log):\n"
    "    # True when the store has answered nothing at all.\n"
    "    return kept(log) == 0\n"
    "\n"
    "\n"
    "def total(log):\n"
    "    # The count of lookups the store has seen.\n"
    "    return kept(log)\n"
    "\n"
    "\n"
    "def seen(log, key):\n"
    "    # True when the key is in the log. Every lookup goes through this store.\n"
    "    return key in log\n"
    "\n"
    "\n"
    "def summary(log, found):\n"
    '    """Two numbers, one line.\n'
    "\n"
    "    The report prints the count and share, in that order.\n"
    '    """\n'
    "    # The store keeps every lookup it has ever answered, and the count\n"
    "    # is what the report prints at the end of the day. Nothing is ever\n"
    "    # removed from it, so the number only goes up.\n"
    "    counted = kept(log)\n"
    "    # Rounded twice.\n"
    "    share = part(log, found)\n"
    "    # The share is printed beside the count, and the two are read\n"
    "    # together: a count with no share says nothing about the store,\n"
    "    # and a share with no count says nothing about the day.\n"
    "    return counted, share  # both, in order\n"
)

#: And of `tally.py`: the role's own correction at `b3` lands where the
#: paragraph stands, and its `clean` at `b1` keeps the fixture's prose -- the
#: move is another role's, so both sentences stay at `b1`.
ROLE_TALLY_DRAFT = TALLY_FIXTURE.replace("asked again", "asked for a key again")


def _unified_view(entries: list[tuple[str, str, str]]) -> str:
    """Render `(address, before, after)` entries as a `.diff` sidecar."""
    out: list[str] = []
    for address, before, after in entries:
        in_hunk = False
        for line in difflib.unified_diff(
            before.splitlines(True),
            after.splitlines(True),
            fromfile=address,
            tofile=address,
            n=3,
            lineterm="\n",
        ):
            if line.startswith("@@"):
                in_hunk = True
                out.append(line)
            elif in_hunk and not line.endswith(("\n", "\r")):
                out.append(line + "\n")
                out.append("\\ No newline at end of file\n")
            else:
                out.append(line)
    return "".join(out)


def _diff3_entry(address: str, base: str, sides: dict[str, str], composed: str) -> str:
    """Render one composed paragraph entry for a `.diff3` sidecar."""
    base_lines = base.splitlines(True)
    roles = sorted(sides)
    sides_lines = {role: sides[role].splitlines(True) for role in roles}
    opcodes = {
        role: difflib.SequenceMatcher(
            None, base_lines, sides_lines[role], autojunk=False
        ).get_opcodes()
        for role in roles
    }
    raw_spans = sorted(
        (i1, i2)
        for role in roles
        for tag, i1, i2, _j1, _j2 in opcodes[role]
        if tag != "equal"
    )
    spans: list[list[int]] = []
    for start, end in raw_spans:
        if spans and start <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], end)
        else:
            spans.append([start, end])

    def append_terminated(out: list[str], lines: list[str]) -> None:
        out.extend(lines)
        if lines and not lines[-1].endswith("\n"):
            out.append("\n")

    rendered: list[str] = []
    at = 0
    for start, end in spans:
        rendered.extend(base_lines[at:start])
        rendered.append("<<<<<<< conflict\n")
        rendered.append("||||||| base\n")
        append_terminated(rendered, base_lines[start:end])
        for role in roles:
            touching = any(
                tag != "equal"
                and (start <= i1 <= end if i1 == i2 else i1 < end and i2 > start)
                for tag, i1, i2, _j1, _j2 in opcodes[role]
            )
            if not touching:
                continue
            rendered.append(f"======= {role}\n")
            piece: list[str] = []
            for tag, i1, i2, j1, j2 in opcodes[role]:
                if tag == "equal":
                    if i2 <= start or i1 >= end:
                        continue
                    piece.extend(base_lines[max(i1, start) : min(i2, end)])
                elif (start <= i1 <= end) if i1 == i2 else (i1 < end and i2 > start):
                    piece.extend(sides_lines[role][j1:j2])
            append_terminated(rendered, piece)
        rendered.append(">>>>>>> end\n")
        at = end
    rendered.extend(base_lines[at:])
    body = "".join(rendered)
    if body and not body.endswith("\n"):
        body += "\n"
    tail = composed if not composed or composed.endswith("\n") else composed + "\n"
    return f"=== {address} ===\n{body}composed:\n{tail}"


_ROLE_FIB_DIFF = _unified_view(
    [
        ("fib.py@a2", "", '        """Count each call, then pass it through."""'),
        (
            "fib.py@a3",
            '    """The nth Fibonacci number, counting from fib(0) = 0."""',
            '    """The nth Fibonacci number, starting at fib(0) = 0."""',
        ),
        (
            "fib.py@c1",
            "  # every entry, memoised or not",
            "  # every entry, computed or not",
        ),
        (
            "fib.py@c3",
            "",
            "  # keeps wrapper's name and doc matching fn's own",
        ),
    ]
)

_ROLE_RATE_B1 = (
    "    # Zero calls give a zero rate: nothing\n"
    "    # was asked of the cache. The rate is\n"
    "    # hits over total, never more than one."
)

_ROLE_RATE_DIFF = _unified_view(
    [
        (
            "rate.py@b1",
            "    # Zero calls give a zero rate: nothing\n"
            "    # was asked of the cache. The rate is\n"
            "    # hits over total, never above one.",
            _ROLE_RATE_B1,
        )
    ]
)

_ROLE_STORE_DIFF = _unified_view(
    [
        (
            "store.py@a7",
            '    """Two numbers, one line.\n'
            "\n"
            "    The report prints the count and the share, in that order.\n"
            '    """',
            str(LANDINGS["store.py@a7"].text),
        ),
        (
            "store.py@b9",
            "    # The number of lookups the store has seen.",
            "    # The count of lookups the store has seen.",
        ),
    ]
)

_ROLE_TALLY_DIFF = _unified_view(
    [
        (
            "tally.py@b3",
            "    # The lookups that asked again.",
            "    # The lookups that asked for a key again.",
        )
    ]
)

ROLE_IMPRIMATUR = (
    "{\n"
    '  "fib.py": [\n'
    '    "a2",\n'
    '    "a3"\n'
    "  ],\n"
    '  "rate.py": [],\n'
    '  "store.py": [\n'
    '    "a7"\n'
    "  ],\n"
    '  "tally.py": []\n'
    "}\n"
)


def write_role_draft(root: Path) -> tuple[Path, Path, Path, Path]:
    """Write the four role drafts, their views, and `imprimatur.json` to `root`.

    Args:
        root: the directory to write into. Not created here -- the smoke
            script creates its run's `role-expected` directory first.

    Returns:
        The four paths written, `fib.py`'s first.
    """
    pages = root / "pages"
    views = root / "views"
    pages.mkdir(parents=True, exist_ok=True)
    views.mkdir(parents=True, exist_ok=True)
    fib = pages / "fib.py"
    fib.write_text(ROLE_DRAFT, encoding="utf-8", newline="\n")
    (views / "fib.py.diff").write_text(_ROLE_FIB_DIFF, encoding="utf-8", newline="\n")
    rate = pages / "rate.py"
    rate.write_text(ROLE_RATE_DRAFT, encoding="utf-8", newline="\n")
    (views / "rate.py.diff").write_text(_ROLE_RATE_DIFF, encoding="utf-8", newline="\n")
    store = pages / "store.py"
    store.write_text(ROLE_STORE_DRAFT, encoding="utf-8", newline="\n")
    (views / "store.py.diff").write_text(
        _ROLE_STORE_DIFF, encoding="utf-8", newline="\n"
    )
    tally = pages / "tally.py"
    tally.write_text(ROLE_TALLY_DRAFT, encoding="utf-8", newline="\n")
    (views / "tally.py.diff").write_text(
        _ROLE_TALLY_DIFF, encoding="utf-8", newline="\n"
    )
    (root / "imprimatur.json").write_text(
        ROLE_IMPRIMATUR, encoding="utf-8", newline="\n"
    )
    return fib, rate, store, tally


#: `mark-defects` T25's plant: a `drop` on `rate.py@b1` of the clause that
#: spans its first line break, so the text either side joins onto one line --
#: 46 columns, where the paragraph's widest line was 42.
WRAP_DROP = " nothing\n    # was asked of the cache."

#: What `proof --copy` drafts of `rate.py` from a fresh ownership-context copy
#: holding that one drop and nothing else, written out by hand from
#: `RATE_FIXTURE`: the two lines the clause stood on set again to 42 columns,
#: under their own indent and marker, and every other line as the fixture has
#: it. The short second line is what re-setting only those lines leaves;
#: `p5-self-run-findings` T2 is the rewrap that would fill it.
WRAP_RATE_DRAFT = (
    "def rate(hits, total):\n"
    "    # Zero calls give a zero rate: The\n"
    "    # rate is\n"
    "    # hits over total, never above one.\n"
    "    if total == 0:\n"
    "        return 0.0\n"
    "    return hits / total  # share of calls the cache answered\n"
    "\n"
    "\n"
    "def share(hits, total):\n"
    "    # Kept for callers that ask for a share rather than a rate.\n"
    "\n"
    "    return rate(hits, total)\n"
)


#: The move the collide plant places: `share`'s comment, exactly as
#: `RATE_FIXTURE` holds it, which is the whole of `rate.py@b5`.
COLLIDE_SNIPPET = "    # Kept for callers that ask for a share rather than a rate."

#: `rate.py@b1` as `RATE_FIXTURE` holds it, which is the base both of the
#: collide plant's two marks is measured against.
COLLIDE_RATE_BASE = (
    "    # Zero calls give a zero rate: nothing\n"
    "    # was asked of the cache. The rate is\n"
    "    # hits over total, never above one."
)

#: What `rate.py@b1` reads once the snippet arrives above it. It keeps every
#: word of the paragraph and of the snippet, so `mark` places the move, and it
#: edits no line the role's own `correct` at `b1` edits -- so the two compose
#: into that role's one side (`decision-log.md Process: #179`).
COLLIDE_RATE_B1 = COLLIDE_SNIPPET + "\n" + COLLIDE_RATE_BASE

#: And what it reads with the snippet run onto the paragraph's last line
#: instead, the sentence the role's `correct` rewrites. The snippet's words
#: are inserted after the last word the `correct` changes, so the two edit
#: different words of one sentence and compose (`decision-log.md Process:
#: #390`).
COLLIDE_SAME_SENTENCE = (
    COLLIDE_RATE_BASE + " " + COLLIDE_SNIPPET.strip().removeprefix("# ")
)

#: What `proof --copy` drafts of `rate.py` from a copy holding the role's
#: `correct` and the move whose destination is `COLLIDE_SAME_SENTENCE`: both
#: edits land on the paragraph, wrapped to the run's 88-column width.
COLLIDE_SAME_SENTENCE_COMPOSED = (
    "    # Zero calls give a zero rate: nothing was asked of the cache."
    " The rate is hits over\n"
    "    # total, never more than one."
    " Kept for callers that ask for a share rather than a\n"
    "    # rate."
)

COLLIDE_SAME_SENTENCE_DRAFT = (
    "def rate(hits, total):\n"
    f"{COLLIDE_SAME_SENTENCE_COMPOSED}\n"
    "    if total == 0:\n"
    "        return 0.0\n"
    "    return hits / total  # share of calls the cache answered\n"
    "\n"
    "\n"
    "def share(hits, total):\n"
    "    return rate(hits, total)\n"
)


def write_collide_plant(run: Path) -> tuple[Path, Path]:
    """Write the collide move's two destination texts, and return their paths.

    Args:
        run: the run directory; the texts go to `collide-raw-text.txt` and
            `collide-same-sentence.txt` in it, which the smoke script passes
            to `mark` as `@path`.

    Returns:
        The text set above the paragraph's path first, the one run onto its
        last sentence second.
    """
    composes = run / "collide-raw-text.txt"
    composes.write_text(COLLIDE_RATE_B1, encoding="utf-8", newline="\n")
    same_sentence = run / "collide-same-sentence.txt"
    same_sentence.write_text(COLLIDE_SAME_SENTENCE, encoding="utf-8", newline="\n")
    return composes, same_sentence


#: What `proof --copy` drafts of `rate.py` from the collide copy, written out
#: by hand from `RATE_FIXTURE` and that copy's marks: `b1` reads with the
#: snippet the move brought and the `correct`'s own last line, which is the
#: composition of the role's two marks there; `b5`, the move's origin, is
#: vacated and takes the blank line below it, the leading it owned; `c3` keeps
#: the fixture's prose, which the role only queried. `fib.py`, `store.py` and
#: `tally.py` are drafted from the same copy and are `ROLE_DRAFT`,
#: `ROLE_STORE_DRAFT` and `ROLE_TALLY_DRAFT` unchanged -- the collide move
#: touches no place of any of them.
COLLIDE_RATE_DRAFT = (
    "def rate(hits, total):\n"
    "    # Kept for callers that ask for a share rather than a rate.\n"
    "    # Zero calls give a zero rate: nothing\n"
    "    # was asked of the cache. The rate is\n"
    "    # hits over total, never more than one.\n"
    "    if total == 0:\n"
    "        return 0.0\n"
    "    return hits / total  # share of calls the cache answered\n"
    "\n"
    "\n"
    "def share(hits, total):\n"
    "    return rate(hits, total)\n"
)


def write_collide_draft(root: Path) -> tuple[Path, Path, Path, Path]:
    """Write what the collide copy drafts, including `.diff` and `.diff3` views.

    Args:
        root: the directory to write into. Not created here -- the smoke
            script creates its run's `collide-expected` directory first.

    Returns:
        The four paths written, `fib.py`'s first.
    """
    fib, rate, store, tally = write_role_draft(root)
    views = root / "views"
    rate.write_text(COLLIDE_RATE_DRAFT, encoding="utf-8", newline="\n")
    composed = COLLIDE_SNIPPET + "\n" + _ROLE_RATE_B1
    (views / "rate.py.diff").write_text(
        _unified_view(
            [
                ("rate.py@b1", COLLIDE_RATE_BASE, composed),
                ("rate.py@b5", COLLIDE_SNIPPET, ""),
            ]
        ),
        encoding="utf-8",
        newline="\n",
    )
    (views / "rate.py.diff3").write_text(
        _diff3_entry(
            "rate.py@b1",
            COLLIDE_RATE_BASE,
            {"1:correct": _ROLE_RATE_B1, "2:move": COLLIDE_RATE_B1},
            composed,
        ),
        encoding="utf-8",
        newline="\n",
    )
    return fib, rate, store, tally


def write_same_sentence_draft(root: Path) -> tuple[Path, Path, Path, Path]:
    """Write what the same-sentence copy drafts, including `.diff` and `.diff3` views.

    Args:
        root: the directory to write into. Not created here -- the smoke
            script creates it first.

    Returns:
        The four paths written, `fib.py`'s first.
    """
    fib, rate, store, tally = write_role_draft(root)
    views = root / "views"
    rate.write_text(COLLIDE_SAME_SENTENCE_DRAFT, encoding="utf-8", newline="\n")
    composed = COLLIDE_SAME_SENTENCE_COMPOSED
    (views / "rate.py.diff").write_text(
        _unified_view(
            [
                ("rate.py@b1", COLLIDE_RATE_BASE, composed),
                ("rate.py@b5", COLLIDE_SNIPPET, ""),
            ]
        ),
        encoding="utf-8",
        newline="\n",
    )
    (views / "rate.py.diff3").write_text(
        _diff3_entry(
            "rate.py@b1",
            COLLIDE_RATE_BASE,
            {"1:correct": _ROLE_RATE_B1, "2:move": COLLIDE_SAME_SENTENCE},
            composed,
        ),
        encoding="utf-8",
        newline="\n",
    )
    return fib, rate, store, tally


WRAP_IMPRIMATUR = '{\n  "rate.py": []\n}\n'


def write_wrap_plant(run: Path, expected: Path) -> tuple[Path, Path]:
    """Write `WRAP_DROP` for `mark`, and the expected partitioned bundle.

    Args:
        run: the run directory; the clause goes to `wrap-drop.txt` in it,
            which the smoke script passes to `mark` as `@path`.
        expected: the directory the expected draft bundle goes into.

    Returns:
        The clause file and the expected `pages/rate.py`.
    """
    clause = run / "wrap-drop.txt"
    clause.write_text(WRAP_DROP, encoding="utf-8", newline="\n")
    pages = expected / "pages"
    views = expected / "views"
    pages.mkdir(parents=True, exist_ok=True)
    views.mkdir(parents=True, exist_ok=True)
    rate = pages / "rate.py"
    rate.write_text(WRAP_RATE_DRAFT, encoding="utf-8", newline="\n")
    (views / "rate.py.diff").write_text(
        _unified_view(
            [
                (
                    "rate.py@b1",
                    COLLIDE_RATE_BASE,
                    "    # Zero calls give a zero rate: The\n"
                    "    # rate is\n"
                    "    # hits over total, never above one.",
                )
            ]
        ),
        encoding="utf-8",
        newline="\n",
    )
    (expected / "imprimatur.json").write_text(
        WRAP_IMPRIMATUR, encoding="utf-8", newline="\n"
    )
    return clause, rate


#: The second stage's label in the topology and the one role it dispatches.
#: Its `reads` is `revise:4`, so `stage open` seeds it from the revise the
#: first stage's `proof` pulled rather than from the original -- the stage's
#: own `reads` deciding which tree it is cut from
#: (`desk.topology.seeded_from_problem`).
SECOND_STAGE = "5"
SECOND_ROLE = "ownership-context"

#: What that stage rules, on the revise's `fib.py`: one `correct` over the
#: module docstring, a paragraph the first stage already changed, so the
#: correction is measured against the revised text rather than the original's.
#: No other role reads the place, so the change goes to the copy chief and no
#: turn is run for it (`decision-log.md Process: #385`); `SECOND_DISPOSITIONS`
#: takes it in.
SECOND_CORRECT = "fib.py@a0"
SECOND_CLAIM = {"false": "why it is counted", "true": "why the count matters"}

#: The chief's ruling on the second stage's one change.
SECOND_DISPOSITIONS = [
    {
        "address": SECOND_CORRECT,
        "answer": "taken_in",
        "side": "ownership-context",
        "reason": "what the count is for is the point, not that it happens",
    },
]

#: And a `clean` at every other prose place the revise carries, written out by
#: hand from `EXPECTED` -- the addresses the revise has, which are not the
#: addresses the original had. `tests/gates/test_smoke_fixture.py` reads the
#: revise's own page and holds this list to it.
SECOND_CLEAN = (
    "fib.py@b0",
    "fib.py@c1",
    "fib.py@a1",
    "fib.py@c3",
    "fib.py@a2",
    "fib.py@c5",
    "fib.py@c6",
    "fib.py@b8",
    "fib.py@b9",
    "fib.py@a3",
    "fib.py@c12",
    "fib.py@b15",
    "fib.py@b17",
)


def write_second_plant(run: Path) -> dict[str, Path]:
    """Write the second stage's `.txt` clause files and clean-address list.

    One file per key of `SECOND_CLAIM`, which the stage's `mark` call passes
    by `@path`, and `second-clean.txt`, holding one address per line. Named
    with the stage's own prefix rather than through `file_for`, since the
    revise spells its addresses the way the original does and a file named for
    `fib.py@a0` would be the first stage's to name.

    Args:
        run: the run directory the smoke script writes into.

    Returns:
        one path per file written, keyed by the `SECOND_CLAIM` key, plus
        `"clean"` for `second-clean.txt`.
    """
    paths = {}
    for key, value in SECOND_CLAIM.items():
        path = run / f"second-a0-{key}.txt"
        path.write_text(value, encoding="utf-8", newline="\n")
        paths[key] = path
    clean = run / "second-clean.txt"
    clean.write_text("\n".join(SECOND_CLEAN) + "\n", encoding="utf-8", newline="\n")
    paths["clean"] = clean
    return paths


#: What the second stage's proof must read, written out by hand from
#: `EXPECTED` and the correction above: the module docstring's last clause is
#: the one thing that moves, and every other line is the revise's. `# base
#: case` is the line the plant is watching -- the first stage left it exactly
#: as the fixture had it and the second stage cleans it, so a revise that
#: dropped the paragraphs nobody changed would be caught here.
SECOND_EXPECTED = (
    '"""Fibonacci, counted so the recursion can be seen -- and why the count '
    'matters."""\n'
    "\n"
    "# Module state, written by the wrapper and read by the caller.\n"
    "import functools\n"
    "\n"
    "CALLS = 0  # every call, cached or not\n"
    "\n"
    "\n"
    "def logged(fn):\n"
    '    """Count each call into CALLS and pass it through."""\n'
    "\n"
    "    @functools.wraps(fn)  # copies fn's name and docstring onto wrapper\n"
    "    def wrapper(n):\n"
    '        """Count each call, then pass it through."""\n'
    "        global CALLS"
    "  # TODO: every function logged wraps adds to this one CALLS;"
    " count each on its own\n"
    "        CALLS += 1  # the decorator's only job\n"
    "        return fn(n)\n"
    "\n"
    "    # Counting finished, wrapper is handed back unchanged.\n"
    "    return wrapper\n"
    "\n"
    "\n"
    "# The cache and the counter measure different things, worth stating\n"
    "# separately. fib is cached; logged counts every call, cached or not.\n"
    "@logged\n"
    "@functools.cache\n"
    "def fib(n):\n"
    '    """The nth Fibonacci number, beginning at fib(0) = 0."""\n'
    "    if n < 2:  # base case\n"
    "        return n\n"
    "    return fib(n - 1) + fib(n - 2)\n"
    "\n"
    "\n"
    "# Run directly, the module prints fib(10) and how many calls it took.\n"
    'if __name__ == "__main__":\n'
    "    print(fib(10), CALLS)\n"
    "# Nothing follows; running this module only prints one count.\n"
    "\n"
)


def write_second_expected(root: Path) -> Path:
    """Write `SECOND_EXPECTED` to `root / "fib.py"`, as `write_expected` writes.

    Args:
        root: the directory to write into. Not created here -- the smoke
            script creates its run's `second-expected` directory first.

    Returns:
        The path written.
    """
    path = root / "fib.py"
    path.write_text(SECOND_EXPECTED, encoding="utf-8", newline="\n")
    return path


#: The places the author approves in the partial approval. `store.py@b7` and
#: `store.py@c5` are settled places on one page with no move between them, so
#: the run that sets them leaves a `store.py` differing from the fixture at
#: those two places and nowhere else (`Process: #192`).
APPROVED = ("store.py@b7", "store.py@c5")

#: And the second partial approval: one end of the agreed move alone, its
#: arrival at `store.py@b8` without its departure from `store.py@b9`. A move
#: is approved whole or not at all (`decision-log.md Process: #283`), so this
#: approval is refused, naming the move.
ONE_END = "store.py@b8"


#: What `proof --only APPROVED` must leave as `store.py` -- `STORE_FIXTURE`
#: with those two places set and every other line of it untouched, written
#: out by hand the same way the expected pages above are. The comment in
#: `empty` reads as the roles agreed it and the trailing comment on `part` as
#: its own role wrote it; the partial move at `b1` and `b3`, the agreed move
#: at `b9` and `b8`, and the sentence `b11` keeps are all decided on this
#: proof and none of them is approved here, so each stands as the fixture has
#: it.
PARTIAL_EXPECTED = (
    "def kept(log):\n"
    "    # Every lookup is recorded. Entries are never removed.\n"
    "    return len(log)\n"
    "\n"
    "\n"
    "def missed(log, found):\n"
    "    # A miss is a lookup the store had no answer for.\n"
    "    return kept(log) - found\n"
    "\n"
    "\n"
    "def part(log, found):\n"
    "    # Rounded before it is printed.\n"
    "    return round(found / kept(log), 2)"
    "  # two decimal places, as the report asks\n"
    "\n"
    "\n"
    "def empty(log):\n"
    "    # True when the store has answered nothing yet.\n"
    "    return kept(log) == 0\n"
    "\n"
    "\n"
    "def total(log):\n"
    "    # The number of lookups the store has seen.\n"
    "    return kept(log)\n"
    "\n"
    "\n"
    "def seen(log, key):\n"
    "    # True when the key is in the log. Every lookup goes through this store.\n"
    "    return key in log\n"
    "\n"
    "\n"
    "def summary(log, found):\n"
    '    """Two numbers, one line.\n'
    "\n"
    "    The report prints the count and the share, in that order.\n"
    '    """\n'
    "    # The store keeps every lookup it has ever answered, and the count\n"
    "    # is what the report prints at the end of the day. Nothing is ever\n"
    "    # removed from it, so the number only goes up.\n"
    "    counted = kept(log)\n"
    "    # Rounded twice.\n"
    "    share = part(log, found)\n"
    "    # The share is printed beside the count, and the two are read\n"
    "    # together: a count with no share says nothing about the store,\n"
    "    # and a share with no count says nothing about the day.\n"
    "    return counted, share  # both, in order\n"
)


#: The compacting stage: a third stage reading the revise the first stage's
#: proof pulled, dealt the `b` and `c` places whose text runs over a cap of
#: two lines, and admitting the edit instructions and `clean`
#: (`decision-log.md Process: #193`).
COMPACTING_STAGE = "6"
COMPACTING_ROLE = "compact"
COMPACTING_CAP = 2

#: `summary`'s remaining four places, which the first stage's four roles mark `clean`
#: and the compacting stage reads out of the revise. `store.py@a7` carries the
#: two-role composition where `block-context` withdraws in turn 1.
UNTOUCHED = (
    "store.py@b13",
    "store.py@b14",
    "store.py@b15",
    "store.py@c15",
)

#: The places the stage deals: over the cap, and in a series it names, on
#: every page of the scope, since `stage open` gathers the stage's binder over
#: the whole scope (`decision-log.md Process: #402`). Two are `summary`'s: the
#: docstring `a7` runs to four lines and is not dealt because `a` is not in
#: the series; `b14` and `c15` stand on one line each. The third is
#: `rate.py@b1`, three lines as the first stage left it. In the order the copy
#: holds them.
DEALT = ("rate.py@b1", "store.py@b13", "store.py@b15")

#: The one the stage condenses, and the one it leaves at length.
PATCHED = "store.py@b13"
KEPT = "store.py@b15"

#: And `rate.py@b1`, which the stage leaves at length too, and why.
RATE_KEPT = "rate.py@b1"
RATE_KEPT_AT_LENGTH = (
    "each line states one fact about the rate, and none of the three is"
    " implied by the others"
)

#: The paragraph at `b13`, as `STORE_FIXTURE` writes it and as the revise
#: still holds it -- the `claim.from` of the one `patch`, which quotes the
#: whole paragraph because the whole paragraph is what a condensation
#: replaces. `tests/gates/test_smoke_fixture.py` holds it to the fixture.
OVER_THE_CAP = (
    "    # The store keeps every lookup it has ever answered, and the count\n"
    "    # is what the report prints at the end of the day. Nothing is ever\n"
    "    # removed from it, so the number only goes up."
)

#: What the compacting role condenses `b13` to, written out by hand -- the
#: `claim.to` of that patch.
CONDENSED = (
    "    # Every lookup is kept, so the count the report prints\n"
    "    # at the end of the day only goes up."
)

#: And why it leaves `b15` at length: a paragraph that cannot come under the
#: cap is reported, never cut (`references/compact.md`), which for a dealt
#: place is a `clean` carrying the reason.
KEPT_AT_LENGTH = (
    "each sentence here is the reason for the next, and cutting one leaves"
    " the other two unexplained"
)

#: The instruction the stage does not admit, planted to be refused by `mark`.
REFUSED_INSTRUCTION = "correct"

#: The chief's ruling on the condensation: the stage's one role alone read
#: `b13`, so its patch goes to the chief like any lone change
#: (`decision-log.md Process: #385`, `#387`), who takes it in.
COMPACTING_DISPOSITIONS = [
    {
        "address": PATCHED,
        "answer": "taken_in",
        "side": COMPACTING_ROLE,
        "reason": "the two lines keep every claim the three made",
    },
]


def write_compacting(run: Path) -> dict[str, Path]:
    """Write the compacting stage's patch clause `.txt` files.

    Args:
        run: the run directory the smoke script writes into.

    Returns:
        `{"from": the paragraph as it stands, "to": the condensed paragraph}`.
    """
    clauses = {
        "from": (run / "compacting-from.txt", OVER_THE_CAP),
        "to": (run / "compacting-to.txt", CONDENSED),
    }
    for path, text in clauses.values():
        path.write_text(text, encoding="utf-8", newline="\n")
    return {key: path for key, (path, _t) in clauses.items()}


def widen(copy: Path, out: Path) -> Path:
    """One edit_copy again, with `correct` added to what it says it admits.

    The hole this plants is a role editing the one field `commands/mark.py`
    and `commands/check.py` read: with `correct` on the copy's own `admits`,
    both let the ruling through, and `collate` is what holds the marks to the
    stage's row instead (`decision-log.md Process: #193`).

    Args:
        copy: the copy `stage open` dealt, as it stands.
        out: where the widened copy is written. Never over `copy`: the smoke
            goes on to use that one.

    Returns:
        The path written.
    """
    held = json.loads(copy.read_text(encoding="utf-8"))
    held["admits"] = [*held.get("admits", []), REFUSED_INSTRUCTION]
    out.write_text(json.dumps(held, indent=2), encoding="utf-8", newline="\n")
    return out


def write_approval(run: Path) -> dict[str, Path]:
    """Write the author's partial approval addresses as `.txt` files.

    Args:
        run: the run directory the smoke script writes into.

    Returns:
        `{"approved": approved.txt, "one-end": one-end.txt}`.
    """
    approved = run / "approved.txt"
    approved.write_text("\n".join(APPROVED) + "\n", encoding="utf-8", newline="\n")
    one_end = run / "one-end.txt"
    one_end.write_text(ONE_END + "\n", encoding="utf-8", newline="\n")
    return {"approved": approved, "one-end": one_end}


#: What the compacting stage's proof must hold as `store.py`: the revise's
#: own page with `b13` condensed and nothing else touched. Its `b15` stands
#: at three lines, which is the place the role reported rather than cut, and
#: the docstring `a7` stands at four, which the stage was never dealt.
COMPACTED_EXPECTED = (
    "def kept(log):\n"
    "    # Every lookup is recorded.\n"
    "    return len(log)\n"
    "\n"
    "\n"
    "def missed(log, found):\n"
    "    # A miss is a lookup the store had no answer for.\n"
    "    # Entries are never removed.\n"
    "    return kept(log) - found\n"
    "\n"
    "\n"
    "def part(log, found):\n"
    "    # Rounded before it is printed.\n"
    "    return round(found / kept(log), 2)"
    "  # two decimal places, as the report asks\n"
    "\n"
    "\n"
    "def empty(log):\n"
    "    # True when the store has answered nothing yet.\n"
    "    return kept(log) == 0\n"
    "\n"
    "\n"
    "# The number of lookups the store has seen.\n"
    "def total(log):\n"
    "    return kept(log)\n"
    "\n"
    "\n"
    "def seen(log, key):\n"
    "    # True when the key is in the log. Each lookup goes through this store.\n"
    "    return key in log\n"
    "\n"
    "\n"
    "def summary(log, found):\n"
    '    """Two numbers, one line.\n'
    "\n"
    "    The report prints the count and share, in that order.\n"
    '    """\n'
    "    # Every lookup is kept, so the count the report prints\n"
    "    # at the end of the day only goes up.\n"
    "    counted = kept(log)\n"
    "    # Rounded twice.\n"
    "    share = part(log, found)\n"
    "    # The share is printed beside the count, and the two are read\n"
    "    # together: a count with no share says nothing about the store,\n"
    "    # and a share with no count says nothing about the day.\n"
    "    return counted, share  # both, in order\n"
)


#: The imprimatur `proof --jacket` writes beside the whole run's drafts.
PROOF_IMPRIMATUR = (
    "{\n"
    '  "fib.py": [\n'
    '    "a0",\n'
    '    "a1",\n'
    '    "a2",\n'
    '    "a3"\n'
    "  ],\n"
    '  "rate.py": [],\n'
    '  "store.py": [\n'
    '    "a7"\n'
    "  ],\n"
    '  "tally.py": []\n'
    "}\n"
)

#: The imprimatur beside the partial approval's one page.
PARTIAL_IMPRIMATUR = '{\n  "store.py": []\n}\n'


def write_proof_imprimatur(root: Path) -> Path:
    """Write `PROOF_IMPRIMATUR` to `root / "imprimatur.json"`.

    Args:
        root: the directory to write into. Not created here.

    Returns:
        The path written.
    """
    path = root / "imprimatur.json"
    path.write_text(PROOF_IMPRIMATUR, encoding="utf-8", newline="\n")
    return path


_PROOF_VIEWS: dict[str, str] = {
    "fib.py.diff": _unified_view(
        [
            (
                "fib.py@a0",
                '"""Fibonacci, counted so the recursion can be seen."""',
                '"""Fibonacci, counted so the recursion can be seen'
                ' -- and why the count matters."""',
            ),
            (
                "fib.py@a1",
                '    """Count each call and pass it through."""',
                str(LANDINGS["fib.py@a1"].text),
            ),
            ("fib.py@a2", "", str(LANDINGS["fib.py@a2"].text)),
            (
                "fib.py@a3",
                '    """The nth Fibonacci number, counting from fib(0) = 0."""',
                str(LANDINGS["fib.py@a3"].text),
            ),
            ("fib.py@b0", "", str(LANDINGS["fib.py@b0"].text)),
            (
                "fib.py@b1",
                "# Module state, written by the wrapper and read by the caller.",
                "",
            ),
            ("fib.py@b8", "", str(LANDINGS["fib.py@b8"].text)),
            (
                "fib.py@b9",
                "# The cache sits inside the decorator stack on purpose: logged sees\n"
                "# every call, cache sees only the misses.",
                str(LANDINGS["fib.py@b9"].text),
            ),
            (
                "fib.py@b14",
                "    # Two calls per level, which is what the counter measures.",
                "",
            ),
            ("fib.py@b15", "", str(LANDINGS["fib.py@b15"].text)),
            ("fib.py@b17", "", str(LANDINGS["fib.py@b17"].text)),
            (
                "fib.py@c1",
                "  # every entry, memoised or not",
                str(LANDINGS["fib.py@c1"].text),
            ),
            ("fib.py@c3", "", str(LANDINGS["fib.py@c3"].text)),
            ("fib.py@c5", "", str(LANDINGS["fib.py@c5"].text)),
            (
                "fib.py@c6",
                "  # the decorator's whole job",
                str(LANDINGS["fib.py@c6"].text),
            ),
        ]
    ),
    "rate.py.diff": _unified_view(
        [
            ("rate.py@b1", COLLIDE_RATE_BASE, str(LANDINGS["rate.py@b1"].text)),
            ("rate.py@b5", COLLIDE_SNIPPET, ""),
            (
                "rate.py@c3",
                "  # share of calls the cache answered",
                str(LANDINGS["rate.py@c3"].text),
            ),
        ]
    ),
    "store.py.diff": _unified_view(
        [
            (
                "store.py@a7",
                '    """Two numbers, one line.\n'
                "\n"
                "    The report prints the count and the share, in that order.\n"
                '    """',
                str(LANDINGS["store.py@a7"].text),
            ),
            (
                "store.py@b1",
                "    # Every lookup is recorded. Entries are never removed.",
                str(LANDINGS["store.py@b1"].text),
            ),
            (
                "store.py@b3",
                "    # A miss is a lookup the store had no answer for.",
                str(LANDINGS["store.py@b3"].text),
            ),
            (
                "store.py@b7",
                "    # True when the store has answered nothing at all.",
                str(LANDINGS["store.py@b7"].text),
            ),
            ("store.py@b8", "", str(LANDINGS["store.py@b8"].text)),
            ("store.py@b9", "    # The number of lookups the store has seen.", ""),
            (
                "store.py@b11",
                "    # True when the key is in the log."
                " Every lookup goes through this store.",
                str(LANDINGS["store.py@b11"].text),
            ),
            ("store.py@b13", OVER_THE_CAP, CONDENSED),
            (
                "store.py@c5",
                "  # two places, as the report wants",
                str(LANDINGS["store.py@c5"].text),
            ),
        ]
    ),
    "tally.py.diff": _unified_view(
        [
            (
                "tally.py@b1",
                "    # Each key is counted once."
                " A repeat asks for a key already counted.",
                str(LANDINGS["tally.py@b1"].text),
            ),
            (
                "tally.py@b3",
                "    # The lookups that asked again.",
                str(LANDINGS["tally.py@b3"].text),
            ),
        ]
    ),
}


def write_proof_views(root: Path) -> list[Path]:
    """Write comparison views into `root / "views"`.

    Args:
        root: the expected bundle directory to write into.

    Returns:
        The paths written.
    """
    views = root / "views"
    views.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name, body in _PROOF_VIEWS.items():
        path = views / name
        path.write_text(body, encoding="utf-8", newline="\n")
        written.append(path)
    return written


def write_compacted_expected(root: Path) -> Path:
    """Write `COMPACTED_EXPECTED` to `root / "store.py"`, as `write_expected` writes.

    One page and no other: the compacting stage's docket schedules the page
    its one condensed place sits on, and a revise holds only what its docket
    schedules.

    Args:
        root: the directory to write into. Not created here.

    Returns:
        The path written.
    """
    path = root / "store.py"
    path.write_text(COMPACTED_EXPECTED, encoding="utf-8", newline="\n")
    return path


def write_partial_expected(root: Path) -> Path:
    """Write `PARTIAL_EXPECTED` to `root / "store.py"`, as `write_expected` writes.

    One page and no other: a revise holds only the pages its docket
    schedules, and a partial approval over two places of `store.py`
    schedules that page alone. `PARTIAL_IMPRIMATUR` and the `.diff`
    comparison view are written beside it, as `proof` writes its sidecars
    beside its drafts over closed `copy-chief` edit copies.

    Args:
        root: the directory to write into. Not created here -- the smoke
            script creates its run's `partial-expected` directory first.

    Returns:
        The path written.
    """
    pages = root / "pages"
    views = root / "views"
    pages.mkdir(parents=True, exist_ok=True)
    views.mkdir(parents=True, exist_ok=True)
    path = pages / "store.py"
    path.write_text(PARTIAL_EXPECTED, encoding="utf-8", newline="\n")
    (root / "imprimatur.json").write_text(
        PARTIAL_IMPRIMATUR, encoding="utf-8", newline="\n"
    )
    (views / "store.py.diff").write_text(
        _unified_view(
            [
                (
                    "store.py@b7",
                    "    # True when the store has answered nothing at all.",
                    str(LANDINGS["store.py@b7"].text),
                ),
                (
                    "store.py@c5",
                    "  # two places, as the report wants",
                    str(LANDINGS["store.py@c5"].text),
                ),
            ]
        ),
        encoding="utf-8",
        newline="\n",
    )
    return path


def write_expected(root: Path) -> tuple[Path, Path, Path, Path]:
    """Write `EXPECTED`, `RATE_EXPECTED`, `STORE_EXPECTED` and `TALLY_EXPECTED`.

    Written with an explicit LF newline, as `write_fixture` writes, so each
    carries the line endings the proof sets from its fixture. The smoke
    script's `diff` stage compares this directory with the proof's using
    `git diff --no-index` under `core.autocrlf=false`, so a line-ending
    difference fails it as a text one does.

    Args:
        root: the directory to write into. Not created here -- the smoke
            script creates its run's `expected` directory first.

    Returns:
        The four paths written, in the order the fixtures are written.
    """
    fib = root / "fib.py"
    fib.write_text(EXPECTED, encoding="utf-8", newline="\n")
    rate = root / "rate.py"
    rate.write_text(RATE_EXPECTED, encoding="utf-8", newline="\n")
    store = root / "store.py"
    store.write_text(STORE_EXPECTED, encoding="utf-8", newline="\n")
    tally = root / "tally.py"
    tally.write_text(TALLY_EXPECTED, encoding="utf-8", newline="\n")
    return fib, rate, store, tally


#: A fifth file, beside the four but never gathered: the binder holds no
#: row for it, so only its page knows the paragraph at `b1`.
NOTES_FIXTURE = (
    "LOGGED = True\n# The count is kept here for the report.\nREPORTED = True\n"
)
#: The paragraph at `notes.py@b1`, which the planted move must keep.
NOTES_PARAGRAPH = "# The count is kept here for the report."
#: Where the planted move lands: a place in the ungathered file.
UNGATHERED_DESTINATION = "notes.py@b1"
#: A line of `store.py`'s whose paragraph the planted move takes.
UNGATHERED_SNIPPET_LINE = "    # True when the store has answered nothing at all."


def write_ungathered_notes(root: Path, run_dir: Path) -> dict[str, Path]:
    """Write `notes.py` and the `.txt` inputs for the ungathered-move sub-plant.

    Writes no JSON container: the smoke script places every ruling through
    `mark`, asserts the refusal on `bad_raw`, then places `good_raw` and closes
    the stage through `collate`, `disposition`, and `stage close`.

    Args:
        root: the checkout directory receiving `notes.py`.
        run_dir: the run directory receiving the `.txt` snippet and raw texts.

    Returns:
        `{"notes", "snippet", "bad_raw", "good_raw"}` -> paths written.
    """
    notes = root / "notes.py"
    notes.write_text(NOTES_FIXTURE, encoding="utf-8", newline="\n")
    snippet = run_dir / "ungathered-snippet.txt"
    snippet.write_text(UNGATHERED_SNIPPET_LINE, encoding="utf-8", newline="\n")
    bad_raw = run_dir / "ungathered-bad-raw.txt"
    bad_raw.write_text(
        NOTES_PARAGRAPH.removesuffix(" report.") + "\n" + UNGATHERED_SNIPPET_LINE,
        encoding="utf-8",
        newline="\n",
    )
    good_raw = run_dir / "ungathered-good-raw.txt"
    good_raw.write_text(
        NOTES_PARAGRAPH + "\n" + UNGATHERED_SNIPPET_LINE,
        encoding="utf-8",
        newline="\n",
    )
    return {
        "notes": notes,
        "snippet": snippet,
        "bad_raw": bad_raw,
        "good_raw": good_raw,
    }


#: Fixture pages for the `4a -> 4c(/2) -> 6` set-proof smoke section.
#: `alpha.py` holds an `f0` shebang for stage `4a`, a four-line comment `b1`
#: for two-width wrap agreement (and stage `6`'s cap of 2), an empty interior
#: `b5` above `return total`, and a trailing `c6` for a contested place that
#: settles in turn 1.
SET_ALPHA_FIXTURE = (
    "#!/usr/bin/env python3\n"
    '"""Alpha helpers."""\n'
    "\n"
    "\n"
    "def compute(values):\n"
    '    """Sum values with a guard."""\n'
    "    # Keep every positive value before summing, because negative entries\n"
    "    # represent reversals that belong in a separate audit ledger rather\n"
    "    # than inside this total, and callers rely on that separation when\n"
    "    # reconciling daily totals against exported settlement reports.\n"
    "    total = 0\n"
    "    for value in values:\n"
    "        if value > 0:\n"
    "            total += value\n"
    "    return total\n"
    "\n"
    "\n"
    "def scale(value, factor):  # unit scaling\n"
    "    return value * factor\n"
)

#: Second page for the `4a -> 4c(/2) -> 6` set-proof section so `/2` sharding
#: deals `alpha.py` and `beta.py` to separate shards. `beta.py@b1` is contested
#: and then withdrawn by both proposing roles in turn 1.
SET_BETA_FIXTURE = (
    '"""Beta helpers."""\n'
    "\n"
    "\n"
    "def clamp(value, limit):\n"
    "    # Cap value at limit.\n"
    "    return min(value, limit)\n"
)

SET_ALPHA_B1_BASE = (
    "    # Keep every positive value before summing, because negative entries\n"
    "    # represent reversals that belong in a separate audit ledger rather\n"
    "    # than inside this total, and callers rely on that separation when\n"
    "    # reconciling daily totals against exported settlement reports."
)

SET_ALPHA_B1_60 = (
    "    # Keep every positive value before summing, because\n"
    "    # negative values represent reversals that belong in a\n"
    "    # separate audit ledger rather than inside this total,\n"
    "    # and callers rely on that separation when reconciling\n"
    "    # daily totals against exported settlement reports."
)

SET_ALPHA_B1_80 = (
    "    # Keep every positive value before summing, because negative values\n"
    "    # represent reversals that belong in a separate audit ledger rather than\n"
    "    # inside this total, and callers rely on that separation when reconciling\n"
    "    # daily totals against exported settlement reports."
)


def write_set_proof_plant(repo: Path, run_dir: Path) -> dict[str, Path]:
    """Write the `.py` fixtures and `.txt` inputs for the `set_proof` section.

    Args:
        repo: checkout directory receiving `alpha.py` and `beta.py`.
        run_dir: run directory receiving `.txt` prose files for `mark`.

    Returns:
        Logical name -> path written.
    """
    alpha = repo / "alpha.py"
    alpha.write_text(SET_ALPHA_FIXTURE, encoding="utf-8", newline="\n")
    beta = repo / "beta.py"
    beta.write_text(SET_BETA_FIXTURE, encoding="utf-8", newline="\n")
    texts = {
        "f0_move": ("set-alpha-f0-move.txt", "#!/usr/bin/env python3"),
        "b1_base": ("set-alpha-b1-base.txt", SET_ALPHA_B1_BASE),
        "b1_60": ("set-alpha-b1-60.txt", SET_ALPHA_B1_60),
        "b1_80": ("set-alpha-b1-80.txt", SET_ALPHA_B1_80),
        "b5_add": ("set-alpha-b5-add.txt", "    # Negative values are ignored here."),
    }
    out = {"alpha": alpha, "beta": beta}
    for key, (name, body) in texts.items():
        path = run_dir / name
        path.write_text(body, encoding="utf-8", newline="\n")
        out[key] = path
    return out


MULTI_CONCERN_FIXTURE = (
    "def fetch(items):\n    # Cache is never cleared.\n    return items\n"
)


def write_multi_concern_plant(repo: Path) -> dict[str, Path]:
    """Write the `.py` fixture for the multi-role code-concern check."""
    concern = repo / "concern.py"
    concern.write_text(MULTI_CONCERN_FIXTURE, encoding="utf-8", newline="\n")
    return {"concern": concern}


FREEFORM_PY_FIXTURE = (
    "def greet(name):\n    # Return a greeting.\n    return f'hello {name}'\n"
)

FREEFORM_GUIDE_FIXTURE = (
    "// Operations guide\n// Run the helper after updating config.\n"
)

FREEFORM_GUIDE_DRAFT = "// Operations guide\n// Run the helper after checking config.\n"


def write_freeform_plant(repo: Path, run_dir: Path) -> dict[str, Path]:
    """Write the `.py` and freeform `.js` files for the freeform CLI section."""
    helper = repo / "helper.py"
    helper.write_text(FREEFORM_PY_FIXTURE, encoding="utf-8", newline="\n")
    guide = repo / "guide.js"
    guide.write_text(FREEFORM_GUIDE_FIXTURE, encoding="utf-8", newline="\n")
    draft = run_dir / "freeform-guide-draft.txt"
    draft.write_text(FREEFORM_GUIDE_DRAFT, encoding="utf-8", newline="\n")
    return {"helper": helper, "guide": guide, "draft": draft}


CROSS_STAGE_A_FIXTURE = (
    "x = 0\n"
    "# Vacated note.\n"
    "x = 1\n"
    "# Kept first.\n"
    "\n"
    "# Movable second.\n"
    "def target():\n"
    "    return x\n"
)

CROSS_STAGE_B_FIXTURE = "z = 9\n"


def write_cross_stage_plant(repo: Path, run_dir: Path) -> dict[str, Path]:
    """Write the `.py` fixtures and `.txt` inputs for the `cross_stage` section."""
    cross_a = repo / "cross_a.py"
    cross_a.write_text(CROSS_STAGE_A_FIXTURE, encoding="utf-8", newline="\n")
    cross_b = repo / "cross_b.py"
    cross_b.write_text(CROSS_STAGE_B_FIXTURE, encoding="utf-8", newline="\n")
    texts = {
        "b1_move": ("cross-b1-move.txt", "# Vacated note."),
        "b2_move": ("cross-b2-move.txt", "# Movable second."),
        "a1_doc": ("cross-a1-doc.txt", '    """Movable second."""'),
        "b1_add": ("cross-b1-add.txt", "# Replacement note on x."),
    }
    out = {"cross_a": cross_a, "cross_b": cross_b}
    for key, (name, body) in texts.items():
        path = run_dir / name
        path.write_text(body, encoding="utf-8", newline="\n")
        out[key] = path
    return out
