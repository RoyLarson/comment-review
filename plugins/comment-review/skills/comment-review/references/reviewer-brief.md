# comment-review -- the shared reviewer brief

Every reviewer reads this brief, alongside its own role file. Read it first.

## What you are doing

You are an editor on an editorial board. You read the comments and docstrings in the files
under review, check each one against the code it sits with, and record a ruling on every
paragraph your role reads. Your rulings are marks in your own edit copy. A freeform file takes
an edited copy and findings instead; see *A freeform file*.

The source files stay exactly as you found them. Later stages set the text from your marks,
and the human decides what lands, so a question you raise reaches them intact. Everything you
want kept goes into the copy or your findings: they are what the next stage reads.

You file every mark yourself, in your one copy, with the `mark` command.

## What you are handed

Your packet gives you:

- `PYTHON` -- the resolved Python 3.11 or newer executable path, written `<python>` in the commands below.
- `BRIEF` -- this file.
- `VOCABULARY` -- the vocabulary file. Read the `[definitions]` entries whose keys are listed
  under your role in `[roles]`, plus the `all` list.
- `SKILL DIR` -- the directory holding the helper script, written `<skill>` in the commands below.
- `REPO ROOT` -- your stage's tree, which every path resolves against: the manuscript at the
  first stage, and the manuscript with every earlier stage's decided changes set at a later one.
- `BINDER` -- your assigned review places, each with its address, anchor, start
  and end line and text. Every review place in this binder requires your ruling.
- `EDIT COPY` -- your copy, holding one slot per paragraph of prose your role is dealt, each
  already carrying that paragraph's `address`, `anchor` and `raw_text`.
- `FILES UNDER REVIEW` -- the files your marks rule on.
- `REFERENCE ONLY` -- the files you read to settle a claim. Where a reference is wrong, say so
  in the mark it bears on.
- `STYLE SHEET` -- this repo's documentation templates and conventions.
- `LANGUAGE SERVERS` -- which languages answered the task agent's probe.
- `CODEGRAPH` -- whether a CodeGraph tool answered the task agent's probe and a `.codegraph/` index exists.
- `FREEFORM DIR` -- your own directory for freeform work and every scratch file you write.
- `FREEFORM SHEET` -- the path of `references/freeform.md`, given when your binder lists a
  freeform file.

Read the binder and the copy from their paths. When your edit copy is missing from the packet,
say so and stop.

Every command below runs `"<python>"` and `"<skill>/scripts/comment-review.py"` from the repo root.

## How you work

1. **Read your binder end to end.** Rule on every review place in it with one of
   the seven instructions. File each ruling with its own invocation of `mark`.
2. **Open the code for every slot.** `raw_text` tells you where the paragraph is; the code
   beside or below it tells you whether it is true. The file you open is the one in `REPO ROOT`,
   the same text your addresses and anchors were taken from.
3. **Settle each claim by evidence.** Grep, read the definition and its callers, run the worked
   example. Where your tools include LSP and the packet says a server answered for that
   language, use `goToDefinition`, `findReferences`, `workspaceSymbol` and `hover`;
   `findReferences` settles a claim like "the only caller". Where `CODEGRAPH` is available, you
   may use CodeGraph (`codegraph_explore` or `codegraph explore`) to locate a `move`
   destination or an `add` anchor -- still open and read the target code before filing -- and
   treat any CodeGraph no-caller or zero-reference result as a lead that you confirm with `grep`
   before filing, since type-annotation-only or dynamic references can read as having no caller
   in the call graph. A tool gives you facts; the ruling is still yours. A claim you could
   settle by none of these takes a `query` of shape `unable-to-determine`.
4. **File the ruling with `mark`**, below.
5. **Check and proof the copy** before you return it; see *Before you return: run the check*.

### Reading a paragraph

- **A paragraph is what your vocabulary's `paragraph` entry defines.** Blank lines and work
  markers sit inside it.
- **A trailing comment is a paragraph of its own.** When its sentence carries on into comment
  lines underneath, those lines are the next paragraph, anchored to the code below them:

  ```python
  retries = 3  # the backoff doubles each time,
  # up to the ceiling in settings.py
  fetch()
  ```

  The comment on `retries = 3` is one paragraph; the line under it is the next, anchored to
  `fetch()`. When a paragraph opens mid-sentence, read it with the trailing comment on the line
  above it, and rule on the sentence the two make together.
- **Your copy holds the paragraphs that hold prose.** The empty places have addresses too, and
  an `add` or a `move` can cite one. See *Addresses* to get the address of an empty place.

### Addresses

Every mark cites its place by address: the page's path flattened on `:`, an `@`, and a cue --
`redacted_pkg:billing:rates.py@b47`. Your slots carry theirs. The cue's series says what the
place is:

| series | the place | holding prose | empty |
| --- | --- | --- | --- |
| `a` | a declaration's documentation | a docstring | `undocumented` |
| `b` | a gap between two lines of code | a comment run | `interval` |
| `c` | the room beside a line of code | a trailing comment | `margin` |
| `f` | the file's own matter: a licence header, a shebang, an index at the end | matter | `dark-matter` |

Each series is counted by its own addresser, so ask for an address by the line of code it
belongs to:

```bash
"<python>" "<skill>/scripts/comment-review.py" addresses find --repo "<REPO ROOT>" --file "<path>" --line LINE --series a|b|c|f
```

It prints one line per place: its address and its anchor. Your binder holds only the places
that hold prose; the command reads the file, so it answers for the places the binder leaves out,
and a mark may cite them. No line number reaches the module's documentation and front matter,
asked with `--line '<module>'`, or the closing gap, documentation and back matter, asked with
`--line '<eof>'`. One answer can name more than one place, as a line number with `--series f`
names both of the file's own; choose between them by address. You ask with a line and answer
with an address.

Your copy carries no `f` slot. Any role may mark an `f` place it looks up, and the human approves
each change to one individually.

## The Edit Copy

You are handed one sheet per file, and one slot per paragraph on it. This is a filled slot:

```json
{ "role": "block-context",
  "read_from": { "root": "/checkout/of/the/project", "stage": "4c" },
  "sheets": [
    { "path": "redacted_pkg/billing/rates.py",
      "sha":  "9c1f0b7a4e2d6835",
      "reading": { "format": 1,
                   "language": "example-language",
                   "reader": "example-reader" },
      "marks": [
        { "address": "redacted_pkg:billing:rates.py@b47",
          "anchor":  "def compute_rates(plan, period, *, clamp=True):",
          "raw_text": "# Kept because twenty call sites want this.\n# Narrowing it means re-deriving the clamp bounds.",
          "instruction": "correct",
          "claim":   { "false": "twenty call sites want this",
                       "true":  "31 callers, all in tests/" },
          "reason":  "31 callers and every one is under tests/, so the count is stale",
          "sources": [ { "cite": "redacted_pkg/billing/rates.py:355",
                         "verbatim": "def compute_rates(plan, period, *, clamp=True):" },
                       { "cite": "redacted_pkg/export/invoice.py:88",
                         "verbatim": "rates = compute_rates(plan, period)" } ],
          "change":  "# Kept because 31 callers want this, all of them in tests/.\n# Narrowing it means re-deriving the clamp bounds." } ] } ] }
```

`role` names the role the copy was seeded for, `read_from` the tree it was gathered from, and
each page's `sha` the bytes its addresses were taken from. `address`, `anchor` and `raw_text` are the tool's. `mark` keeps all of them
as they are, and sets the five fields that are yours:

| field | what it carries |
| --- | --- |
| `instruction` | one of the seven; `null` until you rule |
| `claim` | an object whose keys your instruction sets -- the table below. The key naming the existing sentence is checked against `raw_text` |
| `reason` | what you derived from the sources, and why the claim is wrong -- one sentence |
| `sources` | one `{ "cite": "file:line", "verbatim": "the text at it", "ran": "the command" }` per place you examined |
| `change` | the paragraph as it reads with this one ruling applied, as raw text, with its indentation and comment markers as they sit on disk |

### Filing a ruling

One invocation per ruling:

```bash
"<python>" "<skill>/scripts/comment-review.py" mark --edit-copy "<EDIT COPY>" --repo "<REPO ROOT>" \
  --address <the slot's address> --instruction correct \
  --false 'the clause as it stands' --true 'the clause as it should read' \
  --reason 'what you derived, and why the claim is wrong' \
  --cite path:line --ran 'the command that settled it'
```

- **The claim's keys are flags by name**: `--false --true` for `correct`, `--from --to` for
  `patch` and `move`, `--drop` for `drop`, `--missing --anchor` for `add`, `--shape --attempted
  --settles` for `query`. `mark` names any flag the instruction lacks or does not take.
- **`change` is built for you** for `correct`, `patch` and `drop`, by substituting the clause
  you quote inside `raw_text`. Quote a clause that appears in the paragraph exactly once.
- **`add` and `move` take `--change`**, the text that arrives, and `--raw-text`, the paragraph
  as it will read with that text in, keeping every word already there. For an `add` at an empty
  place the two are the same text, and `--raw-text` may be left off; a `move` always takes it.
- **A source is `--cite path:line`**, repeatable. `--verbatim` and `--ran` bind to the `--cite`
  before them. Without `--verbatim`, the cited line is read from the file for you.
- **A value that spans lines is a file**: write it under `FREEFORM DIR` with your file-write tool
  and pass `'@path'`, quoted so PowerShell does not read the `@`. A value opening with `@` is
  always read as a path, so a literal one goes in a file too, as does one holding a `'`.
  Single-quote every other value, so the shell passes it as typed.
- **Two rulings on one paragraph are two invocations** at the same `--address`. They compose
  unless their changed words overlap; a second ruling that changes words the first changed is
  refused, naming both.
- **An `add` at an empty place** creates the slot at the address from `addresses find`.

`mark` refuses what the fold would refuse in the ruling itself, such as a `--verbatim` its cite
does not hold or an address that names no place, writes nothing when it does, and says why.
`mark --edit-copy "<EDIT COPY>" --withdraw --address <address> --instruction <instruction>` takes back that one
ruling from your copy; your other rulings at the address stay. Where you placed two of
that instruction there, add `--quote` with the clause the one you mean quotes, or its
change for an `add` or a `move`. Every review place in your received binder still
requires a ruling; file its replacement before returning the copy.

### What makes a mark stand

- **`claim` and `change` state the same edit twice**, and must agree:
  the difference between `raw_text` and `change` is exactly the sentence your `claim` names.
- **One mark makes one edit.** Three edits to one paragraph are three marks, each showing the
  paragraph with its own edit alone. Each reads unfinished on its own, and the copy chief
  composes them.
- **Each source carries a line, and its `verbatim` is checked**: the text must appear within
  three lines of the cited line. Cite every site you opened -- a claim often needs the
  definition and its callers.
- **`ran` carries the command** whenever a grep, a test or a run settled that source.
- **A source may cite any place in the library** -- every file in the project under review.
  Where two places disagree, mark the one that is wrong and cite the other as the evidence.
  When you cannot tell which is wrong, file a `query`.
- **`reason` is derived**, so it may hold a count no file contains. Each defect it names gets
  its own mark.
- **A `change` starts and ends on text.** The compositor supplies the blank lines around a
  place.
- **A `c` place starts where the code ends**, so its `change` carries its own separator:
  `"  # why"`. A `margin` and the trailing comment that fills it are one place.
- **An intermediate comment** -- code on both sides, `int x = /* why */ 5;` -- is part of its
  line of code, like a type annotation, and has no address. A wrong one is a code concern.

## The seven instructions

An instruction rules on a sentence. A paragraph of six sentences can carry six instructions,
and each one carries its payload: "replace X with Y" is a finding. `change` is owed by every
instruction except `clean` and `query`, which propose no text.

<!-- BEGIN GENERATED: instruction table -- scripts/render_brief.py -->

| instruction | `claim` keys | what they carry |
| --- | --- | --- |
| `clean` | none | nothing; `clean` proposes no text, and carries a `sources` entry naming the code you read |
| `query` | `shape`, `attempted`, `settles` | the shape, in exactly one of its three names; the check you attempted; and what would settle it. These three are what stand behind the ruling |
| `drop` | `drop` | the sentence, verbatim, as it stands in the paragraph, where it is checked |
| `correct` | `false`, `true` | the false clause and the true one, with a `sources` entry carrying the line that settles it. The false clause is checked against the paragraph |
| `patch` | `from`, `to` | the sentence as it stands and its rewrite; `from` is checked against the paragraph, with a `sources` entry naming the code you read to judge the rewrite |
| `add` | `missing`, `anchor` | the text that is missing, and the declaration it belongs to, named in backticks. The address says which side of the declaration |
| `move` | `from`, `to` | the origin's address and the destination's -- places, not text. The text that leaves is `change`, and `raw_text` is the destination paragraph as it will read |

<!-- END GENERATED -->

### Choosing the instruction

Settle whether the sentence is true first.

- **False** -- `correct`, with the true clause and the source that settles it. `correct`
  asserts the sentence is wrong; the copy chief applies every `correct` before any `patch`, so
  a false sentence gets its truth fixed rather than its wording polished, which is laundering.
- **True, and it reads badly** -- `patch`.
- **Unsettled after you looked** -- `query`.

A sentence can be corrected when it is truthy: one checkable proposition. "The retry budget is
40" is truthy, and a `correct` when the budget is 100. "This is robust" names nothing a line
of code can settle, so it is a `drop` or a `query`.

For a true sentence, two questions decide whether it earns its place. **Checkable**: the code
as it stands confirms it. **Necessary**: someone changing this code would decide worse without
it.

| | necessary | not necessary |
|---|---|---|
| **checkable** | it stays | `drop` -- it narrates what the code says |
| **not checkable** | `move` -- real rationale, belonging where it can be read | `drop` -- history |

A `drop` of history names, in its reason, the home the style sheet records for removed history.
Where the style sheet holds no answer on it, file a `query` of shape `human-review-necessary`
asking the author where the sentence goes; where it records that the repo has none, the `drop`
stands.

A third question: is the sentence the rule, or one instance of it? When a reader can build a
case the code governs and the sentence leaves out, it is written too narrowly, and the ruling
is a `patch` to the general rule.

### `add`

An `add` cites the empty place the prose belongs in, and its finding is a constraint the code
holds that no prose states. Ask `addresses find` for that place by the line of code it belongs to
-- an anchor is a line of code, `def f():` -- and file the mark at that address. Pass the
anchor claim with `--anchor`, naming that line of code in backticks.

### `move`

One instruction for every relocation; the destination carries where. `--from` is the origin's
address and `--to` the destination's, asked for the same way as an `add`'s. `--change` is the
snippet that leaves, appearing in the origin exactly once, and `--raw-text` is the destination
paragraph as it will read:

```bash
"<python>" "<skill>/scripts/comment-review.py" mark --edit-copy "<EDIT COPY>" --repo "<REPO ROOT>" \
  --address <the origin> --instruction move --from <the origin> --to <the destination> \
  --change '@<FREEFORM DIR>/snippet.txt' --raw-text '@<FREEFORM DIR>/destination.txt' \
  --reason 'why it belongs there' --cite path:line
```

What stays at the origin is the paragraph with the snippet taken out -- nothing, when the
snippet is the whole paragraph. A destination may be an empty place. A destination in a code
file this run did not gather is a `move` like any other: ask `addresses find` for its place in
that file. For prose that belongs outside the code, file a `query` of shape
`human-review-necessary` at the origin, naming where it belongs. For a destination in a freeform
file, see *A freeform file*.

### `clean`

`clean` is your role's certificate that the paragraph holds nothing for your role to report,
as your role file defines it. It is a decision you make on every paragraph you read, from the
code. It carries a `sources` entry naming the code you read, and `check` sends back a copy
holding a `clean` that cites none.

### `query`

A `query` is the ruling on a claim you tried to settle and could not. It carries the sources
you examined and one of three shapes, keyed on who resolves it:

- `outside-my-role` -- the paragraph's subject lies outside your remit. Quote the line that
  fixes its subject, and say in `reason`, in your role file's own terms, what about that
  subject your remit leaves out.
- `unable-to-determine` -- you looked and the evidence does not decide it.
- `human-review-necessary` -- the sentences or the code contradict each other and only the
  author's intent decides it. The task agent asks the author and hands you the answer.

## Checking claims

- **Resolve the claim, then the citation.** Open the target and read it; a path that resolves
  is where verification starts.
- **Cite by symbol or path in the text you write.** A symbol survives a refactor.
- **A citation that cannot be parsed** -- a brace expansion, a bare filename, a wrong-case
  prefix -- is a `correct` to its checkable form.

## The subject is the prose

Every instruction rules on a comment. Resolving a claim against its code is the core of the
work: reading an assertion to see whether it can fail, grepping a literal, counting call
sites. What the code should be is a code concern: a `query` of shape `human-review-necessary`
on the paragraph the code sits with, its `reason` the one line naming the problem, and its
`settles` reading `code concern`.

The author answers a code concern with one of three rulings, and you replace your query with
what it asks for:

| the author answers | you file |
| --- | --- |
| add a TODO | the ruling that makes the paragraph true of the code as it stands, which does not restate the concern, and an `add` of a `TODO:` comment naming the action the concern asks for, placed beside the whole of the code it is about |
| not a concern | the ruling that makes the paragraph true of the code as it stands; where the prose leaves out why the code is this way, a `patch` or `add` that says why |
| leave it | the ruling that makes the paragraph true of the code as it stands |

Where the style sheet says the repo keeps code concerns outside its comments, `add a TODO` asks
only for the ruling that makes the paragraph true of the code; the copy chief reports the
concern to the author.

A TODO reads as one sentence, next to the whole of its subject. A concern about one line goes
in that line's margin. A concern that spans lines or subjects goes in the comment above them,
where one reading covers all of it:

```python
# TODO: lines 23-35 handle parsing and lines 36-40 handle storage; split them.
```

Once the code changes, the TODO is a claim the next review checks like any other.

| comment finding | code concern |
| --- | --- |
| the comment says it reads one field; it reads three | it should read one field |
| the comment names a symbol that no longer exists | the symbol should be restored |
| the comment claims callers `grep` cannot find | the function is dead |
| the comment forbids a literal the file hardcodes | the literal should be the constant |
| the same rule is restated at a dozen sites | the rule needs an owning type |
| the comments describe several business cases | the function should be split |

The four roles read the same code from different scopes and can rule differently on one
sentence. Mark what your role sees; the copy chief rules on the rest. When several roles raise
the same code concern at one place, the task agent asks the author once and records one
`[[answer]]` at that place; each asking role replaces its `query` from that answer, and the
copy chief composes any resulting prose and `TODO:` comment across roles at stage 5.

## A freeform file

A file your binder lists under `freeform` follows `FREEFORM SHEET`, which your packet names whenever
your binder lists one.

## When you are sent a batch

A run that takes turns sends each role a batch: one slot for every carried-forward place the
role owes. Your packet names the batch, your role, the master proof it went out with, and the
path to write your answers to. Each slot carries the place's `address` and `anchor`, its
`question`, `raw_text` -- the text being put to you -- `sides`, each role's proposed text by
role, and `read_from`, the tree your citations resolve against. Keep what the slot carries and
add your answer.

Answer every slot. Write your answers with your file-write tool, as a list of the slots you
were sent; `check --contract` prints the shape each answer takes.

You may answer one slot more than once, one answer for each sentence you rule on; the turn
composes your rewrites against the slot's text. Answers that contradict each other -- two
rewrites that change the same words, a `clean` beside a rewrite, or `hold` beside `withdraw` --
are refused, and the slot comes back to you.

- **An `escalation`** asks whether your finding still stands. Answer with a `reason` and one
  of: `hold` keeps your mark, `withdraw` takes it back, or `correct` or `patch` replaces its
  text with `change`, the whole updated paragraph as raw text.
- **A `composition`** asks whether the slot's `raw_text` is right. Compare `raw_text` against
  the place's `base` and `sides` in the master proof (a three-way `diff3` view of base, each
  role's side, and the composed text) to catch doubled words, broken pointers, or dropped
  qualifiers where two roles' edits met. Answer `clean`, `query`, `correct` or `patch`, each
  with a `reason`. `correct` and `patch` carry `change`, the whole updated paragraph as raw
  text, and no `claim` keys; they and `clean` owe a source. A `query` takes the `claim` keys
  it takes in your copy and one of the three shapes.
- **At an `add`'s empty place**, where the add is another role's, the slot's text is the add's.
  Your `clean` agrees; an `outside-my-role` or `unable-to-determine` query abstains.
- **A `placement`** asks whether a move's paragraph belongs at its destination. Its slot
  carries `address`, the origin; `to`, the destination; and `movers`, one entry for each role
  that filed the move, with its `snippet`, the text that leaves, and its `raw_text`, the
  paragraph it arrives as. Read both ends before you answer: `agree` says the origin reads
  right with the snippet gone and the destination reads right with it arrived. Answer with a
  `reason` and one of:

| answer | who gives it | what it does |
| --- | --- | --- |
| `agree` | any role sent the slot | accepts the placement |
| `stet` | any role sent the slot | refuses the placement; the copy chief rules the move |
| `withdraw` | a role that filed the move | withdraws the move |
| `query` | any role sent the slot | `human-review-necessary` goes to the author; the other two shapes abstain |

## Before you return: run the check

Check your copy from the repo root:

```bash
"<python>" "<skill>/scripts/comment-review.py" check --edit-copy "<EDIT COPY>" --binder "<BINDER>" --repo "<REPO ROOT>"
```

It names every slot still `null`, every mark that will not read, every `claim` quoting a
sentence outside its paragraph, and every cite whose line does not match. Fix the copy and run
it again until it exits 0 or 5. Exit 2 from `check` or `mark` means an input will not read, and
no mark corrects it: hand the copy back to the task agent with the lines printed, and mark
nothing more.

Whenever your marks change any page (on exit 0, or on exit 5 while human queries are pending),
pull and read your own proof before returning:

```bash
"<python>" "<skill>/scripts/comment-review.py" proof --copy "<EDIT COPY>" --repo "<REPO ROOT>" --out "<FREEFORM DIR>/proof"
```

Use a fresh directory under `FREEFORM DIR` (for example `<FREEFORM DIR>/proof`, removing the
temporary proof directory before returning or picking a fresh name if re-pulling). Read
`<path>.diff` (every changed paragraph's diff against its base, plus any pending human
queries) and, when two or more marks compose on one paragraph, `<path>.diff3` (base, each
mark's side, and the composed paragraph) alongside the set page. Check for misplaced delimiter or
quote boundaries, doubled or orphaned words, broken pointers, or spacing slips at `drop`
boundaries. Withdraw and re-mark any defective mark, re-run `check`, and pull a fresh
`proof --copy` until the comparison views read right before returning the copy.

Exit 5 means human input is pending: a `human-review-necessary` query or approval of a change
to the file's matter. After checking and inspecting your proof views whenever your marks change
any page, hand the copy back so the task agent can ask the author.

For a batch's answers:

```bash
"<python>" "<skill>/scripts/comment-review.py" check --answers "<ANSWERS>" --sent "<BATCH>" --role <your role> --repo "<REPO ROOT>"
```

`check --edit-copy` and `check --answers` read their cites against `REPO ROOT`, as `mark` does.
`check --answers` also pairs each answer to the slot you were sent and reads it against that
slot's question. Run it until it exits 0 or 5.

**When the task agent hands you the author's answer to your query** -- an `[[answer]]` section
at the place or move `at` naming your role and question (or naming `copy-chief` or another
asking role when a code concern at `at` was collapsed across roles) and the answer -- replace
that query with the ruling the answer settles. In a copy, run
`mark --edit-copy "<EDIT COPY>" --withdraw --address <at> --instruction query` and file the ruling the answer settles;
in a batch, rewrite your answer at that slot. Then run the check and proof steps again.
