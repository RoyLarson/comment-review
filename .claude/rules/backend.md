---
paths:
  - "src/comment_review/**"
  - "tests/**"
---

# Backend rules
## The skill's stages

Stages 4-6 operate on binders, edit copies, and other JSON or in-memory records.
They do not read or modify source pages. Source pages are opened only by
gather and the write chain.

The middle takes a binder and the returned `edit_copy`s, folds them into a
master proof, and `flows.chief_copy.synthesize_chief_copy` builds the post-fold
`ChiefCopy`. The write end transcribes that `ChiefCopy` through
`flows.transcribe.transcribe_chief` into a docket (`transcribe_copy` remains
for single-role `proof --copy`), and `stage close --chief` builds each stage's
set proof under `<run-dir>/proof_<stage>/`.

So nothing in the middle asks whether a page changed. No drift check, at any granularity: a
`raw_text` comparison and a `sha` comparison are the same question, and the middle has no stake in
the answer because it is not editing the tree. The idea is inherited from a prototype that
edited as it went -- it could not address or compose a page, so it had to care. Nothing in the
current design does. `decision-log.md Process: #62`.

-> [docs/decision-log.md](../../docs/decision-log.md), *Process*.

## An address holds for one reading of the file

An address says one thing: change the text here and it is set in the right
spot relative to its anchor. Each reading may parse back the comments to
different addresses if surrounding comments or code is inserted or deleted.
The address is specific to the anchor not to the comment. Text set at `a1` may
read back at `a0` when the addresses do not need to express that location.

The invariant is location: where text stands relative to the code, and
relative to the other comments and documents around it. A check compares those.
A changed address is not a defect.

An empty place stays open for writing even when text written there would read
back at another address.

-> [docs/decision-log.md](../../docs/decision-log.md), *Process*: #254.

## Reading

A language's own reader, `reading/python/` or `reading/rust/`, reads its files. Another language
gets a reader when a use case asks for one. Until then its source files are listed as freeform and
never opened, so they hold no places. A named file that is neither stops the gather.

Adding a language means a reader package and a definition file.

Every language carries every definition it needs, and no language ever inherits one.

-> [docs/decision-log.md](../../docs/decision-log.md), *Addressing*.

## The binder -- the only thing the reviewers depend on

The gather binds what the readers return, and lists the freeform paths beside the pages.

-> [docs/decision-log.md](../../docs/decision-log.md), *Addressing*.

## The galley and the compositor

`prove_unchanged` proves the code in each draft is unchanged from the file in the working tree. A
freeform file has no reader, so it answers `UNCHECKED`, and the formatter and compiler are the
check.
