---
paths:
  - "src/comment_review/**"
---

# Design rules

## What every addition must answer

Two questions, asked of every field, flag, function and module before it is written:

| | |
| --- | --- |
| necessary | is this needed to make the system correct |
| purposeful | does it serve an actual purpose that is not already served |

Write the answer down before the code: a `T` names the work and a `P` names the step, so a
piece's purpose is on the record before anyone implements it. A purpose first stated in a
review is produced by looking at the code, so it can only agree with it. A field becomes
necessary when something would otherwise be wrong, not by being wired.

## A carryover costs when new design is built onto it

A field left over from a replaced design costs nothing at rest. It is a defect once a current
design is being shaped around it, whatever its reader count says, because the design that grew
on it then reads as evidence for it. Let it drop.

## Areas are isolated: an end or the middle reaches down, never across

The packages fall into areas, and each area imports only what this table allows. Isolation
keeps each area's concepts in one place, so work in one area does not have to learn another's
rules. It is required, and `tests/test_areas.py` enforces it: an import across areas fails the
gate unless it is on the gate's known list, and an entry on that list is a defect to remove,
not a permission.

| area | packages | may import |
| --- | --- | --- |
| machine | `machine` -- the checkout's I/O, nothing else | `exceptions` only |
| leaf | `reading`, `differences`, `constants`, `exceptions` | other leaves only |
| index | `concordance` | a leaf; flows read it |
| read end | `binder` | a leaf |
| middle | `desk` | a leaf |
| write end | `docket`, `results` | a leaf |
| flow | `flows` | anything; **the only area that imports `machine`** |
| command line | `commands` | `flows` and the leaves: a command turns its arguments into a flow's inputs |

`concordance` builds a cross-reference index once for the run; where that index lives, beside
the binder or in a structure of its own, is still open.

- **Down to a leaf is one definition with several readers; across is two areas that must
  then agree**, and the rule ends up stated twice, with one copy going stale.
- **A flow builds a container from its parts, or hands a container what it needs to build
  itself.** No third module builds another area's container.
- **A type is coupling too.** A function that needs another area's object does not import
  its type: the reading side declares a `Protocol` of exactly what it reads, and `ty`
  checks every caller against it. When `ty` reports a mismatch, the fix belongs on the
  reader's side -- its `Protocol` states what it reads -- never an import of the other
  area's type to make the check pass.

-> [`decision-log.md`](../../docs/decision-log.md), *Process*.

## Follow the field to what finally consumes it

Take each read, and ask what the last thing in the chain does with the value. If every
terminus reconstructs something the system already holds, the field is a copy. Counting
readers stops at the first hop and answers nothing. Trace the chain, which is a reading; do
not turn this rule into a self-check.
