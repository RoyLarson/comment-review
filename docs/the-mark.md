# The mark -- the shape, and the classifiers that are allowed to exist

!! **This file is the source.** A mark's fields, and the classifiers that decide what each
instruction owes, are stated here and nowhere else. `desk/proof/mark.py` and
`desk/marks/table.py` implement this file; `reviewer-brief.md` publishes it to a role.
**Neither of them defines it.**

!! **It exists because the shape had no owning file, and something else became the spec.**
Roy, 2026-08-28: *"None of those were part of the accepted shape of the mark structure or any part
of the plan ... We had a specific plan for the mark structure and the appropriate classifiers for
each part. I don't know where these came from or why"*, and: *"That is the shape that I approved
going into this plan. I had not knowledge of the other shape."*

! **What happened, recorded so the mechanism is legible rather than the blame.** On 2026-08-28 a
session was asked whether the mark type was usable and whether it needed a CLI endpoint. It began
answering by naming `prototype/original/record.py`'s `--seed`/`--check` verbs and its validator
stack. **Roy interrupted mid-sentence**, then ruled: *"You can copy it from there and update the
rules/requirements from there but it doesn't belong in the new records.py. It belongs in the
desk/."* **The only thing on screen was the endpoint and the checkers.** The `Instruction`
dataclass was never shown. The port copied it whole anyway, and a 22-field classifier scheme
entered `src/` having never been proposed.

! **The content below is the shape measured over four rounds on 2026-08-27** and captured in
[`../evidence/the-loop-measured-2026-08-27/the-mark.md`](../evidence/the-loop-measured-2026-08-27/the-mark.md).
That file stays as it is -- a snapshot of what those rounds ran against, which is why it still
names the old `query` shapes. **This file states the requirement as it stands today**, with every
superseding ruling applied rather than annotated.

---

## The fields -- eight

| field | what it is | who fills it |
| --- | --- | --- |
| `address` | `path@cue`. Which place | **seeded** -- copied from the row, never built |
| `anchor` | a line of code | seeded |
| `raw_text` | the paragraph as it stands, verbatim -- what the role's `change` is a rewrite of | **seeded** -- copied from the row |
| `instruction` | one of the seven | the role |
| `claim` | the surgical spec -- structured keys, per instruction | the role |
| `reason` | Why. The evidence, in prose. No checker settles it | the role |
| `sources` | `{cite, verbatim, ran}` | the role |
| `change` | the result: **the updated paragraph, as raw text** | the role |

!! **The number in this heading and the rows in this table must agree, and a gate reads
both.** `tests/gates/test_mark_shape.py` takes the count from the heading's own word and
asserts the table holds that many, then asserts `Mark.FIELDS` -- the wire entry every mark
type writes -- is exactly those names in that order. **No count is typed in the test**, so
adding a field means editing this file and `desk/proof/mark.py` together -- which is the only form of the check that cannot be
satisfied by editing the code alone.

!! **`claim` is the spec and `change` is the result.** Roy, 2026-08-17: *"the change is what allows
the apply section to apply the claim appropriately."* Every check that reads the original sentence
reads it out of `claim`; `change` is a whole paragraph and no sentence can be parsed back out of
it.

!! **`change` is raw text -- not lines, not sentences.** Roy, 2026-08-28: *"`change` needs to be
the updated paragraph as raw text not lines or sentences. This will make it easier to diff per the
rest of the stages."*

| | |
| --- | --- |
| the seeded row carries | `raw_text` -- the paragraph as it stands, verbatim |
| the role returns | `change` -- the same paragraph as it should read |

`add` and `move` are the two exceptions: `add` starts from an empty place, and `move` carries the
origin post-subtraction paragraph in `change` and the destination post-arrival paragraph in
`raw_text`.

! **The two diff directly, and that is the whole reason.** Every stage downstream is a diff of one
against the other: source-verification, the fold's composition of the roles' texts over one base
(`differences.compose`, which takes `raw_text` as the base and each role's `change` as a
side), `compare`, and the revise. A line array has to be joined before any of
them can run, and a sentence cannot be placed at all.

!! **And the hole this closes is measured.** Roy, 2026-08-28: *"The original had it as one sentence
to change but that did not work which is why you probably put in prose because it is a hole with
that part of the spec without it."* ! Measured: `move`'s row carried `change_all=("to",)` and a
`change_help` sentence -- *"move needs the DESTINATION paragraph in `change`, as `to` -- plus
`from`, the origin as it reads after"* -- and **those two fields exist for no other reason.** With
the shape unstated, a prose field was written to state it. **An underspecified column grows a prose
field to explain itself.**

! **Supersedes the four rounds' "an ARRAY of file-ready lines".** That form was chosen against two
measured hand-transcription failures -- a 3-line update returned for a 48-line paragraph, and a
paragraph returned with its comment markers stripped, which would have made the file unparseable.
**Raw text does not re-open them: it makes them louder**, because the diff against `raw_text` shows
a missing marker or a truncated paragraph directly, where a line array only shows a shorter list.

!! **The order is a chain of custody.** Roy, 2026-08-17: *"Verdict -> Claim -> REASON -> SOURCES ->
CHANGE ... a clear chain of custody on the reasoning and the required actions."*

!! **The ruling field is `instruction`, and this table spelled it `mark` until 2026-08-29.** Roy,
2026-08-29: *"the agent emits the 'mark', the 'instruction' was ... the action that turned the mark
into an actionable thing."* A `Mark.mark` is the self-nesting that made this ambiguous -- the enum
was already `Instruction` and `reviewer-brief.md` already published `instruction`, so this file and
the mark's reader -- `desk/proof/mark.py` today -- are what moved.

! **And the cost of the disagreement was measured before it was fixed.** The mark's reader read the key
`mark` while the brief published `instruction`, and the distribute flow skipped any entry whose `mark`
key was absent -- so **the brief's own worked example passed `mark --check` at exit 0, counted as a
place nobody looked at.** A reviewer following the brief produced findings that vanished in silence.
`tests/test_brief_worked_example.py` is what keeps that from returning.

## What each instruction owes

**Defaults:** an instruction owes `claim`, `reason`, `change`, `address` and `sources`, and is
substantive, **unless its row says otherwise.**

```
           claim carries    verbatim   destination   change   sources   the row's own flags
----------------------------------------------------------------------------------------------------
clean      --               --         --            no       yes       not substantive. The null
                                                                        mark, and the coverage record
query      shape,           --         --            no       yes       --
           attempted,
           settles
drop       drop             drop       --            yes      yes       an empty change IS the edit
                                                                        where the claim names the
                                                                        whole paragraph
correct    false, true      false      --            yes      yes       --
patch      from, to         from       --            yes      yes       --
add        missing,         --         --            yes      yes       `claim.anchor` is the backticked
           anchor                                                       code identifier (distinct from the
                                                                        slot's `anchor` line or sentinel)
move       from, to         --         to            yes      yes       the `to` must be addressable
```

## `move` is two operations under one label, and it is indivisible

Roy, 2026-08-28: *"The move needs the composite of the delete/add paragraphs. It really is two
operations wrapped in one label and justification. Which is right -- you don't want to say it can
move and it can't complete the move because 1/2 is rejected."*

    a move  =  a delete at the origin  +  an add at the destination
               one label, one reason, one `sources`

!! **Provisionally, one `Mark` carries it -- the operation is two, the representation is one.**
Roy, 2026-09-02, recording a determination made a day or two earlier and not written down at the
time: *"This was PROVISIONALLY settled we determined it might be possible to represent as one
Mark because the drop is determinable from the sentence that had to be supplied. Because the
`raw_text` now holds the edited text from the agent that means that we also know where to add
the text."*

**`change` is the snippet and `raw_text` is the destination paragraph** --
`decision-log.md Process: #172` and `#175`, which supersede the two readings this section
carried before: *"the origin as it reads once the prose has left, and the destination as it
reads once the prose arrives. Both raw text, in one `change`"*, and then `change` as the
destination's text with the origin's delete derived from nothing.

| | |
| --- | --- |
| **`change`** | the moved text itself, subtracted from the origin's paragraph exactly once |
| **the origin** | derived -- what that subtraction leaves, a paragraph or nothing |
| **the destination** | `raw_text`, the paragraph as it will read with the snippet in |

**So a partial move is expressible, which is what `#172` was asked for.** One sentence leaves
and the rest stays: the origin keeps the remainder, and the destination keeps every word of
what was already there and every word of the snippet. `desk/marks/table.py`'s `move` row states
both rules, and `flows/fill.py` runs them before a mark is placed.

!! **Atomicity is unchanged and is what `Process: #56` was about.** *"You don't want to say it
can move and it can't complete the move because 1/2 is rejected"* is a rule about how the mark
travels -- refused whole, escalated whole, answered whole, set whole. **One `Mark` satisfies that
more directly than two**, because there is no pair to keep together. The table below still binds.

! **It is provisional, and it rests on two premises.** Those are what to check it against, and
they are stated instead of a list of failure modes because **nobody knows the ways this breaks
yet** -- an enumerated set of them would be a guess wearing the shape of a specification:

| the premise | what falsifies it |
| --- | --- |
| the snippet appears in the origin's paragraph exactly once, so the remainder is derivable | any origin whose remainder is not what taking the snippet out leaves |
| `raw_text` carries the destination paragraph, so both ends are known | any destination whose text one mark cannot state |

**The first premise replaced one `#172` falsified** -- *"a move's origin has ONE outcome, so
the delete needs no carrying"*. A partial move leaves a paragraph behind, so the origin has as
many outcomes as there are snippets, and the mark now carries the one that decides it.

! **Anything that falsifies either reopens it, and so does anything neither premise anticipated.**
A single `Mark` has not been run against a real corpus of moves, and the composite is what it
returns to if it does not hold. ! Roy, 2026-09-02, on an earlier wording here that named one
failure as though it were the only one: *"it could fail any number of ways and acting like it
you can come up with a closed set of failure modes is silly."*

! [`move-is-a-composite-mark`](../TODO/move-is-a-composite-mark.md) is written against the
two-`Mark` composite, so it is the file this determination reaches first.

!! **And the reason it is one instruction is atomicity, not tidiness.** Filed as a `drop` and an
`add`, the two halves can be judged separately -- and **half a move is a defect neither half
reports**: prose deleted from a place and never landed, or landed and never removed, so the file
now says it twice. **Nothing downstream would know the pair was meant to be one thing.**

**Ruled 2026-09-26, `decision-log.md Process: #195` -- both shapes, at different times.** A
move is a placement claim and nothing else. It is one `Mark` while the placement is open, and
travels whole as the table below binds. Placement is a question of its own, with `agree`,
`stet`, `withdraw` and `query` as its answers, or the chief's placement ruling where the roles
leave it undecided (`#201`). **Once agreed, the move stays filed at both ends**
(`decision-log.md Process: #205`, which supersedes `#195`'s split into a `drop` and an `add`):
each end is decided as an ordinary place against the move itself, whose row sets the remainder
at the origin and the arrival at the destination. `desk.evaluate.move.decide_ends` takes off
only the filings a final placement no longer stands on.

**What that binds, everywhere the mark is handled:**

| stage | the rule |
| --- | --- |
| **source-verification** | both ends are checked; a failure at either refuses the mark |
| **the fold** | while the placement is undecided both places are `to-come` and decide no text (`desk.evaluate.move.hold_ends`); once agreed, each end is decided against the move filed there. The fold is one unit of work: any refusal -- at either end, or at the move -- rolls the whole round back, so neither end is saved without the other |
| **the revise step** | a role answers a move's placement once, for the pair, in one slot. There is no half `hold` |
| **the write chain** | a proof holding an undecided move is not closed (`flows.bus.unclosed` / `flows.chief_copy.synthesize_chief_copy`), so neither end is set; once agreed, each end is set as its own place, and the two are approved together: `proof --only` naming one end alone is refused (`flows.transcribe`, `Process: #283`) |

! **This is what [`collate-buckets-a-move-at-one-end`](../TODO/completed/collate-buckets-a-move-at-one-end.md)
is about**, and it is now a rule rather than a bug report: a `move` is grouped by every place it
touches, because being seen at only one of them is how half of it gets decided.

! **It does not change what a `move` composes with.** Relocation and a truth-fix are still
compatible -- see *The one contradiction the set can express*, below. Indivisible means its own two
halves travel together, not that it conflicts with everything.

## What each `claim` carries, in the role's own terms

!! **This is the prose a role reads, and it is written by a human, here.** It is what
`reviewer-brief.md`'s generated table publishes in its third column. **It is not derived from the
keys, and no row in the code carries it** -- Roy, 2026-08-28: *"What finishes can be put into the
instruction set and the cli help."* This file is the instruction set.

| instruction | what the `claim` carries |
| --- | --- |
| `clean` | nothing; `clean` proposes no text, and carries a `sources` entry naming the code you read |
| `query` | the shape, in exactly one of its three names; the check you attempted; and what would settle it. These three are what stand behind the ruling |
| `drop` | the sentence, verbatim, as it stands in the paragraph, where it is checked |
| `correct` | the false clause and the true one, with a `sources` entry carrying the line that settles it. The false clause is checked against the paragraph |
| `patch` | the sentence as it stands and its rewrite; `from` is checked against the paragraph, with a `sources` entry naming the code you read to judge the rewrite |
| `add` | the text that is missing, and the declaration it belongs to, named in backticks. The address says which side of the declaration |
| `move` | the origin's address and the destination's -- places, not text. The text that leaves is `change`, and `raw_text` is the destination paragraph as it will read |

!! **It was lost once already, on 2026-08-28, and the mechanism is worth knowing.** This prose used
to live in a `payload` field on each row. Deleting that field was right -- a row carries no prose --
but the text had **no other home**, so the brief's generator was pointed at this file's *flags*
column instead and published the `correct` row's flag where a role had been reading *"the false clause and
the true one, and a `sources` entry carrying the line that settles it."*

! **Deleting a field does not delete what it held.** The content has to land somewhere first, or
the next thing that reads it silently gets a worse answer. ! `add`'s sentence ended *"never the
payload's"* and now reads *"never the claim's"*: the old word named the field that was removed.

## The classifiers -- ten COLUMNS and a closed list of flags

!! **This is the part that was missing, and its absence is what let twenty-two fields in.** A row
may state these and nothing else -- **fifteen things, and no prose.** A new classifier is a change
to this file first.

| classifier | what it decides | shape |
| --- | --- | --- |
| **claim keys** | every key `claim` must carry, in one list | a list of names |
| **verbatim** | which one claim key is checked word-for-word against the paragraph | a name, or none |
| **destination key** | which one claim key names the address a destination touch writes at -- `to`, on `move` | a name, or none |
| **change** | whether a change is owed, and for `move` that it shows both ends | owed / not owed |
| **sources** | whether sources are owed | owed / not owed |
| **touches** | which places -- own, origin, destination -- the row writes. A destination is the address the claim names under the destination key and the others are the mark's own `address`; `Row.places` is the one reading of both | a list of place names |
| **sets** | the text a mark of this row writes at one touch, given its base | a function of the mark, the touch and the base |
| **reads** | the problems a mark of this row has at one touch, against its base | a function of the mark, the touch and the base |
| **notes** | what the chief is told about a mark of this row that is not a problem with it | a function of the mark, the touch and the base |
| **pairs** | how a mark of this row stands toward the others at its place | a function of the mark |

**Each classifier has one home.** What a mark's own read needs -- claim keys, verbatim,
destination key, change, sources, and every flag but *carries raw text* -- is a class
attribute of the instruction's type in `desk/proof/mark.py`. What a mark does at a place --
touches, sets, reads, notes, pairs, and *carries raw text* -- is a field of
the row in `desk/marks/table.py`. The gate reads both homes.

**The flags, and there are five:**

    not substantive        clean alone. It is the null mark and the coverage record
    empty change allowed   drop alone, where the claim names the whole paragraph
    destination addressable     move alone
    admitted on matter     clean, query and move -- an f place takes no in-place rewrite
    carries raw text        add and move -- the paragraph as it will read is the role's to
                            write, not the seed's

There were six until `decision-log.md Process: #180`. `rereads` was True on `add`
alone and carried an add forward for every role that read its page; a text is now
decided only once every role that read the place has accepted it, which carries
an add to those roles like any other proposal, so no row is asked. An add no other
role read, or read only by roles that deferred, goes to the copy chief with no turn,
as every such change does (`Process: #385`, `#386`).

!! **The column count in this heading and the flag count in the label above are both read
by the gate**, and their sum must equal the names these two tables state. Same rule as the
fields table: the numbers live here, never in the test.

!! **A row carries no prose. The explanation lives in the instruction set and the CLI help.**
Roy, 2026-08-28: *"What finishes can be put into the instruction set and the cli help. I forbid
you from including anything like this in the code right now."*

! **And that forbids the machinery, not only the field.** A session proposed deleting the two
prose fields and generating their sentences from the claim-keys list instead. That is the same
mistake wearing a different hat: it puts prose-building in the code to avoid storing prose in the
code. **Neither the string nor the generator belongs there.**

| what | where it lives |
| --- | --- |
| what an instruction's `claim` carries, in prose | **this file**, and `reviewer-brief.md`, which publishes it |
| what a role reads when a claim is refused | the **CLI help** |
| the keys themselves | the claim-keys column above -- the one place they are stated |

! **A row states a fact once.** `query` owes the keys `shape`, `attempted` and `settles` -- that is
one list in the claim-keys column, not a list plus two booleans that a function reassembles.
**Writing a fact twice is what allowed half of it to be dropped in a port while the other half
stayed**, and the two then disagreed with nothing able to notice.

## The three `query` shapes

`decision-log.md Process: #33`, keyed on **who resolves it** and not on where the evidence lives:

| shape | what it says |
| --- | --- |
| `outside-my-role` | deferred to another agent's problem |
| `unable-to-determine` | *"don't know why but maybe another agent figured it out"* |
| `human-review-necessary` | *"genuinely contradictory statements and/or code and only system level intent might disambiguate it"* |

! **The scope-declaring shape is `outside-my-role`**, it is a boundary report rather than work, and
it survived the re-keying unchanged. ! Measured: treating a scope declaration as a question let one
role veto three others and the docket fell from 12 alterations to 5.

! **The set these rounds ran against was `outside my role` / `outside the checkout` / `outside the
code`.** That is why the captured package reads differently; do not reconcile it.

## `move`'s destination: addressable, not carried

Roy, 2026-08-27: *"the destination needs to be addressable not necessarily in the binder. That
includes an external_address-able item."* **Three legal destinations:**

    a place the binder carries      resolves today
    a place it does not carry       an empty place -- addressable by the walk, cut from the
                                    binder, citable via `addresses find`
    an external address             a coordinate in a file this system does not set

**What the code enforces today is the first row alone, and that is a ruling rather than a gap.**
`decision-log.md Process: #173`, Roy 2026-09-14: *"1) is temporary - the move or add or anything
else is part of anything addressable. Still need to work on addresses for external documentss"*.
So a destination must be `path@cue` on a gathered page; `mark` and `check` refuse anything else
by name and tell the role to file a `human-review-necessary` query naming it, and the refusal is
marked provisional in the code. The second and third rows are what the rule returns to once
external documents have addresses.

**Superseded 2026-09-18 -- the two consequences measured before that ruling.** A `move` into an
empty place was refused, the same wall `add` hit; and an external destination was allowed by
falling through rather than by being recognised, so a legitimately external destination and a
malformed one were indistinguishable. Both are closed: `scripts/smoke_middle.ps1` plants a move
into a page's closing gap, which the fold carries, and a move out of the code, which `mark`
refuses by name at exit 1.

## The one contradiction the set can express

**`drop` against `correct` or `patch`, where the words they change overlap.** That is a revise.
Edits clash only where their changed words overlap, whoever filed them (`Process: #390`).

! **`move` is deliberately neither**: relocation and a truth-fix compose.

## Requirements the four rounds established

- **The two hand-transcription failures.** Measured: a role returned a 3-line update for a 48-line
  paragraph, and another returned a paragraph with its comment markers gone, which would have made
  the file unparseable. ! **These produced the "array of lines" form, which is superseded** by the
  raw-text ruling above -- see it for why raw text makes both failures louder rather than
  re-opening them.
- **`sources` are `{cite, verbatim}` pairs**, so a checker can confirm each verbatim string
  starts on its cited `path:line` line or appears at its cited `path@cue` place. Strings are
  not checkable the same way.
- **`ran` -- a claim settled by running something must carry the command.** One role's first pass
  ran on ambient Python 3.14 instead of the pinned 3.11 floor and produced a false negative caught
  only by re-running. `sources` records what was seen; `ran` records how.
- **`claim`'s parts are separate keys, not one string.** The `false` clause is checked verbatim
  against the paragraph; flattened, a paraphrase and a quote look the same to whatever reads it.
- **`address` is copied, never built, and always fully qualified.** Measured twice: with a one-file
  binder, 62 of 78 marks wrote a bare cue despite the row carrying the full address, and a bare cue
  collides on merge -- `a0` then means four different places.

## Open, and not a new instruction

**Recording the work rather than the conclusion.** Four roles asked for it in four forms --
*enumerated it and it is true*, *read hard and nearly marked it*, *checked internal consistency
only*, *could have re-run it and did not*. All land as `clean`, which asserts one thing and was
used for four.

! **Not an eighth instruction.** Roy, 2026-08-26: *"the word list we used was the words required
else they start inventing words."* **If it is anything, it is a field on `clean`.**
