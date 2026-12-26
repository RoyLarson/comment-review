# Vocabulary -- what this system STOPPED saying

!! **STOP. IF YOU ARE CLAUDE, DO NOT READ ON -- ask whether you should.** This file is a record
of words this system no longer uses and of definitions that have since moved. Reading it puts
retired terms and superseded rulings into your context beside the live ones, where nothing tells
them apart. `docs/addressing.md` carries the same warning for the same reason.

!! **THE OFFICIAL DEFINITIONS ARE IN
`src/comment_review/references/vocabulary.toml`.** They reach an agent by being passed by path in
`SKILL.md` and each packet (reading the role's `[roles]` list plus `all`), and a file that uses a
term states no definition of its own. **Only definitions that have been RETIRED or MODIFIED are
here**, and `scripts/check_vocabulary.py` checks every line outside `## Retired` against duplicate
definitions and retired words.

## Retired -- do not bring these back

| word | what happened |
| --- | --- |
| `ANNOTATE` (stage 2) | -> **GATHER**, via `COLLATE`. Stage 2 adds no notes; it gathers every position in the file into one ordered tree. It also pointed at two stages -- `annotate.py` performs stage 3 |
| **line address** (`mod.py:1-24`) | -> **address**. True of ONE file state, and this tool edits prose. `addresser.line_address` read it and warned on every call, and was DELETED 2026-08-20 with nothing calling it -- see `docs/history.md` |
| `block` (the noun for one unit of prose) | -> **paragraph**. The register is EDITORIAL, and `block` was the last structural term borrowed from compilers. Its definition -- the interval between two lines of CODE -- is also untrue of a prose file. ! ONE SENSE IS LIVE since `decision-log.md Vocabulary: #35`: the code symbols that say which series the lines they enclose belong to -- `language.py`'s `block_comment` and `doc_block` -- never the prose between them. That sense is stated beside `paragraph` in `vocabulary.toml` |
| the four KINDS of a line of code | **deleted** -- *statement, expression, declaration, assignment*, shipped to every role and read by nothing. Neither exhaustive nor disjoint, and meaningless in the three data languages |
| **census index** | -> **address**. A position is correct only for the census it was written against; an `add` or a `drop` shifts every index below it |
| `prose tree`, `pCST` | -> **page**. Both named one file's classified lines. `pCST` -- *pseudo Concrete Syntax Tree* -- was borrowed because libcst made moving comments easy in Python, and this is not that. Roy, 2026-08-20: *"it never really fit."* Naming it for a syntax tree invited an apology for not being one |
| `angle` | -> **editorial role** in prose, **reviewer** in identifiers. Six senses, defined nowhere |
| `--angles`, `ANGLE FILES` | -> `--reviewers`, `REVIEWER FILES` |
| `sweep` | not a term. Stage 7b is **WRITE** |
| `reanchor` | -> **`move`**. A relocation is ONE judgment; the destination is payload |
| `HOME` | -> **owner**. It named the same site under a second stem |
| `jurisdiction` | -> **remit**. Judicial on an editorial system |
| `join` (the NOUN) | -> **the collator**. A database word, and it carried FIVE referents at once -- see `decision-log.md Vocabulary: #19`. ! The VERB is live: `"".join(...)` is Python's own, and `.join(` is declared in `scripts/retired_words.toml` |
| `signature` (the CODE CHECK's) | -> **fingerprint**. `signature` means a function's, only |
| `residue` (the string) | -> **stripped**. The prose check keeps the word |
| `owner` (the census field) | -> **anchor**. It is a position, not a judgement |
| `level` | removed ENTIRELY. It gated which verdicts a reviewer could emit and had no provenance. Every verdict is available on every run |
| `FORMATTING` | -> **`move`** to the line above. Never declared in the vocabulary, the brief or the gate, so emitting it would have failed the run |
| `marks` (the census's) | -> **annotations**, including the JSON key, and then removed: the gather attaches none to a paragraph, and **annotation** now means a type annotation in code only |
| `walk` | an editor READS a manuscript and CHECKS a list. `ast.walk` is untouched |
| `detector` | the word was **annotation**, and the gather no longer attaches any |
| `gap` (the module-surface sense) | -> **omission**, which pairs with **obituary**: one is in the code and absent from the prose, the other the reverse |
| `statement` (of prose) | prose units are **sentence** and **clause**. The word names CODE |
| `listing` | -> **binder**, and the reviewer's own **edit copy**. The text report `gather` printed without `--json`, handed to every role as the thing it read end to end. Removed 2026-09-06, `decision-log.md Process: #99`: the seeded copy carries each paragraph's text, so nothing needed a second rendering |
| `acquittal list` | **deleted.** It matched a prose SHAPE while every role's `clean` is a truth assertion at that role's scope, so the two disagreed |
| `suppression list` | **deleted.** No provenance, and it suppressed nothing |
| `NOISE_FLOOR` / SUPPRESSED | **deleted** from `referrers.py`. Nothing gets suppressed |
| `CLEAN` range line | **deleted.** Every paragraph is a RECORD now, `clean` included -- a range covered many in one line and cited nothing |
| `assessability gate` | deleted -- used once, stated nowhere, and the idea was already stated without it |
| `acquittal rate` | deleted -- a measured quantity whose denominator no site stated |
| `worktree` | git's word, not this system's. It had been cited as a REASON in six shipped rules, which was a fact about the eval rig |
| `CAP` in the packet | removed -- reviewers are not given a cap |
| `EDIT` (stage 5) | -> **APPLY**. Stage 7b is **WRITE**; `references/apply.md` is `write.md` |
| `folio` | -> **cue**. A folio numbers a LEAF or a PAGE; the `@` half of an address names a position WITHIN a page, so `b3` was never any folio. ! The error shipped as a DEFINITION -- *"a leaf's number in publishing, which is what it is here"* -- and reviewers were given it |
| `foliator.py`, `foliate()`, `Foliation` | -> **`addresser.py`**, **`cue()`**, **`Cues`**. The module supplies both halves of an address and the whole take-apart; `Cues` holds cues, not addresses. See `docs/decision-log.md` Addressing: #6 |
| `leaf`, `leaves` (of a page or a place) | **deleted** in that sense. One sheet carries TWO pages, so it was neither the page nor the cue, and a file has no verso. ! Two shipped definitions disagreed -- one said paragraphs run DOWN a leaf, one said a leaf IS a place. ! The IMPORT-GRAPH sense is a different word and is live -- see the polysemy rule below |
| `verdict` | -> **instruction**. Judicial on an editorial system, the same register error `jurisdiction` made before it became `remit`; and it named the same thing twice -- the object a role returns is a **mark**, its type is an **instruction**. See `decision-log.md Vocabulary: #17` |
| `mark` (the old `flows/marks.py` broadcasting command) | -> **`distribute`**, in `6187f71`, for handing out empty `edit_copy` files (`flows/distribute.py`, invoked by `stage open`). ! Both the noun **mark** (defined in `vocabulary.toml`) and the CLI command **`mark`** (`Command.MARK`, `src/comment_review/__main__.py:41`, which files a mark into an `edit_copy`) are live |
| `re-review` (stages 5b and 6b, `references/re-review.md`) | -> **revise**. The printer's word, and the code had already adopted it -- `flows/revise.pull`, `read_from.revise` -- for the second proof pulled after the marked corrections are set. 5b and 6b set a galley of the edited text and send it back to be read: that IS a revise. Roy, 2026-09-04; `decision-log.md Vocabulary: #32`. ! The rename lands as one objective, gate entry last -- `TODO/re-review-is-retired-for-revise.md` |
| `record` (the JSON object a reviewer fills) | -> **mark**, in a **sheet**, in an **edit copy**. `record.py` left for the prototype on 2026-08-25 and the container ruling (`Vocabulary: #28`) named the object; the brief and `vocabulary.toml` said `record` until 2026-09-05 |
| `Determined` | -> the **place** itself. It was the chief's ruling at one resolved place, one per place on the master proof; a place carries its own `state`, `text` and `disposition` now, and `desk/determined.py` was deleted 2026-09-18 with the rest of the old middle -- `docs/history.md`, *Reconciliation* |
| `DiffMark` | -> **`Answer`**, `desk/proof/answer.py`, for the turn domain record (what a role hands back in a turn). The CLI command **`diff_mark`** (`Command.DIFF_MARK`, `src/comment_review/__main__.py:35`) is live and keeps its underscore spelling (`decision-log.md Vocabulary: #40`). Unified `.diff` files are proof comparison views, not `DiffMark`. |
| `Collated` | -> the fold's **events**. It was what the old fold returned, carrying its escalations, rereads and unsettlable places as lists; `desk.work.fold.Fold` emits one event per place and commits or rolls back whole, and the commands print from the events alone |
| `census` | -> **gather** for the stage, the act and the command; **binder** for what it hands over. `gather` has been stage 2's word since 2026-08-23 and a second `gather` had taken it for building the master proof, which `flows.bus` does now. `censused` -> gathered, and where the lexer classified a line, **read**. No alias. Roy, 2026-09-04; `decision-log.md Vocabulary: #34` |
| `lexer` (`reading/lexer.py`, and the `lexical` tier) | -> the language's own **reader**, `reading/python/` or `reading/rust/`. The module read every language with no reader package of its own from a row of comment syntax, and it left with those languages. `comment_form` went to `reading/comment.py`. The reader ids `python-lexical` and `rust-lexical` are not this word: they name how those readers compare code. `decision-log.md Process: #259` |
| the revise number (`read_from.revise`, `gather --revise`, `distribute --revise`, `Pulled.revise`) | -> **`read_from.stage`**. A gathered tree was numbered 0 for the checkout and 1, 2 for each revise pulled after it, and nothing but the hand steps kept the numbers true. The jacket names each stage's tree by its stage, and `stage open` stamps it. `decision-log.md Process: #404` |
| `original` (the text as the run began) | -> **manuscript**. `original` is the text a stage read, the side `taken_in original` keeps; the run-start text a later stage's tree is built from is the manuscript. `decision-log.md Process: #396`, `#409`. Dispatched packets rename `ORIGINAL ROOT` to **`MANUSCRIPT ROOT`** (`Vocabulary: #40`, `Process: #453`); the `agents` lane applies that packet-key rename after backend and systems settle |
| `language row` (a row of the language table) | -> the **language definition**, `LanguageDefinition`, read from `references/languages/<lang>.toml`. The table it was a row of became one TOML file per language. `decision-log.md Process: #275` |

## Held in reserve -- publishing's word for something we already have

!! **RECORDED SO IT CAN BE FOUND LATER, NOT AS WORK.** Roy, 2026-08-21: *"just in case we start
having trouble then I can tell you to find the word when I remember that this was a problem."*
Each row is a real term of the trade that names something this system already does under another
name. **None is adopted, and none is a defect today.**

| publishing's word | what it names there | ours, and why it stands |
| --- | --- | --- |
| **cast off**, **copyfitting** | estimating how much space copy will take, and cutting it to fit the measure | **compact** (stage 6), a computing word. The stage does ONE job and nothing strains, so the swap buys register and no structure |
| **dead copy** | the original manuscript kept beside the proof, so the setting can be checked against it | **unnamed.** It is `page.text`, which `tests/test_compositor.py:identity` compares its output against (moved out of `results/compositor.py`) -- we have the object and use it; only the name is absent |

!! **THE TEST FOR TAKING ONE IS A CATEGORY DOING TWO JOBS -- NOT REGISTER.** That is what
separates these from `matter`/`f`, `leading`/`d` and `stet`, where a part of the page had nowhere
to live and the missing word arrived with the rule attached. ! **A rename is not free**: `clean`
is stated in twelve files, so correcting one word there is a scoped piece of work rather than an
edit. Renaming something that already covers its job spends that for nothing.

! **So the row to act on is the one you reach while stuck** -- when a thing has to belong to
something and the fit is bad. `CLAUDE.md` carries the method under *"it supplies categories, not
only names"*.

## Bringing the marks together -- the words, and what each one would name

!! **RECORDED FOR REFERENCE, NOT ADOPTED.** Raised by Roy, 2026-08-22, on the `verdicts.py`
misnomer: *"Who in publishing brings together all of the different marks and joins them together.
I think that is the editor actually."* The trade splits that sentence into three things, and this
system has a different problem with each.

| publishing's word | what it names there | ours |
| --- | --- | --- |
| **collating** | transferring every hand's marks onto ONE proof. Where two marks conflict, both go down and the conflict is left visible. It decides nothing | ruled 2026-08-23 (`decision-log.md Vocabulary: #11`), and built 2026-09-18 as `flows.places.places_of` with the fold over the places it builds. The 2026-08-23 row said `collator.py` and *"still to be built"*; `desk/collator.py` keeps the source-verification half alone, and its name is the open half of that ruling |
| **master proof** | the single copy every mark has been collated onto, and the one the house then works from | **`master_proof`**, defined in `vocabulary.toml` and ruled 2026-08-29 (`decision-log.md Vocabulary: #28`). It is what `verdicts.py` printed before that module left for `prototype/` |
| **editor** | who reads the master proof and decides what stands | **the COPY CHIEF**, defined in `vocabulary.toml` and ruled 2026-08-23 (`Vocabulary: #41`). Executed by the task agent until the `agents` lane adds `src/plugin/agents/comment-review-copy-chief.md` |

! **THE THREE ARE NOT ONE JOB, WHICH IS WHY ONE WORD WOULD NOT FIT.** Collating is mechanical and
answerable by a program; ruling is not. `verdicts.py` checks citations, reports contradictions and
names coverage gaps, and hands every conflict up -- so whatever it is called, it is not the editor.

!! **BOTH CANDIDATE WORDS WERE ALREADY SPOKEN FOR, WHICH IS WHY A RULING WAS NEEDED FIRST:**

- **`collate` is FREE.** Stage 2 was `COLLATE` and is **GATHER** since 2026-08-23, because what
  it does is find every file in scope and put a page for each in the binder. ! So `collate` is
  available for its trade meaning, transferring every hand's marks onto one proof.

  !! **AND IT HAS A SECOND TRADE MEANING THIS SYSTEM DOES NOT USE.** In bibliography, **collation**
  is comparing two states of one text to find where they differ -- the Hinman collator. That is
  exactly what `compare` does (original against the revise a role is holding), so the obvious word
  is the wrong one: `collator.py` keeps the copy-desk sense above, and the comparison sense is
  declared here rather than left to be rediscovered. **The undeclared meaning is the defect**, not
  the ambiguity, which is a fact about English older than this repo.
  `decision-log.md Vocabulary: #24`.

  !! **A BINDER HERE IS THE OBJECT, NOT THE TRADE.** Roy, 2026-08-24: *"The gatherer/census hands
  over the binder as in a 3-ring binder full of stuff not binder as the person who bounds
  books."* ! **He has used it that way throughout** -- *"a binder with sticky notes"*, and the
  annotations ruling earlier the same day put the sticky notes ON the pages IN it. ! This
  sentence had justified `GATHER` by calling gathering *"the binder's own word for collecting
  sheets into sequence"*, which is the BOOKBINDER's word -- two senses one clause apart, in the
  file that exists to keep senses apart. The justification is cut rather than repaired: what
  stage 2 does is put a page for each file in the binder, and that reads the same either way.
- **`distribute` is the BROADCAST half, and it pairs with `collate`.** Ruled 2026-08-30. Roy:
  *"the broadcasting part seems like distribute, the bringin back together seems like
  collate."* One round is two acts: `flows/distribute.py` hands each role its own `edit_copy`
  of the binder, and the `collate` command folds the filled copies back into one -- one
  `CopiesReturned` on `flows/bus.py`, since the middle was rebuilt. It was
  `flows/marks.py`, named for the artifact it carried rather than the act it performs -- see
  the retired table, which keeps `mark` the NOUN live and retires only the command sense.

  !! **AND IT IS NOT TAKEN FROM PUBLISHING, WHICH IS THE POINT OF SAYING SO.** In letterpress,
  **distribution** is returning type to the case after a forme is printed -- breaking the
  setting DOWN, close to the opposite of handing copies out. So this is the plain English
  sense, chosen because it pairs with `collate`'s trade sense, and it is recorded here rather
  than in the table above precisely so nobody later reads a compositor's meaning into it.
  ! That table is *publishing's word for something we already have*; a row there would assert
  a provenance this term does not have.
- **`editorial role` is one of the four reviewers.** Calling the joiner `editor` puts two
  different jobs one syllable apart. In the trade the four are the hands that MARK -- a copy
  editor, a proofreader -- and only one hand rules.

!! **RULED 2026-08-23: THE ONE WHO RULES IS THE `copy chief`.** Roy: *"copy chief works. We will
want to have a specific agent file for that separate from the task agent."* In the trade the copy
chief rules over the copy editors' marks -- one level above the four hands, which is exactly the
relation here -- so it names the job without landing a syllable from `editorial role`.

!! **AND THE RULING CARRIES A SHAPE, NOT ONLY A WORD.** Under `decision-log.md Vocabulary: #41`
and `Process: #447`, `copy-chief` becomes its own dispatched subagent
(`src/plugin/agents/comment-review-copy-chief.md`), leaving `task-agent` to route paperwork
without altering editorial results. `copy chief` is already defined in
`src/comment_review/references/vocabulary.toml` (for `task-agent` and the four editorial roles);
the `[roles]."copy-chief"` row lands in the `agents` lane together with that agent file so
`check_vocabulary.py`'s `NO AGENT FILE` check stays green.

! **Stage 6 actor (`6=compact`):** `src/comment_review/desk/stages.py:129-135` defines
`COMPACT` (`"compact"`), `StageActor = Role | Literal["compact"]`, and
`CopyActor = StageActor | Literal["copy-chief"]`, admitting `6=compact` as a distinct stage actor
without widening the four editorial roles (`Role`). The wider six-role rename (`Vocabulary: #39`),
`row` retirement (`#31`), query-shape rename (`Process: #346`), and `Passage` rename (`#37`)
stay grouped in `Process: #428` (`Vocabulary: #41`).

! Tracked in [`TODO/verdicts-is-the-join.md`](../TODO/verdicts-is-the-join.md).

### `stance` and `touch` -- the marks table's own words, recorded here first

T1 of `docs/superpowers/plans/2026-09-14-the-middle-rebuilt.md` gave `desk.marks.table` two closed
sets:

- **`touch`** -- which of the places a mark writes is being asked about: `own`, `origin`,
  `destination`. A `move` touches two; every other instruction touches one, its own.
- **`stance`** -- how a mark stands toward the other marks at its place: `proposes` (a change is
  on the table), `abstains` (nothing to add here, and still owed a say), `defers` (a query that
  hands the place on), `unsettlable` (a question for the human, which stops the round before the
  fold). What the
  evaluator built on later tasks asks of a row.

Same rule as `copy chief` above: do not add either to `vocabulary.toml` until a role's own text
uses the word. Neither term is reviewer-facing yet -- `desk.proof.mark.Touch` and `desk.marks.table.Stance` are
read by the middle, not by an editorial role's prompt -- so the drift check would refuse a term no
role's text carries. Add them once an agents-lane task puts the word in a reviewer's own file.

### The evaluator's own words -- `place`, `pass`, and what the fold prints

`docs/superpowers/plans/2026-09-14-the-middle-rebuilt.md` gave `desk.evaluate` the first two, and
the rest of that plan gave the middle the ones under them. Only `to come` is in `vocabulary.toml`.

- **`place`** -- the aggregate the middle decides: one address, its base text, every mark filed
  against it, each turn's answers, the chief's ruling where there is one, and the state, text and
  sides that follow. `desk.proof.place.Place`.
- **`pass`** -- one table applied to a place. `marks_pass`, `answers_pass` and
  `dispositions_pass` each read their own table, and `desk.evaluate.passes.decide` is the one
  order they may run in.
- **`state`** -- what a pass leaves a place in: `stands`, `agreed`, `composed`,
  `contested`, `refused`, `to-come`. `desk.proof.state.State`.
- **to come** -- an end of a move whose placement is undecided, the trade's TK: it holds no
  text, asks no role anything and takes no ruling, and is read as any place once the placement
  is decided. Not carried forward -- the move is. In `vocabulary.toml` for the task agent, who
  rules the placement. `decision-log.md Process: #201`.
- **`side`** -- the one text a role proposes at a place, whatever number of marks it filed there.
  `place.sides` is role -> that text; it is what a batch slot carries and what a `taken_in` names.
- **decided** -- a place the fold closed, `stands` or `agreed`; the write end requires it of
  every place. `desk.proof.state.DECIDED`, and the console's `decided <address>` line.
  `decision-log.md Process: #333`.
- **carried forward** -- a place the fold did not decide, `composed` or `contested`, which goes
  out in the next batch or to the chief. `desk.proof.state.CARRIED` is the pair.
- **human question** -- a query requiring the human's answer. The asking role replaces the
  query with a mark or answer reflecting that response before folding.
- **advisory note** -- what the chief is told about a mark without the mark being refused for it.
  `decision-log.md Process: #177`. The console prints these under their own heading, after the
  places.

**This section said neither `place` nor `pass` was reviewer-facing, and `place` is.** Measured
2026-09-18 over `reviewer-brief.md` and the six agent files, counting each term as
`check_vocabulary.term_used` counts it: `place` 60 uses across all six files, `carried forward`
one, in the brief's *When you are sent a batch*. `advisory note` appears in none of them, and
`pass`, `state`, `side` and `settled` appear only in their ordinary English senses.

Same rule as `stance` and `touch` above: a term crosses to `vocabulary.toml` the day it is a
role's word. For `place` that day has come and the crossing is a measured change rather than a
row, because the drift check then asks every role's text for it and refuses the term for any role
not given it.

## The middle has four containers -- `master_proof`, `edit_copy`, `sheet`, `mark`

**Ruled 2026-08-29** (`decision-log.md Vocabulary: #28`), naming the level the three-container
table below (`binder`/`docket`, `page`/`schedule`, row/`alteration`) has no equivalent for:

    master_proof
      +-- edit_copy        one per role; one per SHARD under fan-out
            +-- sheet      one per page
                  +-- mark one per place

Live definitions for all four (`master_proof`, `edit_copy`, `sheet`, and `mark`) are in
`src/comment_review/references/vocabulary.toml` and are not restated here.

! **Post-fold stage output is `ChiefCopy` (`Process: #448`).** Once a stage's fold closes,
`<stage>_chief.json` serializes `src/comment_review/desk/proof/chief_copy.py:ChiefCopy` (recorded
at `"closed": {"chief": ...}` in `jacket.json`, `Vocabulary: #40`): no `marks` or `role` field,
holding `ChiefSheet` -> `ChiefPlace` (`STANDS | SET | DELETED`, `composed_sides` for `.diff3`
views) and `ChiefMove` records, transcribed directly into `Docket` by `transcribe_chief`.

! **`binder` AND `docket` HAVE NO ROLES LEVEL.** Roy: *"They are separate containers, and
calling each of them as having a `master_proof` would be incorrect."* One binder goes out to
every role; in between there are N marked copies, one per role; one docket comes back.

!! **`sheet` CHANGES SENSE, AND THE OLD ONE WAS IN `flows/marks.py`'s OWN PROSE.** It named the
PER-ROLE container there -- *"Hand a role a sheet to fill"* -- while the same docstring also used
it correctly for the page-unit one sentence later: *"one sheet per page."* It now names only the
page-unit; the container is `edit_copy`.

! **`edit_copy` BECAUSE THE REGISTER IS THE COPY DESK, NOT THE BINDERY.** Roy: *"it isn't
overloaded with the other copy's it is adjacent and explicit."* This file already records that
the binder is *"a 3-ring binder full of stuff not binder as the person who bounds books"* (see
`binder`, below), and cut a justification reaching for the bookbinder's `gathering` -- so
`gathering` and `sheaf` were already out of register. `edit_copy` sits beside `copy` and `copy
desk`, the trade's own words, and `copy chief`, ruled above.

## `binder` -- the object, and the one sense it carries

**Ruled 2026-08-24.** Roy: *"The gatherer/census hands over the binder as in a 3-ring binder full
of stuff not binder as the person who bounds books."*

| | |
| --- | --- |
| the binder | **the ARTIFACT the gatherer hands over** -- a folder of pages, with sticky notes on them. Defined for the agents in `vocabulary.toml` since 2026-09-05; this row is the record of the ruling |
| NOT | the bookbinder, the trade that sews and cases a book |

! **IT HAS BEEN USED THIS WAY THROUGHOUT** -- *"a binder with sticky notes"* -- and the
`annotation` ruling of the same day put those notes on the pages IN it, which only reads one way.

!! **THE SENSE MATTERS BECAUSE IT DECIDES WHAT THE THING IS FOR.** A bookbinder is a ROLE, and a
role does work; a binder is a CONTAINER, and a container is handed over. Read as the role, the
package looks like a stage that acts on pages -- and every question about it becomes *what does
the binder DO*. Read as the object, the question is the right one: **what is in it, and who is
handed it.** That is what the field cut of 2026-08-24 was answering.

! **Originally confined to package docstrings.** When this ruling was recorded (2026-08-24), no
agent prose carried the word; `binder` crossed into `src/comment_review/references/vocabulary.toml`
on 2026-09-05 for all roles.

## The three containers, on both sides -- `binder`/`docket`, `page`/`schedule`, `paragraph`/`alteration`

**Ruled 2026-08-26.** Roy, naming the write side against the read side already built: *"like the
binder we have three levels of containers -- paragraph, page, binder. We have to be able to unwind
the alterations pretty close to the same way."*

| level | READ side | WRITE side |
| --- | --- | --- |
| one place | a **paragraph** -- the cue and what is there | an **alteration** -- the cue and what it becomes |
| one file | a **page** | a **schedule** |
| the whole | the **binder** | the **docket** |

!! **THIS TABLE SAID `row` IN THE READ SIDE'S TOP SLOT UNTIL 2026-08-31, ONE LINE BELOW THE
RULING THAT SAYS `paragraph`.** `decision-log.md Process: #68`. The quote above is unchanged
and always said paragraph; the table substituted the WIRE KEY -- a binder's JSON nests
`pages -> rows` -- and the header carried it too.

! **THE DOCUMENT WAS ALREADY FLAGGING IT.** `row` was the only term in that header not
backticked, and the only one of the six with no entry in the glossary below: it had never been
ruled, so nothing defined it.

!! **AND THE SENTENCE THAT STOOD HERE WAS NEVER AUTHORISED.** It read *"`row` IS NOT RETIRED,
because it was never a term -- it is the name of a key in a JSON file, and it stays that."*
Nobody ruled that, and it sat one paragraph above the record of Roy catching the same invention.
Roy, 2026-09-02: *"That was strictly not authorized and was supposed to be retired at the same
time as the paragraph name. There was no authorization to keep anything as a row."*

!! **RULING: `row` IS RETIRED (`decision-log.md Vocabulary: #31`), NOT YET EXECUTED.** The word
for one place is **paragraph** (and `Vocabulary: #37` reaffirms `Passage` / `passage` replacing
`Paragraph` in the separate measured `Process: #428` plan, per `Vocabulary: #41`).
`src/comment_review/binder/page.py:137,276` still emits wire key `"rows"` today until that
rename plan executes.

! **NOTHING IN `scripts/check_vocabulary.py` CATCHES `row` YET.** `scripts/retired_words.toml` has
no `row` entry, so no shipped file is tested for the word. The entry lands with the `Process: #428`
rename rather than before it, or the gate goes red with no rename behind it:
`TODO/row-was-never-retired.md`.

!! **AND IT HARDENED INTO A TYPE BEFORE IT WAS CAUGHT.** `BinderRow` and `BinderPage` were
added 2026-08-31 (`1d9314d`) and deleted the same day, after Roy: *"So you invented a term
'row' for something that is a Paragraph."* A `Binder` holds `Page`s or `RedactedPage`s, and
both hold `Paragraph`s.

**`alteration`, `schedule` and `docket` are defined in
`src/comment_review/references/vocabulary.toml`**, where the task agent is handed them. In the
trade an alteration is a change to type already set, and a docket is the instruction paperwork
that travels with a job.

!! **`alteration` REPLACES `notations`, WHICH WAS A STAND-IN AND SAID SO.** Roy, 2026-08-25, when
it was named: *"It is a prototype or stand in for what might need to be built ... We need the
shape not the concrete implementation."* The word collided with `annotation` -- one letter apart,
in adjacent areas, both meaning marks attached to a paragraph -- which is
`TODO/notations-collides-with-annotations.md`. `decision-log.md Vocabulary: #14` supersedes the
ruling that named it.

!! **AND THE INSTINCT BEHIND `notations` WAS RIGHT, WHICH IS WHY IT COLLIDED.** Roy, 2026-08-26:
*"if I was writing between the lines with marks in red pen I think of those red marks as
notations."* The trade calls those **proof correction marks**, and this system already defines
`mark` as *"what stage 4 emits: one role's ruling on one paragraph."* So the word was reaching for
a thing the register had already named. ! What the desk produces from those marks is the thing
that needed a name, and a change to text already set is an **alteration**.

! **THE TRADE DETAIL THAT DECIDED THE LEVELS:** a proof correction is TWO marks -- a **textual
mark** in the line saying *here*, and a **marginal mark** saying *what*. The compositor works from
the margin. An alteration carries both halves in one row, the cue being the textual mark and the
text being the marginal one.

! **WHY THE SHA SITS ON THE SCHEDULE AND NOT THE DOCKET.** It is a fact about ONE file, read once,
and putting it there is what lets the write chain check that the page it is about to set is the
page the agents read -- without consulting the binder at all. Roy, 2026-08-25: *"besides reading
the sha and file path/name you should not be assuming any binder things make it this far."*

! **All four are in `src/comment_review/references/vocabulary.toml`.** `binder`, `docket`,
`schedule`, and `alteration` are defined there and handed to `task-agent`; `binder` is also
handed to the four editorial roles, `compact`, and `review`. `check_vocabulary.check_complete`
still reports `NO RECIPIENT` for any definition in `vocabulary.toml` that no role uses.

## `library` -- every file in the project under review

**Ruled 2026-08-27, in two halves.** Roy: *"Strike `library` because that is not the word I would
have used at any point in time for the concept. I have consistently used the words package,
sub-package, module."* And then: *"I do think library has a useful definition in the system. It is
all of the files in the project being reviewed."*

| | |
| --- | --- |
| **library** | **every file in the project being reviewed.** The whole shelf |
| this program's own parts | **package, sub-package, module.** Python's own words, always |

Live definition for `binder` (the pages this run took off that shelf -- the scope the roles were
given) is in `src/comment_review/references/vocabulary.toml`.

!! **SO THE LIBRARY IS THE POPULATION AND THE BINDER IS THE SELECTION**, and that names something
this system has needed and not had: **the set of things a mark MAY address.** A `move`
destination, or an `add`, may cite a page the binder never carried -- it is still in the library.
! That is the constraint Roy stated the same day: a destination must be ADDRESSABLE, *"not
necessarily in the binder."*

! **AND IT GIVES THE PULLED-IN PAGE ITS PROVENANCE.** A code file gathered mid-run is not
"external" to anything -- it was on the shelf all along. What is true of it is that **the roles
never saw it**, which is a fact about the BINDER, not about the file.

### `pulled` -- superseded 2026-08-27 design note (not carried by `Binder`)

**Superseded on the live type.** The 2026-08-27 ruling pictured three sections on `Binder`:

    pages        what the ROLES reviewed -- the scope they were given
    pulled       a page taken from the library DURING the run, because a mark
                 needed it. Same shape as a page: path, sha, rows
    references   documents -- `path:line`, no cue series

The live `src/comment_review/binder/binder.py:95-110` carries four fields instead: `version`,
`read_from`, `pages`, and `freeform`. Neither `pulled` nor `references` exists on `Binder`.
The 2026-08-27 notes are kept below as historical context only:

! **THE NAME IS THE ACTION, AND IT IS ROY'S OWN**: *"an external program file should get a
`page_for` pull."* You pull a book off the shelf; `flows.page_for.page_of` pulls the page and
attaches its sha at the moment of the pull.

!! **THE DISTINGUISHING FACT IS THAT NO ROLE SAW IT**, so no role vouched for it. That is a fact
about the BINDER, not about the file -- which is why `external` was rejected: a page gathered
mid-run is not external to anything, it was on the shelf all along.

! **AND IT STAYS TRUE IF THE PAGE IS SET.** A `move` destination may land in `pulled`, so the
section is not read-only; `consulted` was rejected for asserting otherwise, and would have stopped
being true the first time the chain wrote one.

!! **THE TWO PYTHON-PACKAGING USES ARE A DIFFERENT WORD AND ARE NOT COVERED HERE.**
`machine/repo.py`'s *"some library happens to define that name"* and `language.py`'s *"not by the
library that happens to answer it"* mean an INSTALLED package; `CLAUDE.md` and
`test_shipped_imports.py` mean Python's STANDARD LIBRARY. ! Ordinary Python prose, not terms of
art in this system -- but they are a second sense of a word that now has a settled definition, and
whether they get reworded is unruled.

!! **IT WAS NEVER HIS, AND THE RECORD PROVES IT.** MEASURED 2026-08-27: **no quotation from Roy
anywhere in this tree contains the word.** It entered in `decision-log.md Process: #12` -- an
entry attributed to him -- and spread as boilerplate to **ten `commands/*.py` banners**, `src/`'s
own `__init__`, `flows/__init__`, `results/galley.py`, a gate test and a release plan. 16 sites.

! **THE ENTRY'S QUOTATION DOES NOT CONTAIN IT EITHER.** `#12` cites Roy on entry points --
*"the commands run through it not through the scripts that are doing double or triple duty"* --
which says nothing about a layer called a library. **The headline stated more than its
quotation, and the quotation lent authority to the whole sentence.**

! **THE PRINCIPLE UNDER IT IS HIS**, and is quoted twice: *"don't try to make the list generic --
that is a failure of the single responsibility principle"* and *"anything else is failing the SRP
rules"* (both 2026-08-22). ! Both are about LANGUAGE DEFINITION ROWS, not modules -- so even the
supported half was carried across a subject boundary.

!! **IT IS NOT RETIRED, IT IS NARROWED.** `check_retired` scans `src/` (and non-retired
`docs/vocabulary.md`), and two shipped files use the word correctly -- `machine/repo.py`'s *"some library happens to define that name"* about
an installed package, and `language.py`'s *"not by the library that happens to answer it"* about a
third-party parser. **Retiring the word would refuse both.** This is declared polysemy of the
same kind as [`leaf`](#) -- one live sense, and a struck one that must not come back.

! **WHAT CAUGHT IT WAS ROY'S MEMORY**, not a gate. Everything in the tree agreed with itself: the
entry cited a real quotation, carried a real measurement, and was cross-referenced from a release
plan. He said *"I don't remember making this rule."* **The decision log is the one file where a
false attribution is most expensive, and it is the file with no reader but him.**

## What becomes of a mark -- `stet`, `taken in`, and `recast`

**Three words, and each keeps one meaning** -- `decision-log.md Process: #393`. `stet` and
`taken in` were ruled 2026-08-24 and `recast` on 2026-08-30 (`Vocabulary: #29`); what each names
was re-ruled 2026-09-04 (`Process: #87`) and again 2026-11-22 and 2026-11-23 (`Process: #332`,
`#393`), and the earlier glosses below are kept as superseded. All three are adopted rather than
held in reserve. None is a `Mark` instruction.

**Two of the three are rows of `desk/dispositions/table.py` and the third is not.** `taken in`
is what the chief writes at a place the fold carried forward, `recast` at a carried-forward
place or at a decided one (`Process: #310`), and
`desk.proof.disposition.read_disposition` refuses any other name. **The chief's stet is
`taken_in` with side `original`** (`Process: #332`): no stet ruling is added. A place the fold
decided with no ruling is `decided` (`Process: #333`), and the console prints it so. The
chief-only object that carried all three answers, `Determined`, went with the old middle on
2026-09-18 -- [`history.md`](history.md), *Reconciliation*.

| the word | what it names | who says it |
| --- | --- | --- |
| **`stet`** | *let this stand.* A reader refuses a move's placement, so the move is carried forward contested for the chief (`Process: #195`) | a **reader** owed a say on a move's placement, as its answer to the `placement` question |
| **`taken in`** | the chief takes one side's text into the page at a carried-forward place, or rules an undecided move's placement. The original is a side, so the original is a `taken in` too, and is the chief's stet | the **copy chief**, and no one else |
| **`recast`** | the chief writes its own prose over every side -- where the roles never agreed, or at a decided place, to bring its text into line with the style sheet (`Process: #310`). Empty prose drops the paragraph (`Process: #299`). The trade's word for rewriting a passage in a different form | the **copy chief**, and no one else |

!! **Superseded 2026-09-04, `Process: #87`, and kept so the change is legible.** The 2026-08-24
row read `stet` as *"emitted where two roles could not agree, and it points at what stands --
the mark it chose, or neither"*, and `Vocabulary: #29` read it as *the original stands; the
correction is declined*. `#87` made them the cases `taken in` holds and `stet` the agreed case,
set by the program on the chief's behalf. `Process: #393` superseded that program-set `stet`:
an agreed place is `decided`.

!! **Superseded 2026-11-23, `Process: #393`: "a role cannot emit a `stet`".** This section said a
`stet` presupposes two roles that disagreed and a copy chief that ruled, so no single hand could
file one. Under `Process: #195` a reader answers a move's placement with `stet`, and that is now
the word's one meaning. `#393` also superseded `Vocabulary: #12`'s compositor sense of `taken
in`: the compositor's taking in of every mark is no longer called by the chief's word.

! **`the original stands` IS TOO NARROW A GLOSS.** Roy: *"stet -- let this stand."* What it points
at may be the original OR one role's mark; the pointing is the whole of it, and the original is
one of the two things it can point at. That pointing is now `taken in`'s, whose side is a role or
the original (`Process: #332`).

!! **`settled` WAS PROPOSED FOR `taken in` AND MEASURED OUT.** Roy, 2026-08-24: *"close to set but
not confused with set"*, and *"not overly generic like set"* -- the shape is right and the word
fails the second test. MEASURED the same day: `settle` appears **94 times across 19 shipped files
and 35 more in `docs/`**. ! Two of those are collisions with the neighbour: `re-review.md:139`
already writes *"a paragraph stage 5 **settled**"*, which is a `decided` place, and `SKILL.md:68`
lists `query` as **unsettled**, an axis about whether a QUESTION is open rather than whether a
mark reached the text. **`taken in` returns zero occurrences.**

! **And it reads without the trade.** Roy: *"also fits the common use of the word"* -- ordinary
English *take in* is to absorb or incorporate, so a reader who does not know a compositor's
marginal marks still reads it correctly. ! A two-word phrase also cannot drift into general use
the way `set` did.

! Tracked in [`TODO/nothing-makes-the-fair-copy.md`](../TODO/nothing-makes-the-fair-copy.md).
The chief's stet is built: it is `taken_in` with side `original` (`Process: #332`). What
[`TODO/no-mark-for-let-it-stand.md`](../TODO/no-mark-for-let-it-stand.md) keeps open is whether
anything records a declined proposal for a later run.

## `turn` -- one cycle inside a stage's collate

**Three cycles nest, and each has its own word.** Ruled 2026-09-04, `decision-log.md
Vocabulary: #32` and `#33`; `turn` is ADOPTED rather than held in reserve.

| the word | what it names | where it runs |
| --- | --- | --- |
| **`revise`** | the corrected proof, pulled after the marked corrections are set -- and the reading of it. Stages 5b and 6b are revises | at a stage boundary; `flows/revise.pull` |
| **`round`** | one distribute-then-collate: each role is handed its `edit_copy`, the filled copies are folded back | a stage's own cycle |
| **`turn`** | one batch-answer-fold: every place carried forward goes out to the roles it is owed to, comes back as answers, and the places are folded again | INSIDE one collate, before any pull. A round may hold several turns |

!! **THE COUNTER IS `turn`, AND THE CAP IS NOT IN THE CODE.** Turn one, turn two; how many are
allowed is what the task agent is told -- `decision-log.md Process: #78` -- and one runs by
default where `collate` composes (`Process: #298`). A stage's tree is named by its stage,
`read_from.stage`, and never by a count.

! **Checked against the register before it was proposed.** Editing workflows say it -- *the
author turn*. `query round` was the trade's exact phrase for the copy desk's back-and-forth and
collided twice; `pass` is loose across this repo; `hearing` is the register `jurisdiction` ->
`remit` refused. Roy, 2026-09-04: *"turn seems to be the best considering the alternatives."*

**Not in `vocabulary.toml`, and the reason it was kept out no longer holds.** That file holds
what a role is given, and the bar this section set was that no role is handed a turn until the
answer brief exists. It exists: `reviewer-brief.md`'s *When you are sent a batch* tells a role
what a batch is, what each question asks and which answers it may give, and uses the word.
Whether the term crosses over is unruled; the drift check reads `turn` as a word wherever it
appears, including ordinary English, so adding it is a measured change rather than a row.

## `handed` and `dealt` -- two questions about the same slot

**A place a role is HANDED is one a role may ever rule on; a place a stage DEALS it is one this
stage gives it.** Two questions, and the second is always a subset of the first
(`decision-log.md Process: #193`).

| the word | what it names | where it is asked |
| --- | --- | --- |
| **`handed`** | addressed, and not the file's own matter (`binder.addresses.handed` unconditionally excludes `Series.COVERS`, i.e., `f`, from seeded slots and coverage counts; `deals` only narrows `handed`). Unseeded `f` addresses (`addresses find --series f`) are governed by `Mark.admitted_on_matter` and `flows/verify.py:matter_mark_problem`, admitting only `clean`, `query`, and `ownership-context` `move` (`Process: #458`) | `binder.addresses.handed`, since 2026-08-20 |
| **`dealt`** | of those, the places this stage's row selects -- its series, over its cap | `desk.stages.deals`, since #193 |

**Both are asked at the seed and at the coverage count**, in that order, so a stage cannot deal
what no role may be handed, and a role is not owed a ruling at a place its stage never dealt.

**Neither belongs in `vocabulary.toml`.** That file holds what agents are GIVEN, and no agent
file uses either word: a role reads its copy, which holds the places and says nothing about how
they were chosen. `cap` is in it already, for the compact role, and is not restated here.

## ownership -- settled, and deliberately not emitted

**The relation: which anchor best justifies holding a comment.** `anchor` is the code position,
`owner` is the anchor that wins it, and **ownership** is the relation between them.

It appears nowhere in the shipped tree except as the root of a role's name, and is kept so the
word cannot return without a ruling behind it.

! **Do not add it to `vocabulary.toml`.** That file holds what agents are GIVEN, and the drift
check refuses a term no role uses. Adding it to tidy the numbers is writing to the check.

## Rules about the words themselves

- **The metaphor is EDITORIAL.** Editorial roles read a manuscript and write editorial marks;
  a PROOFREADER reads the finished proof and says whether it deserves more marks. A new term
  comes from publishing, and is checked against the register **before** it is proposed.
  `CLAUDE.md` carries this rule and the reason.
- **A definition lives in exactly one place and reaches an agent by being EMITTED.** A file that
  uses a term states no definition of its own.
- **A definition states only what is necessary** -- not the measurement that produced it, not the
  date, not what it replaced. Every word in `vocabulary.toml` is shipped into a prompt and
  charged for; this table is where a superseded term stays legible.
- **Polysemy is allowed when it is DECLARED and the contexts do not overlap** -- `opener` (a
  comment delimiter, and a record's `--- RECORD`), `node` (a page's node, and an AST node), **`leaf`** (a module that imports
  no sibling, and -- retired -- a sheet of paper), and **`Kind`** (two distinct `StrEnum` types
  in `src/comment_review/`, never in `src/plugin/`).
  - **`Kind` (declared polysemy):**
    - `reading.series.Kind` (`src/comment_review/reading/series.py:37`, nine members:
      `DOCSTRING`, `UNDOCUMENTED`, `COMMENT`, `INTERVAL`, `TRAILING`, `MARGIN`, `MATTER`,
      `DARK_MATTER`, `LEADING`) answers *what kind of paragraph or place on a page is this*.
    - `desk.stages.Kind` (`src/comment_review/desk/stages.py:72`, one member: `EDITORIAL`)
      answers *what does a stage hand back*.
    - A module needing both aliases one. Neither appears in agent-facing prose under `src/plugin/`.
  - !! **`leaf` IS THE ONE WHERE ONE SENSE WAS RETIRED AND THE OTHER KEPT.** Ruled by Roy,
    2026-08-23. The PAGE sense is gone; the IMPORT-GRAPH sense is his own term from 2026-08-22 --
    *"Constants.py is the ultimate leaf and no other module may reimport from another module"* --
    and it is standard in that domain. ! The two operate on different things, which is the test
    this rule states, and `leaves` is an ordinary English verb besides: measured 2026-08-23,
    retiring the word fired on 15 sentences reading *"leaves it unaccounted for"*.
  - ! **It is confined to `.py` and is checked there**: 10 uses, none in `agents/`, `SKILL.md` or
    `references/`, so nothing an agent is handed carries the ambiguity.
  - !! **`settle` was the one where the contexts overlapped, and it is resolved: a claim is
    settled, a place is decided.** Ruled 2026-11-22, `decision-log.md Process: #333`: *"agree
    with you - claim settled, place decided"*. `settle` keeps the claim sense alone -- the
    `settles` claim key, `mark --settles`, `query`'s *could not settle the claim*. The place
    sense is `decided` -- `desk.proof.state.DECIDED`, the `Decided` event, the console's
    `decided <address>` and the master proof's count. Raised by Roy the moment `taken in` was
    ruled, 2026-08-24: *"now we have a polysemy of the word settled and
    that has to get resolved."* Two senses, and as measured then they were not confined:

    | sense | what it is about | where |
    | --- | --- | --- |
    | **a CLAIM settled by evidence** | `query` names *what would settle* it; an unsettled claim is an open one | live -- `settles` and `mark --settles`, plus `truthy` and `query` in `vocabulary.toml` |
    | **a PLACE or decision closed by the fold/chief** | use **`decided`**, never `settled` (`Process: #333`) | live -- `desk.proof.state.DECIDED`, `Decided`, `decided <address>`, and `vocabulary.toml` `"copy chief"` and `original` |

    ! **Residual wording outside `vocabulary.toml`:** `flows/chief_copy.py` and
    `desk/proof/chief_copy.py` docstrings (and `SKILL.md` before the `agents` lane updates it)
    still contain historical `settled` phrasing for places; the contract is `decided` per
    `Process: #333`.

    ! **MEASURED 2026-08-24: 94 uses across 19 shipped files, 35 more in `docs/`.** Of the
    shipped, 40 are the claim sense (`settles` 32, `needs_settles` 6, `unsettled` 2). **43 are
    in what an agent is HANDED** -- `SKILL.md` 15, `reviewer-brief.md` 16, the four role files 7,
    `compact`/`write`/`re-review` 5 -- so the pre-`#333` overlap failed the confinement test
    `leaf` passes.

    ! **And a third use was retired then**: `re-review.md:139` wrote *"a paragraph stage 5
    settled"*, which is a place the fold decided -- `decided` since `Process: #333`.

- **`clean` is reserved.** It is one of the seven instructions and is never a loose adjective for
  code, prose, a grep result or a run.
