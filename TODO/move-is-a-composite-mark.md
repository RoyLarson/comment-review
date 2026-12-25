# A move is a composite mark and the code cannot express one

```
Status:   decision-needed
Progress: 53 of 59 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-08-30 (2026-08-30, Roy ruling that a move is a composite mark rather than
          a singular one, after a review measured both of its ends corrupted)
Updated:  2026-08-30 — Task 9 was the only question owed and Roy answered it 2026-08-30:
          no seeded destination, separate semantics, a move gets its own spot in the
          edit copies. Task 9 is now an implement box.
Refiled:  2026-09-26 — against `decision-log.md Process: #195`. Eleven tasks named
          `flows/collate.py` and `desk.collator` code deleted with `#183`, or a
          both-or-neither rule `#195` removes, and are superseded. T1, T3, T4, T5 and
          T6 stand as the split of an agreed move. T26 to T33 are the placement
          question, the move aggregate and the split.
```

## Objective

A move is a placement claim, settled once for the pair, then split into the
mover's `drop` and `add` -- `decision-log.md Process: #195`, 2026-09-26. The one
`Mark` of `#172` and `#175` carries it while the placement is open; the
composite below is what it becomes once every reader of either page has agreed.
Placement is a question of its own, `agree`, `stet`, `withdraw` and `query`, and
a `stet` makes the move contested for the chief.

The argument below is the 2026-08-30 filing, kept as the case for the composite
half.

!! **RULED 2026-08-30 -- `decision-log.md Process: #56`.** Roy: *"A move needs
to be what it is and that is a composite Mark - Drop Here Add There. They have
to go together and the ought to have a similar facade but the underneath I don't
know how we make it work correctly without admitting that it is a composite
instead of a singular mark. Nothing else acts on two places at once"*

!! **THE FACT THAT FORCES IT: A SENTENCE MOVES WITHOUT THE PARAGRAPH MOVING.**
Roy, the same day, correcting a reading that an address names one paragraph so a
move empties its origin: *"No a sentance can move without the paragraph
moving"*. **The origin keeps a REMAINDER.** Both ends hold new text and both
must be written.

!! **AND `drop` DECLARES A SENTENCE LEFT, NOT A PARAGRAPH -- WHICH IS WHAT MAKES
IT CHECKABLE.** Roy: *"And for drop - remember it is just declaring that a
sentance disappeared not the whole paragraph - it is checkable that the
difference is missing and not an addition..."* So the origin half is verifiable
as a PURE DELETION against its seeded `raw_text`, the destination half as a pure
addition, and the PAIR carries the stronger check -- **the text deleted at the
origin must equal the text added at the destination.** A move that loses a
sentence in transit, or invents one on arrival, fails it.

## What is measured, and it is worse than a write bug

!! **THE CODE CANNOT EXPRESS A CORRECT MOVE AT ALL.** `desk/mark.py` `_change_problems`
refuses any `change` that is not a `str`, for every instruction, while `docs/the-mark.md`'s
claim table says a `move`'s `change` carries the same two key names as its claim, holding
the two resulting PARAGRAPHS. **The specified shape is refused at the boundary; the single
string that IS accepted is wrong by construction.**

Measured 2026-08-30 by running it, not by reading it:

| what was run | what came back |
| --- | --- |
| a spec-following move, `change` a dict of the two paragraphs | refused -- *needs `change` ... in RAW TEXT, not a dict* |
| the accepted single-string form, to the docket | origin `text=None` (deleted WHOLE, remainder lost) and the destination written the ENTIRE composite |
| two independent same-file moves, through `flows.collate` | 4 entries for 2 moves |
| a cross-file move `a.py@b1 -> b.py@b1` | an entry in `b.py`'s sheet whose address reads `a.py@b1` |

! **`change_all` WAS THE CLASSIFIER THAT CARRIED THE DICT-SHAPE CHECK**, and it was removed
on 2026-08-29 with the raw-text ruling. That ruling was aimed at LINE ARRAYS -- *"raw text
not lines or sentences"* -- and took the dict form with it, unremarked, because `move` is
the only instruction that used one.

! **NOTHING IN THE SUITE DISAGREES, BECAUSE THE FIXTURE BUILDS THE ACCEPTED FORM.**
`tests/helpers.py`'s `a_move` gives its claim the correct `from`/`to` places and its
`change` a plain string, so every move test confirms the shape the boundary happens to
admit.

## Why the composite is the SMALLER change

Two bound marks each carry a plain `str` change, so `_change_problems` stays ONE rule for
all seven instructions and no downstream stage learns that one instruction's `change` is
not text. Restoring a dict branch teaches every stage a second shape and leaves atomicity a
property prose asserts rather than one the structure holds.

! **THE FACADE IS `entries()`, NOT `address`.** That is the crux of the measured bug: a
`.address` cannot answer for a two-place mark, so every consumer that asked got the origin.
A composite yielding two entries makes the chief's copy correct by construction, and
`desk/collator.py` `_sentence_key`'s `id(mark)` fallback stops being needed.

## What already stands on this, provisionally

! `ac8cbbd` fixed the double-write by deduplicating on `id(mark)` and marked it PROVISIONAL
in the code, per `conventions.md`: *"Where a design deliberately reaches into territory that
will later belong somewhere else, mark it provisional in the code AND in the records."* The
rewritten-address alternative was not a real option -- such an entry does not parse. The
same commit marked `_join_moves`'s kind-promotion provisional for the same reason. **Task 8
deletes both.**

! **`Process: #49`'s indivisibility rule STANDS** -- the two halves still travel together,
and now there is one object that cannot be half-held.

## Tasks

- [x] T1 | split halves are ordinary Marks the parse takes; test_marks_table TestTheSplit | 29b3e6931a00471f692374897f4ead9910639c72 | Implement
      a move as a COMPOSITE of two ordinary marks -- a `drop` at the origin
      carrying the remainder, an `add` at the destination carrying the arrival
      text -- each with a plain `str` `change`. Verify: a spec-following move
      parses; a test asserts each half is an ordinary Mark that
      `_change_problems` accepts with no second shape added to it.
        > 2026-09-02 PROVISIONALLY SETTLED the other way -- see docs/the-mark.md
        > 2026-09-02 one Mark carries a move: the origin delete is DERIVED, not carried
        > 2026-09-02 the drop is determinable from the sentence that had to be supplied
        > 2026-09-02 Roy 2026-09-02, recording a determination made a day or two earlier
        > 2026-09-02 atomicity is unchanged; one Mark satisfies it with no pair to keep
        > 2026-09-02 raw_text holds the edited text, so the destination is known
        > 2026-09-02 shipped as text_at at 586c13a -- do not work this file yet
        > 2026-09-26 Process 195 item 3: the split lands on an agreed placement
- [-] T2 | Names flows.collate or desk.collator code deleted with Process 183; the move takes Process 195 shape | 54318a4b | Implement
      the facade so a consumer iterating entries needs no move- awareness.
      Verify: `flows.collate._chief_copy` writes TWO entries for one move, at
      two distinct addresses, and a test asserts the destination entry's address
      is the DESTINATION -- it reads the origin today, measured.
- [x] T3 | origin half is base minus the snippet by construction; a snippet not in it does not split | 29b3e6931a00471f692374897f4ead9910639c72 | Implement
      the pure-deletion check on the origin half: the diff from the seeded
      `raw_text` to `change` carries no insertion. Verify: a move whose origin
      text gains a word is refused BY NAME, and the test goes red when the check
      is replaced with a no-op.
        > 2026-09-26 Process 195: the drop half of the split
- [x] T4 | the add row refuses an arrival that loses a landing word; TestTheSplit | 29b3e6931a00471f692374897f4ead9910639c72 | Implement
      the pure-addition check on the destination half. Verify: a move whose
      destination text loses a word is refused by name, and the test goes red
      when the check is replaced with a no-op.
        > 2026-09-26 Process 195: the add half of the split
- [x] T5 | drop.claim.drop == add.change: one snippet makes both halves | 29b3e6931a00471f692374897f4ead9910639c72 | Implement
      the pair check: the text deleted at the origin EQUALS the text added at
      the destination. Verify: a move that drops one sentence and adds a
      different one is refused by name; a move that carries the same sentence
      across passes.
        > 2026-09-26 Process 195: the pair check at the split
- [-] T6 | Refiled as T37, off this plan by Roy 2026-09-26: spec wording, not needed to test | e35ed761cb5dded09c3dbe6556d7f8f01aee6595 | Update
      `docs/the-mark.md` to the composite shape, superseding the sentence
      reading that `change` carries both paragraphs as raw text in one field.
      Verify: `tests/gates/test_mark_shape.py` reads the amended headings and
      passes without a hand-edited count.
        > 2026-09-26 Process 195: one Mark open, drop and add once agreed
- [-] T7 | A move is one Mark with a string change while placement is open, Process 172 and 195; the composite exists only after the split | 54318a4b | Update
      `tests/helpers.py` so `a_move` builds the composite. Verify: no helper
      builds a move whose `change` is a single string, and every move test that
      changes is corrected rather than deleted.
- [-] T8 | Names flows.collate or desk.collator code deleted with Process 183; the move takes Process 195 shape | 54318a4b | Delete
      the provisional single-mark move handling in `flows/collate.py` and the
      kind-promotion in `desk/collator.py` `_join_moves` once the composite
      makes them unreachable. Verify: both are gone and the suite stays green.
- [-] T9 | The move aggregate reads the move from its origin slot; no separate region was needed (P8, P2) | 0e15fbb1f2f4e3dedf85cde8a26e7a611eecee0c | Implement
      a MOVE REGION in the edit copy's shape, distinct from the
      one-slot-per-place marks, and declare it in `desk/containers.py`. RULED
      2026-08-30 -- the destination is NOT seeded; a move gets its own spot.
      Verify: `parse_edit_copy` accepts a copy carrying a move in that region
      and refuses a move written into a per-place slot; a test asserts an edit
      copy whose only ruling is a move round-trips.
        > 2026-09-26 Process 60 stands; where the one open Mark sits is unruled
- [-] T10 | Names flows.collate or desk.collator code deleted with Process 183; the move takes Process 195 shape | 54318a4b | Implement
      a refusal in `flows.collate._composition` for any owing set holding a
      `move`, so a relocation is never rewritten as a `correct`. Verify: two
      roles returning the same `move m.py@b1 -> m.py@b5` with `change == base`
      leave the move in `resolved` and reach `_move_order`; today both ends
      compose to no-op `correct`s and `order`, `rereads` and `problems` all come
      back empty.
- [-] T11 | Names flows.collate or desk.collator code deleted with Process 183; the move takes Process 195 shape | 54318a4b | Implement
      a both-ends-or-neither rule in `flows.collate._resolve`, so a `move` that
      resolves at its origin and refuses at its destination is carried forward
      whole rather than half-applied. Verify: a move whose two ends have
      different-length bases -- five lines at `m.py@b1`, one at `m.py@b5` --
      leaves neither end in `resolved`; today the origin reaches the chief's
      copy as a `correct` while the destination goes to `rereads`.
- [-] T12 | Names flows.collate or desk.collator code deleted with Process 183; the move takes Process 195 shape | 54318a4b | Update
      the `_pair_moves` note at `flows/collate.py:230-241`, which names
      `desk.collator._join_moves` as the guard that makes the withdrawal branch
      unreachable. Verify: the note states that `_join_moves` equalises the
      OUTCOME while `_resolve` resolves each end independently against a per-end
      base, and no sentence in the file claims equal outcomes imply equal
      resolutions.
- [-] T13 | Names flows.collate or desk.collator code deleted with Process 183; the move takes Process 195 shape | 54318a4b | Implement
      a fix for `desk.collator._join_moves` unioning `marks` across two ends
      whose base paragraphs differ, so no entry carries a mark whose `change`
      belongs to another address. Verify: `alpha` moving `a.py@b1 -> a.py@b3`
      and `bravo` moving `a.py@b2 -> a.py@b3` do not produce two fabricated
      `correct`s swapping the paragraphs at b1 and b2 with `problems`, `drift`
      and `escalations` all empty; today they do.
- [-] T14 | Names flows.collate or desk.collator code deleted with Process 183; the move takes Process 195 shape | 54318a4b | Update
      `desk.collator._join_moves` so both ends of one joined pair receive the
      same `roles` and `marks` order. Verify: the two ends of one move report
      identical lists; today `a0` gets `['block-context', 'module-context']`
      while `a8` and `a16` get the reverse, and `_composition` reads
      `owing[0].mark.anchor`.
- [-] T15 | Names flows.collate or desk.collator code deleted with Process 183; the move takes Process 195 shape | 54318a4b | Decide
      whether the far end's roles should reach a reader of one end of a move
      through a separate reader-facing field, leaving `marks` as the marks at
      THIS place? `_join_moves:883` skips the union whenever both ends' kinds
      agree, so a move with a collider at each end shows `a.py@b1
      roles=['alpha','bravo']` and `a.py@b2 roles=['alpha','chi']` -- the loss
      its own `!!` at 838-842 exists to prevent -- while widening the union
      widens the measured corruption above, an entry carrying a mark whose
      `change` belongs to another address.
- [-] T16 | Names flows.collate or desk.collator code deleted with Process 183; the move takes Process 195 shape | 54318a4b | Update
      `desk.collator._join_moves`'s opening illustration at lines 823-826, which
      names an end settled while the other escalated -- a state no run reaches,
      because `_sentence_key` returns `id(mark)` for a `move`. Verify: the
      illustration is the settled/reread case its own MEASURED example at
      834-838 uses, and any unreachable state is marked as such.
- [-] T17 | SUPERSEDED, reworded -- path@cue is not the only addressable destination. Addressing 21 | 0c40fa5 | Implement
      the FORM check on a `move`'s destination in `_destination_problems`, so a
      `claim.to` that is not `path@cue` is refused by name rather than falling
      through. Verify: a move whose `to` is the prose `out of the code entirely`
      -- the destination `reviewer-brief.md` offers a role -- is refused; today
      it parses with zero problems and the docket carries the origin's delete
      plus a page naming no file and no place.
- [-] T18 | Refiled as T38, off this plan by Roy 2026-09-26: claim.from is unread, not needed to test | e35ed761cb5dded09c3dbe6556d7f8f01aee6595 | Delete
      `claim.from` from the `move` row, or hold it equal to the mark's own
      `address`. Verify: `grep -rn '"from"' src/comment_review/` shows the key
      gone, or a move whose `claim.from` names a place other than its `address`
      is refused by name -- today `parse` returns no problems and `_touches`
      reports `address` and `claim.to` only.
- [-] T19 | Refiled as T39, off this plan by Roy 2026-09-26: a gate cell, not needed to test | e35ed761cb5dded09c3dbe6556d7f8f01aee6595 | Update
      `_owed_from` at `tests/gates/test_mark_shape.py:305-307`, which normalises
      the spec's `the COMPOSITE` cell to `True`, so the one cell the `Row` type
      cannot express stops being flattened to a bool. Verify: the gate goes red
      when the spec's `move` change cell is edited, and passes on the composite
      wording task 6 of this file lands.
        > 2026-09-26 Process 195: the cell reads one Mark, then two
- [-] T20 | No both-or-neither check: one Mark before the split, two ordinary places after it, Process 195 item 5 | 54318a4b | Implement
      the both-ends-or-neither check for a move in
      `desk.containers.parse_edit_copy`, which is the only level that sees every
      sheet of one role. Verify: a copy holding a cross-file move's origin half
      with no destination half is refused by name, and one holding both passes
      -- today `parse_edit_copy` looks at no marks at all.
- [-] T21 | The split derives both halves from one snippet; the row reads check them, no finer classifier needed | 0e15fbb1f2f4e3dedf85cde8a26e7a611eecee0c | Implement
      the public classifier and slice accessor in `results/differences.py` that
      tasks 3, 4 and 5 need -- `delete`/`insert`/`replace`/nothing for one
      base-side pair, and the text each side removed and added -- at a
      granularity finer than whole lines. Verify: a `move` carrying ONE SENTENCE
      out of a paragraph classifies as a deletion at the origin and the removed
      text is recoverable, where today's line opcodes report a single `replace`
      and the removed text appears in no opcode.
        > 2026-09-26 differences.py is under machine/ now
- [x] T22 | FINISHED -- mark refuses a non-path@cue destination, routed per #173 | 42987afd | Refuse
      a move's `claim.to` that names no recognized address. Verify: a bare prose
      destination is refused; `path@cue` passes
        > 2026-09-03 blocked -- ExternalAddress waits on the sketch's 4 open questions
        > 2026-09-14 self-run: 4 bare-cue destinations passed mark and check
- [-] T23 | #422: moves into ungathered code already set; non-code is out of plan | 7660e4a7 | Implement
      proof over a move whose destination is not a gathered page, so an
      out-of-code move sets. Verify: the 13 in the live run set
        > 2026-09-14 self-run: 19 of 35 moves left the code; collate, proof refused
        > 2026-09-14 Process 169: until one sets, it becomes a human-review query
- [-] T24 | SUPERSEDED by Process 172 -- the change is the snippet, no labelled form; refiled as T25 | 35d2fcd9 | Make
      a partial move keep its remainder, and draft the brief's labelled
      to:/from: move with no label line in either page
        > 2026-09-14 self-run: 3 of oc1's moves refused at reread, labels set as code
        > 2026-09-14 oc1 and oc2 spelled the labels two ways; mark takes any text
        > 2026-09-14 reviewers reported 11 partial moves; each composed by script
        > 2026-09-14 evidence: OneDrive/comment-review-feedback/2026-09-14-self-run
- [x] T25 | a move's change is the snippet, removed once from the origin; raw_text is the destination text; docket_of writes both ends | e538ea92 | Implement
      a move whose --change is the snippet, removed exactly from the origin and
      inserted at the destination, per Process 172
- [x] T26 | Question.PLACEMENT and its four rows; check --contract prints them | 00100e259b095be181a5816ca0ee3065ef295167 | Implement
      a placement Question in desk/answers with agree, stet, withdraw and query
      rows, per Process 195 item 6
- [x] T27 | desk/evaluate/move.py Move and placement_pass; decide runs it first; no .partner read in src | 29b3e6931a00471f692374897f4ead9910639c72 | Implement
      the move as one aggregate holding the placement state and both ends,
      replacing Place.partner and the pair passes
- [x] T28 | Row.splits on move; settle_ends writes the drop and add on agreement | 29b3e6931a00471f692374897f4ead9910639c72 | Implement
      the split of an agreed move into the mover drop and add as ordinary marks,
      per Process 195 item 3
- [x] T29 | placement slot per open move to every owed reader; tests/test_bus.py TestAMovesPlacementIsAskedOnce | 758c6704f99b047a472fdbcd3784ab36fb7349bb | Implement
      the placement slot in the turn batch, naming both ends and put to every
      reader of either page
- [-] T30 | Refiled as T35, off this plan by Roy 2026-09-26: the beta needs no chief placement ruling | e35ed761cb5dded09c3dbe6556d7f8f01aee6595 | Update
      the chief disposition: placement once on an unresolved move, words alone
      on a split one, per Process 195 item 4
- [x] T31 | reaches_partner, refuse_half_moves and the 189 guard deleted | 29b3e6931a00471f692374897f4ead9910639c72 | Delete
      reaches_partner, refuse_half_moves and the Process 189 guard once a
      wording answer cannot half-withdraw a move
- [x] T32 | reviewer-brief.md and SKILL.md name the placement question and its four answers | 328efac3f6fca9bc191368f5e29a2eec4cb092b2 | Update
      reviewer-brief.md and SKILL.md to name the placement question and its four
      verbs; agents lane
- [-] T33 | Refiled as T36, off this plan by Roy 2026-09-26: run agents do not read these docs | e35ed761cb5dded09c3dbe6556d7f8f01aee6595 | Update
      the-mark.md and the-turn.md from the Process 195 pointers to the built
      shape
- [x] T34 | Placement exclusion removed; every answer row planted; smoke exits 0 | 9502a208b3bd9061ff794ab6825f14e29713b54d | Remove
      the placement-row exclusion from tests/gates/test_smoke_fixture.py once
      the smoke plants placement answers
- [x] T35 | Chief rules placement via to; ends then ruled on; tests pass | 8aede1a8 | Update
      the chief disposition: placement once on an unresolved move, words alone
      on a split one, per Process 195 item 4
- [x] T36 | the-mark.md and the-turn.md state the built move; no removed function named | f8a14820 | Update
      the-mark.md and the-turn.md from the Process 195 pointers to the built
      shape
- [x] T37 | the-mark.md states one Mark while open, drop and add once split; gate passes | f8a14820 | Update
      docs/the-mark.md to the two shapes, one Mark while open and a drop and add
      once agreed; the mark-shape gate passes
- [-] T38 | #413: a mark's claim serves the agents; the code does not check it | 52ca7d9b | Delete
      claim.from from the move row, or refuse a move whose claim.from names a
      place other than its address
        > 2026-09-30 Evidence and checks: docs/reviews/2026-09-30-r4.md, move tasks
- [ ] T39 | Update _owed_from in tests/gates/test_mark_shape.py so the move
      change cell is read, not flattened to a bool
- [x] T40 | Roy ruled: placement settles first; a mark at either end does not accept it; Process 200 | 32ea5562 | Decide
      whether a correct or patch at a move end accepts the placement (Process
      195 item 2) or earns a placement question, as the code asks
        > 2026-09-27 smoke: collate asks function-context at store.py@b9 -> b8
- [ ] T41 | Reproduce two roles moving one paragraph to different destinations,
      each accepting the other; verify the snippet lands once or file the fix
- [x] T42 | Fold runs moves_in over its own places; the docket test failed first, passes now | a17bdd0a | Derive
      a fold's moves from its own places, so proof --copy cannot delete a move's
      origin and land nothing; the test fails first
- [x] T43 | Filed.split_from names the move; round-trip test fails without it | a17bdd0a | Name
      the move a split half came from in a refusal, not the add or drop the role
      never filed; the round trip keeps it
- [x] T44 | Open move's ends ask nothing; test failed first, passes | 8aede1a8 | Reproduce
      an end's wording put to the roles before its move's placement settles,
      then hold it until placement settles per Process 200
- [x] T45 | State.TO_COME set by hold_ends; no reader infers a hold from owed | 8aede1a8 | Declare
      a held state set before the marks pass, replacing hold_ends' empty-owed
      marker; grep finds no reader inferring it from owed
        > 2026-09-28 Review 2026-09-27 R1: no single owner of a move's lifecycle
- [x] T46 | is_open in desk/evaluate/move.py, called at all five sites; suite green | 5fc5b8b7 | Implement
      is_open(move, places) in desk/evaluate/move.py and use it at all five
      sites; grep finds UNDECIDED tested nowhere else
- [x] T47 | One defect gives one Refused and RolledBack(1); tests failed first | 7a31a68e | Report
      a refused move once, from the move, each reason at its own end; a test:
      one defect gives one Refused and RolledBack(1)
- [-] T48 | Order-independent at f2fd9405: 36 runs, only filing order differs | f2fd9405 | Decide
      every move's placement before settling any end; a test folding the same
      moves in reversed order gets the same outcome
        > 2026-09-28 Every proposing stance is PROPOSES; a split moves no placement
- [x] T49 | Placement slot lists every mover with snippet and arrival; test failed first | ebc76452 | Put
      every mover of a move in its placement slot, not min(movers); a test: two
      movers with different snippets both appear
- [x] T50 | Unique normalized move matching and language rewrapping verified through proof | 0b6629b2a966d54a570e3b42655eb5f33d5fd6d9 | Find
      a move's snippet at the origin by its words, then rewrap the remainder
      with the language's comment markers (review 04:1, 01:3)
        > 2026-09-30 Evidence and checks: docs/reviews/2026-09-30-r4.md, move tasks
- [x] T51 | FINISHED -- a move's origin is set by Fragment.cut; no rewrap | 862cb59d | Fix
      `Comment.without_once`, which rewraps the text a move leaves at its origin
- [x] T52 | A mover's withdraw at one end of an agreed move is refused | 16ed0cbf | Fix
      desk/evaluate/passes.py:375 so a mover's withdraw at one end of an agreed
      move leaves the sentence at one end
        > 2026-11-22 Check (M1): probe_half_move.py leaves the sentence at b2 alone
        > 2026-11-22 M1: where the guard goes needs Roy's ruling
- [x] T53 | A withdrawn mover is no longer owed the placement | e4c1f41c | Stop
      desk/evaluate/move.py:173 owing a withdrawn mover the placement question,
      which a second withdraw refuses
        > 2026-11-22 Check (M46): a second withdraw is not refused with a false message
- [ ] T54 | Fix desk/marks/table.py:89 unwrapping a move snippet that opens with
      a quoted word as a string literal
        > 2026-11-22 Check (M76): moving '"fast" is the default.' empties the origin
- [ ] T55 | Fit a moved paragraph's text to its destination
        > 2026-11-23 Unfitted: module-relative paths, indentation, antecedents
        > 2026-11-23 e.g. proof.mark.read_mark read from desk.marks; see-the-header
- [x] T56 | pages an earlier docket wrote are gathered at stage open | a6b560752b05a1eeb4762c657e8433ad58de9e75 | Re-gather
      the files that received moved text in 4a before 4c
        > 2026-11-23 Missed 2026-11-23: differences.py, desk/marks/__init__.py
- [x] T57 | End rulings restoring pre-move text refused; 5948 tests pass | 1d6e3ed6aaa3749123825c8dc614b520d86ca2d4 | Refuse
      a `taken_in original` at one end of an agreed move
        > 2026-11-23 Broken review 2026-11-23: a chief can split an agreed move; #283
        > 2026-11-23 Found by 4A ranking; multi-role stages, reachable at 6a81c7b0
        > 2026-11-23 Also reachable from a role-agreed move whose arrival only it read
- [ ] T58 | Set a move whose destination is a place in a non-code document
- [ ] T59 | Carry decided origin plus destination texts directly on MoveMark
        > 2026-12-25 Context: chief_copy._marks_for_move synthesizes Drop/Patch marks
