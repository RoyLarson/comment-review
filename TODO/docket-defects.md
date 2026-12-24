# Six defects in docket.py, and one discards an approved page at exit 0

```
Status:   open
Progress: 15 of 16 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-08-30 (2026-08-30, a code review of `docket/docket.py` run end to end
          through a temp repo -- eight tasks, and no TODO on the board is a home for
          that module)
Pending:  2026-08-30 — the `Schedule.role` delete (task 7) is SUPERSEDED IN PART if
          `docket-role-is-per-page-not-per-alteration.md` task 2 lands first: that task
          gives the field a reader. Reword task 7 to track the remainder rather than
          ticking it.
```

## Objective

Eight tasks over six defects in `docket/docket.py`, found on 2026-08-30 by
running the write chain end to end through a temp repo -- `page_of`,
`docket.read` and `proof_setter.run`.

!! **ONE OF THEM REACHES A USER'S FILE.** A docket carrying schedules for
`pkg/a.py` and `./pkg/a.py` produces ZERO refusals: `read` answers `''` for
both, `flows/proof_setter.py:361` resolves both to one draft file, one page's
approved text is discarded, `commands/proof.py:143` prints `2 page(s) drafted
for review` and the process returns 0. `pkg\a.py`, `PKG/A.py` and
`pkg/../pkg/a.py` are accepted too. That is verbatim the failure the guard's own
comment at `docket.py:134-145` claims to prevent, and the same outcome
`proof_setter.py:354-360` records as MEASURED and FIXED on 2026-08-25 for
basename flattening. `revise.pull`'s address-set assertion cannot see it -- a
lost alteration moves no addresses.

!! **THESE LAND TOGETHER, WHICH IS WHAT EARNS THE FILE.** The normalisation
cannot close that finding alone: the test guarding it today,
`tests/test_docket.py:130` (`test_TWO_SCHEDULES_FOR_ONE_PAGE_are_refused`),
feeds two BYTE-IDENTICAL paths -- the one case the guard already handles -- so
it CANNOT FAIL on the shape the guard is written against, and a normalisation
landed without the test rewrite is a fix nothing can hold. `docs/gates.md`
states the rule: the question is not whether the check passes but whether it
could fail. The sort-order defect is reachable through `read` only until the
normalisation lands, so the two are ordered by the same mechanism, and the
`Schedule.role` delete is the field the null-role defect poisons.

## The rest of what was measured

- `desk.collator.docket_from` writes `"sha": ""` for a flattened path that resolves
  against nothing (`collator.py:993-995` documents doing so), and ONE such page makes
  the WHOLE docket unreadable at `docket.py:146-147`, discarding every other page's
  approved alterations and naming the sha when the cause is the path. Latent today
  because nothing in `src/` calls `docket_from`; it goes live when
  [containers-and-verification](containers-and-verification-are-unwired.md) lands, and
  the fix may belong in `desk/collator.py`
- a hand-built docket whose two schedules share `path` and `sha` raises a bare
  `TypeError: '<' not supported between instances of 'dict' and 'dict'` from
  `NamedTuple` default ordering reaching the `alterations` field -- where every other
  bad input in that flow produces a `Refusal`
- `grep -rn "schedule\.role\|s\.role" src/comment_review/ tests/` is empty: no
  `Schedule` reader exists in `proof_setter.py`, `commands/proof.py`,
  `tests/test_docket.py` or `tests/test_proof_setter.py`
- `pull._set_by` does not exist -- `module _set_by: True`, `pull._set_by: False` --
  and the dotted form is in the two docstrings a reader of the write boundary reads
  first
- `read` accepts `/etc/passwd`, `../outside.py` and `C:/Windows/x.py` on purpose,
  while `Schedule.path`'s docstring calls itself the one field a containment guard has
  to rule on; the single guard is `machine.repo.can_escape` at
  `flows/proof_setter.py:184`

! **TWO OBSERVATIONS WERE CHECKED AND CARRY NO TASK.** Unknown keys are ignored at
both levels -- `{"extra": 1}` and a page-level `"junk"` both read without complaint --
which is not a defect while `role` is the only optional field. And the empty-docket
refusal at `docket.py:111-114` holds by CALLER DISCIPLINE: `read` returns `({}, why)`
and `schedules_of({})` returns `[]` without complaint, so the property depends on
every caller checking `why`. `commands/proof.py:104-107` does, and it is the only
caller.

## Tasks

- [-] T1 | SUPERSEDED by T13: docket.read became Docket.deserialize; the seen set is at docket.py:421-430 | 22c3a0abcbc86509c74296319ce5b719a43338ca | Implement
      path normalisation before the `seen` membership test at
      `docket.py:134-145`, or refuse outright any path not already in normal
      form. Verify: a docket carrying schedules for `pkg/a.py` and `./pkg/a.py`
      is refused by name; today `read` answers `''` for both,
      `flows/proof_setter.py:361` resolves both to one draft file, and one
      page's approved text is discarded at exit 0 while `commands/proof.py:143`
      prints `2 page(s) drafted for review` and returns 0. `pkg\a.py`,
      `PKG/A.py` and `pkg/../pkg/a.py` are accepted too.
- [x] T2 | Refused already-drafted target in proof_setter._one and discarded run drafts | 6fb1879238bac6ae495670ed12e4fc6db881509d | Implement
      a "this target was already drafted this run" refusal in
      `flows/proof_setter._one`. Verify: two schedules resolving to one `target`
      refuse by name rather than the second draft -- built from the ORIGINAL
      file, not from the first draft -- overwriting the first's approved text;
      the test goes red today.
- [-] T3 | SUPERSEDED by T14: the case moved to :263; the guard is now Docket.deserialize | 22c3a0abcbc86509c74296319ce5b719a43338ca | Update
      `tests/test_docket.py:130` (`test_TWO_SCHEDULES_FOR_ONE_PAGE_are_refused`)
      so it exercises the shape the guard is written against. Verify: the case
      feeds two DIFFERENT spellings of one path and fails against
      `docket.py:134-145` as it reads today; the byte-identical pair it feeds
      now is the one case the guard already handles.
- [-] T4 | SUPERSEDED -- desk.collator.docket_from left desk/ at P55 and collator.py:1019 with it. flows.transcribe.docket_of resolves no flattened path, reading sheet.path and sheet.sha off the copy, and Schedule.deserialize reports every bad alteration rather than the first | 7ae43d4 | Implement
      a refusal in `desk.collator.docket_from` at the point a flattened path
      fails to resolve, naming the address it could not place. Verify: no docket
      is written carrying `"sha": ""` from `collator.py:1019`; today one
      unresolvable page makes the WHOLE docket unreadable at `docket.py:146-147`
      -- `({}, 'pkg/a.py: every page needs the sha it was read at')` --
      discarding every other page's approved alterations, and naming the sha
      when the cause is a path that resolved against nothing.
- [x] T5 | grep pull._set_by in src is empty; docket.py names flows.revise._set_by | 6a9c6176 | Update
      the two citations of `flows.revise.pull._set_by` at `docket.py:64-65` and
      `:92-93`. Verify: `grep -rn "pull\._set_by" src/comment_review/` is empty
      and the sentences name `flows.revise._set_by` (`revise.py:242`), the way
      `flows/revise.py:55-58` already spells the relationship.
- [x] T6 | proof_setter.py and commands/proof.py sort schedules by key=lambda s: s.path | 3fa2207d | Update
      both `Schedule` sort sites to `sorted(schedules, key=lambda s: s.path)`.
      Verify: `flows/proof_setter.py:211` and `commands/proof.py:140` sort by
      path, and a hand-built docket whose two schedules share `path` and `sha`
      no longer raises `TypeError: '<' not supported between instances of 'dict'
      and 'dict'` from the `alterations` field.
- [-] T7 | SUPERSEDED -- Process 81 makes Schedule.role correct and load-bearing. Its verify grep returns empty because the reader is page.role, where page iterates docket.schedules -- flows/revise.py:262 | 8ed4688 | Delete
      `Schedule.role` at `docket.py:100` and its justification at `:91-94`.
      Verify: `grep -rn "schedule\.role\\|s\.role" src/comment_review/ tests/`
      was already empty before the delete -- no `Schedule` reader exists in
      `proof_setter.py`, `commands/proof.py`, `tests/test_docket.py` or
      `tests/test_proof_setter.py` -- the suite is green after, and
      `schedules_of` no longer runs `str(page.get("role", ""))` at
      `docket.py:203` on every unwind.
- [-] T8 | SUPERSEDED by T15: the docstring moved to docket.py:203-205; the guard is proof_setter.py:195 | 22c3a0abcbc86509c74296319ce5b719a43338ca | Update
      `Schedule.path`'s docstring at `docket.py:84-86`, which calls it "the one
      field a containment guard has to rule on" while no guard in this file
      rules on it. Verify: the sentence points at `machine.repo.can_escape` as
      the single guard site (`flows/proof_setter.py:184`), and states that
      `docket.read` accepts `/etc/passwd`, `../outside.py` and `C:/Windows/x.py`
      on purpose.
- [x] T9 | a move settled at turn 0 reaches the docket once each end; c7ca8be5 fixed _chief_copy, this test pins it at the docket | 61b9ab6a | Update
      flows/transcribe.docket_of so a settled move yields its two alterations
      once, not twice
        > 2026-09-11 smoke run: b1 null and b0 text each appear twice in the docket
- [x] T10 | FINISHED -- docket_of skips a mark whose row owes no change; two tests | 87746e4b | Update
      docket_of so a clean or query mark writes no alteration; proof --copy of
      an all-clean copy then drafts every page unchanged
        > 2026-09-14 self-run: compositor.py drafted 439 -> 219 lines at exit 0
        > 2026-09-14 no test puts a clean or query mark through docket_of
        > 2026-09-14 evidence: OneDrive/comment-review-feedback/2026-09-14-self-run
- [x] T11 | FINISHED -- the write end refuses two alterations at one place, naming both | 4a3ccf8b | Refuse
      two alterations at one cue in one schedule, naming both, rather than
      drafting one and losing the other
        > 2026-09-14 self-run: a move into compositor a5, clean there too; text gone
        > 2026-09-14 evidence: OneDrive/comment-review-feedback/2026-09-14-self-run
- [x] T12 | Allowed transcribe.docket_of to set proof --copy drafts with open human queries | 6fb1879238bac6ae495670ed12e4fc6db881509d | Let
      `proof --copy` set a draft while the copy holds an open human question
- [x] T13 | Canonicalized schedule paths before Docket.deserialize and proof_setter duplicate checks | 6fb1879238bac6ae495670ed12e4fc6db881509d | Normalise
      each schedule path before Docket.deserialize's duplicate-path guard
        > 2026-11-22 Check: pkg/a.py with ./pkg/a.py in one docket is refused
- [x] T14 | Updated TWO_SCHEDULES_FOR_ONE_PAGE test to feed variant path spellings | 6fb1879238bac6ae495670ed12e4fc6db881509d | Make
      TWO_SCHEDULES_FOR_ONE_PAGE feed two spellings of one path
        > 2026-11-22 Check: it fails against today's Docket.deserialize
- [ ] T15 | Point Schedule.path's docstring at docket.py:203-205 to can_escape
      at proof_setter.py:195
        > 2026-11-22 Check: the sentence names the one guard site
- [x] T16 | Refused lone UTF-16 surrogates across docket, mark, answer, source, disposition, report | 6fb1879238bac6ae495670ed12e4fc6db881509d | Refuse
      alteration text holding a lone surrogate at docket/docket.py:177
        > 2026-11-22 Check (M21): '# caf\ud83d' is refused at disposition, no traceback
