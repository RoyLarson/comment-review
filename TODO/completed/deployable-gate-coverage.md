# Close shipped gate coverage holes and plugin.json overclaim

```
Status:   closed
Progress: 6 of 6 tasks closed
Owner:    systems
Requires-Roy: false
Raised:   2026-12-24 (deployability review 2026-12-24)
```

## Objective

Deployability review on 2026-12-24 uncovered four gate coverage holes and an
inaccurate `plugin.json` verification description:

1. `tests/gates/test_shipped_cli_encoding.py` uses non-recursive `PKG.glob`,
   scanning 1 file (`__main__.py`) and missing `commands/*.py` and
   `src/comment-review.py`.
2. `tests/gates/test_shipped_imports.py` omits `src/comment-review.py`.
3. `AGENT_FACING` in `test_skill_commands.py` and `test_vocabulary.py` omits
   `references/compact.md` and `references/freeform.md`.
4. `scripts/check_vocabulary.py` discovers references only via backticked
   filenames in agent files and hardcodes `TASK_AGENT_READS`, skipping
   `references/freeform.md` and masking 5 missing role entries in
   `vocabulary.toml`.
5. `src/plugin/.claude-plugin/plugin.json` uses prose all-caps (`FOR`, `DOES`,
   `WRITE`) and claims byte-identical verification across all files, whereas
   freeform files are `UNCHECKED` by `prove_unchanged`.

## Tasks

- [x] T1 | Recursive PKG sweep plus launcher in CLI encoding gate; verified | 3ac937c311927062b04c1382009279ef6a2cd7dc | Sweep
      shipped Python recursively in test_shipped_cli_encoding.py
        > 2026-12-24 Check: rglob plus src/comment-review.py runs in encoding gate
- [x] T2 | Included src/comment-review.py in shipped imports gate; verified | 3ac937c311927062b04c1382009279ef6a2cd7dc | Add
      src/comment-review.py to test_shipped_imports.py
        > 2026-12-24 Check: third-party import in src/comment-review.py fails gate
- [x] T3 | AGENT_FACING scans all 6 skill and reference files; verified | b7178cb564dc3b8873659496b67347eb9172ee30 | Add
      compact.md, freeform.md to AGENT_FACING gate tuples
        > 2026-12-24 Check: test_skill_commands, test_vocabulary scan all 6 files
- [x] T4 | Derived freeform.md across its 5 roles in check_vocabulary.py | 248cedc4e78bc208d599b64717c1c7f9126057f2 | Add
      references/freeform.md to scripts/check_vocabulary.py
        > 2026-12-24 Check: check_vocabulary checks freeform.md against its 5 roles
- [x] T5 | Assigned 5 missing freeform terms in vocabulary.toml; 0 drift | 248cedc4e78bc208d599b64717c1c7f9126057f2 | Assign
      the five missing freeform terms in vocabulary.toml
        > 2026-12-24 Check: check_vocabulary exits 0 with freeform.md enabled
- [x] T6 | Removed prose all-caps and stated reader-backed vs freeform proof in plugin.json | 5c245ee87c0db1bad3fa7516085f72b13b84f6ea | State
      reader-backed vs freeform proof scope in plugin.json
        > 2026-12-24 Check: plugin.json has no prose all-caps; validate exits 0
