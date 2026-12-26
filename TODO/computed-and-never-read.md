# Four values are computed on every page and read by nobody

```
Status:   open
Progress: 34 of 47 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-08-22 (simplify round 7, 2026-08-22 -- found by Pyright and by reading,
          not by dead_sweep.py, which is blind to unused parameters and tuple elements)
RE-CHECKED: 2026-08-23 — 2026-08-23. Task 6 is a measurement the file itself says is
            deliberately not counted -- a record, not a task. Task 8 is done: front-
            matter-protection-is-python-only is SUPERSEDED in completed/, and the stale
            citations in dead-sweep-skips-private are resolved (page._SHEBANG,
            page._CODING and Cues.first_code_line/last_code_line are all deleted).
RE-VERIFIED: 2026-08-23 — 2026-08-23, every live claim re-read in the tree. STILL LIVE:
             `page.documentable` (page.py:341-343) still returns
             `dict[int, tuple[int, int, str]]` and addresser.py:783 still unpacks
             `_insert_at, at_step, side`, with `lexer.document_declarations`
             (lexer.py:1526) the other consumer; the `Kind.MATTER` branch in `attach` is
             page.py:332-333; `record.prose_paragraphs` is record.py:645 and still
             returns `list[tuple[int, dict]]`; `code_lines` and `declarations` are still
             computed at page.py:419-420 and again at page.py:725-726; and `language_for`
             is imported from `language` by compositor.py:68 and from `lexer` by
             galley.py:89. ! T2 is a RECORD of a correction already made in round 7 and
             names the same work as T1 -- ticked.
```

## Objective

**Four values are computed on every page and read by nobody, and `dead_sweep.py`
is blind to every one of them.** The sweep reports *"0 shipped names nothing
reads"* while an unused PARAMETER, an unused DATACLASS FIELD, an unread TUPLE
ELEMENT and an unreachable BRANCH all sit in the shipped tree -- because it
looks for names no module imports, and none of these is a name.

! **THE COUNT IN THIS FILE HAS NEVER AGREED WITH ITSELF**, and it is not
load-bearing: the heading said *four*, the Objective said *five*, and the boxes
name six sites. The SITES are the work. Nobody should re-derive the number; the
list below is what to check.

!! **PYRIGHT FOUND THREE OF THEM, ON LINES THIS SESSION HAD JUST EDITED.**
`_insert` in `lexer.py`, `_insert_at` in `addresser.py`, `rel` in
`compositor.py`. ! Two of the three were already spelled with a leading
underscore, which is the convention for *deliberately ignored* -- so the code
was ANNOUNCING that a value it is handed is thrown away, at both consumers of
the same tuple, and nothing asked why the tuple has three elements.

! **The prose beside them was wrong in the way that keeps this invisible.** The
docstring of `page.documentable` said the insert line is what
`page.documented_by` walks up from. There is no `documented_by`; the walk is
`lexer.document_declarations`, and it walks up from the DECLARING line. **A
citation to a function that does not exist is what a reader checks the claim
against**, so the three-fact tuple read as three facts for as long as the
citation stood. Round 7 corrected the citation at BOTH sites, which is what
exposed the tuple -- and that correction is a record, not remaining work.

!! **NONE OF THIS IS A COMMENT FIX, WHICH IS WHY IT IS HERE RATHER THAN IN THAT
ROUND.** Each one changes a signature, a return type or a branch: the tuple
loses an element at three sites, the `Cues` would have to carry what `places_on`
already computed so `page_for` stops recomputing it, the matter branch of
`attach` may have a test as its only caller, and `prose_paragraphs` loses the
index that only a test reads.

! **The two repeated full-file scans are the one with a measured cost and it is
small** -- the comparable double pass in `census.py` is 21 ms over 6,429
paragraphs. **Do not work these for speed.** The reason to work them is that a
value nobody reads is a value nobody can be wrong about, and it is where the
next false docstring attaches.

## The sites, with their citations

- **The insert line.** `page.documentable` (page.py:341-343) returns `index -> (the LINE the doc
  occupies, the code index it is set before, WHICH SIDE)`. Both consumers throw the first away:
  `addresser.py:783` unpacks `_insert_at, at_step, side`, and `lexer.document_declarations`
  (lexer.py:1526) unpacks `(line, _insert, above)` and walks up from the DECLARING line instead.
  ! Pyright flags both, which is how it was found.
- **The `Kind.MATTER` branch in `attach`**, page.py:332-333. `page_for` short-circuits every
  matter paragraph and reaches `attach` only in the `else` beneath it, and the retype above
  converts a DECLARING matter run only. ! The comment beside the branch records that it WAS dead
  once and was repaired, so a test may be the only caller -- which is a different finding, and is
  why the check comes before the cut.
- **`record.prose_paragraphs`**, record.py:645, typed `list[tuple[int, dict]]`. The sole
  production caller is `for _, b in ...`; only `tests/test_record.py` reads the int. ! It is the
  last survivor of index-keyed records, which two comments in that same file document as gone.
- **The two full-file scans.** `places_on` computes `code_lines(text, prose)` and
  `declarations(text, lang, code)` at page.py:419-420 and returns only the `Cues`; `page_for`
  then computes both again with identical arguments at page.py:725-726. ! NOT fixed in round 7
  because the fix is a signature change and `places_on` has four test callers that read the cues
  alone. The duplicated `vars()` rebuild between them WAS hoisted.
- **`language_for` taken from two modules.** `compositor.py:68` imports it from `language` and
  `galley.py:89` from the re-export in `lexer`, for the same function. ! Round 7 narrowed the
  compositor comment that claimed the two direct importers were *"the only two that may ask a
  language anything"* -- false, seven other sites call it -- but which import a module SHOULD
  take is unruled.

! **MEASURED AND DELIBERATELY NOT COUNTED**: the double `prose_numbers` pass in `census.py` is
21 ms over 6,429 paragraphs. Real duplication, too cheap to sell as efficiency -- recorded so
nobody re-measures it.

## Two TODOs that described a function that no longer exists

FINISHED 2026-08-23. `front-matter-protection-is-python-only.md` was written throughout as though
`mark_matter` were live; it is SUPERSEDED in `completed/`. `dead-sweep-skips-private.md` cited
page.py:793-794 for `_SHEBANG`/`_CODING`, which round 7 deleted; those citations are resolved.
! Neither was deleted -- a TODO is superseded and checked.

## Tasks

- [x] T1 | FINISHED: documentable and DocumentationPlace deleted; DocPlace carries no insert line | 94c67d21 | T1
      -- Drop the insert line from `page.documentable`'s tuple and from both
      consumers. Verify: a 2-tuple return, both consumers unpacking two, and `uv
      run ty check` green.
- [x] T2 | FINISHED | unknown | T2 -- RECORD, not a task. The
      `page.documented_by` citation was corrected in round 7 to
      `lexer.document_declarations`; the tuple it exposed is T1. In the
      Objective.
- [x] T3 | Answer: nothing reaches attach's Kind.MATTER branch; page_for routes MATTER at page.py:767; verified at HEAD | 67184ac1 | T3
      -- Find out whether anything reaches the `Kind.MATTER` branch,
      page.py:332-333. Verify: this file records whether a `test_cues.py`
      fixture is its only caller.
- [-] T4 | SUPERSEDED by T18: the branch moved from page.py:332-333 to :414-415; T3 found no caller | 22c3a0abcbc86509c74296319ce5b719a43338ca | T4
      -- If T3 finds no caller, cut the branch. Verify: page.py:332-333 is gone
      and the suite is green. ! If a test IS the only caller, that is a finding,
      not a cut.
- [-] T5 | record.prose_paragraphs moved to prototype/ at b50e7a43; no src function returns indexed tuples | b50e7a43 | T5
      -- Drop the index from `record.prose_paragraphs`' return type
      (record.py:645). Verify: the return type carries no index and the suite is
      green.
- [x] T6 | FINISHED: code lines and declarations computed once, in the lexical reader | 94c67d21 | T6
      -- Compute `code_lines` and `declarations` once per page, not at :419-420
      and again at :725-726. Verify: each is computed once and the four test
      callers pass.
- [x] T7 | FINISHED | unknown | T7 -- RECORD, not a task. The 21 ms double
      `prose_numbers` pass, measured and deliberately not counted. In the
      Objective.
- [x] T8 | FINISHED -- compositor.py:65-69 states the rule: this file and the lexer are where a grammar is applied to text, so it takes language_for from language; everywhere else uses the lexer re-export, a lookup | 935e45a | T8
      -- State the rule for which module `language_for` is imported from, at
      compositor.py:66. Verify: the comment at :66 says what the rule is.
- [-] T9 | SUPERSEDED -- galley.py lost language_for at a31cb83 and imports it nowhere, so there is no second site to make obey; compositor is the one direct importer and five modules take the lexer re-export | a31cb83 | T9
      -- Make compositor.py:68 and galley.py:89 both obey T8's rule. Verify:
      both import `language_for` from the module the rule names.
- [x] T10 | FINISHED | unknown | T10 -- FINISHED. Two TODOs describing a
      function that no longer exists are superseded and their stale citations
      resolved. In the Objective.
- [x] T11 | e2b34a22 deleted the lexical reader and its unparsed branch; git grep unparsed in src is empty | e2b34a22 | Delete
      the unparsed-kind branch in reading/readers.py
        > 2026-10-25 readers.py:145-147; nothing in src produces kind "unparsed"
        > 2026-10-25 Check: git grep unparsed -- src/comment_review returns none
- [x] T12 | e2b34a22 deleted read_paragraphs; no hits in src | e2b34a22 | Delete
      readers.read_paragraphs, which has no production caller
        > 2026-10-25 readers.py:98; only test_reading_diagnostics calls it
- [ ] T13 | Drop page_for's dead edges assignment and its duplicate path
- [-] T14 | Duplicate of computed-and-never-read.md T11; closed by the same commit e2b34a22 | e2b34a22 | Delete
      the unparsed branch in readers.py, which no reader produces
- [x] T15 | Revisions and compatibility hash removed; 5734 tests pass | d1cb27d4d9f9650768e2a9951c1660be74c77cc1 | Remove
      the reader and placement revisions and the compatibility hash
        > 2026-10-26 decision-log #239: reads are ephemeral; reading/context.py, flows
- [ ] T16 | Remove the page's anchor_num and _documented_line checks
        > 2026-10-30 D6: refusals have no production route and no test
- [ ] T17 | Compute each c anchor once in the Python and Rust readers
        > 2026-10-30 D12: twice, 0 of 9,623 disagreed, nothing asserts it
- [ ] T18 | Cut attach's unreachable Kind.MATTER branch at
      binder/page.py:414-415
        > 2026-11-22 Check: page.py:414-415 is gone; the suite is green
- [x] T19 | Ruled: annotations stay out of the binder; deletion filed as T20; Process #320 | fde63689f5a5b91eeefd4b1fa846038fbaa7cfc1 | Decide
      whether gather's stage 3 paragraph annotations reach the binder, since
      binder/page._place serialises none of them
        > 2026-11-22 Check: the ruling is recorded in docs/decision-log.md
        > 2026-11-22 Outcome: not in the binder; delete the step (Process #320)
- [x] T20 | Paragraph annotations and their builders deleted | 52131920 | Delete
      the paragraph annotations gather computes at flows/gather.py:222, keeping
      its unread list
        > 2026-11-22 Check: no src/ reader or writer of Paragraph.annotations remains
        > 2026-11-23 comment-review 2026-11-23: annotations_for output reaches no role
- [x] T21 | grep finds none of the four in src | c0b134dd1a8dfa0b93b5fbcadbc7b73748afd935 | Delete
      verify.resolution_problems, texts_at, received_problems and fan_out.fan,
      which only tests call
        > 2026-11-22 Check: grep finds no def of the four in src/ (M118)
        > 2026-11-23 comment-review 2026-11-23: verify trio still test-only
        > 2026-11-23 comment-review 2026-11-23: fan test-only; dealt, partition in use
- [ ] T22 | Delete proof_setter.py's Step and STEPS, which run() never reads
        > 2026-11-22 Check: grep STEPS src/ is empty (M120)
        > 2026-11-23 Refusal.step is a bare string at 20 sites (broken review)
- [x] T23 | Both reading_contexts fields deleted; grep finds none in src | f90a0193e18148622d292041aa2e8b232c996c37 | Delete
      Gathering.reading_contexts and ProofReport.reading_contexts, which only
      tests read
        > 2026-11-22 Check: grep reading_contexts src/ is empty (M121)
- [ ] T24 | Delete the twelve Python grammar keys and one Rust key that are
      validated but never read
        > 2026-11-22 Check: every key a definition validates has a reader (M122)
- [x] T25 | Deleted Mark.needs_anchor and updated docs/the-mark.md and test_mark_shape.py | 70773901 | Delete
      needs_anchor in desk/proof/mark.py, which only a gate test reads
        > 2026-11-23 AddMark._claim_problems checks ANCHOR_NAME without it
        > 2026-12-25 2026-12-25 broken review isolated I12
- [ ] T26 | Delete Revisit.address in flows/mark_errors.py, which only tests
      read
        > 2026-11-23 Consumers read Revisit.where
- [x] T27 | Deleted Pulled.set_by and _set_by from flows/revise.py and overturned tests | 70773901 | Delete
      Pulled.set_by in flows/revise.py, which only tests read
        > 2026-11-23 Computed on every pull by _set_by; no production reader
        > 2026-12-25 2026-12-25 broken review P25; Ruling 12 (#450)
- [x] T28 | Deleted unread Event from desk/report.py | 70773901 | Delete Event
      in desk/report.py, which nothing reads
        > 2026-11-23 No reader in src/ or tests/, comment-review 2026-11-23
        > 2026-12-25 2026-12-25 broken review isolated I11
- [ ] T29 | Make flows/fill.py place_on_the_page take one copy, not a list
        > 2026-11-23 Every caller passes a one-element list
- [ ] T30 | Determine which tests pin machinery no production path consults
        > 2026-11-23 Broken review 6a81c7b0, 2026-11-23, problem 8 [I-F6, A-F8]
        > 2026-11-23 Symptoms here: T20, T21, T22, T25
        > 2026-11-23 Symptom: task-agent-vocabulary-home.md T7, T8 (unnamed commands)
- [ ] T31 | Determine whether the stage model's unread members have a consumer
        > 2026-11-23 Members: pulls_revise, Kind.ENRICHING, Stage.carries
        > 2026-11-23 Related: no-component-owns-the-run.md; topology-defects.md T1
- [ ] T32 | Determine whether the shipped external_address sketch has a consumer
        > 2026-11-23 Related: external-address-cites-dead-modules.md T1
- [ ] T33 | Determine which write-chain layer owns all-or-nothing cleanup
        > 2026-11-23 Drafts are staged twice; exception scopes differ per layer [I-F7]
- [x] T34 | Deleted compatible_contexts from reading/context.py and its overturned tests | 70773901 | Delete
      reading.context.compatible_contexts, which only tests call
        > 2026-12-25 2026-12-25 broken review isolated I15
- [x] T35 | Deleted flows.fill.marks_on and inlined test helper in test_smoke_fixture.py | 70773901 | Delete
      flows.fill.marks_on, which only a gate test calls
        > 2026-12-25 2026-12-25 broken review isolated I14
- [ ] T36 | Delete smoke_fixture Landing.route, which nothing reads
- [x] T37 | Removed discarded AST symbol harvesting in gather; verified | 6ef1d37f6aa57d948af5d1e8152de3f6fe565ca7 | Stop
      building the discarded name set in flows/gather.py
        > 2026-11-29 Check: flows/gather.py:217 builds no discarded AST symbol set
- [x] T38 | Deleted unused docket_of; migrated tests to transcribe_copy | 65c74378 | Delete
      flows.transcribe.docket_of, which only tests call
        > 2026-12-24 Check: dead_sweep.py --names reports no docket_of
- [x] T39 | Deleted unused source_from_bytes; migrated tests | 65c74378 | Delete
      machine.repo.source_from_bytes, which only tests call
        > 2026-12-24 Check: dead_sweep.py --names reports no source_from_bytes
- [x] T40 | Deleted unused SourceStructure.reconstruct and its dead tests | 65c74378 | Delete
      reading.source.reconstruct, which only tests call
        > 2026-12-24 Check: dead_sweep.py --names reports no reconstruct
- [x] T41 | Deleted dead save_docket in flows/proof_views.py and simplified publish_docket | 70773901 | Delete
      save_docket in flows/proof_views.py
        > 2026-12-25 Check: dead_sweep.py --names reports no save_docket (I8)
- [x] T42 | Deleted dead decode_proof in flows/proof_io.py | 70773901 | Delete
      decode_proof in flows/proof_io.py
        > 2026-12-25 Check: dead_sweep.py --names reports no decode_proof (I9)
- [x] T43 | Deleted dead TOML_ERRORS in exceptions.py | 70773901 | Delete
      TOML_ERRORS in exceptions.py
        > 2026-12-25 Check: git grep TOML_ERRORS -- src/ returns none (I10)
- [x] T44 | Moved compositor.lossless out of results/compositor.py into tests/test_compositor.py | 70773901 | Move
      compositor.lossless into tests/test_compositor.py
        > 2026-12-25 Check: results/compositor.py defines no lossless helper (I13)
- [x] T45 | Moved compositor.identity out of results/compositor.py into tests/test_compositor.py | 70773901 | Move
      compositor.identity into tests/test_compositor.py
        > 2026-12-25 Check: results/compositor.py defines no identity helper (I13)
- [x] T46 | Deleted decode_documentation in reading/python/documentation.py | 70773901 | Delete
      decode_documentation in reading/python/documentation.py
        > 2026-12-25 Check: dead_sweep.py --names reports no decode_documentation (I16)
- [x] T47 | Deleted Schedule.role in docket/docket.py and flows/transcribe.py | 70773901 | Delete
      Schedule.role in docket/docket.py
        > 2026-12-25 Check: Schedule plus transcribe carry no dead role field (P25)
