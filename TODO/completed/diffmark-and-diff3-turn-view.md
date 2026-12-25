# Restore DiffMark CLI answers with base-included diff3 turn views

```
Status:   closed
Progress: 3 of 3 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-12-25 (intent-subversion audit (2026-12-25))
```

## Objective

The original turn design (`docs/decision-log.md` `Process: #20`, `#33`, and
`docs/the-turn.md:14-26`) specified that disagreements collected at `collate` go
out in one batch carrying `diff3` conflict views (`||||||| base` plus each
role's side) so reviewers see exact changed spans rather than diffing full
paragraphs by eye, and rule on them with a `DiffMark` CLI action.

During the middle rebuild (`0e2ff82a`), `desk/diff_mark.py` was removed and
`flows/bus.py` (`_turn_slots`) replaced `diff3` conflict hunks with raw
full-text `sides` dictionaries in JSON. Although
`rebuilt-middle-final-review.md` `T32` explicitly preserved `differences.diff3`
for `a-conflict-has-no-rendering.md` `T5` ("Send the diff3 view as the default
text for reviewer escalations"), it remained unwired and was deleted three days
later (`Process: #418`, `f81ad323`). `differences.diff3` now exists again for
`proof_views.py` (`Process: #429`), yet turn batches still omit `diff3` views,
reviewers have no `DiffMark` CLI command, and `escalation` offers no answer to
adopt another role's side (causing 41 mutual withdrawals to revert to defective
`original` text in a 98-page run; see `large-run-findings.md` `T1`--`T2`).

## Tasks

- [x] T1 | Embedded differences.diff3 conflict views with base in contested turn batch Slots; test_answers and test_bus passed | cb8e5de2c3611d3a676f9499a2e3a7e2ed44f7b5 | Render
      diff3 conflict views with base text in turn batch slots
        > 2026-12-25 Check: contested batch slots carry base-included diff3 hunks
- [x] T2 | Added diff_mark CLI (--show, filing, --append, --clear) reusing @path expansion and --cite auto-verbatim completion; test_diff_mark passed | 071e33bca837cc0268622ac082709914d56fad11 | Restore
      DiffMark CLI command for answering turn batch slots
        > 2026-12-25 Check: reviewers answer turn slots via CLI without raw JSON
- [x] T3 | Extended AgreeAnswer to Question.ESCALATION with claim.side and SideEffect.ADOPTS; test_answers, test_passes, and test_bus passed | cb8e5de2c3611d3a676f9499a2e3a7e2ed44f7b5 | Support
      side-adopting DiffMark answers on contested escalations
        > 2026-12-25 Check: a role adopts another role side without mutual withdrawal
