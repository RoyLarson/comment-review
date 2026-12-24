# the sheet-rename gate reads four .md files and none of the source it was landed for

```
Status:   closed
Progress: 2 of 2 tasks closed
Owner:    systems
Requires-Roy: false
Raised:   2026-08-29 (the final review of feat/the-mark-and-the-collator, 2026-08-29
          (F4), filed by backend: tests/gates/test_vocabulary.py's
          test_no_agent_facing_file_calls_the_per_role_container_a_sheet scans four .md
          files, and the review ran its own regex over src/comment_review/ and the built
          copy and got 10 lines -- 5 in src/, the same 5 in plugins/. The gate was
          scoped after measuring zero offenders inside it, so it landed having never had
          one; the five in src/ were fixed by the same review's F4 and the gate still
          cannot see the next one)
```

## Objective

the sheet-rename gate reads four .md files and none of the source it was landed
for.

## Tasks

- [x] T1 | Stated src/plugin and src/comment_review roots and plugins/ exclusion | 3ac937c311927062b04c1382009279ef6a2cd7dc | State
      the roots the gate reads. Verify: the statement names each root and says
      why the shipped Python is in or out, given plugins/ is BUILT from src/ and
      would report every offender twice
- [x] T2 | Widened sheet-rename gate across src/ with RED/GREEN verification | 3ac937c311927062b04c1382009279ef6a2cd7dc | Widen
      the gate to the roots decided. Verify: it goes RED on a file re-
      introducing the retired sense under a newly covered root, and green once
      that file is corrected
