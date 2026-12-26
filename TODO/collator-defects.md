# Four defects in collator.py, found by reading only the code

```
Status:   open
Progress: 47 of 59 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-08-30 (2026-08-30, from the blind rewrite of collator.py -- the prose was
          deleted whole and written back by an agent with no access to the vocabulary,
          the docs, the prototype, git history or the built copy under plugins)
Pending:  2026-08-30 — the four single-defect files -- move-onto-itself-deletes, crlf-
          verbatim-never-matches, cache-keyed-without-root, cite-at-raises-on-a-nondigit
          -- STAND until the board migration lands, and are superseded into this file in
          one pass then. Roy, 2026-08-30. Do not close them by hand
```

## Objective

Four defects in collator.py, found by reading only the code.

## Tasks

- [x] T1 | Refuse a `move` whose `claim.to` equals its own `address`, by name.
      Verify: `desk.mark.parse` returns a named problem -- today it returns (mark,
      []), measured 2026-08-30.
- [x] T2 | Prove the docket cannot carry that shape. Verify: a test asserts no
      alteration is a delete with no matching write, and it FAILS against today's
      code, which produces a docket entry of path m.py, cue b1, text None.
- [x] T3 | cross-file move transcribes both ends (test_revise); a claim.to no page carries is refused by name in verify._resolution_problems | 9e7532b5 | Check
      the neighbouring shapes. Verify: a `move` across files, and one whose `to`
      names a place the binder does not carry, each reach a named outcome rather
      than a silent delete.
- [-] T4 | SUPERSEDED by T50: the exact-line rewrite carries the CRLF case; Process #369 | 718944e14524f963b93cc5c8fcca2e7948fb0a67 | Reproduce
      the CRLF mismatch as a failing test over a real CRLF file. Verify: a
      two-line `verbatim` taken verbatim from that file is reported as not
      found. MEASURED: the window is rejoined with a newline while `_lines`
      preserved the carriage returns.
        > 2026-09-13 since then _lines drops the endings; only the quote keeps them
- [x] T5 | settled by Addressing #12: lines drop endings, so the quote does too | b3d79d2d | Decide
      which side normalises -- the window, the `verbatim`, or both at the
      boundary. Verify: a single-line `verbatim` still matches, and the choice
      is stated where `_lines` says it preserves the endings.
- [-] T6 | SUPERSEDED by T50: the exact-line rewrite carries the CRLF case; Process #369 | 718944e14524f963b93cc5c8fcca2e7948fb0a67 | Check
      the same rejoin elsewhere. Verify: no other comparison in `src/` splits on
      real line endings and rejoins with one spelling.
- [-] T7 | No run hands a cache a second root; Process #369 | 718944e14524f963b93cc5c8fcca2e7948fb0a67 | Reproduce
      the cache collision: one cache, two roots holding the same path with
      different text. Verify: the second read returns the first root's lines,
      and the test fails today.
- [-] T8 | No run hands a cache a second root; Process #369 | 718944e14524f963b93cc5c8fcca2e7948fb0a67 | Key
      the cache on the root as well, or refuse a cache handed a second root.
      Verify: the staged design cannot answer from the wrong tree -- a run reads
      an original at one stage and a revise at the next.
- [-] T9 | SUPERSEDED by T44: _cite_at is now the public desk/collator.cite_at | 22c3a0abcbc86509c74296319ce5b719a43338ca | Reproduce
      the cite guard. Verify: `_cite_at` raises `ValueError` on a superscript
      line number today, and a test asserts a named problem instead.
- [ ] T10 | Return a problem rather than raising. Verify: `verify_report` over an
      edit_copy holding one malformed cite reports it and still checks every other
      mark -- today one bad cite aborts the whole report.
- [ ] T11 | Audit the other guards for the same shape. Verify: no `isdigit()` in
      `src/` is followed by an `int()` that can still fail.
- [x] T12 | Implement the topological order over the resolved moves, where an edge
      B to A means B's origin is A's destination, so B vacates the address before
      A fills it. Verify: two independent moves emit in an order that does not
      depend on which role's copy was read first, and a move whose origin another
      move fills is emitted first -- measured 2026-08-30, four alterations reach
      the docket in walk order with deletes and writes interleaved.
- [x] T13 | Implement the cycle refusal. Verify: a set of moves forming a cycle is
      carried forward as a re-read naming the cycle, driven with a Reconciled
      built directly, since no cycle reaches the resolution step through reconcile
      today.
- [x] T14 | Implement the test that a chained move does not settle FOR A STATED
      REASON. Verify: giving move a quotes_original key makes the chain settle
      under today's grouping, and the DAG rule refuses it anyway -- so the
      protection does not rest on _sentence_key returning id(mark), which is a
      side effect of a function whose docstring is about two adds.
- [-] T15 | MalformedMark, places and reconcile deleted with the old fold; Sheet.refused holds unparseable entries | 0e2ff82a | Update
      `MalformedMark`'s docstring at `desk/collator.py:621-630`. It reads "a
      mark whose shape is unreadable cannot be grouped by the place it touches,
      and a place grouped wrongly is settled wrongly", implying
      `places`/`reconcile` is where a malformed mark's shape is caught. That
      stopped being true on the only live path when `flows/collate.py` landed:
      `reconcile` has exactly one caller in `src/` (`flows.collate.collate`) and
      `places` only one (inside `reconcile`), and `collate` runs `_reconcilable`
      first, which drops every entry `desk.collator.problems_in` already
      reported before `reconcile` ever sees it -- so the raise this docstring
      describes cannot fire from that path. Per
      `TODO/galley-refusals-cannot-fire.md`'s ruling -- a guard at the boundary
      and a guard at the point of use is defensible depth, and the guard stays,
      but say which one is load-bearing -- state in the docstring that
      `problems_in` (run by every caller of `collate`, before `reconcile`) is
      what enforces this on the live path, and that `places`'/`reconcile`'s own
      raise is depth: reachable only by a caller that reaches `places` without
      going through `collate`'s check first. Verify: the docstring names
      `problems_in` as load-bearing and its own raise as depth, and `places`
      called directly (bypassing `collate`) still raises `MalformedMark` on a
      malformed entry -- so the guard being called depth is itself checkable
      rather than asserted.
- [-] T16 | problems_in deleted; EditCopy.deserialize refuses a non-object sheet and a non-list marks naming the role, verified at HEAD | 0edefdca | Implement
      a `Problem` in `desk.collator.problems_in` for a sheet that is not an
      object and for a `marks` that is not a list, which `collator.py:483-485`
      skips silently. Verify: `problems_in` over a copy whose `sheets` holds two
      strings returns a routable problem naming the role; today it returns `[]`,
      so the module header's claim at lines 27-31 does not hold at the sheet
      level.
- [-] T17 | tally() deleted from desk/collator.py; nothing to guard | 1bd897f0 | Implement
      the `isinstance(sheets, list)` guard in `desk.collator.tally`, the only
      sheet-walker without one, and stop its membership test raising on an
      unhashable `instruction`. Verify: `tally({'sheets': 7})`,
      `tally({'sheets': None})` and `tally` over a mark whose `instruction` is
      `['clean']` each return counts; all three raise `TypeError` today.
- [-] T18 | collate(), _move_order and tests/test_collate.py deleted with the old fold | 0e2ff82a | Implement
      a test that drives `collate()` from `reconcile` through `_move_order` and
      can go red, covering the path the two critical move defects live on.
      Verify: `tests/test_collate.py:349`'s only assertion is no longer wrapped
      in a guard its own docstring records as never firing, and
      `test_a_move_resolves_only_if_BOTH_its_ends_resolve` goes red when
      `_pair_moves` is deleted -- its docstring states today that it would not.
- [x] T19 | Mark.read refuses an address not path@cue, and verify._unresolved names it; a bare cue cannot reach the docket | 42987afd | Implement
      a refusal for an address that is not `path@cue`, so a bare cue cannot
      settle and reach the docket. Verify: two roles returning `b1` and `b5`
      give a named problem instead of one docket page `{'path': '', 'sha': '',
      'alterations': [{'cue': ''}, {'cue': ''}]}`; today `collate` returns
      `problems == []` and `drift == []`, and the chief sheet is `{'path': '',
      'sha': '', 'marks': [...]}`.
- [-] T20 | problems_in and its ruled count deleted | 0edefdca | Update
      `desk.collator.problems_in`'s `Returns:` at lines 447-450, which calls
      `ruled` the number of entries carrying an instruction while lines 491-493
      count every entry that is not `untouched`. Verify: the `Returns:` agrees
      with the `!!` paragraph at 431-435, and a marks list of three entries,
      none carrying an instruction, still reports `ruled = 2`.
- [-] T21 | SUPERSEDED by T45: problems_in, the four-case list are gone; only the address='' sentence remains | 22c3a0abcbc86509c74296319ce5b719a43338ca | Update
      the module docstring's copy-level list at `desk/collator.py:50-54`, which
      says an entry that is not an object produces a `Problem` with nothing
      naming a mark, and omits the `read_from` problem at 477-479. Verify: the
      list holds four cases, and it says the address is `""` because the entry
      has none to read; `problems_in` over `{"marks": ["not an object"]}`
      returns `('', 'mark 1 is not an object')`, which names the mark.
- [-] T22 | SUPERSEDED by T46: _cite_at is now the public desk/collator.cite_at | 22c3a0abcbc86509c74296319ce5b719a43338ca | Update
      `desk.collator._cite_at`'s digit test so it accepts ASCII digits only.
      Verify: a cite whose line number is written in Arabic-Indic digits no
      longer returns `('a.py', 12)` -- a line number no page ever emitted.
- [-] T23 | _touches deleted with the collator's reconciliation half | 0e2ff82a | Update
      `desk.collator._touches`' sentence at lines 605-606, which says a `move`
      whose destination is its own origin gives one address, as though such a
      mark still reaches it. Verify: the sentence names
      `desk.mark._destination_problems` as what refuses that mark now -- T1 of
      this file landed it -- and marks its own branch as depth, which is the
      template T15 applies to `MalformedMark`.
- [-] T24 | SUPERSEDED -- its first branch is already true: desk/collator.py no longer imports _read_from_problem. The one importer left is desk/containers.py:73, which is containers-and-verification-are-unwired T31 | 7ae43d4 | Update
      `desk/collator.py:63` and `flows/collate.py:361-365` so one rule about
      importing a private name across modules is stated once and both files obey
      it. Verify: either `collator.py` stops importing `_read_from_problem` from
      `binder.binder`, or `_chief_copy`'s ~15 duplicated lines cite the import
      as allowed; no sentence in either file contradicts the other.
- [-] T25 | SUPERSEDED by T47: most names it listed are deleted; the roll now omits WITHIN, Cache, cite_at | 22c3a0abcbc86509c74296319ce5b719a43338ca | Update
      the module docstring's member roll at `desk/collator.py:3-25` to account
      for `WITHIN`, `Cache`, `UnnamedRole`, `MalformedMark`, `Placed`,
      `Reconciled` and `OUTCOMES`, and restate lines 45-46 by member rather than
      by file-order range. Verify: every public name the module defines appears
      in the roll or in the four-kind paragraph, and no sentence says `nothing
      above` or `nothing below` a file position.
        > 2026-08-31 P42 deleted UnnamedRole -- places takes a MasterProof, whose
        > 2026-08-31 copies each carry a role. The roll this box asks for should not
        > 2026-08-31 list it; the other six names stand.
- [-] T26 | Conflicts with #255; its target no longer exists | 3a235f4e | Update
      `desk.collator._alteration_text:979` so a whitespace-only `change` on a
      `drop` is a delete rather than three spaces of text. Verify: `parse`
      accepting `change=' '` on a `drop` yields an alteration whose text is
      null, and the docstring at 972-975 covers the whitespace case as well as
      the empty string.
- [x] T27 | drift_in, its calls and DRIFT deleted; exit codes 0-5 closed; remaining 'drift' hits in src are unrelated prose | ae7a45be | Delete
      drift detection from the middle, per `decision-log.md Process: #62` --
      `desk.collator.drift_in`, the `drift` field on `flows.collate.Collated`,
      and the `DRIFT` exit code and its reporting in `commands/collate.py`. The
      middle touches no files, so whether a page moved is a question it has no
      stake in. Verify: `grep -rn "drift" src/comment_review/` returns nothing,
      the exit codes are a closed set with no gap where DRIFT was, and the suite
      stays green.
        > 2026-09-03 Closing the DRIFT gap also settles collate-command-defects T15
        > 2026-09-03 T15 names DRIFT=5 above ESCALATIONS=4 as the ordering inversion
- [x] T28 | Both are deleted; flows.mark_errors answers what they did. The seven test functions that called them are repointed rather than dropped, the ruled count is derived in the tests that assert it, and ten present-tense prose mentions are corrected while eight historical ones stay. | 0edefdc | Delete
      problems_in and unruled, which flows.mark_errors replaced, and the tests
      that assert their shape
        > 2026-09-01 MEASURED 2026-09-01 after P52: neither has a production caller.
        > 2026-09-01 mark_errors answers both -- the unruled half and the refused half
        > 2026-09-01 -- and problems_in's ruled count is read by nothing. 29 test refs.
- [-] T29 | SUPERSEDED by T48: one KNOWN crossing remains, not three: results/compositor.py -> binder.page | 22c3a0abcbc86509c74296319ce5b719a43338ca | Delete
      the three remaining cross-area imports named in tests/test_areas.py KNOWN.
      Verify: that set is empty and the test still bites
        > 2026-09-02 conventions.md called these filed on 2026-08-31; no task did
        > 2026-09-03 confirmed, not superseded, by Process 83 -- correct as written
- [x] T30 | verified at HEAD: rebuilt fold settles all-clean places as stet; smoke stage 2 prints stet for all 14 places | 393e3585 | Implement
      a stet Determined for a place every role marked clean, in
      flows/collate._resolve. Verify: hand 7's b14 and a3 each carry one
        > 2026-09-04 hand 7, 2026-09-04: b14 and a3 all clean, proof0.determined == []
        > 2026-09-04 hand 7: b14 and a3 all clean, proof0.determined was empty
- [-] T31 | _identical and desk/determined.py deleted; a settled place prints 'stet <address>' with no side | 0e2ff82a | Update
      _identical so an identical stet's side names every agreeing role, not the
      alphabetically first. Verify: hand 7 a1 names four
        > 2026-09-04 hand 7: a1 was ownership-context's drop; side read block-context
- [-] T32 | #180 rules a lone proposal against cleans is carried forward to those roles, the opposite of this task | 6481e891 | Update
      the fold so one owing mark beside outside-my-role queries and cleans
      settles, per Process 90. Verify: 32 of 87 live-run carries settle
- [x] T33 | FINISHED -- address_problems deleted; an add at a real absent place passes verify_report; Process 97 | 68980886 | Update
      the fold to refuse an address only when the page has no such place.
      Verify: a mark at a real gap the binder lacks is accepted
        > 2026-09-05 Process 96; tests/test_collator.py:514 asserts the refusal today
- [-] T34 | superseded by Process 162: hardening of the prototype middle, not built now | 9519ead5 | Update
      the fold so two marks from one role on different sentences compose, as two
      roles' marks do
        > 2026-09-07 2026-09-06 run: six places, e.g. desk/mark.py@a8, reached the cap
- [x] T35 | Mark.deserialize refuses a change holding the anchor line; check reports it through mark_errors | 1e307c1b | Update
      check so a change carrying the anchor's own code line is refused before
      the write
        > 2026-09-07 desk/mark.py@b24, function-context, 2026-09-06 run
- [x] T36 | collate lists each correct whose change drops words its claim never named, under a heading for the chief; no exit code reads it | 71d84070 | Update
      check so a correct whose change drops sentences its claim never named is
      named to the chief
        > 2026-09-07 desk/mark.py@a6: both changes cut the class docstring; check exit 0
- [-] T37 | split: the filed-add half is T43; an empty place always takes an add, the-chief T11, Process 157 | 7c4942d1 | Update
      cap so a recast keeps the instruction the roles filed; an add recast as
      correct at an empty place writes nothing
        > 2026-09-07 claude-settings: three recasts, an add among them, wrote correct
- [-] T38 | SUPERSEDED -- the binder on disk is redacted, so this refuses a valid add; refiled as T40 | 90e1df5a | Update
      check so a mark whose address does not resolve against the binder is
      refused, in those words
        > 2026-09-07 check passed an add at b7 the binder did not carry; exit 0
- [-] T39 | SUPERSEDED by Process: #109 -- every role is seeded with every place; refiled as T10 to T12 of reviewer-prose-is-rules-not-guidance | 142de840 | Decide
      whether module-context is seeded with module-scope places only; 694 of 888
      and 39 of 71 came back outside-my-role
        > 2026-09-07 claude-settings: 39 of 71; src/: 694 of 888 outside-my-role
- [x] T40 | the fold reports a mark whose cue no page carries; an empty place is not reported | 5438cfb2 | Update
      check to refuse a mark whose address resolves against no page. Verify: an
      invented cue is refused, a valid empty place is not
        > 2026-09-07 b7 was a valid empty place; the redacted binder rightly lacks it
        > 2026-09-07 A page carries both the absent and present places of a series
- [x] T41 | an address whose page cannot be read is reported (#122); verify._unresolved returns no_page(real) | fe13d10f | Implement
      the fold's report for an address whose page the checkout cannot read.
      Verify: an invented path half is named, not passed silently
        > 2026-09-08 About 50 fold tests use fictional paths and would break
        > 2026-09-08 Caught at fill and at the write; the fold is the silent one
- [-] T42 | superseded by Process 162: hardening of the prototype middle, not built now | 9519ead5 | Update
      source_problems to split a verbatim as the cited window is split, per
      Addressing #12
        > 2026-09-13 Roy 2026-09-13: the compositor rewrites endings; inside, none
- [x] T43 | a recast keeps a filed add at an empty place and its text lands; the test is 3fbaa5c5 | 3fbaa5c5 | Implement
      a test that a recast at an add's empty place, where a role filed the add,
      keeps add and lands its text
- [ ] T44 | Reproduce desk/collator.cite_at raising ValueError on a superscript
      line number
        > 2026-11-22 Check: a case expects a named problem; it fails today
- [ ] T45 | Delete collator.py:45-47's claim that a non-object entry yields a
      Problem with address=''
        > 2026-11-22 Check: the docstring names no case collator.py cannot produce
- [ ] T46 | Make desk/collator.cite_at accept ASCII digits only in a cite's line
      number
        > 2026-11-22 Check: an Arabic-Indic line number no longer gives ('a.py', 12)
- [ ] T47 | Add WITHIN, Cache, cite_at, cited_problems to desk/collator.py's
      member roll
        > 2026-11-22 Check: the roll names every public name collator.py defines
- [x] T48 | Replaced binder.page.Page import in compositor.py with CompositorPage Protocol | 70773901 | Delete
      the last KNOWN crossing, results/compositor.py -> binder.page, from the
      area gate
        > 2026-11-22 Check: KNOWN is empty; the area gate still fails a crossing
        > 2026-12-25 2026-12-25 broken review P23: compositor Page Protocol
- [ ] T49 | Correct 'those three' in desk/collator.py's member roll to the two
      functions source_verification calls
        > 2026-11-22 Check: grep 'those three' desk/collator.py is empty
- [x] T50 | Removed WITHIN=3; path:line verbatim must start on cited line | 8c7482bc | Refuse
      a source whose `verbatim` does not start on its cited line, replacing
      source_problems' WITHIN window
        > 2026-11-22 Check: a verbatim one line below its cite is refused
        > 2026-11-22 Check: a two-line verbatim from a CRLF file is found (Process #369)
        > 2026-12-25 2026-12-25 broken review Ruling 25a (#457): remove WITHIN=3
- [x] T51 | Updated flows/fill.py quoted_sources docstring for exact starting line | 8c7482bc | Correct
      flows/fill.py:197's docstring to say the text must start on the cited line
        > 2026-11-22 Check: fill.py's docstring names no three-line window
        > 2026-12-25 2026-12-25 broken review Ruling 25a (#457)
- [x] T52 | Updated docs/the-mark.md source contract to exact cited line plus path@cue | 8c7482bc | Correct
      docs/the-mark.md:361's three-line window to the cited line
        > 2026-11-22 Check: the-mark.md states that verbatim starts on its cited line
        > 2026-12-25 2026-12-25 broken review Ruling 25a (#457)
- [ ] T53 | Add the 'mark {n}' fallback desk/collator.py:384 verify_report
      promises for an address-less mark
        > 2026-11-22 Check (M47): a bad cite on an address-less clean names its mark
- [ ] T54 | Refuse a path holding NUL before open() at flows/fill.py:229,
      collator.py:178, source.py:47
        > 2026-11-22 Check (M88): mark --cite with 'a\0b.py:1' is refused, no traceback
- [x] T55 | Ruled: rename for what it does; work is T56-T58 | 0ae9cbb99461eeae2b3f7e5b5932918a6269e958 | Decide
      whether desk/collator.py is renamed for source verification
        > 2026-11-23 Holds one copy's source verification; docstring disowns name
        > 2026-11-23 Outcome: rename for what it does; decision-log #382
- [ ] T56 | Rename `desk/collator.py` for the source verification it does
- [ ] T57 | Find the module that does the collation now
- [ ] T58 | Determine whether the collating module sits in the right package
- [x] T59 | Implemented CueLookup protocol and canonical path@cue citation resolution | 8c7482bc | Support
      path@cue citations via address_for in desk/collator.py
        > 2026-12-25 Check: --cite path@cue matches verbatim against cue text (#457)
