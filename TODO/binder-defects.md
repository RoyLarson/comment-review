# Eighteen defects in binder.py, and `read` admits four shapes it exists to refuse

```
Status:   open
Progress: 31 of 53 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-08-30 (2026-08-30, a code review of `binder/binder.py` run against its
          own docstrings -- eighteen tasks, and no TODO on the board is a home for that
          module)
```

## Objective

Eighteen defects in `binder/binder.py`, found on 2026-08-30 by running `read`
against the shapes its own docstrings say it refuses.

!! **THESE LAND TOGETHER, AND THAT IS WHAT EARNS THE FILE.** The module makes
ONE claim about itself -- `binder.py:239-242`, *"WHAT IS CHECKED IS WHAT IS
CONSUMED and no more"* -- and every admission below it is licensed by that
sentence. M1 measures that the sentence is written against a STALE inventory of
consumers, so closing the duplicate cue, the missing `path`, the missing `rows`,
the boolean `revise`, the empty `root` or the duplicate page one at a time
leaves the rule that admitted the next one standing. Landing any one without the
others leaves the objective -- *`read` refuses what its docstring says it
refuses* -- unmet, which is the dependency test `docs/conventions.md` sets.

## What was measured, by running it

- two rows carrying one `cue` on one page: `read` answers `''`,
  `desk/collator.py:119-123` keeps only the last row as `base_texts`,
  `flows/distribute.py:99-106` seeds both as marks at one address, and `drift_in`
  reports a role as drifted for returning the `raw_text` it was handed -- on which
  `commands/collate.py` exits DRIFT (5)
- a page with no `path`: `read` answers `''`, `rows_of` composes `""` for every
  address, `known_addresses` is empty, `drift_in` is a no-op, and a substantive mark
  refuses with a message blaming the ROLE for an address `seed` never gave it
- a page with no `rows`: `read` returns `(binder, '')` and a page whose rows array was
  lost reviews as a page with no prose, at exit 0
- `"revise": true` passes the guard, and a master_proof stamped `revise: true`
  compares equal in Python to a first edit_copy stamped `revise: 1`
- `{"root": "", "revise": 0}` passes, past a check whose own message asks which tree
  was censused, against `bind`'s argument that there is no default that would not be a
  fabrication
- two pages naming one `path` read with no refusal; `seed` produces `[('m.py', 'a'),
  ('m.py', 'b')]` while `flows/carry.py:124-128` breaks on the FIRST match and
  silently picks one

!! **AND `unaddressed` IS WHAT MAKES THE MISSING `path` SILENT RATHER THAN LOUD.**
`binder/addresses.py:177-187` names *"the collator before it certifies"* as a caller
and says *"IT IS ASKED AT BOTH ENDS ON PURPOSE"*; `grep -rn unaddressed
src/comment_review/` returns only `commands/census.py:334` and
`commands/addresser.py:131,257`. The collate path never asks.

! **THE PROSE TASKS ARE THE SAME MODULE'S SENTENCES ABOUT THOSE SAME GUARDS**, and
they go stale again the moment the guards move -- the SIX-fields header (`git log -S`
gives `7b26835`, where the row carried six), the `VERSION` comment true for exactly
one commit (`30b25c3`, corrected by `2226315`), the `CANNOT READ THE BINDER` citation
whose only hit today is `commands/carry.py:61`, and `rows_of` saying it puts a row's
`path` back when the dict union OVERRIDES it.

! **`_read_from_problem` IS SHARED ACROSS AREAS AND ITS MESSAGE IS NOT.** Three of its
five call sites are not binders, and `desk/collator.py:63` and `desk/containers.py:48`
each import the underscored name. That seam is also
[`containers-and-verification-are-unwired`](containers-and-verification-are-unwired.md)
task 5's, but the fix for these two lands in `binder/binder.py`.

## Tasks

- [-] T1 | SUPERSEDED by T41: binder.read, drift_in, DRIFT are gone; rows are read in binder/page.py | 22c3a0abcbc86509c74296319ce5b719a43338ca | Implement
      a refusal in `binder.read` for two rows carrying one `cue` on one page.
      Verify: a page with rows `[{"cue":"b1","raw_text":"# FIRST"},
      {"cue":"b1","raw_text":"# SECOND"}]` returns a named `why`; today `read`
      answers `''`, `desk/collator.py:119-123` keeps only the last row as
      `base_texts`, `flows/distribute.py:99-106` seeds both as marks at one
      address, and `drift_in` reports a role as drifted for returning the
      `raw_text` it was handed, on which `commands/collate.py` exits DRIFT (5).
      The test goes red today.
- [x] T2 | binder/page.py:320-322 refuses a page with no non-empty path; verified at HEAD | 67184ac1 | Implement
      the `path` check in `binder.read`, requiring a non-empty string on every
      page, on the terms `pages` already has at `binder.py:253`. Verify: a page
      carrying `{"sha": "abc", "rows": [...]}` and no `path` is refused by name;
      today `read` answers `''`, `rows_of` composes `""` for every address via
      `address_for("", cue)`, `known_addresses` is empty, `drift_in` is a no-
      op, and a substantive mark refuses with `mark 1: correct needs the
      address, copied from the row` -- which blames the ROLE for an address
      `seed` never gave it.
- [-] T3 | SUPERSEDED by T42: binder.read became Binder.deserialize; the rows default is at page.py:323 | 22c3a0abcbc86509c74296319ce5b719a43338ca | Implement
      the `rows` presence check in `binder.read` at `binder.py:261`, so a page
      whose `rows` key is absent is refused rather than defaulting to `[]`.
      Verify: `read('{"read_from": {"root": ".", "revise": 0}, "pages":
      [{"path": "m.py"}]}')` is refused by name; today it returns `(binder, '')`
      and a page whose rows array was lost reviews as a page with no prose, at
      exit 0.
- [-] T4 | The WHAT IS CHECKED paragraph was removed in 1d9314d8; binder.py:169-172 rules on every field | 1d9314d8 | Update
      the "WHAT IS CHECKED IS WHAT IS CONSUMED" paragraph at
      `binder.py:239-242`, which names `proof_setter.run` as a binder consumer.
      Verify: every consumer the paragraph names resolves --
      `flows/proof_setter.py:116` is `def run(docket: dict, repo: Path, into:
      Path)` and takes no binder -- and the live readers of a page's
      `path`/`sha` are named instead: `flows/distribute.py:88,98`,
      `flows/carry.py:125,137` and `flows/fan_out.py:99,120`.
- [-] T5 | The paragraph and its citation were removed in 1d9314d8 | 1d9314d8 | Update
      the citation in the same paragraph to `commands/proof.py`'s promise to
      print `CANNOT READ THE BINDER: {why}`. Verify: `grep -rn "CANNOT READ THE
      BINDER" src/` returns the file the sentence names -- today the only hit is
      `commands/carry.py:61`.
- [x] T6 | VERSION is read_from.BINDER_VERSION; its comment (read_from.py:3-8) matches binder.py:216-221; verified at HEAD | 67184ac1 | Update
      the `VERSION` comment at `binder.py:55-58`, which says `read` consumes no
      field and that `seed` is what raises on a missing `read_from`. Verify: it
      agrees with `binder.py:272`, where `read` calls
      `_read_from_problem(loaded)` and returns a named refusal, and with that
      function's own docstring at `binder.py:188-190`; no two comments in the
      file state opposite rules for one code path.
- [-] T7 | SUPERSEDED by T43: ef172e66 made read_from_problem public; problems_in, census --json are gone | 22c3a0abcbc86509c74296319ce5b719a43338ca | Update
      `_read_from_problem` so its refusals name the artifact its caller handed
      it and its name matches the reuse across areas. Verify:
      `collator.problems_in({"role": "block-context", "sheets": []})` no longer
      reports `the report's carries no read_from -- a binder written before
      2026-08-28`; the message is a sentence and does not tell an operator to
      re- run `census --json` over a role's edit_copy; and no module under
      `desk/` imports an underscored name from `comment_review.binder.binder` --
      today `desk/collator.py:63` and `desk/containers.py:48` both do.
- [-] T8 | SUPERSEDED by T44: the revise check moved from binder.py:220 to read_from.py:41 | 22c3a0abcbc86509c74296319ce5b719a43338ca | Update
      the `revise` check at `binder.py:220` to `type(x) is int`, so a JSON
      boolean is refused. Verify: `_read_from_problem({"read_from": {"root":
      ".", "revise": True}})` returns a named refusal -- today `''` -- and
      `desk/containers.py:228` no longer passes a master_proof stamped `revise:
      true` against a first edit_copy stamped `revise: 1`, which compare equal
      in Python.
- [-] T9 | Collate path gone (#183); a row without a non-empty cue is refused (page.py:365-367); verified at HEAD | 67184ac1 | Implement
      the read-side `unaddressed` call the collate path is missing, at
      `binder.read` or at `commands/collate.py`'s binder load. Verify: `grep -rn
      unaddressed src/comment_review/` returns a caller on the collate path --
      today only `commands/census.py:334` and `commands/addresser.py:131,257` --
      and a binder row whose address composes to `""` is reported rather than
      dropped by `desk/collator.py:99,122`.
- [-] T10 | The SIX fields header is gone; WIRE_FIELDS names five; verified at HEAD | 67184ac1 | Update
      the module header at `binder.py:33`, which says an agent gets SIX fields.
      Verify: it agrees with `page_row`'s "FIVE FIELDS, RULED ONE BY ONE" at
      `binder.py:65` and the five keys at `:75-103`, and states what a role is
      actually handed -- the four keys `{address, anchor, raw_text,
      instruction}` that `desk/mark.py:326-356` builds.
- [-] T11 | SUPERSEDED by T45: _read_from_problem moved to read_from.read_from_problem | 22c3a0abcbc86509c74296319ce5b719a43338ca | Update
      `_read_from_problem` to refuse an empty `root`. Verify:
      `_read_from_problem({"read_from": {"root": "", "revise": 0}})` is refused
      -- today `''` -- and `bind([], {"root": "", "revise": 0})` no longer emits
      `"read_from": {"root": "", ...}`.
- [-] T12 | SUPERSEDED by T46: binder.py:210-213 moved; read_from runs at :213 before the version check at :216 | 22c3a0abcbc86509c74296319ce5b719a43338ca | Update
      the missing-`read_from` refusal at `binder.py:210-213` to read
      `loaded["version"]` instead of asserting the artifact is version "1".
      Verify: `read('{"version": "9", "pages": []}')` does not state a version
      it declined to check.
- [-] T13 | SUPERSEDED by T47: the type(x).__name__ refusals moved: binder.py:110, page.py:318-363, read_from.py | 22c3a0abcbc86509c74296319ce5b719a43338ca | Update
      every refusal that renders `type(x).__name__` to name the JSON type.
      Verify: `binder.py:216-217,257,260,263,266-267` and
      `machine/json_object.py:47` emit `null`, `string`, `boolean`, `number`,
      `array` or `object`, and `grep -rn "NoneType" src/comment_review/` returns
      no refusal text.
- [ ] T14 | Implement a refusal for two pages naming one `path`. Verify: a
      binder with two pages both `"path": "m.py"`, one `"sha": "a"` and one
      `"sha": "b"`, is refused by name; today it reads with no refusal and
      `seed` produces `[('m.py', 'a'), ('m.py', 'b')]`, while
      `flows/carry.py:124-128` breaks on the FIRST match and silently picks one.
- [-] T15 | rows_of deleted in 1d9314d8; _paragraph builds the address from the page path | 1d9314d8 | Update
      `rows_of`'s docstring at `binder.py:294-297` to say it OVERRIDES a row's
      `path` and `address` rather than putting them back. Verify: the sentence
      matches `row \| {"path": path, "address": ...}`, whose dict-union order
      turns a row carrying `{"path": "other.py", "address": "other.py@b9"}` into
      `{'path': 'm.py', 'address': 'm.py@b1'}`.
- [-] T16 | RULED Process 96: the lookup reads the page, so the binder's filter never governs an address | 473afdba | Decide
      whether `--include-absent` describes the binder ARTIFACT, or only the
      invocation that produced it? Verify: the answer is recorded in
      `docs/decision- log.md`; if it describes the artifact, `read_from` carries
      `absent` and a copy seeded from an include-absent binder then collated
      against a default one is refused rather than reporting every `interval`
      and `margin` mark as naming a place the binder does not carry.
- [-] T17 | SUPERSEDED by T48: commands/census.py is gone; bind's callers are taken_in, gather, revise | 22c3a0abcbc86509c74296319ce5b719a43338ca | Update
      `bind`'s `ValueError` docstring at `binder.py:152-156` to state that no
      shipped caller can reach the guard. Verify: it names the four internal
      callers -- `commands/census.py:331`, `flows/revise.py:239`,
      `commands/taken_in.py:94,97` -- and says the guard is depth for an
      importable boundary function, the way `flows/carry.py:97-99` states
      "UNREACHABLE BY CONSTRUCTION ... It is here so a future lookup added
      without its own branch fails loudly".
- [x] T18 | commands/collate.py loads through flows.proof_io; no _load preamble; verified at HEAD | 67184ac1 | Update
      `commands/collate.py:69-81` (`_load`) to call
      `machine.json_object.object_of` instead of restating the
      parse-plus-object- guard preamble. Verify: `grep -rn "not an object"
      src/comment_review/` shows the refusal sentence stated once, and
      `binder.py:22-26`'s claim -- "THE FORMAT IS A CONTRACT AND BELONGS TO
      NEITHER END ... one module both sides import is the fix" -- holds across
      the repo rather than in two of three places.
- [-] T19 | SUPERSEDED by Process 96: the addresser answers from the page, so the refusal goes | 473afdba | Update
      the addresser's no-place refusal to say the binder holds no absent place
      when that is why. Verify: the message names --include-absent
- [-] T20 | duplicate of T19, filed twice in one batch | dfe7ca56 | Update the
      addresser's no-place refusal to name --include-absent when the binder
      holds no absent place. Verify: the message names the flag
- [-] T21 | Process #158 (fd846264): a row carries five fields and no kind | fd846264 | Implement
      kind on every binder JSON row. Verify: gather --json rows carry kind and
      stage 6 reads it there
        > 2026-09-05 compact.md routes on kind; a live run read it off the listing
- [x] T22 | FINISHED -- --file --line --series answer from the page at the binder root; for_anchor deleted | 5bead16e | Update
      commands/addresser so --anchor resolves from the page, not from binder
      rows. Verify: an absent b answers on a default binder
        > 2026-09-05 Process 96; a live run lost four adds to a default binder
        > 2026-09-05 takes a line of the original file and a series; returns the address
        > 2026-09-05 ruled: the argument is the line NUMBER and a series, not the text
- [-] T23 | SUPERSEDED by Process: #107 and #110 -- one representation, so the contradiction cannot be built | cfe76f33 | Update
      addresser --resolve so an ABSENT place the anchor lookup names resolves
      too, instead of naming no entry
        > 2026-09-07 claude-settings: b7 ABSENT by anchor, no entry by resolve
        > 2026-09-07 evidence: OneDrive comment-review-feedback/claude-settings
- [-] T24 | SUPERSEDED -- Addressing 26: f places are still excluded by default | 824044df | Update
      binder.addresses.handed so a role is handed the f places too, per
      Addressing 24
        > 2026-09-11 seeded at distribute.py:106, counted at collate.py:710
        > 2026-09-11 page.py:234 in Page.prose leaves the f series out as well
        > 2026-09-11 reopened: its supersede read Addressing 25 past what was ruled
- [-] T25 | superseded by Process 164: the root stays relative to the cwd, as ruled 2026-08-28 | cacae438 | Update
      gather so read_from.root does not depend on the directory gather ran in
        > 2026-09-11 smoke review: addresser fails from any other directory
- [ ] T26 | Remove `WIRE_FIELDS`, which no code reads
        > 2026-10-17 Reason: `_place` spells the five wire keys again as a literal
        > 2026-10-17 Check: grep -rn WIRE_FIELDS src tests finds nothing
- [ ] T27 | Remove `Page.prose`, which has no caller outside tests
        > 2026-10-17 Reason: each consumer it names filters by series itself
        > 2026-10-17 Check: no `.prose` read of a Page remains in src or tests
- [ ] T28 | Remove the unreachable `Kind.MATTER` branch of `attach`
        > 2026-10-17 Reason: `page_for` places matter before it calls `attach`
        > 2026-10-17 Check: page, binder and compositor suites pass without it
- [x] T29 | page_for no longer takes a Language | 064bd62d | Remove the `lang`
      parameter `page_for` overwrites unread
        > 2026-10-17 Reason: `language_for(path)` replaces it before anything reads it
        > 2026-10-17 Check: page_for takes no lang; its callers and tests pass
- [-] T30 | SUPERSEDED by T49: the cues store is read; only the edges store at page.py:756 is dead | 22c3a0abcbc86509c74296319ce5b719a43338ca | Remove
      the dead `cues` and `edges` stores in `page_for`
        > 2026-10-17 Reason: both are reassigned before any read
        > 2026-10-17 Check: ruff and the page suites pass with them gone
- [ ] T31 | Move the binder wire format out of `binder/page.py`
        > 2026-10-17 Reason: _place.._checked_place serve binder.py, not page building
        > 2026-10-17 Check: test_areas passes; page.py holds no RedactedPage code
- [ ] T32 | Read every address in `binder/page.py` through `cue_of`
        > 2026-10-17 Reason: two `split("@")` sites break the one-reader rule
        > 2026-10-17 Check: grep finds no split("@") in binder/page.py
- [x] T33 | Page.read replaces python_read; each reader supplies its proof | 6c745cd0f0eaaff53f2126a775a81b33ffe592b6 | Replace
      `Page.python_read` with a read any reader produces
        > 2026-10-17 Reason: a Python-only field on the general Page; added in fcd2f0f8
        > 2026-10-17 Reason: both proof flows branch on Python to compare it
        > 2026-10-17 Check: Page has no python_read; proof flows test no language name
- [ ] T34 | Remove bind's absent parameter, per Process #107. Verify:
      binder/binder.py bind takes no absent
- [ ] T35 | Add a named classmethod that emits the redacted binder, per Process
      #107
- [ ] T36 | Change Shard's pages to list[Page], per Process #107. Verify:
      flows/fan_out.py names no RedactedPage
- [ ] T37 | Add a pulled section to the binder for code pages a mark needs
      mid-run, per Vocabulary #16
- [-] T38 | Replaced: page_for refuses an unplaced comment; the gate is deleted | 707ec407 | Fix
      gather's unaddressed gate, which reads `Binder.paragraphs` and so never
      finds a row
        > 2026-11-23 comment-review 2026-11-23: unaddressed guard still cannot fire
- [x] T39 | ef172e66 made read_from.py public | ef172e66 | Narrow
      `_read_from_problem`'s use by the desk, which imports it though it is
      private
- [ ] T40 | Correct the loop back-edge comment at binder.py:181-185 to name ty's
      real cause
        > 2026-11-22 Check: a loop-free function shows the same ty diagnostic
- [ ] T41 | Refuse two rows carrying one cue on one page when binder/page.py
      reads a page
        > 2026-11-22 Check: two b1 rows on one page return a named problem
- [ ] T42 | Refuse a binder page whose `rows` key is absent at
      binder/page.py:323
        > 2026-11-22 Check: a page with no rows key is refused by name
- [ ] T43 | Make read_from.read_from_problem's refusals name the artifact its
      caller handed it
        > 2026-11-22 Check: an edit copy's refusal no longer says 'a binder written'
- [ ] T44 | Refuse a JSON boolean `revise` in read_from.read_from_problem
        > 2026-11-22 Check: revise True returns a named refusal
- [ ] T45 | Refuse an empty `root` in read_from.read_from_problem
        > 2026-11-22 Check: root '' returns a named refusal
- [ ] T46 | Stop Binder.deserialize's missing-read_from refusal asserting
      version '1'
        > 2026-11-22 Check: version '9' with no read_from states no version
- [ ] T47 | Name the JSON type, not type(x).__name__, in the binder, read_from,
      json_object refusals
        > 2026-11-22 Check: grep -rn NoneType src/ finds no refusal text
- [ ] T48 | State in bind's Raises at binder/binder.py:81 that no shipped caller
      reaches the guard
        > 2026-11-22 Check: it names taken_in.py:121,124, gather.py:283, revise.py:279
- [ ] T49 | Remove page_for's dead `edges` store at binder/page.py:756
        > 2026-11-22 Check: page_for assigns edges once
- [ ] T50 | De-duplicate walked paths by resolved path, not spelling, in
      flows/gather.py:122
        > 2026-11-22 Check (M27): gather m.py sub/../m.py yields one page
- [ ] T51 | Move BINDER_VERSION from read_from.py to the binder
        > 2026-11-23 Only binder/binder.py reads it
- [x] T52 | unaddressed() and unaddressed_report() deleted with their callers | d74e4c17 | Delete
      unaddressed() and unaddressed_report(), which nothing can reach
- [x] T53 | FINISHED: check --answers passes --repo <stage-root> in SKILL.md and the brief | ff93b57e | Make
      a binder's read_from.root resolve from any cwd, not only the one gather
      ran in
        > 2026-11-25 gather.py:272 writes it cwd-relative; check --answers fails off it
        > 2026-11-25 Roy chose --repo over an absolute or run-dir-relative root
