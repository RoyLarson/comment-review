# Repair 0.2.4 backend defects from code-review max

```
Status:   closed
Progress: 21 of 21 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-12-26 (code-review max (2026-12-26))
```

## Objective

Repair 0.2.4 backend correctness defects surfaced by the whole-branch
code-review max pass across move disposition evaluation, multi-mover snippets,
comment composition, turn answer admission, freeform cue lookups, stage
lifecycle rollback ordering, ancestor ChiefCopy checks, lost sentence survival,
missing checkout roots, git raw byte decoding, Windows path escape checks, and
shipped docstrings.

## Tasks

- [x] T1 | prior_ends keeps Placement.CONTESTED into _ruled; 6 tests pass | 1719caa0 | Fix
      prior-stage move contestation under move disposition
- [x] T2 | _chief_moves emits one ChiefMove per distinct mover snippet | 1719caa0 | Flag
      multi-mover moves subtracting distinct origin snippets
- [x] T3 | _on_dispositions refuses same-batch endpoint rulings on move flips | 1719caa0 | Refuse
      same-batch endpoint rulings when a move taken_side flips
- [x] T4 | valid_edited_envs checked; fallback enforces syntax projection | aa87e430 | Hoist
      unparsed side fallback above envelope comparison in compose_comment
- [x] T5 | Mixed VERBATIM and prose runs raise CannotCompose; 2 tests pass | aa87e430 | Route
      mixed VERBATIM prose runs to line compose in compose_comment
- [x] T6 | _compose_tokens splits solely on LINE_BREAK via lines_keepends | aa87e430 | Split
      lines with constants.line_spans in _compose_tokens
- [x] T7 | unified splits solely on LINE_BREAK via lines_keepends | aa87e430 | Split
      lines with constants.line_spans in unified
- [x] T8 | slot_anchor enforced; allow_unsent_templates scoped to check/human | 66996a2b | Take
      turn answer anchors from sent slots while scoping template skips
- [x] T9 | _cue_lookup_for and proof_cue_lookup propagate admission refusals | 66996a2b | Return
      reading-context admission errors from freeform cue lookups
- [x] T10 | freeform --clear runs before line bounds; diff_mark checks symlinks | 66996a2b | Clear
      freeform entries before line bounds while guarding symlinks
- [x] T11 | root and jacket_file forwarded; partial markers and missing root refused | 75440cc1 | Thread
      checkout root with jacket path into refresh_stage_proof
- [x] T12 | discard checks left early; original_binder guarded; dir scope contained | 75440cc1 | Guard
      stage discard rollback ordering with directory scope containment
- [x] T13 | Corrupt ancestor ChiefCopy and manuscript --out refused in proof --copy | 75440cc1 | Refuse
      corrupted ancestor ChiefCopy files with manuscript out overlap
- [x] T14 | UnreadableOverlay raised on unparseable reader-backed draft pages | 961d117e | Report
      UnreadableOverlay on unparsed page drafts in lost_sentences
- [x] T15 | freeform moved_to survival scoped via freeform_comment_block_at | 961d117e | Scope
      freeform move survival in lost_sentences to moved origin prose
- [x] T16 | Missing checkout roots refused across turn, human, check, diff_mark | 961d117e | Refuse
      missing checkout roots across turn answer commands
- [x] T17 | machine.repo.git decodes raw bytes strictly with text=False | 04c0d937 | Read
      git stdout as raw UTF-8 bytes without universal newlines
- [x] T18 | can_escape and jacket._stored enforce PureWindowsPath checks | 04c0d937 | Guard
      PureWindowsPath drive paths in path escape helpers
- [x] T19 | topology.compose refuses bool values with ValueError | 04c0d937 | Refuse
      boolean compose caps in topology parsing
- [x] T20 | Removed decision-log citation from MoveMark refusal message | 04c0d937 | Remove
      shipped mark citation from desk docstrings
- [x] T21 | Updated ChiefCopy and transcribe_chief docstrings in desk | 04c0d937 | Update
      ChiefCopy prose in desk docstrings
