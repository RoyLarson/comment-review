# Fix non-prose targets in ground_truth.py and >6L% denominator

```
Status:   open
Progress: 0 of 3 tasks closed
Owner:    testing
Requires-Roy: false
Raised:   2026-12-25 (intent-subversion audit (2026-12-25))
```

## Objective

Audit of `evidence/ga/ground_truth.py` and `evals/generator_split.py` found
three measurement distortions (`docs/gates.md` Mode 1):

1. `evidence/ga/ground_truth.py:131-133` adds every pure insertion hunk (`count
   == 0`) as a changed prose target without inspecting the added `+` lines, so
   pure code insertions score as missed comment-review targets.
2. `evidence/ga/ground_truth.py:24-30` (`prose_lines`) classifies prose by raw
   `lstrip().startswith("#")`, counting `#` lines inside multi-line string
   literals while missing trailing comments (`x = 1  # note`).
3. `evals/generator_split.py:233-236` computes `>6L%` with a `Kind.COMMENT`-only
   numerator divided by all paragraphs (including docstrings and trailing
   comments).

## Tasks

- [ ] T1 | Exclude pure code insertions from prose targets in ground_truth
        > 2026-12-25 Check: pure code insertion hunk adds zero prose target lines
- [ ] T2 | Detect prose lines lexically in evidence/ga/ground_truth.py
        > 2026-12-25 Check: ground_truth counts trailing comments without literal #
- [ ] T3 | Match >6L% numerator kind to denominator in generator_split.py
        > 2026-12-25 Check: >6L% divides over-cap comments by Kind.COMMENT total
