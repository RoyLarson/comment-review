# Replace custom edit-context comparisons with git operations

```
Status:   open
Progress: 1 of 6 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-11-29 (review)
```

## Objective

Architectural review (2026-11-29) of `src/comment_review/` (28,226 Python lines
across 118 `.py` files) examining how much of the custom addressing, edit-copy,
collation, merge, selection, docket, galley, and compositor pipeline
reimplements file comparisons and merges that `git` provides natively.

### Measured footprint in `src/comment_review/`

- **Custom edit/address/merge/selection/splicing pipeline (~17,996 Python lines, 63.8% of `src/comment_review/`):**
  - Addressing and binder (`reading/addresser.py`, `reading/series.py`, `reading/python/line_breaks.py`, `binder/*`, `flows/{addresses,on_the_page,page_for}.py`, `commands/addresses.py`): 2,904 lines.
  - Custom diff, N-way token merge, and comment prose cutting (`differences.py`, `reading/comment.py` cut/unwrap helpers): 416 lines.
  - Desk middle (`desk/*` excluding citation verification in `desk/collator.py`): 5,188 lines.
  - Middle/turn/stage/jacket flows (`flows/{distribute,fan_out,fill,mark_errors,places,answers,bus,human,proof_io,reading_context,jacket,stage,topology}.py` and non-citation parts of `flows/verify.py`): 4,679 lines.
  - Write serialization and whole-file reconstruction (`docket/*`, `results/{galley,compositor}.py`, `flows/{compositor,imprimatur,proof_setter,revise,transcribe}.py`): 2,735 lines.
  - Command-line wrappers for those custom formats (`commands/{check,collate,compare,compositor,disposition,distribute,mark,proof,report,stage,topology,turn}.py`): 2,074 lines.
- **Language-aware and repo-aware checks `git` does not provide (~10,230 Python lines):**
  - Python and Rust lexical scanners, structure/doc attachment, and executable-code preservation (`reading/python/*` 2,630 lines, `reading/rust/*` 2,894 lines, core `reading/*` ~1,200 lines, `flows/prove_unchanged.py` 143 lines).
  - Delimiter-stripped sentence-retention check (`flows/lost.py` 177 lines), repo citation line check (`desk/collator.py` ~140 lines), and symbol/referrer extraction (`concordance/*` 183 lines, `flows/referrers.py` 52 lines).

### Where custom code duplicates `git` operations

1. **Changes from base to a reviewer's edit context:**
   - Reviewers invoke `mark` per slot (`flows/fill.py`, 574 lines), where `derived_change` (`desk/marks/rules.py:66-150`) and `Fragment.cut` (`reading/comment.py:58-155`) splice substrings into JSON `raw_text`, then reconstruct files through `Docket` -> `galley.reset` -> `compositor.set_page` -> `proof_setter._reread` (`flows/proof_setter.py:510-648`).
   - By contrast, `src/plugin/skills/comment-review/references/freeform.md` already has reviewers edit file copies directly and derives text changes with `git diff --no-index`.
2. **Changes and merges across edit contexts (fast-forward vs incompatible edits):**
   - `differences.compose` (`src/comment_review/differences.py:65-191`) reimplements 3-way/N-way merge over `difflib.SequenceMatcher` line and regex word tokens, while `desk/evaluate/passes.py:464-529` (`_from_sides`) implements fast-forward (`State.STANDS` / `State.AGREED`), non-overlapping composition (`State.COMPOSED`), and conflict escalation (`State.CONTESTED`, `CannotCompose`).
   - Token-level merging without line context produced `"the the test_retry_* tests tests"` in an 82-page run (`TODO/a-reviewer-proof-shows-no-comparison.md`), whereas `git merge-file` (`--diff3`) handles identical/single-side fast-forwards, disjoint hunk merges, and `<<<<<<< / ||||||| / ======= / >>>>>>>` conflict markers in source context.
3. **Working-tree snapshots and inter-stage selection (`--only`):**
   - `SKILL.md:109` creates `--ref` with `git stash create`, yet `flows/jacket.py:365-471` (`snapshot_manuscript`) spins up a worktree and copies changed/untracked files byte-for-byte into `manuscript/` plus `manuscript-deleted.json`.
   - Because `Schedule` checks whole-file 16-hex `sha` (`flows/proof_setter.py:386-392`), declining one stage-`4a` edit in a file via `proof --jacket --only` causes `flows/stage.py:664-674` to refuse disjoint stage-`4c` edits elsewhere in that same file. Patch/hunk selection (`git apply --3way` / `git merge-file`) applies disjoint hunks independently.

## Tasks

- [x] T1 | Ruled #427: unified file-copy and git merge-file workflow | 3828ad783881153c36621d1dd43ff639a7c24056 | Decide
      which edit-context comparisons move to git operations
        > 2026-11-29 Check: decision recorded in docs/decision-log.md
        > 2026-11-29 Outcome: unified file-copy + git merge-file workflow (#427)
- [ ] T2 | Define the sidecar schema for citations, queries, moves, swept
        > 2026-11-29 Check: schema parses citations, queries, moves, swept
- [ ] T3 | Validate edited reviewer files for code invariance, series, caps
        > 2026-11-29 Check: code edits, disallowed series, over-cap edits fail
- [ ] T4 | Merge reviewer edit contexts with git merge-file --diff3
        > 2026-11-29 Check: disjoint edits merge; overlapping edits emit diff3
- [ ] T5 | Apply selected stage hunks with git three-way patch operations
        > 2026-11-29 Check: declining an earlier hunk keeps disjoint later hunks
- [ ] T6 | Remove retired cue wire, binder, desk, docket, compositor modules
        > 2026-11-29 Check: pytest, ruff, ty, shipped-syntax, vocabulary pass
