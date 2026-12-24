# A reviewer proof shows no comparison

```
Status:   closed
Progress: 6 of 6 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-11-26 (Roy, 2026-11-26 run review)
```

## Objective

A reviewer cannot see the page its marks would write in a form it can compare,
so merge damage reaches the copy chief. `proof --copy` exists, but the reviewer
brief offers it as optional (`reviewer-brief.md`, "To read a paragraph as your
marks would leave it"), and it sets the page without showing what changed.
Nothing shows a reviewer the composed text beside its own.

Measured on a real run (82 pages, four roles, one turn): before any reviewer
read the composed text, the turn found a sentence placed after a docstring's
closing quotes (a syntax error), doubled words ("the the ... tests tests"), a
worked example still using a superseded number, a pointer to a dropped
paragraph, and stray spaces before punctuation where a drop met an edit. Several
reviewers could not proof at all, because `proof` refuses a copy holding a human
query, and they read the raw `change` text instead.

Roy, 2026-11-26: bring back the DiffMark and diff3 as part of setting the proof,
for comparison, and they must be able to be set. This reverses decision-log.md
#418, which deleted `differences.diff3` on 2026-11-24.

`proof` sets both views the way it sets a page, beside the set page, for every
paragraph the copy's marks change. It sets them for a copy that still holds a
human query, marking the queried places as pending rather than refusing the
copy. The reviewer runs `check` first, so the marks are known to read, and once
it passes sets the proof and reads both views before returning the copy.

## Why: two cases from that run, with the names substituted

**A one-role slip the DiffMark view shows.** A role filed an `add` to a module
docstring. The added sentence landed after the closing quotes, which is a syntax
error. Today the reviewer sees only its `change` text, which reads as a correct
sentence. The DiffMark view (base against the reviewer's own text) shows where
it lands:

```diff
 """The cache's eviction sweep: age, size, grouping and order.

 Entries expire with no reads, only a write refreshes an entry, and the
 result does not depend on input order.
-"""
+""" A first entry with no size, mixed tenant
+ids and an unparseable timestamp are refused.
```

The reviewer moves the sentence inside the quotes before returning the copy, and
no other role has to catch it at the turn.

**A two-role merge only the diff3 view shows.** Two roles each rewrote the same
citation, one adding the directory and one widening the test name. Each role's
own text is right. The composition is not:

```text
<<<<<<< role A
    overshoot downward -- see the test_retry_* tests in tests/test_client.py, where it
||||||| base
    overshoot downward -- see test_retry in test_client.py, where it
=======
    overshoot downward -- see the test_retry_* tests in test_client.py, where it
>>>>>>> role B
composed:
    overshoot downward -- see the the test_retry_* tests tests in tests/test_client.py, where it
```

Neither role's DiffMark view shows "the the ... tests tests"; only base, both
sides and the composition together do. With the diff3 view set at the turn, the
role reading the slot sees the doubled words and answers `correct` with one
clean line. That run had to find this by a reviewer happening to read the
composed text closely.

## Tasks

- [x] T1 | Reversal of #418 recorded in Process #429 | 52c0301234ba8854aa3cb0b546b294e608d3e382 | Record
      the ruling that reverses decision-log #418
- [x] T2 | Restored differences.diff3 with autojunk=False and restored round-trip tests | a8dc59d9330237cd8c49a42e5aabf4efe027cbfc | Restore
      differences.diff3 from before f81ad323
- [x] T3 | Rendered per-page .diff DiffMark views beside set pages in proof | a8dc59d9330237cd8c49a42e5aabf4efe027cbfc | Render
      the DiffMark view of each changed paragraph in proof
- [x] T4 | Rendered per-page .diff3 views for composed paragraphs in proof | a8dc59d9330237cd8c49a42e5aabf4efe027cbfc | Render
      the diff3 view of each composed paragraph in proof
- [x] T5 | Made proof --copy and .diff/.diff3 inspection required after check | b143f47c | Make
      proof a required reviewer step after check
- [x] T6 | Set proof --copy comparison views marking open human queries as pending | a8dc59d9330237cd8c49a42e5aabf4efe027cbfc | Set
      a proof for a copy that holds a human query
