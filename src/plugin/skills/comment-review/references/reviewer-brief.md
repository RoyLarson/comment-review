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
- `MANUSCRIPT ROOT` -- the repository root holding the untouched manuscript as the run began, so
  you can compare what earlier stages changed.
- `PROOF ROOT` -- your stage's set proof tree, which every path, `addresses find`, `mark`,
  `check`, and `proof --copy` resolves against: equal to `MANUSCRIPT ROOT` at the first stage,
  and `<run-dir>/root<stage>` with earlier stages' decided changes set at a later stage.
- `PROOF VIEWS` -- `<run-dir>/views<stage>` holding `.diff`/`.diff3` comparison views for
  earlier stages' decided changes, or `NONE` at the first stage.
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
- `SCRATCH DIR` -- your own directory outside the repo root for `@path` prose files and
  temporary `proof --copy` bundles.
- `FREEFORM DIR` -- your own directory for freeform work (`files/<path>` and `findings.json`),
  and `FREEFORM SHEET` -- the path of `references/freeform.md`; both are given only when your
  binder lists a freeform file.

Read the binder and the copy from their paths. When your edit copy is missing from the packet,
say so and stop.

Every command below runs `"<python>"` and `"<skill>/scripts/comment-review.py"` from the repo root.

## How you work

1. **Read your binder end to end.** Rule on every review place in it with one of
   the seven instructions. File each ruling with its own invocation of `mark`.
2. **Open the code for every slot.** `raw_text` tells you where the paragraph is; the code
   beside or below it tells you whether it is true. The file you open is the one in `PROOF ROOT`,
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
"<python>" "<skill>/scripts/comment-review.py" addresses find --repo "<PROOF ROOT>" --file "<path>" --line LINE --series a|b|c|f
```

It prints one line per place: its address and its anchor. Your binder holds only the places
that hold prose; the command reads the file, so it answers for the places the binder leaves out,
and a mark may cite them. No line number reaches the module's documentation and front matter,
asked with `--line '<module>'`, or the closing gap, documentation and back matter, asked with
`--line '<eof>'`. One answer can name more than one place, as a line number with `--series f`
names both of the file's own; choose between them by address. You ask with a line and answer
with an address.

Your copy carries no `f` slot (`f` places are frontmatter or backmatter, never seeded in
`BINDER`). Any role may look up an `f` place with `addresses find --series f` to mark it
`clean` or `query`. Only `ownership-context` (at stage `4a`) may `move` prose out of or into
an `f` place, which asks the author via `[[matter_approval]]` before `collate` accepts it. No
other role may `move` touching an `f` place, and no role, turn rewrite, or copy-chief `recast`
may edit an `f` place in place.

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
| `claim` | an object whose keys your instruction sets -- the table below. The key naming the existing sentence is checked against the page's text at that address |
| `reason` | what you derived from the sources, and why the claim is wrong -- one sentence |
| `sources` | one `{ "cite": "path@cue or path:line", "verbatim": "the text at it", "ran": "the command" }` per place you examined (`ran` optional) |
| `change` | for `drop`, `correct` and `patch`, the paragraph as raw text with this one ruling applied (indentation and comment markers as on disk); for `add`, the text that arrives; for `move`, the snippet leaving the origin |

### Filing a ruling

One invocation per ruling:

```bash
"<python>" "<skill>/scripts/comment-review.py" mark --edit-copy "<EDIT COPY>" --repo "<PROOF ROOT>" \
  --address <the slot's address> --instruction correct \
  --false 'the clause as it stands' --true 'the clause as it should read' \
  --reason 'what you derived, and why the claim is wrong' \
  --cite path:line --ran 'the command that settled it'
```

- **The claim's keys are flags by name**: `--false --true` for `correct`, `--from --to` for
  `patch` and `move`, `--drop` for `drop`, `--missing --anchor` for `add`, `--shape --attempted
  --settles` for `query`. `mark` names any flag the instruction lacks or does not take.
- **`change` is built for you** for `correct`, `patch` and `drop` by substituting or removing
  the clause you quote inside `raw_text`; quote a clause that appears in the paragraph exactly
  once. All three also accept an explicit `--change` override (for example, when a rewrite
  adjusts surrounding words or wrapping beyond the quoted clause); `clean` and `query` take no
  `--change`.
- **`add` and `move` require `--change`**; `--raw-text` (the destination paragraph keeping every
  word already there and every word of `--change`) is required on every `move` and on an `add`
  at a place already holding prose, omitted or equal on an `add` at an empty place, and
  forbidden on every other instruction.
- **A source is `--cite path@cue` or `--cite path:line`**, repeatable. `--verbatim` and
  `--ran` bind to the `--cite` before them. Without `--verbatim`, `mark` fills it from the
  place's text or anchor (other than `'<module>'` or `'<eof>'`) for `path@cue`, or from that
  exact non-blank 1-based line for `path:line`.
- **A value that spans lines is a file**: write it under `SCRATCH DIR` with your file-write tool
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

- **`claim` and `change` state the same edit twice**: for `correct`, `patch` and `drop`, they
  state the edit against the page's base paragraph (for `add` and `move`, `--raw-text` holds
  every word of the destination base plus every word of `--change`).
- **One mark makes one edit.** Three edits to one paragraph are three marks, each showing the
  paragraph with its own edit alone. Each reads unfinished on its own, and the copy chief
  composes them.
- **Every source `verbatim` is verified**: a `path@cue` cite must be spelled as printed, with
  `verbatim` in its text or anchor (other than `'<module>'` or `'<eof>'`); a `path:line` cite
  must start `verbatim` on that exact 1-based line (matching consecutive lines when
  multi-line). Cite every site you opened -- a claim often needs the definition and its
  callers.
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

A count standing in for the things it counts, or a passive that drops or delays the actor, is a
`patch`: name the things, and the actor first.

### `add`

An `add` cites the empty place the prose belongs in, and its finding is a constraint the code
holds that no prose states. Ask `addresses find --line` with the 1-based line number (or
`'<module>'` / `'<eof>'`) and file the mark at the returned address. A seeded slot's `anchor`
field is the line of code at that line (such as `def compute_rates(plan, period):`), whereas
`add`'s `--anchor` flag (`claim.anchor`) takes the owning declaration's symbol identifier in
backticks -- e.g. "`compute_rates`", or "`<module>`" for module-level prose.

### `move`

One instruction for every relocation; the destination carries where. `--from` is the origin's
address and `--to` the destination's, asked for the same way as an `add`'s. `--change` is the
snippet that leaves, appearing in the origin exactly once, and `--raw-text` is the destination
paragraph as it will read:

```bash
"<python>" "<skill>/scripts/comment-review.py" mark --edit-copy "<EDIT COPY>" --repo "<PROOF ROOT>" \
  --address <the origin> --instruction move --from <the origin> --to <the destination> \
  --change '@<SCRATCH DIR>/snippet.txt' --raw-text '@<SCRATCH DIR>/destination.txt' \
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

- `outside-my-role` -- file this **only** when every sentence in the paragraph makes claims
  strictly outside your role file's remit and zero claims inside it (for example: line-local
  bound arithmetic with no module-argument or caller-fence bearing when you are
  `module-context`; module-surface or multi-function cohesion with no local state, constraint, or
  example claim when you are `block-context`). `ownership-context` judges anchoring on every
  paragraph, so a paragraph's subject never puts its anchoring outside `ownership-context`'s
  remit. When a paragraph holds at least one claim inside your remit alongside claims outside it,
  rule on the claim(s) in your remit (`clean`, `correct`, `patch`, `drop`, `move`, or another
  `query` shape) rather than `outside-my-role`. Never file `clean` on a paragraph you did not
  verify because its claims belong to another role; `clean` certifies every claim in your remit
  was checked against the code. When filing `outside-my-role`, cite and quote the code line that
  fixes the paragraph's subject, and state in `reason` what remit axis your role file excludes
  and which scope owns that claim.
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
`[[code_concern]]` entry in `human.toml` keyed by `at` (holding every asking role's claim
under `asked`); each asking role receives that shared entry and replaces its `query` via `mark`
(or `diff_mark` in a turn), and the copy chief rules on any resulting divergence at stage 5.

## A freeform file

A file your binder lists under `freeform` follows `FREEFORM SHEET`, which your packet names whenever
your binder lists one.

## When you are sent a batch

A run that takes turns sends each role a batch: one slot for every carried-forward place the
role owes. Your turn packet hands you `BATCH` (your shard's or role's sent turn batch), your
`role`, `MANUSCRIPT ROOT`, `PROOF ROOT`, `PROOF VIEWS`, `SCRATCH DIR`, and `ANSWERS OUT` (`<ANSWERS>`, the path `diff_mark`
writes in `{ "<role>": [ ... ] }` shape). Never hand-edit `ANSWERS OUT` with a file-write tool;
inspect and answer every slot solely with `diff_mark`:

1. **Inspect your sent slots.** Each `escalation` and `composition` slot carries `sides` and,
   when `sides` is non-empty, a three-way `diff3` view showing `<<<<<<< conflict`,
   `||||||| base`, each role's side separated by `======= <role>`, and `>>>>>>> end`. Each
   `composition` slot also carries the composed `raw_text` (check any `<path>.diff3` under
   `PROOF VIEWS` when earlier stages composed edits). Each `placement` slot carries `address`,
   `to`, and `movers` with each mover's `snippet` and arrival `raw_text`.

   ```bash
   "<python>" "<skill>/scripts/comment-review.py" diff_mark --sent "<BATCH>" --role <your role> --show
   ```

   Narrow to one slot with `--address <address>` and, for a placement, `--to <destination>`.

2. **File one validated answer per slot with `diff_mark`.** Write multi-line `--change` or
   `--reason` to a file under `SCRATCH DIR` and pass `'@<path>'`, single-quoted:

   ```bash
   "<python>" "<skill>/scripts/comment-review.py" diff_mark --sent "<BATCH>" --answers "<ANSWERS>" \
     --role <your role> --address <address> [--to <destination>] --instruction <instruction> \
     [--side <other role>] [--change '@<SCRATCH DIR>/answer.txt'] \
     [--shape <shape> --attempted '<what you tried>' --settles '<what settles it>'] \
     --reason '<why>' [--cite <path@cue|path:line> [--ran '<command>']] [--repo "<PROOF ROOT>"] [--append]
   ```

   By default `diff_mark` writes or replaces your answer at that slot in the batch's slot order.
   Pass `--append` to file a second composable sentence rewrite on the same slot (contradictory
   answers at one slot -- two rewrites changing the same words, a `clean` beside a rewrite, or
   `hold` beside `withdraw` -- are refused), or `--clear` (with `--sent`, `--answers`, `--role`,
   `--address`, and optional `--to`) to clear your answer(s) at a slot before re-filing.

3. **Answer each question type:**
   - **`escalation`**: asks whether your finding still stands after seeing the three-way `diff3`
     conflict view (`||||||| base` against every proposing role's side). File `--reason` and one
     of:
     - `hold` -- keeps your side as proposed;
     - `withdraw` -- takes your proposal back;
     - `agree --side <other role>` -- adopts another proposing role's side on that slot verbatim;
     - `correct` or `patch` -- proposes an updated whole paragraph via `--change` (`'@<path>'`)
       with `--cite` resolving against `PROOF ROOT`.
   - **`composition`**: asks whether the composed `raw_text` reads right against the base text
     and each role's side (checking for doubled words, broken pointers, or dropped qualifiers
     where edits met). File `--reason` and:
     - `clean` with `--cite` when the composed paragraph is true and whole (or agrees with
       another role's `add` at an empty place);
     - `query` with `--shape`, `--attempted`, and `--settles` (`outside-my-role` or
       `unable-to-determine` abstains at another role's `add`; `human-review-necessary` asks the
       author);
     - `withdraw` with `--reason` (only by a role holding a side at this place, and not at an
       agreed move endpoint -- withdraw on `placement` instead);
     - `correct` or `patch` with `--change` (`'@<path>'`, the whole updated paragraph as raw
       text, no claim keys) and `--cite`.
   - **`placement`**: asks whether a move belongs at its destination (`--address <origin> --to
     <destination>`). Read both ends in `PROOF ROOT` before answering with `--reason` and one of:

     | answer | who gives it | what it does |
     | --- | --- | --- |
     | `agree` | any role sent the slot | accepts the placement |
     | `stet` | any role sent the slot | refuses the placement; the copy chief rules the move |
     | `withdraw` | a role that filed the move | withdraws the move |
     | `query` | any role sent the slot | `human-review-necessary` goes to the author; the other two shapes abstain |

4. **Check your answers before returning:**

   ```bash
   "<python>" "<skill>/scripts/comment-review.py" check --answers "<ANSWERS>" --sent "<BATCH>" --role <your role> --repo "<PROOF ROOT>"
   ```

## Before you return: run the check

Check your copy from the repo root:

```bash
"<python>" "<skill>/scripts/comment-review.py" check --edit-copy "<EDIT COPY>" --binder "<BINDER>" --repo "<PROOF ROOT>"
```

It names every slot still `null`, every mark that will not read, every `claim` quoting a
sentence outside its paragraph, and every cite that does not resolve or match. Fix the copy and run
it again until it exits 0 or 5. Exit 2 from `check` or `mark` means an input will not read, and
no mark corrects it: hand the copy back to the task agent with the lines printed, and mark
nothing more.

Whenever your marks change any page (on exit 0, or on exit 5 while human queries are pending),
pull and read your own proof before returning:

```bash
"<python>" "<skill>/scripts/comment-review.py" proof --copy "<EDIT COPY>" --repo "<PROOF ROOT>" --out "<SCRATCH DIR>/proof"
```

Use `<SCRATCH DIR>/proof` (or another fresh directory under `SCRATCH DIR` on a later preview) as
`--out`, removing temporary proof output before returning. Inside that directory, read
`views/<path>.diff` (every changed paragraph's diff against its base, plus any pending human
queries) and, when two or more marks compose on one paragraph, `views/<path>.diff3` (base, each
mark's side, and the composed paragraph) alongside the set page in `pages/<path>`. Check for
misplaced delimiter or quote boundaries, doubled or orphaned words, broken pointers, or spacing
slips at `drop` boundaries. Withdraw and re-mark any defective mark, re-run `check`, and pull a
fresh `proof --copy` until the comparison views read right before returning the copy.

Exit 5 means human input is pending: a `human-review-necessary` query or `[[matter_approval]]`
for an `ownership-context` `move` touching an `f` place. After checking and inspecting your
proof views whenever your marks change any page, hand the copy back so the task agent can ask
the author.

For a batch's answers:

```bash
"<python>" "<skill>/scripts/comment-review.py" check --answers "<ANSWERS>" --sent "<BATCH>" --role <your role> --repo "<PROOF ROOT>"
```

`check --edit-copy` and `check --answers` read their cites against `PROOF ROOT`, as `mark` and
`diff_mark` do.
`check --answers` also pairs each answer to the slot you were sent and reads it against that
slot's question. Run it until it exits 0 or 5.

**When the task agent hands you the author's answer to your query** -- a `[[question]]` entry
naming your role, `at`, and question, or a `[[code_concern]]` entry keyed by `at` whose `asked`
list includes your role and question -- replace that query with the ruling the answer settles.
In a copy, run
`mark --edit-copy "<EDIT COPY>" --withdraw --address <at> --instruction query` and file the ruling the answer settles;
in a batch, replace that slot's answer with `diff_mark` (without `--append`, or `--clear` then
`diff_mark`). Then run the check (and, for a copy, proof) steps again.
