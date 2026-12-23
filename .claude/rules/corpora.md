---
paths:
  - "corpora/**"
  - "evals/**"
  - "scripts/fetch_corpora.py"
---

# Corpora and grading rules
## Corpora are fetched, never vendored

`corpora/corpora.toml` pins public repositories at specific refs, chosen for variety of prose
convention. A `local` corpus becomes a `git worktree` of a repo already on the machine; a `public` one is a
sparse clone at a tag. `corpora/*/` is gitignored -- only the manifest and the fetch script are
tracked. Corpora used with `evals/generator_split.py` must be fetched with `depth = 0` (full
history) since it depends on `git blame`.

## There is no end-to-end grade

There is no end-to-end grade. `grade_hazards.py` and the twelve planted
hazards are not in this tree; they were tied to a corpus this repo cannot ship.
The rule they enforced stands and has nowhere to run: grade from the diff,
never from the run's own report -- self-reported confidence was measured not to
discriminate a real finding from a fabricated one. Rebuilding it means restating
each hazard, naming the failure precisely without copying the code it was found
in, and planting the set on one of the public corpora.
