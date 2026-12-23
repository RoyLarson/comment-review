---
paths:
  - "src/**"
  - "plugins/**"
---

# Shipped-code rules
## Shipped-code constraints

Shipped Python must be generic: do not hardcode paths or assume directory
names. Do not hardcode a cap in a script when the skill's prose states
that the skill has no cap of its own.

Anything under `plugins/` is copied into other people's `.claude/` and formatted by their
ruff config, not this repo's -- a repo targeting a newer `target-version` can rewrite valid
syntax (e.g. `except (A, B):` -> PEP 758 unparenthesised form) into a `SyntaxError` on an older
interpreter, and the author of this repo never sees the failure. Consequences enforced in this
codebase:

- No `except` clause in a shipped file holds a tuple literal -- every exception tuple is bound to
  a name (e.g. `READ_ERRORS`, `PARSE_ERRORS`) so there is nothing for a formatter to rewrite.
  A `noqa` was tried and does not hold, because it suppresses the report, not the rewrite.
- `pyproject.toml`'s `target-version = "py311"` protects *this repo's own* formatting only; it
  cannot protect a file after it has been copied elsewhere -- `scripts/check_shipped_syntax.py`
  is the actual floor check, and it must be run after `ruff format`.

## Standard library only

The stdlib-only rule is about `plugins/` alone. Only `plugins/` is copied
into someone else's `.claude/`, and it imports nothing but the standard library.
`tests/` never leaves this repo, and `pytest`, `ruff` and `ty` are pinned dev
dependencies that run against it. What the rule forbids is a third-party import
in a shipped file, enforced by `tests/gates/test_shipped_imports.py` -- including
`TestTheCheckItselfFires`, which proves the check can fail.

## `plugins/` is rebuilt at release

The shipped-syntax check reads `src/`, which the formatter changes.
Rebuild and commit `plugins/` only at release, using the cut-a-release
skill. The source and generated output are not required to match
between releases.

Any change under `plugins/` after a tag needs a new version, and a tag someone has measured
against is never moved -- cut the next number instead. The plugin cache keys its directory on
the `version` field, so a second tree installed under the same number overwrites the first.

## Shipped prose states what the code does now

A shipped file states what the code does now. A ruling quoted in the words it was made in is
history, and history is in the git commits for whoever wants it. A quotation is not an
exemption.

**A citation is the same prose one indirection along.** Pointing a comment at an entry that
holds the old wording keeps the history in reach of the code, which is the thing the rule exists
to stop. The comment states the rule and the reason it is that way; neither needs a date, an
attribution or a link.

**The cost of the alternative is the mechanism `README.md`'s "Why" records:** a dead term is a
context anchor, and quotation marks do not stop a word reaching an LLM's attention. A human
reads the marks and discounts the word, which is exactly the imprecision an agent does not
share.
