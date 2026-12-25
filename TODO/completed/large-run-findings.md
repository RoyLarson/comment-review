# What a 98-page run showed

```
Status:   closed
Progress: 11 of 11 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-12-25 (live run observation (2026-12-25))
```

## Objective

A live run of 0.2.4-beta.13 over an external repository reviewed 105 Python
files, 1,598 places, with 16 agents at stage 4a and 48 at stage 4c, a cap of 6
and one turn. It changed 98 pages, and `prove_unchanged` proved the code of
each. These are the faults it showed that no other TODO holds.
`copy-chief-final-edit-copy.md` holds the chief's missing edit copy,
`git-operations-in-the-middle.md` the token merge that joined sides into doubled
text, and `mark-defects.md` T4 the ambiguous `--withdraw`.

- **A withdrawal by every role restores the text each of them marked.** Of 388 places
  sent to the turn, 41 came back as `decided <place>: original`, because each role had
  withdrawn in favor of another's text and the other had withdrawn too. A withdrawal
  cannot name the side it prefers, so the preference stood only in the agents'
  reports. Nothing in the output tells these places from ones where the original was
  judged right. The chief found them with a script and restored them by hand.
- **Line breaks alone make a dispute.** 27 of the 70 places still contested after the
  turn held the same words, wrapped at different columns.
- **The compositor sets a blank line above an added comment wherever the place owned
  no leading.** `results/compositor.py` (`adding_a_gap`) needs it only where the
  comment would be read as front matter. In a function body it leaves a stray blank
  line, and 9 of the 98 pages failed the formatter their originals passed.
- **`stage open` refuses over any file in the checkout.**
  `flows/stage.py` `_verify_checkout_unchanged` compares every tracked file and every
  unignored untracked one, by raw bytes. Filing an answered code concern on a board
  inside the repository stopped stage 4c, and so did a checkout that changed only
  line endings.
- **A clean branch with no upstream has an empty scope.** SKILL.md stage 1 then scopes
  from uncommitted changes, and there are none.
- **A turn sends a role's whole batch to one agent.** One role's batch held 319 places.
  Split by page over the 48 agents that had read those pages, 857 answers took about
  two and a half minutes. The split and the join were done with a script.
- **`outside-my-role` is read two ways.** Eight copies of one role filed from 14 to 31
  such queries, and at least two others filed none.

## Tasks

- [x] T1 | Carried all-withdrawn changed places forward as State.CONTESTED owed to copy-chief preserving sides; test_passes and test_bus passed | cb8e5de2c3611d3a676f9499a2e3a7e2ed44f7b5 | Carry
      a place forward where every role that changed it withdrew
        > 2026-12-25 Check: such a place is named for the chief, not decided as original
- [x] T2 | Recorded side-adopting escalation agree (claim.side) on MasterProof place answers; test_passes and test_bus passed | cb8e5de2c3611d3a676f9499a2e3a7e2ed44f7b5 | Record
      which side a withdrawing role prefers
        > 2026-12-25 Check: an answer can name a side, and the proof shows it
- [x] T3 | Unified soft prose line-wrap differences in desk.evaluate.passes._from_sides while preserving structural breaks; test_passes passed | 389797b7 | Merge
      sides that differ only in line breaks
        > 2026-12-25 Check: two wraps of the same words are decided, not contested
- [x] T4 | Restricted added-gap blank lines to head-of-file matter boundary in compositor._set; focused compositor/galley/proof_setter tests passed | 9ec4ae9c | Set
      a blank line above an added comment only beside front matter
        > 2026-12-25 Check: a page a formatter passed still passes once it is set
- [x] T5 | Narrowed stage open and replay checkout comparison to jacket.scope plus earlier-docket written pages | 5742c5c3 | Narrow
      the changed-file check of `stage open` to the run's files
        > 2026-12-25 Check: a stage opens after a change to a file outside the run
- [-] T6 | Process #443: reviewed tree stays byte-identical; superseded by copy-chief-final-edit-copy.md T15 | 53fef331 | Accept
      a file whose line endings alone changed at `stage open`
        > 2026-12-25 Check: a file rewritten from CRLF to LF does not stop a stage
- [-] T7 | Reissued as T10 in plainer words | 378748f7 | Add a scope rule for a
      clean branch with no upstream to SKILL.md
        > 2026-12-25 Check: that branch is scoped from the default branch, not empty
- [x] T8 | Dealt per-shard turn batch files by EditCopy pages and joined disjoint repeated --answers files in turn; test_collate_command and test_turn_command passed | 071e33bca837cc0268622ac082709914d56fad11 | Split
      a role's turn batch between several agents
        > 2026-12-25 Check: `stage` deals a batch by page, and `turn` joins the answers
- [-] T9 | Process #441: moved to agent-stage-and-tool-contracts.md T6 (Owner: agents) | 84435953 | Define
      when a role files an `outside-my-role` query
        > 2026-12-25 Check: two agents of one role read the rule the same way
- [-] T10 | Process #441: moved to task-agent-proactive-edits.md T6 (Owner: agents) | 84435953 | State
      the scope of a clean branch with no upstream in SKILL.md
        > 2026-12-25 Check: that branch is scoped from the default branch, not empty
- [x] T11 | Flattened nested conditionals in desk.evaluate.passes using early-return guards and match/case; 348 focused tests passed | e4ad0adb433bcdaaacdcf8abc6dab3e90dd40646 | Rewrite
      nested conditionals in passes.py using early returns plus match
        > 2026-12-25 Check: passes.py flattens nested branches; test_passes passes
