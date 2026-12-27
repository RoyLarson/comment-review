# Stage 7b -- write

The author has read each set page and freeform draft beside the manuscript (along with the
Proofreader's pre-presentation findings on `<run-dir>/proof/pages` and `<run-dir>/freeform/draft`) and
accepted all of it, some places, or none. This stage re-runs the Proofreader when selective
approval or any edit to a freeform draft after the last Proofreader read invalidates that blanket
read, proves the code in every accepted draft is unchanged, runs the repo's own check on the
drafts, and writes them into the working tree.

## Choose the drafts

- **All of it.** Blanket approval uses `<run-dir>/proof` (set pages in `<run-dir>/proof/pages`), already read by the Proofreader before
  stage 7a presented it, one draft per page.
- **Some places.** The author may name accepted or excluded files, hunks, or comments in plain
  language (or by `<stage>:<address>`). Resolve plain-language selections against each stage's
  `<run-dir>/<stage>_chief.json` (`sheets[].places` and `moves`, honoring the move and
  `drop`+`add` wholeness rules below; freeform drafts are selected by whole file path under
  **Freeform files**, not `--only`), then set those places alone into a fresh directory:

  ```bash
  "<python>" "<skill>/scripts/comment-review.py" proof --jacket "<run-dir>/jacket.json" --repo . \
    --only <stage>:<address> --only <stage>:<address> --out "<run-dir>/accepted"
  ```

  Selective approval invalidates the blanket Proofreader read on every page whose accepted places
  differ from `<run-dir>/proof/pages`.

  A later stage read the pages the earlier ones left. Where the author declined an earlier
  stage's place on a page a later stage changed, `proof` refuses, naming that place: show the
  author both and ask whether to accept the earlier change too, or decline the later stage's
  places on that page.

  A move is approved as a whole: name both of its ends, or neither. `proof`
  refuses one end named alone. When the author accepts one end, show them both
  and ask.

  The same sentence marked in two files is one finding. When the author accepted it in one
  file and left the other, ask which they want in both.
- **Freeform files.** An accepted file's draft is `<run-dir>/freeform/draft/<path>`, as the author
  left it. Any edit made to the draft after the last Proofreader read invalidates that read for
  that file and triggers the re-read below; step 1 checks the draft unchecked as freeform.
- **A `drop` and an `add` that name each other** are approved as a whole. When a selection holds
  one half, show the author both and ask.
- **None.** Run **Worktree cleanup** below; the run ends here, with the tree as it was.

## Re-read on selective approval

Under blanket approval with no edits to any freeform draft after the last Proofreader read, skip
to Step 1.

When selective approval ran `proof --jacket` into `<run-dir>/accepted` or a freeform draft was
edited after the last Proofreader read, dispatch `comment-review:comment-review-review`
(read-only, pasting `references/review.md` whole) with `PYTHON` (`<python>`), `VOCABULARY`
(`<skill>/scripts/comment_review/references/vocabulary.toml`, reading `[roles].review` plus `all`),
`MANUSCRIPT ROOT` (`.`), `PROOF DIR` (`"<run-dir>/accepted/pages"`, omitted when only freeform
drafts changed), any edited `FREEFORM DRAFTS` (`"<run-dir>/freeform/draft/<path>"`), `<skill>`,
and the style sheet. Scope the re-read to changed pages (against `<run-dir>/proof/pages`) and
edited drafts.

If that re-read reports any finding on the selectively set pages or edited drafts, bring it to the
author for acceptance before copying anything into the working tree. Nothing is written to the
working tree until every review finding is accepted.

## Step 1 -- prove unchanged

Prove the code in every draft reads the same as the file in the working tree (`<bundle>` is
`<run-dir>/proof` or `<run-dir>/accepted`). Run the first command on accepted reader-backed pages
when any are accepted, and the second (omitting `--imprimatur`) on accepted freeform drafts when
any are accepted:

```bash
"<python>" "<skill>/scripts/comment-review.py" prove_unchanged --drafts "<bundle>/pages" \
  --imprimatur "<bundle>/imprimatur.json" \
  --repo . <path> ...
```

```bash
"<python>" "<skill>/scripts/comment-review.py" prove_unchanged --drafts "<run-dir>/freeform/draft" \
  --repo . <freeform-path> ...
```

`prove_unchanged` prints `PROVEN` for each page whose code is unchanged. When it refuses a page,
write nothing: bring the author what it printed. For a freeform file it prints `UNCHECKED  <path>:
no reader -- formatter and compiler are the check` and exits `0`. That is the expected answer, and
the report states it as unchecked, never as proven.

## Step 2 -- validate locally

After `prove_unchanged` succeeds, build `"<run-dir>/build"` using **Temporary validation
worktree** below, and on every exit from this stage -- written, refused, or declined -- run
**Worktree cleanup** below:

1. Run the check command stage 1 recorded in `"<run-dir>/build"`, the project's doctests where it
   has them, and any compilation or syntax check the project's local tools support, and keep the
   results as the baseline.
2. Copy each accepted page from `"<bundle>/pages/<path>"` (and each accepted freeform draft from
   `"<run-dir>/freeform/draft/<path>"`) over its `<path>` in `"<run-dir>/build"` and run the same
   checks again.

The drafts pass when they pass everything the baseline passed. Where they fail something the
baseline passed, write nothing: bring the author the output and the pages it names.

## Temporary validation worktree

To validate drafts against the working tree as it stands at `<worktree>` (for example,
`"<run-dir>/freeform-build"` at stage 7a or `"<run-dir>/build"` at stage 7b):

1. Record the commit `git stash create` prints, or `HEAD` when it prints nothing (capturing all
   current tracked working-tree edits, including out-of-scope edits made mid-run), and run
   `git worktree add --detach "<worktree>" <that commit>`.
2. Copy every current unignored untracked file reported by
   `git -c core.quotePath=false ls-files --others --exclude-standard` from `<repo>` to its
   repo-relative path under `"<worktree>"`, creating parent directories.

## Step 3 -- write

For each draft (`"<bundle>/pages/<path>"` for a page, or `"<run-dir>/freeform/draft/<path>"` for a
freeform file), keep the output of `git diff --no-index "<path>" "<draft>"` for the report, then
copy the draft over its `<path>` in the working tree. When the author approved appending removed
history facts to the history home recorded in stage 1's style sheet, append that approved entry
there and keep the diff of the history-home file (`git diff --no-index` for a new file, or
`git diff` for an existing one) for the report alongside the draft diffs. Write the updated style
sheet to `.claude/comment-review/style-sheet.md` (or `style` when given).

## Report

- the pages and freeform files written, and the places accepted and left
- any history-home entry appended for removed history facts
- what any selective-approval Proofreader re-read reported and how the author accepted it
- what `prove_unchanged` printed
- separately, the check command and the doctests, their baseline, and their result with the drafts
- each freeform language not verified
- the diffs step 3 kept, which show exactly what the run changed and nothing the author
  changed before it

With the accepted, Proofreader-read, `prove_unchanged`-proven, locally validated drafts and style
sheet written into the working tree (and temporary worktrees removed), close out with the author:
they already hold the Proofreader's separate list of pre-existing defects and choose whether the
run is done, starts a new round on those defects, or asks for an immediate follow-up.

## Worktree cleanup

On every exit from stage 7b -- written, refused, or declined -- remove stage worktrees with:

```bash
"<python>" "<skill>/scripts/comment-review.py" stage cleanup --jacket "<run-dir>/jacket.json" --repo .
```

and remove `"<run-dir>/build"` (plus `"<run-dir>/freeform-precheck"` or `"<run-dir>/freeform-build"`
if present) with `git worktree remove --force "<worktree>"`.
