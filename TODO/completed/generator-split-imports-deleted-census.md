# Update evals/generator_split.py past deleted census module

```
Status:   closed
Progress: 1 of 1 tasks closed
Owner:    testing
Requires-Roy: false
Raised:   2026-12-24 (simplify)
```

## Objective

`evals/generator_split.py:29-35` (documented in `AGENTS.md` under Commands)
inserts `plugins/comment-review/skills/comment-review/scripts` onto `sys.path`
and executes `import census`, which fails immediately with `ModuleNotFoundError`
because `census.py` was replaced by `comment_review.binder.page.page_for`. It
also defines a local `git()` wrapper (`lines 69-79`) without
`core.quotePath=false`.

Update `evals/generator_split.py` to page corpus files through the current
`src/comment_review` reader/page entry point (or document and pin its standalone
interface) so `uv run python evals/generator_split.py <corpus-dir>` runs again.

## Tasks

- [x] T1 | Updated evals/generator_split.py to page via src/comment_review | c3205fe9 | Update
      evals/generator_split.py to page files without deleted census
        > 2026-12-24 Check: evals/generator_split.py imports without ModuleNotFoundError
