# P6

- ID: P6
- Run record: [run-record.md](../../run-record.md)
- Statement: `stage_of` and `Fold` treat `COVERS` (`f`-series) places as covered by `downstream_readers` even though `handed()` excludes `f` places from downstream `4c` binders and copies.
- Consequence: Lone `4a` (`ownership-context`) non-drop edits and moves touching `f0`/`f1` auto-settle via `downstream_readers=True` with neither `copy-chief` disposition nor any `4c` editorial reader, while explicit `--series 4c=a,b,c` (matching what `handed()` actually deals) makes `current_series <= covered_downstream` false and disables `4a` auto-settlement even for `a`, `b`, and `c` places.
- Primary locations: src/comment_review/flows/stage.py:1244-1251; src/comment_review/binder/addresses.py:78-97; src/comment_review/desk/evaluate/passes.py:828-835; src/comment_review/desk/evaluate/move.py:193-198
- Parts:
  - C7 (companion) | Companion finding (no reviewer counterevidence); collator and checker reads of `src/comment_review/flows/stage.py:1245-1250` and `src/comment_review/binder/addresses.py:97` confirmed `stage_of` defaults empty `row.series` to `ADDRESSED` (`a,b,c,f`) whereas `handed()` excludes `COVERS` (`f`).
  - W5 (rank 5; category: behavioral, secondary: contract, domain-model; introduced) | `f`-place human matter approval (`flows/human.py:109-143`) is a pre-fold author-permission gate rather than an editorial second reader (lone `4c` `f`-place marks still route to `copy-chief` when `downstream_readers=False`), and `tests/test_stage.py:695-717` encoded the `series=["f"] -> 4c` assumption without checking whether `4c` receives `f` slots.
  - A7 (rank 7; category: domain-model, secondary: architectural, terminology; introduced), sites src/comment_review/flows/stage.py:1244-1251; src/comment_review/binder/addresses.py:78-97 | Human matter approval checks author permission on file headers rather than editorial/style-sheet review by `4c` or `copy-chief`, and stage separation does not fix `ADDRESSED` vs `ADDRESSED - {COVERS}` when `4c` declares `--series 4c=a,b,c`.
  - D5 (rank 5; category: contract, secondary: domain-model, terminology; introduced), sites src/comment_review/flows/stage.py:1244-1251; src/comment_review/binder/addresses.py:78-97; src/comment_review/desk/evaluate/passes.py:828-835; src/comment_review/desk/evaluate/move.py:193-198 | Compressing downstream multi-role coverage into one stage-wide `bool` over `ADDRESSED` (`a,b,c,f`) auto-settles `f`-series places that `handed()` excludes from downstream stage deals.
- Sound contrasts: none
- Outcome: unchosen
