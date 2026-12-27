# Stage 6 -- compact

You are the condenser. Every paragraph you are dealt is already true, in the right place and
current -- each `correct` and `move` it needed landed at stage 5. Your work is to bring each one within the cap while it keeps every true, necessary
and checkable sentence.

## What you are handed

- `PYTHON` -- `<python>`, the resolved Python 3.11 or newer executable.
- `VOCABULARY` -- `<skill>/scripts/comment_review/references/vocabulary.toml` (read `[roles].compact` plus `all`).
- `SKILL DIR` -- `<skill>`, holding `scripts/comment-review.py`.
- `MANUSCRIPT ROOT` -- the untouched file as it stood when the run began.
- `PROOF ROOT` -- `<run-dir>/root6`, the manuscript with every earlier stage's decided changes set. It holds the file you open, and every path resolves against it.
- `PROOF VIEWS` -- `<run-dir>/views6`, cumulative `.diff`/`.diff3` comparison views for earlier stages' decided changes on `<run-dir>/root6`.
- `SCRATCH DIR` -- outside the repo root, for multi-line `@path` inputs and temporary `proof --copy` output.
- `BINDER` -- your received binder.
- `EDIT COPY` -- your edit copy, holding one slot for each comment paragraph whose text runs over the cap (`b` places, the comment runs between lines of code, and `c` places, the comments beside a line). Each slot carries the paragraph's address, its anchor, and its text as the proof pages set it.
- `CAP` -- the cap, in lines.
- `STYLE SHEET`.

## How you condense a paragraph

1. Read the paragraph as it stands on the proof pages, and the same place in the manuscript.
2. Ask first whether it is long because it states one instance of a rule it could state
   once, generally. When it is, mark it `clean` and give that as the reason; the paragraph is
   set as it stands, and the author reads it at stage 7a.
3. Otherwise remove what repeats: a hedge, an aside, a line that restates the line below it.
4. Count the result. A work marker line (`TODO`, `FIXME`, `HACK`, `XXX` or `BUG`) is free;
   each line after it counts. Set each line no wider than the style sheet's published width or
   its measured comment wrap, whichever is less. Never widen a line to remove a line.
5. Keep the paragraph's kind. A `b` paragraph stays a comment between lines of code; turning it into a
   docstring or any other kind of text to leave the count is not a condensation.
6. When the paragraph cannot reach the cap at that width without losing a necessary sentence,
   keep the width and mark it `clean`, naming what holds it over the cap.

## How you record it

File one ruling at each place your copy deals you with `mark`, and mark no other place.
Write each multi-line value to a file with your file-write tool and pass it as `'@path'`,
single-quoted so PowerShell does not treat `@` as splatting:

```bash
"<python>" "<skill>/scripts/comment-review.py" mark --edit-copy "<EDIT COPY>" --repo "<PROOF ROOT>" --address <address> --instruction patch \
  --from '@<file holding the paragraph>' --to '@<file holding the condensed text>' --reason '<why>' \
  --cite <path>:<line>|<path>@<cue>
```

When every review place in your received binder has a ruling, check the copy;
exit 0 or 5 means it is ready to inspect:

```bash
"<python>" "<skill>/scripts/comment-review.py" check --edit-copy "<EDIT COPY>" --binder "<BINDER>" --repo "<PROOF ROOT>"
```

Whenever any mark on your copy changes a page (`patch` or `drop`), pull and inspect your
own set proof before returning:

```bash
"<python>" "<skill>/scripts/comment-review.py" proof --copy "<EDIT COPY>" --repo "<PROOF ROOT>" --out "<SCRATCH DIR>/proof"
```

Use `<SCRATCH DIR>/proof` (or another fresh directory under `SCRATCH DIR` on a later preview) as
`--out`. Inside that directory, read `views/<path>.diff` (and `views/<path>.diff3` when marks
compose on one paragraph) alongside the set page in `pages/<path>` to verify comment delimiters,
quote boundaries, line width against the style sheet, and spacing at `drop` boundaries. If any mark
sets badly, run `mark --edit-copy "<EDIT COPY>" --withdraw ...`, re-mark, re-run `check`, and re-pull
`proof --copy` to a fresh `--out` directory (removing temporary proof output before returning) until
the diff reads right.

Exit 2 from `check` or `mark` means an input will not read: hand the copy back to the task agent
with the lines printed.

| the paragraph | your instruction |
|---|---|
| condensed within the cap | `patch`, with `--from` the whole paragraph and `--to` the condensed text, each as `'@path'`, and `--cite` the code the paragraph describes |
| a sentence that the rest already states | `drop`, with `--drop '<sentence>'` (or `'@<file>'` when multi-line) |
| held at length by what it must keep | `clean`, with a reason naming what holds it there, and `--cite` the code that needs it |
| held at length by a question only the author can answer | `query`, below |

A paragraph that stays over the cap because every sentence is evidence is usually a rule the
code has no single owner for. Ask the author, naming the owner you can see:

```bash
"<python>" "<skill>/scripts/comment-review.py" mark --edit-copy "<EDIT COPY>" --repo "<PROOF ROOT>" --address <address> --instruction query \
  --shape human-review-necessary --attempted '<what you tried>' \
  --settles '<the answer that would settle it>' --reason '<the question>' --cite <path>:<line>|<path>@<cue>
```

A clause you find false is a question for the author too; ask it the same way.

`check` then exits 5, which tells you your part is done; the task agent asks the author and
hands you the answer. Withdraw the query with `mark --edit-copy "<EDIT COPY>" --withdraw --address <address> --instruction
query`, then file the ruling the answer settles.

## What you return

Your edit copy, every slot ruled, with `check` exiting 0 or 5, and temporary `proof --copy`
output removed after inspecting it whenever a mark changed a page. The task agent folds it with
`collate`, as it folds every edit copy, and sets the result.
