# P29

- ID: P29
- Run record: [run-record.md](../../run-record.md)
- Statement: Baseline, tree-root, and binder names (`original`, `manuscript`, `BINDER`, `--repo`) conflate stage-input vs run-start trees, delta overlays vs full checkouts, shard-received binders vs scope binders, and sparse draft directories vs git repositories.
- Consequence: At Stages `4c` and `6`, `ORIGINAL ROOT` / `original_binder.json` (run-start `<repo>`, reintroducing the sense retired by `Process: #396, #409`) and `original` in `taken_in --side original` (`PROOF ROOT` with earlier stages' edits applied) denote different file contents; `<run-dir>/manuscript/` holds only a partial delta overlay relative to `jacket.ref` rather than the full `manuscript`; packet `BINDER` hands a shard/series/cap-narrowed `received_binder` while `vocabulary.toml:23` defines `binder` as every page in scope; and `--repo` receives non-git `PROOF DIR` in `references/review.md:37`.
- Primary locations: src/comment_review/references/vocabulary.toml:23; src/comment_review/references/vocabulary.toml:73-74; docs/vocabulary.md:64; src/comment_review/desk/proof/disposition.py:31; src/comment_review/flows/stage.py:133; src/comment_review/flows/stage.py:492-545; src/comment_review/flows/stage.py:629; src/comment_review/flows/jacket.py:69-73; src/comment_review/flows/jacket.py:377-435; src/plugin/skills/comment-review/SKILL.md:387-389; src/plugin/skills/comment-review/references/reviewer-brief.md:27-34; src/plugin/skills/comment-review/references/review.md:37
- Parts:
  - N6 (rank 6; category: terminology, secondary: contract; introduced) | `vocabulary.toml:73` documents both senses of `original` consecutively and `addresses resolve` treats `--repo` as a plain directory without invoking `git`, which avoids an immediate crash in `addresses resolve` without removing the competing referents of `original`, `manuscript`, `BINDER`, and `--repo` across stages.
- Sound contrasts: none
- Outcome: unchosen
