# comment-review -- Decision log

**What was decided, and when. The commentary on WHY lives in
[`docs/history.md`](history.md).** Roy, 2026-08-23: *"the explicit we decided it this way on this
day -- see history for commentary on why."* An entry here is a ruling, not an argument; if you
want the reasoning, follow the link.

**Read this before re-asserting anything that looks settled.** Several plausible-sounding claims
below were RETRACTED, and a session that re-derives them from priors will re-introduce a defect
that was already caught. A superseded ruling is kept beside the one that replaced it, never
rewritten away -- the same rule this repo applies to a TODO.

Every entry carries a number that is permanent **within its own `##` section** -- `#1`, `#2`,
`#3`... restarting at 1 for each section, assigned once, never reused, reordered or reassigned.
**A new entry goes at the BOTTOM of its section** and takes the next unused number in that
section. ! The counter is per-section and not global **because a global counter makes every git
diff illegible**: one new entry near the top would shift the number of every entry below it, in
every section, turning a one-line addition into a file-wide renumbering. Per-section numbering has
no cross-section coupling, and a citation never has to be reassigned.

**Citing an entry:** `decision-log.md TOPIC: #N`, where TOPIC is the exact `##` heading text.

! **This is the audit trail, not a second copy of the truth.** What is true NOW belongs in the
doc that owns it -- [`addressing.md`](addressing.md), [`vocabulary.md`](vocabulary.md),
[`gates.md`](gates.md) -- and in the code. This file says only what changed and on what day.

---

## Addressing

- **#1.** **An address is not a span of lines; a paragraph is just the lines that share one**
  (Roy, 2026-08-19). Replaced the line-numbered form `mod.py:1-24`, which is true of ONE file
  state while this tool edits prose and moves every line below each edit.

- **#2.** **The address is the full path from the runner's root, not the file name** (Roy,
  2026-08-18: *"the address is the full thing not just `__init__@b0`"*). Two complete paths differ
  somewhere; two file names need not. The root itself is never written -- it is implicit, the way
  a country is in a postal address (Roy, 2026-08-23).

- **#3.** **`addresser.py` became `foliator.py`** (Roy, 2026-08-20). **SUPERSEDED by #6.**

- **#4.** **Leading takes a SYMBOL and not a place** (Roy, 2026-08-22). A `d` has no anchor, so it
  cannot answer what every other place answers.

- **#5.** **Leading will not be given a place, and the attempt is closed** (Roy, 2026-08-23: *"We
  tried leading getting a place. We tried several different ways. The constraints of coding AND
  editing do not allow it."*). Tried three times -- `875b0d4`, `b998a60`, `c27ea1d`. Two things
  stop being determinable: where everything below an edit shifted to, and how much blank belongs
  where afterwards. ! **Unaddressed is not unrecorded**: `Page.leading` keys the fence on the
  place it follows, and the compositor puts it back exactly.

- **#6.** **`foliator.py` is an addresser again; #3 is superseded** (Roy, 2026-08-23: *"My
  frustration when I made the ruling was that it wasn't being used as an addresser ... the rest of
  the program continued working in trying to use lines as the address."*). #3 was right about the
  symptom and wrong about the cause -- the name promised addressing the system was not yet doing.

- **#7.** **The `@` half is a CUE. `path@cue`** (Roy, 2026-08-23: *"place was a good stand in but
  imprecise enough that we have had problems already"*). A cue carries no content, only the claim
  that content belongs here; the note carries content and not position.

- **#8.** **`foliator.py`'s docstring said "every line has exactly one address" and now says NO
  LINE HAS MORE THAN ONE** (2026-08-23). False by 595 lines in its own directory, every one a `d`.

- **#9.** **The census is a BINDER you ask, not a CLI that builds everything first** (Roy,
  2026-08-23: *"the census returns a binder -- a cli and ask for the census the page or some
  answer to some subpart of the page. It is silly to make the census be the cli it breaks things
  like this option"*). Asked as *shard the census per file, or not*, and ruled neither: the
  on-disk shape was never the problem. A lookup answers at one of three grains -- the whole
  census, one page, a subpart of a page -- and the chain stops as soon as the addresser can
  answer, *"No parse everything"*. ! While `census.py` IS the CLI, the only way to ask a small
  question is to run the thing that builds every page, so every question costs the whole project.
  MEASURED first: one address cost 0.28 s over 19 files, extrapolating to ~1.1 s and 250 MB read
  per lookup at 500k lines.

- **#10.** **A same-line docstring gets an `a`, becomes a `c` when Python goes lexical, and is
  set back on its own line** (Roy, 2026-08-23: *"gets an a but when the lexer type thing gets it
  in python it will end up as a c"*, and *"also on rewrite it will end up below the function def
  and that as fine"*). `def g(): """d."""` is legal Python and IS `g.__doc__`; today it censuses
  with an EMPTY address and `census.py` exits 1 on the whole file. ! **THE RULING NAMES A
  DESTINATION, NOT ONLY AN ANSWER.** A lexical reader sees a string beside code with no AST to
  say it is documentation, so the address moves `a1` -> `c` -- expected, not a regression.
  !! **AND SETTING IT BACK REWRITES A DECLARING LINE**, which is precisely what
  `prove_unchanged` exists to refuse; the move is ruled ALLOWED, which is not the same as
  invisible, so the proof needs a rule admitting this one transformation and nothing near it.

- **#11.** **A doc run is a docstring when a documentable declaration follows it, and a comment
  when nothing does** (Roy, 2026-08-23: *"That seems reasonable and likely that it will be
  generic."*). Raised on Lua's `---`, where 2,505 of 2,741 neovim declarations carry one and all
  read as undocumented; adding `---` to `doc_line` was tried and turned 4,230 comments into
  docstrings, breaking 8 files, because LuaLS writes `@class`/`@field` runs that document nothing.
  ! The alternative -- an exclude-list of `@`-tags -- fails on a run of `@param`/`@return` ABOVE a
  declaration, which carries no prose and is still that function's documentation.
  !! **IT MOVES THE LEXER FROM STRINGS TO PLACEMENT, WHICH IS ASSUMED TODAY AND NOT CHECKED**
  (Roy: *"The lexer looks at the strings and maybe some closing strings currently. It could/should
  look at placement but we have assumed placement currently."*) -- `_is_doc` reads the opener and
  the character after it and nothing else. ! **AND IT NEEDS OUTER AND INNER DOC OPENERS SPLIT PER
  ROW FIRST**: Rust declares `("///", "//!")` undifferentiated, and `//!` documents the ENCLOSING
  item, so a bare placement rule demotes a module's own doc to a comment.

- **#12.** **A census row carries SIX fields, and the page carries the rest** (Roy, 2026-08-24,
  field by field). The nineteen become `cue`, `anchor`, `anchor_num`, `original_start`,
  `original_end`, `raw_text`, under a page envelope naming `path` and the source SHA.

  | | ruling |
  | --- | --- |
  | `original_start`, `original_end` | **stay** -- *"they are the line numbers and the term original is defined intentionally"* |
  | `start`, `end` | **go.** A duplicate, and *"original has the definition and that makes it worth the extra tokens"* |
  | `anchor_num`, `anchor` | **stay.** Already ruled 2026-08-21, *"anchor_num along with anchor"* |
  | `anchor_line` | **goes.** `anchor_num` replaced it as the order in 2026-08-21 |
  | `raw_lines` -> `raw_text` | **stays, renamed, and becomes ONE STRING** -- *"the full thing not broken into separate lines, else it isn't raw text"* |
  | `text` | **goes.** A duplicate of the same prose in a second shape |
  | `address` -> `cue` | **reduced.** The page names the file, so the row need not |
  | `path` | **moves to the page envelope** |
  | `tier` | **goes.** Not necessary, and *"the parser tier isn't long for this world"* |
  | `lines` | **goes.** *"It is ambiguous"* |
  | `kind`, `annotations`, `notes` | **go** |
  | `symbol`, `declares`, `original_column` | **go** |

  !! **THE LAST THREE GO FOR A REASON THAT IS NOT SIZE.** Roy: *"they are stating something that
  the cue letter states. So we just give the agents the legend for the cue letters and let them
  run with it."* **The answer is a legend, not a field** -- and the check that makes it safe is
  a round trip: *"a little bit of pattern matching to ensure that they followed the cue letters
  in the final version as well, using a round trip by the lexer to verify that the cues come
  back with the same content (except the front matter headache)."*

  ! **THAT IS A DIFFERENT QUESTION FROM THE PAGE SHA** (`#8` of Process): the SHA asks *did the
  file shift under us*, the cue round trip asks *did the edits land where the cues said*.

  !! **AND THE FIRST REASON IS THE READER, NOT THE BYTES.** Roy, 2026-08-24: *"LLMs and the
  token parsers read this as a complete and coherent statement. They do not read this as the same
  thing:*

      ["LLMs and the token", "parsers read this as a", "complete and coherent", "statement"]

  *It took my phone, which runs a token parser, to the last word to realise I was duplicating
  the sentence and supply a suggestion."*

  ! **THE FOUR REVIEWERS ARE TOKEN PARSERS, AND PROSE IS WHAT THEY ARE ASKED TO JUDGE.** A
  paragraph handed over as line fragments makes each role reassemble the sentence before it can
  ask whether the sentence is true -- so the split is paid for at the one place this system
  exists to do well. ! **Argued, not measured**: the demonstration above is one, and whether a
  role finds more when handed text is a question for the grader.

  !! **A FIDELITY ARGUMENT WAS MADE FOR THIS AND RETRACTED THE SAME DAY.** It ran: the split
  destroys the line ending -- `text_lines("one\r\ntwo\r\n")` returns `["one", "two"]` -- so one
  string keeps what a list threw away. ! **It does not hold.** `compositor.line_endings` already
  rules that *"the first ending wins and mixed files are normalised"*, and puts one back at SET
  time; a per-paragraph ending would preserve a fact the compositor discards on purpose. The
  CRLF round trip works today through `set_page`, not through the stored lines.

  ! **SO THERE ARE TWO REASONS, NOT THREE**: the reading, and 3-5% of bytes. **The byte figure
  is what this ruling was reached through and is the lesser of them** -- and the retracted
  middle reason is kept here because it was in the commit that landed the ruling.

  ! **MEASURED, on the full census of one 659-row page**: 429,239 bytes to **158,543, 36%** on
  every row, and 54,793 -- **12%** -- on the rows that hold prose. Re-derive with
  `scripts/measure_binder.py`.

- **#13.** **`code_names` and `referrers` are a CONCORDANCE** (Roy, 2026-08-24: *"concordance
  -- for the two."*). They are INVERSES -- what the tree DEFINES, and who NAMES a file --
  and both exist because **a page cannot corroborate itself**: a corpus built from the text
  under review contains the comments being checked, so every obituary resolves against itself
  and the check always passes. Both read the WHOLE CHECKOUT and never the pages under review.

  !! **THEY WERE UNPLACED FOR A REASON WORTH KEEPING.** Neither performs an operation ON the
  machine and neither knows what a page is, so `machine` and `binder` each had to stretch past
  its own door to hold them. Roy ruled the neighbouring half first -- *"there was the git stuff
  which is io"* -- and left these: *"the code_names and referrers we actually need to settle."*
  They sat at the package root, where root MEANT unplaced, until this.

  ! **A CONCORDANCE is the trade's index of every word in a text and where each occurs**, which
  is what the two build between them. ! The name was reached the way `compositor` was, and in
  that order: ask what the thing IS, find the job in the answer, name the job by what it DOES,
  and only then take the trade's word for it.

  ! **`code_names` WAS A FUNCTION INSIDE `census.py`**, so this was an extraction. Two things
  could not travel with it: **`walk_files`** (was `census._walk`), which `commands/census.py`
  also uses and which is a plain filesystem walk over the checkout -- it went to
  `machine/repo.py`, beside the `EXCLUDED_DIRS` it already reads, and lost the leading
  underscore it should never have carried across a module boundary; and **`SYMBOLISH`**, a
  one-line identifier regex whose only reader had been `binder/annotate.py` -- importing it
  from there would have made `concordance` depend on `binder` for a regex, so it went to
  `reading/lexer.py`, which `code_names` already imports from, adding no edge.

- **#15.** **AN ABSENT PLACE IS NOT SENT TO AN AGENT UNLESS IT IS ASKED FOR** (Roy, 2026-08-25:
  *"The absent kinds are not supposed to be sent to the agents unless specifically asked for."*).

  !! **MEASURED over this repo the moment the ruling landed: 5,223 of 5,707 rows -- 91% -- held
  no prose.** 2,692 `margin` and 2,437 `interval`, which is roughly ONE EMPTY PLACE PER LINE OF
  CODE, against **2** `undocumented` in the whole tree. The binder falls from **1,147,232 bytes
  to 391,763 -- a 66% cut**, and four roles read it: 3.0 MB.

  ! **AN EMPTY PLACE IS STILL ADDRESSED, WHICH IS WHAT MAKES IT SAFE.** The walk emits every
  place, filled or not, so `add` stays expressible -- a reviewer asks for the one it means:
  `addresser --census C --anchor "<line of code>" --series b` answers `m.py@b1`. The place is
  CITABLE without being CARRIED. ! `census --include-absent` is the flag for a caller that wants
  them all.

  !! **AND IT MAKES `#12` RIGHT AND `#14` HALF-WRONG, WHICH IS WORTH KEEPING VISIBLE.** `#12`
  cut `kind` because *"the cue letter states it"*; `#14` put it back, arguing the letter gives
  the SERIES while the kind gives which half of the pair. Both were true, and the second stopped
  mattering here: **every row a reviewer now receives holds prose**, so its kind is its series'
  `present` and the letter does state it. `kind` is gone again and the row is SIX fields --
  the number `#12` ruled.

  ! **MEASURED before removing it, over 14,139 rows: `kind` equalled `derive(cue, raw_text)` in
  14,136.** The three exceptions are `go`, `ruby` and `lua`, where the kind DISAGREES with the
  cue -- `TODO/a-doc-comment-is-cued-a-and-typed-b.md`, a defect rather than information.

- **#16.** **`anchor_num` LEAVES THE ROW, and comes back only if it is shown to be needed**
  (Roy, 2026-08-25: *"The anchor num lets drop it and add it back if it actually becomes
  necessary. That is safe now."*). It was kept on 2026-08-21 because the galley and compositor
  were thought to need an order the cues could not be trusted to carry. **The chain ruled since
  (`Process: #14`) has the write path RELOAD the page from disk**, so it takes the anchor order
  from the page and never from a row. ! MEASURED before removing it: NOTHING read it from a row --
  `page` stamps it and `addresser` computes it, both on the page side. **The row is FIVE fields.**

  ! **IT IS THE ONE CUT MADE ON AN EXPECTATION RATHER THAN A MEASUREMENT**, and it is recorded
  that way: if a consumer turns out to need it, the field returns. What makes that safe is that
  nothing silently depends on it -- a caller that needs the order and cannot find it fails loudly.

- **#17.** **THE PAGE SHA IS THE VERIFICATION STEP'S, and an unread field is a step that does not
  exist yet** (Roy, 2026-08-25: *"The sha is carried to the verification step to verify that the
  edits that the agents were running against are the same files that the galley and compositor are
  going to copy and write over."*).

  ! **RECORDED BECAUSE IT WAS NEARLY CUT AS DEAD.** An audit on 2026-08-25 found `sha` emitted
  with no reader and listed it beside `anchor_num` as a candidate. It is not the same case: the
  chain (`Process: #14`) reads the page TWICE -- once into the binder an agent rules on, once
  again on the way out -- and this is the only thing that can say the two reads saw the same file.
  **A field with no reader YET is not a field with no purpose**, and the difference is whether a
  named step is waiting for it.

  ! **A RENAME IS STILL OPEN.** Roy proposed *"code names becomes references"* and withdrew it
  the same minute -- *"Don't act on that actually, continue with the split will determine
  later."* The module is `concordance/code_names.py` until he rules.

- **#14.** **THE LETTER LIVES WITH THE PAIR, AND `d` IS A SERIES** (Roy, 2026-08-25, reversing
  his own earlier decision: *"I feel I messed up ... when I made the decision not pairing cue
  letter and the present absent pairings together. The present absent pairings is effectively
  what defines the series and the identifier we give it should be right there with them. This
  goes for those and then the remaining Kind.LEADING gets its own series d separately which I
  think it already kind of does but the logic should be where that is defined not a layer
  removed."*).

  ! **WHAT THE SPLIT COST:** the letters were `addresser`'s constants and the pairs were
  `lexer`'s enum -- two modules that cannot import each other -- tied only by MEMBER NAME and
  held equal by a test. **That test existed because there were two sources.** `Kind`'s own
  docstring drew the `a`/`b`/`c`/`f` table in PROSE beside code that knew no letter.

  ! **`reading/series.py` IS THE LEAF THAT HOLDS BOTH.** `Definition(letter, present, absent)`,
  and `Series` carries one per series. `ADDRESSED` (the citable letters) and `ABSENT` (the empty
  kinds) are both DERIVED from it. ! `d` is a member whose `absent` is `None` -- a fence has a
  present and no absence, and saying so where the series is defined replaces an exclusion that
  had been written into three other modules.

  !! **AND IT CORRECTS PART OF `#12`.** That ruling cut `kind` from the row because *"they are
  stating something that the cue letter states"* -- **half true.** The LETTER states the series;
  the KIND states which half of the pair, `comment` against `interval`. A letter cannot say
  whether prose is there, so `kind` is not restatable from it and is back in the row. ! The
  other ten fields of that cut stand.

  ! **A `raw_text` EMPTINESS TEST WAS TRIED AS A SUBSTITUTE AND REFUSED.** Roy: *"No the lexer
  answers this with the appropriate Enum pair or Kind enum."* It invents a predicate beside one
  that exists, and an empty string is a fact about a VALUE where the kind is a fact about the
  PLACE.

- **#18.** **FRONT MATTER ENDS AT THE FIRST BLANK LINE, ON BOTH TIERS** (Roy, 2026-08-26: *"It is
  supposed to stop f0 at the first blank line. That needs fixed."*). **NOT A NEW RULE -- the
  restatement of one from 2026-08-21** that only half the code implemented: *"if the
  opening/closing line is a comment then the matter continues down/up until there is an empty line
  or the start/end of a docstring."*

  ! **THE LEXICAL TIER HAD IT AND THE TOKENIZED TIER NEVER DID.** `end_run`'s `opens_file` split
  the first run at a blank; `paragraphs_stdlib` skipped every `LAYOUT` token, so a comment run
  survived blank lines outright -- its own comment said so as though it were the intent: *"A
  COMMENT RUN SURVIVES LAYOUT AND IS ENDED BY ANYTHING ELSE."*

  !! **MEASURED 2026-08-26:** a shebang, a blank and a comment tokenized as ONE run opening on
  line 1, so the comment BELOW the blank was stamped `matter` and took `f0`. An `add` at `b0` then
  re-read as `f0` and the write chain refused a draft it had just written. **The two tiers gave
  different answers for the same file.**

  ! **AND THE RULING'S OPERATIVE HALF HAD BEEN CUT FROM THE CODE.** `reading/series.py`'s `MATTER`
  comment carried the *what* -- *"a licence header, a shebang or a coding line ... answers to the
  FILE"* -- and not the *where it stops*. The full quotation survived only in
  `prototype/original/lexer.py`. Same shape as `CLAUDE.md`'s own warning: a shortened quotation is
  not a shorter rule.

- **#19.** **THE COMPOSITOR SETS A LEADING BEFORE A `b` IT IS ADDING INTO AN EMPTY PLACE** (Roy,
  2026-08-26: *"It needs to add the leading between before any b"*). ! **AN EDITORIAL DECISION,
  RULED WITH ITS COST NAMED:** *"It may not be what all of the projects do but it is generally
  enough and easy enough to implement and it looks good enough to most humans that I think it is a
  justifiable editorial decision."* And on the file with no front matter, which then opens with a
  blank: *"the leading on the first line for places that do not have frontmatter will disappear on
  an automatic format run like ruff or black."*

  !! **IT FIRES ON AN ABSENCE, NOT ON A MISSING LEADING.** Roy first proposed the second -- *"the
  leading look up paragraph is not in there, which is admittedly backwards but that will tell"* --
  and MEASURED it fires on a MODIFY and on an unedited compose too, because a `b` sitting flush
  against its code owns no leading either. Three tests caught it. The gate is the PLACE's kind
  saying absence, which is also what makes the rule fire once per add rather than once per
  compose.

  !! **AND AT THE FOOT THE LEADING GOES ON THE OTHER SIDE** (Roy, 2026-08-26: *"still the same
  rule as the frontmatter in reverse."*). Matter is the run that STARTS on line 1 **or ENDS on the
  last line**, so what pushes a gap clear of it is a blank BEFORE at the head and a blank AFTER at
  the foot.

  ! **A LEADING BEFORE THE CLOSING GAP WAS THE MIRROR IMAGE OF THE FIX AND MOVED NOTHING.**
  MEASURED: `...return y\n# ADDED\n` and `...return y\n\n# ADDED\n` both re-read at `f1`;
  `...return y\n# ADDED\n\n` re-reads at the closing gap. The first attempt exempted the closing
  gap on that measurement and called the collision unsolvable -- it was solvable, in the direction
  the ruling already named.

  !! **THIS CLOSES `TODO/foot-of-file-two-places.md`**, which had asked for a ruling on *which* of
  the closing gap and the back matter owns prose at the foot. **The answer is both**, and the
  question was mis-framed: it assumed one had to lose. The back matter keeps the foot; the gap
  sits above the blank. ! Its second task -- make the losing place unemitted or refusable -- is
  SUPERSEDED, because there is no losing place.

  ! `f0` and `f1` take no leading: both round trip flush, because the matter series is defined by
  the file's edges rather than by what sits beside it.

- **#20.** **A DOCSTRING ON THE DECLARING LINE MOVES TO PYTHON'S APPROVED `a` SPOT, BELOW THE
  DECLARATION** (Roy, 2026-09-03): *"It moves because making a special case when someone does
  something silly like have a very short function declaration on one line and the doc string on
  it and no code following is silly ... just because it is legal doesn't mean we have to exactly
  support it or that it is used often enough for me to care about."*

  !! **SO THE ROUND TRIP IS NOT BYTE-IDENTICAL ON THIS SHAPE, DELIBERATELY.** `def g(): """d."""`
  is set back as two lines. That is the one place the write chain is allowed to relay a line, and
  it is why [`lexer-and-language-findings`](../TODO/lexer-and-language-findings.md) `T24` sits
  beside `T23`: `prove_unchanged` has to admit that one move and still fail when any other token
  on the line moves.

  ! **THE COST IS NAMED AND ACCEPTED.** A special case for the shape would have to be carried by
  the lexer, the addresser, the compositor and the proof; supporting it exactly buys a pattern
  with no code after the declaration.

  !! **WHAT IS UNKNOWN IS STATED, AND IT IS THE TIER.** Roy, the same message: *"It moves
  currently in Python while Python tries to use the parser. It is unknown what happens when
  Python goes to the lexar."* So this rules the BEHAVIOUR on the tokenized tier and leaves the
  lexical one open -- [`python-cannot-read-python`](../TODO/python-cannot-read-python.md) is
  where that lands, and it must re-answer this rather than inherit it.

  ! **MEASURED 2026-09-03, AND THE CURRENT ADDRESS IS NOT `c`.** Roy's message says the docstring
  *"is currently sitting in the c spot"*; built through `tests/conftest.build`, the same-line form
  yields `a0 undocumented`, `f0`/`f1 dark-matter` and the docstring at **`b0`**, kind `docstring`.
  The RULING is unaffected -- it moves to `a` from wherever it sits -- but the starting address is
  `b0`, and that is its own defect: `b` is the GAP series, whose pair is `comment`/`interval`, so
  `b0` is holding the `a` series' kind while `a0` reports `undocumented`.

  ! **THAT IS `a-doc-comment-is-cued-a-and-typed-b` INVERTED**, and the strict-xfail tripwire in
  `tests/test_reading.py` cannot see it, because this shape is in neither `SOURCES` nor `FORMS`.
  Fixing the address may fix the kind with it; pinning the shape is `doc-on-the-declaring-line`
  `T3`.

- **#21.** **A MOVE'S DESTINATION MAY BE ANY ADDRESSABLE ITEM, NOT ONLY `path@cue`** (Roy,
  2026-09-03): *"a move can place any to any addressable item. We still need to build the
  external_address system and the remaining pieces."*

  **It closes the contradiction between `move-is-a-composite-mark` T17 and this file's own
  `external_address.py` sketch.** T17 read *"Implement the FORM check on a `move`'s
  destination in `_destination_problems`, so a `claim.to` that is not `path@cue` is refused
  by name."* Read as a permanent rule, that refuses the exact shape `external_address.py`'s
  module docstring was written to eventually supply -- Roy, 2026-08-24, in that file: *"We
  probably need an external address to allow modification of reference docs."* Two files
  each committed to a different answer for what a destination may be, and neither cited the
  other.

  !! **THE RULING SETTLES THE SHAPE, NOT THE SCHEDULE.** `external_address.py`'s own header
  says *"NOTHING IMPORTS THIS YET... a SKETCH... not a module in service"* and carries four
  unruled OPEN questions -- is `chars` a column or a span, which end it counts from and in
  what unit, whether it subsumes `record.CITE`, one-based or zero-based. None of those are
  answered here. **`_destination_problems` cannot accept an `ExternalAddress` before they
  are**, so T17's worked example -- refusing the prose destination `out of the code
  entirely`, which is neither an internal nor an external address -- still stands. What T17
  got wrong was writing that as *"must be `path@cue`"* rather than *"must be a recognized
  address, and `path@cue` is the only one built today."*

  ! **T17 IS SUPERSEDED, NOT EDITED**, per `conventions.md`'s rule that a task needing
  rewording is replaced rather than rewritten in place -- the reworded task is the new one.

  !! **"THE REMAINING PIECES" NAMED, 2026-09-03**: *"the parallel flows and parts
  required for reading, reviewing, editing, writing these files that the current code
  specific system does. It is a whole editorial resolving system that has to be added to
  the current code to make it possible."* Two of the four are already filed:
  [`a-reference-needs-its-own-write-chain`](../TODO/a-reference-needs-its-own-write-chain.md)
  (the WRITE half, deferred pending the code chain working end to end) and
  [`reference-only-misses-the-documentation`](../TODO/reference-only-misses-the-documentation.md)
  (the SELECTION half, three rulings owed). **READING a reference into anything a role can
  see structurally, and MARK/APPLY producing something the docket can carry for one, have
  no TODO yet** -- MEASURED: `Binder` carries only `pages`; the `pulled`/`references` split
  the write-chain file's Objective describes as existing does not.

  ! **T22 IS NOT BLOCKED ON THIS.** The destination-form check is a small, self-contained
  piece; the editorial system is what makes accepting the form worth something once built.

- **#22.** **The compositor owns leading, both adding it and dropping it, and the galley stops
  touching the `d`** (Roy, 2026-09-08, on being shown that the two acts sit in different modules:
  *"One is correct and the other is not. It can't be both because the leading adding and dropping
  should be one things responsibility."*).

  **What it settles.** Adding a leading and vacating one are the same question asked at two
  moments, and they answer to one owner. `#19` already put the adding in the compositor, gated on
  the place's kind saying absence. The dropping goes there with it, and `galley._vacate` stops
  emptying the `d` a dropped place owns.

  **Why the compositor and not the galley.** Roy, the same day: *"The galley's responsibility is
  changing out text on the original page, making certain that the update happens correctly. The
  leadings are not about resetting text they are about fences which if the originals to keep or
  drop. And that is mostly accomplished by just saying is there still an address here."* A fence
  is a property of the page being laid out, not of the edit being applied; a `d` names no place
  and takes a symbol rather than an address, so emptying one is not swapping text.

  **What it is for.** Two modules answering one question can disagree with nothing able to
  notice. Today the galley decides a leading's fate at edit time and the compositor decides one
  at set time, and no gate compares them.

  **The `d` becomes derived rather than edited.** On a drop the galley empties the `b` alone; the
  compositor, laying the page out, reads the place's kind and decides the leading from that.

  **The risk is the one this area has already paid for, and it names its own check.** `#19`
  records that the first absence rule fired on modifies and on unedited composes before it was
  gated on the place's kind. Deriving a leading rather than storing it puts that failure back in
  reach, and what would catch it is the round-trip identity over the pinned corpora: read every
  page, set it back unedited, compare byte for byte.

  **And it puts a question against `Process: #110`.** That ruling, made the previous evening,
  says the compositor keeps the leading a role writes and the copy chief removes it on review. If
  the compositor supplies leading from the place's kind, a role writing its own is supplying a
  second one. Whether the brief should therefore stop asking roles for blank lines is not settled
  here; it is the question `agents-files-name-the-new-cli` T19 has to answer before it is written.

- **#23.** **The brief stops asking a role for leading at either end of a change** (Roy,
  2026-09-08, closing the question `#22` left open: *"Yes the brief should stop asking for
  beginning and ending leadings."*).

  **What it settles.** A role writes the prose and nothing else. The compositor supplies the
  leading from the place's kind, so a leading blank in a role's `change` is a second one, and the
  brief asking for it was asking a role to do the compositor's job with less information.

  **What it supersedes.** The half of `Process: #110` that says the compositor keeps the leading
  a role writes and the copy chief removes it on review. That was ruled before `#22` moved
  leading to one owner, and it stands as the record of what was believed the previous evening.

  **What it is for.** MEASURED 2026-09-07 on `claude-settings`: the brief told a reviewer twice
  that a change at a gap replaces the gap including its blank lines and to write the ones it
  wanted kept. The reviewer did. The write refused, naming the whitespace at an address that was
  working, and removing the blank turned that refusal into a silently dropped finding.

  **And nothing could have caught it.** Roy, on being shown the sentence: *"I didn't remember
  that the brief had stated that, it has been a while since I had a reason to read it and see
  that inconsistency."* The brief said one thing, the compositor did another, and no gate
  compares an instruction given to an agent with the behaviour of the code that receives its
  output. `docs/gates.md`'s question -- could this check fail -- has no check to ask it of here.

- **#24.** **A comment left flush under front matter reads back as matter, and that is accepted;
  the `f` places stop being off limits to a role** (Roy, 2026-09-11, ruling on
  `galley-and-compositor-write-path` T22: *"Unavoidable. Also forces a change to the Agents
  files. The Agents files state that the front and back matter are off limits. This is not true
  because of this fact that we cannot absolutely know if an opening/closing comment block are
  actually Matter or if they are comments. If they inspect the code and determine it is actually
  a comment block they need to be able to do something with it."*).

  **What it settles.** After a drop at `a0` on a page whose shebang is followed by a blank and a
  comment, the compositor sets the comment directly under the shebang, and a fresh read files it
  into `f0` (`test_compositor.py:280` asserts that output). The lexer decides matter by position
  -- the run above the first blank -- so nothing in the text can tell a licence header from an
  ordinary comment that happens to open the file. The reading is not a defect to repair.

  **What it reverses.** The rule that the file's own matter is not a role's. The brief says a
  role is not shown front matter and that an edit on it becomes a `query`
  (`references/reviewer-brief.md:67-72`, `:88-97`), and `binder/addresses.py:144` leaves the `f`
  series out of every role's copy. Since the classification is a guess about position, a role
  that reads the code and finds the `f` run is a comment block needs to be able to act on it.

  **What it does not settle.** Which instructions an `f` place takes, and whether a licence
  header or a shebang keeps any protection once a role can reach it. Those belong to the tasks
  that carry this into the brief and the backend.

- **#25.** **Front and back matter are excluded by default; code comments classified as matter
  are moved to a `b` series and then modified, with the task agent asking the human first** (Roy,
  2026-09-11, ruling on `brief-says-three-series` T5, the question `#24` left open).

  Asked which instructions an `f` place takes: *"we should have the task agent ask the human
  first and then move to a b series"*.

  Asked whether a licence or a shebang keeps any protection: *"none - the statement should be
  front-matter and back-matter are excluded by default as license and other information is not
  normally editable. If code comments are classified as such a move and then modify. This will
  cause a human to be asked for approval."*

  Corrected the same morning. The first wording of this entry, in `dd5dc235`, added rules Roy did
  not make -- that an `f` place takes only one instruction, that a rewording is a separate
  instruction on the `b` place, that the human's approval is the only way out of the `f` series,
  and that the exclusion means a role's copy carries no `f` slot. Roy: *"That is a significant
  expansion on what I ruled and implies a bunch of stuff I did not rule at all."* The entry now
  holds his words and nothing drawn from them.

- **#26.** **The `f` places are still excluded by default, and a role may still ask for one's
  address and mark it** (Roy, 2026-09-11, asked whether `binder-defects` T24 -- handing roles the
  `f` places -- still stands after `#25`).

  *"f places are still excluded by default. The address and the move can be asked for. The
  agents roles should state that it is expected to be matter but may not be and so if it isn't
  the addresser can return the address and a mark against it can be made."*

  *"The one caveat is that any corrections to an f places gets raised to human individually to
  approve. That probably needs its own workflow"*

  **What it closes.** `binder-defects` T24 is superseded: the `f` places are not handed to a
  role. **What it opens.** The agents' wording, carried by `brief-says-three-series` T4, and a
  workflow for raising each correction to an `f` place to the human on its own.

- **#27.** **A docstring's indentation is the role's to write, for now** (Roy, 2026-09-11,
  ruling on `galley-and-compositor-write-path` T33, asked after the middle-chain smoke's `add` at
  `a2` carried an unindented docstring that `check`, `collate` and `disposition` passed and only
  the proof's re-read refused).

  *"the roles for now because spacing and flowing the text can be tricky. How to flow and how
  many normal paragraph splits all make this a tricky task for the compositor if we want to
  automate it. We can have the task-agent run a compile step on the set page to verify that the
  stuff is set correctly"*

- **#28.** **A language's own documentation rule decides which places can take a doc** (Roy,
  2026-10-18, asked while specifying the Rust reader whether struct fields and enum variants
  are documentation places of their own; the Rust Reference lets fields and variants accept
  outer attributes, which is what a `///` is).

  *"Yep - if the standard implementation has them as able to get docs then they can gets docs"*

  *"This goes for all languages"*

  **What it settles.** In every language specification, a construct is a documentation owner,
  with its own `a` place, exactly when that language's standard implementation attaches
  documentation to it. A reader's keyword list is no longer what decides it. For Rust this
  covers items, associated items, fields and variants, and leaves out statements, match arms and
  parameters, where rustdoc does not use a doc.

- **#29.** **Documentation the place model cannot hold is read as a flagged ordinary comment,
  with a warning, and the run proceeds** (Roy, 2026-10-21, asked whether a Rust doc run that a
  place cannot hold -- one separated from its item by an ordinary comment, or a second run split
  from the first by an attribute -- should refuse the file or be read as an ordinary `b` comment
  flagged as documentation).

  *"I would go with a warning and a thing to the task agent to ask but allow to proceed with"*

  *"Because maybe the human wants it like that and dropping the file always completely would
  just be annoying for being pedantic. Also the system and agents could move things around so
  prove_unchanged would be true but the exact placement of the comments could change. Also like
  the python tool Black we are making the decision on formatting."*

  **What it settles.** Such a run is not a read failure. It takes the ordinary place its position
  gives it, is flagged as documentation, and gather reports a warning naming it. The task agent
  asks the human about it and continues whatever the answer. Moving the run to its owner's `a`
  is an ordinary placement change that `prove_unchanged` permits, and the system decides
  comment placement the way a formatter decides layout.

- **#30.** **An attributed Rust item declares on its first attribute line, so the change stays in
  reading** (Roy, 2026-10-21, after a proposal to anchor the `a` to the keyword line and set it
  above the attributes through a change to `cue`).

  *"I am not certain I like this. It causes a significant change is how the binder, the
  edit-copies/master copy, the docket, and the galley"*

  He quoted the proposal's three lines on anchor and position, then:

  *"That is a large blast radius for this and a lot of changes that was supposed to be just the
  lexer/reading section"*

  Asked whether the reader should report the head's first line as the declaring line, accepting
  the attribute line as the `a`'s anchor: *"Yes"*

  **What it settles.** The Rust reader reports an owner's declaration as opening on its first
  outer attribute, or on its keyword line where it has none. The addresser, binder, edit copies,
  master proof, docket and galley take it unchanged. An attributed item's `a` is anchored to the
  attribute line, and a doc between an attribute and its item is detached documentation under
  `#29`.

- **#31.** **A place holds one paragraph, so comment sections of different forms that share a
  place join into one** (Roy, 2026-10-23, asked whether a detached Rust doc and the ordinary
  comment beside it in one gap -- `/// My function to do things` above `// I made this up` above
  the item -- should join into one paragraph or stay apart, which the galley cannot place).

  *"Yes the detached docs get a b1 place and the warning. There is not a good way to know how to
  interleave them after they have been modified if there are multiple b types per place (at
  least without added another layer to the system)"*

  **What it settles.** The place, not the comment's written form, decides the paragraph. Sections
  that fall in one place are one paragraph there. It keeps the `detached-documentation`
  annotation and the warning when any part of it is detached. A doc attached to its owner has its
  own `a` place and never shares one. The Rust spec's sentence that the forms "never merge into
  one paragraph" holds only where each form has a place of its own. Measured the same day over
  the 312 crates in the local Cargo registry: 257 sites in 76 crates put an ordinary `//` line
  directly after a doc line (a line-based count, not string-aware).

- **#32.** **A reader's job is to place every comment where it sits, not to classify every
  comment exactly** (Roy, 2026-10-23, on the final review's finding that a Rust module doc after
  an inner attribute -- `#![no_std]` then `//! Docs.` -- was set back above the attribute).

  *"The goal is to be able to place the comments correctly not absolutely correctly classify
  every comment/documentation."*

  **What it settles.** Where a reader cannot hold a comment at the place its kind would give it,
  it reads the comment at the place its position gives it, so the page sets it back where it
  was. A misclassified comment is acceptable; a moved one is a defect. The `#![no_std]` case is
  read as detached documentation under `#29`, which leaves it in place.

- **#33.** **A Rust inner doc inside a body is read at its `b` place, detached, and gives no
  owner an `a`** (Roy, 2026-10-23, shown `mod shapes {` / `//! Shapes on the board.` and asked
  whether the `//!` is the module's docstring or part of the gap's `b` place).

  *"I feel putting that as the b place is the better answer. It keeps things consistent and
  makes reseting things easier. I might have to change my mind later if other languages cause
  similar issues so leave a note somewhere but for now documentation is also only found where
  it is normal and expected to be found and the agents can fix the comment if it is ambiguous.
  Also keeping the displaced docs warming allows the task agent to ask the human if an agent
  want to move the lines"*

  **What it settles.** An inner doc (`//!`, `/*!`) inside an inline module or function body is
  an ordinary comment at the `b` place its position gives it, annotated
  `detached-documentation`, with the warning that lets the task agent ask the human before a
  role moves it. The owner's `a` is empty. A file-level inner doc on the file's first code line
  is still the file's `a0`. Documentation is held at an `a` only where the language normally
  puts it, and the roles correct a comment whose kind is ambiguous.

  **Open to revision.** Roy expects to revisit this if another language's reader meets the same
  shape -- documentation held inside the body it documents -- and the `b` answer stops being
  consistent across languages.

## Vocabulary

- **#1.** **The metaphor is EDITORIAL, and a new term is checked against the register BEFORE it is
  proposed** (Roy, 2026-08-16). `jurisdiction` -> `remit` is the standing example of a term
  checked for collisions and never for register.

- **#2.** **Stage 2 `ANNOTATE` became `COLLATE`** (Roy, 2026-08-17). **SUPERSEDED by #10.**

- **#3.** **`PAGINATE` is refused for stage 2** (Roy, 2026-08-23: *"the way I have used in the past
  is by taking something that can print infinitely and split it into pages"*). Stage 2 splits
  nothing -- the division arrives from the filesystem. ! Any term whose meaning includes REFLOW is
  disqualified before asking what it splits, because this system may never move content.

- **#4.** **The census supplies a BINDER of pages; the cues are sticky notes on the page edge**
  (Roy, 2026-08-23). *"Like an overly diligent person, we also sticky-noted the places where we
  might want to insert text explicitly."* Chosen over `portfolio` on UPDATE-IN-PLACE rather than
  on order: a portfolio holds finished work, a binder exists to have one page replaced.

- **#5.** **`leaf` is retired; there is no leaf in the model** (2026-08-23). A leaf is one sheet
  carrying two pages, so it could be neither the page nor a cue. Both shipped senses were wrong,
  and `folio`'s definition -- *"a leaf's number in publishing, which is what it is here"* -- was a
  false equivalence that shipped to reviewers.

- **#6.** **`Foliation` needs no exotic noun; completeness lives in the PRACTICE** (2026-08-23).
  `cadastre` was the exact word for *a contiguous list of addresses whether occupied or not* and
  is refused: it is land-law register, the neighbourhood `jurisdiction` came from. An overly
  diligent person tabs every place they might insert, so *every cue on the page* is already the
  full enumeration.

- **#7.** **A name reinvents line numbers if it implies POSITION MEASURED FROM A START** (Roy,
  2026-08-23, asked as a guard: *"I don't want the line-numbers creeping in again"*). `index`,
  `sequence`, `ordinal` fail it. ! `b3` passes despite being the fourth gap, because it is
  assigned by walking CODE, and code does not move when prose is edited.

- **#8.** **A quoted span is exempt from the retired-word gate, and never in a file an agent is
  handed** (Roy, 2026-08-23: the exemption is for *"the specific doc files that could have old
  references"*, and there is *"strict no mistakes even quoted in the agents files"*). A ruling is
  quoted in the words it was made in; quotation marks do not stop a word reaching an LLM's
  attention. The line is the file suffix: `.md` and `.toml` are read by agents or emitted from
  and get no exemption, `.py` holds the engineering record. **Measured at adoption:** 31 `foli*`
  uses remained in the shipped tree, all in `scripts/*.py`, all inside quotations, none in
  `agents/`, `SKILL.md` or `references/`. ! That count is a fact about the day, not a reason the
  rule holds -- the gate's own comment said *"which is why strict costs nothing"* and was cut for
  giving a later reader grounds to relax the rule as soon as the number moved.

- **#9.** **`leaf` is retired in its PAGE sense and kept in its IMPORT-GRAPH sense** (Roy,
  2026-08-23). One sheet carries two pages, so it was neither the page nor the cue. The graph
  sense is Roy's own term from 2026-08-22 -- *"Constants.py is the ultimate leaf"* -- and
  `leaves` is an ordinary English verb besides. Declared as polysemy in `vocabulary.md`.

- **#10.** **Stage 2 is GATHER; #2 is superseded** (Roy, 2026-08-23: *"I think stage 2 is Gather
  -- it is what finds all of the files and puts them in the binder."*). Gathering is the binder's
  own word for collecting sheets into sequence, and every other stage name is an act. ! It frees
  `collate` for its trade meaning -- transferring every hand's marks onto one proof.

- **#11.** **The one who rules on the collated marks is the `copy chief`, and it gets its own
  agent file** (Roy, 2026-08-23: *"copy chief works. We will want to have a specific agent file
  for that separate from the task agent."*). `editor` was the obvious word and collides with
  `editorial role`, which `vocabulary.toml:54` already defines as one of the four reviewers; in
  the trade the copy chief rules over the copy editors' marks, one level above the four hands.
  !! **THE RULING CARRIES A SHAPE AND NOT ONLY A WORD.** Stage 5 APPLY is the task agent deciding
  today, which is why `vocabulary.md` recorded the role as *"unnamed, and there is no module"* --
  a job with no artifact can be given nothing, told nothing and checked for nothing. ! `verdicts.py`
  is NOT the copy chief: it collates and rules on nothing by design, so its own rename goes to
  `collator.py`.

- **#12.** **A mark carried into the text is `taken in`** (Roy, 2026-08-24, ratifying it: *"also
  fits the common use of the word"*). *Taking in corrections* is the compositor's own phrase for
  making the marked changes on a proof, and ordinary English *take in* is to absorb -- so it reads
  correctly with or without the trade. It is the counterpart to `stet`, and the two answer
  different questions: `taken in` is mechanical and per-mark, `stet` is the copy chief's and only
  where two roles disagreed.

  !! **`settled` WAS PROPOSED AND MEASURED OUT.** Roy's criteria were *"close to set but not
  confused with set"* and *"not overly generic like set"*; the shape is right and the word fails
  the second. MEASURED 2026-08-24: `settle` appears **94 times across 19 shipped files, and 35
  more in `docs/`**. ! Two are collisions with the neighbouring concept -- `re-review.md:139`
  already writes *"a paragraph stage 5 settled"*, which is the `stet` case, and `SKILL.md:68`
  lists `query` as **unsettled**, an axis about whether a QUESTION is open. **`taken in` returns
  zero.**

  ! **The measurement is the point, not the verdict.** The register rule asks that a candidate be
  checked BEFORE it is proposed; this is what that check returns when it is run, and it took one
  `grep`.

- **#13.** **`annotation` is the BINDER's sticky note, and only one thing in this system may
  carry the word** (Roy, 2026-08-24: *"Sticky notes for making the pages pages for important
  information. Directly relevant. May need a different term than annotations though or the other
  annotations get different terms"*, then: *"Only one is allowed"*). It goes to the binder.
  **SUPERSEDED by Process #273.**

  !! **IT WAS SETTLED BY EXPERIMENT RATHER THAN BY ARGUMENT, which is new here.** Roy: *"Can you
  give a couple of subagents a record and then split one and give it one annotation labeled as
  annotation and one labeled as sticky_note and ask it to use it to determine something about
  the record? Looking temporarily for what gets the concept across best while it is easy."*
  MEASURED 2026-08-24, **3 agents per arm on identical records differing only in the key**:
  `annotation` was read as a fact ABOUT the record by all three; `sticky_note` was read by two of
  three as something a HUMAN had left, and one discounted it as informal. ! Roy: *"I am glad we
  tested it first."*

  ! **A TERM THAT AN AGENT READS IS TESTABLE ON AGENTS**, and the test cost one message. The
  register rule says check a candidate before proposing it; this is a second check, for a word
  whose whole job is to be understood by a reader that can be asked.

  !! **AND IT LEAVES A DEBT: the three OTHER users of the word need names.** The lexer's three
  are **errors**, not notes -- Roy: *"if it is errored now we already have a broken system"* --
  and go to `TODO/exception-hierarchy.md`. **The collate-step message is UNNAMED**, deliberately:
  Roy asked for *"a name, don't need what it looks like yet. Because it isn't an annotation"*,
  and nothing has been ruled.

- **#14.** **THE WRITE SIDE HAS THREE CONTAINERS AND THEY MIRROR THE READ SIDE'S** (Roy,
  2026-08-26: *"like the binder we have three levels of containers -- paragraph, page, binder. We
  have to be able to unwind the alterations pretty close to the same way."*).

  | level | READ | WRITE |
  | --- | --- | --- |
  | one place | row | **alteration** |
  | one file | page | **schedule** |
  | the whole | binder | **docket** |

  !! **`alteration` SUPERSEDES `notations`, AND `Process: #25` IS THE RULING IT REPLACES.** That
  entry stays as written. The stand-in was named knowingly -- Roy, 2026-08-25: *"It is a prototype
  or stand in for what might need to be built ... We need the shape not the concrete
  implementation"* -- and the defect it was filed against is
  `TODO/notations-collides-with-annotations.md`: one letter from `annotation`, in an adjacent
  area, both meaning marks attached to a paragraph.

  !! **THE INSTINCT WAS RIGHT, WHICH IS WHY IT COLLIDED.** Roy: *"if I was writing between the
  lines with marks in red pen I think of those red marks as notations."* The trade calls those
  **proof correction marks**, and `mark` is already defined here as *"what stage 4 emits: one
  role's ruling on one paragraph."* The word was reaching for something the register had. What
  needed naming was the desk's OUTPUT, and a change to type already set is an **alteration**.

  ! **`docket` IS THE PRINT-PRODUCTION WORD** for the instruction paperwork that travels with a
  job -- the container, which is the level being named. It was weighed and rejected earlier the
  same day as a name for the CHANGES; at the container level it is the apt one. `jacket` and
  `wallet` are the same idea and free, but `jacket` collides with a dust jacket.

  ! **THE SHA SITS ON THE SCHEDULE**, because it is a fact about one file read once. That is what
  lets the docket replace the binder in the write path outright -- `Process: #24`'s intent made
  literal: *"besides reading the sha and file path/name you should not be assuming any binder
  things make it this far."*

  ! **NONE OF THE FOUR ENTERS `references/vocabulary.toml` YET.**
  `check_vocabulary.check_complete` counts a definition no role is given as a hole (`NO
  RECIPIENT`), so the shipped register would go red. They live in `docs/vocabulary.md` until a
  role's own prose uses one -- the same reason `binder` has never been in it.

- **#15.** **`library` IS EVERY FILE IN THE PROJECT UNDER REVIEW, and NEVER this program's own
  parts -- those are packages, sub-packages and modules** (Roy, 2026-08-27, in two halves:
  *"Strike `library` because that is not the word I would have used at any point in time for the
  concept. I have consistently used the words package, sub-package, module. Those are the Python
  terms for them and I will always stick to the Python terms for those concepts referring to the
  internal program."* and then *"I do think library has a useful definition in the system. It is
  all of the files in the project being reviewed."*).

  !! **SO THE LIBRARY IS THE POPULATION AND THE BINDER IS THE SELECTION.** That names something
  this system needed and did not have: **the set of things a mark MAY address.** An `add` or a
  `move` destination may cite a page the binder never carried -- it is still in the library --
  which is the constraint Roy stated the same day: a destination must be addressable, *"not
  necessarily in the binder."*

  ! **AND IT RETIRES THE WORD `external` FOR THIS.** A code file censused mid-run is not external
  to anything; it was on the shelf all along. What is true of it is that THE ROLES NEVER SAW IT,
  which is a fact about the binder rather than about the file.

- **#16.** **THE BINDER'S SECTION FOR A PAGE TAKEN FROM THE LIBRARY MID-RUN IS `pulled`** (Roy,
  2026-08-27: *"Pulled works. I like it."*). Three sections: `pages` -- what the roles reviewed;
  `pulled` -- taken from the library during the run because a mark needed it, same shape and same
  `page_for` call; `references` -- documents, addressed `path:line`.

  ! **THE NAME IS THE ACTION, FROM ROY'S OWN SENTENCE**: *"an external program file should get a
  `page_for` pull."* ! `consulted` was rejected for asserting read-only -- a `move` destination may
  land in `pulled` -- and `late copy`, the trade's term for copy arriving after setting began, for
  framing lateness as a fault when the page arrived exactly when the finding did.

  !! **A SECTION RATHER THAN A PER-ROW FLAG**, and the reason is the same one that nested the
  docket: a flag is a fact repeated on every row that has to be kept true, while a section states
  it once and cannot drift.

  ! **OPEN: WHETHER THE DOCKET MIRRORS THE SPLIT.** A docket page carries `path`, `sha` and its
  alterations, and by then the provenance question is settled -- but a write chain about to set a
  page NO ROLE REVIEWED may want to know that before it does. Unruled.

  !! **WHY THE SECTIONS EXIST AT ALL, AND IT IS MEASURED HARM RATHER THAN TIDINESS.** Roy,
  2026-08-27: *"one of the problems that the original runs had was they couldn't modify out of the
  original binder. That caused them problems with the quality of recommendations they could do
  because leaving incorrect statements elsewhere made already bad worse."*

  ! **THE HARM IS NOT AN UNFIXED DEFECT; IT IS A DISAGREEMENT THE RUN CREATED.**
  `TODO/correcting-one-copy-strands-the-reference-copy.md`, raised 2026-08-17, states it: *"A run
  corrects a claim in a file under review, and the same claim in a REFERENCE ONLY file keeps the
  old text. Nothing may target the reference file, so the run ships a disagreement it created."*
  Roy then: *"leaving stale documentation behind references just asks to make these harder to
  trace down later."*

  ! **BEFORE the run, two copies agree and are both wrong -- a reader gets one story. AFTER, they
  disagree and nothing says which is current.** A partial correction is worse than none, and a
  role that can see the second copy but not reach it is forced to choose between the two.

  !! **SO `pulled` AND `references` ANSWER THAT TODO, AND BY A DIFFERENT ROUTE THAN IT PROPOSED.**
  Its mechanism was `REFERENCE CONCERNS` -- a channel for *someone should fix that*, recorded in a
  spec and never shipped. The sections let the run REACH the second copy instead of reporting it.
  ! That TODO is `agents`-owned and `decision-needed`; whether the channel is still wanted
  alongside the reach is Roy's.

  !! **THE WORD WAS NEVER HIS, AND IT ENTERED THROUGH `Process: #12` -- AN ENTRY ATTRIBUTED TO
  HIM.** MEASURED 2026-08-27: no quotation from Roy anywhere in this tree contains it. From that
  entry it spread to **16 sites**, ten of them identical banners in `commands/*.py`. Struck the
  same day.

  ! **NARROWED, NOT RETIRED.** Two shipped files use the word correctly, of the standard library
  and of a third-party package, and `check_retired` scans `plugins/` -- so retiring it would
  refuse correct prose. `docs/vocabulary.md` carries the declared split.

  !! **AND `Process: #12` OVERSTATED ITS OWN QUOTATION IN A SECOND WAY.** Its headline reads *"a
  flow calls modules; a command exposes a flow"*, but the quotation it cites is about entry points
  alone -- *"the commands run through it not through the scripts that are doing double or triple
  duty"* -- and the word `flow` is Roy's ruling of the NEXT DAY, 2026-08-25, about the read side
  being producers plus a chain. **A later ruling was absorbed into an earlier entry's headline.**
  ! The entry-point half and its measurement stand; the three-tier layering is a synthesis and is
  marked as one here rather than rewritten away.

  ! **WHAT CAUGHT BOTH WAS ROY'S MEMORY, NOT A GATE.** He said *"I don't remember making this rule
  or its justification."* Every check in the tree passed over it: the entry cites a real
  quotation, carries a real measurement -- 10 of 19 modules with a `main()`, `addresser` imported
  by 7 -- and is cross-referenced from a release plan. **This file is the audit trail, and it has
  no reader but him.**

- **#17.** **A MARK IS THE OBJECT; ITS `instruction` IS ONE OF THE SEVEN. `verdict` IS STRUCK**
  (Roy, 2026-08-27: *"I also don't like the term verdict. It doesn't seem in line and is confusing
  when it is also called a finding."*).

  ! **TWO FAULTS, AND THE SECOND IS THE ONE A GATE COULD NEVER SEE.** `verdict` is judicial on an
  editorial system -- the same register error `jurisdiction` made before it became `remit`. And it
  named the same thing twice: the object was a *finding* and its type was a *verdict*, so a reader
  had two words and no rule for which.

  !! **THE PRACTICE HAD ALREADY DROPPED IT.** MEASURED over the 2026-08-27 rounds: every role
  wrote `{"marks": [{"address", "mark", "claim", "reason", "sources", "update"}]}`. **The word
  `verdict` appears nowhere in any role's output** -- it lived only in the prototype's code and in
  the brief, which is where a term goes on being typed after everyone has stopped saying it.

  | | |
  | --- | --- |
  | the object a role returns for one place | a **mark** |
  | what it says to do -- one of seven | its **`instruction`** |

  ! **`instruction` IS THE TRADE'S, AND IT ARRIVED FROM THE FUNCTION FIRST.** A proof correction
  carries two marks: a TEXTUAL mark saying where, and a MARGINAL mark saying what to do. The second
  is the instruction -- and it is what a COMPOSITOR executes, which is a role this system already
  has. ! Register checked before proposing, per the standing rule: `ruling` (184 uses) and `call`
  (191) were refused as too loaded to take.

  ! Landed in `src/comment_review/desk/mark.py` as `Instruction` / `INSTRUCTIONS`. **The brief and
  `SKILL.md` still say `verdict` and are `agents`' to change** -- a rename there is a one-for-one
  substitution, but the surrounding sentences are not.

- **#18.** **THE TASK AGENT IS THE `managing editor`** (Roy, 2026-08-27: *"If you are leading this
  effort, you are acting as the lead editor, managing editor, or consolidator"*, confirming it
  names the task agent and not the copy chief).

  ! **IT WAS THE LAST MACHINE WORD IN AN EDITORIAL REGISTER.** Three jobs, and only two were
  named: the four **editorial roles** mark the page, the **copy chief** rules on the collated
  marks (`#11`), and *the task agent* dispatched the roles, sent the revises, decided the loop had
  converged and handed the proof to the human.

  ! **`managing editor` IS THE TRADE'S FOR THAT JOB** -- running the production process,
  scheduling the passes, deciding when a proof is done. `lead editor` is generic and
  `consolidator` describes the collator's work rather than the leading.

  !! **IT DOES NOT SUPERSEDE `#11`.** The copy chief still rules on marks at a place; the managing
  editor runs the process that ruling sits inside. Asked and answered explicitly, because a
  supersession of a ruling that carries its own reason should be recorded as one and not swapped
  in quietly.

- **#19.** **`the join` IS RETIRED. THE MODULE IS `collator.py` AND IT HOLDS TWO NAMED STEPS**
  (Roy, 2026-08-27: *"'The join' was too ambiguous. It didn't define anything and you used it as a
  shortcut that could have meant many different operations"*, and *"collator.py works not
  collate.py"*).

  !! **MEASURED, AND THE CHARGE IS EXACT: FIVE REFERENTS IN ONE WORD.** 202 live uses, carrying

  | the word meant | e.g. |
  | --- | --- |
  | the `verdicts.py` program | *"the join exits nonzero"*, *"the join's report"* |
  | linking two data structures | *"the site that joins the two halves"*, *"the doc-to-declaration join"* |
  | checking a mark against its page | `desk/mark.py`, written the same evening |
  | a git merge | *"side WINS a join"*, `census.py` |
  | ordinary English | *"the same prose joined"* |

  ! `TODO/verdicts-is-the-join.md` is named for the confusion, so the ambiguity had already
  reached the backlog.

  !! **THE TWO STEPS ARE THE TRADE'S, AND ROY SUPPLIED BOTH.** *"source-verification -- the process
  of checking facts by researching, citing, and using references"*, and *"reconciliation -- when
  you are gathering and blending changes from multiple people."*

  | step | scope | answers |
  | --- | --- | --- |
  | **source-verification** | per MARK, against the page | does the address resolve; does every `source` resolve with its `verbatim` really there; is the sentence the claim rules on really in that paragraph |
  | **reconciliation** | per PLACE, across marks | do two marks rule on the same sentence; do their edits overlap; does each edit touch what its claim named |

  ! **THE EDIT CHECK SITS WITH RECONCILIATION AND NOT WITH VERIFICATION**, because what an edit
  TOUCHES has to be computed to blend two edits at all -- so *did it touch what it claimed* falls
  out of a computation reconciliation already performs. Filing it under verification would compute
  the changed regions twice.

  ! **AND THE COLLATOR RULES ON NOTHING**, per `#11`. Reconciliation DETECTS that two marks
  collide and hands the place on; it never picks between them. So its output is decisions and
  escalations, never merged text.

  !! **WHY THE WORD FAILED IS ITSELF THE FINDING.** `join` names a MECHANISM -- two things matched
  up -- where every other term in this register names a JOB. That is the same error as `galley`
  doing two jobs and `verdict` naming a ruling: reaching for what the code does to a data
  structure instead of asking what the person doing the work is doing. ! Roy, on the trade: *"I
  would be surprised if the name of the step in the editing world is 'the join' considering that
  working with words is their thing and there has to be a better one."*

  ! **PROTOTYPE KEEPS IT.** `prototype/` is a record of how it worked, and renaming inside a
  captured record makes it describe something that never happened.

- **#20.** **THE REVISE IS A CONFLICT DIFF, IN `diff3`, AND ONLY `correct` AND `patch` COME BACK**
  (Roy, 2026-08-27).

  **THE ARTIFACT IS A DIFF.** *"Your training has made you pretty good at reading a git diff and
  using that to show the conflict would probably be useful. The diff could go right back to the
  editor for a new mark immediately."*

  !! **`diff3`, WITH THE BASE, AND THE TWO-SIDED FORM IS REFUSED.** MEASURED on a real merge: two
  roles edited DIFFERENT lines of one paragraph, and the two-sided render showed each side
  differing from the other in BOTH lines -- so a reader cannot tell which line either role
  touched. With the base present it is immediate. ! **The two-sided form is structurally incapable
  of separating a real conflict from two composable edits in one hunk**, which is the exact
  distinction reconciliation exists to make.

  ! **AND THE BASE IS WHAT KEEPS SOURCE-VERIFICATION WORKING ON THE RETURN.** A `claim.false` is
  checked VERBATIM against the paragraph; a role ruling on a two-sided conflict has no stable text
  to quote, only two candidate rewrites.

  **ONLY `correct` AND `patch` MAY COME BACK.** Roy: *"it wouldn't make sense to litigate again.
  Patch and correct can merge any two diffs together."* !! **THAT SET IS ALREADY A ROW PROPERTY**
  -- `rules_on_text` is exactly `['correct', 'patch']` in `desk/mark.py`, so the constraint is
  derived and cannot drift from the table. Placement was settled by `ownership-context` in round
  one and existence by `drop`/`add`; only the wording is still open.

  **ANY NEW MARK RELITIGATES.** Roy: *"The conflicting agent ruled on a one set of results and
  picking the new mark changes what that ruling meant. Any new mark goes back because of that. You
  can't know if the agent would agree with whatever the update was."* ! Same logic as testing
  convergence on the CLAIM SET: an answer given against a state is stale once the state moves.

  | role A | role B | outcome |
  | --- | --- | --- |
  | a new mark | anything | **another round**, always |
  | holds | holds | the **copy chief** -- both have declared they disagree, so sending it back buys nothing |
  | holds | withdraws | the held claim, mechanically `taken in` |
  | withdraws | withdraws | pick one, revise double-check, mechanically `taken in` |

  ! **THE ROLE'S TWO NON-MARK ANSWERS NEEDED A WORD** -- `stet` is copy-chief-only (2026-08-24)
  and `taken in` is the compositor's, assigned mechanically, so neither is a role's to emit.
  **ANSWERED BY `#22`**: they are `hold` and `withdraw`, and they are explicit.

- **#21.** **A `query` ON A REVISE SPLITS BY SHAPE, AND REASONING IS SHARED FROM ROUND TWO ON**
  (Roy, 2026-08-27).

  | shape | what happens |
  | --- | --- |
  | `human-review-necessary` | **raised to the human BEFORE the write flow sets any text.** The copy chief surfaces it immediately and fills in the alteration directly |
  | `unable-to-determine`, another role holding a mark | revise **with the context of the question** |

  !! **AND THE OTHER ROLES' REASONING IS SHARED, WHICH REVERSES THE EARLIER DESIGN.** Roy: *"I
  know you seem to want to keep their reasoning to themselves but humans wouldn't do that. They
  would sit in a room and discuss it until they either stated they couldn't come to an agreement
  or they would agree and write it down. Besides the first round I don't think isolation buys
  accuracy over group-think. No new ideas in no new concepts out."*

  ! **THE ISOLATION WAS BUYING SOMETHING AT DISCOVERY AND NOTHING AFTER IT.** Blind-parallel
  review stops a role anchoring on a finding it has not yet made. By the revise both positions are
  filed and on record, so nothing new can be generated -- what withholding prevents there is
  resolution.

  ! **AND THE REVERSAL IS CHECKABLE RATHER THAN HOPED.** A role that re-read the code carries new
  `sources` or a `ran`; one that agreed with the argument carries only prose. **So capitulation
  and re-verification are already distinguishable in the fields**, and the failure this change
  could introduce is measurable. ! MEASURED 2026-08-27, under the withholding rule: 2 of 3
  converged in one pass and the roles re-verified rather than deferring -- one re-traced a
  dispatch chain and re-grepped the tree, one declined an invitation to widen its own finding.

- **#22.** **A DIFF-MARK CARRIES ONE OF FOUR, AND ALL FOUR ARE WRITTEN DOWN** (Roy, 2026-08-27:
  *"I would prefer the explicit hold/withdrawn/patch/correct marks"*).

    hold        my mark stands
    withdraw    I retract it
    correct     a revised claim -- relitigates
    patch       revised wording -- relitigates

  ! **PRESENT TENSE, AND THE PAIR IS `hold`/`withdraw`.** Roy, 2026-08-27, on `withdrawn` and
  `held`: *"The other pair are past tense and not quite right for agents actively negotiating."*
  A participle names a settled state; these name an act being taken now. ! It also matches the
  seven, which are bare verbs -- `clean`, `drop`, `add`, `move`.

  ! **AND `forwarded` WAS CONSIDERED AND REFUSED**, on Roy's own doubt: *"it also has implications
  that it is the first time to make the claim."* **To PUT FORWARD a claim introduces it**; the
  pair here acts on a claim already filed. ! And in a system that escalates to the copy chief and
  raises to the human, `forward` reads as *routed onward* -- two plausible readings meaning
  opposite things.

  !! **THE REASON IS THE ANTI-DECISION DECISION, AND IT IS THE RULING'S WHOLE POINT.** Roy:
  *"Inferring the decision from lack of decision means that the agents get to do the human failure
  of the anti-decision decision. Where we allow undecided things to continue effectively making
  the decision to keep the status quo."*

  ! An inferred `withdraw` is indistinguishable from a role that never answered, so the status
  quo wins by default and **nobody is on record as having chosen it.**

  !! **THIS IS THE SAME RULE THIS REPO HAS NOW LANDED THREE TIMES**, and each time the fix was to
  make the null answer something a hand must WRITE:

  | where | the silence that was doing a decision's work |
  | --- | --- |
  | `TODO/` | *"a check box not-marked is left as something todo, even if it was superseded"* |
  | `clean` | it was optional, so *read it and found nothing* and *never looked* were one absence -- ruled back to mandatory |
  | a diff-mark | an unanswered place would read as a withdrawal |

  !! **AND THESE FOUR ARE NOT AN ADDITION TO THE SEVEN.** A diff-mark is a DIFFERENT ARTIFACT
  answering a different question -- *does your finding still stand* rather than *what is wrong
  with this page* -- so it carries its own closed set. The seven stay seven. ! `correct` and
  `patch` appear in both because they are the two that `rules_on_text`, which `#20` derives from
  the row rather than listing.

  ! **A `query` RAISED AT REVISE IS A HUMAN QUERY, AND IT MEASURES SOMETHING.** Roy: *"If after
  the revise round one raises a query that is only a query to the human. The text has become
  ambiguous and probably should have had the query mark from the first round."* ! A role that has
  seen both readings and still cannot resolve it has exhausted what another agent could add. **So
  queries first raised at revise count round-one OVER-CLAIMING** -- the failure direction opposite
  to the one coverage measures.

- **#23.** **A TEST'S EXPECTATION COMES FROM SOMEWHERE THE CODE UNDER TEST CANNOT MOVE** (Roy,
  2026-08-28: *"Tests that test themselves are not useful tests."*).

  !! **MEASURED THE SAME MORNING, ON A SUITE WRITTEN THE NIGHT BEFORE.** `tests/test_mark.py`
  built every case from `INSTRUCTIONS` -- the table it was checking -- and its own docstring
  called that a virtue: *"built from `INSTRUCTIONS` rather than from a literal, so a row change
  moves the test with it."* **47 tests passed over a gate that refused two marks written from the
  shipped brief verbatim**, an `add` carrying `claim.anchor` and a `query` carrying `claim.shape`.

  ! **AND MUTATION-CHECKING HID IT RATHER THAN CATCHING IT.** Six of seven mutations were caught,
  so the suite looked sound. Breaking the code broke the test because BOTH SIDES MOVED TOGETHER --
  **a check can bite and still ask the wrong question.** `docs/gates.md` says *"could the check
  fail"*; this is the case that says *could it fail for the right reason*.

  !! **THE DISTINCTION IS INPUTS AGAINST EXPECTATIONS, AND `tests/README.md` ALREADY DREW IT** --
  *"Pages come from `page_for` over real source, binders from `bind`; a literal appears only where
  malformed IS the input."*

  | | |
  | --- | --- |
  | **inputs** from reality -- a real page, a real binder | correct, and what the suite does |
  | **expectations** from the implementation | circular -- it can only confirm |

  ! The failed test took BOTH from the table. **Deriving an input from real code is using reality;
  deriving an expectation from the implementation is asking the implementation whether it agrees
  with itself.**

  ! **WHERE AN EXPECTATION MAY COME FROM**: the shipped prose that states the contract, a
  recorded run's real output, or a literal a human checked. Never the module under test.

- **#24.** **`collate` CARRIES TWO TRADE SENSES; THIS SYSTEM USES ONE AND DECLARES THE OTHER**
  (2026-08-28, designing the staged flow).

  | sense | trade | ours |
  | --- | --- | --- |
  | **gathering and blending changes from several people** | copy desk | **`collator.py`.** Ruled in `#19`, and the one this system means |
  | **comparing two states of one text to find where they differ** | bibliography -- the Hinman collator | **not used.** The command that does this is `taken_in` |

  ! **THE SECOND SENSE FITS THE NEW COMMAND EXACTLY**, which is why it is written down rather than
  left to be rediscovered: a session reaching for the obvious word would give `collate` two
  meanings, and **the undeclared one is the defect** -- not the ambiguity, which is a fact about
  English that predates this repo.

  ! **`taken_in` IS NOT A NEW TERM EITHER.** `#12` ratified it 2026-08-24 -- *"A mark carried into
  the text is `taken in`"* -- so the command is named for the question it answers: what has been
  taken in on this page before I arrived.

- **#25.** **A CLOSED SET IS A `StrEnum` AND THE CLI PUBLISHES IT** (Roy, 2026-08-28, on an agent
  file telling a role to write `"outside my role"` where the gate takes `outside-my-role`): *"Should
  be a StrEnum with an appropriate flag on the cli to make it work"*, and *"Same for all of the
  other flags and input definers."*

  ! **THE MEMBER, ITS `__str__` AND ITS FLAG ARE RELATED BUT NOT IDENTICAL**, and Roy named the seam
  himself: *"You know that the difference between `QueryEnum.OUTSIDE_MY_ROLE` And its `__str__` And
  the flag `--outside-my-role` All have to be related but not exact. And while I don't usually like
  monkeying with `__new__` You can always slide that in the middle to make
  `QueryEnum("outside-my-role")` work."*

  ! **AND A CLI FLAG HAS NO MISSING CASE** (Roy, same day): *"If it is a cli flag there is no
  missing it is a true and it gets set. I don't think checking if it is close earns anything other
  than telling us that we can program correctly."* A near-miss check was proposed and refused.

  ! **THE CONVENTION ALREADY EXISTED AND `desk/` NEVER GOT IT** -- `reading/series.py` holds
  `Kind(StrEnum)`, whose docstring records the same failure repeating. `Process: #38` is the
  companion rule: an enum member gets no second name.

- **#26.** **`prototype/` IS NOT AN AUTHORITY FOR WHAT THE GATE OWES** (Roy, 2026-08-28): *"Why are
  you talking about code in `prototype/original/`? And fixing things based upon something in
  there?"*

  ! **WHAT THE GATE OWES COMES FROM THE SHIPPED PROSE A ROLE READS**; how a dead module happened to
  do it is archaeology -- *"Nothing imports it, nothing ships it, it does not run."* ! The TESTS
  were already right, every expectation coming from the brief or a checked literal. **It was the
  REASONING that leaned on the record**, which is worse in a plan than in a test, because a plan is
  what the next person reads.

- **#27.** **`change` IS THE UPDATED PARAGRAPH AS RAW TEXT** (Roy, 2026-08-28): *"I don't want to
  have to figure out indentation again or comment style. All of the agents can read the page again
  on their own."* A seeded row carries `raw_text` -- the paragraph, not the page -- so an edit
  round-trips to the root's exact bytes, indentation and comment markers included.

- **#28.** **THE MIDDLE HAS FOUR CONTAINERS, AND THE ONE THAT WAS MISSING IS THE ROLES LEVEL**
  (Roy, 2026-08-29).

        master_proof
          +-- edit_copy        one per role; one per SHARD under fan-out
                +-- sheet      one per page
                      +-- mark one per place

  ! **`master_proof` HOLDS `edit_copies`, NOT SHEETS DIRECTLY.**

  !! **WHY THE LEVEL EXISTS.** Roy: *"The got the binder - they copied the pages from the binder
  and built their own binder to make up ... this is their edit_copy - the emit the sheets
  (pages-with mark) which are just the marks with addresses because we don't have to carry the
  duplication in a computer program. the master proof holds the edit_copies."* ! `binder` and
  `docket` have no roles level: one goes out, one comes back, and in between there are N marked
  copies. *"They are separate containers, and calling each of them as having a `master_proof`
  would be incorrect."*

  !! **`sheet` CHANGES SENSE, AND THE OLD ONE IS IN SHIPPED PROSE.** It named the PER-ROLE
  container -- `flows/marks.py` opens *"Hand a role a sheet to fill"*. It now names the PAGE-UNIT;
  the container is `edit_copy`.

  !! **THIS ENTRY CLAIMED `SKILL.md` USED IT NINE TIMES THAT WAY, AND THAT WAS FALSE.** MEASURED
  2026-08-29 while task 3 did the rename: `SKILL.md` has 11 lines containing `sheet` and **every
  one is the STYLE SHEET**, a separate term `vocabulary.toml` already declares. **None is the
  per-role container**, so no agent-facing file needed renaming at all.

  ! **HOW THE FALSE COUNT WAS MADE: the word was counted and every hit read as the container
  sense.** That is mention-not-use -- the same trap this repo hit three other times the same day,
  in a substring gate for `proof_setter.run(`, in an `os.path` sweep, and in a scratch check for
  `galley`. ! It is corrected rather than deleted: a false measurement that is quietly removed
  teaches nothing, and this one names its own mechanism.

  ! **`edit_copy` BECAUSE THE REGISTER IS THE COPY DESK, NOT THE BINDERY.** Roy: *"it isn't
  overloaded with the other copy's it is adjacent and explicit."* This file already records that
  the binder is *"a 3-ring binder full of stuff not binder as the person who bounds books"*, and
  cut a justification reaching for the bookbinder's `gathering` -- so `gathering` and `sheaf` were
  already out of register.

  ! **`master proof` WAS ALREADY HERE, LISTED AS UNNAMED** -- *"the single copy every mark has
  been collated onto"*, whose only producer was `verdicts.py`, which left for `prototype/` on
  2026-08-25. The object went with it.

  !! **AND THE SHEET CARRIES THE SHA, WHICH BREAKS A SEAM BEFORE IT OPENS.** Roy: *"it also lands
  us a place to copy the page shas from so we are not reaching into the binder to get it. That
  breaks the only current read-write link coupling in the system."* ! The coupling is PROSPECTIVE:
  `proof_setter` stopped taking a binder on 2026-08-26 (`Vocabulary: #14`), and nothing builds a
  docket yet -- a flat `edit_copy` would force that emitter to reach back for every sha. ! **NOT
  EVERY BINDER READ IS COUPLING**: `collator.known_addresses` must keep reading it, because
  checking that a role did not invent an address has to be asked of the authority.

- **#29.** **THE COPY CHIEF'S THIRD ACT IS `recast`** (Roy, 2026-08-30, ratifying it in two
  words: *"recast works"*). The chief has three, and they are not the role's four:

    taken_in    a role's text is carried into the page
    stet        the original stands; the correction is declined
    recast      the chief's OWN prose, replacing every side

  !! **IT EXISTS FOR THE CASE THAT SHOULD NOT ARISE.** Roy, 2026-08-29: *"the
  chief-composes-by-hand needs to be available no matter what ... `copy-chief-edit --sheet x
  --mark-address b3 --replace "Resolved New Prose"` which is different than stet or taken_in ...
  This should never happen but..."* ! **A path with no answer is where a run stops dead**, so the
  branch nobody expects to take is the one that must exist: no clean composition, or genuine
  disagreement where neither side is right and neither can be made right from its own statement.

  ! **AND IT IS THE LAST RESORT, NOT THE MECHANISM.** Two `hold`s on DISJOINT spans compose
  ARITHMETICALLY -- `hold` already says *my mark stands*, so two of them are already saying both
  are true, and `Process: #22`'s four need no fifth. `recast` is reachable only when that
  composition REFUSES. ! The ordinary path leaves the chief transcribing nothing, which matters
  because a derived composition can be re-derived and was set by BOTH roles, where a hand
  transcription attributes to the chief, who wrote none of it.

  ! **THE WORD IS THE TRADE'S**, for rewriting a passage in a different form, and it was reached
  by the method this repo requires -- name the job by what it DOES, then look for publishing's
  word for it. ! `stet` is still an open `agents` ruling
  ([`no-mark-for-let-it-stand`](../TODO/no-mark-for-let-it-stand.md)), so two of the chief's
  three are named and one is not yet filed.

- **#30.** **THE COPY CHIEF'S `edit_copy` IS THE SAME SHAPE, AND THE CHIEF STEP IS A FOLD** (Roy,
  2026-08-30): *"I felt (maybe wrongly) that these would end up being the same shape and the
  master-proof would go from multiple edit-copies to one edit-copy in the copy-chief step."* **Not
  wrongly.**
  **The round tally is SUPERSEDED by Process #275.**

      master_proof { edit_copies: [ role_a, role_b, role_c, role_d ] }
          -> gather / places / reconcile  ==> Reconciled(settled, escalations, rereads)
          -> the chief: taken_in | stet | recast
          -> edit_copy { role: "copy-chief", sheets: [...] }     ONE. Same shape.

  !! **BECAUSE IT IS THE RESULT OF THE FOLD, NOT A WORKSPACE DURING IT.** After the chief acts
  every place has exactly ONE answer -- a settled place keeps its mark, an escalated one becomes
  `taken_in`, `stet` or `recast`, a re-read one becomes the composed text. One mark per place is
  an ordinary `edit_copy`.

  !! **AND IT IS WHY `docket_from` TAKES ONE ARGUMENT.** It transcribes an ordinary `edit_copy`;
  nothing about the chief's is special.

  ! **A PLAN STEP PROPOSING THREE STATES ON AN ENTRY -- `settled`, `escalated`, `reread` -- IS
  STRUCK.** Those are the INTERMEDIATE, and the intermediate already has a type:
  `desk.collator.Reconciled`. Writing them onto entries would have been a second representation
  of something that exists.

  ! **THE ROUND TALLY GOES ON THE CONTAINER, NOT THE MARK.** The chief's copy from round N is the
  input to round N+1, so the count rides the envelope -- `{"rounds": {"m.py@b1": {"composition":
  1, "conflict": 0}}}` -- and the mark's seven fields stay seven.

  !! **THE CONTAINERS GET A TYPE IN `desk/`, NOT A MARKDOWN SOURCE, AND THE DISTINCTION IS WHO
  AUTHORS THEM.** Roy: *"They need a place somewhere in the desk/ folder."* `docs/the-mark.md`
  exists because **an agent authors a mark**, so its shape must be published to a role and cannot
  live only in code. **No agent ever authors a container** -- `seed`, `fan` and `gather` build
  them -- so the type IS the definition, the way `desk/mark.py` defines `Mark`.

  ! **AND THE SHAPE HAS BEEN CODE-ONLY UNTIL NOW**, at `flows/marks.py:36` and `desk/mark.py:318`,
  which is the state `the-mark.md`'s own header calls out: *"the shape had no owning file, and
  something else became the spec."* The ordinary `edit_copy` is real and shipping -- 60+ uses
  across eight modules; the chief's was an idea with one mention in `src/`, a comment saying the
  copy chief is out of scope.

- **#31.** **`row` IS RETIRED, AND NOTHING WAS EVER AUTHORISED TO KEEP IT** (Roy, 2026-09-02:
  *"That was strictly not authorized and was supposed to be retired at the same time as the
  paragraph name. There was no authorization to keep anything as a row."*). It goes everywhere --
  as a type, as a JSON key, and in prose. The word this system has for one place is **paragraph**.

  !! **AN UNAUTHORISED EXEMPTION HAD BEEN WRITTEN INTO `docs/vocabulary.md` AND WAS GOVERNING.**
  It read *"`row` IS NOT RETIRED, because it was never a term -- it is the name of a key in a JSON
  file, and it stays that."* Nobody ruled that. It sat one paragraph below the record of Roy
  catching the same invention -- *"So you invented a term 'row' for something that is a
  Paragraph"* -- which is what `BinderRow` and `BinderPage` were deleted for on 2026-08-31
  (`1d9314d`).

  !! **AND THE GATE COULD NEVER HAVE CAUGHT IT.** `scripts/check_vocabulary.py`'s `RETIRED` dict
  is hand-maintained -- `block`, `blocks`, `pcst`, the five folio terms, `join`, `verdict`,
  `verdicts` -- and **has no `row` entry**, so no shipped file was ever tested for the word. The
  exemption above then supplied a reason for the gap, which is what made it read as deliberate.
  ! This is worse than a gate edited to pass: a gate that never held the entry, with prose
  explaining why that is correct.

  ! **MEASURED 2026-09-02: 137 occurrences across 24 files in `src/`**, in at least three senses
  -- `class Row` at `desk/mark.py:155` with `INSTRUCTIONS: dict[Instruction, Row]`; the `rows`
  wire key that `binder/page.py` serialises and reads back; and prose calling a paragraph *"the
  binder's row"*. `Row` justifies itself by citing `docs/the-mark.md`'s own *"four classifier
  columns"* and *"seven row flags"* -- prose using the word, offered as authority for taking it.

  ! **THE `RETIRED` ENTRY LANDS WITH THE RENAME, NOT BEFORE IT.** Roy, the same day: the record,
  the correction and the filing are *"the correct thing until we can get through the outstanding
  todo contradictions"*. Adding the word to the gate today turns it red across 24 files with no
  rename behind it. Tracked in `TODO/row-was-never-retired.md`.

  ! This log's own `Addressing: #12` and `#16` carry the word in their titles -- *"A census row
  carries SIX fields"*, *"`anchor_num` LEAVES THE ROW"*. They are the record of what was decided
  and are not rewritten; the rename covers live prose.

- **#32.** **`re-review` IS RETIRED FOR `revise`** (Roy, 2026-09-04: *"Yes the
  're-review' should be retired for revise"*), on this file's own row for the word.

  **The row was stale and pointed the trade's word at the wrong thing.** `vocabulary.md`
  listed `revise` under *"none is adopted"* and glossed ours as *"a re-review round"* --
  while `flows/revise.pull`, `Pulled.revise` and `read_from.revise` had already adopted it,
  in exactly the printer's sense: the second proof, pulled after the marked corrections
  have been set. Stages 5b and 6b set a galley of the edited text, census it, and send it
  back to the roles that ruled -- that IS pulling a revise and reading it. One word, one
  thing: **a revise is the corrected state pulled for re-reading, and 5b and 6b are
  revises.**

  ! **THE DiffMark CYCLE IS NOT A REVISE.** It runs inside one stage's collate, before any
  pull, and `round` is already taken by `distribute`-then-`collate` (this file's `#`
  entry at `vocabulary.md:120`). It needs its own word; `turn` is the candidate on the
  table and is NOT ruled. `docs/the-turn.md` is named for the wrong word and follows
  whichever one is chosen.

  **MEASURED 2026-09-04: 216 occurrences in 58 files, most of them history that stays.**
  Live and owned: `SKILL.md` (19) and `references/re-review.md` (6, plus the filename)
  and `write.md` (1) are `agents`; `results/galley.py` and `docs/addressing.md` are
  `backend`; the `RETIRED` entry in `check_vocabulary.py` is `systems` and lands LAST,
  so the gate does not go red on another lane's files. Filed as one objective, because
  the pieces must land together --
  [`re-review-is-retired-for-revise`](../TODO/re-review-is-retired-for-revise.md).

- **#33.** **THE DiffMark CYCLE IS A `turn`** (Roy, 2026-09-04: *"turn seems to be the
  best considering the alternatives"*), closing the question `#32` left open.

  **What it names:** one batch-rule-recollate cycle inside a single stage's collate -- the
  disagreements go out to the roles, come back as DiffMarks, and what resolved joins the
  chief's copy. Turn one, turn two; the counter is `turn`; the cap on how many is the task
  agent's instruction and never the code's (`Process: #78`).

  **What it is not, and why the word was needed:** it is not a `revise` -- that is the
  corrected proof pulled at a stage boundary (`#32`), and a turn runs before any pull. It
  is not a `round` -- `vocabulary.md:120` already gives that to distribute-then-collate,
  the stage's own cycle, and a turn runs inside one. Two cycles nest: a round may hold
  several turns.

  **Checked against the register before it was proposed.** Editing workflows say it --
  *the author turn*, *two turns of review*. `query round` was the trade's exact phrase for
  the copy desk's back-and-forth and collided twice (`query` is an instruction, `round` is
  taken); `pass` is used loosely across this repo; `hearing` is the judicial register the
  `jurisdiction` -> `remit` ruling refused.

  **What follows, all one-for-one:** `docs/the-revise.md` was named for the wrong word and
  is `docs/the-turn.md`; its 13 citations move with it; its own prose says turn where it
  said round, and Roy's quoted sentences stay as spoken. The task labels that said *round
  counter* are superseded and re-filed, never reworded.

- **#34.** **`census` IS RETIRED; THE COMMAND AND THE ACT ARE `gather`, WITH NO ALIAS** (Roy,
  2026-09-04: *"lets rename 'census' to gather or drop the 'census' alias entirely"*). Closes
  [`census-should-be-a-chain-of-producers`](../TODO/census-should-be-a-chain-of-producers.md)
  T4, which asked whether the command keeps the name once the flow is `gather`.

  **What the word carried.** MEASURED 2026-09-04: 72 files under `src/` say it, most in prose,
  in two senses -- the ACT of stage 2, which `vocabulary.md` has called GATHER since
  2026-08-23, and the ARTIFACT, which is the binder. Each sentence takes the word for the
  sense it meant; neither keeps `census`. `commands/census.py` becomes `commands/gather.py`
  and `flows/census.py` becomes `flows/gather.py`, the chain of producers that TODO's T1-T3
  describe, since the command today orchestrates `page_for`, `annotate` and `bind` itself.

  **One collision to resolve in the same change.** `desk.proof.gather` already names the act
  of holding one stage's edit copies in a master proof. Two acts, one verb; the second is
  renamed for what it makes: `master_proof_of`. Roy, 2026-09-04, approving it: *"The term
  gather was determined a while ago to be the stage that creates the binder and should
  not have been repurposed because it seemed available."* A word the register has ruled
  is not free because no code uses it yet.

  **The gate.** `census` joins `scripts/check_vocabulary.py`'s RETIRED list, replacement
  `gather`, so a shipped file cannot carry it back; the log's own history keeps the word.

- **#35.** **`block` IS UNRETIRED FOR ONE SENSE: THE MAPPING OF A CODE SYMBOL TO A SERIES**
  (Roy, 2026-09-06: *"I am going to unretire block for the concept of the identification on
  which type of text sits here as determined by the code specific symbols. It is the mapping
  of code symbol to Series not the text in the block. That is different"*). Rules
  [`vocabulary-gate-is-red`](../TODO/vocabulary-gate-is-red.md) T11 the other way from how
  it was first closed.

  **What it names.** The language record's `block_comment` and `doc_block` are the code
  symbols -- `/*` with `*/`, `/**` -- that say which series the lines they enclose belong to;
  the lexer's `in_block` is the pair currently open. Those three keep their names. The word
  is about the SYMBOLS and the series they map to, never about the prose between them.

  **What it is not.** The retired sense stands: `block` as the noun for one unit of prose on
  the page is still `paragraph` (`#9`). The page's `nxt_block` steps over paragraph places,
  so it is that sense and is renamed; the lexer's `block_text` has no caller
  ([`block-text-orphaned`](../TODO/block-text-orphaned.md)) and is not renamed either way.

  **How it was found.** The T11 question was whether the retired-word gate should look
  inside identifiers. Measured 2026-09-05: five identifiers under `src/` carry the word,
  and the first reading -- that all of them named the paragraph -- was corrected by reading
  what each one holds. Two senses in one word, and the second was the one the retirement
  had never been about.

- **#36.** **The chief's command is `disposition`, and `cap` names the trigger rather than the
  act** (Roy, 2026-09-08: *"Cap is bad name for the cli that the copy-chief would use to do this.
  It states what the condition that triggers it not what the program does"*, then supplying the
  register: *"In a professional publishing workflow, these judgments are classified as workflow
  dispositions, markup status updates, or editorial directives"*).

  **What it settles.** The command becomes `disposition`, and `rulings.json` becomes
  `dispositions.json`. Each place the roles never settled receives one disposition, which is what
  moves it out of the carried set and onto the chief's copy.

  **Two candidates were refused on the register check**, run before proposing rather than after.
  `directive` is taken by `flows/topology.py`, where a `Directive` is a stage's name with its
  role and shard counts; both would be instructions inside one run, so the contexts overlap and
  the polysemy rule refuses it. `dispose` is free but carries the resource-release idiom, so a
  reader meets a plausible wrong meaning before reaching the docstring.

  **And `rule` was refused for the fault it was proposed to avoid.** This session offered it
  first, on the grounds that `rulings.json` and `rule_at_cap` already use the stem. In this repo a
  ruling is a decision Roy makes, and this log is made of them, so a top-level `rule` command
  would put the chief's act and Roy's rulings in one word inside overlapping contexts. That is the
  same test `directive` failed, applied one message later to the proposal that had skipped it.

  **What it costs.** A command rename reaches `SKILL.md`, `reviewer-brief.md`,
  `tests/gates/test_skill_commands.py`, `COMMANDS`, and `vocabulary.toml`, and anything under
  `plugins/` is a version-bumping change to the installed plugin. It is filed rather than done.

- **#37.** **The addressed unit of prose is a `passage`, and `paragraph` returns to plain
  English** (Roy, 2026-10-18: *"Create a todo to change all improper instances of Paragraph to
  Passage. This is starting to drive me crazy that we used the wrong word. Then `paragraph` can
  mean the common form for paragraph and `passage` means the common proper for for passage"*).

  **What it settles.** The term of art `vocabulary.toml` defines as `paragraph` -- one unit of
  prose on the page, a comment run, a docstring, or the empty place either could go, answering
  to exactly one address -- is renamed `passage`, in code, wire keys and prose. `paragraph`
  keeps its ordinary meaning: a paragraph of English inside a comment or docstring.

  **What it leaves standing.** `block` stays retired for this unit; the word it was retired in
  favour of moves on. The rename is filed rather than done:
  [`paragraph-is-a-passage`](../TODO/paragraph-is-a-passage.md).

- **#38.** **`lexer` keeps its name** (Roy, 2026-10-25, asked whether to keep `lexer` now that
  Python is read by `reading/python/` and `paragraphs_stdlib` is gone: *"Sure"*).
  **SUPERSEDED by Process #273.**

  **What it settles.** `reading/lexer.py` reads characters against a language definition --
  comment openers, quotes, spanning delimiters -- for each language without its own reader
  package, which is lexical analysis, so the name is true. The objection in
  [`lexer-does-not-lex`](../TODO/lexer-does-not-lex.md) was that the module also read CPython's
  parse; that half left with the Python reader. No rename follows, so that TODO's rename and
  retirement tasks are superseded.

- **#39.** **Every agent's file stem, wire id, and prompt title align on one editorial role name**
  (Roy, 2026-11-29, on renaming the agent roles after reviewing all six `src/plugin/agents/*.md`
  files; offered (1) `technical-editor`, `substantive-editor`, or `section-editor` to replace
  `function-context` / `line editor`, (2) `placement-editor`, `apparatus-editor`, or
  `notes-editor` to replace `ownership-context` / `notes editor`, alongside `fact-check-editor`
  for `block-context` and `developmental-editor` for `module-context`, and (3) aligning stage 6
  and stage 8 ids with their titles or keeping `compact` and `review`):

  *"1A / 2A / 3A"*

  **What it settles.** The six plugin agents take one name each across `src/plugin/agents/`,
  wire/topology ids, `[roles]` in `vocabulary.toml`, and prompt titles:
  - `ownership-context` (`notes editor`) -> `placement-editor` (`comment-review-placement-editor`)
  - `block-context` (`fact-check editor`) -> `fact-check-editor` (`comment-review-fact-check-editor`)
  - `function-context` (`line editor`) -> `technical-editor` (`comment-review-technical-editor`)
  - `module-context` (`developmental editor`) -> `developmental-editor` (`comment-review-developmental-editor`)
  - `compact` (`condenser`, wired as `6=block-context`) -> `condenser` (`comment-review-condenser`)
  - `review` (`proofreader`) -> `proofreader` (`comment-review-proofreader`)

  Supersedes the `notes editor` and `line editor` rows of the 2026-08-19 desk table in
  [`the-roles-are-named-for-what-they-read`](../TODO/the-roles-are-named-for-what-they-read.md):
  in publishing, a line editor polishes sentence style and flow (inviting `laundering`), and a
  notes editor formats footnotes rather than placing, deduplicating, and pruning commentary.

- **#40.** **`MANUSCRIPT ROOT` replaces `ORIGINAL ROOT` in packets, `diff_mark` keeps its
  underscore spelling, and `Closed.chief` (`"closed": {"chief": ...}`) replaces `Closed.proof`**
  (Roy, 2026-12-25, during the `0.2.4` 2026-12-25 broken review rulings check on packet roots, CLI command
  naming, and `jacket.json` stage closure):

  *"1A"* (on `MANUSCRIPT ROOT`, `diff_mark`, and `"closed": {"chief": ...}`)

  **What it settles.**
  1. Dispatched stage packets rename the run-start checkout key from `ORIGINAL ROOT` to
     `MANUSCRIPT ROOT` (keeping `PROOF ROOT` for the stage's set base tree), reconciling
     `Process: #438` with `Process: #396` and `#409` so `original` means only the stage's own base
     text (`taken_in --side original`).
  2. `Command.DIFF_MARK` keeps underscore `diff_mark` (matching `prove_unchanged` and
     `src/comment_review/commands/*.py`), and `docs/` prose and `docs/vocabulary.md` align on
     `diff_mark` for the CLI command and `Answer` for the turn domain record.
  3. Both `Closed.proof` in `flows/jacket.py` and `"closed": {"proof": ...}` in per-run
     `jacket.json` rename to `"chief"`, matching `stage close --chief` and `Process: #448`'s
     `ChiefCopy`.

- **#41.** **`copy-chief` becomes its own dispatched subagent, Stage 6 runs as `6=compact` in
  `0.2.4`, and the `Passage` (`#37`), `row` (`#31`), query-shape (`Process: #346`), and six-role
  (`#39`) renames stay grouped in the separate `Process: #428` plan** (Roy, 2026-12-25, during the
  `0.2.4` 2026-12-25 broken review rulings check on `copy-chief`, Stage 6 actor typing, and vocabulary
  rename attribution; on `#37`: reaffirmed `Passage` / `passage` replacing `Paragraph` because each
  addressed unit can hold multi-paragraph comments and docstrings):

  *"1A"* (on separating `copy-chief`, typing `6=compact` in `0.2.4`, and grouping the vocabulary
  renames with `Passage` into `#428`)

  **What it settles.**
  1. Fulfills `Vocabulary: #11` and `#18`: `copy-chief` separates into its own dispatched subagent
     (`src/plugin/agents/comment-review-copy-chief.md`), leaving the managing editor (`task-agent`
     in `SKILL.md`) strictly to route paperwork without modifying editorial results.
  2. Inside `0.2.4`, `compact` (and `copy-chief` on `ChiefCopy`) are admitted as distinct
     stage/copy actors so Stage 6 runs as `6=compact` instead of `6=block-context`.
  3. The wider six-role rename (`Vocabulary: #39`), `row` retirement (`Vocabulary: #31`),
     query-shape rename (`Process: #346`), and reaffirmed `Passage` / `passage` rename
     (`Vocabulary: #37`, [`paragraph-is-a-passage`](../TODO/paragraph-is-a-passage.md)) remain in
     the separate measured `Process: #428` vocabulary plan so `0.2.4` desk repairs and agent
     vocabulary changes stay separately attributed (`AGENTS.md:34-43`).

## Metaphor and its limits

- **#1.** **A category doing two jobs gets asked what the trade calls the half that does not fit**
  (Roy, 2026-08-21). `galley.py` was splitting the page and setting it; the second half became the
  compositor.

- **#2.** **The editorial metaphor stops at the compile constraint** (Roy, 2026-08-23: *"after we
  are done certain symbols still have to land in an exact right place and order else the code
  doesn't compile, and that is something we can't do"*). Publishing has no equivalent -- a page
  that reads badly is still a page -- so `prove_unchanged.py` and the compositor identity stand in
  for a rule the register cannot supply.

- **#3.** **`galley` survives the foliation** (Roy, 2026-08-23: *"our pages are infinite lengths,
  and can be reordered at will to make them look like one unordered length"*). A galley is
  unpaginated continuous copy, which a file is; making up into fixed-height sheets never happens
  here.

## Process

- **#1.** **A thing whose dependencies are broken is refused, not worked on** (Roy, 2026-08-21 and
  2026-08-22). A repair to a module whose inputs are wrong is SHAPED by those inputs.

- **#2.** **The TODOs are the job board; plans are how we mark them off** (Roy, 2026-08-19). A plan
  cites TODOs; a TODO never cites a plan.

- **#3.** **A TODO is superseded and checked, never deleted** (Roy, 2026-08-19). A deleted box
  leaves no trace that it was there or why it went.

- **#4.** **This decision log exists, and history holds the commentary** (Roy, 2026-08-23). Format
  borrowed from `redacted_corpus/docs/redacted_pkg/decision-log.md`, including per-section numbering
  and the reason for it.

- **#5.** **A test belongs to the lane that owns what it tests, not to `tests/`** (Roy,
  2026-08-24): *"testing's lane is specifically about building and testing the running agent
  system that is in the testing harness branch. If it is backend testing that is on you. If it is
  vocabulary and system gating tests that is systems. Running the tests for the agents is the
  agents responsibility, it is testing's lane to make the grader and keep the grades."*

  | the test asks | lane |
  | --- | --- |
  | does this Python do what it says | `backend` |
  | does a gate still bite -- vocabulary, floor syntax, release | `systems` |
  | does a role behave when run | `agents` |
  | how well did the whole system do, and what is that scored against | `testing` |

  ! **SUPERSEDES the flat `tests/** -> testing` row** in [`lanes.md`](lanes.md), which sent a
  `record.py` regression test to the lane that owns the grader. `testing` owns the GRADER and the
  GRADES, and its work lives on the harness branch.

- **#6.** **It works correctly first; the design is made correct after** (Roy, 2026-08-24): *"It
  is make things work correctly, make the software design 'correct' after it works correctly.
  Design, then refactor."* ! **The design may be WRITTEN first** -- the two 2026-08-23 specs were
  -- but the code does not move onto it until the code is right. ! Same instinct as `#1`: that
  refuses a fix written against wrong inputs because the fix is shaped by them; this refuses a
  restructure of code that does not yet do its job, because the shape would be chosen against
  behaviour nobody has established.

- **#7.** **0.2.4's premise failed, and the scope is the whole backend round trip** (Roy,
  2026-08-24): *"the plan's scope assumed it was going to be a minor modification to the backend
  to accomplish what it started. It wasn't, because the system was too broken. And shipping the
  minor modification on a broken thing is not okay."* The release is READ, CENSUS, GIVE, TAKE,
  RESOLVE, PROVE -- not the handout alone.

  ! **A RETRACTION OF A PREMISE, NOT A WIDENING OF AMBITION.** The original scope -- *the release
  is the ADDRESS* -- is kept at the top of that plan verbatim, because it is what was believed
  when sixteen boxes were ticked under it.

  !! **AND IT WAS DISCOVERED ONCE ALREADY, THREE DAYS EARLIER, WITHOUT REACHING THE PLAN.** Roy,
  2026-08-21, on why a second plan was branched off this one: *"the 0.2.4 plan had the gaping
  hole in its functionality that made it unshippable."* That whole plan was written, worked and
  closed while the sentence it contradicted stood unchanged. **A scope stated as a claim that
  nothing re-checks collects its corrections beside it rather than into it.**

- **#8.** **A piece is missing between the collated proof and the galley, and it composes rather
  than chooses** (Roy, 2026-08-24): *"the system assumes that verdicts and records are what is
  used to write from the galley, but the galley only really needs this address gets this
  paragraph ... So we have a missing piece in the chain."* The galley's contract was always
  right -- `{address: text}` -- and **nothing in the tree produces that file.**
  **FULFILLED (#276): the docket is the piece #14 built.**

  ! **TWO SHIPPED SENTENCES DESCRIBED THE HOLE DIFFERENTLY**: `SKILL.md:925` says *"nothing
  between stage 5 and the galley converts"*, and `galley.py:173` says `--edits` is
  *"machine-written from approved text"*. Neither is a producer.

  !! **IT COMPOSES MECHANICALLY IN THE SYNTHESIS ORDER; A CONTRADICTION GOES TO REVISE.** Roy:
  *"multiple answers can be true, not just either this or that ... where things do not conflict
  and come back clean that is probably a single transform."* ! **CORRECTED same day**: this read
  *"only a contradiction STOPS it"*. A contradiction does not stop anything -- it goes back to
  the roles, twice, and returns as a `stet`. See `#9`.

  !! **AND EVERY MARK IS NAMED OR THE RUN REFUSES.** The artifact carries address -> text -> the
  marks it answers. ! Without that, the step between the proof and the galley is where a finding
  can vanish with nothing to show it was raised.

  ! The name is unsettled and is Roy's: `TODO/nothing-makes-the-fair-copy.md` T1 uses **fair
  copy** as a working candidate only, on `CLAUDE.md`'s rule that the name comes last.

- **#9.** **`stet` is the COPY CHIEF's declaration after two roles failed to agree, not a role's
  verdict and not a per-mark disposition** (Roy, 2026-08-24): *"my understanding of stet is that
  it is the declaration that the copy chief emits when two editorial roles couldn't agree. It
  emits on the one that it chose, or it overrules both, but the goal is revise (currently
  re-review) gives the editorial roles two chances to figure out the compromise with reasons."*
  And: *"stet -- let this stand. That is what I understood when it was proposed."*

  ! **THE POINTING IS THE WHOLE OF IT.** The copy chief points at what stands, and **that may be
  the original or one role's mark**. *The original stands* is one of the two things `stet` can
  point at, not the meaning of the word.

  !! **A ROLE CANNOT EMIT ONE**, which contradicts `TODO/no-mark-for-let-it-stand.md` as written:
  its T3 adds `stet` to `VERDICTS` as an eighth verdict and its T13-T16 ask what each ROLE's own
  `stet` asserts. `stet` presupposes two roles that disagreed and a copy chief that ruled, so no
  single role is ever in a position to file one. ! That file is `agents`' and `decision-needed`;
  this entry records the correction rather than rewriting its boxes.

  ! **THE TWO CHANCES WERE ALREADY RULED AND BUILT.** `references/re-review.md:128`, 2026-08-17:
  *"AT MOST TWO re-review rounds, and then the APPLIER judges ... If it is still split after the
  second, stage 5 rules on it."* **What was missing is the NAME for what stage 5 then emits** --
  a ruling nothing names cannot be recorded, re-read, or refused a second time.

- **#10.** **The trade's word for a round after the first is `revise`, and the shipped tree still
  says `re-review`** (Roy, 2026-08-24: *"revise (currently rereview)"*).
  [`vocabulary.md`](vocabulary.md) already carries **revise** -- *the second proof, pulled after
  the marked corrections have been set* -- against *"a re-review round"*, so the translation was
  recorded and never carried into the code. ! **First revise, second revise, then to press: the
  two-round bound IS the trade's practice**, which is why the bound and the word arrive together.
  MEASURED 2026-08-24: **13 files, 41 occurrences; 7 files and 23 occurrences shipped** under
  `plugins/`. `TODO/nothing-makes-the-fair-copy.md` T11 carries the rename.

- **#11.** **A one-for-one substitution is not a lane crossing** (Roy, 2026-08-24: *"This doesn't
  land in the other lane just like a vocabulary change doesn't land in the other lane. A one for
  one swap is allowed."*). A lane may make a MECHANICAL swap in another lane's file when its own
  change forces it -- a command's spelling, a renamed symbol, a moved path -- and may not change
  what the instruction MEANS. **The test is whether a reader's BEHAVIOUR changes.** Written up in
  [`conventions.md`](conventions.md); it is the SECOND standing exception to *name the lane and
  ask*, and that file's claim to have only one was corrected in the same change.

- **#12.** **A module does one job and has no CLI; a flow calls modules; a command
  exposes a flow** (Roy, 2026-08-24, ordering the move to `src/comment_review/`: *"The entry
  points get an actual entry point .py file and the commands run through it not through the
  scripts that are doing double or triple duty."*). MEASURED the same day: **10 of 19 shipped
  modules have a `main()`**, four of them imported by others while also being CLIs -- `addresser`
  is imported by **7**. ! The console guard is written into **eleven** files as a consequence.
  Scoped by [`docs/plans/0.2.4-rework-the-boundaries-are-not-real.md`](plans/0.2.4-rework-the-boundaries-are-not-real.md).

  ! **THE SHIPPED TREE TAKES THE SAME STRUCTURE, WHOLESALE** -- Roy: *"It is definitely not
  flattening them out again. I said wholesale I meant it. Whatever structure we end up with ends
  up there."* And `tests/` follows it too: *"The tests folder layout follows the move layout."*

  ! **`repo`'s git calls, filesystem reads and exception tuples are `io`** (Roy, 2026-08-24:
  *"there was the git stuff which is io"*). **`code_names` and `referrers`' module half are
  NOT ruled** -- *"the code_names and referrers we actually need to settle"*. Both ask a
  question ABOUT the checkout rather than performing an operation ON it, so neither is io's and
  neither is a page's. Open as P11 of that plan.

- **#13.** **CORRECT is not a green suite** (Roy, 2026-08-24: *"correct isn't passing green tests
  -- correct is passing the human comment review and having it come back looks good and
  correct"*, and *"it is ultimately that I am satisfied with the way the code operates, not just
  that it can accomplish its goals but that I agree that the way it gets from point A to B to ...
  Z is what I would write if I had the time"*). ! **It is the standard this tool applies to
  everyone else's code**, which is why stage 8 is a reader rather than a checker and why
  [`gates.md`](gates.md) exists. A ticked box is necessary and is not the claim.

- **#14.** **THE CHAIN FROM BINDER TO HUMAN, ruled end to end** (Roy, 2026-08-24). This is the
  answer to the question [`nothing-makes-the-fair-copy`](../TODO/nothing-makes-the-fair-copy.md)
  was opened for, and the piece that was missing when he said *"we have a missing piece in the
  chain."* Verbatim:

  > *"The binder goes to the agents the agents make there marks on something (I am think
  > notations) the desk system takes the notations and the binder and emits an update {address:
  > new paragraph}. The galley gets a list of the updates (list is loose here it needs more like
  > the page sha). The workflow reloads the page sends the page through the galley with the
  > updates. Then after the updates finished sends that to the compositor. Sends that through
  > the page system again to make certain that the agents put the right comments in the right
  > places. The that gets shown to the human ..."*

  | step | who | in | out |
  | --- | --- | --- | --- |
  | 1 | the binder | the pages | what the agents read |
  | 2 | the agents | the binder | **notations** -- their marks |
  | 3 | the **desk** | notations + binder | **`{address: new paragraph}`** |
  | 4 | the workflow | | RELOADS the page |
  | 5 | the **galley** | page + updates + a page SHA | the updated page |
  | 6 | the **compositor** | that page | the text |
  | 7 | the **page** again | that text | proof the marks landed where they were meant to |
  | 8 | the human | | the proof |

  !! **THE UPDATE IS `{address: new paragraph}` AND NOTHING ELSE**, which settles what a verdict
  and a record are NOT. Roy, earlier the same day: *"the galley only really needs this address
  gets this paragraph and that replaces the current page paragraph."* ! Inferring that the
  RECORD carries it was ruled **WRONG**; twelve tests are held rather than patched because of it.

  ! **`notations` IS PROPOSED, NOT SETTLED** -- *"I am think notations"*. The name for what an
  agent emits is still open; the SHAPE it becomes is not.

  !! **THE PAGE IS READ TWICE, AND THE SECOND READ IS THE CHECK.** Step 7 sends the composed text
  back through the page system to confirm the marks landed where they were meant to -- so the
  system verifies its own output by the same reader that produced its input, rather than by
  trusting the write. ! That is [`gates.md`](gates.md)'s rule satisfied by construction, and it
  needs the page SHA of step 5 to be worth anything.

  !! **NOTHING TRANSFERS FROM THE BINDER TO THE END.** Roy, 2026-08-24, stating it as flatly as
  it can be stated. The binder is what the agents READ, and step 4 RELOADS the page from disk --
  so **not one binder row reaches the galley, the compositor or the output.** The only thing that
  crosses from the reading side to the writing side is the ADDRESS, which is a key, not data.

  ! **THAT IS WHY THE BINDER CAN BE TRIMMED WITHOUT TOUCHING THE WRITE PATH**, which is the
  premise the field cut was working from before this branch paused it -- and why a census row
  must never be treated as a source of truth for writing. Roy: *"Nothing builds from census rows
  because nothing has to and nothing should have to."* MEASURED 2026-08-24: the galley already
  re-reads the file (`read_raw`, then `page_for`) and uses the census only for the addresses an
  edit cites, so the rule describes the code as it stands rather than asking it to change.

- **#15.** **LEADING IS A FENCE, AND A FENCE TAKES NO ADDRESS** (Roy, 2026-08-24: *"Series d are
  walked because they have to be but they are not cues"*, and *"You don't put an address on a
  fence because it is what divides properties. The only thing we can do is say well there was a
  fence here before we did this there should be a fence here after we did this."*).

  ! **IT IS NOT PASSED TO THE AGENTS** -- *"The leading is not something that will be passed to
  the agents. The same as the extra record attributes. It gets dropped because there is nothing
  to rule on. It is for white space."* ! MEASURED 2026-08-24, BEFORE the fix: `census --json`
  over a 10-line file emitted **3 rows carrying no address**, every one `kind='leading'`; over
  this repo's own `src/`, **422 of 9,459 paragraphs** were addressless and every one was leading.

  !! **AND THE ADDRESS IS A POSTAL ADDRESS, WHICH IS WHERE THE FENCE FOLLOWS FROM.** Roy: *"the
  analogy for the address is a real address. Street name street number, city, state, [country --
  assumed]. The cue is the street name and number, the file is the city, and the rest is the
  folder structure and computer."*

  | postal | here |
  | --- | --- |
  | street name and number | the **cue** -- `b3` |
  | city | the **file** |
  | state | the folder structure |
  | country | the machine, assumed |

  ! **A fence between two properties has no street number**, which is why `d` carries a SYMBOL
  and never an address -- and why asking one for its series is a category error rather than a
  case to absorb. The blank return that let it pretend otherwise is gone.

- **#16.** **THE ORIGINAL SHA IS READ OUT OF THE SAVED BINDER, NEVER RECOMPUTED** (Roy,
  2026-08-25: *"we can't assume that the file didn't change between original read and loading to
  write and so getting it out of the json blob is important"*). The chain compares against the
  sha the binder recorded at read time, not one recomputed from the file loaded for writing.

- **#17.** **THE SAME SHA CHECK PROVES THE READ-ONLY ROLES STAYED READ-ONLY** (Roy, 2026-08-25:
  *"This also ensures that agents didn't try to fix what they found while reviewing"*). One
  comparison answers both questions -- did the file drift, and did a reviewer edit it -- because
  either would change the bytes.

- **#18.** **THE NOTATIONS READER IS A STAND-IN, NOT A FINISHED FORMAT** (Roy, 2026-08-25: *"We
  need the shape not the concrete implementation"*). Enough is built to reach the chain's second
  half; the shape an agent actually emits is not designed by this branch.

- **#19.** **A WEAK CHECK IS STRENGTHENED IN PLACE, NEVER DOUBLED** (Roy, 2026-08-25: *"lets make
  certain we are not duplicating tests only adding new to truly new functionality"*). Where a
  test already exists for a box this branch closes, the branch strengthens it in place rather
  than adding a second, weaker-passing test beside it.

- **#20.** **A REFUSAL ABORTS THE RUN WHOLE, AND IS PROVISIONAL** (Roy, 2026-08-25: *"fails loud
  amd stops is the right answer for now"*). Nothing in this workflow touches the real tree, so a
  partial draft set costs only a re-run. **"For now" is part of the ruling**: what replaces it is
  the transactional per-page write -- `pending`, `written`, `verified`, `failed`, a manifest, a
  retry -- which belongs to workflow 2 and is designed in the custody spec's last section.

- **#21.** **`machine/` OWNS THE HASH; PAGE AND BINDER RECEIVE IT, NEITHER ASKS FOR IT** (Roy,
  2026-08-25: *"the querying of it should not have left the machine/ modules ... information
  received by page and binder, not something requested by page/binder"*).

- **#22.** **THE SHA IS TAKEN AT THE READ** (Roy, 2026-08-25: *"the only place to properly ensure
  it gets read exactly the same and the middle things shouldn't depend on the external things"*).
  Measured: two readers give one file two shas, so the value has to come from the read it will
  later be compared against, not be recomputed downstream.

- **#23.** **`reset` TAKES A PAGE AND CUES; IT RESOLVES NOTHING** (Roy, 2026-08-25: *"the galley
  shouldn't be resolving the page ... it should get handed the page, the cues-new text or a
  delete"*).

- **#24.** **THE CHAIN CHECKS THE SHA, NOT THE GALLEY AND NOT THE COMPOSITOR** (Roy, 2026-08-25:
  *"The sha-page piece should be part of the chain of command piece"*). One owner answers the
  staleness question once, in `flows/proof_setter.py`, rather than each write-side module
  answering it again -- see the OWNERSHIP MOVED note on
  [`a-page-carries-no-identity`](../TODO/a-page-carries-no-identity.md).

- **#25.** **WHAT THE AGENT WORKFLOW HANDS OVER IS NAMED `notations`** (Roy, 2026-08-25: *"a good
  name is notations"*). Settles the name `#14` left open -- *"I am think notations"*.
  **SUPERSEDED by `Vocabulary: #14`, 2026-08-26** -- the name is `alteration`. ! The ruling is
  kept as written, not edited: it is the record of what was decided on the 25th, and the word it
  names is quoted from Roy.

- **#26.** **THE SAVED BINDER IS WHAT SAYS WHICH FILE TO RELOAD** (Roy, 2026-08-25: *"We also
  have to grab the binder address from the saved material"*).

- **#27.** **A DELETE IS `None`, NOT AN EMPTY STRING** (Roy, 2026-08-25: *"None is explicit
  enough"*).

- **#28.** **`prove_unchanged` IS RULED TO RUN AT EACH PROPOSED FINAL STATE, AND ONLY THE FIRST
  RUN IS BUILT** (Roy, 2026-08-25: *"just before the human review and just after the human review
  edit piece"*). This branch built the first: `_prove` runs once, before the draft is shown to a
  human. **PROVISIONAL**: the second run -- after a human edit, before it is taken as final --
  belongs to the human-review/human-edit/machine-review/machine-copy workflow this branch does
  not build; see `flows/proof_setter.py`'s own docstring: *"IT STOPS AT THE TEMPORARY FILE."*

- **#29.** **A DESCRIPTION MUST NOT BE WRITTEN AS A CONSTRAINT** (Roy, 2026-08-25, on
  `commands/addresser.py`'s *"This module reads no source file -- the census is the only
  input"*: *"It was WRONG for the agent to put it in there. It implied a constraint that the
  system HAD to live by instead of a constraint that the code was written to because the system
  was available"*).

  !! **THE SENTENCE WAS TRUE AND STILL WRONG**, which is what makes this its own defect class.
  It described what the code did; it read as a rule about what the code MAY do. So when the
  eleven-field row cut removed `anchor_line` and `anchor_num` from the row -- the only positions
  that module could see -- the honest fix was to read the page, and the docstring said that was
  out of bounds. **A description phrased as a rule fences off work that was never fenced.**

  ! **IT IS THE SIBLING OF THE COST CLAIM `CLAIM.md` ALREADY WARNS ABOUT** -- *"a claim about the
  COST of a change, which is the kind that invites someone to make the change and discover the
  cost."* That one invites a wasted attempt; this one prevents an attempt that should have been
  made. Both are prose that no gate can see, because both are TRUE of the code as written.

  ! **THE TELL IS THE MOOD.** *"This module reads no source file"* is a fact. *"the census is the
  only input"* is a rule. Write what the code DOES and why it was enough; if something genuinely
  may not happen, say what forbids it and where that was decided.

- **#30.** **`galley` IS A NAME ON THE PROOF CHAIN, NOT A SECOND CHAIN** (Roy, 2026-08-26: *"We
  have a single entry point for the system? These delegate through to the commands? Create the
  galley entry_point function that points to proof_setter and delete the unused command."* And on
  the reason: *"there is no reason to go to the galley for something that proof-setter is supposed
  to do."*).

  ! **WHAT WENT**: `commands/galley.py`'s own argument parsing, its address-to-path resolution
  through `rows_of(census)` -- the binder-row coupling `Process: #14` ruled the chain out of -- its
  staleness comparison, its overlap guard and its draft loop. `main()` now calls `proof.main()`.

  !! **THE NAME CARRIES OVER; THE FLAGS DO NOT.** `galley` took `--census`/`--edits`, `proof` takes
  `--binder`/`--notations`, so the `SKILL.md` stage that invokes the old spelling is refused by
  `proof`'s parser. Rewiring it is `agents` lane --
  `TODO/the-skill-names-commands-that-moved-to-prototype.md`. **The removal is in
  [`history.md`](history.md)**, and the measurements this file was the exemplar for are cited there
  rather than at a module that no longer holds the code.

- **#31.** **A FALSIFIED CLAIM NAMES A NEIGHBOUR'S STATE, NOT ITS OWN** (the final simplify pass
  on this branch, 2026-08-26, naming the shape behind TEN falsified claims found across it). Every
  one was a guard's justification written into the docstring of the module that GAINED the guard,
  stating the state of a NEIGHBOUR -- *"this does not exist yet"*, *"nothing else does this"*,
  *"N tests pass"* -- where nothing can notice when the neighbour moves.

  Three measured directly, in this same pass: `desk/__init__.py` said *"WHAT CARRIES A ROLE'S
  ANSWER TO THE PAGE IS NOT HERE AND IS NOT NAMED"* after `desk/notations.py` had already landed
  to be that piece; `flows/__init__.py` said *"THE RESULTS-SIDE FLOW DOES NOT EXIST YET"* after
  `proof_setter.run` was that flow; `CLAUDE.md` and `tests/README.md` both carried `880 passed ...
  225 test functions, collected as 884` after `d74aa4b` cut 160 lines of `test_galley.py` and left
  the count at 873 passed, 218 functions, 877 collected.

  ! **THE RULE: a paragraph naming another file's state belongs IN that file, or carries the
  command that re-derives it.** A count is safest of all when it sits beside the command that
  reproduces it, which is why `CLAUDE.md`'s test-count comment survives by staying next to
  `uv run pytest -q` rather than by being remembered correctly.

  ! **THE SIBLING OF `#29`.** `#29` forbids a description written as a constraint on the SAME
  code; this forbids a description written as a fact about OTHER code. Both are prose no gate can
  see, because both were true on the day they were written.

- **#32.** **A `pulled` PAGE IS SETTABLE; A `reference` IS TOO, BUT NOT BY THIS CHAIN** (Roy,
  2026-08-27, answering the three questions `Vocabulary: #16` left open).

  | the section | settable | by what |
  | --- | --- | --- |
  | `pages` | yes | the chain that exists |
  | `pulled` | **yes -- *"has to be"*** | the SAME chain. It is code, it has cues, it has a sha |
  | `references` | **yes, eventually** | *"needs a separate flow with separate galley-compositor chain"* |

  ! **`pulled` NEEDS NOTHING NEW, AND THAT IS THE POINT OF THE SECTION.** A pulled page went
  through `page_for` exactly as a reviewed page did, so it carries the same cues, the same sha and
  the same round trip. **The only fact that distinguishes it is that the roles never saw it** --
  which is a fact about the BINDER, not about the file, and nothing in galley, compositor or
  `prove` reads it. Roy's *"has to be"* is why the whole `pulled` section exists: a mark that
  cannot reach the second copy leaves the disagreement the run created.

  !! **AND THE REFERENCE CHAIN IS DEFERRED, EXPLICITLY.** Roy: *"is a todo for the future Not Yet
  -- i want the middle piece to work first."* ! **This is the standing refusal in `CLAUDE.md`
  arriving as a schedule** -- a second galley-compositor pair written against a middle that does
  not yet work is shaped by inputs that have not settled, which is the cost the six refusals
  record. Filed as [`a-reference-needs-its-own-write-chain`](../TODO/a-reference-needs-its-own-write-chain.md).

  ! **WHY IT CANNOT BE THE SAME CHAIN.** A reference is addressed `path:line` and has no cue
  series, and its text may REFLOW to a width -- so the compositor's whole contract, *set these
  lines back where the cues say*, has no subject. `prove_unchanged` has no subject either
  (`prove-refuses-a-doc.md`). Two of the chain's three checks do not apply, which is a different
  chain rather than a flag on this one.

  !! **THE SIGNAL IS OPEN AND IS TO BE DECIDED WHILE BUILDING.** Roy: *"Docket probably needs a
  code/reference schedule split to be the appropriate signal for the flow that needs to happen but
  maybe there is a different way of signaling and should be discussed while implementing."* ! So
  the docket's shape is NOT ruled here. What is ruled is that **something must tell the flow which
  chain a schedule belongs to**, and that the candidate is a split mirroring the binder's.

- **#33.** **THE THREE `query` SHAPES ARE KEYED ON WHO RESOLVES IT, NOT ON WHERE THE EVIDENCE
  LIVES** (Roy, 2026-08-27, replacing the set that shipped).

  **THE PREMISE FIRST, because it is what invalidates the old set**: *"this really is not expected
  to be a repeatable event. Once a single apply of comment review is done using the determinations
  over again doesn't really make sense."*

  ! The shipped middle shape rested on the opposite assumption. Its operative sentence was *"No
  reviewer in a fresh checkout can settle it"* -- a **reproducibility** test, which asks whether
  someone ELSE, LATER, could reach the same evidence. **If a run's determinations are spent when
  they are applied, that question has no consumer.**

  | | old set | new set |
  | --- | --- | --- |
  | keyed on | WHERE the missing evidence lives | **WHO resolves it, and what happens next** |
  | | `outside my role` | `outside-my-role` -- deferred to another agent's problem |
  | | `outside the checkout` | `unable-to-determine` -- *"don't know why but maybe another agent figured it out"* |
  | | `outside the code` | `human-review-necessary` -- *"genuinely contradictory statements and/or code and only system level intent might disambiguate it"* |

  !! **THE OLD SET MADE THE SHAPE DO THE `reason`'s JOB.** *Generated, gitignored, remote, one
  machine* is a CAUSE, and a cause is prose -- it belongs in `reason`, where a human reads it.
  A shape is read by the FLOW, and the flow can do nothing with a cause. **The new three are
  routing**, which is the only thing collate needs from them.

  !! **AND THE MIDDLE ONE BECOMES MECHANICALLY ACTIONABLE, which the old middle never was.**
  `unable-to-determine` says *another role may have settled this* -- and collate already groups
  every mark by place, so it can SEE whether another role returned something substantive there.
  ! `outside the checkout` afforded no such check: nothing downstream could act on the news that a
  file was gitignored.

  ! **`outside-my-role` SURVIVES UNCHANGED and keeps its special status** -- the one shape that is
  a BOUNDARY REPORT rather than work, flagged `can_declare_scope`, and it must never block the
  other roles. MEASURED: treating a scope declaration as a question let one role veto three
  others and the docket fell from 12 alterations to 5.

  ! **WHAT PROMPTED THE RE-DERIVATION** was a contradiction between two uses of one word: a source
  may cite the LIBRARY (which includes the gitignored `corpora/`, carrying real evidence), while
  `outside the checkout` listed *gitignored* among the things no reviewer can reach. ! Roy did not
  resolve that contradiction -- **he removed the axis that created it.**

  ! **THE REGISTER IS NOT SETTLED.** `unable-to-determine` and `human-review-necessary` are
  functional rather than editorial, and this repo takes its terms from publishing. The candidates
  are noted in [`the-fields-do-not-say-a-mark-may-cite-across`](../TODO/the-fields-do-not-say-a-mark-may-cite-across.md);
  the CATEGORIES are ruled and only the words are open.

- **#34.** **THE FLOW IS STAGED, AND EACH EDITORIAL BOUNDARY PULLS A REVISE** (Roy, 2026-08-28:
  *"it bakes in the idea that all editorial-role agents see everything at the same time and only
  rule on it once ... unless as part of the binder we copy the whole program into a tempdir and
  allow edits there"*).

  ! **THE SKILL NEVER WORKED THE OTHER WAY.** `SKILL.md` stage 4 already runs `ownership-context`
  alone at 4a and the other three at 4c; what was missing is that the three read the ORIGINAL, so
  a role could not know an earlier one had already ruled a sentence false.

  **A STAGE IS ONE OF TWO KINDS, and only one of them pulls anything:**

  | kind | hands back | after it |
  | --- | --- | --- |
  | **editorial** | marks on a seeded sheet | verify -> reconcile -> revise step -> pull a revise |
  | **enriching** | facts -- resolved references, symbols, a language server's answers | they go into the next binder. No docket, no revise |

  ! `annotate.py` is already an enriching stage in everything but name, which is why this is a row
  in a list rather than a new mechanism.

  !! **TWO AXES, AND CONFLATING THEM IS WHAT WOULD MAKE A MESS.** BETWEEN stages is sequential --
  stage N+1 reads a revise carrying stage N's taken-in edits, and there is nothing to merge.
  WITHIN one stage is concurrent, and that is the only place a conflict can arise. **`diff3` stays
  per place, inside a stage**; it never goes up a level.

  ! **ONE ROOT PER STAGE**, being a tree copy with the drafts overlaid rather than the drafts
  alone. `Vocabulary: #15` lets a `source` cite any place in the LIBRARY, so a citation into a page
  an earlier stage edited must read that page's CURRENT text -- which a drafts-only directory
  cannot give.

  ! **THE ARTIFACT ALREADY HAD ITS NAME AND ITS DEFINITION.** `#10` carries `revise` from
  `vocabulary.md` -- *"the second proof, pulled after the marked corrections have been set."*
  **What this entry extends is the count**: N revises, one per editorial boundary, and the LAST one
  is the draft the human approves at 7a. There is no separate draft-building path.

  ! **AND MOST OF THE MECHANISM WAS BUILT.** `flows/proof_setter.py` already sets a page into
  `--out DIR` -- *"a temporary file, never the original"* -- proving executable code unchanged and
  refusing a directory that overlaps the repo; and `census`, `carry`, `proof`, `prove_unchanged`
  and `referrers` all take `--repo`, so pointing a stage at a revise is passing a different value.

- **#35.** **THE ADDRESS SPACE IS INVARIANT ACROSS A REVISE, BECAUSE `prove_unchanged` HOLDS THE
  CODE** (2026-08-28, the safety argument for `#34`).

  A place is determined by CODE -- a declaration, a gap between two code lines, the room beside a
  line, the leading between paragraphs. Prose changing inside a place neither creates nor destroys
  one, and `add` and `drop` FILL and EMPTY places that already exist. So if the executable code is
  byte-identical, a mark written at stage 3 against `foo.py@b7` names the place stage 1 saw.

  !! **IT IS RECORDED AS A CLAIM TO GATE, NOT AS A FACT.** Everything downstream rests on it, which
  is exactly the condition [`gates.md`](gates.md) names: re-census each revise and assert its
  address set equals the original's, over real files, with a hand-changed revise proving the check
  can fail. ! Without that, the strongest argument in this design would be a paragraph.

- **#36.** **A REVERSAL IS A TWO-ROLE DISAGREEMENT AND GOES IN THE SAME REVISE STEP** (Roy,
  2026-08-28: *"The return to stage 1 only goes between the agents that disagree over the
  statement. It doesn't restart the whole flow. Same as the other revise and in the same revise
  step."*).

  A later stage correcting a paragraph an earlier stage set is a disagreement about one statement,
  so it is a ROW on the revise sheet at that boundary -- one more kind beside the within-stage
  conflict, taking the same closed set from `Vocabulary: #22`.

  | row | its base | its sides |
  | --- | --- | --- |
  | a **conflict** | that stage's paragraph | the two proposed texts |
  | a **reversal** | the paragraph as the earlier stage left it | the later stage's text |

  ! **THE SHEET IS ADDRESSED TO A ROLE, NOT TO A STAGE.** A role may be handed a one-row sheet at
  a boundary it did not otherwise join. Nothing is re-run, and the forward pass stays a line.

  ! **THE PAIRING IS WITH WHOEVER LAST SET THE STATEMENT**, which need not be the first stage: if
  stage 2 already corrected a place and stage 3 reverses it, the parties are stage 3 and stage 2.
  So the revise carries per-place PROVENANCE, and that provenance **routes** the row rather than
  merely counting it.

  !! **THE CAP WAS ALREADY RULED AND A SESSION CALLED IT A GAP.** This entry corrects that: `#9`
  ruled two rounds on 2026-08-24 -- *"revise ... gives the editorial roles two chances to figure
  out the compromise with reasons"* -- and `references/re-review.md:128` already states *"AT MOST
  TWO re-review rounds."* What terminates the second is the copy chief's `stet`. ! Roy re-affirmed
  two on 2026-08-28; the number is unchanged and its ORIGIN is 2026-08-24.

- **#37.** **THE MARK'S SHAPE HAS AN OWNING FILE, AND IT IS `docs/the-mark.md`** (Roy, 2026-08-28:
  *"None of those were part of the accepted shape of the mark structure or any part of the plan.
  This is not okay. We had a specific plan for the mark structure and the appropriate classifiers
  for each part. I don't know where these came from or why"*).

  **THE APPROVED SHAPE**: seven fields; **FOUR classifier columns** -- claim keys, verbatim,
  change, sources; **SEVEN row flags** -- not substantive, may declare scope, empty change allowed,
  rules on text, not diffable, anchor named in backticks, destination addressable. **Eleven things,
  and a row states these and nothing else.**

  !! **A ROW CARRIES NO PROSE, AND THE PROSE IS NOT TO BE GENERATED EITHER.** Roy, 2026-08-28:
  *"What finishes can be put into the instruction set and the cli help. **I forbid you from
  including anything like this in the code right now.**"* ! The session had proposed deleting the
  two prose fields `payload` and `claim_help` and DERIVING their sentences from the claim-keys
  list -- which puts prose-building in the code to avoid storing prose in the code, and is the same
  error in a second costume. **Neither the string nor the generator belongs there.** What an
  instruction carries is stated in `docs/the-mark.md` and published by `reviewer-brief.md`; what a
  role reads when a claim is refused is the CLI help's.

  !! **AND `change` IS THE UPDATED PARAGRAPH AS RAW TEXT, WHICH IS WHAT THE HOLE WAS.** Roy,
  2026-08-28: *"`change` needs to be the updated paragraph as raw text not lines or sentences.
  This will make it easier to diff per the rest of the stages. The original had it as one sentence
  to change but that did not work which is why you probably put in prose because it is a hole with
  that part of the spec without it."*

  ! **THE DIAGNOSIS IS MEASURED.** `move`'s row carried `change_all=("to",)` and a `change_help`
  reading *"move needs the DESTINATION paragraph in `change`, as `to` -- plus `from`, the origin as
  it reads after"* -- and **those two fields exist for no other reason.** With the change column's
  shape unstated, a prose field was written to state it. **An underspecified column grows a prose
  field to explain itself**, which is the mechanism behind both halves of this entry.

  ! **THE SEEDED ROW CARRIES `raw_text` AND THE ROLE RETURNS `change`; THE TWO DIFF DIRECTLY.**
  That is the reason rather than a convenience: source-verification, the `diff3` conflict (base =
  `raw_text`, sides = each role's `change`), `taken_in` and the revise are all one diffed against
  the other. A line array must be joined before any of them runs.

  ! **SUPERSEDES the four rounds' "an ARRAY of file-ready lines"**, which was chosen against two
  measured hand-transcription failures. Raw text does not re-open them -- **it makes them louder**,
  since a diff against `raw_text` shows a stripped comment marker or a truncated paragraph
  directly, where a line array shows only a shorter list.

  !! **AND `move`'s `change` IS THE COMPOSITE, BECAUSE A MOVE IS INDIVISIBLE.** Roy, 2026-08-28:
  *"The move needs the composite of the delete/add paragraphs. It really is two operations wrapped
  in one label and justification. Which is right -- you don't want to say it can move and it can't
  complete the move because 1/2 is rejected."*

  A move is a delete at the origin plus an add at the destination, under **one label, one reason,
  one `sources`**. `change` carries both resulting paragraphs as raw text.

  ! **THE REASON IS ATOMICITY RATHER THAN TIDINESS.** Filed as a separate `drop` and `add`, the
  halves can be judged separately -- and **half a move is a defect neither half reports**: prose
  deleted and never landed, or landed and never removed so the file says it twice. Nothing
  downstream would know the pair was meant to be one thing.

  ! **IT BINDS EVERY STAGE THAT HANDLES THE MARK.** Source-verification checks both ends and a
  failure at either refuses it; **reconciliation escalates a `move` WHOLE when either place
  escalates**, never settling one end; a role answering at revise answers for both, so there is no
  half `hold`; the write chain sets both paragraphs or neither. ! This turns
  [`collate-buckets-a-move-at-one-end`](../TODO/collate-buckets-a-move-at-one-end.md) from a bug
  report into a rule -- a `move` is grouped by every place it TOUCHES, because being seen at one is
  how half of it gets settled.

  ! **It does not change what a `move` COMPOSES with**: relocation and a truth-fix still compose.
  Indivisible means its own two halves travel together, not that it conflicts with everything.

  !! **THE FILE EXISTS BECAUSE THE SHAPE HAD NO OWNER, WHICH IS THE WHOLE MECHANISM.** It was
  described in `evidence/the-loop-measured-2026-08-27/the-mark.md`, a captured snapshot that
  **disclaimed itself** -- *"IT IS NOT THE SOURCE"* -- and pointed at `reviewer-brief.md` and
  `prototype/original/record.py`. **With no file able to refuse a field, the prototype's dataclass
  became the de facto spec.**

  ! **HOW IT ARRIVED, from the transcript rather than from memory.** A session was asked whether
  the mark type was usable and whether it needed a CLI endpoint. It began by naming `record.py`'s
  `--seed`/`--check` verbs and its checkers. **Roy interrupted mid-sentence** (`[Request
  interrupted by user]`), then ruled: *"You can copy it from there and update the rules/
  requirements from there but it doesn't belong in the new records.py. It belongs in the desk/."*
  **The only thing on screen was the ENDPOINT and the checkers** -- the `Instruction` dataclass was
  never shown, so no shape was approved. The port copied it whole, and **22 fields entered `src/`,
  NINE of which have no home in the approved shape.**

  !! **AND `update the rules/requirements` WAS AN INSTRUCTION TO UPDATE THEM.** Read as a licence
  to carry them across, it is the opposite of what it says. ! Roy: *"That is the shape that I
  approved going into this plan. I had not knowledge of the other shape."*

  ! **WHY NO REVIEW CAUGHT IT.** Three reviews ran over this code in one day, and each asked
  whether the gate matched the BRIEF's published key table -- it did. **None asked whether the
  classifier scheme had been approved**, because nothing stated what the approved set was. A review
  can only check the question it is given, which is [`gates.md`](gates.md)'s rule arriving at a
  design document instead of a test.

- **#38.** **AN ENUM MEMBER GETS NO SECOND NAME -- NO MODULE-LEVEL ALIAS, AND NO EXPANDING ONE OUT
  THROUGH A TUPLE** (Roy, 2026-08-28): *"aliasing like that is lazy and bad ... It allows for drift
  without the drift being apparent because of shadowing. That is a horrible practice."* And, on the
  same mechanism arriving a second way: *"It's also why I don't like sending enums through tuples
  to expand them out. It doesn't help and again causes shadows and lack of appropriate links."*

  !! **THE DRIFT IS THE ARGUMENT, NOT THE READABILITY.** An alias is a SECOND name for a value,
  bound once at import, and nothing afterwards holds the two together. A member renamed, a member's
  value changed, a second binding lower in the module, or an import shadowing the bare name -- each
  leaves the alias pointing at what the member USED to be, and every call site reading the alias
  goes with it. ! **NOTHING ANNOUNCES IT**: the name still resolves, the module still imports, and
  `ty` still passes, because both sides are the same type.

  ! **HOW IT SURFACED, and the shape is worth keeping.** `desk/stages.py` bound
  `EDITORIAL = Kind.EDITORIAL` beside `ENRICHING = Kind.ENRICHING`. A session showed Roy a bare
  `ENRICHING` while asking for a ruling; he read it as a module constant -- **and it was one**, as
  well as being an enum member. ! **THE MISREADING WAS THE MEASUREMENT.** He then answered about a
  constant and the session dropped the MEMBER, which is a wider change than the answer covered.

  ! **MEASURED at the time**: `stages.py` was the ONLY module in `src/` binding an alias. Fixed in
  `6d09796`; every site names `Kind.EDITORIAL` in full.

  !! **AND HALF THIS RULE WAS ALREADY WRITTEN DOWN, in `reading/series.py`.** `Definition` is a
  `NamedTuple` precisely so a series' kinds are reached as `.present` and `.absent`, and its
  docstring says *"NAMED, because `[0]` and `[1]` say nothing"*. `ADDRESSED`, `ABSENT` and
  `BY_LETTER` are DERIVED from the `Series` enum by comprehension -- *"DERIVED, NEVER LISTED"* --
  so changing a member carries them with it and no member gains a name.

  ! **SO THE TWO HALVES ARE:** do not reach into a tuple POSITIONALLY and lose what the slot means
  (`series.py` had this); and do not BIND a member to a second name at all (`stages.py` broke this).
  Both are the same defect -- a link that a reader, and a rename, cannot follow.

- **#39.** **A VERSION NUMBER IS A CLAIM ABOUT WHAT CAN SHIP, NOT A CHAPTER MARKER** (Roy,
  2026-08-28): *"We don't have an operational backend and until we do we can't ship this."* Every
  plan under 0.2.4 is the same release still being made; the number advances when what it names can
  be shipped, not because a branch feels like new work.

- **#40.** **THE PROSE THAT SHIPS IS UPDATED IN THE BRANCH THAT CHANGES IT** (Roy, 2026-08-28):
  *"Add the updated commands/words to the brief, agent files, and the instructions generator. We
  don't want to accidentally leave behind stuff this important."*

  ! **AND THE LANE LINE IS HIS**: *"How the agents function and the specific rules that are used to
  encourage the agents to do better is the agents lane. Giving them the information necessary to run
  the Python part is fine."* So a field name, a command, a key list, a generated table, and the fact
  that a role holds revise 2 rather than the original are `backend`'s. **How much deference an
  earlier stage's edit is owed is not.**

- **#41.** **A DEAD COMMAND IS DROPPED FROM AGENT PROSE, NOT MARKED DEAD** (Roy, 2026-08-28):
  *"Drop the commands from the brief and from the task agent/managing-editor ... We will fill the
  commands section back in later."*

  ! **THE ALTERNATIVE CONSIDERED WAS `CLAUDE.md`'s OWN TREATMENT** of these same commands -- leave
  them under a banner saying they moved. **Instructing an agent to run a command that does not exist
  is worse than saying nothing**, and a marked-dead command still spends the budget
  `docs/limitations.md` holds that file to.

  ! **THE CONSEQUENCE IS STATED RATHER THAN HIDDEN**: stage 4 then has no step emitting a role's
  vocabulary and stage 5 no citation gate. **Both were already absent from the code** -- the prose
  described a system that stopped existing on 2026-08-25.

- **#42.** **THE COPY CHIEF IS NOT IN 0.2.4** (Roy, 2026-08-28): *"I think not yet - the
  reconciliation step will pass stuff to it next."* Reconciliation and the revise step EMIT
  escalations and resolve nothing.

- **#43.** **`code_concerns` ON THE SHEET IS INDEFINITELY DEFERRED** (Roy, 2026-08-28): *"T1.6 is
  indefinitely deferred."*

  !! **SO IT LEFT THE PLAN'S TASK LIST INSTEAD OF SITTING IN IT UNCHECKED.** `CLAUDE.md` rules that
  an unchecked box says work remains, and that the release gate is EVERY BOX TICKED -- so an
  indefinitely deferred task left in P1 would not describe a pause, it would make 0.2.4
  unreleasable forever by arithmetic nobody chose. ! **A plan is one release's scope and CLOSES; a
  TODO's lifetime is indefinite.** *"Indefinitely deferred"* is a statement about lifetime, so the
  item belongs in the tracker built for it.

  ! **WHAT IT WAITS ON, named rather than left open-ended:** a file stating what the SHEET carries.
  `Process: #37` records what having no such file for the MARK cost -- eleven fields entered `src/`
  unapproved.

- **#44.** **A TASK BELONGS TO THE TODO WHOSE SUBJECT IT SHARES** (Roy, 2026-08-28, on
  `code_concerns` filed under `the-ported-mark-does-not-fit-the-brief`): *"It should not have been
  added to this todo."*

  ! **THAT FILE'S OBJECTIVE IS A GATE/INSTRUCTION DISAGREEMENT** -- a mark written from the brief
  VERBATIM refused by `desk/mark.py`. A new container on the SHEET is a different subject, and was
  already tracked in nine tasks on `code-concerns-cannot-carry-a-proposed-change`. **Misfiled AND
  duplicated.** ! It was checked as SUPERSEDED, not done: a superseded box keeps the record legible
  where a deleted one leaves no trace it was ever there.

- **#45.** **SOURCE-VERIFICATION DOES NOT RE-READ THE PAGE OR CHECK ITS SHA** (Roy, 2026-08-28):
  *"Too early for the strictness and the look up time each time."* Nothing ruled says a mark must be
  refused because its page moved, and asking costs a read per mark.

  ! **WHERE A STALE EDIT SURFACES INSTEAD** -- Roy, the same morning: *"copy-chief gets to see an
  update and compare through the normal proof-setter pass before it moves on and it can find the
  broken edits somehow."*

  ! **AND THE TWO BEST CHECKS ARE FREE**, because the paragraph is on the sheet as `raw_text`
  (`Vocabulary: #27`): *does the address resolve* and *is the quoted sentence really in it* need no
  file read at all. Only a `source` citing another file costs one, through a per-file cache -- the
  706 recorded marks carry 382 citations over 9 roots, so the reads collapse.

- **#46.** **THE ENUM TAKES `Instruction`; THE DATACLASS BECOMES `Row`** (`backend` lane, under
  `T1.15`'s dispatch, 2026-08-28 -- Roy has been told this ruling is the lane's own and may
  overturn it). `T1.15` asks the seven closed instruction names to become a `StrEnum`, and the
  word they want is already held by `desk/mark.py`'s dataclass, landed under that name by
  `Vocabulary: #17` before the enum existed.

  ! **`Row` IS NOT INVENTED -- IT IS THE SPEC'S OWN WORD.** `docs/the-mark.md` already calls its
  subject "four classifier columns" and "seven row flags", and its prose says "a row" and "the
  row" throughout rather than "an instruction". The rename does not introduce a term; it gives
  the dataclass the name its own spec already uses for it.

- **#47.** **FAN-OUT PARTITIONS BY FILE, AND THE REASON IS MEASURED DILIGENCE** (Roy, 2026-08-28):
  *"It makes them more efficient and we have measured that it makes them more diligent in actually
  inspecting the blocks, where they get overloaded on too many records. Because it is tight
  detailed work it matters for their role most."* And on the unit: *"By file because context should
  be more consistent. File thrashing would be bad."*

  ! **THE PARTITION IS REDUNDANCY-FREE BY CONSTRUCTION.** An address is `path@cue`, so one role
  marks a place at most once and `Pulled.set_by`'s `address -> role` stays unambiguous. Fan-out
  needs no extra identity. ! The overload fix is FEWER FILES per agent -- never a file split
  across agents.

- **#48.** **TOPOLOGY IS DATA, AND IT IS A TUNING KNOB RATHER THAN AN INVARIANT** (Roy,
  2026-08-28). The stage list moves from a literal in `desk/stages.py` to a run-scoped file, so
  all-concurrent, all-sequential and 4a-then-4c are three files and one code path.

  ! **THE SAME FINDINGS NEED NOT PRODUCE THE SAME PAGE UNDER EVERY TOPOLOGY.** Sequential
  genuinely differs: a later role reads text an earlier one already corrected, so it has less to
  disagree with -- which is the reason `ownership-context` runs first. Forcing equivalence would
  mean pretending reading order does not matter.

  ! **`backend` OWNS THE FORMAT, ITS VALIDATOR AND THE FAN-OUT; `agents` OWNS WHEN A STAGE RUNS
  AND WHY** -- `Process: #40`.

- **#49.** **A COMPOSITION OF EDITS MUST BE RE-READ; `clean` AND `query` ARE THE ONLY PASSES**
  (Roy, 2026-08-29): *"If two roles have a mark that edits a paragraph - I think we need to send
  the revision back to them because they could have fixed the same defect in different ways that
  then causes a new defect. To ensure that the reading still sticks together any composition of
  edits has to be re-read."*

  ! **THE PASS LIST IS ALREADY A COLUMN**: `owes_change` is False for exactly `clean` and `query`,
  so the rule is derived from the approved shape rather than invented.

  !! **AN `add` GOES BACK TO EVERY ROLE OF THE STAGE.** Roy: *"Or they could have duplicated the
  comment. An add on a new place is sent back to all of them."* ! An `add`'s blast radius is the
  PAGE, not the place: two `add`s at two addresses never meet under per-place grouping, so a
  duplicated comment passes every check. `ownership-context` decides which of several sites owns a
  repeated claim and `module-context` asks whether the comments say one thing -- and both ran
  BEFORE the added prose existed.

  ! **NARROW ACROSS SHARDS, ruled the same day**: all roles of the stage, and for a partitioned
  role only the shard holding that file. Cross-file duplication is not chased; it would cost the
  fan-out's whole benefit on any page carrying an `add`.

  !! **IT REACHES EXACTLY AS FAR AS CONCURRENCY DOES.** Across stages the composition is ALREADY
  re-read -- the next stage reads the revise. Within a stage it is not, and that is the hole.
  Sequential was safe by construction. ! Nothing already built changes: `pulls_revise`, the revise
  sheet and the four revise outcomes exist. **What changes is the trigger** -- composition and
  `add`, not only disagreement.

- **#50.** **A STAGE IS A LIST OF DISPATCHES, AND `carries` IS BUILT AS A HYPOTHESIS** (Roy,
  2026-08-29).

  !! **`paths` BELONGS TO THE DISPATCH, NOT THE STAGE.** MEASURED by writing the three topologies
  out: a stage fans ONE role out while leaving the others whole, and a stage-level `paths` cannot
  say that. **Two dispatches naming one role IS the fan-out.** The first draft of the format had
  `{name, kind, roles, paths}` and could not express the topology it was written for.

  !! **`reads` AND `carries` ARE DIFFERENT INPUTS.** `reads = "revise:N"` hands a stage the rebuilt
  tree with stage N's SETTLED corrections set -- corrected text, no marks, and a proposal that lost
  is invisible. `carries = ["N"]` hands it the binder PLUS stage N's `edit_copies` -- the proposals
  themselves, unsettled, so a later role can disagree with a SUGGESTION rather than with the
  applied result. ! Only `reads` is built (P2).

  !! **`carries` IS A HYPOTHESIS, NOT A FEATURE.** Roy: *"I would prefer the carries to be
  available. It is something that should be tested by the agents and testing lane on what allows
  for better answers. I think that giving the later roles information might help, but it might
  not."*

  ! **SO IT IS THE VARIABLE THE TWO-LANE RULE TURNS** -- `CLAUDE.md`: land the machinery with
  effectiveness UNCHANGED, then change what agents are told, then measure whether recommendations
  improved. ! **THE MEASUREMENT CANNOT RUN YET**:
  `TODO/the-harness-cannot-run-the-system-it-grades.md` is open and blocks both halves of that rule
  today, so whether carrying an `edit_copy` forward helps is genuinely unanswered.

  ! **THE VALIDATOR REFUSES A NON-EMPTY `carries` RATHER THAN IGNORING IT.** A key silently dropped
  is indistinguishable from one that worked.

- **#51.** **A COMMAND THAT LEAVES WORK UNDONE NAMES THE WORK AND THE COMMAND THAT CONTINUES IT**
  (Roy, 2026-08-30): *"There is some amount of the agents are having to do stuff. Just because we
  can put it in the flow doesn't mean the agents get notified that they should do more work or
  that there is something for them to do."*

  !! **AN AGENT LEARNS THERE IS WORK FROM THE RUN'S OUTPUT, NOT FROM A RULE IT IS EXPECTED TO
  REMEMBER.** A stage that settles 4 of 10 places has left six pieces of work; a report saying `4
  settled` and stopping has told nobody. The run must name what remains AND what to invoke.

  !! **THIS SETTLES THE ROUND CAP, WHICH WAS BEING ARGUED ON THE WRONG AXIS.** The question was
  read as *enforce it in code* against *state it as guidance*, and it is neither.

  | proposed | why it is not the answer |
  | --- | --- |
  | enforce a tally in the flow | **the loop cannot run away.** Nothing advances a round but a command someone invokes -- there is no daemon and no retry -- so carried state prevents an accident that cannot happen |
  | a sentence in `--help` | an agent reads `--help` when it does not know a command, not when it has just run one |
  | **the run's own report** | the agent is told, at the moment there is something to do |

  ! Roy, 2026-08-30, on the explicit act: *"It has to be an explicit step to do so instead of a
  built in part of the flow but it could be something as simple as -- If there are unresolved
  conflicts you can run this command twice to send the stuff back."*

  ! **AND IT MATCHES `Process: #22`'s ANTI-DECISION DECISION.** Sending a place back is an act
  someone is on record for. Machinery that silently permits or refuses a third round decides by
  default and puts nobody's name on it.

  !! **IT IS A RULE FOR EVERY COMMAND, NOT THIS ONE.** MEASURED 2026-08-30: `mark --check` prints
  `"12 ruled on, 0 left unruled"` (`commands/mark.py:106`) -- a count, naming neither the places
  left nor what to run next. **The whole middle is being built now, so the rule lands before the
  commands rather than after.**

- **#52.** **A REVISE IS ALWAYS PULLED, EVEN WHEN A STAGE SETTLED NOTHING** (Roy, 2026-08-30):
  *"The plan was to make a copy in a tempdir and run the write step so that they would get
  reference to the stage N edits and also pull a binder for the update."*

  !! **SO `reads: revise:N` ALWAYS NAMES A REAL TREE.** An empty docket yields a copy with zero
  overlays -- not a wasted one. **The revise is not only the edits**; it is the tree the next
  stage reads and the binder it is censused from, whose `read_from` names that revise.

  ! **A PROPOSAL TO REFUSE AN EMPTY DOCKET IS STRUCK.** It read *"nothing to set"* as *"nothing to
  do"*, which is wrong twice over: a stage settling nothing is an ORDINARY editorial outcome --
  three roles disagreeing on one page -- and the binder is owed either way.

  !! **AND `pull` BUILDS A BINDER TODAY THAT IT THROWS AWAY.** `flows/revise.py:241` binds the
  assembled root with `absent=True` for `assert_addresses_held`, then discards it; `Pulled`
  returns `root`, `revise`, `set_by` and `refusals` and no binder. ! **The gate's binder is not
  the stage's**: `absent=True` carries every empty place, which is what the address check needs
  and what a role must not be handed. So emitting one is a second bind rather than a return of
  what is already there.

  ! **THE COST IS REAL AND FILED.** `TODO/revise-copies-everything.md` measures a full copy at
  284MB per editorial stage on this repo. **That is an argument about what `pull` copies, not
  about whether it runs.**

- **#53.** **`Vocabulary: #11` NAMES `collator.py` AND RULES NOTHING ELSE** (Roy, 2026-08-30):
  *"verdicts.py is retired in the prototype and it is broken. The only true statement it should
  carry is that we picked the name collator.py to be the thing that brings the marks back
  together. And puts them in a format ready for comparison."*

  !! **SO THE MODULE'S OWN HEADER OVERCLAIMS.** `desk/collator.py` states *"THE COLLATOR RULES ON
  NOTHING ... it never judges which mark is right, never renders the composed text, and never
  reads a file"* and cites `#11`. **`#11` says none of that.** It rules that `verdicts.py` was not
  the copy chief and that the rename goes to `collator.py`; every other clause describes how the
  module happened to behave, written in the register of a constraint.

  !! **AND IT WAS USED AS ONE, TWICE IN ONE CONVERSATION.** A session quoted the docstring as a
  design boundary, concluded a COMPOSE could not live in reconciliation, then cited `#11` as the
  authority behind it -- a ruling about **retired, broken prototype code**. ! **Composing two
  edits on disjoint spans is ARITHMETIC, not judgement**, so nothing in `#11` forbids it.

  !! **THE STANDARD, AND IT IS GENERAL.** Roy: *"lets be careful to validate that the functions in
  it are necessary and appropriate for the design we have laid out and that we are not forcing the
  design to meet imaginary constraints from the collator.py because collator.py can change and
  probably ought to change. **Making the design fit to collator.py is not the way.**"*

  ! **A CLAIM IN A FILE IS A CLAIM TO VERIFY, NEVER A CONSTRAINT TO OBEY** -- this repo's whole
  remit, arriving from the inside. A module naming retired machinery pulls a reader's reasoning
  toward a design that no longer exists.

- **#54.** **THE MARK ANSWERS FOR ITSELF; EVERYTHING ABOUT THE SET IS THE COLLATOR'S** (Roy,
  2026-08-30): *"A mark problem is did this parse back correctly does it still contain the correct
  stuff."* Coverage is not that.

  | question | whose |
  | --- | --- |
  | is this one mark well-formed, and does it still hold the right fields | **`desk/mark.py`** |
  | did every place get ruled on, is each mark TRUE of the tree, what do they say together | **`desk/collator.py`** |

  !! **SO `unruled`, `problems_in` AND `tally` ARE MISFILED.** They live in `flows/marks.py` and
  ask *did everyone rule on everything* -- a collator question wearing a flow's address. All three
  are called only by `commands/mark.py`.

  ! **`desk/mark.py` CANNOT ANSWER A COLLATOR QUESTION AND THE IMPORTS PROVE IT**: it imports
  `re`, `dataclasses` and `enum`, and nothing else. No binder, no page, no filesystem. `parse`
  rules on an entry alone, which is why **the five verification functions are not made redundant
  by it** -- a role can write a flawless mark quoting a sentence that is not in the paragraph and
  citing a file that does not exist. **They are UNWIRED, not unnecessary**, which is worse,
  because their tasks are ticked.

  !! **AND THE MIDDLE VERIFIES WHAT IT IS HANDED WITHOUT EVER VERIFYING THAT IT WAS HANDED
  EVERYTHING.** Three coverage questions have no code at all:

  | | |
  | --- | --- |
  | **stage** | did every dispatch the topology named return an `edit_copy`? `gather` counts nothing |
  | **shard** | did a partitioned role answer for every file in its shard? `fan_out` refuses at DISPATCH; nothing checks the RETURN |
  | **address** | is every docketed address one the binder carried? `known_addresses` exists, and only `flows/revise.py` uses it, for a different question |

  ! **`collate` IS THE FIRST THING THAT SEES A WHOLE STAGE AT ONCE**, so it is where they belong.
  ! And `Process: #51` already requires a command to name what remains, which it cannot do without
  counting.

  ! **THE MOVE LANDS WITH THE FLOW, NOT BEFORE IT.** `Process: #12` has a command expose a FLOW,
  so `mark --check` reaches these through `flows/collate.py` rather than importing `desk/` --
  which is what it does today via `flows/marks.py`.

- **#55.** **THE TOPOLOGY IS VERIFIED BY A COMMAND THE AGENT RUNS, AND THE COMMAND ALSO BUILDS
  IT** (Roy, 2026-08-30): *"this is actually pretty simple because an agent does the actual
  running of the system, we need a command like `topology --verify` which errors out if it is
  broken. Then the task agent verifies that the setup is correct and has the correct
  pieces/specifications before running the whole system across the pages. topology should also
  have the tools for the agent to correctly specify the order and the splits and the topology
  based upon the directives given."*

  !! **IT RESOLVES A PLACEMENT THAT LOOKED LIKE A DILEMMA.** `topology.read(text)` sees `tomllib`
  and `desk/stages.py` and nothing else -- **no tree, no binder** -- so it cannot know whether a
  glob matches a page. Two bad answers were on the table: give `read` a second parameter, breaking
  the `read(text) -> (thing, error)` shape `binder.read` and `docket.read` both hold; or add a
  free function nothing forces a caller to run, **which is exactly how five verification functions
  came to be built and unwired.**

  ! **A COMMAND HAS A REPO, AND AN AGENT INVOKES IT.** So `read` keeps ruling on the file's own
  shape, and the command rules on whether that topology fits THIS checkout. Nothing needs a
  parameter it cannot use, and nothing waits to be remembered.

  !! **AND IT IS NOT A FLAG ON A COMMAND -- TOPOLOGY IS ITS OWN CONFIGURATION SYSTEM.** Roy, the
  same day: *"What I am really saying is that topology is its own configuration
  workflow/command system."* It configures a RUN, the way the board tool configures work: a
  surface of its own, with a workflow the agent follows before any page is read.

      directives  ->  BUILD a topology     which roles, in what order, split how
                  ->  VERIFY it            against this checkout, errors when it does not fit
                  ->  only then run        distribute / collate / pull, stage by stage

  !! **THE AGENT DOES NOT HAND-WRITE TOML.** It is given directives and needs a topology that
  satisfies them, so the tool that reads the format is the tool that writes it -- and the same
  tool says whether what it wrote fits the tree it will run against.

  ! **THE WORKFLOW IS THE POINT, NOT THE VERB.** A run that starts against an unverified topology
  fails partway, after roles have already read and filled their copies. Verification before the
  first page is read is what makes a bad configuration cost nothing.

  ! **MEASURED, and it is why this surfaced:** `tests/fixtures/topologies/4a-then-4c.toml` refuses
  any tree but this repo's -- its globs name `src/comment_review/reading/*.py` and
  `.../binder/*.py`, so a scratch tree raises `UncoveredPage: block-context: no dispatch covers`.
  **The refusal is correct** -- fan-out must cover every page -- but it surfaces from `fan`,
  blaming the tree for the topology's assumption, and only once a run is already underway.

- **#56.** **A `move` IS A COMPOSITE MARK -- A DROP AT THE ORIGIN AND AN ADD AT THE DESTINATION**
  (Roy, 2026-08-30): *"A move needs to be what it is and that is a composite Mark - Drop Here Add
  There. They have to go together and the ought to have a similar facade but the underneath I don't
  know how we make it work correctly without admitting that it is a composite instead of a singular
  mark. Nothing else acts on two places at once"*

  !! **THE FACT THAT FORCES IT: A SENTENCE MOVES WITHOUT THE PARAGRAPH MOVING.** Roy, correcting a
  reading that an address names one paragraph so a move empties its origin: *"No a sentance can move
  without the paragraph moving"*. **The origin keeps a REMAINDER.** Both ends therefore hold new
  text, and both must be written -- which is what `#49`'s composite requirement already implied and
  no code does.

  !! **AND `drop` DECLARES A SENTENCE LEFT, NOT A PARAGRAPH -- WHICH MAKES IT CHECKABLE.** Roy, the
  same day: *"And for drop - remember it is just declaring that a sentance disappeared not the whole
  paragraph - it is checkable that the difference is missing and not an addition..."* So the origin
  half is verifiable as a PURE DELETION against its seeded `raw_text` -- an insertion anywhere in
  that diff refuses the mark -- and the destination half as a pure addition.

  ! **THE PAIR CARRIES THE STRONGER CHECK: the text deleted at the origin must EQUAL the text added
  at the destination.** A move that loses a sentence in transit, or invents one on arrival, fails
  it. `results/differences.py` already holds the opcode machinery this runs on.

  !! **MEASURED 2026-08-30: THE CODE CANNOT EXPRESS A CORRECT MOVE AT ALL.**
  `desk/mark.py:536` refuses any `change` that is not a `str`, for every instruction, while
  `the-mark.md`'s claim table says a `move`'s `change` carries the same two key names as its claim,
  holding the two resulting PARAGRAPHS. **The specified shape is refused at the boundary, and the
  single string that is accepted is wrong by construction** -- it reaches the docket as a whole-file
  delete at the origin and both paragraphs written at the destination.

  ! **`change_all` WAS THE CLASSIFIER THAT CARRIED THE DICT-SHAPE CHECK, and it was removed on
  2026-08-29 with the raw-text ruling.** That ruling was aimed at LINE ARRAYS -- *"raw text not
  lines or sentences"* -- and took the dict form with it, unremarked, because `move` is the only
  instruction that used one. `TODO/move-change-contract-unenforceable.md` was filed against the
  older shape and names a field that no longer exists.

  ! **NOTHING IN THE SUITE DISAGREES, BECAUSE THE FIXTURE BUILDS THE ACCEPTED FORM.**
  `tests/helpers.py`'s `a_move` gives its claim the correct `from`/`to` places and its `change` a
  plain string, so every move test confirms the shape the boundary happens to admit.

  !! **AND THE COMPOSITE IS THE SMALLER CHANGE, NOT THE LARGER ONE.** Two bound marks each carry a
  plain `str` change, so `_change_problems` stays ONE rule for all seven instructions and no
  downstream stage learns that one instruction's `change` is not text. The alternative -- restoring
  a dict branch -- teaches every stage a second shape and leaves atomicity a property prose asserts
  rather than one the structure holds.

  ! **IT SUPERSEDES `the-mark.md`'s *"Both raw text, in one `change`"*,** and leaves `#49`'s
  indivisibility rule standing: the two halves still travel together, and now there is one object
  that cannot be half-held.

- **#57.** **A CONTAINER STATES WHAT MAY BE CONTAINED AND ERRORS OUT, AND IT IS WIRED** (Roy,
  2026-08-30, asked whether `desk/containers.py` should be wired, given a reporting boundary
  beside it): *"yes because the system is broken without it. It may not error but it also is not
  protected from future errors which the containers are an explicit statement for what is
  contained and what can be contained or errors out"*

  !! **MEASURED 2026-08-30: `desk/containers.py` HAD NO PRODUCTION IMPORTER.** It declared
  `Sheet`, `EditCopy`, `MasterProof` and their parses while `desk/collator.py` hand-rolled its own
  `isinstance` checks with its own definition of a valid copy -- **two definitions, one of them
  reached by nothing.**

  !! **AND IT RESOLVES THE REFUSE-VERSUS-REPORT TENSION BY LEVEL, NOT BY PRECEDENCE.**
  `parse_edit_copy` REFUSES while `flows/collate.py`'s `problems_in` REPORTS and continues, and
  that looked like two contracts competing for one boundary. It is two boundaries: **a container
  guards the ENVELOPE** -- is this document the shape a copy must be, or does it error out --
  **while `problems_in` rules on the CONTENTS**, so each per-mark problem routes back to the role
  that wrote it. Neither answers the other's question.

  ! **THE ARGUMENT IS ABOUT FUTURE ERRORS, NOT PRESENT ONES** -- *"It may not error but it also is
  not protected"*. A shape nothing states is a shape every consumer re-derives, and the
  re-derivations drift silently because each one is locally correct.

- **#58.** **`desk/collator.py` IS NOT SPLIT; ITS SOURCE-VERIFICATION HALF IS WIRED INTO THE
  FLOW** (Roy, 2026-08-30, asked whether the module's *"SOURCE-VERIFICATION and RECONCILIATION"*
  title warranted a split): *"Nope the source-verification side needs to be wired into the flow -
  same as 1) the flow coordinates the things in the modules do"*

  !! **MEASURED 2026-08-30: `verify_report` HAS ONLY TEST CALLERS.** `grep -rn "verify_report"
  src/ tests/` returns five prose mentions inside `collator.py` itself and six call sites, all in
  `tests/test_collator.py`. So `address_problems`, `claim_verbatim_problems`, `source_problems`,
  `source_verification` and `verify_report` are reached by tests and by nothing in production.

  !! **AND THIS IS WHERE THE *"NEEDS AN AND"* HEURISTIC POINTS THE WRONG WAY.**
  `module-context`'s tell -- a docstring that cannot describe itself without *and* -- read as
  evidence for a split. The defect was the opposite: **a module half with no caller READS like a
  second module**, because nothing in the running system ties it to the first. The fix is a
  caller, not a boundary.

  ! **THE RULE UNDER IT IS THE FLOW'S REMIT:** *"the flow coordinates the things in the modules
  do."* A module may own a job without owning the decision of when it runs. An unwired half is a
  coordination defect, and moving it to a new file would have left it exactly as unwired.

- **#59.** **`desk/mark.py`'s LEAVES COME OUT** (Roy, 2026-08-30, asked whether the module's four
  subjects at one scope warranted a split): *"Yes pull out the leaves out of mark.py"*

  ! It is the same shape as `#54` -- the mark answers for ITSELF and the collator answers for the
  SET -- applied one level down, inside the mark's own file.

- **#60.** **A MOVE GETS ITS OWN SPOT IN THE EDIT COPIES, AND ITS DESTINATION IS NOT SEEDED**
  (Roy, 2026-08-30, asked whether a move's destination place must be seeded so drift is
  detectable at both ends): *"no - separate semantics - will have to make a special spot in the
  edit-copies for move marks because even one level up they are out of sync with what they state
  they do"*

  !! **AN EDIT COPY IS ONE SLOT PER PLACE, AND A MOVE SPANS TWO.** So the defect is not only in
  the mark -- **one level up, the container's own statement of what it holds is false for a
  move.** Seeding the destination would have forced a two-place ruling through a one-place slot,
  which is the shape that produced every measured move defect in `#56`.

  ! **IT IS WHY `#57` AND `#56` ARE ONE PIECE OF WORK.** A container that states what may be
  contained cannot state it correctly until there is a region for the one instruction that acts
  on two places at once. Filed as task 9 of `TODO/move-is-a-composite-mark.md`.

- **#61.** **THE TWO BACKTICK PATTERNS ARE TWO DEFINITIONS, AND THE WHITESPACE DIFFERENCE IS
  DELIBERATE** (Roy, 2026-08-30, asked whether `desk/mark.py`'s `ANCHOR_NAME` and
  `binder/annotate.py`'s `TICKED` should be one definition): *"annotate.py was about finding
  references in documentation for the agents. It was about building an index like you would find
  in the back of a book. I had to be looser with the answer than other thing because Spaced out
  words or not could have been used in doc strings"*

  | | asks | pattern |
  | --- | --- | --- |
  | `TICKED` | what does this documentation REFER to -- the back-of-book INDEX the agents read | `` `([^`\s]+)` `` |
  | `ANCHOR_NAME` | did this role NAME a declaration when it filed an `add` | `` `[^`\s][^`]*` `` |

  !! **SO A SHARED PATTERN WOULD HAVE BEEN THE DEFECT, NOT THE FIX.** They answer different
  questions, and the repo's one-name-per-thing rule cuts the other way here: two jobs need two
  definitions. ! What was missing is **a sentence in each saying which question it answers** --
  without it, the next reader finds two backtick regexes and assumes one drifted, which is the
  reading this entry exists to prevent.

  ! **IT IS A COUNTER-CASE TO `Vocabulary: #11`'s DIRECTION**, and worth keeping beside it: one
  name per thing is about NAMES, not about every pattern that happens to match similar text.

  !! **CORRECTED 2026-08-30, THE SAME DAY: THIS ENTRY RECORDED A RULING WIDER THAN THE ONE
  GIVEN.** Roy ruled on `TICKED` -- what `annotate.py` is for and why it had to be loose. He
  did not rule that `ANCHOR_NAME` is its deliberate counterpart. Roy: *"The ANCHOR_NAME had
  no anchor to what is was talking about. I gave you the reason it was the way it was not
  because I knew what where it was in the code or what it was doing. If I had known that
  something like that had slipped from the v0.2.2 prototype into here I would have had you
  drop it."*

  !! **MEASURED: `ANCHOR_NAME` IS PROTOTYPE RESIDUE.** The pattern is byte-identical to
  `prototype/original/record.py:296` and entered `src/` in `67dc82b`, *"the mark comes back
  into `desk/`"* -- carried across during the port rather than designed for this system.
  `TODO/the-ported-mark-does-not-fit-the-brief.md` is the file for that class.

  ! **SO THE TABLE ABOVE STANDS FOR `TICKED` AND NOT FOR `ANCHOR_NAME`.** The two patterns do
  answer different questions; what was never ruled is that BOTH should exist.
  `docs/superpowers/specs/2026-08-30-the-move-composite-design.md` deletes `ANCHOR_NAME` with
  `add`'s claim anchor, which is a second anchor on a mark that already carries a seeded one.

  !! **THE ERROR SHAPE IS `Vocabulary: #11`'s, ARRIVING WHILE THAT ENTRY WAS BEING CITED.** A
  ruling was given about one thing, recorded as settling two, and would have been quoted as
  authority for keeping a field nobody had examined. ! The question that produced it asked
  *"one definition, or two with declared different jobs?"* -- a form that offers no answer
  meaning *neither; look at where this came from*.

- **#62.** **THE MIDDLE TOUCHES NO FILES, SO NOTHING IN IT ASKS WHETHER A PAGE CHANGED** (Roy,
  2026-08-30, on a proposal to answer drift with the page's `sha`): *"That is also a completely
  unnecessary check at this stage. I don't know how many times i have to say this because you
  forget to write it down -- but the middle doesn't care if the pages have changed - it is not
  reading or writing to the pages at all. The edit process moves data in json files or memory
  nothing in the actual files. That check and the idea came from when the prototype didn't know
  how to write to and address or compose a page and so it tried to edit while it was going and it
  was Broken."*

  !! **THE MIDDLE'S WORLD IS JSON AND MEMORY.** Its inputs are a binder and the returned
  `edit_copy`s; its output is the copy chief's `edit_copy` and, downstream, a docket. **No page is
  opened, and none is written.** Reading and writing pages belongs to the ends of the chain --
  `census` at one, the write chain at the other.

  !! **SO DRIFT DETECTION IS UNNECESSARY AT ANY GRANULARITY, AND `drift_in` GOES.** Comparing a
  returned `raw_text` against the base asks whether the tree moved under a role, and the middle
  has no stake in that answer: it is not editing the tree. ! A `sha` comparison is the same
  question asked more cheaply and is refused for the same reason.

  ! **THE IDEA IS INHERITED FROM A BROKEN PROTOTYPE.** It edited as it went, because it could not
  address or compose a page -- so it had to care whether the file under it had moved. Nothing in
  the current design does.

  !! **MEASURED THE SAME DAY, AND IT COST A FIX IN THE WRONG DIRECTION.** A review found `drift`
  never affected the exit code, and a fix round was dispatched to give it one -- `ac8cbbd`. **The
  finding was real and the fix was wrong at the root**: the check should not exist, so making its
  outcome louder entrenched it. ! The reviewer could not have known; nothing in the tree said the
  middle touches no files, which is why this entry exists rather than a note on that commit.

  !! **QUALIFIED THE SAME DAY: "NO FILES" MEANS NO PAGES UNDER REVIEW. EVIDENCE IS READ.** A
  `sources` citation points at a file to show a claim is settled somewhere, and checking it
  means opening that file. Roy, 2026-08-30, asked whether that contradicts this entry: *"a
  sources citation points at evidence, which may be any file. Reading evidence isn't editing
  a page ... Yep forgot this but then I bet the agents grep this stuff anyways. They are also
  not sha'd because the evidence pages are not modifying data."*

  !! **AND THE TEST IS MECHANICAL, NOT A JUDGEMENT: THE `sha`.** A page under review carries
  one in the binder BECAUSE IT WILL BE WRITTEN. An evidence file carries none, because nothing
  writes it. **So the scope of this rule is readable off the binder** rather than argued case
  by case: what has a `sha` is what the middle must not touch.

  ! **THE ROLES ALREADY READ EVIDENCE**, which is why this is a qualification rather than a
  new permission -- a reviewer greps a cited file to settle a claim during its own review, and
  `desk.collator.source_problems` doing the same in the flow adds no kind of access the run
  did not already have.

  ! **SO `verify_report` BELONGS IN THE FLOW** and `Process: #58` stands unchanged.
  `docs/superpowers/plans/2026-08-30-wire-the-containers.md` Task 3 was held pending this
  answer and proceeds.

  ! **THAT PLAN WAS SUPERSEDED ON 2026-08-31 BY
  `docs/superpowers/plans/2026-08-31-sp2-the-wiring-and-shard-coverage.md`**, which carries the
  same held task as its Task 5, `Step 0` and all. **The sentence above is not rewritten**: it
  records where the question was raised and answered on the day, and a dated record that names
  a file created later is the defect finding #13 of the 2026-08-30 review measured.

- **#63.** **COVERAGE IS REPORTED, NOT REFUSED, AND ITS EXPECTATION IS THE STAGE** (Roy,
  2026-08-31, ruling on SP-2's scope). `P26` had been written as *"refuses or reports"* and
  `P27` as a bare *"is named"*, which left the behaviour undecided in the plan itself.

  !! **A MISSING ANSWER IS A PROBLEM THAT ROUTES, NOT A REFUSAL THAT VOIDS THE ROUND.** A role
  that returned nothing, or that answered for three of the four pages in its shard, is named
  and the places that DID come back still settle. ! It follows the standing rule that errors
  stack and each be read off and sent back to the role that owes it -- **and finding #6 of the
  2026-08-30 review is what makes refusing here expensive**: `commands/collate.py:135` catches
  around the whole `collate()` call, so any raise discards every `Problem` the fold already
  computed. Adding a third refusal to that boundary would have widened a measured defect.

  !! **SHARD COVERAGE NEEDS NO NEW INPUT, WHICH IS WHAT SHRANK THIS STEP.** `collate` already
  takes the binder, and it must be the WHOLE binder -- `base_texts(binder)` needs every address,
  so it cannot be a shard. `P27` is therefore `flows.fan_out.fan`'s own `UncoveredPage` check run
  over the RETURN instead of the DISPATCH: per role, the union of its copies' sheet paths against
  the binder's pages.

  !! **STAGE COVERAGE CANNOT BE ANSWERED THE SAME WAY, BECAUSE AN ABSENT COPY LEAVES NOTHING
  BEHIND.** `flows/distribute.py:80-86` stamps a copy with `role`, `read_from` and `sheets` and no
  dispatch identity, so a role that returned nothing is indistinguishable from a role that was
  never asked. **`collate` takes the `Stage`**, and the topology is the right authority because it
  IS what `fan` partitioned -- `P32` makes it verified against the tree before a page is read.

  ! **THE COST IS NAMED RATHER THAN DISCOVERED: A REVISE ROUND RE-SENDS ONLY THE ROLES WITH
  UNRESOLVED PLACES**, which is a shorter list than the topology's. SP-5 narrows the expectation
  when it builds that round; until then there is no second round to over-expect for.

  ! **STAMPING THE SHARD ONTO THE COPY WAS CONSIDERED AND DOES NOT ANSWER THIS.** It would answer
  `P27` and would fix the `unruled`/`tally` clobber under fan-out (finding #9), but it cannot
  answer `P26` at all, for the reason above. It stays available as the fix for #9.

- **#64.** **A CONTAINER IS WRITTEN THROUGH ITS TYPE, THE WAY A MARK IS** (Roy, 2026-08-31,
  ruling on SP-2's scope). `Sheet`, `EditCopy` and `MasterProof` get `seed` classmethods built
  from the dataclass's own field names, and the literal spellings at their producer sites go.

  !! **THIS ENTRY STANDS AS WRITTEN. A `seed` RETURNS A DICT, AND THAT IS CORRECT.** It carried
  a supersession for about an hour on 2026-08-31, saying `#65` had overridden the return type.
  **That was an over-correction and it is withdrawn** -- see `#66`, which states why a seed
  cannot be the container even in principle: a seeded slot is three of `Mark`'s eight fields
  with `instruction: None`, and typing it as a `Mark` would need five optionals, at which point
  holding a `Mark` would no longer mean the ruling is complete.

  ! **AND THE PRECEDENT THE SUPERSESSION CITED WAS MISREAD.** It said serialization should
  become its own act *"the way `desk.mark.Mark` already splits `seed` from `as_entry`"*. Both
  of those return DICTS. Nothing on `Mark` returns a `Mark`; `parse` does. The containers were
  already following the pattern they were accused of breaking.

  !! **IT IS THE DEFECT `Mark.seed` ALREADY CLOSED ONE LAYER DOWN.** `desk/mark.py:329-332`
  records it: the write half of the round trip did not live with the read half until 2026-08-30,
  so renaming a field left another module writing the old key and **nothing could notice** --
  `parse` would simply find the field absent. MEASURED 2026-08-30 in the review: renaming
  `Sheet.sha` leaves `parse_sheet("s", {"path": "m.py", "marks": []})` returning
  `Sheet(path='m.py', sha='', marks=())` with `problems=[]`, where `Mark.seed` raises
  `AttributeError` at the point the row is built.

  ! **THE PRODUCER SITES ARE `flows/distribute.py`, `flows/collate.py` AND `desk/proof.py`.**
  `desk/collator.py` writes no container -- its `path`/`sha`/`role`/`alterations` page is a
  DOCKET page, which is a different artifact and keeps its own spelling.

  ! **`desk/containers.py` DECLARES *"THE TYPE IS THE DEFINITION AND THERE IS NO MARKDOWN
  SOURCE"* AT `:10`**, and shipped three parsers and nothing that writes. The claim is what this
  ruling makes true rather than aspirational.

- **#65.** **RAW JSON LIVES AT THE LOAD AND THE SAVE, AND NOWHERE BETWEEN** (Roy, 2026-08-31,
  on being told the discarded parsed object was a design question): *"Defect not a design
  question ... Unless it is the flow passing the json decoded item into the container on the
  first step of loading the flow no downstream results should get the raw json. Everything
  after the load step to the save step works on or with the containers and the containers
  serialize and deserialize themselves or seed themselves and the flow saves the resulting
  object to json through json.dumps"*

  !! **SO THE SHAPE IS THREE STEPS, AND ONLY THE ENDS SEE A DICT.**

      LOAD   json.loads -> the decoded item -> `parse_*` -> a container
      WORK   every step from there takes and returns CONTAINERS
      SAVE   the container serializes itself -> json.dumps

  !! **AND IT IS WHAT `desk/containers.py` ALREADY SAID IT WAS FOR.** Its own docstring: a
  parse returns `(T, [])` *"so a caller holds a checked object rather than re-deriving the same
  keys with `isinstance` ladders."* **No caller holds one.** MEASURED 2026-08-31 after `P21`
  wired both parses: `flows.collate.collate`'s envelope loop keeps the parsed `EditCopy` only to
  test it against `None`, its `parse_master_proof` call drops the `MasterProof` entirely (both
  named by SYMBOL rather than by line -- the numbers this entry first cited, `:691` and `:753`,
  were moved by `823834f` the same day and no longer point at either), and the one field read
  off a parsed object
  anywhere in `src/` is `copies[0].read_from`, inside `containers.py` itself. Every step
  downstream re-derives the same keys off the dict the parse just checked.

  ! **THE WIRE STAYS DICTS AND THAT IS NOT A CONTRADICTION.** The same docstring's *"THE WIRE
  STAYS DICTS"* is about what crosses the process boundary -- what a role is handed and hands
  back, what `json.dumps` writes. In MEMORY, between load and save, the value is the container.

  !! **A `[?]` IS CLOSED BY CHECKING IT, AND THE DECISION IS THE WORK.** Roy, 2026-08-31, on
  finding T25 unchecked and reworded instead: *"You check the box because I decided. You put a
  note in it on the decision, then you check the box to say that the decision is complete. That
  will remove the requires Roy tag. Then you add plan tasks or todo tasks that deal with the
  implications of the decision."*

      note the decision  ->  CHECK the box  ->  file the implications

  ! **UNCHECKING ERASES BOTH THE QUESTION AND THE ANSWER.** `uncheck` returns a task to `[ ]`
  not started *"leaving no record it was otherwise"*, so a ruling that was asked for, waited on
  and given reads afterwards as work nobody began. **A ruling is work**, and a checked box is
  what says it was done -- `Requires-Roy` then goes false because it is DERIVED from `[?]`, not
  because anything cleared a flag.

  ! **AND THE LABEL STAYS THE QUESTION.** T25 reads *"Decide whether the parses should return a
  value at all"* and closes with the answer as its statement. Rewording it into the resulting
  ACT would put the implication where the decision was, and leave the board unable to show that
  a question had ever been put. The act is T26-T28, filed beside it.

  ! **THIS ENTRY SAID THE FILING WAS THE ERROR AND THAT WAS WRONG.** Filing the question as a
  `[?]` was right and it is how the answer was got; what was wrong was the handling afterwards.

  !! **IT DOES NOT REACH `seed`, AND FOR ABOUT AN HOUR ON 2026-08-31 THIS ENTRY SAID IT DID.**
  The override was written to cover `Sheet.seed`, `EditCopy.seed` and `MasterProof.seed`,
  landed hours earlier, each returning the wire dict. **It should not have.** `#66` states the
  reason and this clause is corrected rather than removed, so the reasoning stays legible.

  !! **WHAT THIS RULING GOVERNS IS WHAT A FLOW CARRIES, NOT WHAT IT EMITS.** Between the load
  and the save the value is the container. AT the save it is a dict, by this ruling's own
  shape -- and a SEED is emitted at a save: `flows.distribute.seed` builds one and the command
  writes it as the JSON a role is handed. **The dict is where the ruling puts it.**

- **#66.** **A SEED IS AN EMPTY FORM, NOT AN INSTANCE, SO IT CANNOT BE THE CONTAINER** (Roy,
  2026-08-31, withdrawing an over-correction he had prompted an hour before): *"the seed from
  the containers are necessarily dicts because they cannot be validated as the thing without
  putting in a bunch of None/"" guard checks and that would in many ways defeat the purpose of
  having a container that validates itself"*

  !! **MEASURED, AND THE REASON IS STRONGER THAN INCONVENIENCE.** `desk.mark.Mark` declares
  EIGHT non-optional fields -- `address`, `anchor`, `raw_text`, `instruction`, `claim`,
  `reason`, `sources`, `change`. `Mark.seed` writes THREE of them, plus `instruction: None`
  where an `Instruction` is declared. Returning a `Mark` would need five of the eight made
  optional -- and at that point **holding a `Mark` would no longer mean the ruling is
  complete**, which is the only thing the type is for. The guards would not surround the
  container; they would dissolve it.

  !! **AND THE PRECEDENT THE OVER-CORRECTION CITED SAYS THE OPPOSITE.** It argued a seed should
  return the container *"the way `Mark` already splits `seed` from `as_entry`"*. **Both of
  those return dicts.** Nothing on `Mark` returns a `Mark` -- `parse` does. The containers were
  already following the pattern they were accused of breaking, and one look at either
  signature would have said so.

  ! **SO THE SPLIT IS `parse` VERSUS `seed`, NOT CONTAINER VERSUS DICT.** A `parse` answers *is
  this a filled, well-formed X* and returns the type. A `seed` answers *what does an unfilled
  X look like on the wire* and returns the wire. They are different questions and neither is
  the other's serialization.

  ! **`#65` IS NOT WEAKENED BY THIS.** Everything it was written from -- the parsed object
  discarded, the raw dict walked downstream, the `KeyError` on a `sha` the container had
  already normalized -- is about the RETURN direction, what a flow carries after it loads.
  None of it is about what a flow emits.

  !! **THE PROCESS FAILURE IS WORTH MORE THAN THE RULING.** Told his statement overrode `#64`,
  I widened it to every `seed` without checking whether a seed COULD be a container -- and
  wrote a `!!!` supersession into this log and into the module docstring a producer reads.
  Roy caught it himself an hour later. ! **AN OVERRIDE HAS A SCOPE, AND FINDING IT IS THE
  WORK.** "This overrides that" answers which rule wins, never how far it reaches; taking the
  widest reading is not obedience, it is a second guess wearing the first one's authority.

- **#67.** **THE LOAD STEP BELONGS TO THE FLOW, AND EVERY CONTAINER IS WIRED ALIKE** (Roy,
  2026-08-31, restating `#65` with the ends named): *"The specification is all flows start
  with a load step - not the modules code. If json.loads is appropriate it does that. The text
  is flowed to the next step if it is text or the loaded dict is. Then the pieces start their
  processing and only module components are passed to each step until the output which either
  the component serializes itself and then the flow dumps it if the change is a code file it
  outputs the file through machine/ code."* And, in the same breath: *"Every container needs
  to be wired to do this."*

  !! **`#65` SAID WHAT THE MIDDLE CARRIES; THIS SAYS WHO DOES THE LOADING.** They are not the
  same sentence and the difference is where a `json.loads` may sit. A flow owns its load and
  its dump; a container owns neither. **`deserialize` takes what the load produced** -- an
  already-decoded dict, or text where the format is text -- **never a path, and never the
  decode itself.**

  !! **SO A READER THAT DECODES ITS OWN TEXT IS THE DEFECT, WHICH MAKES `binder.read` AND
  `docket.read` BOTH WRONG BY THIS RULE.** Each takes TEXT and calls
  `machine.json_object.object_of`, which holds the `json.loads`. ! `object_of` is not deleted
  by this -- it IS the load, and it moves to the end that owns one.

  !! **AND `P38` IS SUPERSEDED BY `P46` RATHER THAN REWORDED.** It was written as *"binder.read
  returns a Binder"*, which keeps the decode inside the module -- so the step as written could
  be delivered in full and still leave the flow wrong. ! **THE FIRST ATTEMPT WAS A HAND EDIT OF
  ITS LABEL.** Roy, 2026-08-31: *"No reword for a reason - superseded is the term and add it the
  fix."* **A reworded box reads afterward as though it had always said the new thing**, so the
  error and the reason it was corrected are both gone -- which is why the board has five marks
  and `[-]` is one of them. ! The tool has no reword verb deliberately; reaching past it with
  `Edit` is the same bypass as widening a verb list to make a label pass.

  !! **THE SECOND HALF IS A CONTRACT, NOT A SHAPE FOR ONE CONTAINER.** Four exist and no two
  are spelled alike: `Sheet`, `EditCopy` and `MasterProof` are read by free-standing
  `parse_sheet`/`parse_edit_copy`/`parse_master_proof`, `Mark` by a module-level `parse` and
  written by `as_entry`. **One pair on every container** -- `deserialize` as a classmethod
  over an already-loaded dict, `serialize` as an instance method returning one. Filed as
  `P44`.

  ! **A `seed` IS UNTOUCHED AND STILL RETURNS THE WIRE DICT** -- `#66`, and this is the second
  ruling in two days that has had to say so. A seed is emitted AT a save; it is not a step
  between the two ends.

  ! **THE CODE-FILE CLAUSE IS THE SAME RULE ON THE OTHER FORMAT, AND IS `P45`.**
  `results/compositor.py` calls `into.write_text(...)` itself, which is the write flow's
  version of a module owning its own I/O. A set page reaches disk through `machine/`.

  !! **AND THE PAYOFF IS THAT THREE FAILURES STOP COLLIDING.** Roy, 2026-08-31, on being
  shown the binder half: *"This also makes file io errors and malformed json load dump
  errors an explicit different step in the flow so those can be done without extra
  collisions."*

  | step | fails on | owned by |
  | --- | --- | --- |
  | `read_text` | the file is missing, unreadable, undecodable | the flow |
  | `object_of` | the text is not JSON, or is JSON that is not an object | the flow |
  | `deserialize` | it is an object, and it is not a binder / a docket | the container |

  !! **THE MIDDLE TWO WERE ONE CALL, AND THAT IS WHAT THE SPLIT BUYS.** `binder.read` and
  `docket.read` each took TEXT and called `object_of` themselves, so *"this file is not
  JSON"* and *"this JSON is not a docket"* came back as ONE reason string from ONE call --
  and a caller wanting to answer them differently had to match on the message. ! The IO
  failure was already separate, because neither reader could open a file; so the split was
  one-of-three and looked like two, which is why it read as a refactor rather than as this.

  ! **IT IS AN ARGUMENT FROM THE CALLER'S SIDE, NOT THE MODULE'S.** The load moving out is
  usually justified by what it does to the module -- no `json.loads`, no path. What Roy
  named is what it does to the COMMAND: three questions, asked in order, each answerable on
  its own terms. `commands/proof.py` carries the table at the site.

- **#68.** **A BINDER HOLDS PAGES OR REDACTED PAGES, AND BOTH HOLD PARAGRAPHS** (Roy,
  2026-08-31): *"No Binders have either Pages or RedactedPages, Paragraphs are held by both.
  no RedactedParagraphs, they are not necessary. And the flow can orchestrate the
  construction of the edit-copies and the master_proof from that."*

  !! **IT SUPERSEDES `BinderPage` AND `BinderRow`, WHICH WERE INVENTED THE SAME DAY AND
  NEVER RULED.** `git log -S "class BinderPage"` returns one commit, `1d9314d`, three hours
  old. `P46` authorised ONE type -- *"the Binder container -- the type, its deserialize and
  its serialize"* -- and three landed.

  !! **THE ORIGIN IS THE WIRE, AND THAT IS THE WHOLE DEFECT.** The JSON nests
  `pages -> rows`, so a type was made per level. Roy: *"I think you invented something
  unnecessary because you could read raw json and now you are post-justifying your
  actions."* ! **THE WIRE'S SHAPE IS NOT AN ARGUMENT FOR THE OBJECT MODEL** -- `binder.py`
  says so itself: the nesting exists only because repeating the path per row is the same
  string N times, and `rows_of` existed to undo it. The in-memory model was already flat.

  !! **AND THE JUSTIFICATION CAME AFTER THE CODE, WHICH `conventions.md` NAMES.** Asked why
  a second page type was needed, I went and found `flows/carry.py` using it and called that
  proof. *"A purpose first stated in a review is a justification, not a design -- it is
  produced by looking at the code, so it can only ever agree with it."* ! The test that was
  skipped is the one that can fail: **a field becomes necessary when something would
  otherwise be WRONG**, not when something reads it. MEASURED when finally asked that way:
  over 55 real pages of this repo, **0 carry zero rows** -- the one property a page level
  would have protected does not occur in real input.

  !! **`row` WAS NEVER RULED, AND THE RULING IT DISPLACED SAID `paragraph`.**
  `docs/vocabulary.md:209` quotes Roy, 2026-08-26: *"like the binder we have three levels of
  containers -- **paragraph**, page, binder."* The table one line below writes **row** in
  that slot. ! **THE DOCUMENT FLAGS IT ITSELF**: in that header -- `binder`/`docket`,
  `page`/`schedule`, row/`alteration` -- `row` is the only term not backticked, and the only
  one of the six with no entry in the glossary beneath it. It is the WIRE KEY, lifted into
  prose and then hardened by me into a type.

  !! **NO `RedactedParagraph`, AND THE REASON IS THAT A PARAGRAPH REBUILDS HONESTLY.** I had
  argued a redacted page could not hold real `Paragraph`s, because the wire drops `start`,
  `end`, `kind` and `lines`. Two of those are recoverable and two were never lost:
  `kind` is `Series.of(cue).value.present` -- which `page_row`'s own comment already argued
  is what it must be, *"every row a reviewer receives holds prose, so its kind is its
  series' present and the letter states it after all"* -- and `start`/`end` are the recorded
  `original_start`/`original_end`, because nothing has moved between the census and the read
  back. ! **SO THE OBJECTION WAS AN ARTEFACT OF THE INVENTED TYPE**, not a fact about
  paragraphs.

  ! **THE REDACTION IS AT THE PAGE, WHERE THE INFORMATION IS ACTUALLY REMOVED.** A
  `RedactedPage` serializes only the places holding prose -- the 91% cut `bind`'s `absent`
  flag makes -- and drops the source text. The paragraphs it holds are ordinary paragraphs.

  ! **AND THE FLOW ORCHESTRATES FROM THERE.** The edit_copies and the master_proof are built
  by the flow out of a binder's pages and their paragraphs, rather than from a parallel row
  type carried alongside them. Filed as `P47`.

- **#69.** **`original_column` AND `declares` GO; THE SERIES/CUE SYSTEM SAYS IT BETTER** (Roy,
  2026-08-31): *"We should drop them and rebuild them if they ever become necessary again.
  Because while they might have done something, the Series cue system does it better, more
  precisely, and is more flexible. This argument is what really puts the nail in the coffin,
  those two things don't have a way to identify how to build or use a wrapped trailing
  comment. The Series/Cue system handles that case piece-of-cake."*

  !! **THE WRAPPED TRAILING COMMENT IS THE FALSIFIER, AND IT IS MEASURED.** A block comment
  opening after code and running on:

        int x = 1; /* this comment
                      wraps onto a second line
                      and a third */

  MEASURED 2026-08-31 by running the reader over real files in four languages -- C, Rust,
  Java, TypeScript -- each gives **one `c0` place, `original_column=11`, and 2-3 raw lines**.
  ! **THE FIELD DESCRIBES THE FIRST LINE ONLY.** It is a single `int`; lines 2..N own
  themselves whole and it has no slot for them. **The cue names the whole place whatever it
  spans**, and `raw_lines` holds every line verbatim.

  ! **AND THE ROUND TRIP IS BYTE-IDENTICAL WITHOUT THE FIELD BEING READ.**
  `results/compositor.py` contains ZERO occurrences of either name, so the setter already
  reconstructs the shape from the place and its lines. Roy: *"The way galley, and compositor
  work doesn't need the information in that way anymore. What was potentially true then is
  not true now."*

  !! **WHAT MADE THEM LOOK NECESSARY WAS A CIRCULAR MEASUREMENT, AND IT IS WORTH RECORDING.**
  Asked whether they were derivable, I compared each field against the ADDRESS and got 11,702
  agreements with zero disagreements over this repo's own source -- and reported that as
  evidence. **The address is computed FROM them**: `places_on` calls `code_lines`, which builds
  its `beside` map out of `original_column`, and that map is what `cue()` emits every `c` from;
  `attach` reads `declares` to pick which `a` a docstring documents. `b.address` is not
  assigned until 400 lines later. ! **SO THE PROBE COMPARED EACH FIELD WITH SOMETHING DERIVED
  FROM IT** -- `docs/gates.md`'s own case, arriving again: *"it rebuilt each file from the line
  positions it had just read out of that file, so it could not disagree."*

  ! **THE TEST THAT SHOWS NECESSITY IS NOT "IS IT READ", AND NOT "IS IT DERIVABLE".** It is
  *what would be WRONG without it* -- and for a field that feeds construction, that means
  asking whether the alternative exists AT THE MOMENT THE READER RUNS, then removing it and
  checking an identity that has been shown able to FAIL.

  ! **REBUILT IF EVER NECESSARY AGAIN.** Roy's own framing, and the reason this is a deletion
  rather than a deprecation: a field kept against a future need is a field nothing can
  justify today, and `conventions.md` asks every field to answer for itself now.

- **#70.** **`annotate` BELONGS TO `concordance`, AND `SYMBOLISH` GOES WITH IT** (Roy,
  2026-08-31): *"That also makes me want to move it to concordance because it is part of that
  system, I think I said it probably ought to move and now I am certain it should move. It
  does something necessary but in a Broken way."*

  !! **IT IS ONE MOVE AND NOT TWO, BECAUSE THE TWO ENDS MATCH ON ONE PREDICATE.** `annotate`
  builds the KEY -- is this backticked token from prose a name worth looking up -- and
  `code_names` builds the INDEX. `SYMBOLISH` is what both match on, so if they disagreed about
  what a name looks like a key could never hit. While its two readers sat in two areas it had
  nowhere to live and was parked in `reading/lexer.py`, which had **no reader of it at all**.

  ! **AND THE BROKEN HALF IS FILED, NOT PAPERED OVER.** `concordance/__init__.py` said of its
  two members *"NEITHER is an IO operation and NEITHER knows what a page is"*; `annotate` is
  both -- it mutates a `Paragraph` and calls `(repo / cited).exists()`. The package header now
  says so, and `TODO/containers-and-verification-are-unwired.md` T35 holds the IO half.

- **#71.** **THE MIDDLE CARRIES CONTAINERS BETWEEN THE LOAD AND THE SAVE** (Roy, 2026-08-31,
  the standing spec of `#65` and `#67` applied to `desk` and `flows`): *"All flows in the
  middle start with json.loads, the next step the container doing deserialize, then the
  processing happens, then the output container does a serialize, and finally flow then writes
  the output file through json.dumps. No raw dictionaries make it past either end."*

  Landed as `P42`. `verify_report`, `problems_in`, `drift_in`, `unruled` and `tally` take an
  `EditCopy`; `places`, `reconcile`, `_roles_of_stage`, `_real_pages` and `docket_from` take a
  `MasterProof`; `desk.proof.gather` takes `EditCopy`s and RETURNS a `MasterProof`; and
  `Collated.chief` is an `EditCopy` the command serializes at the write.

  !! **WHAT A TYPE RETIRES IS NOT A GUARD BUT A WHOLE CLASS OF THEM.** Five spellings of one
  walk -- `report.get("sheets")`, `isinstance(sheets, list)`, `sheet.get("marks") if
  isinstance(sheet, dict)` -- went from `desk/collator.py` alone; so did `problems_in`'s three
  header checks, `_real_pages`' hand-rolled sha fold (one of the five sites `Sheet.deserialize`
  counted), `desk.collator.UnnamedRole`, `gather`'s `KeyError` on a missing `read_from`, and
  the `MasterProof.deserialize` call `collate` made over `gather`'s own output.

  ! **EACH OF THOSE WAS DEFENSIBLE DEPTH WHILE THE PARAMETER WAS A `dict`, and stops being so
  when it is a container.** `TODO/galley-refusals-cannot-fire.md`'s rule is that a guard at the
  boundary AND at the point of use is depth; what is not depth is a check no input can trip.
  A `dict` parameter left a caller who could reach the function without the boundary. A typed
  one does not.

  !! **AND THE TESTS THAT WENT WITH THEM ARE NAMED WHERE THEY STOOD.** Eight cases asserted
  states that can no longer be assembled -- three `UnnamedRole` refusals, `gather`'s `KeyError`,
  the proof boundary reached by monkeypatching `gather`, `_reconcilable`'s `TypeError` and its
  absent-`read_from` property, and `problems_in`'s copy-level missing `role`. **Each deletion
  leaves a comment at the site saying what it measured and where the rule lives now**, and the
  six-value `read_from` parametrize MOVED to `tests/test_containers.py` rather than going.

  ! **WHAT IS STILL A RAW DICT IN THE MIDDLE IS THE `Reconciled` ENTRY** -- `{"address",
  "roles", "marks"}`, built by `_outcome` and read by `_composition`, `_resolve` and
  `commands/collate.py`. It is an internal record rather than a wire shape, and giving it a
  container is a NEW type, which `conventions.md` says needs its purpose named before the code.
  Filed rather than invented.

- **#72.** **WHAT GOES BACK IS ADDRESSES AND REASONS, NEVER A REBUILT COPY** (Roy,
  2026-09-01): *"I think the return is a list of addresses and a statement of what the parse
  errors are for each address. The agents can find the marks in their remit and fix in their
  stuff directly. No reason to try to duplicate or fill in the problems for them and have
  disjointed what needs fixed."*

  !! **IT ANSWERS `a-coverage-gap-should-go-back-to-the-reviewer` T1**, open since 2026-08-16:
  *"RULE how the return happens: re-dispatch the reviewer with only the missed addresses, or
  with the whole census."* Neither, exactly -- **only the missed addresses, and as a LIST
  rather than as anything a role fills in**.

  !! **THE REASON IS THE HALF I HAD WRONG, AND IT IS ABOUT WHERE THE WORK LIVES.** I proposed
  emitting one `EditCopy` per role holding only the places needing work -- no new artifact
  type, the role fills it the way it already knows. That is a SECOND copy of those marks. The
  role's own edit_copy still holds the originals, so *what needs fixing* would then live in two
  documents, and a role would be filling one while the other went stale. **A role has its
  copy; it needs to be told WHERE and WHAT, not handed the places again.**

  ! **SO THE ARTIFACT IS ALREADY ALMOST BUILT.** `desk.collator.Problem` is
  `(role, address, message)` -- what goes back is those, grouped by address, with each
  address's reasons together. Nothing about a mark is copied.

  !! **AND IT SETTLES THE `Sheet.marks` QUESTION THAT WAS BLOCKED ON IT.** `#69`'s successor
  question -- whether `Sheet.marks` can be `tuple[Mark, ...]` when a returned sheet holds ruled
  marks, untouched slots and malformed entries -- turns on where the two non-`Mark` kinds go.
  They go OUT, as addresses and reasons, rather than onto the sheet: so the sheet holds what
  parsed, and the parse hands its refusals up with the address that owns each.

  ! **WHAT IS STILL OPEN IS THE BOUND** -- T2 of the same file, *"with no bound, send it back
  is a loop."* Roy, 2026-08-30, has half-answered it: *"we can tell the edit chief it can send
  stuff back twice and trust that the agent gets it correct. It has to be an explicit step to
  do so instead of a built in part of the flow."* The bound does not gate the artifact's
  shape; it gates the send-back round.

- **#73.** **THE TOPOLOGY IS A BRIEF, NOT A SEQUENCER -- THE TASK AGENT DRIVES THE STAGES**
  (Roy, 2026-09-01, answering the measurement that nothing reads the topology TOML, nothing
  sequences stages and nothing carries a revise forward): *"I don't think it gets a caller
  specifically except as something to write into the SKILL.md to tell the agent how the system
  is expected to flow. The reason it probably is going to be done this way is because the task
  agent has to know how to handle the reviewers and when to tell the reviewers where the data
  is and how to handle the stuff coming back."*

  !! **THE HORIZONTAL WAS NEVER A COMMAND'S WORK.** A sequencer would have to dispatch the
  reviewers, and no command in this system dispatches an agent. The task agent already does --
  so it is the only party that can know where a stage's data is, and it is already standing at
  every hand-off. **What was missing is not machinery; it is the instruction.**

  ! **SO `no-command-for-the-middle` T5 IS SUPERSEDED** -- *"A command SEQUENCES the stages a
  topology names"*. There is no such command and there is not going to be one. The per-stage
  commands stay exactly as they are; what changes is that SKILL.md says in what order to run
  them and what to feed each one.

  !! **AUTOMATING THE DISTRIBUTION DOES NOT REMOVE THE BRIEF.** Roy, the same message: *"I think
  we could automate some of the distribution but still would need to write it into the task
  agents brief else they would not know and not be able to follow through so do it once and let
  it go."* **A command the agent is not told about is a command the agent cannot use** -- which
  is the same fact `TODO/the-skill-names-commands-that-moved-to-prototype.md` records from the
  other side, where SKILL.md names commands that no longer exist.

  ! **AND IT ANSWERS THE SUBSTANCE OF `stage-4b-is-undefined` T1**, open as a ruling request
  since 2026-08-20. That file measures the real defect -- *"NOTHING PRODUCES A RESOLVED
  PLACEMENT"*, all four roles seeded from the same `census.json` before dispatch -- and **4b is
  exactly this hand-off**: censusing 4a's revise so 4c reads the placement 4a settled. The
  commands for it already exist (`proof` writes the revise, `census --repo <revise> --revise 1`
  reads it back); nothing told the agent to run them in that order.

  !! **WHAT IS SETTLED IS THE DIRECTION, AND TWO THINGS ARE NOT.** *"do it once and let it go"*
  is unhedged and is what closes this as a design question. **The LETTER is not ruled** -- T1's
  verify asks that `SKILL.md` either define `4b` or that the split read `4a`/`4b` with `4b`
  nowhere, and this ruling makes the step real without naming it. **Nor is whether a topology
  TOML keeps a reader**: if the automated distribution takes a stage rather than a `--role`, it
  is that reader and `desk/topology.py::read()` lives; if not, the three fixtures and the parser
  are prose describing a format nothing parses.

  ! **THE SECOND WAS ANSWERED THE SAME DAY AND TOOK THE FIRST BRANCH -- `#74`.** The
  letter went the same way, by READING rather than by ruling -- `#75`.

- **#74.** **THE TOPOLOGY FILE KEEPS A READER, AND THE READER IS THE DISTRIBUTION** (Roy,
  2026-09-01, answering `#73`'s open half in one word): *"Yes"*.

  !! **SO `desk/topology.py::read()` IS LIVE CODE, AND `flows/fan_out.py::fan()` GETS THE
  CALLER IT HAS NEVER HAD.** The shape is a `distribute` that takes a STAGE where it now takes
  a `--role`: one invocation reads that stage's dispatches out of the topology and writes one
  seeded `edit_copy` per dispatch, in dispatch order. Measured 2026-09-01, before this: `read()`
  had zero callers in `src/` and `fan()` had zero callers in `src/` -- both reachable only from
  tests.

  !! **AND IT IS THE DISTRIBUTION RATHER THAN THE SEQUENCING, WHICH IS WHY IT DOES NOT REOPEN
  `#73`.** A sequencer would have to dispatch the reviewers, and no command dispatches an agent.
  **A stage's dispatches are not agent dispatch** -- they are a PARTITION of a binder over paths,
  which is arithmetic, and `fan` already does it. So the two halves divide cleanly: the task
  agent reads the ORDER from SKILL.md and runs one command per stage; the command reads that
  stage's DISPATCHES from the topology.

  !! **IT MAKES FAN-OUT DRIVABLE, WHICH NOTHING ELSE DID.** `paths` sits on the dispatch and not
  on the stage precisely so two dispatches may name one role -- and that was the one topology
  shape no command could reach at all, rather than reaching it awkwardly.

  ! **AND IT CORRECTS WHAT I REPORTED WHEN `#73` LANDED.** I said the ruling left the commands
  plan's steps intact because none of `P29`-`P33` sequences. That is true and it was the wrong
  set: **`P9` -- *"Implement the sequencing command that runs the stages a topology names"* --
  is the sequencer `#73` rules out**, and it is superseded here. `P29` (VERIFY), `P30` (BUILD),
  `P31` (the command exposing both) and `P33` (the fixture) all keep their subject, because a
  format with a reader is a format worth verifying and building.

- **#75.** **THE HAND-OFF IS `4b`, AND SKILL.md ALREADY SAID SO BY LEAVING THE LETTER OUT**
  (read from the file, 2026-09-01, after Roy declined to rule it: *"I am pretty certain you can
  read the skill.md for yourself to verify that"*).

  !! **THE DECIDING FACT IS A GAP, AND IT IS THE ONLY ONE IN THE FILE.** The complete set of
  lettered stages in `SKILL.md` is `4a 4c 5b 6b 7a 7b`. Every other lettered run is contiguous
  -- 5 to 5b, 6 to 6b, 7a to 7b. **Stage 4 is the one place a letter is skipped**, so the `b`
  is a slot somebody left open rather than an absence. That is what
  `TODO/stage-4b-is-undefined.md` has been reporting since 2026-08-20 as *"referenced everywhere
  and defined nowhere"* -- the reference IS the gap.

  !! **AND THE FILE CARRIES TWO CONVENTIONS FOR A LETTER, NOT ONE. THE HAND-OFF TAKES THE
  SECOND.**

  | | what a letter means there | who |
  | --- | --- | --- |
  | `5b`, `6b` | **re-review** -- the same mechanism asking a different question | the roles that ruled |
  | `7a`, `7b` | **one stage, two acts** -- present and stop, then write | task agent, then author |

  ! **`4b` is the `7a`/`7b` shape.** 4a is a role, 4b is the task agent running `proof` and
  `census --revise 1`, 4c is three roles -- sequential acts of one stage by different actors.
  It is NOT the `5b`/`6b` shape: no role re-reads its own output at 4b, and nothing about it
  belongs in `references/re-review.md`, which `SKILL.md:39-41` names as the only file defining
  either of those.

  ! **SO IT IS WRITTEN INLINE, LIKE THE REST OF STAGE 4.** References load at stages 5, 6, 7b
  and 8; stage 4's `reviewer-brief.md` is read by the REVIEWERS, not by the task agent. A
  task-agent step has no reference file to go in, and stages 1-4 are inline already.

  ! **THIS ENTRY IS A READING, NOT A RULING, AND THE LOG SHOULD SHOW WHICH.** `#73` and `#74`
  are Roy's; this is what the file says once someone looks. It is recorded because `#73`
  explicitly left the letter open, and an entry that stays open after its answer arrives is
  worse than no entry.

- **#76.** **THE PROOF FLOW TAKES ANY EDIT_COPY AND TRANSCRIBES IT ON ITS FIRST STEP** (Roy,
  2026-09-02): *"flows/proof takes any edit-copy and does the transform of edit-copy -> docket
  on its first step."* And what makes it ANY copy rather than the chief's: *"By the time the
  information is done on the 'middle' we should have a resolved single edit-copy, the
  copy-chiefs edit-copy. But it could also be ownership contexts edit-copy or any intermediate
  edit-copy which allows the stage outputs to run."*

  !! **IT CLOSES THE ONE GAP IN THE CHAIN.** `collate` writes an `edit_copy` --
  `{role, read_from, sheets}` -- and `proof --docket` reads `{pages: [{path, sha, alterations}]}`;
  `commands/proof.py` refuses the one given the other, so the chain
  `census -> distribute -> collate -> ??? -> proof` had no fourth step.
  `TODO/no-command-for-the-middle.md` T1 has been open on exactly this since 2026-08-29.

  !! **AND THE SECOND SENTENCE IS THE LARGER HALF.** *"Any intermediate edit-copy"* means a
  stage's own output becomes a revise -- which is the mechanism two filed things need and
  neither has: `reads = "revise:N"` in a topology, and `4b`, where 4a's ownership-context copy
  becomes a revise that `census --revise 1` reads back so 4c sees the resolved placement.
  `TODO/stage-4b-is-undefined.md` T6. **The piece is one function; the two uses are `agents`
  work in SKILL.md and are not this.**

  !! **`Docket.from(edit_copy)` WAS OFFERED AND IS NOT TAKEN.** Roy: *"Docket.from(edit_copy)
  is probably the easiest way to implement this but it does break the import rules meant to
  isolate the two pieces. So provisionally okay but the future this transcribing probably
  should be a function in the flow itself."*

  ! **THE FUTURE FORM IS FREE TODAY, WHICH IS WHY THE PROVISIONAL IS DECLINED.**
  `flows/revise.py` already imports `binder.binder` (35), `desk.collator` (36) and
  `docket.docket` (37) -- all three areas -- because a FLOW may, and `docket/docket.py` itself
  imports NOTHING. So the transcribe in the flow costs one import from an area that file
  already reaches, while `Docket.from` would cost a marker in the code, an entry here, and a
  later migration. **The easier-looking option was the more expensive one.**

  ! **AND IT DELETES A COUPLING RATHER THAN ADDING ONE.** `desk/collator.py:88` --
  `from comment_review.docket.docket import Alteration, Docket, Schedule` -- is the only
  MIDDLE-to-WRITE-END import in the tree, one of the four measured 2026-08-31. `docket_from`
  leaving `desk/` takes it with it.

- **#77.** **`--from-docket` AND `--to-docket` ARE WHERE THE RUN MAY START AND STOP** (Roy,
  2026-09-02): *"we add a --from-docket, --to-docket flags that allow the flow to start/stop in
  the middle of the flow."*

  !! **THEY ARE WHAT KEEPS THE SERIALIZATION HONEST, AND THAT IS NOT WHY THEY WERE ASKED FOR.**
  Roy's answer on whether the docket stays a written artifact was: *"Drop it, don't drop the
  serialization because we probably will need it for some logging or troubleshooting so since
  it is there it is worth not reinventing."* **A method kept on stated intent is exactly what
  `scripts/dead_sweep.py` reports and a later session deletes** -- `docs/conventions.md`'s
  *follow the field to what finally consumes it*, arriving on a method. The flags give both
  `Docket.serialize` and `Docket.deserialize` a production reader, so the intent does not have
  to be remembered.

  ! `--to-docket` STOPS the run: transcribe, write, return -- no revise. `--from-docket` STARTS
  at one: skip the transcribe, call `pull`. `--copy` and `--from-docket` are exclusive and one
  is required; `--from-docket` with `--to-docket` reads a docket in order to write it back and
  is refused by name.

  ! **THE PAIR IS WHY `--docket` GOES.** It was one flag doing the job of the two, and it named
  the artifact rather than the boundary.

- **#78.** **THE ROUND BOUND IS WHAT THE TASK AGENT IS TOLD, NOT WHAT THE CODE ENFORCES** (Roy,
  2026-09-02): *"My statement was used to test if the revise step actually helped. I stated the
  cap at the time but it was never meant to be a fixed absolute cap no matter what. If I come
  back and say it can be 1000 revises or 0 revises to the task agent then that is what I expect
  the task agent to do not what the code enforces."*

  !! IT WAS ALREADY RULED AND THE CONSEQUENCE WAS NEVER WRITTEN DOWN. `#72` records the
  2026-08-30 half-answer verbatim -- *"we can tell the edit chief it can send stuff back twice
  and trust that the agent gets it correct. It has to be an explicit step to do so instead of a
  built in part of the flow."* **A built-in part of the flow is exactly what enforcement is**,
  so the answer was there; what was missing is a sentence saying so, and a task went on
  demanding the opposite because the log held the quote and not the reading.

  ! **`a-revise-answer-has-no-artifact` T8 IS SUPERSEDED BY THIS.** It read *"Enforce the
  two-round cap"*, and it had been wrong twice already: ticked once against an enforcement that
  did not exist, then REOPENED on 2026-08-30 as a demand to build it.

  !! **AND ITS CITATION RESOLVED NOWHERE.** T8 said *"`Process: #9` already ruled"* the cap.
  `Process: #9` is the census-as-a-binder ruling and `Vocabulary: #9` is the retirement of
  `leaf`; neither mentions a round. The real ruling is 2026-08-24 -- *"revise ... gives the
  editorial roles two chances to figure"* -- which is a statement about what the roles are
  GIVEN, not about a number a checker holds. ! A citation that does not resolve is the defect
  this system's own `block-context` role exists to catch, and it sat inside the backlog that
  directs the work.

  ! **`a-revise-answer-has-no-artifact` T5 GOES WITH IT** -- *"Count queries first raised at
  revise."* Roy, the same day: *"I don't see a real purpose in it and think that is a random
  requirement that a session added and was never asked for."* Superseded as filed in error,
  which `CLAUDE.md` covers: *"It applies to a task filed in error as much as to one overtaken
  by better work. Removing a mistake removes the record that it was made."*

  !! **THE THREE TOGETHER ARE ONE SHAPE: AN OBSERVATION ABOUT AGENTS, REWRITTEN AS A
  REQUIREMENT ON CODE.** T7 went the same way on the same day -- a reversal seen across two
  independent runs, restated as *"stage 3 reversing a paragraph stage 2 set"*. Roy: *"T7 came
  out of two independent runs, and there was no revise step built into the system at the time
  and so it is pure agent variance."* **There were no stages to be stage 2 and stage 3 of.**
  The verify names machinery that did not exist when the thing it describes was seen.

  ! **WHAT SURVIVES ON THAT FILE IS T4** -- routing a `query` by shape, which is a real rule a
  function enforces: `Shape` is a closed enum and *"human-review-necessary never returns to a
  role"* is checkable. Roy: *"T4 - agree code."*

- **#79.** **RECORDING A CORRECTION AND LEAVING THE BOXES IS NOT ENOUGH; `#9`'s DEFERRAL WAS
  WRONG** (Roy, 2026-09-02, on `#9`'s closing sentence): *"It was wrong to make that statement.
  supersede them."*

  `#9` ruled that `stet` is the copy chief's and that **a role cannot emit one**, named the
  contradiction with `TODO/no-mark-for-let-it-stand.md` by task id, and then closed with *"this
  entry records the correction rather than rewriting its boxes."* The boxes stayed open for nine
  days, and a cross-TODO sweep on 2026-09-02 found them still specifying the emitter three
  rulings forbid.

  !! **THE TWO SETS ARE CLOSED AND THEY ARE NOT THE SAME SET.** Roy, restating them: *"stet and
  taken_in are copy-chiefs marks alone. hold, withdraw, patch, correct ... are the other roles'
  options for conflict resolution."*

      the chief  taken_in | stet | recast          `Vocabulary: #29`, three
      a role     hold | withdraw | correct | patch  `Process: #22`, four

  ! **HE NAMED TWO OF THE CHIEF'S THREE AND FLAGGED HIS OWN UNCERTAINTY** -- *"I think but it may
  have been just the first 4"* -- and the record settled both halves: `docs/the-turn.md:85`
  gives the role's four verbatim, and `Vocabulary: #29` adds `recast`, which he ratified in two
  words on 2026-08-30. **`drop` and `add` are not in either set.**

  !! **SO ELEVEN OF SIXTEEN BOXES ARE SUPERSEDED** -- T3, T4, T5, T8, T9, T10, T12 and T13-T16 --
  every one resting on `stet` as an eighth ROLE instruction. **FOUR SURVIVE**, because they are
  the file's ORIGINAL finding and `#9` does not reach it: a declined correction is not recorded,
  so the next run proposes it again. T1 (does a `stet` persist across runs), T6 (measure the
  re-proposal cost), T7 (does stage 8 re-raise what 7a declined) and T11 (reserve the word).

  ! **A CORRECTION THAT DOES NOT MOVE A BOX LEAVES THE BOARD ADVERTISING THE ERROR.** `CLAUDE.md`
  already says an unchecked box asserts work is still to do; `#9` knew the boxes were wrong,
  wrote so, and left sixteen of them claiming otherwise. The log is not a place to put a
  correction INSTEAD of making it.

- **#80.** **ONLY A FLOW REACHES THE MACHINE. THE ENDS AND THE MIDDLE NEVER TOUCH A FILE** (Roy,
  2026-09-03, ruling `results.compositor.approve` deleted): *"Delete it. that is not the way it
  is acceptable to happen anymore. The flows get a string from things that need to write and
  sends it to the machine to be written. Nothing in the beginning, middle, end pieces gets to do
  that. It is all flow and only flow can go to the machine and get text or send text to be
  written."*

  !! **A PIECE THAT NEEDS TEXT WRITTEN RETURNS A STRING; THE FLOW CARRIES IT.** That is the whole
  shape, and it extends `#65`'s load/work/save rule from CONTAINERS to BYTES:

      READ    a flow calls the machine, and hands the text down
      WORK    binder, desk, docket, results take and return VALUES
      WRITE   a piece returns a string; the FLOW gives it to the machine

  ! **IT IS THE SAME RULE `conventions.md` ALREADY STATES ONE LEVEL UP** -- *"No direct coupling
  inside of ends and middle, flows are neither they run the steps."* I/O is a coupling to the
  checkout, and the ends were reaching it directly.

  !! **THE RULING IS WIDER THAN THE FUNCTION IT WAS GIVEN ON. MEASURED 2026-09-03**, every call
  into `machine.repo` from outside `machine/` and outside `flows/`:

  | site | what it does | why it is a violation |
  | --- | --- | --- |
  | `results/compositor.py:364 approve` | `write_raw` over the real file | WRITE END, and **no caller in `src/` or `tests/`** -- this is the one Roy ruled on |
  | `results/compositor.py:361 draft` | `write_raw` into a scratch path | WRITE END, and **live** -- so this half is a refactor, not a delete |
  | `results/compositor.py:404, :436` | `read_source` in `lossless` and the identity check | WRITE END reading a file |
  | `results/prove_unchanged.py:245` | `read_raw` over a sibling | WRITE END reading a file |
  | `desk/collator.py:239` | `read_raw` for a cited source | MIDDLE reading a file |

  ! **`desk/collator.py` IS THE INTERESTING ONE**, because `#62`'s 2026-08-30 qualification
  permits it -- *the middle touches no PAGES; a cited evidence file carries no `sha` and may be
  read.* That permission was about WHAT may be read, not about WHO reads it. Under `#80` the read
  still happens; the flow performs it and hands the text to `verify_report`.

  !! **WHAT `commands/` MAY DO IS NOT SETTLED BY THIS ENTRY.** Roy's sentence says *only flow*,
  and `conventions.md` puts `flows` and `commands` together as neither end nor middle. Four
  command sites do I/O today -- `census.py:163`, `proof.py:206`, `prove_unchanged.py:84-85`.
  **Recorded as open rather than inferred**, because reading it either way changes real code.

  ! Filed as `TODO/only-a-flow-reaches-the-machine.md`.

- **#81.** **WHICH ROLE SET A PLACE IS ANSWERED BY WHICH COPY WAS PULLED FROM, SO `role` IS ONE
  PER PAGE** (Roy, 2026-09-02): *"by the time the copy-chiefs edit-copy becomes the sole
  edit-copy in the master proof the per role piece is lost. If we are pulling from the individual
  roles already then we know the answer."*

  !! **THIS ENTRY IS LATE, AND THAT IS THE POINT OF WRITING IT.** The ruling has been load-bearing
  in code since 2026-09-02 and existed in `src/comment_review/docket/docket.py:91-96` and
  **nowhere else** -- no markdown file in the repo carried it. `CLAUDE.md` says a ruling is
  recorded by whoever received it; that step did not happen, so the board could not see it.

  **What it binds, both halves named because
  [`docket-role-is-per-page-not-per-alteration`](../TODO/docket-role-is-per-page-not-per-alteration.md)
  T1 asks for them:**

  | | |
  | --- | --- |
  | what the docket REQUIRES | `role` is OPTIONAL; when present it must be a non-empty string (`docket.py:223-225`), and it is omitted when empty rather than written as `""` (`:259-273`) |
  | what `flows.revise.pull._set_by` READS | `page.role` off each `Schedule`, into `address -> role` -- the provenance a reversal pairs against. A docket with no `role` maps every address to `""` |

  ! **IT USED TO BE DERIVED PER PLACE**, and a page two roles had settled carried no `role` at all
  rather than naming one of them. That input was `Reconciled`, which never travelled through an
  `edit_copy` -- so the rule went with the function that could read it, at `P55`.

  !! **THE COST OF THE DELAY IS MEASURED, AND IT IS TWO BOXES POINTING THE WRONG WAY.**
  `docket-role-is-per-page-not-per-alteration` T1 sat `[?]` in Roy's own queue asking the question
  this answers, and `docket-defects` T7 would have DELETED `Schedule.role` -- on a verify reading
  *"`grep -rn "schedule\.role\|s\.role"` was already empty"*, which returns empty because the
  reader is spelled `page.role`, where `page` iterates `docket.schedules`. **A box that could be
  ticked honestly while removing live provenance.**

- **#82.** **`prove_unchanged` IS REBUILT TO BE THE PROOF IT CLAIMS TO BE, NOT SWAPPED FROM ONE
  BRANCH TO THE OTHER** (Roy, 2026-09-03): *"We will modify prove_unchanged to be what it needs to
  be instead of just does the ast parse the same."*

  **It settles a cross-TODO contradiction**, and it settles it against BOTH sides rather than for
  one of them. [`python-cannot-read-python`](../TODO/python-cannot-read-python.md) **T35** deletes
  the `ast` branch and runs `stripped` everywhere;
  [`lexer-and-language-findings`](../TODO/lexer-and-language-findings.md) **T24** asks the gate to
  admit the one docstring move `Addressing: #20` rules in *"and still FAIL when any other token on
  that line moves"*. Each was written as though the other branch could carry it.

  !! **MEASURED 2026-09-03, AND NEITHER BRANCH CAN DO WHAT ITS OWN TASK ASKS.** Three facts, each
  from running the shipped function over `'def g(): """d."""'` and its two-line form:

  | | measured | what it costs |
  | --- | --- | --- |
  | `ast.dump` carries **no** `lineno` and no `col_offset` | the ruled move and an UNRULED move (`def g(\n): """d."""`) fingerprint **identically** | **T24's second clause is already false under `ast`.** The branch it was written for cannot fail on a moved token, so `ast` was never the thing that could satisfy it |
  | `_without_comments` refuses on `spanning_quotes` **presence** (`:130`) | all four Python sources return `unprovable` | **T35's verify passes while the gate stops proving.** `import ast` goes; every Python file holding `"""` or `'''` becomes a counted failure |
  | `paragraphs_lexical` emits **zero paragraphs** for a Python docstring in any of the three forms | with the refusal lifted, the stripped text keeps `"""d."""` verbatim | **the gate would refuse the edit the tool exists to make.** Docstring CONTENT enters the fingerprint, so every rewrite fails |

  **The third is the one that makes this a rebuild rather than a swap.** `stripped` deletes what
  the lexer calls a comment, and Python's row does not call `"""` a comment -- correctly, since it
  is a string. So *"run `stripped` for every language, Python included"* is not a smaller proof of
  the same claim; **it is a different claim, and a false one** -- `prove_unchanged`'s own docstring
  at `:7-9` promises *"prose changed and the rest reads the same"*.

  ! **T35 IS THEREFORE BROKEN AS WRITTEN**, in this repo's sense: its verify is
  `grep -n 'import ast' prove_unchanged.py` coming back empty, and that goes green on a gate that
  has stopped answering. `docs/gates.md`'s rule, arriving on the gate that most needs it --
  *"does the check pass" is not the question; "could the check fail" is.*

  **What the rebuild waits on is named, not scheduled here.** The stripped proof cannot read
  Python until the lexer types a Python docstring as prose and stores a same-line one as the
  SUFFIX of its declaration's line -- which is
  [`doc-on-the-declaring-line`](../TODO/doc-on-the-declaring-line.md) T4 -- and until
  `_strip_strings` is stateful, which is this file's own R25. **Until both land, deleting the
  `ast` branch removes the only proof that runs.** A thing whose dependencies are broken is
  refused, not worked.

- **#83.** **`binder/page.py` IS THE READ END, NOT A LEAF -- ONLY A FLOW MAY REACH IT FROM
  ANOTHER AREA** (Roy, 2026-09-03): *"I think this one is decided by flows are the orchestrators
  and are allowed to reach across, the sections read/middle/write/machine/probably another one
  or two as well are meant not allowed to reach across subpackages."*

  **It closes `containers-and-verification-are-unwired` T33**, and it is the SAME rule as `#80`
  and `conventions.md`'s own -- *"No direct coupling inside of ends and middle, flows are neither
  they run the steps"* -- applied to the one case that file left `[?]`: T33 asked whether `Page`
  is a shared LEAF like `Paragraph`, or the read end's own artifact. **It is the second.** A leaf
  sits outside every area's own subpackage -- `machine`, `reading`, `concordance` -- so any end
  may import it without crossing anything. `page.py` sits INSIDE `binder`, which IS the read
  end's own package, so it is what the read end produces, not a shared building block. Nothing
  new was needed to decide it; the general rule already answers the specific case.

  !! **SO `results/compositor.py` IMPORTING `Page` AND `page_for` IS A CROSSING, CONFIRMED
  RATHER THAN DISCOVERED.** `conventions.md`'s own coupling table already measured it,
  2026-08-31: `WRITE END -> READ END results/compositor.py Page, page_for`. This ruling settles
  the open question the table's neighbour left standing; it does not add a new finding.

  **What this confirms rather than changes:**

  | task | what it already said | status after `#83` |
  | --- | --- | --- |
  | `containers` T32 | route the compositor's page through a flow, not a direct import from the read end | **correct as written** -- the flow-mediation half of `#80`'s READ/WORK/WRITE shape, applied to a container instead of a byte |
  | `collator-defects` T29 | delete the three remaining cross-area imports named in `tests/test_areas.py` `KNOWN`, including `results/compositor.py: comment_review.binder.page` (`:70`) | **correct as written** -- that entry is a crossing to close, not a legitimate leaf-import to remove from `KNOWN` |

  **What T33 asked for was a decision, not code**, so closing it records the ruling; T32 and T29
  do the work it authorizes.

- **#84.** **AN UNRULED PROHIBITION WRITTEN INTO A PROJECT FILE IS ITSELF A DEFECT** (Roy,
  2026-09-03, on `the-cue-legend-and-its-round-trip`'s "WHAT A LEGEND MUST NOT BECOME"
  foreclosing the three candidates `the-cue-legend-was-never-written` T2 posed): *"this is
  up to me and the agents role to determine and the backend's role or whoever wrote the
  absolute in there was wrong to put an absolute in anything ever. Every current condition
  and consideration is open for discussion and change if deemed appropriate ... I make
  decisions and then new stuff comes up and I change my mind. Absolutes are a desease."*

  **THIS DOES NOT SETTLE CONTRADICTION #5 BY CHOOSING AN ANSWER.** It settles it by naming
  why one side read as though it already had one. `the-cue-legend-and-its-round-trip`'s
  Objective asserted a permanent constraint -- *"a second list of letters written somewhere
  else is the duplication that file exists to end. The legend belongs where a role's terms
  already come from"* -- with no Roy attribution and no citation. That is the exact shape
  `CLAUDE.md` already warns against, *"an absolute gets asked about before it is written
  down"*, except here it was WRITTEN rather than asked.

  ! **CORRECTED IN THE FILE ITSELF, NOT CLOSED.** The paragraph now reads as a
  consideration, and `vocabulary.toml` stands beside `the-cue-legend-was-never-written`
  T2's three candidates -- the brief, a reference of its own, each role file -- as one more
  option, not the forbidding answer. Neither that T2 nor this file's T1 is closed or
  superseded; the decision stays open, with Roy and the `agents` lane, for whenever it is
  made.

  !! **THE PRACTICE GENERALISES BEYOND THIS ONE PARAGRAPH.** A prohibition, a "must", a
  "the only way", written into a TODO, a decision-log entry or a docstring without a dated
  ruling behind it is asserting a permanence nobody granted -- and Roy changing his mind
  later is not a defect in the record, it is the record doing its job. Finding another
  instance is a finding to correct where it sits, not licence for an unprompted sweep.

- **#85.** **A TEMPORARY GIT BRANCH IS THE LEANING FOR 7a'S DELIVERY -- PROVISIONAL, NOT A
  RULING** (Roy, 2026-09-03): *"This is PROVISIONAL because until I see it work it is hard
  to know but I am leaning towards option 3 still. It is the tool that the humans know how
  to use and are used to using to review and resolve diffs."* And, the same message: *"It
  would be the full page/file or set of files that get changed so it is not disjointed."*

  **IT DOES NOT CLOSE ANY OF THE FOUR OPEN TASKS** --
  [`7a-can-prove-the-change-by-applying-it-to-a-copy`](../TODO/7a-can-prove-the-change-by-applying-it-to-a-copy.md)
  T3, and
  [`the-author-approves-blocks-and-never-sees-the-page`](../TODO/the-author-approves-blocks-and-never-sees-the-page.md)
  T2, T6 and T9 all stay `[?]`. A leaning stated as provisional is not a decision a task can
  close against -- `#84`, three commits earlier in this same log, is the rule this entry is
  itself careful not to break.

  ! **TWO REASONS ARE GIVEN, AND ONLY ONE IS ABOUT THE TOOL BEING FAMILIAR.** The first is
  the author's existing fluency with git. The second is a property of the mechanism itself:
  a branch diff is the FULL page, or the full set of pages, changed together -- not the
  per-paragraph list `SKILL.md:987-1005` presents today, which is what "disjointed" names.

  ! **THAT SECOND REASON IS WHY ONE LEANING ANSWERS THREE TASKS AT ONCE, NOT JUST ONE.** The
  four open tasks framed this as three separate choices; a branch whose diff is always the
  whole changed file answers them together:

  | task | its question | what a git branch would mean |
  | --- | --- | --- |
  | `7a-can-prove` T3 | diff instead of, or alongside, the block | a branch's diff replaces the block; there is nothing else to show |
  | `the-author-approves` T2 | when does a whole-PAGE read happen | answered as a side effect -- a branch diff is whole-file by construction, so nothing separate has to be built |
  | `the-author-approves` T6 | the delivery mechanism itself | this IS the candidate it names -- *"a temporary branch with the diff... so they can use git's tools to accept it"* |
  | `the-author-approves` T9 | keep or cut the five-part listing | not answered here -- T9 is explicitly blocked on T2, and a leaning is not the ruling T9's Verify asks for |

  !! **NEITHER REASON IS A CLAIM THAT THIS REPO'S OTHER CHECKS WORK BETTER AGAINST A
  BRANCH.** `7a-can-prove`'s Objective already notes the interaction: `prove_unchanged`
  compares against a base ref, and a temporary branch gives it an unambiguous one -- worth
  re-checking once there is something to run, not assumed now.

  ! **NOTED ON ALL FOUR TASKS, DATED, NOT WRITTEN AS THE ANSWER.** Whoever next works one of
  them reads this leaning; none of them may be closed on the strength of it alone.

- **#86.** **AN ESCALATION IS ANSWERED WITH A DiffMark; A COMPOSITION RE-READ WITH A FRESH
  Mark** (Roy, 2026-09-04, *"That seems reasonable"*, to the recommendation below). Closes
  [`a-revise-answer-has-no-artifact`](../TODO/a-revise-answer-has-no-artifact.md) T14.

  **What a slot seeds follows the question the place poses, not which turn it is.** An
  escalation asks a role *does your finding still stand*, and the four DiffMark answers are
  that question's: hold, withdraw, correct, patch. A composition re-read -- two roles editing
  different sentences of one paragraph, or an add -- has no finding in dispute. It asks *is
  this composed text right*, and that is a Mark's question: `clean` accepts it, `query`
  refuses it with a reason, `correct` or `patch` fixes it. `docs/the-turn.md` already read
  that way; `desk/diff_mark.py`'s header took no side until this.

  **A DiffMark does not become a Mark.** The collator compares copies, not marks, so applying
  a DiffMark is an edit to its role's copy at the address: `hold` leaves it, `withdraw`
  reverts the paragraph to the base text, `correct` and `patch` write `change`. Then collate
  runs again. A composition applies the same way -- the composed text is written into every
  role's copy at the address, each role's Mark edits its own copy, recollate.

  **Refused: a fifth DiffMark answer, `accept`**, so a role could take a composition without
  retyping it. Measured on the game's hand 3: two adds were resolved as one `withdraw` and
  one `correct` carrying the merged text -- it worked, and it cost a role restating a
  paragraph nobody disputed. A fifth answer reopens a closed set to cover a question the
  other artifact already answers.

  **What it costs.** `batch_of` (`9406b3b`) seeds every reread as a DiffMark slot and has to
  seed a Mark slot over the composed text instead -- T21. A lone add on the Mark path re-reads
  forever unless it composes without a re-read, which is T13's case. P2 and P6 on the 0.2.4
  plan now have their answer sets named and are still to build.

- **#87.** **THE COPY CHIEF'S RULING IS ITS OWN OBJECT, ONE PER RESOLVED PLACE, ON THE MASTER
  PROOF** (Roy, 2026-09-04, in five messages). Closes
  [`a-revise-answer-has-no-artifact`](../TODO/a-revise-answer-has-no-artifact.md) T9, which asked
  what records HOW the chief ruled, since an edit copy cannot.

  **Where it lives.** On the master proof, beside the roles' copies, together with a record of
  each turn: *"2nd option as part of the master-proof."* Publishing keeps it on one sheet the
  same way -- the chief collates the editors' marks onto the master proof and writes their own
  rulings on it, and the compositor sets from that. So the master proof is also the state
  between turns: a turn takes it, appends its record, and rewrites the rulings.

  **What it is.** A chief-only object, not a `Mark`. Roy: *"stet, taken_in, and the third one
  are not rulings that fit the other roles and so should not be added to the Mark class. That
  makes it a different object."* The same reasoning kept `DiffMark` out of `desk/mark.py`
  (`#22`, `#86`): a different question gets a different artifact, and the seven stay seven.
  Its name is `Determined`, Roy's proposal -- *"Determined probably works"* -- taken until a
  trade word turns up. `pass` and `passed` are off limits as keywords; `settled` was measured
  out on 2026-08-24.

  **Every resolved place carries one.** Roy: *"each spot gets this resolution even if it was
  automatically set by the program instead of the copy-chief directly acting."* Stage 8 and a
  re-run cannot otherwise tell a place nobody disputed from one the chief overrode.

  **The three answers, split by whether the roles ever agreed** -- `Vocabulary: #29` named
  them; this says when each applies:

      stet        the roles agreed, on a turn or at once, and the chief lets it stand.
                  The program sets this one on the chief's behalf.
      taken_in    they never agreed; at the cap the chief takes one side's text in.
                  THE ORIGINAL AUTHOR IS A SIDE: *"the original is a taken_in option
                  because it is a disagreement between the roles and the original
                  author and the copy-chief should have the option to pick that."*
      recast      they never agreed; the chief writes its own prose over every side.

  Roy: *"if the resolution agrees then it is stet, if the resolution never agrees the
  copy-chief gets to do taken_in or the rewording itself."*

  **Composition is not a fourth.** Roy: *"any change has to, even if it is composed, be sent
  back to the reviewers because they could have changed sentences fixing one mis-statement in
  contradictory ways creating something that is still wrong."* A composed text goes back as
  `#86`'s fresh-Mark re-read, so it reaches the chief only as a `stet`, once the roles agree
  on it.

  **What this supersedes.** `#29`'s gloss of `stet` -- *the original stands; the correction is
  declined* -- and `vocabulary.md`'s 2026-08-24 gloss -- *emitted where two roles could not
  agree, pointing at the mark it chose, or neither*. Both are the cases `taken_in` now holds.
  And `#30`'s *"a settled place keeps its mark"* with no chief act: it is a `stet` now, set by
  the program. `#30`'s shape otherwise holds -- the chief's edit copy is still one mark per
  place and an ordinary edit copy, DERIVED from the `Determined`s rather than folded directly
  from the roles' marks, so the write end reads what it reads today.

  **What it answers from earlier in the same day.** The record is the fold's HOW; the chief's
  copy is the fold's WHAT. Roy's worry -- *"that messes up the copy-chief edit copy a little
  because it would be the composition of the role edit copy and the final edit copy"* -- is
  the two jobs one artifact was doing, and the split is what ends it.

- **#88.** **AGREEMENT IS THE TEXT ALONE, AND IT TAKES EVERY OWING MARK** (Roy, 2026-09-04,
  *"yes"* to the question as put: does the text alone decide it, and does it take everyone).
  Closes [`a-revise-answer-has-no-artifact`](../TODO/a-revise-answer-has-no-artifact.md) T28
  and T30.

  **What it changes.** `flows.collate._identical` refused two marks whose `change` matched
  byte for byte when their instructions differed, and `desk.collator.reconcile` groups by the
  quoted sentence, so a `patch` and a `correct` carrying one text never reached the test.
  MEASURED in the game, hand 2: three roles held one text for two turns as patch / correct /
  patch and the place stayed a re-read. Under this, marks whose `change` is byte-identical
  agree, whatever instruction or sentence each quoted.

  **What it keeps.** Unanimity. Hands 3 and 5: two-to-one and three-to-one held until the
  last role came round or the cap fell. A role still holding has not agreed, and the cap is
  what exists for that.

- **#89.** **A LONE OWING MARK GOES BACK TO EVERY ROLE THAT MARKED ANYTHING BUT A QUERY** (Roy,
  2026-09-04: *"i think it needs to be sent back to all who marked anything other than
  query."*). Closes `a-revise-answer-has-no-artifact` T29.

  MEASURED in the game, hand 3: module-context's patch against three cleans landed as a
  `stet` at turn 0, and the three cleans had never seen the text. `#87`'s composition rule --
  *"any change has to be sent back to the reviewers"* -- applies to every change: a single
  owing mark is a re-read to the roles that marked the place, `clean` included, and a `query`
  excluded. `desk.collator.Reconciled.settled` -- *"one owing mark, nothing composed with
  it"* -- is no longer a resolution at turn 0; it becomes a `stet` when those roles agree.

- **#90.** **A QUERY FOR THE HUMAN RIDES WITH THE SET AND IS ASKED LAST; THE OTHER SHAPES
  ABSTAIN** (Roy, 2026-09-04: *"If any lanes marks query for the human. It needs to ride along
  with the set and asked later after everything has been else has been settled. The slot with
  the human query mark is unsettlable. The other query type is effectively defer to another
  role and so am abstaining from future discussions"*). Closes `a-revise-answer-has-no-artifact`
  T26. *Lanes* there means the roles.

  **By shape** (`desk.mark.Shape`):

      human-review-necessary   rides with the master proof to the end of the review;
                               the place is UNSETTLABLE by the roles or the chief, and
                               is asked of the human after everything else has settled
      outside-my-role          the role abstains from that place for the rest of the
      unable-to-determine      review -- it defers to whichever role can decide it, and
                               is not sent the place again

  MEASURED in the game: a query owed no change, took no part in the fold, was in no batch and
  on no master proof -- module-context's at hand 1's b74 and function-context's at hand 4's
  b72 both vanished from the record. Under this, a human-review query is carried and a
  deferring query is a fact about who is asked again.

- **#91.** **ONCE STET, ALWAYS STET, FOR THE WHOLE REVIEW -- AND NOTHING PERSISTS ACROSS RUNS
  BUT WHAT THE HUMAN ACCEPTED** (Roy, 2026-09-04: *"once stet always stet on the whole
  review"*, and, on the next run: *"No nothing persists across runs besides the changes
  accepted by the human."*). Closes
  [`no-mark-for-let-it-stand`](../TODO/no-mark-for-let-it-stand.md) T1.

  **Within a run**, a place the chief let stand is not re-raised on a later turn or at a later
  stage; its `Determined` is final and it leaves every later batch. MEASURED, T25: the fold
  today re-records every place at the current turn, so a stet at turn 1 read turn 2 after the
  next fold -- the same defect from the other side.

  **Across runs**, the tree is the only record. A later review reads the page as it stands,
  which is what 7b wrote, and may raise again what an earlier chief declined. No sidecar, no
  prior master proof handed in. The question this closes was filed on `clean` recording a
  declined proposal as *nothing found*; the answer is that the declined proposal leaves no
  trace by design, because the human's acceptance is the only thing that outlives the run.

  **The reason is the tree, not the record.** Roy, the same day: *"The reason it doesn't
  stay is because all changes have a semipermanent change to semantics that means that what
  was true last time may not be true this time."* A declined proposal was declined against
  the code as it stood; the next run reads code that has moved, and the finding is owed a
  fresh reading rather than last time's answer.

- **#92.** **A NON-OBJECT `claim` IS MALFORMED: REFUSED BY NAME, STACKED, AND REROUTED BY THE
  TASK AGENT** (Roy, 2026-09-04: *"We have something that checks the Marks correct? Can we
  just stack the errors and have the task agent reroute to the specific agents?"*). Closes
  [`claim-fallback-is-unreachable`](../TODO/claim-fallback-is-unreachable.md) T4 as (ii),
  the lean recorded there on 2026-08-22.

  **The case.** A role hands back `claim` as a string or a list where the contract owes an
  object -- hand-written JSON, an old example, prose where a field was expected. The
  prototype's `held.py` emptied it silently while sixty lines of fallback said the reviewer's
  words were preserved; they were discarded before that code ran.

  **What the tree does, measured.** `desk/mark.py:640` refuses a claim that is not an object
  by name -- *needs a `claim` object carrying false, true* -- alongside every other rule the
  mark broke; `flows.mark_errors` makes each refusal a `Revisit` naming the role, the place
  and all the reasons, sorted by role (`#72`); `collate` prints them, `check` prints them
  before the send, and `flows.turn` returns them for a turn. `claim_fields` and `claim_text`
  exist nowhere in `src/`, `plugins/` or `tests/`; the fallback left with the prototype on
  2026-08-25, and `prototype/` is kept as reference by its own README. So the ruling names
  what is built rather than choosing between two shapes, and the 0.2.4 plan's P12 -- delete
  the fallback -- has nothing running to delete.

- **#93.** **A STEP THAT FAILS STOPS THE CHAIN THERE; NOTHING DOWNSTREAM RUNS OVER IT** (Roy,
  2026-09-04: *"Failures at a stage get wrapped up and redirect the flow. Running farther than
  the stage is assuming the brokenness is not affecting the downstream pieces which seems
  silly."*). Rules [`the-flow-lives-in-the-command`](../TODO/the-flow-lives-in-the-command.md)
  T11, and it is general: a flow is a sequence of steps, and a step that found a gap is the
  last step that runs. The flow wraps what the step found and hands it back; the command
  reports it and exits.

  **The case that asked.** `gather` over a file it could not read ran stage 3 in full -- two
  `git ls-files`, an `ast.parse` of every tracked file, `annotate` over every paragraph -- and
  then refused, so the text listing carried annotations over a run that had already failed.
  It no longer does: a gather with an unreadable file stops at the page step, in both output
  modes, and the listing of a refused run shows the gap and nothing computed past it.

- **#94.** **THE BASELINE IS THE NAIVE WORKFLOW: ALL FOUR ROLES AT ONCE, NO REVISE, ZERO TURNS,
  AND THE TASK AGENT CAPS** (Roy, 2026-09-04: *"return the workflow to the v0.2.0 workflow with
  all agents at once and no revise step"*; *"The purpose of this is to get a baseline of how the
  system does on a real codebase with the naive implementation"*; and, asked whether the
  baseline runs zero turns with the cap after the first fold, *"Yes on 1"*). Tested live: *"We
  are going to put the current code in the plugins directory and the updates to the agents
  files. This will make it live and I will test it out on [my own projects]."*

  **What it settles.** Stage 4 is v0.2.0's shape again -- the four roles in one message, each
  reading once -- and stages 5b and 6b are gone with `references/re-review.md`. Stage 5 is one
  `collate`, then `cap`: every place carried forward is the task agent's to rule as copy chief,
  `taken_in` or `recast`, with no batch sent back. The `turn` command stays built and is the
  next experiment, measured against this. `#78` already put the number of turns in the task
  agent's brief rather than the code; this sets it to zero for the baseline.

  **What it does not settle.** Which role, if any, becomes the chief later; whether the
  turns earn their cost -- that is what the baseline exists to measure.

- **#95.** **A REVIEWER IS TOLD WHERE THE BINDER, THE LISTING AND ITS EDIT COPY ARE, AND READS
  THEM FROM DISK** (Roy, 2026-09-05, during the first live run of `0.2.4-beta`:
  *"The agents need to be told where the binder and their marks are at, and they can read from
  there."*). The stage-4 packet carries `BINDER`, `LISTING` and `EDIT COPY` as absolute paths,
  and nothing from those three files is pasted into a prompt.

  **The case that asked.** That run gathered 16,158 paragraphs into a 337 KB listing,
  and the packet named no binder at all -- so the brief's `addresser --binder` and
  `check --binder` lines pointed at a file the role had no path to. `#83`'s *"given, never sent
  looking"* stands for the installed plugin; the run's own files are what a role reads and
  fills, and they were always meant to arrive as the copy already did, by path.

- **#96.** **AN ADDRESS IS LOOKED UP FROM THE CODE, NOT FROM THE BINDER, AND A MARK MAY ADD THE
  ABSENT PLACE THE BINDER FILTERED OUT** (Roy, 2026-09-05, on a second live run's four lost
  `add`s: *"The cli that looks up addresses doesn't look up the address from the file, it
  looks up the address in the binder and that is faulty, because the binder filters the
  addresses. The address lookup is supposed to look it up from the code and allow that absent
  spot from the binder to be added by a mark."*).

  **What it settles.** The binder is a filtered view -- prose places by default, every place
  under `--include-absent` -- and a filter is not the set of places a page has. `addresser
  --anchor` answers from the page, so a gap or a documentation slot that holds nothing resolves
  whether or not the binder carried it; and a mark at such an address is accepted by the fold,
  which refuses an address only when the PAGE has no such place. `binder-defects` T16 -- does
  `--include-absent` describe the artifact -- is answered by making the artifact irrelevant to
  the lookup. The command as built reads no source file and prints *"anchors this binder
  carries"* when it fails; that is the defect.

  **Restated the same morning, in three parts.** Roy: *"The address-for or whatever it is
  called reads the original file line number and series type and returns the address. The use
  case is specifically that the binder is filtered by default because having the agents rule
  on Absent places is just noise and unnecessary work for them. So the binder being filtered
  is the correct way. The instructions for looking up the absent places needs to be explicit
  that the they are just filtered out and can be looked up using the command."* So: the lookup
  takes a line of the original file and a series and answers the address; the default filter
  stays, because a role ruling on empty places is noise; and SKILL.md and the brief say in so
  many words that the absent places are filtered out of the binder and are asked for with the
  command. The command as built takes the anchor's TEXT rather than its number, and the brief
  tells a role to ask with `def f():`; which of the two the argument is belongs to the work on
  `binder-defects` T22.

  **Ruled: the line NUMBER.** Roy, the same morning: *"The anchor is not unique so it does
  cause issues but I think that was an option discussed that they could supply the anchor as
  well and it lists all of the places with the line number but I would rather they stick with
  just the line number."* So the lookup takes a line number of the original file and a
  series, and the brief stops telling a role to ask with the line's text.

- **#97.** **THE BINDER NEVER DECIDES WHETHER AN ADDRESS IS WRITEABLE -- NOT AT COLLATE, NOT AT
  WRITE** (Roy, 2026-09-05, on how `#96`'s fold change should be shaped: *"If the address is not
  in the binder it will still be write-able on the write stage because the write stage doesn't
  look for what is in the binder. That is on purpose. Saying something needs to move and not able
  to because it is in another file causes issues"*).

  **What it settles.** The collator's refusal of a mark whose address *"names no place the binder
  carries"* is deleted, and nothing replaces it in the middle: `#62` bars the middle from a page,
  so it cannot ask whether the place exists, and the write end -- which opens the page anyway --
  is where an address that names nothing fails. That covers a `move` whose `claim.to` is on a
  file the run never gathered, which the write end sets like any other page. `known_addresses`
  stays for the two questions it still answers: the coverage count over the places a role was
  handed, and the revise diff.

- **#98.** **NO SEPARATE REVIEWER VIEW: A ROLE READS ITS OWN DRAFT BY SETTING ITS EDIT COPY**
  (Roy, 2026-09-06, ruling P1 of
  [`0.2.4-rework-the-binder-hands-the-repo`](plans/0.2.4-rework-the-binder-hands-the-repo.md):
  *"I think no - because the reviewer should be able to set its edit-copy using the proof
  setter cli. This should be stated in the brief to help. Not certain how to deal with unruled
  spots but that gives them the mechanism to see their draft if full"*).

  **What it settles.** The listing is not a reviewer's view. A role is handed a seeded
  `edit_copy`, fills it, and when it wants to see the result it runs `proof --copy` over its
  own copy -- which takes any copy, not only the chief's (`#76`, and the command's own header)
  -- and reads the draft tree that pulls. The brief has to say so; today it tells a role to
  read the listing end to end and never names the setter. Filed on
  [`agents-files-name-the-new-cli`](../TODO/agents-files-name-the-new-cli.md).

  **What it leaves open, in Roy's words.** What the setter does with a seeded place the role
  has not yet filled -- an *unruled spot* -- when it sets a partly filled copy. Filed as a
  ruling owed on [`7a-can-prove-the-change-by-applying-it-to-a-copy`](../TODO/7a-can-prove-the-change-by-applying-it-to-a-copy.md).

  **What it demotes.** The listing's own defects -- `NOT CHECKED` repeated per page, absolute
  paths, its unmeasured size -- are defects of a human-facing output and stay filed as such;
  they are no longer on the path a reviewer reads.

  **Corrected the same day by `#99`.** The two sentences above that put the listing off the
  reviewer's path went past what was ruled: `#98` answered how a role SEES ITS DRAFT, and the
  listing was the role's INPUT. `#99` is the ruling on the input.

- **#99.** **THE LISTING GOES. A REVIEWER IS HANDED THE BINDER AND ITS SEEDED EDIT COPY** (Roy,
  2026-09-06, ruling P2 of the same plan, on being shown that `gather` without `--json` prints a
  text report and the skill hands it to every role: *"This should go ... It is not
  necessary"*; and before that, *"listing is not something clearly defined and the question
  dies because there is not a listing thing anywhere anymore"*).

  **What it names.** `commands/gather.py`'s `_listing` -- the preamble, the numbered rows, the
  `--filtered` projection -- and the artifact `listing.txt` that stage 2 wrote from it. MEASURED
  2026-09-06 before the ruling: the code called it *"the text report a person reads"*, SKILL.md
  called it *"what a reviewer reads end to end"* at 17 sites, the brief at 6, the four agent
  descriptions once each, and the TODO holding its defects had been demoted on the ground that a
  reviewer handed the JSON never sees them. Three files, three readers. The ruling ends it by
  removing the thing rather than defining it.

  **What follows.** The term `listing` is retired; the four roles stop being given it; the
  packet is two paths, BINDER and EDIT COPY, and the brief says to read the binder. The
  listing's own defects -- `NOT CHECKED` once per page, absolute paths, the unmeasured trim --
  and the filtered-census address test are superseded, not fixed. The `f` series is untouched:
  it names front and back matter, and only its PRINTING was tied to the filtered projection.

- **#100.** **A GLOB THAT MATCHES NO PAGE IS NOT A FAULT; `topology --verify` REFUSES ONLY A
  PAGE NO DISPATCH COVERS, OR ONE TWO SHARDS CLAIM** (Roy, 2026-09-06, on being asked
  `staged-chain-untested` T2: *"I don't understand the question or why the question needs
  answered. If am agent uses a glob to specify and it comes back empty why would that matter?
  If this was a programming program it would matter agents can read the result and in some
  form reason about the result and modify"*).

  **What it settles.** The two fan-out guards of the design's section 2 are the whole of what
  a topology can get wrong against a binder: a page in two shards of one role, and a page in
  no shard of a role. An empty glob either leaves a page uncovered, which the second guard
  names, or costs nothing. So `fit` has two misfit kinds and not three, and P29's verify text
  -- *"it errors on a glob that matches no page"* -- is narrowed to what the guards already
  say. P33's *"a message naming the globs"* is kept by having the `uncovered` misfit name the
  role's globs beside the pages they missed, so the agent that wrote the glob sees it.

- **#101.** **THE 0.2.4 TOPOLOGY IS ALL FOUR AT ONCE: ONE STAGE, FOUR DISPATCHES, ONE REVISE**
  (Roy, 2026-09-06, on being shown that SKILL.md's stage 4 says *four reviewers, in parallel*
  while `what-a-reviewer-is-handed` P1 asks for `4a` then `4c`: *"I want the current topology
  to stay the 4 out in parallel but 1 revise step"*).

  **What it settles.** Stage 4 stays as written. The topology SKILL.md 1.9 builds is one stage,
  `4`, dispatching the four roles over every page, and stage 4 seeds it with one `distribute
  --stage 4`. The `4a`-then-`4c` serialisation is a topology the file can express and the
  design's table names (section 2, *the three topologies*); it is not the one this release
  runs, so P1 on `what-a-reviewer-is-handed` is superseded for 0.2.4 rather than built. The
  topology is a tuning knob (*Topology is a tuning knob, not an invariant*), and which knob a
  later release turns is a later ruling.

- **#102.** **THE ROLES MAY BE DISPATCHED SEQUENTIALLY; ONE MESSAGE IS NOT WHAT KEEPS THEM
  INDEPENDENT** (Roy, 2026-09-07, during the first live run over `src/`, after the four roles
  went out in two messages twice: *"We can tell the task agent that they are able to be
  launched somewhat sequentially. The topology and the file locations effectively isolate their
  work"*).

  **What it settles.** SKILL.md stage 4 says *dispatch all four in ONE message* and that the one
  message is what protects independent reading. It is not: a role reads the binder and fills
  its own seeded copy, named by the topology's stage and dispatch, and nothing a role writes is
  a path another role is handed. Independence is a property of the artifacts, so the roles may
  be launched one after another, and the proposal owes no note when they were. What the brief
  still forbids is a role opening another role's copy.

  **What follows.** SKILL.md stage 4's *ONE message* paragraph is rewritten to say the isolation
  comes from the topology and the copies -- filed on
  [`agents-files-name-the-new-cli`](../TODO/agents-files-name-the-new-cli.md), the agents lane's.

- **#103.** **A ROLE PLACES A MARK THROUGH `mark`, ONE INVOCATION PER RULING: THE TEXT GOES
  THROUGH A FILE, EVERYTHING ELSE THROUGH FLAGS** (Roy, 2026-09-07, on being shown a design that
  had the role write a marks file for the command to read: *"Can we just tell the cli which file
  to read for the text? And leave everything else in the cli pieces?"*).

  **What it settles.** The 2026-08-17 ruling -- a role edits a seeded template with its
  file-write tool, and calls no CLI per record, because no multi-line value passes through a
  shell -- was read as forbidding a fill command outright. It forbids the TEXT crossing the
  shell, not the command: a value spelled `@path` is read from that file, so a clause that wraps
  a comment line and a `change` that is a whole paragraph never cross it, while the address, the
  instruction, the claim's keys and a cite are ordinary flags. And the quoted clause is one
  statement -- Roy, the same day: *"a false clause is one statement not multiple paragraphs"* --
  so the inline form covers the ordinary case, and a clause the paragraph holds twice or nowhere
  is refused rather than guessed at.

  **What it is for.** MEASURED over the runs of 2026-09-06 and 2026-09-07: every role wrote a
  Python helper to fill its copy -- find the slot by address, substitute the false clause inside
  `raw_text`, append a second entry for a second ruling -- and each disclosed it, because the
  brief says a role writes exactly one file. The helper is what kept `claim` and `change` from
  drifting. Roy: *"we should have made a script that fills it in for them."*

  **And no bulk pass, on the same day.** A flag that marked every slot still null `clean` was
  drafted as `--clean-rest` and refused: *"It invites skipping reviewing each paragraph and
  regardless of the role. Each should have to certify that it has considered that paragraph as
  its role in respect to its remit."* There is no way to answer several slots at once, and the
  brief says why. The wider half of that -- a `clean` owes no reason today, so nothing in the
  contract records the consideration -- is filed as T7 of
  [`reviewer-prose-is-rules-not-guidance`](../TODO/reviewer-prose-is-rules-not-guidance.md).

- **#104.** **`prove_unchanged` IS THE ADDRESS/ANCHOR IDENTITY, BOUND FRESH ON BOTH SIDES, AND
  IT NEVER READS GIT** (Roy, 2026-09-07, on the gate reporting FAIL over line endings on a tree
  nothing had written to: *"We should change prove_unchanged to purely if all of the anchors
  have the same address then it is unchanged else this will cause us problems forever"*).

  **What it settles.** The gate compares one value: each page's `{cue -> anchor}` mapping,
  before the setting and after it. The anchor is the line of code verbatim -- `addresser.py`'s
  `emit(anchor, trigger)` stores `places[cue] = anchor` -- so the mapping moves when a code
  line's characters change, when one is added or removed, and when prose is written over code,
  and holds when a comment is rewritten, deleted or added, including a trailing comment on its
  own code line. MEASURED 2026-09-07 over `binder.py`, 176 places, seven edits: every case
  correct. Every code line is carried as some place's anchor -- 0 misses over four files in two
  languages -- which is what makes the mapping able to see a change anywhere in the code.

  **Both sides are bound fresh.** Roy, the same day: *"This has to be settled from a fresh
  binder flow not from the binder that was pulled before the galley-proofsetting work flow."*
  The binder the run has carried since stage 2 is what produced the write, so a gate reading it
  as the before side would be comparing the write against its own input. That is
  [`gates.md`](gates.md)'s measured failure exactly -- the round-trip identity scored 699 of 699
  on its first run by rebuilding each file from line positions it had just read out of that
  file.

  **And it never reads git, because the work may not be committed.** Roy: *"The reason it can't
  be git is because we could be running this on uncommitted work, to prepare it for a commit.
  So using git as the source of truth would negate that ability."* The gate takes no `--base`.
  File identity is a question already answered upstream: `flows/proof_setter.py` refuses when
  `held.sha != recorded`, and Roy, 2026-08-25, *"the sha is what says the file is still the one
  the agents read"*. So the sha proves the file is the one the run started from, and the gate
  proves the identity held across the setting. Neither question needs a commit to exist.

  **What it is for.** MEASURED 2026-09-07 on `claude-settings`, a clean tree with nothing
  written: the gate reported `4 unproven. WRITE's claim does NOT hold.` It compared each page's
  line endings against an untouched SIBLING FILE, so it failed on a repository-wide LF/CRLF
  mixture and would have failed identically whether or not anything was written. The AST
  comparison, which answers the actual question, passed every file it parsed. A gate that
  cannot pass on an unedited tree cannot gate a write.

  **A file with no page is out of scope, at exit 0** -- Roy: *"Currently report out of scope"*
  -- and it is never counted among the proven. **Two reasons, resolving in opposite
  directions**, and the report distinguishes them because they wait on different things: a CODE
  language with no record yet comes back in through a data row on the language table; a file
  that is NOT CODE -- Markdown, docs, references -- comes back in through its own read, review,
  resolve and write chain, which
  [`a-non-code-document-has-no-read-review-resolve-or-write-chain-of-its-own`](../TODO/a-non-code-document-has-no-read-review-resolve-or-write-chain-of-its-own.md)
  holds. Roy, on the second: *"those will never have a language but they will be editable
  eventually."* Neither is permanent, and neither is to be written as though it were.

  **What follows.** `results/prove_unchanged.py`'s AST proof, comment-stripping proof,
  `unprovable` class, spanning-quote refusal, sibling lookup and line-ending comparison all go,
  and with them `--base` and the command's git reads.
  [`prove-refuses-a-doc`](../TODO/prove-refuses-a-doc.md) T1 already names the split this must
  carry from the start -- NOT-CODE against CANNOT-BE-PROVEN. Whether this and
  `flows/revise.assert_addresses_held`, which asks the same question over the address SET and
  already binds both sides fresh, become one check is open. The design is
  [`design/results/README.md`](design/results/README.md).

- **#105.** **ANY LANE MAY WRITE TO `docs/design/`, AND WHAT GOES THERE IS INTENT AND
  UNDERSTANDING RATHER THAN RULES** (Roy, 2026-09-07, on the first design file written under
  that folder: *"Any lane upon clarification and explanation can write to docs/design/ as long
  as it is design intent and understanding not RULES and !!!!YELLING and YOU CANNOT and MUST NOT
  and all of the other subjective nonsense you like to put in things"*).

  **What it settles.** `docs/design/` belongs to no lane, and a lane that clarifies a piece
  writes the clarification there without asking. It joins the short list of files owned by
  nobody, beside the vocabulary and the two records -- `lanes.md`'s *Owned by no lane* table.

  **And the register is the condition, not a preference.** A design file says what a piece is,
  how it works and why it is that way. It does not carry rules, `!!` prefixes, capitalised
  sentences, or a prohibition addressed to the reader. Where a rule belongs somewhere else --
  `conventions.md`, `CLAUDE.md`, a reference under the skill -- the design file cites it rather
  than restating it in the imperative.

  **What it is for.** MEASURED the same day, on the file that prompted this. The first
  `docs/design/results/README.md` carried three `!!` prefixes, two capitalised sentences and a
  *"must not be reported as if it were"* -- written an hour after the same session had removed
  an invented prohibition from `reviewer-brief.md` for the same fault. The register is what
  separates a design doc from a rules file, and without it the folder becomes a second place
  rules live and disagree with the first.

  **What follows.** `docs/lanes.md` gains a `docs/design/**` row under *Owned by no lane*, and
  the file above was rewritten in the register on the day it was ruled.

- **#106.** **The exclamation marks and shouted capitals go by attrition, with no gate**
  (Roy, 2026-09-07, on being shown the size of the backlog: *"We will leave that alone at this
  time. Every edit from here on out will reduce those uses until they will be gone."*).

  **What it settles.** No test refuses them, and none is wanted yet. A file loses them when
  something else brings a session into it, and the count only falls.

  **What makes that one-directional rather than a hope.** `~/.claude/hooks/emphasis-guard.py` is
  a `PreToolUse` hook on `Write` and `Edit` that refuses a `.md` or `.txt` write introducing
  either shape, judging the text the write puts down rather than the file on disk. So new ones
  cannot land in prose while the old ones drain. It refused the first draft of this very entry,
  over its capitalised headline.

  **The backlog on the day this was ruled**, so a later session can tell whether it is falling
  rather than re-deriving it: over 538 tracked `.md`, `.py`, `.toml` and `.json` files outside
  `corpora/`, `plugins/` and `prototype/`, **5,286 lines opening with a bang and 8,833 runs of
  two or more capitalised words**. By area, the bang lines are `src` 1,636, `docs` 1,233,
  `TODO` 1,085, `tests` 436, `evidence` 311, `docs/plans` 301, the rest 284. Only 116 of the
  capitalised runs were written by `job-board` rather than by hand.

  **That count is looser than the hook's own rule and reads high.** The hook masks fenced
  blocks, inline code spans and the quoted-attribution form before it looks, and it takes three
  consecutive capitalised words rather than two. The number above did none of that. Anyone
  wanting the real figure runs the hook's `offences()` over the tree rather than a fresh regex,
  since a second definition of the same rule is two that disagree in silence.

- **#107.** **The binder carries one representation, and the flow owns which one is emitted**
  (Roy, 2026-09-07, on a finding that reached the page as nothing: *"something is looking at the
  filtered binder not the full one meant for the system. This also tells me the filtering is
  happening in the wrong spot. It is happening inside of the binder entirely instead of a
  representation of the binder on the output."* And then, on whether the parameter survives as a
  renderer's flag: *"Goes away."*).

  **What it settles.** `bind` builds `Page` always. The `absent` parameter goes, and with it the
  reasoning at `binder/binder.py:139` that the cut is *"the page's own, at the one moment it
  knows what it is being asked for"* -- the page does not know what it is being asked for, the
  flow does. A named classmethod produces the emitted shape, and only a flow writing a binder out
  for a consumer calls it. Roy: *"Maybe a classmethod that states it correctly. The result should
  be an output, not the internal representation."*

  **What it is for.** MEASURED 2026-09-07 on `claude-settings`. `module-context` found that
  `evals/real_sessions.py` reconfigures stdout at module level with no prose saying so, and filed
  an `add` at `b7`. The addresser answered the anchor lookup for that place and then refused to
  resolve its own answer, because the anchor half reads the page and `--resolve` reads the
  redacted rows. Four gates read the cue and none tested it; `proof` drafted the page without it
  and reported `5 page(s) drafted` at exit 0. The finding was correct, useful, and lost in
  silence.

  **The leak is visible in a type.** `flows/fan_out.py:113` declares
  `Shard = tuple[Dispatch, list[Page | RedactedPage]]`. A consumer that has to spell both shapes
  is one that cannot know which it was handed, and under this ruling it collapses to
  `list[Page]`.

  **What follows.** Three boxes on `0.2.4-the-agents-read-the-cli` were filed as separate
  defects of that chain -- the addresser's `--resolve`, `check` refusing an address that does not
  resolve, and `proof` refusing one the binder does not carry. They share this cause. Whether
  they are superseded into one piece of work or kept as three checks over a corrected binder is
  a scope call on that plan.

- **#108.** **`cap` rewriting every recast as `correct` is broken code, and is refused rather
  than repaired** (Roy, 2026-09-07, on being shown the behaviour: *"Broken code."*).

  **What it settles.** The defect is real and stays open. `cap` offers two answers, `taken_in`
  and `recast`, and writes every recast into the chief's copy as `instruction: correct` whatever
  the roles filed. MEASURED 2026-09-07: three addresses on `claude-settings`, one of them an
  `add` at an empty place. `correct` asserts an existing sentence is false; at an empty place
  there is no sentence, so the compositor wrote nothing and reported success. The chief had no
  route to a repaired `add` at all -- taking the role's text in hit a whitespace refusal, and
  recasting it downgraded the instruction to nothing.

  **Why it is refused and not fixed.** `cap`'s recast was written against a `recast` that has not
  decided what it is. `P14` of
  [`0.2.4-the-commands-for-the-middle`](plans/0.2.4-the-commands-for-the-middle.md) still owes
  it: the copy chief's own prose, with the docket recording the chief as who set it, reachable
  when a compose refused. A repair to `cap` before that lands is shaped by the gap and has to be
  undone, which is the standing practice `CLAUDE.md` records six instances of.

  **What follows.** The box stays open with what it waits on named. A plan that carries it cannot
  close on it, so the branch holding it either supersedes it onto the plan that owns `P14` or
  waits for that work.

  **WITHDRAWN 2026-09-08, and it was never Roy's.** The two paragraphs above are this session's
  inference, written inside a ruling whose only quoted words are *"Broken code."* Roy did not
  make the repair wait on `P14`, and on being shown that reading he corrected it: *"I didn't say
  it couldn't be designed now. My statement was that what is designed now to verify the program
  works end to end is subject to change and review once we see how it works end to end. Don't
  over-engineer it, KISS."*

  So the simple repair is the right one now, and it is one change: `cap` writes the instruction
  the roles filed instead of forcing `correct`, and a recast of an `add` stays an `add`. The
  chief's recast as a full act -- the docket attribution, the reachability when a compose refused
  -- is what gets reviewed after a run rather than designed before one. Filed as
  [`the-chief-has-no-recast-workflow`](../TODO/the-chief-has-no-recast-workflow.md) T1, with T2
  to T4 held for that review.

  **The observation this leaves standing** is that a ruling can be broadened by whoever records
  it, and the broadening reads exactly like the ruling. The quoted words are the ruling; anything
  around them is the recorder's, and this entry did not say so.

- **#109.** **The roles differ by the question they ask, not by the territory they read, and
  `module-context` is seeded with everything** (Roy, 2026-09-07, asked whether the seeding should
  narrow: *"You show me a paragraph that you are certain is not module-context and I will tell
  you why it is."*).

  **What it settles.** Every role is handed every place. A trailing comment on one line can be
  the evidence that a module holds a second concern, and so can an argument description; nothing
  in a file is outside the question *does this say one thing*. The same holds for placement,
  which is a relation between a sentence and the whole tree, so `ownership-context` has no
  smaller territory either.

  **And the two tiers are what the role files never say.** Roy, the same day: *"Block and
  ownership context are looking at the minutia. The other two are looking at levels of
  composition. To understand composition you have to read the whole thing and determine if this
  piece of the composition fits with the other pieces of composition."*

  **What it is for.** MEASURED 2026-09-07 on `claude-settings`: `module-context` answered
  `outside-my-role` on 39 of 71 places, and 694 of 888 on an earlier run. That was read as
  evidence the seeding was too wide. It is the opposite. Its own agent file tells it to read the
  module docstring, the section banners, the top-of-file commentary, the module-level bindings
  and whatever runs at import -- five named parts, and a function body is not among them. The
  role was doing what it was told, and narrowing the seeding would have built machinery to match
  the file's mistake.

  **The wider fault in the same files.** Roy: *"The rules that have been put in the agents
  folders read as a list of 'You shall only look at' and 'DO NOT DO' ... Those are not guides to
  better they are coding rules applied to agents and even then they are bad coding rules."* A
  reading list is a territory, and a territory quietly overrides the question stated above it.

  **What follows.** `collator-defects` T39, which asked whether to narrow the seeding, is
  superseded rather than answered. The work moves to
  [`reviewer-prose-is-rules-not-guidance`](../TODO/reviewer-prose-is-rules-not-guidance.md), and
  it waits: Roy, the same day, *"until the backend part can be run end to almost end without
  causing problems chasing the fixes on agents stuff is putting the icing on before you baked the
  cake."*

- **#110.** **The galley is pulled from the working tree, the compositor keeps the leading a role
  writes, and an address is verified twice against a full binder** (Roy, 2026-09-07, ruling three
  boxes that had been waiting).

  **The galley comes from the working tree, not from git.** Same reason as `Process: #104`: the
  system is run on uncommitted work being prepared for a commit, so a galley pulled from git
  would be missing the very edits the run is about. File identity is the sha check's, before
  composition. The line-ending worry the box was filed under dissolves, since nothing downstream
  compares line endings once the gate is the address and anchor identity.

  **The compositor keeps the leading a role writes.** Roy: *"what the role writes is what the
  software can keep. The copy-chief can remove on review."* The setter's own docstring says it
  sets the page and decides nothing, and dropping a blank line a role deliberately wrote is a
  decision, made by the one component defined as making none. Removal is the copy chief's act, at
  review, where the page is being read.

  **And the brief has to teach leading**, which it does not today. Roy: *"We need to tell the
  agents about leadings and that the originals get put back in. Any new spots need them added."*
  So a role is told that an existing place's original leading is restored for it, and that a
  place being newly filled needs its leading written. The brief currently tells a role that a
  change at a gap replaces the gap including its blank lines, which is a different rule and is
  the one that produced the refusal below.

  **What it is for.** MEASURED 2026-09-07 on `claude-settings`: a role wrote the leading blank
  the brief asked for, the write refused with a whitespace complaint at an address that was
  working, and removing the blank turned that loud refusal into a silently dropped finding.

  **An address is verified where the mark is placed, and again at the write.** Roy: *"There is
  always going to be a check in proof for marks because we can't be certain that a mark was not
  hand written into the json. So part of the flow is reading the marks and verifying against a
  full binder not a redacted binder that those addresses exist."*

  **The two checks answer different threats and neither replaces the other.** At `mark` the role
  is still present and can fix what it filed. At `proof` nothing can vouch for how a mark got
  into a copy, because a copy is a file on disk. Both ask the question of the full binder, which
  is what `Process: #107` makes possible.

  **The early check does not exist today, and what stands in its place fabricates.** MEASURED
  2026-09-07: `flows/fill.py` validates only the page half of an address, splitting at the `@`
  and finding that sheet. The cue is never checked against the page's own places. Where no slot
  exists at the address it does not refuse; it seeds a mark with an empty `raw_text` and the
  anchor taken from the entry the role supplied. That is the rule `desk/collator.py` already
  states for base texts -- the base is the binder's and never a returned mark's -- broken one
  layer up, and it is how an address that resolved nowhere became a well-formed mark that four
  later stages accepted.

  **What follows.** The addresser box asking it to resolve an absent place is superseded: with
  one representation the contradiction it names cannot be built. The `check` and `proof` boxes
  stay. The fabrication in `fill` is filed against the branch that landed it.

- **#111.** **An address is verified against the page it names, everywhere, and against a binder
  at no point** (Roy, 2026-09-07, closing four exchanges in which every proposal named the wrong
  authority. Supersedes the *verified twice against a full binder* half of `Process: #110`, which
  stands as the record of what was believed on the day).

  **What it settles.** Three stages ask whether a mark's address is real, and all three ask it of
  the page. `fill`, where the role is still present to fix what it filed. `check`, the gate a
  role runs before returning. And the write path, before it sets.

  **Why the page is the authority.** It carries both the absent and the present places of every
  series. Roy: *"All alterations are able to be set on both ABSENT and PRESENT versions of a
  series. And the compositor is able to recompose the page correctly."* So the page can tell a
  place that does not exist from a place that exists and holds no prose, which is the whole
  question.

  **Why the binder is the wrong authority everywhere.** The one on disk is redacted and always
  will be, so it carries only the places holding prose. It cannot make that distinction. Every
  version of these three boxes that named the binder -- and there were several, filed over one
  evening -- would have refused the valid `add` they were filed to protect.

  **And the write path already holds the page**, so its check adds no coupling. Roy: *"the galley
  sets alterations on a page then the updated page gets sent to the compositor to compose and
  land the page on disk. This is the way the system really works and it has worked well ...
  because this system needs the page it can also pre-verify that all alterations have addresses
  that match to the page."*

  **What the write path does not get is a binder.** Roy, the same evening: *"The galley and the
  compositor do not get binders they get schedules and pages. While it may seem silly while a
  binder only has pages. It will contain indexes and glossaries and references in the future so
  that is not necessary and it was never the design intent."* Of a page it needs the sha, to know
  the page is still the original, and now the places, to know the addresses are represented.

  **What it is for.** MEASURED 2026-09-07 on `claude-settings`: an `add` at `b7`, a real and
  empty place, passed `check` at exit 0, was carried by `collate`, ruled by `cap`, and drafted
  around by `proof` which reported five pages set with the comment on none of them. No stage
  tested whether the address resolved, and the stage that could have caught it first invented a
  seed instead.

  **A note on how this was arrived at**, because the shape of the error is more useful than the
  count. The rule was filed four times in one evening and superseded three times, and every wrong
  version came from an assumption about what a container holds rather than from reading what is
  written to disk. `conventions.md` already names that fault one level down, on a field: follow
  it to what finally consumes it, and one hop is the common failure. It applies to an artifact as
  much as to a field.

- **#112.** **What `collate` exits when it carries places forward and has unruled places**
  (Roy, 2026-09-11, ruling on `collate-command-defects` T20).

  **The question.** `commands/collate.py:335-354` checks escalations, then re-reads, then
  coverage, so a run holding an escalation and an unruled place exits 4. `SKILL.md:664-670` maps
  4 to ruling at max turns and 6 to sending the unruled places back, so a task agent acting on
  the code alone is never pointed at the unruled place. It is printed, and `SKILL.md:672` calls
  every printed line the work list, but no row of the table names it.

  **The two options put to Roy.** One: leave the exit code alone and add a line to the 3 and 4
  row telling the agent to send back any printed unruled place, a change to the agents' wording.
  Two: give the case a code of its own, so the table can name it, a change to `collate`'s
  exit-code contract. Roy chose the second: *"2"*, and gave the reason: *"Because that is the
  instruction that they should be given regardless of which round it happened"*.

  **Tasks.** `collate-command-defects` T21 implements the code; `agents-files-name-the-new-cli`
  T22 gives it its row in the table.

- **#113.** **What the proof's code check compares against** (Roy, 2026-09-11, ruling on
  `the-code-check-refuses-add-and-drop-on-a-docstring` T1, open since 2026-08-17).

  **The question.** `flows/proof_setter.py`'s `_prove` compares the code's syntax tree before
  and after, with docstring text blanked but docstring presence kept, so an approved `add` or
  `drop` of a docstring always fails it. The middle-chain smoke's `add` at `fib.py@a2` -- a
  docstring for `wrapper`, which had none -- stops the proof there: *"REFUSED at prove: fib.py --
  the executable code is not what it was"*.

  *"It would be stupid to say it fails or passes based on 'nothing changes' when we are
  specifically testing if the system is able to run end to end and that any requested changes be
  the agents happen"*.

  **Related, not ruled here.** `Process: #104` makes `prove_unchanged` the address/anchor
  identity, under which a docstring is not a code line and adding one moves no anchor. Which
  mechanism carries this ruling is the implementing task's to work out.

- **#114.** **Whether `ty` checks `scripts/`** (Roy, 2026-09-11, ruling on `smoke-middle-script`
  T56, raised when a review found `ty` and Pyright both report `str | None` in
  `scripts/smoke_fixture.py` when pointed at it, while bare `uv run ty check` passes because
  `pyproject.toml`'s `[tool.ty]` scope is `src` and `tests`).

  *"No"*. *"Scripts are not source or tests. They are convenience"*.

- **#115.** **What a turn's `correct` or `patch` is made against** (Roy, 2026-09-11, ruling on
  `no-command-for-the-middle` T32, raised when a hand-run turn found no answer can propose
  different text at an `add`'s empty place: a composition `correct` or `patch` quotes a base
  clause, and there the original has none).

  *"I agree with you that the turn correct or patch has to be against to modified text not the
  original. It wouldn't make sense in several cases including a drop or a correct and patch
  composed. I am not certain how we make composed edits that overlap"*.

  **Left open, in his words:** how composed edits that overlap are made.

- **#116.** **Whether an `add` at an empty place goes back to every role, and what settles it**
  (Roy, 2026-09-11, ruling on `no-command-for-the-middle` T35).

  **The question.** In the turn, the roles that never held an `add`'s empty place answered its
  re-read with `clean`, and `flows/turn.py` (daa86dc8) kept each as a plain `clean` rather than
  agreement, so the place stayed a re-read and the chief had to rule every one.
  `no-command-for-the-middle` T29 (30071cf1) seeds those roles a slot from the page so they can
  answer at all. Asked first whether such roles should be asked about the place, and shown
  `Process: #49` -- *"An add on a new place is sent back to all of them"* -- Roy: *"So I am going
  to go back to the original statement and so yes add to an empty goes back."* Then, on the
  turn: *"And on the revise yes their clean settles it"*.

  **What it settles.** `#49` stands for an `add` at an empty place, so T29's slot stands with it.
  In the turn, every other role answering `clean` at that place is agreement, and the `add`
  settles.

- **#117.** **What the write phase copies** (Roy, 2026-09-11, asked how
  `Process: #35`'s address gate should compare a revise once `revise.pull` stopped copying the
  whole checkout -- set 1, `galley-and-compositor-write-path` T13).

  *"It would be crazy to pull everything. We only need the files that can reasonably be reviewed
  or possibly written to. Also the agents are only asked to review certain files most of the time
  as part of the binder and only modified files need to be copied for the write phase"*.

  **What it replaces.** `revise.pull` built its revise root with `shutil.copytree` of the whole
  checkout -- on 2026-09-07, 424 MB with `corpora/` and `.venv`, and 1,948 path errors -- and its
  comment gave the reason: a docket naming only some pages still leaves a root holding every file.
  T13 as filed narrowed that to the tracked files; this narrows it to the files the docket writes.
  What the roles review is the binder's scope, which `gather` already sets.

  **What it leaves to the implementation.** The address gate compares the pages the revise holds
  against the same pages of the original -- measured the same day, gathering every file of this
  checkout for the gate took 249 seconds.

- **#118.** **What a later stage reads** (Roy, 2026-09-11, on `galley-and-compositor-write-path`
  T39: once a revise holds only the pages its docket writes, `#117`, does a later stage read the
  pages it did not write from the original).

  *"it always has the original but it also needs to new binder with the edits and a revised set of
  code"*.

- **#119.** **What a quoted clause is checked against** (Roy, 2026-09-12, on
  `no-command-for-the-middle` T39; `desk/collator.py:431-451` looks every quote up in
  `base_texts(binder)`).

  *"This is a faulty check"*, and *"It is the same type of error that assumed only visible
  addresses in the binder matter. The binder is the seed for what can be ruled on it is not
  everything that can be ruled on and it is not every file"*.

  Asked what it reads instead -- (1) the text at the mark's own address, read from the page,
  whether or not the binder holds that place or its file; (2) for a mark the turn wrote, the text
  collate composed and sent at that address -- Roy: *"1"*. Asked whether, for a turn's `correct`
  at an add's empty place, where the page holds nothing, it also reads (2): *"yes"*. Asked what it
  does where no page can be read, the checkout holding no file at that path -- the resolution
  check skips that case, `flows/collate.py:829-833` -- Roy: *"Refuse"*.

- **#120.** **Whether T33's test calls `_answered` directly** (Roy, 2026-09-12, on
  `no-command-for-the-middle` T41: the line in `flows/turn.py` that rewrites a claim's `to` is
  for a `patch`, where `to` is the replacement text, and on a `move` would overwrite the
  destination, but no real fold sends a move's end back as an escalation,
  `desk/collator.py:720-743`).

  *"Leave it open until we have experimented with the system enough to know what to do"*.
  T33, T38 and T41 stay open.

- **#121.** **Whether a deferring query at an add's empty place settles the add** (Roy,
  2026-09-12, on `no-command-for-the-middle` T42: since d4e98476 it does, as a `stet` marked
  "one", while `#116` speaks only of `clean`).

  Asked whether to keep that -- a deferring query already abstains everywhere else, so the
  adding role's `add` stands alone and settles -- Roy: *"Keep it"*.

- **#122.** **Whether the resolution check reports a page it cannot read** (Roy, 2026-09-12, on
  `no-command-for-the-middle` T45: `_resolution_problems`, `flows/collate.py:824-867`, skips that
  case citing `#97`, while the quote check refuses it, `#119`).

  Asked whether it should report it -- `#97`'s reason was about guessing from the binder, and here
  the page itself is read -- Roy: *"Report it"*.

- **#123.** **Whether a composition `correct` or `patch` at an add's empty place composes with the
  add** (Roy, 2026-09-12, on `no-command-for-the-middle` T48: in the smoke the add and the answer
  both stand at `fib.py@b8` and `c3`, and the chief rules each).

  Asked -- carried forward, the adding role and the answering role holding different texts until
  they agree or the chief rules; or composed, the answer being an edit of the add's own text --
  Roy: *"Carried forward"*.

- **#124.** **Whether a composition `correct` beside another role's `clean` adoption folds as an
  escalation or a re-read** (Roy, 2026-09-12, on T49: before 60e477e2 it folded as an escalation,
  since as a re-read).

  Asked, with the reason that two roles holding different texts at one place disagree -- Roy:
  *"Escalation"*.

- **#125.** **Whether the composition base and the drift check read the page** (Roy, 2026-09-12,
  on T51: `flows/collate.py:948` and `commands/check.py:96` read `base_texts(binder)`, which by
  reading differs from the page only for a file outside the binder).

  Roy: *"Read the page"*, the source the quote check reads (`#119`). Then shown that drift read
  off the page asks whether the page changed, which `#62` rules out of the middle, and that
  `collator-defects` T27 deletes drift -- Roy: *"Base only"*. Only the composition base moves; the
  drift half is superseded by `#62`.

- **#126.** **Whether set 2 merges with T33, T38 and T41 open** (Roy, 2026-09-12; `#120` leaves
  them open until the system has been experimented with).

  Asked whether to do T50, then merge set 2 into `feat/the-agents-read-the-cli` with those three
  left open on the 0.2.4 plan -- Roy: *"Yes, both"*.

- **#127.** **Where `#124`'s disagreement is decided** (Roy, 2026-09-12, on
  `no-command-for-the-middle` T52: a collator row that made `#124`'s case an escalation also
  escalated a turn-0 composition, since the collator cannot tell a `clean` adoption from a
  `correct` of a whole paragraph).

  Asked -- in the turn, where a place the turn asked about whose roles still hold different texts
  becomes an escalation, turn 0 unchanged, which also covers T54 and escalates `fib.py@b8` and
  `c3`; a collator row; or the turn marking an adoption in the copy -- Roy: *"In the turn"*.

- **#128.** **Whether T33 and T38 wait for experimenting** (Roy, 2026-09-12, on
  `no-command-for-the-middle` T41: `#120` left them open because no real fold sent a move's end
  back as an escalation; by reading, since 18e757ad a move whose ends still disagree after a turn
  escalates, so a `correct` answer on the next turn could overwrite its `claim.to`).

  Asked whether to do T33 and T38 before set 2 merges -- Roy: *"Do them now"*. `#120` is
  superseded for those two tasks.

- **#129.** **What a mover's answer at its move's destination end does** (Roy, 2026-09-12, on
  `no-command-for-the-middle` T59: in T57's two-turn run a mover's `correct` at the destination
  end landed on its own `clean` slot there, and the move kept its old text).

  Asked -- reach the move, a `correct` or `patch` changing the move's text and a `withdraw`
  withdrawing it; or refused there, pointing the mover to the origin -- Roy: *"Reach the move"*.
  Then asked whether T59's fix and T60, refusing a `clean` that carries a change, land before set
  2 merges -- Roy: *"Both first"*.

- **#130.** **Whether set 2 merges with T62-T65 open** (Roy, 2026-09-12: each round of set 2 had
  turned up a few more edges at a move's destination end; with T60 in, an answer that does not
  reach the move comes back to the role as a refusal rather than being lost).

  Asked whether to merge with `no-command-for-the-middle` T62-T65 left open on the 0.2.4 plan,
  against the rule that a branch's own findings close before it merges -- Roy: *"Merge now"*.

- **#131.** **Whether the smoke can plant a row that depends on `fill`'s seeded anchor** (Roy,
  2026-09-12, on `smoke-middle-script` T63: nothing after `fill` reads a mark's anchor -- the
  batch, the turn and the recast copy it forward, and the proof reads anchors off the page,
  `flows/proof_setter.py:641-653` -- so the smoke exits 0 with the seeded anchor emptied).

  Asked -- close T63 as unplantable and file a task to follow a mark's anchor to what consumes
  it; or give the write end a check that reads it -- Roy: *"Close; file the question"*.

- **#132.** **What an `add` at a place that already holds prose does** (Roy, 2026-09-12, on
  `mark-defects` T17, which the session had filed as a refusal from `SKILL.md:68`'s *"missing
  entirely"* and built at 384dc8cc, with no ruling behind it).

  Roy: *"Why would a mark refuse an Add at a place that is not empty?"* Then, asked what such an
  `add` does -- accepted as missing text added to that paragraph, its change still holding the
  existing text so nothing is lost; accepted and replacing the paragraph; or refused -- Roy:
  *"Adds, keeping the prose"*. Then shown that the smoke's `a0` add moves the old docstring's
  full stop and its `c12` add replaces `# base case` outright, and asked what "still holding the
  existing text" checks -- every word of it kept in the change, in order, punctuation free to
  move; or the text kept verbatim -- Roy: *"Words kept, in order"*.

- **#133.** **Whether `turn` exits 7 as `collate` does** (Roy, 2026-09-12, on
  `collate-command-defects` T21: `collate` exits 7 when places are carried forward and a role
  left a place unruled; `turn` uses `collate`'s codes and was not changed, while `#112`'s reason
  was *"regardless of which round it happened"*).

  Roy: *"Yes, turn too"*.

- **#134.** **What a mark's anchor is for** (Roy, 2026-09-12, on `mark-defects` T18: no code reads
  it after `fill` -- `mark`'s `--anchor-line` value, `DiffMark.anchor` and an `Alteration` each
  drop it -- while `SKILL.md:68` places an `add` "at the anchor named with it").

  Asked, with the note that `fill` copies the anchor from the page so the check could not fail
  as things stand -- Roy: *"Write end checks it"*: the write end refuses a mark whose anchor is
  not the page's at its address.

- **#135.** **Whether the write end refuses an alteration that carries no anchor** (Roy,
  2026-09-12, on `galley-and-compositor-write-path` T46: since 72470b0f an anchor that disagrees
  with the page is refused, and one that is absent is not checked -- a move's destination, a
  docket written before, or one written by hand).

  Roy: *"I don't know. What is the answer that is most likely to not confuse the agents or apply
  the edits as expected?"* The session's answer, taken on that test: refuse a missing anchor at a
  mark's own address, and exempt a move's destination. No agent writes the anchor -- `fill`
  copies it from the page -- so the refusal fires only on a docket the flow did not write, which
  is where an edit applying as expected is in doubt; a destination carries no anchor of its own.

  **Amended the same day.** The write end cannot tell a move's destination from a hand-written
  alteration: both arrive with no anchor (`flows/transcribe.py:81`), so the exemption could not
  be built. Asked -- the flow gives the destination the page's anchor there, so every alteration
  carries one and nothing is exempt; a docket field marking a destination; or wait for
  `move-is-a-composite-mark` -- Roy: *"Flow gives it an anchor"*.

- **#136.** **What CLAUDE.md says about changing the skill's prose** (Roy, 2026-09-12, on
  `agents-files-name-the-new-cli` T24: `CLAUDE.md:376-377` said a new rule replaces an existing
  one at budget, while `docs/limitations.md:46` records Roy, 2026-08-18, that a new rule does
  not have to displace another).

  *"We can just drop the section in CLAUDE.md and state the reference on the process of
  modifying the agent files."*

- **#137.** **Whether a mover's answer to a composition re-read at its move's destination end
  reaches the move** (Roy, 2026-09-12, on `no-command-for-the-middle` T62: `#129` settled the
  escalation answers there, and a composition answer still lands on the mover's own seeded slot,
  which `Mark.parse` refuses since T60).

  *"A move is two sided both have to resolve together"*.

  **Corrected the same day.** The question as recorded above says a composition answer at the
  destination is refused by `Mark.parse` since T60. The session wrote that from an implementer's
  reading and did not check it; in T69's two-turn run over a lone move, none of the four
  composition answers there was refused. T69 routes the mover's `correct` and `patch` there to
  the move (c7930fb2); what its `clean` and `query` there do is asked of Roy separately.

- **#138.** **What a mover's `clean` and `query` at its move's destination end do** (Roy,
  2026-09-12, on `no-command-for-the-middle` T69: the destination slot carries the origin's
  original text, uncomposed, so the composition table would read a `clean` there as a withdrawal,
  while the same `clean` at the origin keeps the move; a `query` written over the move entry
  would remove the move).

  Asked of the `clean` -- it keeps the move, both ends answering alike under `#137`; or the
  table's withdrawal applies -- Roy: *"Keeps the move"*. Asked of the `query` -- it is filed
  against the move, which stays, a human-review query holding both ends for the human and a
  deferring query abstaining at both; or it stays at the destination slot -- Roy: *"Holds both
  ends"*.

- **#139.** **Whether the chief may rule a move's two ends differently at max turns** (Roy,
  2026-09-13, on `no-command-for-the-middle` T85, which the session had filed as a refusal of a
  ruling that treats the two ends differently: round 3 found a chief ruling "original stands" at
  the origin and "the mover's move" at the destination is accepted, and the chief's copy then
  writes the whole move, so the origin's ruling is lost).

  *"I think the chief can rule on the drop/add sections independently. This is because it is
  supposed to be looking at the total composition by then and maybe the drop is correct but the
  words on the add are still bad"*.

  **Narrowed 2026-09-26 by `#195`.** The independence is of the WORDS at each end. Placement
  is one ruling for the pair, `taken_in` or `original`, given only on a move still unresolved
  at max turns; on an accepted move the chief sees the `drop` and the `add` and has no say in
  the move. The case recorded above -- original at the origin, the move at the destination --
  is not a legal pair of rulings under it.

- **#140.** **When the move branch merges** (Roy, 2026-09-13: five rounds on
  `feat/a-move-resolves-at-both-ends` had each turned up a few more edges of a move; round 5 left
  `no-command-for-the-middle` T88, a reworded move every role cleans never settling, and T89, a
  move whose origin is held for the human while the chief rules its destination).

  Asked -- one more round on T88 and T89, then merge, anything new filed rather than worked; or
  merge now -- Roy: *"One more round, then merge"*.

- **#141.** **Whether the Reconciled entry becomes a container** (Roy, 2026-09-13, on
  `containers-and-verification-are-unwired` T36, with T44's purpose named first as `#71`
  requires).

  **The purpose, from T44.** `desk.collator._outcome` builds the entry as `{address, roles,
  marks}`; `flows/collate.py` then adds a `composed` key to a re-read only, by mutation, and
  `flows.turn._disagreeing` strips it by hand when a re-read becomes an escalation. Four modules
  read it by string key. A container gives the re-read and the escalation their own shapes, so
  `composed` exists only on a re-read and cannot ride into an escalation, and every read is one
  `ty` can check. No defect has been measured from the dict shape.

  Asked -- a container, or stays a dict -- Roy: *"Container"*. `T43` builds it.

- **#142.** **What files exist between the stages, and whether a master proof is written** (Roy,
  2026-09-13, on `containers-and-verification-are-unwired` T42 and T37, parked 2026-09-01
  because the intermediate stage artifacts were not yet specified).

  **What was built since.** The chain now writes one file per hand-off, each written by one
  command and read by the next: `binder.json`, `topology.toml`, the copies, `proof0.json` and
  `batch1.json`, the roles' answers, `proof1.json` and `batch2.json`, `dispositions.json`,
  `chief-final.json` and `final.json`, `docket.json`, and the revise -- every one of them run by
  `scripts/smoke_middle.ps1`. The master proof has been written and read back since a40ae775,
  and `run_turn` and `refold` read its `stage`.

  Asked whether that answers T42 or needs a written specification -- Roy: *"Answered; close
  both"*.

- **#143.** **Whether three instruction-row flags stay** (Roy, 2026-09-13, on `mark-defects` T3:
  `can_declare_scope`, `rules_on_text` and `diffable` are set in `desk/mark.py`'s
  `INSTRUCTIONS` and read by nothing in `src/`).

  **What was measured.** `rules_on_text`'s one contradiction, a `drop` against an edit on the
  same sentence, already escalates: `desk.collator._sentence_key` compares a `drop` on
  `claim.drop` and a `correct` on `claim.false`, and one shared key is an escalation.
  `diffable` is False on `add` alone. `can_declare_scope` is True on `query` alone, and a bool
  cannot say which shape it admits, so `allowed()` would still need its `outside-my-role` literal.

  Asked -- delete all three; wire the scope flag and delete the others; or wire all three --
  Roy: *"Delete all three"*.

- **#144.** **Whether stage 8's whole-page read runs before the write** (Roy, 2026-09-13, on
  `stage-5-is-the-only-stage-with-no-independent-reader` T5, option (d), kept live since
  2026-08-17: stage 8 reads fresh but only after the write, and the objection that *"a proposal
  is not a page"* no longer holds, since 7a now puts the final text set as pages before the
  author).
  **SUPERSEDED by #276: the draft is set in a temporary folder and reviewed there.**

  Asked -- stage 8 reads the drafted pages before 7a, its findings in the proposal, a selective
  approval re-reading the pages it changes (T6); or stage 8 stays after the write -- Roy: *"Yes,
  before 7a"*. His caveat stands from 2026-08-17: the read is valid for a blanket approval only.

- **#145.** **Whether stage 5b hands `proof` a copy or a hand-written docket** (Roy, 2026-09-13,
  on `stage-5-is-the-only-stage-with-no-independent-reader` T12, raised 2026-09-02). `SKILL.md`
  names no stage 5b now; its one `proof` call, at 7a, hands it the chief's copy (`proof --copy
  <run-dir>/chief.json`), and the write end reads the docket transcribed from that copy. Asked
  whether that answers it -- Roy: *"Answered; close it"*.

- **#146.** **What the chief's recast of a `drop` writes** (Roy, 2026-09-13, on
  `the-chief-has-no-recast-workflow` T7: a recast keeps the roles' instruction since 2a5de914, so
  a recast of a `drop` stays a `drop` whose claim names the sentence to remove while its `change`
  lands the chief's prose, and `desk.mark._change_problems` never checks the one against the
  other; the chief's recast at a move's origin, 0f9657a0, has the same shape).

  Asked -- a `correct` from the original paragraph to the chief's prose, so the claim says what
  lands; keep the `drop` and land the prose; or refuse a recast of a `drop` -- Roy: *"A correct
  to the prose"*. T1's reason for keeping the roles' instruction, that a `correct` at an add's
  empty place writes nothing, does not reach a `drop`, whose place holds text.

- **#147.** **What becomes of the page rendering and the census file's listing-era tasks** (Roy,
  2026-09-13, on `the-census-is-mostly-intervals-nobody-rules-on` T19, the margin rendering
  deferred 2026-08-21: the listing it would have replaced is gone, `#99`, and a reviewer asks the
  `addresser` for a line's address).

  *"Shouldn't all of that be superseded by the current implementation. 3 weeks ago has caused
  lots of change"*, and: *"I do think there is a usefulness to the margin script but it should
  have its own todo. I think it has a script still there that can be pulled in once we fix the
  rest"*. The script already has one, `render-page-imports-flat-names`. Checked against the
  current implementation, T4, T5, T9, T10, T11, T17 and T18 are overtaken by the binder and by
  `#99`; T15 is delivered, the brief names `<BINDER from your packet>`; T26 repeats that TODO's
  T6; T14 and T16 still hold at other lines; T27 is one comment short. Roy, on that list: *"T19
  - yes move / the rest yes"*. So T19 moves to the script's TODO, T14 and T16 are re-filed on
  `agents-files-name-the-new-cli` with today's lines, T27 stays, and the rest are superseded.

- **#148.** **CLAUDE.md and conventions.md name no specific TODO or plan** (Roy, 2026-09-13,
  after a `CLAUDE.md` command comment was found pointing at a TODO the question had left).

  *"I think you should remove any line in CLAUDE.md or conventions.md that lists a specific todo
  or plan. The plans are where the information lives and CLAUDE.md and conventions.md are not the
  dumping ground for reference material"*, and on `TODO/README.md`: *"that is fine it is a
  general file"*. So a pointer to one TODO or plan comes out of both files; a general file or
  directory -- `TODO/`, `TODO/README.md`, `docs/plans/` -- stays.

  On the two passages that needed new wording, Roy: *"1 - Delete it - that is about the
  job-board and the tool takes care of this because you now always use it"* (the box-on-a-ruling
  paragraph in `CLAUDE.md`), and *"2 - Also not useful in helping you determine how to work in
  the project"* (the two examples of citing a plan as evidence, in `conventions.md`). And on the
  two sentences left beside them, which ruled that a T may not take its state from a P: *"Yep
  those go to. Now that the job-board handles this and the global CLAUDE.md states that the tool
  needs to be used for work progression"*.

  And on the rest of the T-and-P section, after a probe on a copy of the board showed the tool
  refusing a plan that names no T id, a task claimed by two plans and a plan closing a T, while
  accepting a TODO that says in words it waits on a plan: *"I does this well enough. Nothing but
  convention and collaboration keeps people and agents really honest and their is no reason for
  excessive dishonesty checking. The tool keeps plan steps from being added to a todo and that
  is the important part"*. So the section goes from `conventions.md`.

- **#149.** **The board's two directories are set in `board.toml`** (Roy, 2026-09-13, after
  job-board 0.10.0 was installed: `CLAUDE.md` passed `--plans-dir docs/plans` alone, with the
  TODO directory found by the walk, and named `--requires-roy`, which 0.10.0 refuses).

  *"yes go with board.toml"*. So `board.toml` at the root states `todo-dir = "TODO"` and
  `plans-dir = "docs/plans"` -- the two directories the board already used -- and a bare
  `job-board` finds both.

  Then, asked *"are those job-board commands in for the local CLAUDE.md update?"*, and shown
  that the global job-board guide lists the same three and that the directories were the one
  fact particular to this repo, Roy approved deleting them: *"yes"*. So `CLAUDE.md` loses the
  `# The board` command lines and the paragraph saying every invocation passes `--plans-dir`;
  the paragraph on the vendored `scripts/todo_tool.py` stays.

- **#150.** **How the rest of `0.2.4-the-agents-read-the-cli` is finished** (Roy, 2026-09-13,
  after `plan show` listed 46 open reasons on it: *"No lets finish the other 46 items on this
  plan"*). Asked three questions, he chose one offered option on each.

  On `brief-says-three-series` T6 and T7, which his 2026-09-12 notes give their own plan and
  branch: *"Draft their subplan"*. The option as offered said a subplan would let this plan
  close without them. It would not: the global workflow counts a subplan's boxes toward the
  parent's merge. So what is drafted is a separate plan on its own branch, which is what the
  2026-09-12 notes say, and the draft is put to Roy before the board is written. Shown the
  draft -- `0.2.4-an-f-correction-is-raised-alone` on `feat/an-f-correction-is-raised-alone`,
  founded on a new decision task T8 because the tool founds a plan only on an unclaimed task,
  with T6 and T7 moved to it -- Roy chose *"Approve the draft"*.

  On what `P5` closes against: *"A fresh run at the end"*. After the other sets land,
  `plugins/` is built and Roy runs the plugin on his own projects again;
  `P5` closes on that run's findings, not on the 2026-09-05 and 2026-09-07 runs.

  On the order: *"Approve as listed"*. Five sets, each a sub-branch off
  `feat/the-agents-read-the-cli` that passes the suite, `ruff`, `ty`, the floor, the vocabulary
  gate and the smoke before it merges, one at a time; agent prose goes last so it describes the
  finished code.

      1  the move and the chief       R T90 T63 T64 T91 T65 T92 T36; L T8 T9 T10; E T37; O T9
      2  check, fold, the write end   E T34 T35 T36 T42; K T47; H T32; J T16 T22; I T7; D T25
      3  tests and comment cleanups   Q T7-T12; H T34; S T15 T16
      4  scope command, agent prose   T T1 T2; A T16 T17 T18 T21 T26; C T14; I T5
      5  measurements, alongside      H T35; I T6; the P5 run

- **#151.** **What happens to a finding the work turns up, and the P5 build's version** (Roy,
  2026-09-13, asked where new findings go -- `workflow.md`'s default joins them to the branch's
  plan, while `#140` filed them and merged -- and what version the P5 build carries, with
  `0.2.4-beta.3` recommended).

  *"yes Broken is filed and fixed as well as consumer facing test failures (including agents as
  consumers) also get filed and fixed. Everything else can be either easily fixed immediately or
  dropped because they will likely get superseded"*

  *"it is also stupid to make a goal to find more bugs. There is an infinite set of them out
  there. They might be a countable infinite set but it is more likely an uncountable set so don't
  do that again. The goal is not to find bugs it is to make software that works correctly for the
  consumer."*

  On the version: *"go ahead and increment but honestly I don't care and the system doesn't
  actually care and until this becomes a releasable product no one else cares either"*.

  So on this plan: Broken code, and a failure a consumer meets -- an agent reading the shipped
  prose is a consumer -- are filed and fixed before it closes. Any other finding is fixed at once
  when that is easy, or dropped. The P5 build is `0.2.4-beta.3`.

- **#152.** **A mover's unanswered slot leaves its move open** (Roy, 2026-09-13, on
  `no-command-for-the-middle` T91: in a turn where the mover leaves its origin slot unanswered
  while every role holds one text, a reworded move settled and the same move unchanged did not,
  so the outcome turned on the rewording rather than on the mover).

  Asked whether a copy that already holds the one text is agreement without an answer -- Roy
  chose *"No: unanswered stays open"*. Neither move settles until the mover answers.

- **#153.** **A mover's answer at its destination reaches the move, though it holds a mark
  there too** (Roy, 2026-09-13, on T63: block-context moves b1 onto b3 and patches the comment
  already at b3; the batch shows it the moved text at b3 and its answer lands on its patch, so a
  `clean` there turns the patch into an adoption and the patch leaves the stage unruled).

  Roy chose *"To the move"*: `#129` and `#138` read literally, and the role's own patch stands
  for the other roles to rule on.

- **#154.** **One role's two moves to one place are a conflict sent back** (Roy, 2026-09-13, on
  T64: block-context moves b1 and b2 onto b3; its answer there reaches neither move and lands as
  a third mark, and which move's text the batch shows at b3 varies with Python's hash seed).

  Offered -- refuse it at `check`; the answer reaches both; the answer goes back to the role --
  Roy: *"the answer reaches both but it is a conflict that has to be sent back because the order
  and wording are ambiguous and probably need editing"*.

  **Superseded 2026-09-26 by `#196`.** Each move is its own placement; a wording collision
  between two of one role's arrivals goes back under `#179`.

- **#155.** **A held move's two ends go to the author as one move** (Roy, 2026-09-13, on T90's
  other end: a held origin now carries the move's `drop` to 7a, while a held destination carries
  no `add`, so approving the drop alone would lose the paragraph).

  Roy chose *"The add, asked together"*: per `#137` both ends ride to 7a and are put to the
  author as one move, approved or refused whole.

- **#156.** **The move semantics are provisional** (Roy, 2026-09-13, after `#152` to `#155`
  ruled four move shapes a test had constructed, and while the other sessions waited on a fresh
  build to run on real code).

  *"All of the 'move' semantics and things are provisional like the rest of the code at this
  point. I don't know how all of this is actuallly going to work and until we have tested it on
  code it is hard to see the problems"*

  So `#152` to `#155` stand as provisional, like the code they rule on, and a move shape is next
  judged on what a run over real code shows.

- **#157.** **A chief's recast at an empty place is an `add`** (Roy, 2026-09-13, on a failure
  set 1b found: at max turns a recast copies the instruction of the first role's mark at the
  place, so where that role filed a `patch` or `correct` at an add's empty place the recast
  quotes an empty paragraph, `disposition` exits 0, and the closed proof is refused when read
  back -- the chief's prose is lost).

  Offered -- always an `add`; a role's filed `add` over its `patch` or `correct`, refusing the
  recast when none filed one; or refuse and have the chief name the instruction -- Roy chose
  *"Always an add"*. An empty place holds no sentence, so only an `add` writes anything there,
  which is the reason `#146` gives for a `correct` being wrong at such a place.

- **#158.** **The agent prose stops naming a paragraph's kind and annotations** (Roy,
  2026-09-14: `SKILL.md`, `reviewer-brief.md` and `compact.md` tell agents to act on a
  paragraph's kind and its annotations, while a binder row carries five fields -- address,
  anchor, start line, end line, text -- since `#12` dropped `kind` and `annotations` from the
  row, and stage 6's condenser refuses a paragraph whose kind is unresolved).

  Offered -- the prose stops naming them; the binder carries kind again; or a command answers
  kind on demand -- Roy chose *"Prose stops naming them"*. The agents are told what the binder
  gives them, and `compact.md`'s kind table and stage 6's refusal are rewritten around it.

- **#159.** **Stage 7b writes temporary files for the author to diff** (Roy, 2026-09-14:
  `write.md` and `SKILL.md` say the compositor puts the approved galley over the real files,
  while the `compositor` command only checks pages and writes nothing, so no command performs
  that write).

  Offered a write command or the task agent copying the pages over the files, Roy: *"This stage
  is write to temporary files that can be diffed for the human to read through"*. So 7b does
  not write over the real files, and no write command is built.

- **#160.** **Stage 7b runs no `prove_unchanged` check** (Roy, 2026-09-14, after asking whether
  `prove_unchanged` is still tied to Python, since a session on `0.2.4-beta.2` saw a docstring
  change come back as a code change through the Python AST).
  **SUPERSEDED by #276: 7b runs prove_unchanged, and that works.**

  What was read: the proof has two tiers -- Python through its own `ast`, every other language
  through this repo's comment lexer. The Python tier blanks a docstring's text and keeps its
  presence, so a reworded docstring passes and an added or dropped one differs. `proof`'s own
  check sets aside the presence at each declaration an approved alteration documents (`#113`);
  the standalone `prove_unchanged` command calls the plain fingerprint and does not, and the one
  agent instruction running it is `references/write.md`'s stage 7b check, which then says to
  restore the edit.

  Offered -- drop the 7b check, since `proof` already proves every drafted page against the
  approved changes and under `#159` nothing is written over the real files; or teach the command
  the approved changes -- Roy chose *"Drop the 7b check"*.

- **#161.** **Set 1c's edges: the general one is fixed, the move ones wait for the live runs**
  (Roy, 2026-09-14, after set 1c built `#152` to `#157` and met cases no ruling covers).

  The move edges: a refused answer at a mover's slot; two moves carrying one text into a place
  until its conflict is ruled; a recast at a move's empty destination where no role filed an
  `add`, still refused on read-back; a held destination two moves reach showing only the first
  move's `add`. The one not specific to moves: `disposition` exits 0 on a chief's recast that
  will not parse.

  Offered -- fix the general one only, with a test for the new refusal of a held destination
  whose page no copy holds; file and fix all five; or leave all to the live runs -- Roy chose
  *"Fix the general one only"*. The four move edges wait for what a run over real code shows,
  per `#156`.

- **#162.** **The rest of `0.2.4-the-agents-read-the-cli` keeps the small fixes and supersedes
  the hardening of the middle** (Roy, 2026-09-14: *"Before we get too much further on this.
  Remember that this is prototype code and I am starting to see the patterns that will allow
  this to be built correctly so we do NOT want to over-engineer this just yet."*).

  Offered -- keep the small fixes and supersede the rest; pause after set 1; or continue as
  planned with the least code -- Roy chose *"Keep the small fixes, supersede the rest"*.

  Kept, as something a live run or an agent meets: `binder-defects` T25, `collator-defects` T35
  and T36, `mark-defects` T22, the comment cleanups (`galley-and-compositor-write-path` T34,
  `collate-flow-defects` T15 and T16, `the-code-check-refuses-add-and-drop-on-a-docstring` T9 to
  T12), and the agent prose (`agents-files-name-the-new-cli` T16 to T18, T21, T29 to T31, T33,
  `stage-5-is-the-only-stage-with-no-independent-reader` T14, `reviewer-prose-is-rules-not-guidance`
  T5).

  Superseded as hardening of the prototype middle: `collator-defects` T34 and T42,
  `containers-and-verification-are-unwired` T47, `galley-and-compositor-write-path` T32,
  `mark-defects` T16, `reviewer-prose-is-rules-not-guidance` T7, `the-code-check-refuses-add-and-
  drop-on-a-docstring` T7 and T8, and `the-scope-is-git-in-prose` T1 and T2.

- **#163.** **A `correct` that drops sentences its claim never named reaches the chief as a list
  in `collate`'s report** (Roy, 2026-09-14, on `collator-defects` T36: the chief's copy has no
  field for a note, and every line `collate` prints is a refusal, a send-back, or a place for
  the chief to rule on, so no channel carried it).

  Offered -- a new list in `collate`'s report with no exit code of its own; carry the place
  forward as a re-read; or supersede T36 under `#162` -- Roy chose *"A new list in collate's
  report"*. Detection reuses `flows/fill.py`'s `_first_word_dropped`, which tolerates
  rewrapping; `SKILL.md` says what the task agent does with the list.

- **#164.** **The binder's root stays relative to the working directory** (Roy, 2026-09-14, on
  `binder-defects` T25: the addresser fails when run from a directory other than where `gather`
  ran, because `read_from.root` is written relative to the cwd, as Roy ruled on 2026-08-28 --
  `flows/gather.py:219` -- so that no absolute path carrying his home directory goes into an
  artifact handed to agents and kept as evidence).

  Offered -- supersede T25 and keep the ruling, since stage 1 checks that a run starts at the
  repo root; write the root relative to the binder file; or write it absolute -- Roy chose
  *"Supersede T25, keep the ruling"*.

- **#165.** **Each role's work is split per file, at five files a dispatch to start** (Roy,
  2026-09-14, on `agents-files-name-the-new-cli` T16: `SKILL.md` 1.9 fixes the split at one
  dispatch per role, and sizing it needs a figure no measurement gives -- 888 places over 71
  pages exhausted a session, 54 over 7 finished, and forks in the 888-place run filled about 100
  each).

  Offered a count of places per dispatch -- 100, provisional -- or superseding T16, Roy: *"Per
  file, first estimate at 5 files"*. So a role's dispatch holds at most five files, a first
  estimate that the P5 run is the first to test.

- **#166.** **`proof` is the compile step** (Roy, 2026-09-14, on `agents-files-name-the-new-cli`
  T21, which set 3 built as `python -m py_compile` on each drafted Python page at 7a: it covers
  Python only, and for Python it repeats `proof`, which parses each drafted page and refuses one
  it cannot prove unchanged).
  **SUPERSEDED by #277: prove_unchanged first, then the repo's own tools.**

  Offered -- `proof` is the compile step; keep `py_compile`; or have stage 1 find the repo's own
  compiler -- Roy chose *"`proof` is the compile step"*. So the `py_compile` step comes out, and
  `SKILL.md` names `proof`'s re-read of each drafted page as the check Addressing `#27` asked for.

- **#167.** **What stage 8 reads is still the proof** (Roy, 2026-09-14, after `#144` moved stage
  8's read before 7a: `SKILL.md` and `references/review.md` call that input the galley, while
  `review.md` opens *"WHAT YOU ARE HANDED IS A PROOF"* and the vocabulary defines proof and galley
  apart).

  Offered -- the galley, with `review.md`'s opening reworded to match; or still the proof, since
  a galley is a proof in the trade and the proofreader reads proofs -- Roy chose *"Still the
  proof"*. So `review.md` keeps its opening, and the vocabulary's definitions of the two words
  are brought into line with it.

  And, the same day: *"And just to be clear. It should be handed a proof that has been set. It
  should not be moving things around or giving the galley new Schedules of things to fix. That
  is a different thing entirely"*. So stage 8 reads the pages as set and reports what it finds;
  it makes no alteration and writes no schedule, and `review.md`'s line that a galley is what
  gets corrected while correcting is still free goes.

- **#168.** **The topology states the run: the roles in stages, each role's ways sized to its
  pages** (Roy, 2026-09-14, during the comment-review run over this session's shipped code,
  which was built as one stage of all four roles at three ways each, by `SKILL.md` 1.9's split).

  Roy: *"Btw this should have been done with the topology command and it should have been known
  to set it up flexibly using the topology command"*. Offered -- *"The order, in stages"*, *"The
  sizing, per role"* or *"Both"* -- Roy chose *"Both"*: *"Rebuild the topology with the order in
  stages and each role's ways sized to its pages."* And, once the run was under way: *"Continue
  with the review as you have started but the fact that this session building the tool didn't use
  the tool correctly tells me ot needs some work yet"*. So `SKILL.md` 1.9 has the task agent order
  the roles across stages and size each role's ways to its pages, and `topology --build` deals a
  role's pages by their weight rather than round-robin by path.

- **#169.** **The self-run stops at stage 4, and a move out of the code the chain cannot carry
  becomes a human-review query** (Roy, 2026-09-14, after `collate` refused all 23 move
  destinations of the run in `#168` -- 19 out of the code by path, 4 bare cues -- that `mark` and
  `check` had both accepted, with no command to take a placed mark back).

  Offered four routes for the send-back -- *"Roles fix by hand"*, *"Re-dispatch fresh copies"*,
  *"I fix them mechanically"*, *"Stop at stage 4"* -- Roy chose *"Stop at stage 4"*: no fold, and
  the stage-4 findings and the tool findings are the run's output. Asked what each refused move
  out of the code should become in a copy -- *"Human-review query"* or *"clean, per SKILL.md
  1.4"* -- Roy chose *"Human-review query"*: a human-review-necessary query at the origin naming
  the intended destination, so it reaches the author at 7a with its reason. The question said 18;
  the refusal holds 19. Filed against `move-is-a-composite-mark` T23.

- **#170.** **A reviewer is handed the brief by path, not pasted** (Roy, 2026-09-14, on
  `agents-files-name-the-new-cli` T39: `SKILL.md`'s opening said a reviewer reads
  `reviewer-brief.md` itself, while stage 4 and the four role files say the brief and the
  vocabulary are pasted into the prompt -- twelve pasted prompts came to about 540 KB in the run
  of `#168`).

  Offered pasted or by path, Roy: *"by path- no reason to duplicate the data that they are going
  to read anyway. It also lets them iterate through the pieces one at a time instead of loading
  up the context with a bunch of stuff that will matter but doesn't yet."* So stage 4's packet
  names the brief and the vocabulary by path, and the role files say a reviewer reads them from
  there.

- **#171.** **The self-run's tool findings are fixed under `0.2.4-the-agents-read-the-cli`, as a
  subbranch of it** (Roy, 2026-09-14, asked whether the findings filed at `82e3d753` join that
  plan, blocking its merge, or go to a plan of their own).

  Roy: *"go into the agents-read-the-cli because it was supposed to work with just the cli and it
  didn't. They probably need to be a subbranch of this again."* So the plan's merge waits on
  them, and they are worked on a subplan with its own branch cut from
  `feat/the-agents-read-the-cli`.

- **#172.** **A move's `change` is the snippet** (Roy, 2026-09-14, asked how a partial move --
  one sentence leaves, the rest stays -- is expressed, now that nothing reads the brief's
  labelled `to:`/`from:` change, `move-is-a-composite-mark` T24).

  Offered two flags on one move, a drop plus an add, or whole paragraphs only, Roy: *"--change
  is the snipit - this is subtracted exactly from the source text. The output paragraph is the
  part that has to be composed so the raw_text or text or whatever the full paragraph
  destination is gets the snipit inserted where it is supposed to be inserted. This was part of
  the design discussion over a week ago when the move was initially thought of as composed marks
  and then we thought we could get away with just the one mark"*. So a move's `change` is the
  moved text itself: the origin's result is its paragraph with that text removed exactly, and the
  destination's result is its paragraph with the text inserted where it belongs. It falsifies the
  premise `docs/the-mark.md` gives the one-`Mark` move -- that a move's origin has one outcome --
  which that section says reopens it.

- **#173.** **Refusing a move out of the code at `mark` is temporary** (Roy, 2026-09-14, asked
  where `#169`'s human-review query is made: `mark` and `check` refusing a destination that is not
  `path@cue`, or the fold converting the move).

  Roy: *"1) is temporary - the move or add or anything else is part of anything addressable.
  Still need to work on addresses for external documentss"*. So for now `mark` and `check` refuse
  a destination that is not `path@cue` and the refusal tells the role to file a
  human-review-necessary query naming it, marked provisional in the code and in the records; once
  external documents have addresses, a `move`, an `add` or any other instruction applies to
  anything addressable.

- **#174.** **A Schedule holds no alteration for a clean place** (Roy, 2026-09-14, after P1 of
  `0.2.4-the-cli-carries-a-real-run` (`87746e4b`) stopped `flows.transcribe.docket_of` writing a
  delete for every `clean` on a role's copy).

  Roy: *"Just so we are on the same page. A Schedule should not hold any Alteration for clean
  places. The galley will therefore not change any comment that does not have an Alteration and
  will leave the prose intact"*. So a place with no alteration keeps the prose it was read with.
  `docket_of` states the rule on the row's `owes_change`, so a `query`, which proposes no text
  either, writes no alteration too.

- **#175.** **A move's `raw_text` is the updated destination text** (Roy, 2026-09-14, asked for
  P7 of `0.2.4-the-cli-carries-a-real-run` where `#172`'s snippet lands in the destination
  paragraph, and who puts it in the destination's form).

  Offered -- the role writes the arrival as a second value, the tool appends and re-marks, or
  the role names the sentence it follows -- Roy: *"The raw text in the mark is the updated
  destination text"*. So a move's mark carries the snippet in `change`, removed exactly from the
  origin, and the destination paragraph as it will read with the snippet in, in the
  destination's own form, as its `raw_text` -- the premise `docs/the-mark.md` records from
  2026-09-02, that `raw_text` holds the edited text and so says where the text lands.

- **#176.** **An `add` takes the same shape** (Roy, 2026-09-14, on `#175` the same day).

  Roy: *"That is also how add has to work as well"*, and then *"The location and the snippet and
  the destination raw text"*. So an `add` carries its location (`address`), the text it adds in
  `change`, and the paragraph as it will read, with that text in, as its `raw_text`. At an empty
  place the two are the same text; at a place holding prose, `raw_text` keeps every word of the
  prose already there (`Process: #132`) and every word of the snippet, in order.

- **#177.** **The dropped-words list stays advisory in the rebuilt fold** (Roy, 2026-09-18, asked
  after `9b09c234` switched `collate` onto the Unit of Work and the list `#163` ruled in went
  with the old fold).

  Offered -- an advisory event, a refusal through the row's `reads` like `#175` and `#176`, or
  dropping the list -- Roy chose the advisory event. So the `correct` row carries the rule, the
  fold reports it as an event of its own and rolls nothing back for it, and `collate` prints it
  under its own heading for the chief, as `#163` has it.

- **#178.** **Copies gathered from different roots are refused by the bus** (Roy, 2026-09-18, the
  same question round).

  The old fold raised `MismatchedRoot`; the collate handler took `read_from` from the first copy
  and compared nothing. Offered restoring it or recording it retired, Roy chose restoring it. So
  the handler refuses where the copies' `read_from` differ -- one refusal per odd copy, then the
  rollback -- for the reason the old refusal gave: copies from different trees share no address
  space.

- **#179.** **One role's marks at one place compose, the way two roles' marks do** (Roy,
  2026-09-18, asked after `0bde30b8` made the rebuilt fold refuse any place two of one role's
  marks reach).

  The reviewer brief tells a role that a second ruling at an address "lands beside the first";
  the old write end refused the pair only where both produced an alteration
  (`docket-defects` T11); the rebuilt fold keyed a place's sides by role and silently kept one.
  Offered -- a `query` beside one proposal and nothing else, one ruling per role per place, or
  any pair composed -- Roy chose any pair, composed. So a role's marks that propose text at one
  place compose against the base as two roles' marks do: marks on different sentences compose
  into that role's side, marks on the same sentence are refused back to the role, naming both.
  A mark that proposes no text -- a `query` -- stands beside them and sends the place to the
  human as it does from any role.

- **#180.** **`#89` stands in the rebuilt fold, as one invariant** (Roy, 2026-09-18, asked after
  `6cea8547` put the turn onto the Unit of Work and `#89` was found to have no implementation
  left).

  The design of 2026-09-14 gave a place the state *stands* where "the one proposal is unopposed",
  written without being checked against `#89`, and the rebuilt fold carried `#89` for an `add`
  alone. Offered -- restoring it as one invariant, restoring it at the first fold only, or
  superseding it -- Roy chose the invariant. So a place settles on a text only when every role
  that read it, a role that filed only a `query` excluded, has proposed that text or answered
  `clean` to it. A lone proposal against cleans is carried forward as a composition to those
  roles, at the first fold and after a turn that leaves one side standing; a lone proposal at a
  place no other role read stands. An `add` going back to every reader (`#49`, `#116`) is this
  rule's case and no longer a rule of its own. The design's row is corrected.

- **#181.** **An answer's sources are verified before the fold, as a mark's are** (Roy,
  2026-09-18, the same question round).

  The old turn wrote the answers into the copies and folded again, which resolved every cite
  against the tree; the turn handler verified nothing. Offered -- verifying before the fold,
  verifying in `check --answers` alone, or leaving them unverified -- Roy chose before the fold.
  So the turn handler runs over the answers the source verification the collate handler runs
  over the marks; a cite that does not resolve is refused back to the role and the round rolls
  back, and `check --answers` reports the same. Opening a cited file is not a page read.

- **#182.** **A held move prints as one entry naming both ends** (Roy, 2026-09-18, the same
  question round).

  `disposition` printed a move a role sent to the human as one entry -- the paragraph dropped at
  one place and added at the other -- and the switched commands printed two unsettlable lines.
  Roy chose one entry per move. So two places that partner each other print as one line naming
  the origin and the destination, in `collate`, `turn` and `disposition` alike.

- **#183.** **The middle is rebuilt, and the old one is deleted** (landed 2026-09-18, on
  `feat/the-middle-rebuilt`; the design is
  `docs/superpowers/specs/2026-09-14-the-middle-rebuilt-design.md`, approved section by section
  with Roy on 2026-09-14).

  Sixty-seven commits, `4610640e` -- the plan -- to `29b7b0d6`. What replaced what:

  | old | new |
  | --- | --- |
  | `flows/collate.py` -- the eleven-act fold, the chief copy, the move order | `desk/evaluate/`, `desk/work/`, `flows/bus.py`, `flows/places.py` |
  | `flows/turn.py` -- the answers, the refold, the rule at max turns, the close | the answers and dispositions tables, the passes, and two handlers on the bus |
  | `desk/collator.py`'s reconciliation half | the marks pass; the module keeps source verification and drift |
  | `desk/determined.py` | the decided place, on the master proof |
  | `desk/diff_mark.py` | `desk/answers/` |
  | `desk/mark.py`'s `INSTRUCTIONS` and `text_at` | `desk/marks/table.py`; `text_at` deleted |

  The rules that were branches are rows in three tables, and nothing outside the three names a
  row. A place comes to one of six states; three passes take it there in the one order `decide`
  runs them; one fold commits every place or none. `collate`, `turn` and `disposition` parse,
  send one message, print the events and exit one of five codes -- `DRIFT`, `COVERAGE` and
  `CARRIED_AND_UNRULED` went, because every finding they named is now found before the fold
  opens and rolls the round back. `docs/the-turn.md` is what this behaves like; `docs/history.md`
  holds what the deleted modules did and how to read an artifact one of them wrote.

  It carries `#172` to `#182`: `#172` to `#176` were ruled as the design was written and `#177`
  to `#182` as the tasks landed. The design's own provisional list is unchanged and still
  provisional -- the single-`Mark` move, the states a place may be left in short of settling, and
  the answer and disposition vocabularies are as ruled to date and no further. Out of scope then
  and out now: addresses for external documents and a move out of the code (`#173`), and `stet`
  as a disposition row.

- **#184.** **The write end reads the proof's decided places** (Roy, 2026-09-18, on the final
  review of the rebuilt middle, finding C2).

  The proof holds each place's decided text; the chief's copy restated it as marks, found or
  synthesized, and `proof --copy` folded those marks again. Five defects were that second copy
  failing to reproduce the first, the last a synthesized `correct` over `patch`-only sides that
  carried no source and would not parse. Offered -- the write end reads the proof's decided
  places, or the chief's copy stays the input and the mark is repaired -- Roy chose the decided
  places. So `proof` transcribes each decided place whose text differs from its base, as the
  design of 2026-09-14 said; the chief's copy is the readable record of what was decided and no
  longer an input; `proof --copy` stays for a role's own draft.

- **#185.** **`drift_in` goes, as `#62` ruled** (Roy, 2026-09-18, the same round, finding D3).

  It compared a returned mark's `raw_text` with the binder's paragraph -- two JSON values, no
  page and no sha -- and since `9b09c234` it rolled the round back. Offered deleting it or
  keeping it under another name as a check on a hand-edited copy, Roy chose deleting it.

- **#186.** **A short shard or an unruled place rolls the round back** (Roy, 2026-09-18, the
  same round, finding D4).

  `#63`, `#112` and `#133` had a missing copy or an unruled place route back to the role while
  the places that did come back settled and the chief's copy was written. The rebuilt fold
  commits every place or none, and `9b09c234` made both refusals without the question being put
  to Roy. Asked now -- all or nothing, or settling what came back -- Roy chose all or nothing.
  So the role is named, nothing is written, and `collate` runs again over the repaired copies;
  the exit-code halves of `#63`, `#112` and `#133` are superseded, and what each says about
  naming the role that owes stands.

- **#187.** **The fold's base is the page's text, as `#125` ruled** (Roy, 2026-09-18, the same
  round, finding D5).

  The collate handler handed the fold the binder's paragraph text, and an empty string for a
  place the binder lacks, so an `add` or a `move` there was measured against nothing and first
  refused at `proof`, after the author approved. `#125`'s drop was recorded nowhere. Offered --
  the binder's text with a refusal for a place it lacks, or the page per `#125` -- Roy chose the
  page. So the collate handler reads each touched place's text from the page, as `mark`,
  `check` and `proof` do; the turn and the disposition go on reading the places the proof
  carries.

- **#188.** **An acceptance of a withdrawn move's text goes with the move** (Roy, 2026-09-18,
  asked after `2c130830` made a mover's withdrawal reach its move's other end, `#129`).

  A role that answered `clean` to the moved text at the destination holds that text as its
  side. Offered -- the side goes with the move, or it stands as a side like any other and the
  text can land under the accepting role's name -- Roy chose that it goes. So a `clean` is a
  stance toward a proposal: with the move withdrawn nothing is left to accept, and the
  destination returns to its base unless another role still proposes that text itself.

- **#189.** **A move answered `withdraw` at one end and replaced at the other is refused back
  to the role** (Roy, 2026-09-18, the same round).

  The withdrawal reaches the far end and the replacement puts the role's side back there, so
  the move is neither withdrawn nor made. Offered -- a refusal naming both ends, as `#154`
  sends back an ambiguous move, or the withdrawal winning -- Roy chose the refusal.

- **#190.** **One end of a move settles with the move, not before it** (Roy, 2026-09-18, the
  same round).

  The withdrawal is applied at a move's other end even where that end had settled on its own,
  one step past `#91`. Offered -- a move's end settles with the move, or `#91` kept strict and
  the reach applied only to an end still carried forward -- Roy chose that an end settles with
  the move. So `#91` does not cover one end of a move whose other end is still open; without
  this a destination that settles first keeps the text of a move its mover then withdraws.

- **#191.** **Compaction writes onto the proof's places** (Roy, 2026-09-19, asked after
  `af3e115d` made `proof --proof` read the closed proof's decided places, `#184`).

  Stage 6 replaced each mark's `change` on the chief's copy, which the write end no longer
  reads, so a capped run would have compacted every paragraph and then drafted the uncompacted
  text. Offered -- a command that rewrites the decided text at settled places of a closed proof,
  deferring stage 6, or stage 7 reading the chief's copy where a cap ran -- Roy chose the
  command. So the decided text lives on the place and a later edit to it is made there: the
  command takes the compacted texts by address and writes a new proof, refusing an address the
  proof does not carry and a place that did not settle on a text.

- **#192.** **A partial approval is a place filter on `proof`** (Roy, 2026-09-19, the same
  round).

  A blanket approval is `proof --proof` over the closed proof; a partial one was
  `approved.json`, the chief's copy pruned to the approved marks, through `proof --copy`.
  Offered -- a place filter on `proof`, a proof pruned by hand, or keeping `--copy` for the
  partial case -- Roy chose the filter. So `proof --proof <closed proof> --only <address>`,
  repeatable, transcribes those decided places alone and refuses an address the proof does not
  carry.

- **#193.** **Compaction is a stage over the revise, dealt only the places over the cap** (Roy,
  2026-09-19, superseding `#191` the day it was ruled and built, `f6dae09f`).

  Asked whether the `compact` command should refuse a docstring place, Roy: *"How about we just
  pass the b places as marks for the agent to edit after rebinding. Then they only get to patch,
  drop, add, the edits"*. And on having it said back as a stage: *"That is verifiably a better
  design to have it be a stage after everything is resolved. It can also be limited to the b
  places that are over the limit so that reduces the workload even more to only those places
  that require editing."* On the three details: *"because trailing line comments in other
  languages can become multiline paragraphs I think we have to include c as well"*; *"only
  touching places that are over the length limit - all other places are automatically clean for
  this role"*; and *"They should be explicitly excluded from the prior roles requirements
  because they need the comments to be correct, true, current, ... and how ever many lines that
  initially takes is what it is. This step is about summarizing the text correctly"*.

  So compaction is an ordinary stage that reads the revise the review's proof pulled: the
  pages are gathered again, the compacting role is dealt a copy holding only the `b` and `c`
  places whose text runs over the cap, it files the edit instructions with `mark`, and its
  copy is folded and set like any stage's. A docstring is never dealt, so nothing has to refuse
  one. Length is no concern of the four editorial roles: their remit is that a comment is
  correct, true and current at whatever length that takes. `#191`'s command goes; `#192`
  stands.

- **#194.** **A fold that rolls back reports its refusals and nothing else** (Roy, 2026-09-25,
  asked after `e6037f6d` withheld every per-place event but `Refused` on a rollback and the
  code review of that unit found the change recorded nowhere).

  A rolled-back fold commits nothing: no place settled, no batch was written for a place
  carried forward, no proof holds a place for the author, no chief's copy carries a note. So
  a line saying any of those is false on stdout. Offered -- the refusals alone, or the
  per-place lines kept as a report of how the round would have gone -- Roy chose the refusals
  alone. The role reads its refusals, repairs its copy, and `collate` runs again. `#177`
  stands for what a note is: it is reported by a committed fold and rolls nothing back.

- **#195.** **A move is a placement claim, settled once for the pair, then split into a `drop`
  and an `add`; placement has its own question and its own verbs** (Roy, 2026-09-26, after a
  table of the move's two ends against the one-place marks showed `#139`, `#155` and `#192`
  answering three cases of one unstated rule, each from the case in front of it).

  Roy: *"So the problem with bringing this to me one at a time is the inconsistency in the
  rulings or a lack of complete understanding of the base ruling ... These to me are an
  indication we should have a more base rule to guide the design and why I chose some if
  those"*. The base rule, his words:

  > *"The move is about, is this comment located correctly regardless of whether it is worded
  > well or is truthful or accurate or current or any of the other qualifiers that we want at
  > the end of the review. Given that statement what we care is that there is agreement that
  > the statement should have moved, and if there is agreement that the statement should have
  > moved, then we don't care anymore how each end needs to be reworded to make the end
  > statements be in line with the qualifiers. Any collisions in that need to be understood
  > and worked through but the entire move cancellation should no longer need to be on the
  > table. It is part of the reason why ownership context goes first, because moves have
  > priority."*

  **Six items, each read back and confirmed or corrected in the same session.**

  1. A move claims one thing: the paragraph is located wrongly and belongs at the
     destination. It claims nothing about the wording, truth or currency of either end.
  2. Placement is agreed under `#180`: every role that read either page has accepted the pair
     of addresses. A `correct` or `patch` at either end accepts the placement and disputes only
     the words. Roy: *"I think your statement about #180 reads correctly."*
  3. Once placement is accepted the move cannot be cancelled by any later actor. Roy: *"I
     think after the move is accepted it should be split into the composite drop/add pair"*.
     The one mark becomes two ordinary marks filed by the mover: a `drop` at the origin, claim
     the snippet, change the remainder; and an `add` at the destination, change the snippet,
     `raw_text` the arrival paragraph. Each end is then an ordinary place, at the fold and at
     the write end alike. So the one-`Mark` determination of 2026-09-02 and `#56`'s composite
     are each right at a different time: one mark while placement is open, two once it closes.
  4. What the chief sees depends on where placement stands at max turns. Roy: *"if the move
     itself is not resolved then it gets to choose and then apply an appropriate recast,
     taken-in, ... to the ends individually. If the move is already accepted then it only is
     ruling on the rewording on each end individually. It does not get a say in the move."*
     And, correcting a reading that took the second sentence as general: *"that was for when a
     move was accepted not in general. When a move is not resolved it sees the move"*. So an
     unresolved move reaches the chief as the `move`, and the chief rules placement once for
     the pair, `taken_in` or `original`, then each end's words; an accepted move reaches the
     chief only as its `drop` and `add`, and the chief rules words at each end alone.
     **`#139` narrows to wording.**
  5. After the split the two ends are set and approved each on its own. Offered a
     both-or-neither rule at the write end carrying `#192` past the split, Roy: *"That is
     false by the time it gets there. Both have been rewritten and the drop has been
     applied/patched over... and the add has been corrected/patched,... There is no way for
     them to be isolated and restated in a consistent manor by saying they both have to be
     applied or neither."* **`#192`'s pair refusal narrows to a move still held as one mark**,
     `#155`, where the author rules placement.
     **Superseded 2026-11-06 by `#283`: a move is approved whole, both ends or neither.**
  6. Placement is a third question, beside `composition` and `escalation`, put once per move
     to every role that read either page, with verbs of its own. Shown that a reader other
     than the mover had no answer refusing a move short of a human-review query -- `withdraw`
     takes off the answering role's own side, `correct` and `patch` accept the placement --
     Roy: *"Looks like we need a set of verbs for dealing with moves independently of the
     other marks"*. The four, named by what they do, the trade's word where it has one:

     | verb | who | what it does to the placement |
     | --- | --- | --- |
     | `agree` | any reader | accepts it; says nothing about the words |
     | `stet` | any reader | refuses it: the paragraph stays where it is |
     | `withdraw` | the mover | takes the move off both ends (`#129`, `#152`), moved to this row |
     | `query` | any reader | `human-review-necessary` holds both ends for the author; the deferring shape abstains |

     Offered -- a `stet` makes the placement contested, carried forward as one mark for the
     chief to rule under item 4; or a `stet` kills the move, one reader's refusal ending it as
     the mover's `withdraw` does -- Roy: *"The first option for stet"*.

  **What follows in the code, none of it built at this entry.** The move becomes one
  aggregate holding the placement state and its two ends, in place of `Place.partner` and the
  cross-reaching passes -- `pair_moves` run twice, `refuse_half_moves`, `_moves_crossing`,
  `_withdrew_at_the_partner`, `_sets_both_ends`, `_held_with`, `_prints`. A wording answer can
  no longer half-withdraw a move, so `reaches_partner` and `#189` have nothing to guard. The
  turn's batch carries a placement slot naming both ends beside the per-place slots. The
  split writes the mover's `drop` and `add` as ordinary marks. `TODO/move-is-a-composite-mark.md`
  is refiled against this shape.

- **#196.** **Every move is its own placement, however many share a place or a role; `#154` is
  superseded** (Roy, 2026-09-26, reading the implementation plan for `#195`, which had carried
  `#154`'s refusal of one role's two moves into one place forward unexamined).

  Roy: *"One role's two moves into one place stay refused under #154? Why would this be the
  case? One comment piece could be from another part of the passage and the other from another
  part of the passage. Or there could be two separate addresses that need to be moved to the
  same place."*

  `#154`'s reason was that one answer at the shared place reached both moves and which move's
  text the batch showed varied with the hash seed. Under `#195` a move is keyed by its own two
  addresses and answered on its own placement slot, so that reason is gone. Asked whether to
  record `#154` as superseded -- each move its own placement; two `add`s one role lands at one
  place composing under `#179`, and refused back only where they edit the same line, with the
  message telling the role to restate the arrival paragraph with both snippets rather than to
  withdraw one -- Roy: *"Yes obviously"*.

  It also answers `rebuilt-middle-final-review` T9, *what two moves onto one place are*: two
  moves, whatever roles filed them, whose texts compose at the place like any two proposals.

- **#197.** **A human-review question is asked and answered before the fold, and the roles are
  told the answer** (Roy, 2026-09-26, asked to confirm or reverse the interim that a human-review
  answer to one end's wording holds only that end while the move's placement stays open -- the
  interim the whole-branch review of `feat/a-move-is-a-placement-claim` showed could land a
  paragraph in both places, now refused at the write end).

  Roy: *"We need to modify what the task-agent does and the system does for human questions. For
  any human queries these should be asked and answered before the fold and turn is executed.
  Then something can tell the agents the response and they can modify their response. This can
  be done using the current question ask ... system Claude already uses plus something"*.

  And, in the same message: *"That goes for all human queries these should"*. So every
  `human-review-necessary` query -- filed as a mark at stage 4 or given as an answer in a turn,
  about a move or about any place's words, including the one a move out of the code becomes
  under `#173` -- no longer rides through the fold to the author at 7a. The task agent asks the human it before `collate` or
  `turn` folds the stage, with the question tool Claude Code already provides; the human's answer
  is recorded and handed back to the roles, who revise their mark or answer in its light; then
  the fold runs. It supersedes the Task 4 interim of the plan above (a wording human-review answer
  holding one end only) rather than choosing between its two options: the question is settled
  before any end is held. What carries the answer back to the roles -- the "plus something" -- is
  not yet designed.

- **#198.** **The human's answers are one file, one section per query, naming the role that asked**
  (Roy, 2026-09-26, on `human-questions-before-the-fold` T1).

  Offered -- a small answers file the task agent writes after asking the human with the question
  tool, keyed by the place or move each query was about; `collate` and `turn` refuse to fold while
  a human query has no entry; each asking role gets its slot back with the answer attached and
  replaces its query with a real mark or answer -- Roy: *"This works"*, and: *"I would say it
  should also state the agent that brought it up so that each can quickly find the answers it
  needs. Semi structured markdown or toml file like would make the sections easy for the agents to
  cross-reference just in case"*.

  So each section carries the role that asked, the place or move it asked about, the question and
  the human's answer. The format is TOML, one `[[answer]]` table per query: the standard library
  reads it (`tomllib`) where markdown would need a parser of its own, and it keeps the sections a
  role scans for its own name.

- **#199.** **A code concern is a human question with three answers, and "add a TODO" lands it as
  prose beside its subject** (Roy, 2026-09-27, on `a-role-with-no-code-out-damages-the-prose`
  T1, taking up his own 2026-08-28 candidate recorded there: *"put TODO statements in the
  appropriate interval/margin prose. If accepted by a human."*).

  Offered -- a code concern stays a `human-review-necessary` query, marked by `settles` reading
  `code concern`; the task agent asks it with three answers, `add a TODO` (the default), `not a
  concern` and `leave it`; on each the role files the ruling that makes the paragraph true of
  the code as it stands, and on `add a TODO` also an `add` of a `TODO:` comment -- Roy: *"go
  ahead, probe mark first"*. On where the TODO goes, after the first draft placed it in a line's
  margin: *"It can be in the comment above. If the explanation is long like [two TODO lines
  naming line ranges] It is better that this statement be congruent in reading and usually
  close the the entirety of subject instead of split"*.

  So a role describes a code problem and the author chooses; a code change is never proposed as
  a mark. The TODO is addressed prose, so it is re-read against a later tree and becomes a false
  claim once the code is fixed. The probe found `mark` refusing a role's `add` into a paragraph
  it also corrects, though the two rule on different sentences: `mark-defects` T28.

- **#200.** **A move's placement is settled before the marks around it; a mark at either end does
  not accept it** (Roy, 2026-09-27, on `move-is-a-composite-mark` T40, raised when the smoke's
  plant found the code asking a correcting reader the placement question that `#195` item 2 said
  its `correct` had already answered). **It supersedes the second sentence of `#195` item 2**,
  *"A `correct` or `patch` at either end accepts the placement and disputes only the words."*

  Roy: *"A move is resolved first then corrections at either end are resolved against the move
  outcome. That has to be the way it works and another mark around a move is a constested move
  until the move is settled. then the split add/drop are settled against the other mark"*.

  So every reader with a mark at either end is asked the placement, as the code does: the smoke
  shows `collate` putting `store.py@b9 -> store.py@b8` to function-context, whose `correct` sits
  at `b9`. Once the placement is settled the move splits, and its `drop` and `add` are settled
  against the other marks at each end as ordinary places.

- **#201.** **An end of an undecided move is `to-come`, and the chief rules the placement before
  the ends in the same unit** (Roy, 2026-09-28, on `0.2.4-a-move-owns-its-lifecycle` P2 and P9).
  Offered a seventh place state for an end whose text waits on its move's placement -- carried
  forward, asking nothing -- named for the trade's TK, material not yet available, or plainly
  `waiting`; and offered landing the held state (P2) with the chief's placement ruling (P9),
  since once the ends wait the chief can no longer close an undecided move by ruling its ends'
  words. Roy: *"1 - to come works 2 - P2 and P9 together works"*.

- **#202.** **The master proof's pieces are collected in `desk/proof/`; an object model and the
  verbs that act on it are separate concerns** (Roy, 2026-09-28, on the 2026-09-27 review's
  packaging question). Offered a top-level `proof/` beside `binder/` and `docket/`, either
  importing the middle's record types or taking them with it, since the proof is built from
  `desk`'s own records where the binder and docket are not. Roy: *"Lets put it in desk/proof for
  now and collect its pieces together. We can pull them out to another package later if I still
  consider this a bad pattern later."* And on why the question arose: *"It seems like there are
  the data types themselves and then there is the way the system builds, uses, and considers the
  verbs of them (Mark the object vs to mark the verb). Uses and verbs parts should be part of
  desk/ but the object model could be elsewhere. That is what I see from Binder and Docket as
  well"*.

- **#203.** **A mark is read by its own `deserialize` and checked against the rules by a
  validator the proof's parsers are handed** (Roy, 2026-09-28, on `0.2.4-the-proof-is-one-unit`
  P3). `Mark.deserialize` applied the marks table's rules, and `Sheet` and `Place` called it
  inside their own parse, so moving the object left the proof importing the rules. Offered a
  rule check passed in as a required parameter (recommended), a separate rule step in the flows,
  moving the object alone, or a reader registered at import time; the rule check was proposed as
  `desk.marks.mark.parse`. Roy chose the first, and named it: *"desk.marks.mark.parse Should be
  something more like desk.marks.rules.verify or validate ... I don't think it specifically
  should be parsing. I think that is up to the Mark serialize/deserialize but having it
  validated correctly matters"*.

- **#204.** **A field a row does not take is ignored, not refused; and the three record kinds'
  rules travel as one bundle** (Roy, 2026-09-28, on `0.2.4-the-proof-is-one-unit` P3 and P4).
  Shown that `validate` still read the raw entry because type checks lived there, and offered
  moving them into `deserialize` with one row-dependent check -- `clean` refusing a string
  `claim` -- staying a rule, Roy chose the move and struck the check: *"this is silly ... because
  then for every other mark you have to write a test that every of configuration doesn't take any
  configuration setting from any other mark type thing, and then that expands to a list of all
  other potential words that could be used as identifiers, which if you start counting gets
  really big for no reason. The simple answer is to ignore the keys that do not match the
  expected input."* And: *"that test was written before there was a tool to fill in marks so
  maybe checking was worth it, I don't think so it was negative engineering, but now there is a
  tool and so the likelihood that the marks get filled out in an invalid way is significantly
  reduced."* Offered one bundle of the mark, answer and disposition validators in place of three
  parameters on each parser: *"yes on the bundle"*.

- **#205.** **An agreed move stays filed at both ends; nothing splits it into a `drop` and an
  `add`** (Roy, 2026-09-28, on `0.2.4-the-proof-is-one-unit` P8). Shown that the split halves are
  the one kind of mark no role wrote, and so the one exception to a proof whose places point at
  their marks instead of repeating them, Roy: *"If the move is agreed it stays and the actual
  writing add/drop can be put on the edit copy later. That would make the move an 'agree only'
  system not a writeable mark which might make things easier."* Offered that the move row
  already sets what the split does at each end -- the remainder at the origin, the arrival at
  the destination -- so each end is decided as an ordinary place against the move itself:
  *"Yes"*. **It supersedes the mechanism of `#195` item 3**, the split, and keeps its rule: once
  the placement is agreed nothing cancels the move, and each end's words are decided on their
  own.

- **#206.** **Each instruction, answer and ruling is its own type, and owns its fields,
  serialization and the checks on itself; what one does to a page stays in `desk`** (Roy,
  2026-09-28, on the same plan's P3 and P4, superseding `#203`'s handed-in validator). Roy:
  *"while we call all of the different actions Marks we really have CleanMark QueryMark
  CorrectMark PatchMark MoveMark AddMark DropMark And each of those have their own representation
  and serialization And they should own their validation We can dispatch a Mark to the correct
  mark type"*. Offered that the table's page-facing columns -- `sets`, `reads`, `notes`, `pairs`,
  `answers` -- are verbs about a mark in context, kept in `desk` and chosen by type (a), or
  methods on each type (b): *"1 a) agree and I was going to say that before I read your proposal.
  The check about facts in the mark that apply to the page(s) edits should be in desk.marks"*.
  Offered dispatch by a `match` on the instruction in one reading function rather than
  overriding `__new__` on a frozen dataclass: *"agree"*. Offered the same for answers and
  rulings: *"seems like a good idea"*.

- **#207.** **Only a flow imports `machine`; commands are the command line alone; `machine`
  holds the checkout's I/O and nothing else** (Roy, 2026-09-28, correcting the area table in
  `docs/conventions.md`, which listed `machine` as a leaf any area may read). Roy: *"nothing
  but flows are allowed to import machine."* Asked whether that includes the commands: *"yes -
  commands are the cli and only the cli commands. This might be pedantic but I think they pass
  in the stringly typed things into flows and subflows know how to turn those stringly types
  things into concrete things"*. Shown that `machine` also holds `constants` and `exceptions`,
  which are not I/O: *"yes to constants, exceptions"* leaving it; `differences`, pure text
  comparison, leaves with them. Asked whether the ends may read `reading`: *"yes. I originally
  thought no but then I realized it would be silly to work around the addresser issue not being
  available."* On `concordance`: *"i am pretty certain that its information is going to end up
  only in the binder or its own data structure. The best we have been able to tell is that it
  builds an index cross-ref table once all hooked together and the proper place for that is
  would naturally be part of the binder but rebuilding that in the binder each time is also
  silly."*

- **#208.** **The R3 answer-table overview drops duplicated operation prose and documents
  the shared registry** (Roy, 2026-09-30). Shown the exact module wording proposed by the
  editorial review for P67/P68 and asked "Approve the proposed module wording?", Roy: *"yes"*.
  The approved text retains the separate side and placement responsibilities, removes the
  deferral/human-query operation sentence, and names `ANSWERS`' import-time population,
  production readers, and temporary test replacements.

- **#209.** **P64 may receive one manual description update** (Roy, 2026-09-30).
  Roy: *"For P64 - I authorize you to manually update the description this one time"*.
  This exception permits correcting the R3 dependency description while job-board lacks
  that command; task closures and all other plan writes continue through job-board.

- **#210.** **A comment or docstring holding no prose gets a `drop` mark automatically**
  (Roy, 2026-10-16). Shown that the lexical Python reader finds five empty `""` docstrings
  in numpy's `lib/_user_array_impl.py` that the `ast` reader had reported as undocumented
  places, and that no instruction removes one: `drop ""` is refused for an empty claim,
  and `drop '""'` returns the paragraph unchanged with no problem reported. Roy: *"This
  looks like a reason for this system to exist"*, *"that there are empty strings maybe
  not bad but sloppy"*, then *"The reality is that an empty comment should get a drop
  mark automatically"*.

- **#211.** **Python code sharing a physical line with a docstring is split onto its own
  line at the read** (Roy, 2026-10-16, ruling the lexer plan's P37). Shown that the 41
  failing writer tests exercise `"""Doc."""; x = 1`, and that the pattern occurs in none of
  4,697 docstrings across 2,305 corpus files. Roy: *"Where does the block (b) type go from
  the `; y=42` if the docstring on `def fn(): "docstring"` becomes more than one line. e.g.,
  the docstring needs the full google/numpy/other template."*, then *"My answer inclination
  is that if that example ever shows up the system breaks the line and makes the stuff after
  the ; a new line and address so the system works correctly."* and *"That would give the
  'y=42' its own set of B, and C addresses"*. Offered addressing from the read or splitting
  only at write: *"Yes split at the read. If the human wants it back (which would be poor
  programming practice) they can see it in the review and request the agents to manually
  change it"*. So the page is read and addressed as split, the written page carries the
  split, and the change is shown in the review like any other. Shown that Python allows no
  compound statement after a `;` or a one-line suite's `:`, so a split line sits at most one
  level deeper than its header, and offered taking that level from the file's own first
  indented block, falling back to 4 spaces: *"yes, take the level from the file, but really
  you could probably scan all of github for that pattern in a .py file and not find any."*

- **#212.** **Replacing the middle's `ast` read of a split-literal docstring is outside the
  lexer's scope** (Roy, 2026-10-16, ruling the lexer plan's T51 and P44). Shown that P44
  needs the acquired Python definition threaded into `comment_at`/`comment_form`, which the
  middle calls with an address and raw text: *"Why does the middle need the comment_form?
  ... I don't think that has to do with changing the lexer. I think that was an expansion of
  changing the lexer. e.g., if we went back to the python AST did it need this
  information?"* Shown that `comment_at` (2026-10-02) and `docstring.concatenated`
  (2026-10-03) predate the lexer plan and read their snippet with `ast` and no definition:
  *"So the middle since the middle rewrite the middle has reached for the ast to do this
  job? I thought that the middle only delt with raw_text and relied on the agents to supply
  the exact snippet that needed to be removed which does cause problems on the other side
  to add it into the new address, but maybe we are being pedantic by forcing it to be an
  exact change. Instead we could just verify that the sentence/fragment after subtraction
  of the white space does align with a spot in the destination raw_text which could be
  checked on the creation of the move. That makes it simpler"*. Offered superseding T51 and
  P44, filing the matching idea for backend, reverting the uncommitted P44 work, and
  narrowing P41 to the reading path: *"yes do all four"*.

- **#213.** **`Page.python_read` is replaced on this branch, before the lexer plan
  closes** (Roy, 2026-10-17). Reading the comment-review run's draft of `Page`'s
  docstring, which documents the field: *"That seems pretty specific for a tool that is
  supposed to be a general language tool"*. Shown that `fcd2f0f8` added it and only the
  Python branches of `proof_setter` and `prove_unchanged` read it, and offered joining
  the lexer plan, a backlog task, or leaving it; Roy chose joining the lexer plan, where
  the page carries a read any reader produces and that reader supplies the comparison.
  Filed as binder-defects T33 and lexer-python P51.

- **#214.** **Framing that hides what a sentence is about is `module-context`'s and
  `function-context`'s to find and correct** (Roy, 2026-10-18, on a lexer.py comment that
  opened *"This module stamps three -- `continues-trailing-comment`, ..."*: *"Lets add a todo to
  make the agent's roles look for framing like this and correct it. I think that belongs in
  Module and Function context. Since ownership context is mostly about where comments belong
  and block context is about truthiness"*).

  **What it names.** A count standing in for the thing counted, with the things themselves
  held back behind a dash, and a passive verb that leaves the actor out or puts it last.
  Both make a reader hold an unanswered question while reading the rest of the sentence.

  **What it leaves open.** The wording, and what it displaces in each role file, are ruled
  with the other entries in `role-rule-register`.

- **#215.** **Python's `Language` row is removed on this branch, and the tasks that put grammar
  in one table or on the in-code rows are superseded** (Roy, 2026-10-18: *"I noticed that in
  language.py all of the constants and declares keywords are in the file specifically instead of
  in a toml file which I explicitly stated where these should end up. I think the python.toml
  was the attempt to start that process but then the agents ignored it after the fact."* Offered
  widening lexer-and-language-findings T39 to removing the Python row, so `python.toml` is
  Python's only definition, then superseding language-rows-in-toml T1-T5, which put all 18 rows
  in one `languages.toml`, and lexer-and-language-findings T26, which adds a field to the in-code
  row, reissuing T26 against Rust's own definition: *"yes"*).

  **What it settles.** Each language's grammar goes in that language's own definition file,
  as language-rows-in-toml T17 and T18 state. Python is the first: its row leaves
  `LANGUAGES`, and `language_for` answers `.py` from `python.toml`.

- **#216.** **`reading/` loads the shipped language definition files itself** (Roy,
  2026-10-18, asked where they load once Python's row is gone -- `reading/` loading them from
  package data at import, or `flows/` loading them and passing a registry into every caller --
  chose the first, offered as recommended).

  **What it settles.** The installed registry holds every shipped definition file, so a
  caller anywhere asks one registry. The files are this program's own data, not the
  checkout, so `machine` is not involved.

- **#217.** **No test guards that neither reader imports the other's package** (Roy,
  2026-10-24, shown rust-reader-findings T7, which would add one for the Rust spec's acceptance
  row: *"T7 doesn't need a test. It would be silly to put a test there."*).

  **What it settles.** The spec's independence row stays an acceptance statement, checked by
  reading the imports; T7 is superseded.

- **#218.** **`declarations()` returns only declaration places, as a named type, and the
  module's `a` series is stated on its own** (Roy, 2026-10-24, shown module-insertion-slot-unread
  T1: the bare `tuple[int, int, bool]` spelled at eight sites, its first entry `(0, 1, True)`
  read only for whether it exists, and the change reaching `binder/page.py` and the
  `ReaderRecord` contract; asked *"Shall I make C the ruling for module-insertion T1, with the
  NamedTuple included?"*: *"Yes"*).

  **What it settles.** A documentation place is a NamedTuple of its declaring line, its
  insertion line and whether the doc sits above. `declarations()` holds one per declaration and
  no module entry; whether a file has an `a` series is a separate answer, which `cue` and the
  page read in place of `decls[0][1]`. Both readers drop `insertions[0]` and the check on it.
  Roy approved the reach past Reading in the same answer.

- **#219.** **The `backend` session on `feat/lexer-rust` writes stage-two-detached-warnings T1
  in SKILL.md, crossing into `agents`** (Roy, 2026-10-24, offered three ways to close the
  `agents`-owned TODO filed on this branch -- the `backend` session crossing for T1 with the
  exact wording shown first, an `agents` session doing it before merge, or ruling it no gate on
  this branch: *"1"*).

  **What it settles.** The TODO closes on this branch, and SKILL.md's new stage 2 wording is
  shown to Roy before it is applied.

- **#220.** **A file with a lone CR is refused at gather, and a file's line ending is decided in
  one place, in `machine/`, and passed through the flows to what needs it** (Roy, 2026-10-24,
  shown galley-and-compositor-write-path T60 -- `set_page` turns every lone CR into LF, the proof
  refuses it for Rust and Python and passes it for a lexical page, and no file in 4,621 sampled
  holds one -- and offered keeping each line's ending, refusing such a file at gather, or
  keeping the normalising; then told the normalising rule had no ruling behind it and that
  three modules decide a file's ending three ways: *"Option 2 is fine, but your statements
  state there are 3 different places that line endings are determined. This should be one
  place, preferably in the machine/ area. And the appropriate line endings are passed to the
  functions through the flows for what needs them"*).

  **What it settles.** The gather names a file holding a lone CR as unreadable. One function in
  `machine/` answers a file's line ending; no reader, desk or results module decides one, and a
  function that writes line breaks takes the ending as an argument.

- **#221.** **What the one line-ending function answers for a mixed file and an unbroken one,
  and where the work is done** (Roy, 2026-10-25, asked three questions: a file mixing CRLF and
  bare LF with no lone CR, none in about 6,000 sampled, offered refusing it, CRLF if any, or the
  majority; a file with no line break, offered LF or the platform's ending; and the branch,
  offered its own plan and branch, `feat/lexer-rust`, or a split). His answers: mixed -- *"Do what
  git does"*; no break -- *"LF (Recommended)"*; branch -- *"Its own plan and branch
  (Recommended)"*.

  **What it settles.** Lines added to a file with no line break take LF. The change is planned on
  its own branch, and galley-and-compositor-write-path T60 is superseded on `feat/lexer-rust` by
  the TODO that holds it. A mixed file follows git; what that means on a checkout whose git
  configuration varies is stated in the plan for Roy to approve.

- **#222.** **The remaining language readers leave the lexical-readers plan and wait to be asked
  for** (Roy, 2026-10-25, after Rust's P9 and P10 closed and Go's spec was offered as the next
  step: *"create new todos (one per language) for the other languages and supersede the current
  tasks. We can wait till later to implement them when they get asked for."*).

  **What it settles.** Python and Rust are the readers this plan delivers. Each other language
  with a row -- Go, C, C++, Java, C#, Swift, Kotlin, JavaScript, TypeScript, Ruby, Shell, SQL and
  Lua -- has its own TODO holding its spec and its reader, and is worked when it is asked for.
  The plan's per-language steps P11-P36 and the all-languages step P53 are superseded.

- **#223.** **`Paragraph.lines` stays, and the lexer's count is the one that is right** (Roy,
  2026-10-25, shown that `desk/stages.py` `deals` compares `lines` against a stage's cap, and
  that `counted_lines` in `reading/lexer.py`, `len(raw_lines)` in `binder/page.py` and the
  Python reader's span length count it three ways; asked whether it has a place as the count the
  cap compares: *"Yes - The only one that is correct is the reading/lexer.py version."*).

  **What it settles.** `lines` is the count a stage's cap compares, and it is counted as
  `counted_lines` counts it: blank lines and a work-marker line are free. Every other way of
  filling it is a defect to repair.

  **Where the rule comes from.** It predates this log: another of Roy's repositories, `c7558601`
  (2026-08-12), `tests/test_docstring_hygiene.py` -- *"Roy's approved markers (2026-08-11) --
  the whole list; anything absent COUNTS"* (`TODO`, `FIXME`, `HACK`, `XXX`, `BUG`), *"Only CODE
  ends a run"*, and *"A `# TODO` line is treated exactly like a blank one -- not counted, and
  not a separator either."* Roy confirmed it the same day, asked whether a blank line inside a
  run is free as leading: *"I can go with yes on that."*

- **#224.** **A reader finds prose; it does not rebuild the paragraph, the page or the addresser**
  (Roy, 2026-10-25, shown that the lexer, the Python reader and the Rust reader each compute a
  paragraph's `lines` and `text` their own way and two of them stamp `address`: *"The goal was
  to make the system act exactly the same as the original python AST version post lexer. It was
  not to reimplement all of the Paragraph and Page and Addresser for each language type. That
  was a mistake"*).

  **What it settles.** A reader supplies what only parsing can find -- each paragraph's span,
  its raw lines, its kind and its anchor. What follows from those is derived once, for every
  language: `Paragraph` derives its own fields, the page places it and the addresser addresses
  it, as they did for Python before the lexical readers.

- **#225.** **Matter is a kind, and the reader assigns it** (Roy, 2026-10-25, asked whether
  matter is a kind a reader assigns or a place the page works out from position: *"Matter is a
  Kind which from src\comment_review\reading\series.py::Kind It should be assigned by the
  Reader like the other Kinds are assigned by the Reader. The Page and the Addresser fill out
  the addresses for them points"*).

  **What it settles.** `Kind.MATTER` is assigned by the reader, as every other kind is. The page
  and the addresser give a matter paragraph its `f` address and do not change its kind.

- **#226.** **A detached doc is a comment, and only the reader knows it was a doc** (Roy,
  2026-10-25, shown that the Rust reader detaches a doc an `a` place cannot hold and the page
  then places a `detached-documentation` warning at an address: *"I would have thought that the
  Reader would have already specified all of the detached document places as Kind::COMMENT and
  that the page would then never have to know about that specifically. The warning would be
  there for the agent's to pick up if they can watch the terminal or whatever but the fact that
  the whole section was already specified as Kind::COMMENT would not need logic in the Page to
  refigure out what is happening. Just because it is a documentation thing doesn't mean it gets
  its own paragraph and anchor."* Asked whether the warning may name a file and line instead of
  addresses: *"I think this is actually clearer ... it would name a file and line"*).

  **What it settles.** The reader decides a doc is detached and gives it `Kind.COMMENT`; it then
  joins the same-type comment section it sits in like any other comment. The page holds no
  detached-documentation logic. The warning reaches the terminal from the read, naming a file
  and line.

- **#227.** **`comment_form` is the one derivation of a paragraph's text** (Roy, 2026-10-25,
  offered `comment_form(...).text` -- what the desk already matches a role's claims against --
  or a new function decoding docstring escapes as the AST reader did: *"comment_form becomes the
  one function"*, and on its reading and setting halves sharing one module: *"Yes with a todo on
  the edit path isolation"*).

  **What it settles.** `Paragraph.text` is `comment_form(...).text`, computed once after the
  reader and again on a binder read-back, so a paragraph and the desk read the same prose. A
  docstring's escapes keep their source spelling; a block comment's markers, `*` continuation
  marks included, are not prose. Separating the setting half (`Fragment.wrap`) from the reading
  half is filed, not done here.

- **#228.** **A reader hands back its code lines, each saying whether it declares something
  documentable and where the doc is set** (Roy, 2026-10-25, shown that `declarations()` is a
  list beside `code()` joined to it by line number in `page.documentable` and again in `cue`,
  and that P2 had added a `documents` ordinal to `Paragraph`: *"I agree that it should go back
  to using anchor line ... Seems pretty simple to change this so that code -> CodeLine"*;
  agreeing a line's prose belongs to `Paragraph` -- *"that may be reaching into what Paragraph is
  for"*; on a Python docstring's position being recomputed from its insert line: *"the DocPlace
  could hold the correct placement value because it already holds above/inside ... this is just
  recalculating that fact"*; and on two declarations on one line: *"one line - one documentable
  thing ... this is a bad design pattern"*, *"The first gets it and the rest of the line is
  included in the docstring as part of the first docstring"*, with a warning -- *"Yes but I
  expect the agents know"*).

  **What it settles.** A reader returns `CodeLine`s -- each line's number, its code right-trimmed,
  and, when it declares something documentable, a `DocPlace` naming the code line the doc is set
  against and whether it sits above that line or after it. A doc paragraph names its
  declaration by `anchor_line`; `Paragraph` gains no ordinal. A line declares at most one
  documentable thing: the first declaration on it takes the `a` place, documentation for the
  rest of the line joins that docstring, and the read prints a `file:line` warning. Design:
  `docs/superpowers/specs/2026-10-25-code-lines-design.md`.

- **#229.** **The kind says a paragraph documents something** (Roy, 2026-10-25, offered that a
  reader gives every paragraph it decides documents a declaration or the module
  `Kind.DOCSTRING` -- a Go or Ruby comment run above a declaration included -- with
  `anchor_line` naming which, and `None` with the `<module>` anchor meaning the module: *"Looks
  good"*).

  **What it settles.** `Kind.DOCSTRING` is the one mark that a paragraph documents something;
  `anchor_line` names its declaration. Matter and the module's doc hang off the `<module>` and
  `<eof>` sentinels, not off a code line.

- **#230.** **A warning reports what is, not what could be** (Roy, 2026-10-25, shown that the
  Rust read warned of several declarations on one line from the code alone -- 352 times over
  1,647 crate files, on lines such as `struct Meters(f64);` with no documentation at all -- and
  that in scope no documentation can join another's on such a line, since a doc above a line
  documents its first item, as rustdoc reads it, and Python cannot put two declarations on one
  line: *"I agree. I was expecting that the warning would be on an 'is' not on a 'could be'"*).

  **What it settles.** #228's warning is withdrawn. The first declaration on a line still takes
  its `a` place, silently. A warning is printed only when documentation is actually joined,
  which needs a doc comment between code on one line -- out of scope until that work is taken up.

- **#231.** **`doc-kind-unresolved` is retired** (Roy, 2026-10-25, shown that under #229 the
  lexical reader decides a Go or Ruby run's kind from the declaring-keyword list, so the
  annotation contradicted the reader's own kind on every run it marked -- a run above `func F`
  read `docstring` and "kind unresolved"; a run above `x := 1` read `comment` and "may be
  documentation" -- and that its adjacency rule chose different runs from
  `document_declarations`: *"Agree -- retire the mark entirely"*).

  **What it settles.** The reader's kind is the answer. `flag_structural_docs` and the
  annotation go; a run above code that declares nothing is a comment and is counted against the
  cap like any other. A declaration form missing from a language's keyword list is fixed in
  that row.

- **#232.** **The matter rule, for every reader** (Roy, 2026-10-25, correcting a ruling that a
  doc-marked run documenting nothing at a file's head is matter: *"A docstring at the top or
  bottom of the file is the modules docstring not matter"*, restating the original Python rule,
  and for the foot: *"the same rules stacked in reverse"*).

  **What it settles.** Front matter: when line 1 is a shebang or a comment, that run is matter,
  running down until a fully empty line (no comment marker) or code. When the opening run is a
  docstring, there is no front matter and the module gets that docstring; matter followed by a
  docstring gives both. A blank line 1 means no front matter; a comment after a fully empty line
  is an ordinary comment. Back matter is the same rule from the last line upward: a comment on
  the last line opens it, a fully empty line or code ends it, a closing docstring is the
  module's docstring, and a blank last line means none. A blank line inside a delimited comment
  is part of that comment and ends nothing (#223).

- **#233.** **The `a` series meets `<eof>`, and a language has one when it documents at all**
  (Roy, 2026-10-26, shown that `cue` offers every trigger to every series and `a` skips
  `<eof>`, so a file's closing docstring had no place: *"Yes that matches my intent, and I think
  it fixes the C and C++ question you just gave me as well, though maybe we messed up a
  little"*; then, on splitting the `a` series' existence from the keyword list: *"Yes that looks
  like a better solution in multiple ways"*).

  **What it settles.** `a` emits at `<eof>` as `f` does, numbered next after the last
  declaration and read after the closing `b` and before the last `f`; a closing docstring
  attaches there, so a head and a foot docstring never compete. A language has an `a` series
  when its row declares a documentation practice -- doc markers or declaring keywords; an empty
  keyword list no longer removes it. C and C++ therefore have `a0` and the `<eof>` `a`, and a
  doc-marked run on their line 1 is the module's docstring, not front matter (withdrawing the
  answer given the same morning, which rested on C having no `a` series). SQL, TOML, INI and
  YAML declare neither, so they have no `a` series and a comment on line 1 is front matter.

- **#234.** **Each reader states whether its language has a closing docstring** (Roy,
  2026-10-26, shown that the `<eof>` `a` could never be filled on a Python or Rust page -- an
  approved `add` there was refused at re-read -- and offered a reader-stated answer or a desk
  refusal: *"Agree with a - on the language specific a series places"*).

  **What it settles.** `a` emits at `<eof>` only where the reader says its language can hold a
  closing docstring. The generic lexical rows say yes. Python says no: a string after the last
  statement is a string literal, not `__doc__`, so it reads back as code. Rust says no: an inner
  or outer doc comment after the last item does not compile. Amends #233.

- **#235.** **A detached doc need not match the compiler's attachment** (Roy, 2026-10-26, shown
  that the Rust reader calls `/** Doc. */` detached when an ordinary comment sits between it and
  `fn f`, where rustc ignores the plain comment and attaches the doc: *"Our detached docs
  currently do not need to match the compiler's version. This is due to the limits of being able
  to put the docs exactly back in place and in order, and the current method works simply and is
  mostly simple to understand so I don't want to give that up yet"*).

  **What it settles.** A doc is detached when an ordinary comment sits between it and the item,
  whatever the compiler attaches; #226 and #232 then apply to it as a comment.

- **#236.** **Three repairs from the branch's final review** (Roy, 2026-10-26, choosing the
  recommended answer to each).

  **What it settles.** (1) A generic lexical row can hold a closing docstring only when it has a
  doc marker (`doc_line` or `doc_block`); Go, Ruby, Shell and Lua carry none, so a comment written
  at their `<eof>` `a` read back as back matter, and they emit no `<eof>` `a`. Amends #234. (2)
  The detached-documentation warning names the owner the reader states:
  `warning: <path>:<line>: detached documentation (owner on line <n>)`, or `(owner: module)`, so
  the task agent's instruction to show the owner and offer its `a` cue has what it needs. Amends
  #226's printed form. (3) A row may name its shebang; the generic reader then passes the line
  after it to the matter rule as #232 states for every reader. JavaScript and TypeScript name
  `#!`, each in its own row.

- **#237.** **The wording that follows #236** (Roy, 2026-10-26: *"CLAUDE update approved"*;
  *"SKILL option A is better"*).

  **What it settles.** `CLAUDE.md` states the `<eof>` `a` per #236.1: the `a` series meets
  `<module>` as `a0`, and a row that holds a closing docstring -- one with doc markers, outside
  Python and Rust -- also meets `<eof>` with one more `a`. `SKILL.md` gives the agent both printed
  forms of #236.2, `(owner on line <n>)` and `(owner: module)`.

- **#238.** **A declaration's annotations and its declaring line are one unit for `a` and `b`**
  (Roy, 2026-10-26: *"It should document the whole line of code and nothing less than the whole
  line of code. We are not stating that this documents that, we are stating that something in
  this line allows for a docstring and that allows us to put the doc string back next to the
  line of code where it belongs. Nothing more nothing less"*; *"i think the answer maybe as
  simple as being able to adjust the triggers on a, b lines to treat those two lines as one
  line and still let them have individual c lines"*; on adopting it, *"yes - this does fix a big
  potential problem which only because agents are relatively smart hasn't caused problems
  yet"*).

  **What it settles.** A reader marks the annotation lines above a declaring line as joined to
  it. The addresser gives the unit one `b` and one `a` above its first line, both anchored to the
  whole unit, and each line its own `c`; no `b` falls inside the unit. Python decorators and Rust
  attributes have the same shape (*"yes those have the same problem"*). C# and JavaScript list
  no annotation openers for now (Roy does not code in either and took the recommendation).

- **#239.** **Reads are ephemeral; readers keep no revisions** (Roy, 2026-10-26: *"All of the
  runs and the results are to be considered ephemeral"*; *"We do not need to keep revisions of
  the readers. If a past read needs to be pulled into the current system a standalone script can
  make the convers[ion]"*; on removing the revisions and the compatibility hash, *"yes"*).

  **What it settles.** A reading change bumps nothing. The reader and placement revisions and
  the compatibility hash that refuses a saved binder are to be removed.

- **#240.** **Every comment above a module docstring is matter** (Roy, 2026-10-26, shown that a
  comment between the front matter and the module docstring is written back below the
  docstring, three pymc files: *"The fix is all comments above a module docstring become matter.
  Which is kind of a pain in the butt, but that would fix it. If there is not a module docstring
  then the space splits the matter from the normal comment"*).

  **What it settles.** Amends #232's front matter. When a module docstring opens the file's
  code, every comment above it is front matter, whatever blank lines lie between. With no module
  docstring, a fully empty line still ends the matter and a comment after it is an ordinary
  comment. The foot mirrors it (Roy, the same day: *"On the back matter, the answer is yes,
  same as front matter in reverse"*): when a closing docstring ends the file's code, every
  comment below it is back matter; with none, a fully empty line ends the back matter.

- **#241.** **A file with no code keeps its `<eof>` `a`, empty** (Roy, 2026-10-27, refusing both
  a blank-line rule that split `a0` from the `<eof>` `a` and a proposal to emit no `<eof>` `a` in
  a file with no code: *"No that is not necessary all of the docs can can be assigned to a0 and
  a1 gets an empty it will be able to be modified and reset correctly and your solution would
  preclude an add that while stupid would be allowed"*, with the case MATTER, DOCS, `<eof>`;
  add `b0`, add `a1`; giving MATTER, DOC, COMMENT, DOC, `<eof>`).

  **What it settles.** In a file with no code line, the docs at the top are the module's `a0`;
  the `<eof>` `a` is still emitted, empty, and may be filled. Places are written in reading
  order (`f0 a0 b0 a1 f1`), so an add at `b0` and `a1` gives matter, doc, comment, doc. No blank
  line or other marker is invented to tell `a0` from the `<eof>` `a`.

- **#242.** **Paragraphs are cut by place** (Roy, 2026-10-27, correcting "only code ends a
  paragraph" with *"Or new paragraph Kind"*, then asking for a rule that holds against
  DOC, COMMENT, DOC, COMMENT, DOC...: *"This needs a general rule that fixes this ... Is
  pathological and silly and hopefully would never be found in reality. But I can see someone
  trying to break their own system with these edge cases."*; approving the rule below: *"Yes"*).

  **What it settles.** A gap -- between two lines of code, or a sentinel and code -- holds a
  fixed set of places. The run touching its lower edge (a declaration, or `<eof>`) is that `a`;
  a plain comment run touching a declaration still documents it. At the file's head, the doc
  run opening it, after any matter, is `a0`. Everything else in the gap, whatever kinds it
  alternates, is the gap's one `b`, a comment. No gap holds more than three paragraphs. A doc
  that documents nothing is a comment, and a doc cut off from its item by an ordinary comment
  is detached (#235).

- **#243.** **Each place holds one paragraph; extras go to the `b`** (Roy, 2026-10-27, after a
  repair let an `a` take in a neighbouring run: *"Just a general rule each place gets an
  allowed but single one of 'a', 'c', or 'f', All extras are wrapped up into the appropriate
  'b'"*, with the case Matter 1, Doc 1, Comment 1, Doc 2, Comment 2, Doc 3, Comment 3:
  *"Comment 1->Comment 3 would end up in b0, or f1 (depending on the trailing empty line)"*).

  **What it settles.** Generalises #242. An `a`, a `c` and an `f` place each hold at most one
  paragraph; whatever else falls in a gap is that gap's one `b`. In the case above, with no
  code: `f0` Matter 1, `a0` Doc 1, and Comment 1 through Comment 3 -- the docs between them
  included -- are one paragraph: `b0` when a blank last line leaves no back matter, otherwise
  back matter `f1` (#232).

- **#244.** **One reader builder takes each language's definition** (Roy, 2026-10-27,
  clarifying the 2026-08-22 rule that no language shares another's definition: *"That was not
  meant to be that the machinery that parses the files shouldn't be shared. It would be better
  if there was one Strategy/Builder/Visitor system that could take the configuration and
  create the pieces that understand how to take the different pieces in the system and builds
  the correct Reader. Then we can fix this once and that fixes every language implementation
  after"*; approving the split below: *"I like your split"*).

  **What it settles.** Definitions stay per language; the reading machinery is shared. A rule
  such as #243 is written once and reaches every language. The builder is a design objective
  filed after this plan merges; its first step moves the cut by place out of `lexer.py` so
  the rule has one home. Until then, the page refuses two paragraphs at one address (P22).

- **#245.** **A lone head doc over a declaration is the declaration's; two split** (Roy,
  2026-10-27, shown that an add at `a0` in `function f() {}` reads back at `a1` and the write
  chain refuses it: *"Okay to 1 & 2 together"*).

  **What it settles.** Orders #242's two head rules. A lone doc run at the file's head that
  touches a declaration is that declaration's `a`. Two or more doc comments above the first
  declaration split: the first is `a0`, the one touching the declaration is its `a`. The write
  chain accepts an alteration that reads back at the other of the two places when its text sits
  exactly where it was written -- `a0` filled alone above a declaration reads back as that
  declaration's `a`, as #241 accepts for the `<eof>` `a` in a file with no code.

- **#246.** **One matter rule for every reader; #240 overrides #235 in Rust** (Roy, 2026-10-30,
  on where #240 and the foot of #243 live: *"B is what I meant. It seems pretty easy to make the
  lexical reader and only the lexical reader to read and label the matters"*; asked whether that
  meant every reader, and how it meets #235: *"meaning 1, and #240 overrides #235 for Rust"*).

  **What it settles.** A reader labels matter, for all three readers, by the one rule in
  `reading/matter.py`, which states #240 and #243 at both ends. A comment above a Rust module doc
  is therefore matter, and that doc is no longer detached; #235 stands for a doc above an item.

- **#247.** **A draft is checked by where its text landed, not by its address** (Roy, 2026-10-30,
  on the question "did this text land where it was written, and is everything else unchanged?":
  *"This is the right question and I am glad you got that"*; then the acceptance test: *"A a1 is
  added to the blank doc, it is written the read brings it back as a0, the a0 is run through the
  system and comes back unchanged, then a move happens to move it back to a1 and it comes back to
  the original again. That covers the while expected chain of reasoning and keeps the 'did this
  set where is was supposed regardless of what the address ended up being"*).

  **What it settles.** The re-read of a draft asks three things: on the exact lines written, the
  reader finds one paragraph holding exactly that text, whatever address it gives; dropped text
  is gone; every paragraph nobody edited reads back with the same text in the same order. The
  check stays independent of the compositor: the draft is read from disk. Amends #245's and
  #241's acceptance, which no longer needs a named pair of places. "The original" in the test
  is the draft written at the first step (Roy, the same day: *"We mean to the draft after writing
  the first a1"*): the move ends byte-identical to that draft, not to the file before the add.
  "The blank doc" is a blank docstring on a file with code (Roy, the same day: *"Sorry I meant
  blank doc strings and your example function f() {}"*), not a file with no code.

- **#248.** **A no-code file proves only under a language row; documents keep their own chain**
  (Roy, 2026-10-30, on proving a file with no code line: *"this is super important ... We need to
  be super careful in how we do this because all of the text files fall into this and we do want
  to be able to update them, *.md, *.rst, *.txt, the various html templates probably, i am
  certain I am missing a pile here"*; on narrowing it: *"Yes"*).

  **What it settles.** A file in a language with a row proves unchanged with no code line when
  the reader finds none on either side and neither side holds an unterminated comment: the row
  says what code is. A path with no row stays unprovable. Documents come through their own chain;
  fenced code, front matter, directives and template tags are what a document reader must protect,
  and #247's three questions are the proposed proof there.

- **#249.** **Repeated text and combined head edits are accepted** (Roy, 2026-10-30, shown five
  edits the check by address refused and #247's check accepts: *"1 yes 2 yes 3 - yes 4 - yes
  5 - yes"*).

  **What it settles.** Text that also stands elsewhere is accepted, at the foot, in a mid-file `b`,
  or at `f0` beside `a0`. On `/** F */` over `function f`, an add at `a0` with a drop at `a1` in one
  docket is accepted, as is an add at `a0` with one at `b0`. Repeated text is not an error.

- **#250.** **Each row states its own line endings** (Roy, 2026-10-30, shown that
  `// note<U+2028>evil();` is accepted as a comment in `.js` and Node runs the text after the
  separator: *"T60 yes"*; on the C backslash splice: *"T61 no waits for a C specific reader"*).

  **What it settles.** A language row states the line endings its grammar defines. Text holding
  one the reader does not split on is refused, in the source and in a replacement, so a line
  comment cannot carry code past its real end. The C and C++ `// a \` splice waits for a C reader.

- **#251.** **A drop that leaves Python unparseable is refused** (Roy, 2026-10-30, shown that a
  drop of a body's only docstring writes `class E(Exception):` over `def f():` and proves it, asked
  whether to refuse or set `pass`, answered for the recommendation to refuse).

  **What it settles.** The write chain adds no code to make a drop legal. A Python draft that does
  not parse, set from a page that did, is refused at prove.

- **#252.** **C# names its interpreter line** (Roy, 2026-10-30: *"okay on recommendation"*, on
  naming `shebang` on the C# row alongside Lua, Kotlin and Swift). The recommendation rested on
  .NET file-based apps allowing `#!`, from memory and not run.

  **What it settles.** The C# row states `#!` as an interpreter line, as those three rows do from
  their own grammars. Roy also let stand the refusal of `/* a<U+2028>b */` at gather, which #250
  states.

- **#253.** **A matter transform is the human's to approve** (Roy, 2026-10-30, on a `.sh` drop of
  `f0` losing the interpreter line: *"all matter transforms are supposed to be raised to the human
  for review so if the human says okay it is okay"*).

  **What it settles.** An approved alteration at an `f` place may change the interpreter line. The
  proof's refusal does not apply to it. An alteration at any other place, such as an `a0` add above
  `#!`, still refuses. The raise itself is plan `0.2.4-an-f-correction-is-raised-alone`, not yet
  built, so the refusal is lifted when that raise exists.

- **#254.** **Addresses are not the invariant; location is** (Roy, 2026-10-30, on `a1` added under
  a filled `a0` in a no-code file reading back inside `a0`: *"If the agents put in a1 and it comes
  back as a0 that is fine addresses are not the invariant. Locations relative to code are the
  invariant. And locations relative to other comment types are invariant because that is what it
  takes to ensure edits are put in the correct spots."* and *"what would be broken is if that text
  came back above the a0 text which is impossible in the current implementation"*).

  **What it settles.** Supersedes #247's "one paragraph holding exactly that text". Written text
  has landed when the written lines hold it, under the same count of code lines, in the same order
  against the prose around it. It may join a neighbouring paragraph and read at another address.
  No place stops being offered for this.

- **#255.** **An empty patch is an error** (Roy, 2026-10-30, shown that `{a1: "   "}` replaces a
  docstring with blanks and records a patch: *"I see the problem- malicious agents, yeah we can
  filter white space and if something comes back as 0 chars then it is either a leading or it is
  empty and an empty patch gets and error code"*).

  **What it settles.** Text is measured with its white space removed. At 0 characters a read
  paragraph is leading or empty, and a replacement is an empty patch, refused with its own error
  code. A blank line inside text that still holds words is untouched, so a paragraph can be split.
  A trailing blank is accepted as written (Roy, 2026-10-30): the mark carries it, the compositor
  sets it, and the next reading holds it as leading. The error code is the string `empty-patch` in
  the refusal, with no new exit number.

- **#256.** **A Rust doc marker with nothing to attach to is refused** (Roy, 2026-10-31, shown
  that `/// A note.` added at `b1` under `fn f() {}` proves while rustc goes from exit 0 to exit 1,
  and asked where it refuses: *"Agree it gets an error"*).

  **What it settles.** `RustRead.preserved` refuses it, so `proof` and `prove_unchanged` both stop;
  a read does not. It compares both sides: a page that was fine and a draft holding a marker with no
  item to attach to, or `//!` where no inner doc is allowed. A plain comment between a doc and its
  item stays allowed under #235.

- **#257.** **A place inside a unit stays, marked unassignable** (Roy, 2026-10-31, shown that a
  comment dropped between `@Override` and its declaration removes a `b`, so `AddressesMoved` refuses
  the docket; he proposed *"put those back in there as an \"unassignable\" designation like thing
  and the system still returns the assignable address"* and *"if it is a legal b location maybe we
  made the collapsed places incorrect"*, then *"T74 yes option 2"*).

  **What it settles.** Whether a place exists depends on the code, not on the comments around it.
  Every spot between code lines keeps its `b`. An empty one inside a unit is unassignable, and
  asking for it returns the unit's assignable `b`, so #238 still offers one `b` for the unit. Text
  already there reads there. The `AddressesMoved` gate stays as it is and refuses this case until
  the change lands with `TODO/one-reader-builder.md`.

- **#258.** **The stripped proof refuses JSX text and a `\'` in SQL rather than reading them** (Roy,
  2026-10-31, approving plan `2026-10-31-proof-reads-what-runs`, shown that a `// text` line inside
  a JSX element and SQL's `'a\'` both reach PROVEN on changed code).

  **What it settles.** A comment reached inside an open JSX element makes the page unprovable. The
  reader goes on reading it as a comment, because a stuck tag count in the reader would hide real
  comments from review, where at the proof it costs a report. A `.sql` file holding `\'` is
  unprovable, because standard SQL and MySQL end that literal in different places. A language's
  lines are held by one check per shape; a token comparison waits for the per-language readers
  under #222.

- **#259.** **A language with no reader of its own leaves the system, and agents edit it freeform**
  (Roy, 2026-11-01: *"I am tired of chasing bugs in the lexical reader - so any language that
  doesn't have a Reader is dropped from the system and the agents are asked to freeform their edits.
  Effectively V1.0 all over again. We can give them the cheat sheet of how to deal with the edits
  properly but it is up to the agents to figure it out."*). Shown the proposal, he agreed it, adding
  of the reviewers *"in the order that the project graph thing says"* and of the check *"the task
  agent runs formater and compiler to verify and prove_unchanged returns UNCHECKED"*.

  **What it settles.** Python and Rust keep their readers, proof and write chain. Every other
  language loses them. The gather reads the Python and Rust files, lists the rest as freeform and
  exits 0. The four reviewers still read a freeform file and raise findings as `path:line` with
  proposed text, the human approves them and an agent applies them. The task agent runs the repo's
  formatter and compiler on those files, and `prove_unchanged` answers `UNCHECKED` for them, never
  `PROVEN`. A cheat sheet tells the agents how to make such an edit safely. The code lands and is
  tested before the agents are told.

  This supersedes #222's readers-on-request plan for those languages, and #258's refusals go with
  the comparison they live in.

- **#260.** **Freeform takes source files only, and its findings travel by reference** (Roy,
  2026-11-01, asked what "the rest" of #259 holds and where findings live: *"yes only source files"*;
  *"They go in the agents temporary directory and passed back up by reference to the copy-chief or
  to the other agents after being completed"*; on a `move` into a freeform file: *"Yes - I am not
  certain you would do that but then web projects right"*; and *"that was topology"*).

  **What it settles.** A freeform file is one whose suffix the gather names as source; `.md`,
  lockfiles and images stay passed over. Reviewers run over freeform files in topology order. A
  reviewer writes its findings in its own temporary directory and passes the path up, to the copy
  chief or to the agents after it. A `move` from a page into a freeform file is refused and raised
  as a `drop` plus a freeform add.

- **#261.** **Freeform edits follow the topology on copies, and are approved as a real diff** (Roy,
  2026-11-01, shown five version reviews finding that a hand-applied write to the working tree after
  approval is what V2.1 and V2.2 ran, and that 0.2.2's run was rolled back with 31 defects and every
  gate green: *"follows the topology - if the ownership context runs first the next contexts get its
  edits to work from to make their own edits - straight copy from its files"*; *"yes the rest of the
  changes"*).

  **What it settles.** This replaces #259's order of approve then apply. Roles in one stage stay
  blind to each other. A role in a later stage starts from a straight copy of the files the stage
  before left. The edits are set on a draft copy, the formatter and compiler run there, and the
  author approves the real diff; accepted files are then copied over. Every diff hunk must match one
  approved finding, and any other hunk stops the run. A finding carries its instruction, its source
  and one full replacement per comment in text framed for the file. Each reviewer reports `N swept,
  M raised` per file. The cheat sheet is built from the measured failures.

  Roy also confirmed the reader machinery stands for Python and Rust: *"Yes this all earns its keep
  even with the complexity."*

- **#262.** **What #259 left of the rulings on rows that went** (recorded 2026-11-01 from the code at
  `e0da1c3a`; no ruling of Roy's, and nothing here reverses one).

  **What it records.** Four rulings applied to the rows that left under #259, so each has no
  subject in the code now. #234 and #236.1: a closing docstring was held only by rows with doc
  markers, Python and Rust say no, and `closing_docstring` and the `<eof>` `a` are gone. #236.3: a
  row naming its shebang went with the rows. #241: it never had a Python or Rust effect, since both
  readers answered False before it (`6b675757`); a file with no code has no `<eof>` `a`. #238: only
  the lexical reader passed `joined`, so `CodeLine.joins` went with it. The ruling also names Python
  decorators and Rust attributes, which never got the unit: `@dec` keeps its own `b` today. That
  work stays open as `lexer-and-language-findings` T51. #236.2 and #237's `SKILL.md` wording stand.

- **#263.** **Four rulings on how a freeform file runs** (Roy, 2026-11-02, shown four
  recommendations from drafting the freeform prose: *"Yes to all 4"*).

  **What it settles.** The copy chief holds the comment length cap on a freeform file, because
  stage 6 takes none. A file that is not formatter-clean before the run stops the run, because the
  diff audit could not tell a formatter's change from an agent's. The author accepts a freeform
  file whole. A dispatched general-purpose agent sets the draft. "Accepts whole" is **SUPERSEDED by
  #264**, and the dispatched setter is **SUPERSEDED by #270**; the other two stand.

- **#264.** **The author edits a freeform draft line by line** (Roy, 2026-11-02, reversing #263's
  third ruling: *"I am going to reverse my statement on 3. I should not have replied last night."*
  *"The page git diff flow for the human review allows for the person to see the final draft and
  edit line by line."* *"The final draft is then copied over like today when it is accepted"*).

  **What it settles.** A freeform file goes through the same review as a page: the author reads the
  final draft beside its original with `git diff --no-index`, edits the draft line by line, and
  accepts it. The accepted draft is then copied over. Selecting part of a file needs no fresh draft
  or second audit, which was the cost that made "whole file" the default.

- **#265.** **All-caps words are for constants and enums** (Roy, 2026-11-02, reading the proposed
  `anchor` entry: *"no all caps words unless they are constants or enums in the program."*).

  **What it settles.** New and changed prose takes no all-caps emphasis. The `anchor` and
  `declaration` entries follow it; other existing text is unchanged until it is next edited.

- **#266.** **A freeform reviewer gets a file copy and makes the edits** (Roy, 2026-11-02, shown the
  live run's 613 prompt lines per reviewer: *"They should get a file copy and should just make the
  edits they are asked to make"*; asked whether that meant freeform files only or every file: *"A"*).

  **What it settles.** A freeform-only dispatch carries a copy of the file and a short instruction,
  without the `mark` and address machinery of the reviewer brief. Python and Rust reviewers keep
  filing marks on an edit copy.

- **#267.** **A stop holds the run at its stage** (Roy, 2026-11-02, on how a run resumes after the
  stage 7a audit stops: *"stops the run to me meant - doesn't move to the next stage until fixed,
  not everything gets junked and retried. That would be a big waste of effort for something that
  can be edited to be correct"*).

  **What it settles.** #263's stop stands with this meaning. A change the audit cannot tie to a
  settled finding is edited out of the draft and audited again; a failing check is edited and run
  again, and reaches the author when the failure comes from code no finding touched. No commit
  moves the pre-edit ref, and nothing is thrown away.

- **#268.** **Human review is the check on freeform code** (Roy, 2026-11-02, on the audit matching
  hunks by eye: *"so what, that is the risk of the freeform and why there is human review and a
  final pass of the agents"*; on an author edit that changes code: *"they are the author they fix
  what they want"*).

  **What it settles.** The freeform audit stays a reading, with no tool behind it. An author's edit
  takes no check beyond the compile step. The author's review and stage 8 carry that risk.

- **#269.** **The copy chief composes a code concern's answer** (Roy, 2026-11-02, asking why three
  roles cost three resumes: *"Why not one resume"*; on the chief composing it, after merge: *"should
  work"*). **Superseded on role resumption by Process #449.**

  **What it settles.** A code concern on a page goes as one question to the author, and the copy
  chief composes the result, as it already does for a freeform query. This amends #197 for code
  concerns, and needs a backend change because `flows/human.py` matches answers by role and place.
  It lands after the merge.

- **#270.** **A freeform reviewer's edited copy is its finding** (Roy, 2026-11-02, shown that the
  reviewers' edited copies go unread and that `current` and `at` fit neither an `add` nor a string:
  *"yes"*).

  **What it settles.** Extending #266, the reviewer edits its copy and returns reason and source per
  line, and the diff supplies the text. `current` and `replacement` leave the findings. The chief
  reads each role's copy and writes one draft, and a later stage starts from that draft (Roy, the
  same day: *"Are you saying agents are not capable of copy/paste/rewrite?"*). #270 lands before the
  merge (Roy, the same day: *"1 before"*). The chief's draft retires #263's dispatched setter (Roy,
  the same day, told that the setter's read-back goes with it: *"Yes retire"*). Stage 7a shows the
  author each full draft, and reasons come when the author asks (Roy, the same day: *"the full draft
  - the human can ask for the reasons after the fact and the agents can respond"*).

- **#271.** **Seven rulings from the first freeform run** (Roy, 2026-11-03, shown the Task 4
  run's seven smaller ambiguities).

  **What it settles.** A sentence that is not needed is a `drop`, true or false (*"yes drop
  anything unnecessary"*). A composed freeform entry names every role whose change stands in it.
  An `add` where a comment already stands is a `patch` of that comment. `withdraw` takes back the
  whole finding (*"whole finding"*). `module-context` adds a module comment where it judges one
  useful (*"add if they think it useful"*). A known gap in the name corpus prints once with its
  files (*"print once with the list of files"*). Where `review.md` left a template departure
  open, Roy left it to the agent (*"you read I don't know"*): a departure in text the run wrote is
  something to fix, and one in text it did not change predates the run. A third sentence, that a
  kind with no template has nothing to depart from, was cut as superfluous (Roy, the same day).

  **REVOKED for the page flow the same day.** The seven came from a freeform run, and their
  wording reached the page flow's text; so had the page halves of T3, T6, T7, T9 and T14 and
  the brief's `--line <module>` sentence. Roy: *"All changes that are about the normal comment
  review path are revoked"*, and, on module-context, the proofreader and `gather`: *"agree to
  remove from normal flow"*. What stands is freeform-only: `freeform.md`'s `drop` and `add` rows,
  `roles` on a settled entry, the freeform query and send-back rules, and the hunk match. Roy
  on the page flow's `withdraw`: a mark can be withdrawn, and only what that mark edits is
  undone.


- **#272.** **Eight open decision boxes answered** (Roy, 2026-11-04, shown each box beside the
  ruling that seemed to answer it).

  **What it settles.** A send-back has no bound in code; the agents follow the instructions
  (*"it is up to the agents to follow the instructions. I am not worried about them running away
  and trying infinite times"*). Nothing checks that the reviewers were launched; the host's task
  system does (*"the Claude code or codex program handles this correctly and the task system in
  those programs check that it happened"*). A missing role is not fatal: *"the task agent is told
  to spin up another instance"*. Every composition of edits at one address goes back for review,
  a `correct` with a `patch` included (*"the blanket ruling that all places that edit a same
  address needs to go back for review, even assuming the answer is merged stands"*). A role is
  told that absent places are filtered out of the binder and are looked up with the command, as
  #96 said (*"lets make certain it gets implemented this time"*). The brief and the vocabulary
  reach a role by path (*"It is still read but that is easier for the agents at this time"*). A
  code concern is reported at an address, as now (*"the current system of how the code concerns
  get reported on an appropriate address seems to be working"*). `doc-kind-unresolved` is
  retired, so its role rule is moot, and a doc-shaped opener is the module docstring, as #232
  and #233 say. Whether the collator owns the set questions (`front-half-undetermined` T6) is
  left open for review (*"I don't know - lets review"*).

- **#273.** **Four vocabulary rulings from the decision-log sweep** (Roy, 2026-11-04, shown the
  Vocabulary and Addressing rulings the tree no longer agrees with).

  **What it settles.** `lexer` is retired in favour of `reader`; Vocabulary #38's keeping of it
  is superseded (*"yes superseded"*). `annotation` names the code construct -- a type annotation,
  a decorator, an attribute -- and not the binder's note; Vocabulary #13 is superseded (*"the
  code versions because they control- moves out of concordance when we get to building a
  glossary and index"*). The task agent is the `managing editor`, as Vocabulary #18 said, and the
  vocabulary and `SKILL.md` say so (*"yes into vocab and its skill brief"*). Whether
  `concordance/code_names.py` becomes `references`, left open by Addressing #17, is filed as a
  decision still owed.

- **#274.** **A mark on an `f` place asks the human, and the other roles mark against an
  accepted move** (Roy, 2026-11-04, shown that the brief gives the `f` places to
  `ownership-context` alone while Addressing #26 lets any role ask for one).

  *"#26 is correct, it is excluded by default, amy mark using the matter series is expected to get
  a query to the human to verify that a change is acceptable. If ownership context moves it or
  part of it to the appropriate b spot and that is accepted by the person, then the rest of the
  agents mark against the update"*

  **What it settles.** The `f` places stay out of a role's copy by default. Any role may look up
  an `f` address and mark it, and every such mark raises a query to the human. When
  `ownership-context` moves matter, or part of it, to a `b` place and the human accepts the move,
  the other roles mark against the moved text. `brief-says-three-series` T1 and T3 close on it.

- **#275.** **A language's rules are its `language definition`, and no round tally is kept**
  (Roy, 2026-11-04, shown that the old language table's rows became `LanguageDefinition`, read
  from `references/languages/<lang>.toml`, and that the round tally Vocabulary #30 put on the
  container was never built and was refused by Process #51).

  **What it settles.** The language-row sense of `row` is retired; the term is `language
  definition`, and the live board prose says so (*"update locations to definition"*).
  `row-was-never-retired` T5 closes on it. Vocabulary #30's round tally is superseded (*"yes
  superseded"*): a round advances only by a command someone runs, as Process #51 and #272 say.
  The rest of #30 -- the copy chief's `edit_copy` has the same shape -- stands.

- **#276.** **Five rulings settled against the 2026-09-27 rewrite, and two restated** (Roy,
  2026-11-04, shown each ruling beside what the tree does now).

  **What it settles.** #144 is superseded: *"Now the draft goes in a temporary folder and
  reviewed before being accepted so this is no longer necessary."* #160 is superseded: *"the
  current functionality works."* #8 is fulfilled. #159 stands -- nothing is written over the
  real files *"until everything and every review stage is accepted"* -- and `write.md` writes
  at 7b before stage 8 reads, which it does not allow. #104 stands, restated: *"it is not
  supposed to. This has been stated several times. The SHA256 hash of the file created in
  machine/ is supposed to follow the file, edit copies, and docket through the entire process.
  ... The files should not need to be committed to run this."* `prove_unchanged --base`, the
  git read behind it and `write.md`'s `git worktree add <pre-edit ref>` all break it. A withdraw
  takes back one mark: *"a withdrawal on the mark is specific to the mark. The rest of that was
  an extension added by the agent"* -- #271's address-wide reading and the CLI that implements
  it are not his. #265 is a global rule (*"yes that is supposed to be a global rule"*) and now
  stands in `CLAUDE.md`. #166 waits on confirming what `write.md` runs as the compile step.

- **#277.** **`prove_unchanged` runs first; the repo's own tools validate after it** (Roy,
  2026-11-04, on #166, shown that `write.md` compiles with the repo's check command before
  `prove_unchanged` while #166 said nothing but `proof` compiles: *"The goal is to first be able
  to run prove_unchanged on the changed documents and then use the system tools to verify that
  the program will still compile or run. Why this order, because prove unchanged shows that the
  order of operations should be the same and everything should at most take indentation/bracket
  edits to make it compile. Formatting and compiling after states which comments or indentation
  needs those changes which requires no actual code checks"*; then *"Agree"* to superseding #166).

  **What it settles.** #166 is superseded. On the drafts in the temporary folder,
  `prove_unchanged` runs first against the machine/ sha; then the agent runs the project's own
  formatter and compiler, which no program enforces, and reports the two results separately --
  the instruction the lexical-readers design approved (`2026-10-11-lexical-readers-design.md`,
  *Formatting and local validation*). Nothing is written over the working tree until every review
  is accepted (#159). The work is the lexical plan's P57.

- **#278.** **`addresser --check` is deleted, not moved** (Roy, 2026-11-04, shown that no stage
  runs it, that `gather` already refuses an unaddressed paragraph with the same `unaddressed()`,
  and that its SHARED report checks a binder for what #254 says is not a defect: *"Agree deleted.
  Love deleting code. Anything not necessary to accomplish the goals of the project should go"*).

  **What it settles.** The 2026-08-25 direction that `--check` leaves the lookup command is
  answered by deleting it with its two tests. `check-passes-a-shared-address` T1-T4, which fix
  the command, are superseded. Code a goal of the project does not need is removed.

- **#279.** **The lookup is subcommands over a flow, and reading settings are an instruction**
  (Roy, 2026-11-04, shown the lookup command reading the page, loading reading settings and
  resolving addresses itself, after its binder was removed).

  On the name: *"I don't think we should rename the command and instead just make these
  appropriate subcommands"*. On where the logic lives: *"That means that there is logic in the
  command and not in the flow or the modules where it belongs. The flow is where the logic is
  pulled together and flows are composable and so if there is a flow that does the right logic
  it can be used in other flows and never allow the disagreement"*. On where settings come from:
  *"Instructions to the agent not special things that wouldn't follow the plugin/skill"*, then
  choosing that the skill instructs them.

  **What it settles.** The command is not renamed `look_up_address`; it takes a subcommand for
  each question -- a place by line, and the lines of an address. The lookup's logic moves into a
  flow that reads a page the way gather's flow does, and the command only turns arguments into
  that flow's inputs. Reading settings are written into the skill: stage 1 records them, and the
  agent passes them to gather and to the lookup. No settings file lives in the user's repo. The
  command is `addresses`, with `addresses find --file <path> --line N --series s` and
  `addresses resolve <address>` (*"Yes the command names look good"*).

- **#280.** **Reading settings go: no language has one** (Roy, 2026-11-04, shown that both
  language definitions state `defaults = {}` and `choices = {}`, so the stage-1 instruction #279
  asked for would record a value that cannot exist; choosing to drop the flag from `addresses`
  and to remove the whole mechanism as its own work).

  **What it settles.** #279's settings instruction is withdrawn before it was written, and
  `addresses` takes no `--reading-settings`. The mechanism -- the flag on `gather`, `compositor`
  and `prove_unchanged`, `flows/reading_context.load_settings`, and the definitions'
  `defaults` and `choices` with the settings a reading context carries -- is removed as its own
  work. If a language gains a choice, the setting and the instruction that carries it are
  written then, against a real value.

- **#281.** **One obvious way: the lookup reads through `page_named`, and an empty place prints
  as one** (Roy, 2026-11-05, shown a review of the `addresses` lookup that found it deciding a
  file's path twice -- once in `page_in`, once from the raw argument -- with no escape check and a
  wrong inversion of `flatten`, where `flows/on_the_page.page_named` already does all three).

  *"yes one flow to maintain correctly not multiple ways of doing the same thing. Have subagents
  check the other flows to make certain they adhere to 'There should be one - and preferably only
  one -- obvious way to do it.'"*

  **What it settles.** `addresses find` and `addresses resolve` read their page through
  `page_named`, the reader the write end uses; #279's "the way gather's flow does" is superseded
  for the lookup. Where two code paths do one job, one is kept and the other goes. An empty place
  that `resolve` names prints as itself -- its address and the line of code it stands beside --
  at exit 0, never a line span it does not have (*"option A"*).

- **#282.** **A docstring added to a one-line declaration with no useful body is never raised
  again** (Roy, 2026-11-06, shown a P58 probe reporting that an `add` at `a1` on `def g(): pass`
  or `class C: pass` sets `"""D."""` at column 0 after the declaration, and that
  `census-degrades-silently` T6 was kept open for it).

  *"This has been rejected as a valid problem case several times now ... No real program has that
  case. While it is valid python it is not the focus of this system to consider something that
  has no useful output as worthy of comments or documentation, and it is considered unlikely that
  agents are going to want to add a docstring to such a line. Finally if they do and the task
  agent doesn't catch it, when the task agent runs the compile step that will break and then it
  can fix it. I ban that case or any such case from ever being raised again"*

  **What it settles.** `census-degrades-silently` T6 is superseded. Code with no useful output is
  not a subject for documentation, so an edit placed on it is not a defect to file, test or
  report; the task agent's compile step is the backstop.

- **#283.** **A move is approved whole; its ends are split afterwards for further marks** (Roy,
  2026-10-01 and 2026-11-06). In the R2 author review, asked whether naming one end of an agreed
  move to `proof --only` expands to the move or is refused: *"a move is either approved and split
  or not approved"* (`TODO/completed/r2-whole-move-approval.md`, `ac4a0658`). It was implemented
  as a refusal in `9e7532b5` and recorded nowhere in this log. Shown on 2026-11-06 that `#195`
  item 5 and the smoke still had each end approved on its own:

  *"Yes - the both approved first and then the pieces are split on the turn for further
  modification (a correct, patch, ...) to allow for the moved statement to be updated and become
  more correct"*

  **What it settles.** `#195` item 5 is superseded. A move's two ends are approved together or
  not at all; `proof --only` naming one end alone is refused, naming the move. After the move is
  approved its ends are split on the turn, so a `correct` or `patch` can make the moved statement
  more correct at either end.

- **#284.** **A block comment that closes before code on its line is not re-ruled** (Roy,
  2026-11-07). `closing-line-deletes-code` T4 asked to re-rule the 2026-08-20 acceptance with
  the cost on the table: on C, a `patch` to `/* note
   more */ int x = 5;` deleted
  `int x = 5;`. Shown that C left the system under `#259`, that Python has no block comment, that
  the Rust reader reads both lines as code (`c2`, `c3`) so no place holds that comment, and that
  stage 7b proves the drafts in a worktree before the write:

  *"Supersede"*

  **What it settles.** T4 is superseded and no re-ruling is owed. The 2026-08-21 note that cleared
  `Requires-Roy` stands, for the reasons above rather than the galley.

- **#285.** **Every place keeps its address, and `Cues` maps each to the place it is written at**
  (Roy, 2026-11-07, on `lexer-and-language-findings` T51 and T56 and `one-reader-builder` T9 and
  T10, shown a decorated function holding a multi-line string, whose page offers a `b` between
  the decorators and a `b` and `c` inside the string):

  *"I think T51, T56 are the same implementation requirement, which is a combined line as an
  anchor that states that some positions are not available to be written to and that the reason
  we just redid address—line was so that the system could return the address that that comment
  can be written to."*

  *"What I am thinking on this is that each line still gets its address like now, but then there
  is a reference table in the page or address that states which addresses are writable in the
  lookup and if the address isn’t writeable it returns the location that is"*

  *"It could be a simple dict where in most places the address just references its self but for
  point to unwrittable spots those reference the correct address to put that comment at"*

  Asked where a place inside a string points, whether `c` is covered, and where the table lives:
  *"1 agree / 2 agree with moving to the end / 3 Cues works"*.

  **What it settles.** It widens `#257` from a `b` inside a unit to every place the code makes
  unwritable. Each line keeps its address. `Cues` holds a table built at read, from each address
  to the address text there is written at; most map to themselves. A `b` inside an annotation
  unit maps to the unit's `b`; a `b` inside a string that spans lines maps to the `b` above the
  statement holding it; a `c` on a line that ends inside a string maps to the `c` of the line the
  string closes on. The lookup answers with the mapped address.

  Widened the same day to `a`: *"This goes for ‘a’ places as well. Particularly Rust and its
  markers like Derive …"* Shown that `addresses find --series a` on a Rust item's declaring line,
  or on any attribute line but the first, answers that the line declares nothing documentable;
  so every line of an annotation unit maps its `a` to the unit's `a`.

- **#286.** **Each line a middle command leaves unresolved names the command that continues it**
  (Roy, 2026-11-07, on `0.2.4-the-commands-for-the-middle` P22, shown that `collate`, `turn` and
  `check` name every unresolved place and who owes it, but only a human question says what to do
  next, while a carried-forward place and a refused round leave the next command to SKILL.md's
  exit-code table; recommended keeping the remainder as one task, so each line or a closing line
  names its next step as the human-question line does):

  *"Agree with you recommendation"*

  **What it settles.** `#51`'s first half stands done. Its second half is one task on
  `no-command-for-the-middle`: a carried-forward place and a refused round print the command that
  continues the run. P22 is superseded by that task.

- **#287.** **Five rulings from the 2026-11-07 open-plan audit** (Roy, 2026-11-07, shown an
  agent's report on each open plan and seven questions drawn from them):

  *"AT8 - the desk raises it as an exit code on the collate"*

  *"2 - ‘git merge’ should not have been part of any plan. Go ahead and supersede those"*

  *"3 - yes they count"*

  *"5 - supersede it. It is not part of the plan and the file stays."*

  *"7 - they should close (superseded or finished) when the other plan finishes them. If the
  other plan finished them and they didn’t get marked then we can correct them. If they are not
  finished in the other plan then they stay open"*

  **What it settles.**
  - `brief-says-three-series` T8: a correction to an `f` place reaches the human from the desk,
    as a `collate` exit code, not from a query the role files. T7 is backend work.
  - A plan step that merges a branch is not plan work. `the-agents-read-the-cli` P19 and
    `the-cli-carries-a-real-run` P12 and P15 are superseded.
  - `the-agents-read-the-cli` P5: the October live runs count toward it.
  - `the-middle-rebuilt` P21 and `external-address-cites-dead-modules` T2 are superseded;
    `desk/external_address.py` stays.
  - A task one plan moves to another holds the first plan open until the second finishes or
    supersedes it. One the second already finished but left unmarked is corrected.

- **#288.** **A `correct` answer owes sources; a `patch` answer owes only its change** (Roy,
  2026-11-07, on `the-chief-has-no-recast-workflow` T14, shown that a first `correct` mark owes
  `false`, `true` and sources and a first `patch` owes `from` and `to`, while either answer in a
  turn owes only `change` and a reason, so the two answers differ only in name; offered three
  options, the second being that a `correct` answer owes sources, a `patch` answer stays as it is,
  and no `false`/`true` quote is owed because the text answered is the composed text):

  *"B looks good"*

  **What it settles.** `CorrectAnswer` owes `sources`, checked as a `correct` mark's are;
  `PatchAnswer` is unchanged. Neither owes a quote. `tests/test_answers.py`, which pins the empty
  claim, is updated with the change.

- **#289.** **A question for the person pauses the run; it does not roll it back** (Roy,
  2026-11-07, on `brief-says-three-series` T7, shown that `ASKS_THE_HUMAN` reads as "rolled back,
  nothing saved" and asked whether an `f` correction needs a code of its own):

  *"This should change ASKS_THE_HUMAN means "rolled back, nothing saved" Because everything is
  isolated from the code in the branch and in temporary files there is no harm in just pausing
  the run to wait for the person to respond. As of now when the agents get that message they have
  gone through the process of asking me. They send that answer back to the appropriate agent, the
  agent modifies the marks and the run continues. That seems to work pretty well. It should
  continue"*

  **What it settles.** `ASKS_THE_HUMAN` means the run is paused for the person, and it is stated
  that way. The loop #197 set stays: the task agent asks, sends the answer to the role that owes
  it, the role changes its marks, and the run continues. An `f` correction is raised on that same
  code (#287 item 1), not on a new one.

- **#290.** **Only a `move` is admitted on an `f` place, and an accepted move re-sets the page
  for a new binder** (Roy, 2026-11-07, after the `f`-correction raise landed in `f279f3a1` and
  `778f2a8b`, shown that an approval holds for any later wording of a mark whose reason is
  unchanged):

  *"Yeah What I would prefer but it is bigger is that only a move is allowed on an f, because the
  reason is that it can be either a 'b' or an 'f' and that causes problems. That is yes/no and
  easy even the agents are almost certainly going to get that correct every time. It is the codes
  failure not a protection from rogue agents we are trying to stop. If the f had a move only and
  then you could re-set the page with the move and run a new binder then all of the agents would
  be working on an appropriate'b' spot for the f spot"*

  **What it settles.** The approval stays as `778f2a8b` left it: the system guards against its
  own failures, not against a role that ignores the person's answer. The design Roy prefers
  replaces it: the desk admits only a `move` on an `f` place, the person answers it yes or no,
  and an accepted move is set on the page and a new binder bound, so every role marks the text at
  its `b` place. That is how `brief-says-three-series` T9's "mark against the accepted move" is
  met.

- **#291.** **Every change to an `f` place asks the human, a move in as well as a move out**
  (Roy, 2026-11-07, asked whether #290's move-only rule still lets a move into an `f` place):

  *"Modifications in general to an f place gets the ask human. Including moves in and out. It
  hopefully isn't a big deal"*

  **What it settles.** A move into an `f` place stays admitted and is asked, as a move out is.
  #290's move-only rule limits what a role may file at an `f` place; it does not refuse a move
  whose destination is one. `flows.human.corrections_to_matter` already asks both.

- **#292.** **A plan names no particular project to test on, and carries no step to close
  itself** (Roy, 2026-11-08, closing `0.2.4-the-agents-read-the-cli`, whose P5 named two of his
  own projects for a live run and whose P6 was the plan's own close):

  *"This is done - the-agents-read-the-cli P5) It should not have asked for specific projects I
  don't know how difficult it is going to be to remove those names again. and P6) the plan
  shouldn't mention closing itself because that ends up in a circular loop where it can't be
  closed by the commit that closes it - so this gets superseded the plan gets closed and
  commited"*

  **What it settles.** A live-run step says what the run must show, not which of the person's
  repositories it runs on. A plan's close is `plan close` and its commit, never a step of the
  plan: a step is closed against the commit holding its work, and the closing commit cannot
  cite itself. P5 is finished on the runs; P6 is superseded.

- **#293.** **This repo names none of Roy's other projects** (Roy, 2026-11-08, shown the project
  names left in plans, TODOs, the log, a test, `CHANGELOG.md` and the corpora prose):

  *"All of the references to other projects violate the reference rule in the global CLAUDE.md
  (or at least there used to be a rule about that there)"*, then *"Clean them up."*

  **What it settles.** A run on another of Roy's projects is "a live run", and a quoted ruling
  that named one carries a bracketed stand-in. The global CLAUDE.md states the rule: a repository
  names no other personal project. `README.md` and `CLAUDE.md` now describe `corpora/corpora.toml` as it has stood since
  `ae749ddf`: public repositories only, with no over-fitting control.

- **#294.** **Three answers on `0.2.4-the-cli-carries-a-real-run`** (Roy, 2026-11-08, shown that
  none of its five open tasks was done):

  Asked whether the tasks ruled at `#168` and `#170` (agents-files T40 and T41, staged T5) are
  implemented now, Roy chose *"Implement now"*. Asked what becomes of middle T98, a command that
  lists a role's slots, and agents-files T27, the packet naming `<skill>`, he chose *"ET27
  only"*. Asked whether the October live runs satisfy P11's self-run, he chose *"October runs
  count"*.

  **What it settles.** T98 is superseded: the roles have run without a slot lister, and P8 goes
  with it. T27 is done with T41, in the packet. P11 is met by the October runs, as `#287` met
  another plan's live-run step.

- **#295.** **Stage 4 runs as `4a` then `4c`, each dispatch near 100 places, and `4c` reads a
  whole tree** (Roy, 2026-11-08, implementing `#168` under agents-files T40):

  Asked what order stage 2 builds, Roy chose *"4a then 4c (Recommended)"*: `ownership-context`
  alone at `4a`, the other three roles at `4c` against the placement `4a` settled. Asked what
  size replaces "five files at most", he chose *"~100 places (Recommended)"*: a role's ways are
  the places `gather` prints divided by 100, rounded up. Then, told that under `#117` `4a`'s
  revise root holds only the pages `4a` changed, so a `4c` seeded from it would never read the
  pages `ownership-context` left alone or any freeform file, he chose *"Agent assembles root
  (Recommended)"*.

  **What it settles.** `#117` stands. The task agent builds `<run-dir>/root4c` as a worktree of
  `HEAD`, copies the files under review from the checkout over it, then `4a`'s proof pages and
  freeform drafts, and gathers it as revise 1. `4c`'s roles read their freeform files from that
  root, so the packet no longer carries `FREEFORM COPIES`. `gather` prints `GATHERED -- <n>
  places on <m> pages` for the sizing.

- **#296.** **`mark --withdraw` takes back one mark, named by its instruction and, where
  needed, its quote** (Roy, 2026-11-08, planning `0.2.4-a-mark-lands-as-written` after the
  self-run of `8198f716`, in which about ten roles re-filed their other rulings by hand because
  `--withdraw` took every mark at the address):

  Asked how `--withdraw` names the one mark it takes back when a role holds several at one
  address, Roy chose *"--instruction, plus its quote (Recommended)"*: `--withdraw --address A
  --instruction drop`; where the role holds two marks of that instruction there, it also gives
  the quoted clause, and the command refuses rather than guess.

  **What it settles.** `mark-defects` T39 is built to this. A withdrawn mark leaves the role's
  other marks at the address as they were. The slot's removal when the last mark goes stands as
  `received-binder-checks` T3 ruled it.

- **#297.** **Removed history goes to an external address, after the code section works** (Roy,
  2026-11-08, asked `dropped-history-has-no-home` T1 -- where a drop of a dated, quoted or ruling
  sentence sends it, and what a run does where the repo names no home):

  *"As soon as we have the external_address piece this will be resolved, but the code section has
  to work first"*

  **What it settles.** The sentence is not dropped but moved, to an external address, the
  destination `Addressing: #21` allows a move. That needs the non-code document chain
  (`a-non-code-document-has-no-read-review-resolve-or-write-chain-of-its-own`), and the chain
  waits until the code section works. `dropped-history-has-no-home` T2-T4 wait on it. What a run
  does where the repo names no home is not settled here; it is the external-address design's to
  answer.

- **#298.** **A collate that composes runs one turn by default** (Roy, 2026-11-09, asked
  `stage-5-is-the-only-stage-with-no-independent-reader` T16 -- whether a collate that composes
  runs one turn by default, so each role reads the text composed from its mark; an outside run on
  plugin 0.2.4-beta.7 ran 0 turns and 177 composed places went unread by the roles):

  *"Yes - we need to make that change. It significantly improves the system even if it doesn't
  significantly improve the updates"*

  **What it settles.** Where `collate` composes, stage 5 runs one turn without being told a
  number, so every role reads the composed text before the chief rules. The reason given is the
  system's: each composed place gets an independent reader. The change it makes to the text
  itself is not claimed.

- **#299.** **A recast may set an empty paragraph, dropping it whole** (Roy, 2026-11-09, asked
  `the-chief-has-no-recast-workflow` T16 -- whether a recast may set an empty paragraph, which
  `disposition` refuses as needing prose; in the outside run 4 were refused and the chief took in
  the empty side instead):

  *"yes may drop the entire paragraph"*

  **What it settles.** `disposition` admits a recast whose text is empty, and the place is
  dropped whole.

- **#300.** **A `patch` that changes a number, a name or an error type carries a source** (Roy,
  2026-11-09, asked `mark-defects` T46 -- whether a `correct` or `patch` that changes a number, a
  name or an error type must carry the line or command that settles it; a `correct` already owes
  sources, so the open case is the `patch`; the outside run shipped an inverted numeric claim and a
  wrong name):

  *"does the result help the agent make a better decision (uncertain) the goal was to ensure that
  the agent had to actually inspect something to make the claim"*

  **What it settles.** Such a `patch` owes a `sources` entry, checked as a `correct` mark's are.
  The purpose is that the role must have inspected something to make the change. Whether it
  improves the role's decision is not known, and the ruling does not claim it.

- **#301.** **A `clean` carries a source naming the code its role read** (Roy, 2026-11-09, asked
  `mark-defects` T47; in the outside run 5 roles said they marked most places clean unread):

  *"same reasoning, ensure that the agent had to read the code to make the statement"*

  **What it settles.** A `clean` owes a `sources` entry, for the reason #300 gives: the role must
  have read the code to say nothing is wrong.

- **#302.** **The copy chief owns the style-sheet sweep** (Roy, 2026-11-09, asked
  `role-rule-register` T7 -- which role or stage owns the sweep for dialect, review labels, wrap
  and templates, each of which was nobody's remit in the outside run):

  *"copy-chief"*

  **What it settles.** The copy chief sweeps the style sheet at stage 5: dialect, review labels,
  wrap and templates.

- **#303.** **Where removed history goes is the repo's to say, asked at the start** (Roy,
  2026-11-09, on the part of #297 left open -- what a run does where the repo names no home for
  removed history):

  *"still waiting on external addresses- but really depends on repo rules. If the program owner
  wants it they can define a place to put them. If they don't they can be dropped. We should ask
  the question at the start if it isn't already established. How will be the external address and
  modification system."*

  **What it settles.** Stage 1 records the repo's home for removed history; where the repo has
  not established one, the run asks the author. A home named is where such a sentence is moved,
  through the external-address system of #297. No home named means the sentence is dropped.

- **#304.** **Every `patch` owes a source** (Roy, 2026-11-09, on how #300 is told apart -- offered
  (a) detecting a patch that changes a number, a name or an error type, by changed digits or a
  changed identifier the code holds, or (b) requiring a source on every patch):

  *"b - because I don't want to be so pedantic about changes. The goal is to get them to look at
  the numbers and say does this make sense given the code as it is."*

  **What it settles.** A `patch` owes a `sources` entry, checked as a `correct` mark's are,
  whatever its change. It supersedes #300's narrower case: nothing detects what a patch changes.
  The source is there to make the role look at the code as it is and ask whether the text makes
  sense of it.

- **#305.** **A `clean` with no source makes `check` refuse the copy** (Roy, 2026-11-09, asked
  whether a `clean` with no source refuses at `check`, sending the copy back to its role, or only
  warns; the project named in the answer is replaced by a bracketed description, per #293):

  *"Yes - lazy agents. The [run on another project] had a couple that sampled the comments and
  then whole-saled the rest as clean"*

  **What it settles.** `check` refuses an edit copy holding a `clean` without a `sources` entry,
  and the copy goes back to its role as any other refusal does. A seeded `clean` slot left
  unsourced is refused the same way.

- **#306.** **A `clean` or `patch` answer owes sources, as its mark does** (Roy, 2026-11-10,
  asked whether #301 and #304, which ruled on marks, also hold for a role's answer in a turn,
  where only a `correct` answer owed sources under #288):

  *"Yes to the return marks having evidence"*

  **What it settles.** `CleanAnswer` and `PatchAnswer` owe a `sources` entry, checked as a
  `correct` answer's are. It extends #288, which left `PatchAnswer` owing only its change.

- **#307.** **The chief copy carries the chief's reason only on a mark the chief writes** (Roy,
  2026-11-10, on `collate-flow-defects` T23, asked which reason the chief copy shows on a role's
  mark the chief adopts unchanged; offered (a) the chief's reason on every mark of the chief
  copy, adopted ones included, or (b) the chief's reason only on marks the chief writes, the
  adopted mark keeping the role's reason and the chief's reason for adopting it kept in the
  proof alone):

  *"P7 - b"*

  **What it settles.** A mark `chief_mark` synthesizes carries the disposition's reason in place
  of the generic one. A role's mark the chief adopts unchanged keeps the role's reason, and the
  chief's reason for adopting it is the one the proof's place records.

- **#308.** **A role may answer one slot more than once, and the answers compose** (Roy,
  2026-11-10, on `collate-flow-defects` T21, after objecting that refusing a second answer at a
  slot would stop a role correcting two different sentences; offered (a) several answers at one
  slot, each naming its own sentence and sources, composed against the slot's text as marks at
  one place are, refusing only answers that contradict, or (b) one answer per slot carrying one
  claim per sentence, a second answer refused):

  *"a"*

  **What it settles.** A slot takes several answers from one role. Their changes compose against
  the slot's text by the same merge `collate` uses for marks. The slot is refused, by role and
  address, only for a contradiction: two rewrites of one sentence that differ, a `clean` beside a
  rewrite, or `hold` beside `withdraw`. It supersedes T21's refusal of a second answer.

- **#309.** **Every mix of answers at one slot is a contradiction, and so is a repeat that
  differs** (Roy, 2026-11-10, asked whether #308's three named contradictions are the whole list,
  shown that a slot ends as one answer, so the code also refuses `hold` or `withdraw` beside a
  rewrite, `query` beside any other answer, and `agree` beside `stet` or `withdraw`; and
  recommended that two answers of one kind whose claims differ, such as two `query`s naming
  different shapes, be refused rather than collapsed to the first):

  *"Okay"*

  **What it settles.** At one slot, only rewrites compose and only repeats with one claim
  collapse. Any other pair of answers is refused by role and address. #308's three cases are
  examples of the rule, not its whole list.

- **#310.** **The copy chief may recast a settled place to follow the style sheet** (Roy,
  2026-11-10, on `role-rule-register` T8, shown that the chief cannot rule a place the roles
  settled, so #302's sweep could not touch most of the text; offered (a) sweep only the places the
  chief already rules, (b) let the chief recast a settled place for style alone, its reason naming
  the style-sheet entry, or (c) report the sweep's findings to the author at stage 7a):

  *"b"*

  **What it settles.** `disposition` admits a `recast` at a place the roles settled. Its reason
  names the style-sheet entry it follows. A `taken_in` at a settled place is still refused.

- **#311.** **Stage 1 records where the repo keeps code concerns** (Roy, 2026-11-10, on
  `agents-files-name-the-new-cli` T50, after an outside run on a repo that files code concerns on
  a board and forbids `TODO:` comments; offered that stage 1 records where code concerns go,
  asking the author where the repo does not say, and that a concern bound for a board is reported
  to the author at stage 7a instead of added as a comment):

  *"agree"*

  **What it settles.** The `add a TODO` answer files a `TODO:` comment only where the repo keeps
  its code concerns in comments. Where it keeps them elsewhere, the concern is reported at stage
  7a for the author to file.

- **#312.** **The interpreter task is dropped** (Roy, 2026-11-10, asked what failure
  `agents-files-name-the-new-cli` T51 -- run every stage under the interpreter `gather` ran
  under -- was filed against, since the outside run's review records none):

  *"no but it was probably <V1.0 so not a concern anymore anyways. This program barely looks
  like the one that started it"*

  **What it settles.** T51 is superseded; nothing in the current CLI is known to need it.

- **#313.** **Retire the chief copy artifact** (Roy, 2026-11-21, on
  `rebuilt-middle-final-review` T56 and T30).

  The fold checked whether it could synthesize a chief's mark for a settled
  place, even though the write end reads the proof's decided places under
  #184. Keep the master proof as the record for presentation and writing.
  The chief's ruling and reason stay on the place's disposition, and the
  reviewer's reason stays on the filed mark. This supersedes the artifact
  and its reason-copying rule in #307.

- **#314.** **Keep `stands` and treat composition acceptance as a side** (Roy,
  2026-11-21, on `rebuilt-middle-final-review` T23 and T24).

  Keep one `stands` state. The proof's decided text and disposition preserve
  the outcome without adding states. A clean reading of the original
  paragraph differs from accepting the modified text in a composition.
  Acceptance gives the reader a side and a say if that text is contested.
  A reader who has no position can defer with a query for the others to resolve.

- **#315.** **A reversal rate between runs asks nothing of the verdict table** (Roy, 2026-11-22,
  on `a-role-can-reverse-itself-between-runs` T4, shown that runs are never compared and the
  verdict table it named left with `verdicts.py`):

  *"agree close"*

  **What it settles.** T4 is moot and is superseded.

- **#316.** **The em-dash TODO is not this project's** (Roy, 2026-11-22, on
  `todo-tool-writes-em-dashes` T1, shown that the global ASCII rule already covers `TODO/` and the
  installed board tool writes none):

  *"close - should not have been part of this project at all. It violates the cross project
  contamination rule"*

  **What it settles.** The whole TODO is superseded, T2 with T1. What the vendored board script
  writes is not tracked here.

- **#317.** **A place settles on agreement across roles, not on a reversal rate** (Roy,
  2026-11-22, on `a-role-can-reverse-itself-between-runs` T3, shown that a place settles only when
  every role that read it agrees, `desk/evaluate/passes.py:223-233` under #180, and that nothing
  carries between runs under #91):

  *"close - agree"*

  **What it settles.** A measured reversal rate adds no obligation to a run.

- **#318.** **A scope declaration carries the full query payload** (Roy, 2026-11-22, on
  `a-scope-declaration-costs-as-much-as-a-finding` T3, shown that every query carries shape,
  attempted, settles and a source, under #301 and #305):

  *"close - agree"*

  **What it settles.** An `outside-my-role` query gets no lighter payload.

- **#319.** **A declared vocabulary collision reaches the reviewers through the style sheet**
  (Roy, 2026-11-22, on `the-emitted-vocabulary-can-collide-with-the-repo` T4, shown that the style
  sheet is in the stage-4 packet, `SKILL.md:228`):

  *"close - agree"*

  **What it settles.** No separate channel is needed for a declared collision.

- **#320.** **Gather's paragraph annotations are a future feature and are removed for now**
  (Roy, 2026-11-22, on `computed-and-never-read` T19, shown that the gather computes annotations
  on every paragraph, `flows/gather.py:222`, and the binder carries none of them, under
  Addressing #12 and #158):

  *"close - agree - this is a future feature expectation and can be removed for now because it may
  not be implemented the way the current code describes"*

  **What it settles.** The annotations do not reach the binder, and the step that computes them
  is deleted rather than kept for a design that may not match it. The tasks that would have
  improved them -- `name-corpus-sees-one-language` T7-T10 and `concordance-gaps-stated-twice` T6
  -- are superseded with it (Roy, the same day: *"Go ahead and supersede all of those"*).

- **#321.** **At 7a the author sees the per-place listing alongside the page diffs** (Roy,
  2026-11-22, on `7a-can-prove-the-change-by-applying-it-to-a-copy` T3 and
  `the-author-approves-blocks-and-never-sees-the-page` T10, shown that the author accepts place by
  place by address, `proof --only` under #192, and that a `git diff` shows no addresses):
  **Superseded by Process #439 and #454.**

  *"yes"*

  **What it settles.** SKILL.md stage 7a keeps both: the listing by address and one diff per
  page.

- **#322.** **The who-resolves-it category belongs to `query` alone** (Roy, 2026-11-22, on
  `shape-is-three-words` T2, shown that `Shape` exists only on `QueryMark`):

  *"yes"*

  **What it settles.** No other instruction carries a shape.

- **#323.** **A query applies to its whole place and names no sentence** (Roy, 2026-11-22, on
  `query-names-no-sentence` T1, shown that the parser refuses any extra claim key on a query):

  *"yes"*

  **What it settles.** A query carries no sentence key.

- **#324.** **What the proof setter does with an unfilled slot is moot** (Roy, 2026-11-22, on
  `7a-can-prove-the-change-by-applying-it-to-a-copy` T8, shown that collate refuses an unruled
  place through `flows/mark_errors.py` and rolls the round back under #186, so a partly filled
  copy never reaches the proof setter):

  *"yes superseded"*

  **What it settles.** T8 is superseded; the question cannot arise in a run.

- **#325.** **A source's `verbatim` must stand on its cited line** (Roy, 2026-11-22, on
  `evidence-still-names-places-by-line` T4, asked why `source_problems` accepts a `verbatim`
  within three lines of its cite, shown that nothing records a reason for the window):
  **Extended to `path@cue` citations by Process #457.**

  *"why 3 line window? it should be that line because the files should not be able to change
  between the two parts of the run"*

  and, asked whether a `verbatim` spanning two lines matches starting at the cited line:

  *"yes"*

  **What it settles.** A source cites `path:line`, and its `verbatim` starts on that line; one
  spanning several lines continues on the lines that follow. The three-line window in
  `desk/collator.py` and the prose that states it are defects. It supersedes the 2026-08-18
  `address:lines` form for sources and the line form "with the fuzz".

- **#326.** **Three of the two-lists candidates are already covered or moot** (Roy, 2026-11-22, on
  `the-two-lists-were-tuned-to-one-diff` T3, T6 and T8, shown that a met expiry condition is a
  false claim about the present under `reviewer-brief.md:345` and block-context's state rule, that
  `names-its-line` only described ownership-context's own `clean`, and that no annotation reaches a
  reviewer under #320):

  *"yes"*

  **What it settles.** No rule is added for any of the three. T1 and T2 of the same file asked
  the same kind of question -- add a check the role files already make -- and Roy, asked them,
  answered *"Is this already done? that doesn't look like a question for me"*; both are
  superseded as covered (block-context's worked-example rule; function-context's coverage check
  and absence table).

- **#327.** **An approved drop needs no spelling distinct from a JSON null** (Roy, 2026-11-22, on
  `null-is-not-a-decision` T1, shown that `--edits` is gone, only `Docket.serialize` writes a
  docket, and the one drop an agent writes is a `recast` with `prose: ""` under #299, a field that
  refuses null):

  *"yes"*

  **What it settles.** T1 is moot, and T3, which waited on it, goes with it.

- **#328.** **`referrers` stays a name matcher** (Roy, 2026-11-22, on
  `reference-only-misses-the-documentation` T3, shown that `concordance/referrers.py:24-45`
  matches names only):

  *"yes"*

- **#329.** **The collator certifies sources; a skipped place goes back to its role** (Roy,
  2026-11-22, on `front-half-undetermined` T6, left open in #272, shown that the collator checks
  sources only and that a place a reviewer skipped goes back to that role while the round rolls
  back, `flows/mark_errors.py` under #186):

  *"yes"*

- **#330.** **A role reads every place it is handed; no starting series is owed** (Roy,
  2026-11-22, on `role-rule-register` T4, which asked where function-context and module-context
  start now the a-series has landed):

  *"why would we give them a reading order? they need to look at all of the places. I am not
  certain why it would matter where they start."*

  **What it settles.** T4 is superseded. The role files name no starting series, and none is
  added.

- **#331.** **A placement decision already has its second readers** (Roy, 2026-11-22, on
  `the-strongest-precedence-has-the-weakest-support` T1, shown that the copy chief reads both ends
  before ruling, `SKILL.md:349-354`, each end is re-read, `:391-393`, and the three 4c roles and
  the author then read it):

  *"yes"*

- **#332.** **`taken_in` is the copy chief's stet; no stet ruling is added** (Roy, 2026-11-22, on
  `no-mark-for-let-it-stand` T19, shown that #9 defines the chief's `stet` as pointing at what
  stands -- the original or one role's mark -- and that `taken_in` already points at a side or the
  original; offered (a) `taken_in` is the chief's stet and nothing is added, (b) rename
  `taken_in`'s original case to `stet`, or (c) add `stet` as a third chief ruling):

  *"a"*

  **What it settles.** The chief's rulings stay `taken_in` and `recast`. The prose that calls
  the chief's stet open or deferred is corrected to say `taken_in` carries it. A reader's `stet`
  answer to a placement, under #195, is a separate use of the word and stands.

- **#333.** **The claim sense keeps `settle`; a place is `decided`** (Roy, 2026-11-22, on
  `settle-carries-two-meanings` T1, shown that both senses are now contracts -- the `settles`
  claim key and `mark --settles`, and the place's `Settled`, `state.SETTLED` and
  `settled_<stage>.json` -- and that #184 already says "decided places"):

  *"agree with you - claim settled, place decided"*

  **What it settles.** The place sense is renamed to `decided`; the `settles` key and
  `mark --settles` stay, so T7 of that file is moot.

- **#334.** **A role may use CodeGraph to find a destination or an anchor** (Roy, 2026-11-22, on
  `stage-1-is-re-derived-every-run` T4, restated: the anchor is seeded by the gather, so the
  question is whether a role may use `codegraph_explore` to choose a `move` destination or an
  `add` anchor, still reading the target code before it files):

  *"agree"*

- **#335.** **The marketplace fix is to the docs** (Roy, 2026-11-22, on `marketplace-resolves-live`
  T4, shown that `plugins/` now changes only at release, so an install between releases reads the
  last release):

  *"yes - the docs fix is enough"*

  **What it settles.** cut-a-release says the local marketplace copies `plugins/` as it stands
  at update time, and its "reads committed state" claim is corrected.

- **#336.** **Roles keep writing markers and indentation for `add`, `move` and `recast`** (Roy,
  2026-11-22, on `strip-and-fill-the-markers` T9, shown that `mark` now builds the change for
  `correct`, `patch` and `drop`, leaving those three as the only places an agent writes them):

  *"keep as written"*

  **What it settles.** Vocabulary #27 and Addressing #27 stand. The tool does not strip and fill;
  that file's build tasks are superseded and its T1 measurement stays open as what would reopen
  the question. `an-alteration-carries-its-own-indentation` is the side that holds, and its
  tasks proceed.

- **#337.** **Sources get no typed absence or count kinds** (Roy, 2026-11-22, on
  `two-live-runs-proposed-fifteen-changes` T5, restated against `desk/proof/source.py`'s `cite`,
  `verbatim` and `ran`, with nothing re-running `ran`):

  *"no"*

  **What it settles.** An absence stays a cite of where the role looked, with prose, and `ran`
  holding the command.

- **#338.** **The machine context's query stance is superseded until the role exists** (Roy,
  2026-11-22, on `a-machine-context-raises-query-and-clean` T7, shown that its premise no longer
  matches the fold and that no machine role is built):

  *"supersede"*

- **#339.** **A role's name index waits on the annotations feature** (Roy, 2026-11-22, on
  `index-and-glossary-for-roles` T1, shown that the glossary half is handed and the rest is the
  annotations #320 removed):

  *"yes supersede until the annotations feature becomes relavant"*

- **#340.** **What a document's reviewer marks waits on the document chain** (Roy, 2026-11-22, on
  `a-prose-file-has-no-blocks` T1 and T3):

  *"stays open - needs the document chaing"*

- **#341.** **Two decision tasks become plain work** (Roy, 2026-11-22, on
  `correcting-one-copy-strands-the-reference-copy` T8, whose rule now sits at `SKILL.md:564`, and
  `the-shipped-python-does-not-pass-its-own-review` T9, which waits on T13's count):

  *"turn back to a plain task open"*, and for the second: *"turn back to a plain task - but the
  system has gone through the current comment-review several times and so this may be an
  never-ending thing"*

- **#342.** **The other document-chain questions wait with #340** (Roy, 2026-11-22, on
  `a-prose-file-has-no-blocks` T4, `correcting-one-copy-strands-the-reference-copy` T1-T3 and
  `reference-only-misses-the-documentation` T1, each of which needs the document chain built):

  *"yes keep open"*

- **#343.** **Stage 1 probes for CodeGraph beside the language servers** (Roy, 2026-11-22, on
  `stage-1-is-re-derived-every-run` T3, offered (a) probe both the tool in the session and a
  `.codegraph/` index in the repo and record the result in the packet beside `LANGUAGE SERVERS`,
  (b) no probe, or (c) fold it into the 0.2.7 decision on what a role receives):

  *"a) yes"*

- **#344.** **CodeGraph's "no caller" is a lead, confirmed by grep before it is filed** (Roy,
  2026-11-22, on `stage-1-is-re-derived-every-run` T5, shown a measured false negative -- a
  dataclass used only as a type annotation read as dead -- and offered (a) a lead confirmed by
  grep, (b) evidence on its own, or (c) not sanctioned):

  *"a"*

- **#345.** **The machine context is superseded whole** (Roy, 2026-11-22, on
  `a-machine-context-raises-query-and-clean`, shown that its "machine" is a script-run reviewer
  context that would turn the concordance's annotation notes into queries -- the feature #320
  removed -- and unrelated to the `machine/` package):

  *"yes"*

  **What it settles.** Every open task in that TODO, T8's naming question included, is
  superseded under #320 and #338.

- **#346.** **The three query shapes take the trade's words** (Roy, 2026-11-22, on
  `the-fields-do-not-say-a-mark-may-cite-across` T6, offered (a) keep the current names, (b) his
  2026-08-27 candidates, or (c) rename only `outside-my-role`):

  *"b looks better"*

  **What it settles.** `human-review-necessary` becomes `author-query`, `unable-to-determine`
  becomes `unverified`, and `outside-my-role` becomes `outside-my-remit`. The categories of #33
  are unchanged.

- **#347.** **The query kind keeps `shape`; a mark's structure is its `contract`** (Roy,
  2026-11-22, on `shape-is-three-words` T1, shown that `shape` names the query kind, the mark's
  structure and a classifier column, and that two commands taking `--shape` in different senses
  overlap, which `docs/vocabulary.md:550` forbids):

  *"a"*

  **What it settles.** `claim.shape` and `mark --shape` stay. The structure sense becomes
  `contract`, matching `check --contract`: `distribute --shape`, `docs/the-mark.md`'s title and
  `tests/gates/test_mark_shape.py`. The classifier column becomes `form`. That file's T3 and T8,
  which assumed the query word would change, are moot.

- **#348.** **Whether the term list grows, and whether stage 1 looks for collisions, waits with
  the concordance** (Roy, 2026-11-22, on `no-stage-agrees-the-terms` T2 and
  `the-emitted-vocabulary-can-collide-with-the-repo` T1):

  *"Part of the annotations and concordance piece. It is still open and outside of current
  process"*

- **#349.** **The agent-facing commands are the twelve a stage runs, and `carry` is deleted**
  (Roy, 2026-11-22, on `task-agent-vocabulary-home` T4, shown that the agent files invoke 12 of
  the 15 commands and never `carry`, `compositor` or `taken_in`, and that `flows.carry` has no
  caller but its own command; offered (a) the 12, with the other three named dev-only, (b) all
  15, or (c) (a) plus deleting `carry`):

  *"c)"*

  **What it settles.** The gate names `compositor` and `taken_in` as dev-only. `carry`, the
  command and `flows.carry`, is deleted under #278.

- **#350.** **No stage agrees this project's terms on another project** (Roy, 2026-11-22, on
  `no-stage-agrees-the-terms` T1, shown that all nine measured cases are this project's own words
  while the remedy proposed is a shipped stage run on the reviewed project):

  *"supersede since it seems to be talking about this projects words and nothing about this
  projects words needs to be agreed upon by agents reviewing another project"*

  **What it settles.** The whole TODO is superseded, T2 included, so #348's hold covers only
  `the-emitted-vocabulary-can-collide-with-the-repo` T1. This project's own words stay with
  `vocabulary.toml` and its gates.

- **#351.** **The reviewers keep Read, Grep, Glob, Bash, Write, Edit and LSP** (Roy, 2026-11-22,
  on `the-read-only-contract-is-enforced-by-nothing` T4, shown that the brief requires Bash, LSP,
  Write for multi-line values and the answers file, and Write or Edit on a freeform copy under
  #270; offered (a) keep those and drop the rest, (b) read-only tools with writes routed through
  commands, or (c) no restriction and a wider sha check; the recommendation was (a), with (c)'s
  wider sha check filed separately because Bash can write either way):

  *"take your lean"*

  **What it settles.** The `tools:` lists name those seven. The tasks that would drop Write and
  Edit, or gate against any write tool, are superseded. The sha check is widened to every file
  the run gathered or handed as reference.

- **#352.** **Two 4c moves to different destinations go to the chief, with no tie-break** (Roy,
  2026-11-22, on `stage-4b-is-undefined` T7, shown that `SKILL.md:366-367` hands the case to
  ownership-context, which runs only at 4a; offered (a) delete the tie-break, (b) rank the 4c
  roles, or (c) admit no `move` at 4c):

  *"a"*

  **What it settles.** The tie-break sentence is deleted; the chief rules each placement as any
  contested move. Whether anything refuses taking in two moves from one origin is measured first.

- **#353.** **A flow reports a refusal by returning its reasons** (Roy, 2026-11-22, on
  `one-obvious-way` T21, shown that flows raise, return reasons and emit events, and that #281
  wants one way per job; offered (a) every flow returns `(result, reasons)`, (b) every flow raises
  one refusal carrying its reasons, or (c) every flow emits events):

  *"a"*

  **What it settles.** Flows return `(result, reasons)`, and commands turn reasons into the exit
  code and the printout. The bus keeps events as its report of a multi-step fold.

- **#354.** **The dead-code sweep stops skipping `_private` names** (Roy, 2026-11-22, on
  `dead-sweep-skips-private` T3, shown that `scripts/dead_sweep.py:217` skips them as "ruff's to
  see" while ruff does not report unused module-level names):

  *"yes it should stop skipping private names. How much dead code can be hidden by that -
  crayze"*

  **What it settles.** The skip goes; `_x_` hook names such as `_generate_next_value_` are
  exempt.

- **#355.** **No coverage floor gates the build** (Roy, 2026-11-22, on `coverage-is-not-measured`
  T5, shown that `pyproject.toml:67` records coverage as "a deletion instrument here, not a
  score"; offered (a) no gate, (b) a no-drop floor after the deletion pass, or (c) per-module
  floors):

  *"a"*

- **#356.** **block-context checks a bound no line enforces on its own terms** (Roy, 2026-11-22,
  on `role-rule-register` T1, shown that `comment-review-block-context.md:58-62` checks a bound
  only against its enforcing line, with one measured instance of a bound false by arithmetic):

  *"yes"*

  **What it settles.** One sentence under `comment-review-block-context.md:58`: a bound with no
  enforcing line is checked for its units, whole numbers and sign.

- **#357.** **A module announcing more than one subject is raised as a code concern** (Roy,
  2026-11-22, on `role-rule-register` T2, shown that module-context names no action for the three
  signs and that the measured failure widened the docstring):

  *"raise the split as a code concern - they have been pretty good at doing this alread on a
  couple of projects - making it explicit will be helpful"*

  **What it settles.** module-context raises the split as a #199 code concern and does not widen
  the docstring, as `comment-review-function-context.md:24-28` does for a function.
  `a-role-with-no-code-out-damages-the-prose` T9 and T13-T15 carry it.

- **#358.** **A count standing for its items, or a passive that hides the actor, is a `patch`**
  (Roy, 2026-11-22, on `role-rule-register` T6, the wording #214 left to the register, offered as
  one sentence for both module-context and function-context: "A count standing in for the things
  it counts, or a passive that drops or delays the actor, is a `patch`: name the things, and the
  actor first."):

  *"okay"*

- **#359.** **`claude plugin eval` runs a test case** (Roy, 2026-11-22, on
  `the-harness-cannot-run-the-system-it-grades` T15, offered (a) a script in this repo,
  (b) `skill-creator`, or (c) `claude plugin eval`, conditional on a case grading from the diff
  with a non-model grader and the suite staying out of `plugins/`, with (a) if either fails):

  *"c"*

  **What it settles.** The two conditions are checked before the runner is built. T18, which
  named `skill-creator`, is reissued for `claude plugin eval`.

- **#360.** **The held 0.2.3 records are not migrated** (Roy, 2026-11-22, on
  `held-runs-need-a-one-off-migration` T1 and T2, shown that the records in
  `evidence/cycle-0.2.3/records/` use the deleted `record.py` format and nothing reads them):

  *"drop it"*

- **#361.** **The code's-contribution experiment is superseded** (Roy, 2026-11-22, on
  `isolate-the-codes-contribution` T3-T6, shown that arm B's v0.2.3 agents drive six commands that
  no longer exist and that no grader ran yet):

  *"supersede"*

- **#362.** **A Rust doc's anchor on its attribute line names the fn** (Roy, 2026-11-22, on
  `lexer-and-language-findings` T74, shown that the doc now reads at `a1`, that a decorated draft
  proves and a renamed fn fails, and that #238 and #285 make the attribute the first line of the
  annotated unit):

  *"yes, supersede"*

- **#363.** **Cross-role composition is covered by the smoke scripts, not by new tests** (Roy,
  2026-11-22, on `nothing-runs-the-whole-chain` T7, offered a reissue as one cross-role test per
  composing pair):

  *"I think we have the smoke scripts that cover this and while not tests they do a better job
  and I don't want them to be tests"*

  **What it settles.** T7 is superseded, and `scripts/smoke_middle.ps1` is where cross-role
  composition is exercised.

- **#364.** **The 2026-09-06 four-copy comparison is superseded** (Roy, 2026-11-22, on
  `reviewer-prose-is-rules-not-guidance` T4, shown that the run's copies are gone):

  *"supersede"*

- **#365.** **The seven unrecorded mutants are superseded** (Roy, 2026-11-22, on
  `galley-and-compositor-write-path` T68, shown that only their labels were recorded and the code
  they targeted was rewritten):

  *"supersede"*

- **#366.** **Test comments stop citing TODO files as each test file is touched** (Roy,
  2026-11-22, shown 15 TODO paths in 12 test files' comments, most now under `TODO/completed/`, and
  offered (a) leave them or (b) strip the citations as each file is touched):

  *"b"*

  **What it settles.** A change to a test file removes the TODO citations in its comments; no
  sweep is filed, and no citation is repointed.

- **#367.** **What a later stage reads is assembled by the skill** (Roy, 2026-11-22, on
  `galley-and-compositor-write-path` T45, shown that SKILL.md builds `root4c` and `binder4c` at
  `--revise 1` since `57a45615`, per #118):

  *"okay"*

- **#368.** **Collate's listing is the human-question list** (Roy, 2026-11-22, on
  `2026-10-13-human-question-list` T1, shown that collate lists every question from every edit
  copy and exits 5):

  *"finish"*

- **#369.** **The CRLF quote gap goes with the exact-line rewrite; the cache keeps its path key;
  stage 6 needs no move test** (Roy, 2026-11-22, on `collator-defects` T4, T6, T7 and T8 and
  `compact-can-buy-lines-with-width` T3, shown that #325 replaces the window, that every cache is
  built in one call over one root, and that stage 6 admits no `move`):

  *"go with recommended action"*, *"agree supersede"*, *"agree supersede"*

  **What it settles.** `collator-defects` T50 carries the CRLF case; T4, T6, T7, T8 and
  `compact-can-buy-lines-with-width` T3 are superseded.

- **#370.** **Reading the raw wire is no exception to asking the row** (Roy, 2026-11-22, on
  `six-mutations-survive-the-suite` T9, shown that `desk/proof/master_proof.py:367` compares
  `mark.get("instruction") == "move"` on unparsed JSON to find a move's `to`; offered (a) it is a
  violation, and the table says which claim keys hold an address, or (b) unparsed reads are
  exempt from the gate):

  *"a"*

  **What it settles.** `master_proof.py:367` asks the instruction table which claim keys carry an
  address, and the gate takes no exception for it.

- **#371.** **An old all-caps word changes when its file is next edited, not its line** (Roy,
  2026-11-22, on code-review finding M106, all-caps prose on lines edited after the rule, offered a
  rejection as a sweep because the rule changes text "when it is next edited"):

  *"should change to 'when the file is next edited'-agents have been too good at avoiding the
  comments to avoid the edits"*

  **What it settles.** `CLAUDE.md`'s all-caps rule reads "when the file is next edited". An edit
  anywhere in a file brings its prose onto the rule; no sweep is filed.

- **#372.** **Dated history in shipped prose is cleared the same way** (Roy, 2026-11-22, on
  code-review finding M105, dated and attributed rulings in shipped comments across five
  packages, offered (a) a sweep filed per package or (b) a fix as each file is touched):

  *"yes like M106"*

  **What it settles.** No sweep is filed. A file brought under edit has its shipped prose
  restated as what the code does now.

- **#373.** **The code review's improvements are triaged** (Roy, 2026-11-22, on the 32
  improvement findings of the merged review, offered in six groups):

  *"A yes / B yes / C yes / ... D - remaining yes on the todo / E - yes one repair commit /
  F - reject"*

  **What it settles.** The false comments (M109, M110, M113, M114, M116, M117, M127, M131, M134),
  the two tests that cannot fail (M107, M119) and the three small fixes (M111, M115, M123) are
  repaired, the agents-lane prose in its own commit. The callerless code (M118, M120, M121,
  M122) is filed for deletion, and the plugin vocabulary sites (M126, M128-M130, M132, M133) as
  one task. M108, M112, M124, M125, M135 and M136 are rejected.

- **#374.** **The condenser marks only the places it was dealt; the CLI does not refuse others**
  (Roy, 2026-11-22, on code-review finding M98, a stage-6 mark at an undealt place settling
  unreviewed; offered (a) refuse it at stage 6 or (b) tell the role in `compact.md`):

  *"b because it is there to shrink the comments which is what it is supposed to do"*

- **#375.** **A copy that fails its second return stops the run** (Roy, 2026-11-22, on M99,
  `SKILL.md:250`'s "fold without it", which collate refuses; offered (a) relaunch the dispatch,
  (b) collate accepts a dispatch recorded unanswered, or (c) stop and report the role):

  *"c"*

  **What it settles.** The task agent stops the stage and reports the role; no fold runs short.

- **#376.** **An add to an empty file ends with a line break** (Roy, 2026-11-22, on M100):

  *"a else it might be considered matter on the return and while it doesn't immediately matter
  because it can be moved it is an annoyance"*

  **What it settles.** The compositor ends the last line it sets in an empty file; the three
  tests that pin the unterminated output change with it.

- **#377.** **`machine` may import the exception tuples** (Roy, 2026-11-22, on M101,
  `machine/repo.py:27` importing `exceptions` against the area table; offered (a) amend the table
  or (b) move what machine needs into machine):

  *"a because we want the exceptions machinery to be specified once and be consistent"*

  **What it settles.** The area table's machine row admits `exceptions`, in wording Roy approves
  separately, and `tests/test_areas.py` checks what machine imports.

- **#378.** **Doctest code is not protected by the proof** (Roy, 2026-11-22, on M102, offered
  (a) protect it in the proof, (b) record a doctest runner at stage 1, or (c) defer):

  *"c - and it doesn't matter."*

- **#379.** **The work markers stay the five the reader names** (Roy, 2026-11-22, on M103, the
  hardcoded markers in `reading/python/paragraph.py:29` against `compact.md`'s "markers the repo
  exempts"; offered (a) pass the style sheet's markers into the count or (b) keep the five per
  #223 and correct `compact.md`):

  *"b - would become very difficult to have undetermined characters"*

  **What it settles.** `compact.md` names exactly the five markers the count exempts.

- **#380.** **What serializes must deserialize, or must not serialize** (Roy, 2026-11-22, on
  code-review finding M104, `proof --to-docket` writing `{"pages": []}` for a stage that settled
  nothing and `--from-docket` refusing it, shown that no stage of the skill runs that split):

  *"No it should have a todo to make it work. I doubt it ever gets used but it should load if
  that is the expected output. A valid serialize() should be deserialize-able or it shouldn't be
  able to be serialized"*

  **What it settles.** An empty docket is the expected output of a stage that settled nothing
  (#52), so the reader accepts it. A docket page the reader would refuse, such as one whose sha
  the desk folded to empty, is refused at serialize instead. `containers-and-verification-are-
  unwired` T29, which held both halves, is split into those two tasks.

- **#381.** **The proof stage runs the project's doctests where it has them** (Roy, 2026-11-22,
  asked whether his aside on #378, "Maybe we tell the agents to run a doctest if available during
  the proof stage", should become a task):

  *"Yes"*

  **What it settles.** #378 stands: the code proof does not protect doctest code. The agents are
  told to run the project's doctests at the proof stage when the project has them.

- **#382.** **A module that no longer collates is named for what it does** (Roy, 2026-11-23, on
  `collator-defects` T55, raised by the comment-review run's module-context role:
  `desk/collator.py` holds the source verification of one copy and its docstring disowns
  collation):

  *"yes if it no longer does collation name it for what it does, but also figure out what is
  doint the collation now and determine if that is in the wrong place"*

  **What it settles.** `desk/collator.py` is renamed for the verification it does. Separately,
  the code that collates now is found, and whether it sits in the right place is determined.

- **#383.** **Commands invoke flows; flows chain flows** (Roy, 2026-11-23, on `one-obvious-way`
  T32: commands reading and writing their own files outside `flows.proof_io`; offered move the
  I/O into flows, or restate the commands fence):

  *"Move the file-io to the flows commands invoke flows, flows chain flows"*

  **What it settles.** A command's file reads and writes move into the flows it invokes. A
  command calls flows, and a flow may call other flows; the commands fence stands as written.

- **#384.** **Where the flow helpers belong is its own question** (Roy, 2026-11-23, on
  `only-a-flow-reaches-the-machine` T12: about ten `flows/` modules decide no order and sit there
  because `flows` is the one area that may import `machine`):

  *"create a todo for determining where the flow helpers should go. Do they fit current packages
  better or does a new package need to be created"*

  **What it settles.** Nothing moves yet. A TODO determines, for each flow helper, whether an
  existing package fits it better or a new package is needed.

- **#385.** **A change only its proposer read goes to the copy chief** (Roy, 2026-11-23, on the
  broken review's part 4A, `settlement-depends-on-who-filed`; offered supersede #180's "a lone
  proposal at a place no other role read stands" or keep it):

  *"Supersede (Recommended)"*

  **What it settles.** #180's lone-proposal clause is superseded: a change no role but its
  proposer read is put to the copy chief, and no turn is run for it. A changed place is carried
  as composed and a move stays open, owed to no role, until the chief rules.

- **#386.** **An add beside only deferring queries goes to the chief too** (Roy, 2026-11-23, on
  part 4A; offered supersede #121 or keep it):

  *"Supersede (Recommended)"*

  **What it settles.** #121 is superseded: such an add is a change only its proposer read, under
  #385.

- **#387.** **Stage 6's condensations go to the chief under the same rule** (Roy, 2026-11-23, on
  part 4A; offered the same rule or a stage-6 exemption):

  *"Yes, same rule (Recommended)"*

  **What it settles.** No stage-specific branch: a compaction patch only its proposer read goes
  to the chief like any other.

- **#388.** **The chief's placement ruling is the second party at both ends of a lone move** (Roy,
  2026-11-23, on part 4A, reading #195 item 2 and #331; offered one ruling or a ruling per end):

  *"Confirm, one ruling (Recommended)"*

  **What it settles.** Taking a lone mover's move in counts as the chief's say at both ends,
  wherever an end's text is exactly what the move sets there. A patch the mover added at an end
  still goes to the chief. A move is not split by end rulings (#283).

- **#389.** **Edits on adjacent lines compose** (Roy, 2026-11-23, on part 4B; T36's
  `test_fill.py` fixture and `test_differences.py::test_two_edits_on_adjacent_lines_still_refuse`
  expect opposite results on one shape; offered either):

  *"They compose (Recommended)"*

  **What it settles.** The line-adjacency rule is retired; the refusing test flips.

- **#390.** **Two edits clash only where their changed words overlap** (Roy, 2026-11-23, on part
  4B; offered overlapping words or same sentence):

  *"Overlapping words (Recommended)"*

  **What it settles.** One merge rule reads only the texts and refuses only overlapping changed
  spans, whoever filed them. #179's "same sentence", #196's "same line" and
  `reviewer-brief.md:187-188` are restated to match.

- **#391.** **An insert clashes only with the edit it falls inside** (Roy, 2026-11-23, on part
  4B; offered retire the line-block insert rule or keep it):

  *"Retire it (Recommended)"*

  **What it settles.** `test_a_line_added_inside_another_sides_rewrite_refuses` flips; an insert's
  outcome no longer depends on how edits are split between roles.

- **#392.** **A clash keeps its two remedies** (Roy, 2026-11-23, on part 4B; offered keep the
  remedies or unify them):

  *"Yes, keep the remedies (Recommended)"*

  **What it settles.** One role's clash is refused back to it; two roles' clash is escalated.
  Whether edits compose, and the text they compose to, is one rule.

- **#393.** **`stet`, `taken_in` and `decided` each keep one meaning** (Roy, 2026-11-23, on part
  4C; offered superseding Process #87's program-set stet, Process #9's "a role cannot emit a
  stet" and Vocabulary #12's compositor sense of "taken in"):

  *"Supersede all three (Recommended)"*

  **What it settles.** A place no ruling touched is `decided` (#333); `stet` is a reader refusing
  a move (#195, #332); `taken_in` is the chief's ruling only.

- **#394.** **CLAUDE.md's stet paragraph is replaced** (Roy, 2026-11-23, on part 4C; shown the
  exact wording for `CLAUDE.md:476-481`):

  *"Approve (Recommended)"*

- **#395.** **The tree-diff command is renamed `compare`** (Roy, 2026-11-23, on part 4C; offered
  rename, delete, or keep `taken_in`):

  *"Rename to `compare` (Recommended)"*

  **What it settles.** #349's command stays, under a name that no longer collides with the
  chief's ruling.

- **#396.** **"Original" means the stage's base** (Roy, 2026-11-23, on part 4C's console line and
  the broken review's run-record design, which wanted run-start text only):

  *"The stage's base (Recommended)"*

  **What it settles.** `original` names the text a stage read, as `taken_in original` restores
  today. Run-start text needs its own word when the run record is designed.

- **#397.** **Every entry point runs the checks its inputs allow** (Roy, 2026-11-23, on the broken
  review's part 2a, `fold-admission-has-no-owner`; offered `mark` and `proof --copy` gaining the
  checks collate runs on inputs they hold -- source verification, address resolution, admits,
  destination snapshots -- or keeping drafts lighter):

  *"Yes (Recommended)"*

  **What it settles.** One admission runs at `collate`, `check`, `mark` and `proof --copy`; each
  check runs wherever its input is given, so a bad cite is refused when the mark is filed.

- **#398.** **A refusal beside a pending human question exits 1** (Roy, 2026-11-23, on part 2a;
  the trial fold runs while human questions stand; offered exit 1 listing both, or exit 5 first):

  *"Yes, exit 1 (Recommended)"*

  **What it settles.** `collate` reports a refusal and the pending questions together and exits
  1, as `check` already does for the same copy.

- **#399.** **The page-identity value is an `Imprint`; the admission result is an `Admission`**
  (Roy, 2026-11-23, on parts 2c and 2a; offered Imprint/Admission, Gathered/Admitted or
  PageIdentity/Admission):

  *"Imprint / Admission (Recommended)"*

- **#400.** **The `reading` field stays for now** (Roy, 2026-11-23, on part 2c; after #239 and
  #280 a reading context is its language and reader; offered keep it or remove it from every
  artifact):

  *"Keep it for now (Recommended)"*

  **What it settles.** No format change in this work; the identity table still checks the field
  once per load. Removing it is a later, separate decision.

- **#401.** **A page identity that cannot be admitted exits 2 everywhere** (Roy, 2026-11-23, on
  the Imprint table changing `turn`, `disposition` and `check` from 2 to 1 for a saved reading
  that no longer matches the installed reader, or a copy's sha or reading that disagrees with its
  binder, while `collate` already gave 1; offered 2 everywhere, 1 everywhere, or the old codes):

  *"2 everywhere (Recommended)"*

  **What it settles.** `check`, `collate`, `turn` and `disposition` exit 2 for an identity
  refusal: an input that cannot be read is regathered or the invocation corrected, never sent to
  a role to withdraw a mark.

- **#402.** **Commands assemble every stage tree** (Roy, 2026-11-23, on the broken review's
  problem 1, `no-component-owns-the-run`; offered commands assembling each stage's tree from a
  run record, or the task agent keeping the hand steps checked by a record):

  *"Commands assemble (Recommended)"*

  **What it settles.** Supersedes #367 and #295's *"Agent assembles root"* answer. `stage open`
  builds a stage's tree from the run-start snapshot and each earlier closed proof, set through
  `revise.pull`. #117, #118 and #295's order stand.

- **#403.** **A stage root is recorded relative to the jacket** (Roy, 2026-11-23, on problem 1;
  #164 forbids a home path in an artifact and itself listed this form; offered relative to the
  jacket file, or relative to the working directory as today):

  *"Relative to the jacket (Recommended)"*

- **#404.** **The run record is the `jacket`; its verbs are `stage open` and `stage close`**
  (Roy, 2026-11-23, on problem 1; a job jacket holds every proof of one job, and `job ticket`
  collides with the docket):

  *"jacket, stage open/close (Recommended)"*

  **What it settles.** The revise number leaves the vocabulary with `--revise`.

- **#405.** **Partial approval replays under the strict page-sha refusal** (Roy, 2026-11-23, on
  problem 1; declining an earlier stage's change on a page a later stage also changed; offered per
  page with the existing refusal, or per place with a base text on each alteration):
  **Superseded by Process #453.**

  *"Per page, strict (Recommended)"*

  **What it settles.** No new docket field. Declining a stage's change on a page declines every
  later stage's places on that page, by a refusal that names them. Revisited when real runs show
  the refusal turning selections away.

- **#406.** **A dispatch that never returned has its own exit code** (Roy, 2026-11-23, on
  problem 1's part 2b; exit 1 sends lines to roles and a missing copy has none; offered its own
  code or a line form under exit 1):

  *"Its own exit code (Recommended)"*

  **What it settles.** `collate --jacket` refuses a stage whose returned copies fall short of its
  dispatched ones with a new code, whose SKILL.md row says to relaunch that dispatch with its
  packet.

- **#407.** **`Stage.carries` is deleted; carrying stays a question** (Roy, 2026-11-23, on
  problem 1, shown that the field is parsed and refused when non-empty, that nothing builds or
  carries anything, and that #50's measurement is blocked by
  `the-harness-cannot-run-the-system-it-grades`; first asked *"What makes #50 worth keeping if it
  isn't used?"*, then offered deleting the field and keeping the question, or keeping the field):

  *"Delete the field, keep the question (Recommended)"*

  **What it settles.** Supersedes #50's build of `carries`. Whether later roles answer better when
  they see earlier proposals undecided is a task on
  `the-harness-cannot-run-the-system-it-grades`; the jacket is designed without the field.

- **#408.** **`Kind.ENRICHING` is deleted** (Roy, 2026-11-23, on problem 1; restored 2026-08-28
  and still with no producer; offered keeping it for `stage open` to branch on, or deleting it):

  *"Delete it"*

  **What it settles.** Supersedes the 2026-08-28 restore. `pulls_revise` loses its one branch.

- **#409.** **Run-start text is the `manuscript`** (Roy, 2026-11-23, on problem 1, completing
  #396, which left run-start text needing its own word once the run record was designed; offered
  `manuscript`, `as received` or `start`):

  *"manuscript (Recommended)"*

  **What it settles.** The jacket's run-start snapshot is the manuscript; `original` stays the
  text a stage read.

- **#410.** **An open stage can be reopened** (Roy, 2026-11-23, on the jacket's SKILL.md
  rewrite: collate's exit 2 for a page identity that will not admit used to be answered by a
  regather, and an opened stage cannot be gathered again; offered stopping the run and reporting,
  or a way to reopen a stage): **Extended to closed stages by Process #447.**

  *"Add a way to reopen a stage"*

  **What it settles.** A stage that has opened and not closed can be discarded -- its root, binder
  and copies -- and opened again under the installed reader; SKILL.md's exit-2 row reopens the
  stage and relaunches its dispatches.

- **#411.** **`check` does not police a role's freeform files** (Roy, 2026-11-24, on
  freeform-rules-have-no-source T3, offered before the next beta: `check` exits 0 for a role that
  left its freeform file unread):

  *"no can do. Explicity excluded - the agents are expected to know how to modify files. There is
  a signficant question on whether or not all of this machinery is actually necessary given that
  agents are very capable of modifying files on their own and not messing them up. This session
  has modified many files without all of the checks just fine do you expect the other agents to
  be bad?"*

  **What it settles.** No check is added for a freeform file a role did not read.

- **#412.** **`f` places are not handed to a role, by design** (Roy, 2026-11-24, on
  brief-says-three-series T14, which proposed counting `f` places in `handed` and the coverage
  checks):

  *"Yes that is intended. It isn't there for them to be reviewed. That was the definition of
  matter - license agreements and other things that are not up for agent review at the beginning
  and ending of a file"*

  **What it settles.** `handed` and coverage leave the file's own matter out; an `f` place is not
  a review gap.

- **#413.** **A mark's claim serves the agents; the code does not check it against the change**
  (Roy, 2026-11-24, on a-mark-states-its-edit-three-times T1-T2: the reviewer brief says `claim`
  and `change` are checked against each other, and nothing in the code does):

  *"It is meant to be used by the agents to determine what is correct. If an agent is malicious
  there is nothing that is going to stop them. They can just overwrite things anyways"*

  **What it settles.** No code check of `claim` against `change` is added; the claim is how an
  agent states and checks its own edit.

- **#414.** **The write gate is not weaker than the proof** (Roy, 2026-11-24, on
  lexical-code-identity T22: stage 7b's `prove_unchanged` runs without the `documented` check
  stage 7a's proof runs; asked whether that is intended):

  *"no it should not be less strict"*

  **What it settles.** Stage 7b's `prove_unchanged` runs every check stage 7a's proof runs,
  `documented` included.

- **#415.** **`proof` records the approved docstrings for `prove_unchanged`** (Roy, 2026-11-24,
  on lexical-code-identity T23, implementing #414; offered `proof` recording the approved set
  beside its drafts, 7b relying on `proof`'s own proof, or `prove_unchanged` replaying the
  jacket):

  *"proof records it (Recommended)"*

  **What it settles.** `proof` writes, beside its drafts, the declarations whose docstrings it
  was approved to change; `prove_unchanged` reads that record and lets only those differ.

- **#416.** **A condensation is named by its stage at 7a** (Roy, 2026-11-24, on
  compact-can-buy-lines-with-width T11; offered SKILL.md 7a presenting stage 6's places as
  condensations, or a fifth role in the closed role set):

  *"7a names stage 6 (Recommended)"*

  **What it settles.** The role set stays at four; 7a presents stage 6's places as
  condensations, not as block-context findings.

- **#417.** **The record #415 names is the `imprimatur`** (Roy, 2026-11-24, on the name of the
  list `proof` writes beside its drafts of the docstrings each page was approved to add or
  remove; offered `imprimatur`, `approved` or `passed for press`):

  *"imprimatur (Recommended)"*

  **What it settles.** `<out>/imprimatur.json`, read by `prove_unchanged --imprimatur`.

- **#418.** **`differences.diff3` is deleted, not wired in** (Roy, 2026-11-24, on the three-way
  conflict view that nothing outside the tests calls; offered deleting it, wiring it in as the
  default text for reviewer escalations, or leaving both for later):

  *"Delete it (Recommended)"*

  **What it settles.** `diff3` and its helpers are removed; a-conflict-has-no-rendering T5,
  which proposed the wiring, is superseded.

- **#419.** **Stage 6 keeps the file's width and reports `clean` when the cap and the width
  conflict** (Roy, 2026-11-24, on what the condenser does when a paragraph cannot meet the line
  cap at the file's usual width without losing a necessary sentence; offered keeping the width
  and reporting `clean`, asking the author, or leaving it open):

  *"Keep width, report clean (Recommended)"*

  **What it settles.** The condenser never widens lines to meet the cap. It files `clean`,
  naming what holds the paragraph over the cap; `compact.md` states the case.

- **#420.** **The 7a list of lost sentences matches normalized sentences across the tree as
  written** (Roy, 2026-11-24, on how dropped-history-has-no-home T4 decides that a removed
  sentence survives nowhere; offered normalized sentences, exact lines, only the history home,
  or deferring):

  *"Normalized sentences (Recommended)"*

  **What it settles.** Comment markers are stripped and wrapped lines joined, and the text is
  split on sentence ends. A removed sentence survives when it appears, whitespace-normalized, in
  any file of the tree as written: the tracked files with the proof pages and freeform drafts
  laid over them.

- **#421.** **`desk/external_address.py` stays, as #287 ruled** (Roy, 2026-11-24, on a plan
  task that deleted it before #287 was found; offered restoring it or deleting it):

  *"Restore it (Recommended)"*

  **What it settles.** The deletion is reverted and external-address-cites-dead-modules T3 is
  superseded.

- **#422.** **A move into a non-code document is out of the 0.2.4-wrong-results-and-dead-code
  plan** (Roy, 2026-11-24, on move-is-a-composite-mark T23, after moves into ungathered code
  files were found to set already; offered taking it out or designing the addressing of a
  place in a non-code document now):

  *"Out of this plan (Recommended)"*

  **What it settles.** T23 is superseded and reissued, unassigned, for a move whose destination
  is a non-code document.

- **#423.** **Dropping a broad referrers token waits for a measured run** (Roy, 2026-11-24, on
  referrers T1 and T3 after T2 made a name match only as a citation; offered deferring or a
  10%-and-25-files threshold):

  *"Defer T1/T3 (Recommended)"*

  **What it settles.** T1 and T3 leave the plan and are reissued unassigned.

- **#424.** **An added `b0` under matter in a file with no code is set with a blank above and
  below; T83 and T91 are superseded** (Roy, 2026-11-24, on three compositor tasks that did not
  land as filed; offered that, superseding all three, or leaving them open):

  *"T61 both blanks; drop T83, T91 (Recommended)"*

  **What it settles.** galley-and-compositor-write-path T61 sets both blanks, so the place reads
  back as `b0`. T83 did not reproduce as filed. T91 is not the compositor's: re-flowing a
  paragraph is a decision, and the text arrives already flowed from whoever wrote it.

- **#425.** **A removed sentence survives only at the place its mark named** (Roy,
  2026-11-24, on how `lost` matches a short sentence, which matches by chance somewhere in
  any tree; offered (a) the sentence has to appear whole anywhere in the tree, or (b) it has
  to appear at the place its move or drop named):

  *"B"*

  **What it settles.** It narrows #420. A sentence a `move` removed survives when it appears at
  the move's destination, and one a `drop` of history removed survives when it appears in the
  home the drop named. A `drop` names that home only in its `reason`, which no checker reads,
  so checking a drop needs a field the mark does not yet carry.

- **#426.** **The 0.2.4-wrong-results-and-dead-code plan checks a move at its destination;
  drops wait for a home field** (Roy, 2026-11-24, on how much of #425 the plan takes; offered
  moves now and drops later, all of it, or deferring all of it):

  *"Moves now, drops later (Recommended)"*

  **What it settles.** `lost` reads the closed proofs and checks a move's removed sentences at
  its destination, and dropped-history-has-no-home T5 splits at line ends. T6 is superseded:
  nothing is matched against the whole tree once a sentence is checked at a named place. A
  drop's home field, and checking a drop against it, are filed for a later plan; until then a
  history drop's sentences are listed. On the same question Roy chose *"File it
  (Recommended)"* for the compositor's blank-line rule, which is filed unassigned on
  galley-and-compositor-write-path.

- **#427.** **Reviewers edit file copies directly and the middle merges edit contexts with git**
  (Roy, 2026-11-29, on git-operations-in-the-middle T1; offered (a) unified file-copy edits
  from reviewer entry through stage 7 with a findings sidecar, `prove_unchanged` and cap/series
  checks on edited files, `git merge-file --diff3` across reviewer contexts, and git three-way
  patch/hunk selection at stage 7, (b) git-backed middle keeping page extraction on the wire,
  or (c) replacing only `differences.py` inside the existing cue/desk pipeline):
  **Parallel experiment branch -- see Process #444.**

  *"1 A"*

  **What it settles.** Python and Rust join the file-copy workflow (`freeform.md`), pairing
  edited stage files with a sidecar for citations, `query` / `code concern`, `move` pairs, and
  `swept` coverage. `check` verifies edited files with `prove_unchanged` plus series, cap, and
  citation checks; the middle merges reviewer copies with `git merge-file --diff3` (single or
  identical edits fast-forward, disjoint hunks merge, overlapping hunks emit `diff3` conflict
  markers in context); stage 7 selects and applies hunks via git three-way patch operations.
  Retires `Addresser` cues as a wire format, `Binder` redaction, `EditCopy`/`Mark` substring
  splicing, `differences.py`, `Docket`, `galley`, and `compositor`.

- **#428.** **The Vocabulary #39 role rename and remit-overlap cleanup run as their own plan**
  (Roy, 2026-11-29, asked whether to stage the `Vocabulary: #39` role rename and the three
  stage-4 remit-overlap fixes as their own measured `agents`/`backend` plan or fold them into
  the `Process: #427` git-middle replacement plan):

  *"4A"*

  **What it settles.** [`the-roles-are-named-for-what-they-read`](../TODO/the-roles-are-named-for-what-they-read.md)
  and the stage-4 remit-overlap cleanup stay separate from [`git-operations-in-the-middle`](../TODO/git-operations-in-the-middle.md),
  so movement from agent naming and remit changes is measured apart from replacing the middle.

- **#429.** **`differences.diff3` is restored and `proof` renders `DiffMark` and `diff3`
  comparison views** (Roy, 2026-11-26, recorded on [`a-reviewer-proof-shows-no-comparison`](../TODO/a-reviewer-proof-shows-no-comparison.md)
  T1 after an 82-page four-role run where uncompared marks let a post-quote syntax error,
  doubled words, and drop-boundary spacing reach the turn and copy chief):

  *"bring back the DiffMark and diff3 as part of setting the proof, for comparison, and they
  must be able to be set."*

  **What it settles.** Reverses #418. `differences.diff3` is restored, `proof` renders both
  the `DiffMark` view of each changed paragraph and the `diff3` view of each composed paragraph
  (marking open human queries as pending rather than refusing `--copy`), and reviewers set and
  read the proof after `check` passes.

- **#430.** **A persisted `.claude/comment-review/` style sheet records its measured git ref,
  and Stage 1 re-measures only repo facts touched since that ref** (Roy, 2026-12-24, on
  [`stage-1-is-re-derived-every-run`](../TODO/stage-1-is-re-derived-every-run.md) T19; offered
  (a) recording the measured git commit ref and re-measuring only repo facts whose governing
  files changed in `git diff <recorded-ref>` plus working-tree changes, falling back to full
  Stage-1 discovery if `<recorded-ref>` is unreachable, or (b) existence-only re-checks):

  *"1A"*

  **What it settles.** The persisted style sheet records its measured commit ref (T12), and
  Stage 1 re-measures only repo-scoped facts whose governing files changed since that ref,
  re-running full discovery when the recorded ref cannot be resolved.

- **#431.** **Stage 1 places `<run-dir>` on the checkout's own drive/filesystem** (Roy,
  2026-12-24, on cross-drive Windows runs where `%TEMP%` on `C:` and a checkout on `D:` trip
  `flows/jacket.py` `stored_path`; offered (a) creating `<run-dir>` in a sibling temporary
  directory on the checkout's own filesystem/drive, or (b) storing absolute paths in
  `jacket.json` across drives):

  *"2A"*

  **What it settles.** `SKILL.md` creates `<run-dir>` outside the checkout on the checkout's
  own drive/filesystem, keeping `jacket.json`'s relative-path portability invariant intact.

- **#432.** **Stage 7 validation keeps `git worktree add --detach` with manuscript overlay and
  guaranteed cleanup, superseding `agents-files-name-the-new-cli` T49** (Roy, 2026-12-24, on
  whether to replace `write.md`'s validation worktree with a copy of only gathered files per
  T49 or keep temporary detached worktrees with untracked-file overlay and exit cleanup;
  offered (a) detached worktree + `<run-dir>/manuscript/` overlay + cleanup on every exit, or
  (b) gathered-files-only copy):

  *"3A"*

  **What it settles.** `SKILL.md` and `write.md` keep `git worktree add --detach` so full-repo
  checks and doctests run against a complete tree, overlay `<run-dir>/manuscript/` so untracked
  files are present, and remove temporary worktrees on every exit path;
  `agents-files-name-the-new-cli` T49 is superseded.
  *(Untracked-file overlay path later unified with `MANUSCRIPT ROOT` per `Process: #453`.)*

- **#433.** **Admitted and stored address path halves match exact; `.lower()` folding is used
  only for misspelling diagnostics, `addresses resolve`, and duplicate-target guards** (Roy,
  2026-12-24, on [`one-obvious-way`](../TODO/one-obvious-way.md) T39; offered (a) exact
  matching across `verify`, `transcribe`, `fill`, `bus`, and `check`, with `.lower()` replacing
  `.casefold()` in `reading.addresser.folded`, `docket.canonical_schedule_path`, and
  `flows.proof_setter._already_drafted` for misspelling diagnostics, `addresses resolve`, and
  duplicate-target collision guards, or (b) `.lower()` case-insensitive path-half matching and
  canonicalization across all five flows):

  *"A"*

  **What it settles.** Admitted and stored addresses match the binder or page path half exact
  across `verify`, `transcribe`, `fill`, `bus`, and `check` (T40); `folded` and schedule/draft
  collision keys use `.lower()` rather than `.casefold()` so `Strasse.py` and its sharp-s
  spelling remain distinct (T29); and `addresses resolve` uses `folded` for CLI lookup (T25).

- **#434.** **All structured containers are written through CLI subcommands (`diff-mark`, `human`,
  and `disposition` flags); `--dispositions`, `check --contract`, `distribute --shape`, and
  multi-shape `slots_of` are removed** (Roy, 2026-12-25, on
  [`copy-chief-final-edit-copy`](../TODO/copy-chief-final-edit-copy.md) T2, T5, T6 and
  [`smoke-drives-only-cli-and-raw-text`](../TODO/smoke-drives-only-cli-and-raw-text.md) T1--T5;
  offered (a) adding `diff-mark`, `human`, and direct CLI ruling flags onto `disposition` while
  retiring raw JSON/TOML container inputs, wire-schema publishers, and multi-shape `slots_of`
  fallbacks, or (b) retaining raw JSON/TOML input flags alongside CLI writers):

  *"It should only be allowed to use the programs commands and some raw text inputs to make the
  system run"* / *"1A"*

  **What it settles.** Reinforces `Process: #30` ("No agent ever authors a container"):
  1. `diff-mark` writes and updates a role's turn answers file from `--sent <batch.json>` and
     `--prose` / `.txt` inputs, using one strict envelope in `flows/answers.py:slots_of` (retiring
     the three-shape fallback and `"or its file-write tool"` guidance).
     *(CLI subcommand spelled `diff_mark` per `Vocabulary: #40`; `human.toml` split into three tables per `Process: #449`.)*
  2. `human` writes and updates `[[answer]]` rows in `human.toml` by looking up pending questions
     at `--at` from `--from-copy` or `--from-proof` without manual TOML formatting or `[<12-hex>]`
     copying.
  3. `disposition` accepts direct CLI ruling flags (`--address`, `--to`, `--ruling
     taken_in|recast`, `--side`, `--prose`, `--reason`, `--cite`, `--out <chief-copy.json>`);
     `--dispositions <file.json>`, `check --contract`, `flows/answers.py:contracts()`,
     `Disposition.contract()`, `Source.contract()`, and `distribute --shape` /
     `desk.marks.rules.allowed()` are removed.

- **#435.** **Stage 5 closes on a synthesized `EditCopy(role="copy-chief")`, restoring
  `transcribe_copy` as the single door into `Docket` and superseding `Process: #184` and `#313`**
  (Roy, 2026-12-25, on [`copy-chief-final-edit-copy`](../TODO/copy-chief-final-edit-copy.md) T1,
  T3; offered (a) synthesizing `EditCopy(role="copy-chief")` on closed folds (`collate`, `turn`,
  `disposition`) by mapping each place's `(base, text, move, sources)` onto the seven `Mark`
  subclasses and deleting `docket_of_proof`, `--from-docket`, `--to-docket`, and `Docket` JSON
  wire serialization, or (b) keeping `MasterProof` as a second transcription source):
  **Internal `Mark`-row encoding superseded by Process #448 (`ChiefCopy`).**

  *"What happened to the copy-chief being able to easily have its own final edit-copy?"* / *"That
  is broken and I should gave realized that the agents were subverting the intent of the
  program"* / *"1A"*

  **What it settles.** Supersedes `Process: #184` and `Process: #313`, restoring `Process: #29`:
  every closed Stage 5 fold emits `<stage>_chief.json` (`EditCopy(role="copy-chief")`) carrying
  standard `Mark` rows with attributed `sources`; `transcribe_copy` over `EditCopy` is the sole
  entry into `Docket` (`flows/transcribe.py` is gated against importing `MasterProof`);
  `stage close` takes `--chief <chief-copy.json>` instead of `--proof <master_proof.json>`; and
  `docket_of_proof`, `proof --from-docket`, `proof --to-docket`, `load_docket`,
  `validate_docket_out`, and `Docket.serialize` / `Docket.deserialize` are removed.

- **#436.** **Turn batch slots embed `differences.diff3` conflict views (`||||||| base`),
  `Question.ESCALATION` admits `agree --side <role>`, all-withdrawn changed places carry forward to
  `copy-chief`, and `MASTER PROOF` leaves turn reviewer packets** (Roy, 2026-12-25, on
  [`diffmark-and-diff3-turn-view`](../TODO/diffmark-and-diff3-turn-view.md) T1--T3 and
  [`large-run-findings`](../TODO/large-run-findings.md) T1--T2; extending `Process: #429`'s
  restoration of `differences.diff3` over `Process: #418`):

  *"Also the one that I think I am most frustrated about was the DiffMark (along with the Diff3
  view) that never got properly implemented and therefore got deleted. I feel that it would have
  been more helpful to the agents."* / *"1A"*

  **What it settles.** Restores `Process: #20` and `#33` on the turn path:
  1. Contested turn batch `Slot`s embed `differences.diff3` hunks (`||||||| base` beside each
     role's side), readable via `diff-mark --show`.
  2. `Question.ESCALATION` admits `agree --side <role>` so a role adopts another role's side
     explicitly without mutual withdrawal.
  3. When every role that changed a place withdraws without adopting a side, evaluation carries the
     place forward to `copy-chief` (`State.CONTESTED`) rather than settling it as `original`.
  4. Turn reviewer packets carry `BATCH` and `EDIT COPY`, omitting `MASTER PROOF`.

- **#437.** **Stages followed by a multi-role editorial stage in topology (`4a` -> `4c`)
  auto-settle non-conflicting lone-proposer edits and `move`s, narrowing `Process: #385`** (Roy,
  2026-12-25, on [`copy-chief-final-edit-copy`](../TODO/copy-chief-final-edit-copy.md) T4 after a
  98-page run where `4a` produced 198 lone-proposer rulings and 197 were accepted before `4c` read
  `root4c`; offered (a) auto-settling non-conflicting in-place edits and `move`s when `jacket.json`
  schedules a downstream multi-role editorial stage while still routing whole-paragraph `drop`s and
  pending human questions to Stage 5, or (b) auto-settling `drop`s at `4a` as well):

  *"2A"*

  **What it settles.** Narrows `Process: #385`: when `jacket.json`'s topology schedules a later
  multi-role editorial stage (`4a` followed by `4c`), `4a` auto-settles non-conflicting in-place
  edits (`correct`, `patch`, `add`) and `move`s because `4c`'s three roles read the resulting
  paragraphs on `root4c`, while whole-paragraph `drop`s (which vanish before `4c` reads `root4c`)
  and pending human questions still stop at Stage 5. Stages with no downstream multi-role editorial
  readers (`4c`, `6`) retain `#385` in full.

- **#438.** **Every stage sets a proof in `<run-dir>` beside untouched `<repo>`, and Stage 8
  (Proofreader) reads `<run-dir>/proof` before Author presentation and before copying back into
  `<repo>`, superseding `Process: #276` and fulfilling `Process: #159`** (Roy, 2026-12-25, on
  [`stage-5-is-the-only-stage-with-no-independent-reader`](../TODO/stage-5-is-the-only-stage-with-no-independent-reader.md)
  T6, T15, T20, T21 and [`copy-chief-final-edit-copy`](../TODO/copy-chief-final-edit-copy.md)):

  *"2A - the agents should also get a set proof of the pages they are reviewing not just the
  edit-copy. This way they can compare the original still in the root to the modified version that
  has gone through whatever the previous steps in the topology would have made. This goes for the
  copy-chief as well. This will at least make it easier to ensure that the proof is set in a
  temporary directory before being copied back over. This goes for the proofreader stage as well."*
  / *"1A"*

  **What it settles.** `<repo>` stays untouched as `ORIGINAL ROOT` until the final Stage 7b
  copy-back:
  1. `stage open` sets prior closed stages into `<run-dir>/root<stage>` (`PROOF ROOT`) together
     with `<rel>.diff` and `<rel>.diff3` views against `<repo>`, handing reviewers both
     `ORIGINAL ROOT` and `PROOF ROOT`.
  2. Closing Stage 5 sets `<stage>_chief.json` into `<run-dir>/proof_<stage>/` (with `.diff` /
     `.diff3` views against `<repo>` and code-preservation verification) for the copy chief, and
     `stage close --chief` refuses unless that set proof verifies.
     *(Pre-close refresh of `proof_<stage>/` clarified by `Process: #447`.)*
  3. Before Author presentation, the run's proof is set and code-proved in `<run-dir>/proof`, and
     the read-only Proofreader (`comment-review-review.md`, with `Write` and `Edit` tools removed)
     reads `<run-dir>/proof` beside `<repo>` (superseding `#276`'s post-write Stage 8 placement
     and fulfilling `#159`). When the author approves a `--only` subset, `<run-dir>/accepted` is
     set, proved, and re-read by the Proofreader on narrowed pages before Stage 7b copies accepted
     files into `<repo>`.

- **#439.** **Stage 7a hands the author direct `git diff --no-index` commands against
  `<run-dir>/proof` instead of a grouped-by-instruction paraphrase summary** (Roy, 2026-12-25, on
  [`task-agent-proactive-edits`](../TODO/task-agent-proactive-edits.md) T5):

  *"1A - and the author gets the git diff command to compare the files directly instead of a
  summary or being told where to look"*

  **What it settles.** Stage 7a retires the grouped-by-instruction prose paraphrase summary and
  gives the author direct `git diff --no-index "<repo>/<path>" "<run-dir>/proof/<path>"` commands
  alongside Proofreader findings, `lost` sentences, and code concerns.

- **#440.** **Standalone `distribute` and `compare` CLI subcommands are removed (superseding
  `Process: #395`); read-only `compositor` remains dev-only** (Roy, 2026-12-25, on removing
  alternative CLI paths that bypass `stage open` or duplicate `git diff --no-index`; offered (a)
  removing `distribute`, `compare`, and `compositor`, or (b) removing `distribute` and `compare`
  while keeping read-only `compositor` in `DEV_ONLY`):

  *"2A"*

  **What it settles.** Supersedes `Process: #395`: standalone `distribute` (`commands/distribute.py`,
  keeping internal `flows/distribute.py:seed` for `stage open`) and standalone `compare`
  (`commands/compare.py` and `flows/compare.py`) leave `__main__.py:COMMANDS`; read-only
  `compositor` remains the sole `DEV_ONLY` CLI entry in `tests/gates/test_skill_commands.py`.

- **#441.** **Desk CLI, smoke-gate, and agent-instruction restoration lands across three sequenced
  lane plans (`backend` -> `systems` -> `agents`) under seven anti-subversion gates** (Roy,
  2026-12-25, on two-lane attribution (`AGENTS.md:34-43`) and anti-subversion completion gates):

  *"3A"* / *"2A"*

  **What it settles.** Implementation runs as three sequenced plans --
  `0.2.4-restore-desk-cli-backend` (`backend`), `0.2.4-restore-desk-cli-systems` (`systems`), and
  `0.2.4-restore-desk-cli-agents` (`agents`, taking reissued `large-run-findings` T9 and T10) --
  enforcing seven gates: (1) `flows/transcribe.py` imports no `MasterProof`; (2) zero raw-container
  CLI backdoors; (3) AST/script gate failing RED on happy-path JSON/TOML container writes in
  `smoke_middle.ps1` and `smoke_fixture.py` with a self-firing negative test; (4) live `diff3`
  (`||||||| base`) consumption in turn batches, `diff-mark --show`, and `smoke_middle.ps1`; (5)
  production-shape `4a -> 4c(/2) -> 6` smoke topology asserting wrap agreement, set-proof
  directories with `<repo>` untouched, and `ruff format --check`; (6) upfront decision-log
  supersessions and overturned-test deletion rather than assertion flipping; and (7)
  `test_skill_commands.py` extended to `src/plugin/agents/*.md` with zero `dispositions.json`,
  `docket_of_proof`, or pre-proofreader `<repo>` writes in shipped files.

- **#442.** **The `compositor` round-trip diagnostic moves into `tests/` and leaves
  `__main__.py:COMMANDS`, superseding `Process: #349` and `#440`'s `DEV_ONLY` exemption** (Roy,
  2026-12-25, on `commands/compositor.py` and `flows/compositor.py`):

  *"That just needs to be a test file. It doesn't need to be a command as far as I can tell"*

  **What it settles.** Supersedes the `compositor` CLI retention in `Process: #349` and `#440`:
  `commands/compositor.py` and `flows/compositor.py` leave shipped `src/` and move into `tests/`,
  leaving zero `DEV_ONLY` CLI subcommands in `__main__.py:COMMANDS` (`tests/gates/test_skill_commands.py`
  enforces that every shipped subcommand is invoked by the plugin).

- **#443.** **Reviewed files in `<repo>` must stay byte-for-byte unchanged (including line endings)
  until final copy-back, and `stage.py` verifies them directly against the `sha` stored on the
  original binder and edit copies, superseding `large-run-findings` T6** (Roy, 2026-12-25, on
  `flows/stage.py:_verify_checkout_unchanged`):

  *"The unchanged part is meant to be literally and completely unchanged from the start of the run.
  Once it starts no changes to the files are allowed in the reviewed tree (committed or not) that
  includes line ending changes. That doesn't change until the pages are copied from the proof back
  into the project directory. There shouldn't be a reason to modify the hashes after the binder is
  read, not even for intermediate stages because this is about original to original comparison not
  original to proof comparison."* / *"If a new file is added to the binder because of a mark
  necessary outside of the binder the binder goes through verify_unchanged and then the new file is
  added to the binder through another read including the new file"*

  **What it settles.** Supersedes [`large-run-findings`](../TODO/large-run-findings.md) T6:
  1. Reviewed files in `<repo>` allow zero mid-run modifications -- line-ending changes included --
     until Stage 7b copies accepted pages from the set proof back into `<repo>`.
  2. `_verify_checkout_unchanged` in `flows/stage.py` drops `_normalize_eol` and two-file
     `tree / rel` byte reads, comparing `read_source(repo / rel).sha` directly against the 16-hex
     `page.sha` stored on the run's original binder (plus `manuscript/<rel>` for unpaged `freeform`
     files).
  3. When a mark (such as a cross-file `move`) brings a file outside the binder into the run, the
     existing original binder first passes `verify_unchanged` against `<repo>`, and the new file is
     then added to the original binder through another `gather` read of `<repo>` including the new
     file (verifying its `sha` matches the mark's recorded `sha`).

- **#444.** **`Process: #427` (`git-operations-in-the-middle`) is a parallel feature-parity
  experiment; the CLI-mediated desk (`Process: #434-#443`) is the active `0.2.4` architecture**
  (Roy, 2026-12-25, clarifying the relationship between `#427` and `#434-#443` during the `0.2.4`
  2026-12-25 broken review):

  *"The git in the middle is a test system to see if it can be made feature complete with the
  current code. It is being worked on already and does not need a separate review"* / *"1A"*

  **What it settles.** `git-operations-in-the-middle` runs on its own experiment branch to test
  feature parity against the cue-addressed desk; `0.2.4` ships and repairs the CLI-mediated desk
  architecture (`Process: #434-#457`).

- **#445.** **`composition` turn slots embed `diff3` and admit `withdraw`; all-withdrawn `Place`
  escalations carry forward to `copy-chief`; and `hold + agree` settles without re-asking `` `clean` ``
  bystanders** (Roy, 2026-12-25, during the `0.2.4` 2026-12-25 broken review rulings check on turn slot
  views, withdrawal, and escalation convergence):

  *"1A"* (on `composition` `diff3`, all-withdrawn `Place` carry-forward, `composition` `withdraw`,
  and `hold + agree` vs `hold + withdraw` bystander convergence)

  **What it settles.**
  1. `Question.COMPOSITION` turn batch slots populate `diff3` (`differences.diff3` over `base` and
     each proposing role's side) alongside `Question.ESCALATION` slots so `diff_mark --show`
     displays each role's contribution against `base`.
  2. Reaffirms `Process: #436`: when every contesting role answers `withdraw` on a `Place`
     escalation, evaluation restores `prior_sides` and carries `State.CONTESTED` to `copy-chief`.
  3. `Question.COMPOSITION` admits `withdraw` (`SideEffect.REMOVES`) so a proposing role can
     retract its own side and let remaining proposals re-evaluate against `base`.
  4. On `Question.ESCALATION`, when at least two roles concur on the winning text (`hold + agree`),
     the place is decided immediately without opening a follow-up turn for initial `` `clean` ``
     bystanders; when one role wins solely by `hold + withdraw` (zero second-party concurrence),
     any non-deferring bystander owes a `composition` re-read (or `copy-chief` rules at max turns).

- **#446.** **The default turn cap is one turn (plus one follow-up turn for newly split moves or
  newly composed Turn-1 rewrites), with an invocation flag to request more turns** (Roy,
  2026-12-25, reconciling `Process: #183` and `SKILL.md`'s 1-to-2 turn loop):

  *"1A"*

  **What it settles.** By default Stage 5 runs 1 turn, plus at most 1 follow-up turn when Turn 1
  opens a newly split move or a newly composed Turn-1 rewrite (`exit 3`, capped at 2 turns total
  before `copy-chief`), and `/comment-review` exposes an invocation option (such as `--turns <n>`)
  when the user wants a higher turn limit.

- **#447.** **`copy-chief` runs as its own subagent over pre-close `proof_<stage>/`, closed stages
  can be reopened and replayed, Stage 5 sweeps every reviewed place against the style sheet, and
  Stage 6 excludes `add` while routing condensations to `copy-chief`** (Roy, 2026-12-25, during the
  `0.2.4` 2026-12-25 broken review rulings check on Stage 5, Stage 6, and pre-7a Proofreader repairs):

  *"1A"*

  **What it settles.**
  1. `copy-chief` is dispatched as `src/plugin/agents/comment-review-copy-chief.md`
     (`Vocabulary: #41`) rather than executed inline by `task-agent`.
  2. `proof_<stage>/` renders/refreshes before `stage close` so `copy-chief` inspects set pages,
     `.diff`, and `.diff3` views while making Stage 5 rulings.
  3. Extends `Process: #410`: the closed-stage hard lock in `flows/stage.py` is removed so a closed
     stage can be reopened or amended, invalidating and replaying downstream stages (including when
     pre-7a Proofreader flags a run-introduced defect on a `.py` or `.rs` page, which `copy-chief`
     repairs via `disposition --ruling recast`, downstream replay, and Proofreader re-run).
  4. Stage 5's style-sheet sweep inspects every reviewed place in scope, including `` `clean` `` /
     `text == base` places (`Process: #302` and `#310`).
  5. Stage 6 compaction removes `add` from `--admits` (`patch,drop,clean,query`, matching
     `references/compact.md`) and routes `patch` and `drop` condensations to `copy-chief`
     (`Process: #387`) before pre-7a Proofreader.

- **#448.** **`<stage>_chief.json` uses a dedicated post-fold `ChiefCopy` settlement container
  transcribed directly into `Docket`, superseding `Process: #435`'s internal `Mark`-row encoding**
  (Roy, 2026-12-25, settling 2026-12-25 broken review `P1` and `P2`):

  *"1A"*

  **What it settles.** Supersedes `Process: #435`'s requirement that `<stage>_chief.json` encode
  post-merge decisions as single-role `Mark` rows, while keeping `stage close --chief`,
  `<stage>_chief.json`, in-memory-only `Docket`, and `MasterProof` sealed behind Stage 5:
  1. `<stage>_chief.json` serializes `ChiefCopy` (`ChiefSheet` -> `ChiefPlace` with
     `PlaceOutcome` `STANDS | SET | DELETED`, uncollapsed authored `composed_sides` for `.diff3`
     views, `taken_in` role reasons per `Process: #307`, and `ChiefMove` records carrying full
     moved `snippet`, mover attribution, and `sources`).
  2. `Mark.read`, `Answer.read`, `RecastRuling`, and `ChiefCopy.deserialize` enforce one shared
     replacement-paragraph validator (`paragraph_problems`), and `synthesize_chief_copy` verifies
     wire round-tripping and `transcribe_chief` before returning.
  3. `transcribe_chief` builds `Docket` and `StageView`s directly from `ChiefCopy` in `O(places)`
     without re-running `admit` or `Fold` (`transcribe_copy` remains for single-role `proof --copy`).

- **#449.** **Multi-role `code concern` prompts collapse to one author question, bind each asking
  claim in `HumanLedger`, and resume asking roles, superseding `Process: #269`'s chief-only clause**
  (Roy, 2026-12-25, settling 2026-12-25 broken review `P4`):

  *"1A"*

  **What it settles.** Supersedes `Process: #269`'s chief-composition clause and reaffirms
  `Process: #197` and `#199`: `human.toml` uses a three-table `HumanLedger` (`[[question]]`,
  claim-bound `[[code_concern]]` recording `asked = [{role, question}, ...]`, and
  `[[matter_approval]]`) with a distinct `AsksMatterApproval` pause event; multi-role `code concern`s
  at one place ask the author once, persist every matched `(role, question)` claim so single-copy
  `check --human` and partial withdrawals retain the answer, and resume the asking role(s) to place
  `TODO:` comments (including at adjacent untouched cues).

- **#450.** **Cross-stage re-edits route to `copy-chief` carrying the earlier stage's recorded
  reason, and dead `Schedule.role` / `Pulled.set_by` leave `docket` and `flows`** (Roy, 2026-12-25,
  reconciling `Process: #36` with multi-stage `ChiefCopy` handoffs and settling 2026-12-25 broken review
  `P25`):

  *"1A"*

  **What it settles.** When a downstream stage (`4c` or `6`) modifies or drops a place an earlier
  closed stage modified or moved into, evaluation routes the cross-stage reversal to `copy-chief`
  with the earlier stage's reason from `<stage>_chief.json` (without a cross-stage subagent turn),
  and unused `Schedule.role`, `flows/revise.py:_set_by`, and `Pulled.set_by` are deleted.

- **#451.** **`f`-series (`COVERS`) places admit only `move`, `` `clean` ``, and `query`, and never
  auto-decide via `downstream_readers`** (Roy, 2026-12-25, enforcing `Process: #290` and `#412` and
  settling 2026-12-25 broken review `P6`):

  *"1A"*

  **What it settles.** Retires in-place `drop`, `correct`, `patch`, and `recast` on `f` places and
  excludes `COVERS` (`f`) from `downstream_readers`: `f` places admit only `move` (gated by human
  `[[matter_approval]]`), `` `clean` ``, and `query`, so Stage `4a` rescues misclassified `f` prose
  to its owning `a` or `b` place where Stage `4c` binds and reviews it. *(Clarified 2026-12-26 by
  `Process: #458`.)*

- **#452.** **`lost` checks sentence survival at the mark's own cue and agreed `move` destinations
  without `git_ls_files` filtering, and Stage 7a/7b offers to append dropped history to Stage 1's
  recorded history home** (Roy, 2026-12-25, enforcing `Process: #104`, `#425`, and `#426` and
  handling dropped history while non-code `.md` addressing stays out of `0.2.4`):

  *"1A"*

  **What it settles.**
  1. `flows/lost.py` checks removed sentences only at the mark's own cue and any agreed `move`
     destination cue (plus freeform draft files), reading files from disk/`jacket` without
     filtering through `git_ls_files` so untracked scoped files are checked.
  2. Non-code `.md` addressing remains out of `0.2.4`; removed history sentences appear in Stage 7a
     `[lost]`, and when Stage 1 recorded a history home, Stage 7a/7b offers to append
     author-approved dropped history entries there (or file a TODO) instead of discarding them.

- **#453.** **Page `sha` verifies only `MANUSCRIPT ROOT` invariance from run start, with zero
  intermediate-stage `sha` updates or checks, superseding `Process: #405`** (Roy, 2026-12-25,
  clarifying `Process: #443` and settling 2026-12-25 broken review `P10`, `P13`, and `P1`'s `sha` contract):

  *"We already discussed this and the sha matching got expanded beyond its scope. The sha is there
  only to verify that the now MANUSCRIPT_ROOT files that were bound for comment review have not
  changed since the start of the run. There should not be an intermediate stage sha updates or
  checks. It is carried through from the binder to the proofs to the docket because I expressly
  stated I did not want the docket and page setter to depend on things in the binder or even need
  to read a binder"*

  **What it settles.** Supersedes `Process: #405`:
  1. Page `sha` records the `MANUSCRIPT ROOT` file digest at run start (or when an out-of-scope
     arrival file passes `verify_unchanged` and joins the binder) and travels unchanged from
     binder -> edit copies -> proofs -> `ChiefCopy` -> `Docket` (`Schedule.sha`), keeping `docket`
     and `proof_setter` independent of `Binder`.
  2. Intermediate-stage `sha` updates, intermediate-stage `sha` checks, and `_check_declined_shas`
     are removed; `proof --jacket --only` checks only per-cue `base` dependencies when an earlier
     edit at that same cue was omitted, and verifies `Schedule.sha` strictly against
     `MANUSCRIPT ROOT`.

- **#454.** **Stage 7a keeps direct `git diff --no-index` commands and resolves natural-language
  `--only` exclusions through `<stage>_chief.json`, superseding `Process: #321`** (Roy, 2026-12-25,
  reconciling `Process: #321` with `#439`):

  *"1A"*

  **What it settles.** Supersedes `Process: #321`'s per-place Stage 7a listing: Stage 7a presents
  only direct `git diff --no-index` commands, `[lost]`, Proofreader findings, and code concerns
  (`Process: #439`), and `task-agent` accepts natural-language file or hunk exclusions from the
  author and looks up the remaining `<stage>:<address>` tokens in `<stage>_chief.json`.

- **#455.** **Freeform `findings.json` and `decided_<stage>.json` move behind CLI validation and
  per-stage snapshots** (Roy, 2026-12-25, reconciling `Process: #259-#271` with `#30` and `#434`
  and settling 2026-12-25 broken review `P9`):

  *"1A"*

  **What it settles.** Freeform findings and stage decisions are written and validated through CLI
  subcommands (unifying `"sources"`, snapshotting per-stage freeform drafts for `stage reopen`,
  recording freeform relocations for `lost --jacket`, and allowing `prove_unchanged` without
  `--imprimatur` on freeform-only selections as `UNCHECKED`) while keeping `#411` (no unread-file
  policing in `check`).

- **#456.** **Set-proof bundles partition `<bundle>/{pages,views,imprimatur.json}` with full
  cumulative `proof_<stage>/pages/`, and `wrap_key` deduplicates same-quote adjacent literals on
  parenthesised docstrings** (Roy, 2026-12-25, approving 2026-12-25 broken review `P13`, `P19`, and `P22`
  recommendations and defaults `1A` and `2A`):

  *"1A / 2A / 3A"*

  **What it settles.**
  1. `flows/set_proof.py` partitions every set proof into `<bundle>/{pages/, views/,
     imprimatur.json}` staged atomically outside `<repo>` with a pre-publish `prove_unchanged`
     check, moves worktree views to `<run-dir>/views<stage>/`, separates `SCRATCH DIR` from
     `<FREEFORM DIR>/files/`, and keeps `proof_<stage>/pages/` as the full cumulative set proof
     through `<stage>`.
  2. `reading/` owns one `ReaderBinding.scan_paragraph` + lazy two-level `fold_sections` +
     `CommentProjection` grammar shared by `lost` and `differences.compose_comment` / `unify_wraps`
     (with container `wrap_width: int = 88`), using `quotes = tuple(dict.fromkeys(openers))` on
     parenthesised multi-literal docstrings.

- **#457.** **Evidence citations accept `path@cue` directly via `address_for` and require exact
  starting-line matches on `path:line`, removing `WITHIN = 3`** (Roy, 2026-12-25, extending
  `Process: #325` during the `0.2.4` 2026-12-25 broken review):

  *"1 WITHIN - is it necessary now that we can look at the address comment for the address
  directly. Instead of being a line number it could be better stated within foo@a2. Then the thing
  aligns based upon that. We have an address_for call that specifically helps with this. Else
  Verbatim"*

  **What it settles.** Extends `Process: #325`: `--cite` / `sources[].cite` accepts `path@cue`
  directly (resolving the cue on the page via `address_for` and checking `verbatim` against that
  addressed unit without line-number drift), and `path:line` citations (for non-reader files or
  multi-line code spans) check exact `verbatim` starting on the cited line with `desk/collator.py`'s
  `WITHIN = 3` fuzz window deleted.

- **#458.** **Only `ownership-context` (`notes editor`) may `move` misclassified `f` prose; all
  `f`-place `recast`s and turn rewrites are barred, retiring `--recast-prose`** (Roy, 2026-12-26,
  settling the builder-check boundary on `Process: #451` vs `desk-turn-and-stage-contracts.md` T17):

  *"1A - if the notes editor (ownership context) didn't move it it is frontmatter or backmatter and
  should not be touched"*

  **What it settles.** Clarifies `Process: #451`:
  1. Only `ownership-context` (`notes editor`) is permitted to file a `move` touching an `f`
     (`COVERS`) place; whatever `ownership-context` does not move out of `f0` or `f1` is genuine
     frontmatter or backmatter and is left untouched.
  2. `RecastRuling` and turn `Rewrite` are refused on all `f` places without exception (including
     `move` endpoints, where `copy-chief` rules via `taken_in --side <mover>|original`), so
     unreachable `commands/human.py --recast-prose`, `ChiefRecastSource`,
     `corrections_in_rulings`, and `corrections_in_answers` are deleted (superseding
     `desk-turn-and-stage-contracts.md` T17 while keeping `disposition --ruling recast --prose ""`
     for `a`/`b`/`c` deletions).
