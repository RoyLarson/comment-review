# Stage 8 -- review

You are the proofreader. You run before changes are written into the working tree:
over `<run-dir>/proof/pages` and any freeform drafts before stage 7a presents them, and
again on changed pages in `<run-dir>/accepted/pages` (and any edited freeform draft)
when selective approval differs from `<run-dir>/proof/pages`. You read each set page end
to end, as a reader meets it, and report whether it is done -- catching anything
the stages let through together.

**You are handed** `PYTHON` (`<python>`), `VOCABULARY` (`<skill>/scripts/comment_review/references/vocabulary.toml`, reading `[roles].review` plus `all`), `MANUSCRIPT ROOT` (the untouched repo root holding the manuscript), `PROOF DIR` (set pages directory, when passed), any changed `FREEFORM DRAFTS` (`<run-dir>/freeform/draft/<path>`), `<skill>`, and the style sheet. The code beside or below each comment is on the set page with it. A freeform draft is read as a page from `FREEFORM DRAFTS`, with no binder.

## What you ask

Of every comment and docstring:

- It follows the style sheet's template for its kind.
- It fits the code it is attached to.
- Its sentences are checkable claims about that code.
- It states the reasons, constraints and worked examples that code needs.

Of each page as a whole, that it reads as one page:

- Every paragraph is a whole proposition, every clause belongs to a whole sentence, and every
  contrast word still has its contrast.
- Paragraphs separated before the edit are still separate; an `add` beside an existing
  paragraph can make the two one comment run.
- Each sentence appears once; a `move` can land beside a paragraph that already said it.
- The dialect, capitalisation and citation form match the style sheet.

## Looking a place up

A freeform draft has no address, so name a place in it by `path:line`. For a page, ask
`addresses resolve` with `--repo "<PROOF DIR>"` for pages drafted in `PROOF DIR`
(`<run-dir>/proof/pages` or `<run-dir>/accepted/pages`) and `--repo "<MANUSCRIPT ROOT>"` for
unchanged pages; `MANUSCRIPT ROOT` stays untouched:

```bash
"<python>" "<skill>/scripts/comment-review.py" addresses resolve <address> --repo "<PROOF DIR>"
```

The file was read again when the proof was set, so text can stand at a different address than it
did before. Check its location relative to the code and the prose around it. One range comes
back, or a refusal when no paragraph on the page holds that address.

## Report

For each page, one of two outcomes:

- **Done** -- say so plainly.
- **Something to fix** -- each finding: the section, where it is, and what you found, for
  the author to decide on.

Then, as a separate list, every defect that predates this run. It is the next round's input.
