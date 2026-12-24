# The agents files name the new CLI and say how to use it

```
Status:   open
Progress: 99 of 100 tasks closed
Owner:    agents
Requires-Roy: false
Raised:   2026-09-04 (Roy, 2026-09-04, superseding the-flow-lives-in-the-command T4)
```

## Objective

The agents files name the new CLI and say how to use it.

## Tasks

- [-] T1 | SUPERSEDED in part by Process 94 -- SKILL.md runs collate --proof-out --batch-out and cap and puts the unsettlable to the author; turn is out for the baseline, its text is T6 | c1b7268a | Update
      SKILL.md to run collate --proof-out --batch-out, turn and cap, and ask the
      human the unsettlable places. Verify: a hand runs from it
        > 2026-09-04 docs/the-turn.md's one NOT built row; stage-5 T13 also asks it
- [-] T2 | SUPERSEDED in part -- the brief runs check over the copy; over answers is the turn's, T7 | 717a35cb | Update
      reviewer-brief.md so a role runs check over its copy and its answers
      before returning. Verify: the brief names both forms
- [-] T3 | SUPERSEDED -- the turn's answer shapes are the turn experiment's brief, T7 | 717a35cb | Update
      the reviewer brief with the turn's two answer shapes, escalation and
      composition, from check --contract. Verify: none hand-typed
- [x] T4 | RULED Process 94 -- the task agent is the copy chief at the cap; SKILL.md says so | c1b7268a | Decide
      who the copy chief is at the cap, the task agent or a role, so SKILL.md
      can say who writes rulings.json
- [x] T5 | FINISHED -- SKILL.md stage 4 and 5: a refused copy goes back to its role with the printed lines, never repaired | c1b7268a | Update
      SKILL.md so the task agent sends every refused copy or answer back to the
      role that owes it, to be fixed. Verify: the brief says so
        > 2026-09-04 Process 92: the errors stack; the task agent reroutes them
        > 2026-09-04 bound on send-backs: a-coverage-gap-should-go-back T2
- [-] T6 | SUPERSEDED by T23: the command is disposition since f2b8f988 | f2b8f988 | Update
      SKILL.md to run turn between collate and cap, for the experiment after the
      baseline. Verify: a hand with a turn runs from it
- [x] T7 | the brief says what a batch slot takes and how to check it | 3b0314e6 | Update
      reviewer-brief.md with check --answers and the two answer shapes from
      check --contract, for the turn experiment
        > 2026-09-11 check --answers now needs --proof, since 0f01d744
        > 2026-09-12 Roy 2026-09-12: joins set 4, the role's side of the turn
- [x] T8 | SKILL.md packet carries BINDER, LISTING, EDIT COPY as paths; the brief reads from them | d0c1e9b1 | Update
      SKILL.md and the brief so the packet names the binder, the listing and the
      copy by absolute path and a role reads from there
        > 2026-09-05 Process 95: told where binder and marks are, roles read there
- [-] T9 | the role body is the reviewer's system prompt, so the role and remit reach it; Roy 2026-09-05 | 3a82256b | Update
      the four role files so the body opens with the remit the description
      states, in the same words. Verify: grep Your remit hits four
        > 2026-09-05 the description reaches the dispatcher, never the reviewer
- [x] T10 | Ruled #272 and #170: by path | e0a31457 | Decide whether the brief
      and the vocabulary reach a role by path as the binder does, since four
      verbatim pastes did not fit one message
- [-] T11 | Ruling #172: a move's change is a snippet removed from the origin; partial moves are the design | 35d2fcd9 | Update
      reviewer-brief.md's move text to say a move relocates a whole place, never
      part of a paragraph. Verify: the from and to text says so
- [-] T12 | SUPERSEDED by Process 96: an add needs no include-absent binder once the lookup reads the page | 473afdba | Update
      SKILL.md stage 2 to gather with --include-absent, since an add needs an
      address for a gap. Verify: the gather line has the flag
- [-] T13 | Stage 6 is a topology stage (series b,c; cap) seeded by distribute; no listing parse remains (SKILL.md:442-458) | c68a61a4 | Update
      SKILL.md stage 6 to take a paragraph's kind from its binder row, not the
      listing, once the row carries it. Verify: no listing parse
- [x] T14 | SKILL.md and the brief say absent places are looked up | 3a1f14c7 | Update
      SKILL.md and the brief to say absent places are filtered out of the binder
      and are looked up with addresser. Verify: both say so
        > 2026-09-05 waits on binder-defects T22; the text would promise what fails now
        > 2026-09-05 the default filter stays; absent places are noise for a role
        > 2026-09-05 the brief asks by line number, no longer with the line's text
        > 2026-09-05 T22 landed; flag gate red on --anchor: SKILL 367, brief 231
- [x] T15 | FINISHED; the brief says a role may read its own draft with proof --copy | 70965ff4 | Update
      reviewer-brief.md so a role knows it may set its own edit copy with proof
      --copy and read the draft that pulls.
- [x] T16 | SKILL.md 1.9 splits each role per file, at most five files a dispatch, per Process 165 | 56ab05d6 | Update
      SKILL.md 1.9 so the split per role is sized from the binder's place count,
      not fixed at one.
        > 2026-09-07 2026-09-06: 888 places per role over 71 pages exhausted a session.
- [x] T17 | SKILL.md stage 4 lets the roles go out together or one after another, per Process 102 | 23ef6352 | Update
      SKILL.md stage 4 so the roles may be dispatched sequentially: the topology
      and the copies isolate them, not one message.
        > 2026-09-07 decision-log.md Process: #102, Roy 2026-09-07.
- [x] T18 | the packet says the LSP answer is the task agent's probe; a role without the tool settles by grep | 07372c96 | Update
      the packet so the language-server answer says who can call it; three
      reviewers found no LSP tool and fell back to grep
        > 2026-09-07 OneDrive claude-settings/2026-09-07/README.md, Feedback section
- [-] T19 | SUPERSEDED by Addressing: #23 -- the compositor supplies leading, not the role; refiled as T20 | f850c321 | Update
      reviewer-brief.md to teach leading: an existing place's is restored, a
      newly filled place needs its own written
- [x] T20 | the brief asks for no leading blank at either end | 7d2e1834 | Update
      reviewer-brief.md so a role writes no leading blank at either end of a
      change. Verify: the brief asks for none
- [x] T21 | SKILL.md names proof re-read of each drafted page as the compile step; py_compile is gone, per Process 166 | 6a6bd27f | Update
      SKILL.md so the task agent runs a compile step on the set page to verify
      it is set correctly
        > 2026-09-11 Addressing 27; Roy: we can have the task-agent run it
- [x] T22 | the collate exit table carries exit 7's row | 49066f15 | Update
      SKILL.md's collate exit table at :664-670 with a row for that code
        > 2026-09-11 Process 112; waits on collate-command-defects for the number
- [x] T23 | SKILL.md runs turn between collate and disposition when told | 25162cb6 | Update
      SKILL.md to run turn between collate and disposition, for the experiment
      after the baseline. Verify: a hand with a turn runs from it
- [x] T24 | Process 136: CLAUDE.md points to limitations.md instead | d3fe7151 | Decide
      which rule governs new skill prose: CLAUDE.md:376-377's replace-at-budget
      or limitations.md:46's earn-its-context
        > 2026-09-12 a brief quoted CLAUDE.md's; limitations.md has Roy, 2026-08-18
- [x] T25 | re-measured as stored blobs, with what set 4's growth bought | c2e64382 | Update
      docs/limitations.md's size table for SKILL.md and reviewer-brief.md as set
      4 left them
        > 2026-09-12 set 4: SKILL.md 60,979 bytes, reviewer-brief.md 38,688 bytes
- [x] T26 | proof --out holds only the drafted pages, per Process 117 | a2fce3ed | Update
      SKILL.md:885, which says proof's --out holds a full copy of --repo; since
      Process 117 it holds only the docket's pages
        > 2026-09-13 seen reading stage 7a for stage-5 T12
- [x] T27 | FINISHED; the packet names SKILL DIR, the brief's <skill> | f49426a9 | Update
      reviewer-brief.md so <skill> at :126, 271, 580, 592 names a path the
      packet gives a reviewer. Verify: the packet list names it
        > 2026-09-13 from census T14, Process 147
        > 2026-09-13 SKILL.md:610-614 sends a role no path into the plugin
        > 2026-09-14 self-run 2026-09-14: the packet carried the launcher itself
- [x] T28 | verified at HEAD: brief:366-368 and SKILL.md:338-341 both name batch, role, proof and answers path | 393e3585 | Update
      reviewer-brief.md:592-593 so ANSWERS, BATCH and PROOF name what
      SKILL.md:712-713 hands a role. Verify: the two agree
        > 2026-09-13 from census T16, Process 147
- [x] T29 | 7a puts a held move to the author as one move; SKILL.md gives the lines disposition prints | dc06c677 | Update
      SKILL.md 7a so the task agent puts a held move's drop and add to the
      author as one move, per Process 155
- [x] T30 | SKILL.md, the brief and compact.md tell no agent to use a kind or annotations; compact keys on the place | fd846264 | Update
      SKILL.md, reviewer-brief.md and compact.md so no agent is told to use a
      paragraph's kind or annotations, per Process 158
- [x] T31 | stage 7b has proof set the approved text in temporary files for the author to diff | 6277bdd8 | Update
      SKILL.md and write.md so stage 7b writes the approved text to temporary
      files for the author to diff, per Process 159
- [x] T32 | SKILL.md, the brief and write.md match the CLI: 16 changes, merged at 626017b7 | 626017b7 | Update
      SKILL.md, reviewer-brief.md and write.md so every command, flag, exit code
      and output they name matches the CLI
- [x] T33 | write.md runs no prove_unchanged at 7b and restores no edit on its result | 6277bdd8 | Update
      write.md so stage 7b runs no prove_unchanged check and restores no edit on
      its result, per Process 160
- [x] T34 | comment-review-compact.md names no kind: its input is address and anchor, its procedure a place table | 23acf5cc | Update
      comment-review-compact.md so it names no paragraph kind, no refusal of an
      unresolved kind and no kind table, per Process 158
- [x] T35 | comment-review-review.md reads the proof as set, each page proof drafted, before the author rules | c8f0eb60 | Update
      comment-review-review.md so the review reads the galley before 7a, not
      each file WRITE changed, per Process 144
- [x] T36 | the vocabulary annotation is a type annotation in code, and mark no longer names annotations, per Process 158 | 9f488535 | Update
      vocabulary.toml's annotation definition so it is true of what the roles
      are handed, per Process 158
- [x] T37 | the skill description says what the human approves is set in temporary files to diff, per Process 159 | d66af29d | Update
      the skill's front-matter description so the task agent does not apply the
      approved text, per Process 159
- [x] T38 | the language-server section writes nothing into the binder; the task agent uses the server itself | fe0aed64 | Update
      SKILL.md's Enrich the binder section so it asks only for what a command
      does
- [x] T39 | RULED Process 170 -- by path, not pasted | 3713bf5e | Decide whether
      a reviewer is handed the brief pasted or by path, so SKILL.md's opening,
      stage 4 and the role files agree
        > 2026-09-14 12 pasted prompts came to about 540 KB, sent over several turns
        > 2026-09-14 evidence: OneDrive/comment-review-feedback/2026-09-14-self-run
        > 2026-09-14 RULED Process 170: by path; the roles read it in pieces
- [x] T40 | FINISHED; stage 2 builds 4a then 4c, ways = places / 100, per #295 | 57a45615 | Update
      SKILL.md 1.9 to order the roles in stages and size each role's ways to its
      pages, per Process 168
        > 2026-09-14 a later stage reads a revise; docket-defects T10 first
        > 2026-09-14 evidence: OneDrive/comment-review-feedback/2026-09-14-self-run
- [x] T41 | FINISHED; the packet names BRIEF, VOCABULARY and FREEFORM SHEET by path | f49426a9 | Update
      SKILL.md stage 4's packet and the four role files to hand a reviewer the
      brief and vocabulary by path, per Process 170
- [x] T42 | Withdrawal brief matches removal and binder obligations; 8 focused tests pass; wording review clean | e5c05a63 | Correct
      withdrawal instructions to remove marks and require replacement for
      received places; verify the brief matches check
- [-] T43 | SUPERSEDED by T58: the printed-owner half landed in fbaaf7c5; only the matter half remains | 22c3a0abcbc86509c74296319ce5b719a43338ca | Restate
      SKILL.md's detached-doc step: matter, and the printed owner
        > 2026-10-26 Detached doc in matter is read as matter; warning now names owner
- [-] T44 | SUPERSEDED by T86 -- waits on the whole-unit anchor | e3c0a1fd42d1709dda95cd1500d1d7dc835cb2ef | Restate
      agent prose that takes an anchor to be one line of code
        > 2026-10-26 decision-log #238: an a/b anchor may span the unit's lines
        > 2026-10-26 reviewer-brief.md:259 and :177-178 state a one-line anchor
        > 2026-10-31 Also `references/review.md:38`: two ranges claim unchecked
        > 2026-10-31 Also `references/review.md:38`: two ranges unchecked
        > 2026-11-22 Outcome: Roy 2026-11-22 -- supersede out of plan; reissued
- [x] T45 | FINISHED -- <module> and <eof> named in SKILL, brief, ownership role | c3a088cd | Name
      the addresser's --line '<module>' and '<eof>' in the agent prose
        > 2026-10-27 reviewer-brief.md:99-105, SKILL.md:158, ownership-context.md:87-90
- [x] T46 | 1bd897f0 removed the no-op anchor-line flag; git grep anchor-line -- src/plugin is empty | 1bd897f0 | Remove
      --anchor-line from the reviewer brief, which nothing reads
        > 2026-10-30 D11: reviewer-brief.md:177-178
- [x] T47 | CLAUDE.md names --from-docket; Roy approved the wording | 207d733bcd76762e6fe72d77618c45e68c11ad42 | Correct
      `CLAUDE.md:81` to `--from-docket`
- [x] T48 | FINISHED -- the brief withdraws one mark by --instruction | 258d7a3f | Update
      reviewer-brief.md's withdraw line so it takes back one mark, per #276
- [-] T49 | Superseded by Process #432: keep git worktree --detach with manuscript overlay | 52c0301234ba8854aa3cb0b546b294e608d3e382 | Replace
      write.md's git worktree with a copy of the gathered files, per #104
        > 2026-11-22 Waits on lexical-code-identity.md T16, which removes --base
- [x] T50 | FINISHED -- stage 1 records where code concerns go | 21cc283e | Update
      the brief's add-a-TODO answer for a repo that keeps its TODOs on a board
        > 2026-11-10 #311: stage 1 records where code concerns go
- [-] T51 | SUPERSEDED by #312: predates the current CLI | a419ac11 | Update
      SKILL.md's commands so every stage runs under the interpreter `gather` ran
      under
- [x] T52 | FINISHED -- review.md says one range comes back, or a refusal | c3a088cd | Correct
      review.md's two-ranges sentence, which `resolve` and `lines_of` now
      contradict
- [x] T53 | FINISHED -- the brief puts every scratch file under FREEFORM DIR | c3a088cd | Update
      the brief so a role keeps its scratch files under its FREEFORM DIR
        > 2026-11-08 Outside run: roles collided on one shared /tmp address list
- [x] T54 | FINISHED -- stage 4 dispatches in batches up to the agent limit | c3a088cd | Update
      SKILL.md stage 4 to dispatch in batches when copies outnumber the
      session's agent limit
        > 2026-11-08 Outside run: 92 dispatches against a limit of 20
- [-] T55 | SUPERSEDED by T56: #304 widens it to every patch | b3e29557 | Update
      the brief to say a clean and a patch altering a number, name or error type
      owe a source (#300, #301)
- [x] T56 | FINISHED -- brief, compact and freeform say clean and patch cite | d2f34057 | Update
      the brief to say a clean and every patch owe a source (#301, #304)
- [x] T57 | FINISHED -- approved wording in the brief | e29c77b9 | Update the
      brief to say a role may answer one slot more than once (#308)
- [x] T58 | FINISHED -- a detached doc inside the matter is read as matter | c3a088cd | Correct
      SKILL.md:155-156 so a detached doc in matter is read as matter
        > 2026-11-22 Check: SKILL.md stage 2 names the matter case
- [x] T59 | FINISHED -- an agent that never returns is relaunched | c3a088cd | Add
      to SKILL.md stage 4 that a role whose agent never returns is relaunched as
      a new instance, per Process #272
        > 2026-11-22 Check: SKILL.md stage 4 relaunches a role that never returns
- [-] T60 | SUPERSEDED -- the brief already matches WITHIN = 3 | dc93beea3e4cc5a4b92f945ae53569aa2a5379c3 | Correct
      reviewer-brief.md:200's three-line window to the cited line
        > 2026-11-22 Check: the brief says verbatim starts on the cited line
        > 2026-11-22 Outcome: brief matches WITHIN=3 either side; Roy: supersede
- [x] T61 | FINISHED -- the 7b gate names <run-dir>/build as --repo | c3a088cd | Make
      write.md:49's 7b gate name the build root instead of running
      prove_unchanged --repo . from an assumed cwd
        > 2026-11-22 Check (M7): the gate prints FAIL for a changed return from any cwd
- [x] T62 | FINISHED -- stage 6 gathers every page in scope into proof4c | c3a088cd | Make
      SKILL.md:435 hand stage 6 every page in scope, not only the pages 4c
      changed
        > 2026-11-22 Check (M8): an over-cap paragraph on a page 4c left alone is read
- [x] T63 | FINISHED -- root4c gets the untracked files roles cite | c3a088cd | Make
      SKILL.md:261 build root4c with the untracked files the 4c roles check
      claims against
        > 2026-11-22 Check (M9): a cite to an un-added file resolves at 4c
- [x] T64 | FINISHED -- turn loop and brief checks pass no --repo . | c3a088cd | Stop
      the turn loop at SKILL.md:340 (also reviewer-brief.md:406) passing --repo
      ., which overrides the stage root
        > 2026-11-22 Check (M53): a 4c cite correct for root4c passes check --answers
- [x] T65 | FINISHED -- turn and disposition outputs carry the stage prefix | c3a088cd | Prefix
      SKILL.md:341's turn outputs (proof<t>.json, batch<t+1>.json, final.json)
      with the stage
        > 2026-11-22 Check (M55): 4a and 4c write distinct final.json files
- [x] T66 | FINISHED -- brief and compact.md examples are single-quoted | c3a088cd | Single-quote
      the example values at reviewer-brief.md:180 so shell metacharacters in a
      value reach mark unchanged
        > 2026-11-22 Check (M56): a value holding a backtick is stored as typed
- [x] T67 | FINISHED -- turn exit 5 re-runs turn with --human | c3a088cd | Correct
      SKILL.md:342's 'turn exits with the same codes', whose exit-5 remedy
      reruns collate over committed turns
        > 2026-11-22 Check (M57): SKILL.md gives turn's own remedy for each exit code
- [-] T68 | SUPERSEDED by T85 -- the match key omits the tail | dc93beea3e4cc5a4b92f945ae53569aa2a5379c3 | Correct
      the question line at SKILL.md:312 to the CLI's whole line, whose tail an
      answer must match
        > 2026-11-22 Check (M58): an answer to the documented line ends collate exit 5
        > 2026-11-22 Outcome: match key omits the tail (human.py:151); Roy: reissue
- [x] T69 | FINISHED -- the exit-0 row goes through the style-sheet recast | c3a088cd | Correct
      SKILL.md:297's exit-0 row, which skips the style-sheet recast
      SKILL.md:370-374 requires
        > 2026-11-22 Check (M59): following the row recasts '# one' to '# One.'
- [x] T70 | FINISHED -- a scope with nothing to review stops the run | c3a088cd | Say
      what to do at SKILL.md:163 when GATHERED reports 0 places, where topology
      --build exits 2
        > 2026-11-22 Check (M62): SKILL.md names the step for a zero-place scope
- [x] T71 | FINISHED -- a move-it answer goes to the 4a dispatch as a move | c3a088cd | Make
      a stage carry out the author's 'move it' answer on detached documentation
      recorded at SKILL.md:158
        > 2026-11-22 Check (M63): a 'move it' answer ends with the doc moved
- [x] T72 | FINISHED -- write.md removes the build worktree on every exit | c3a088cd | Remove
      the build/root4c worktrees on every exit from write.md:52's Step 1
        > 2026-11-22 Check (M64): a retry after a refused Step 1 succeeds
- [x] T73 | FINISHED -- the diff is git diff <pre-edit ref> | c3a088cd | Show
      the run's changes with git diff <pre-edit ref> at write.md:77 (also
      SKILL.md:535), not a bare git diff
        > 2026-11-22 Check (M65): uncommitted author edits are not shown as the run's
- [x] T74 | FINISHED -- the pre-edit ref is HEAD when stash create is empty | c3a088cd | Stop
      SKILL.md:107 creating a branch named build when git stash create prints
      nothing for untracked-only changes
        > 2026-11-22 Check (M66): an untracked-only scope adds no branch to the repo
- [x] T75 | FINISHED -- <run-dir> sits outside the checkout | c3a088cd | State
      at SKILL.md:27 that <run-dir> must sit outside the checkout, since proof
      refuses an --out inside it
        > 2026-11-22 Check (M67): SKILL.md says where <run-dir> may go
- [x] T76 | FINISHED -- the brief names change for a composition answer | c3a088cd | Correct
      reviewer-brief.md:384 to name the change key the parser wants for a
      composition answer
        > 2026-11-22 Check (M68): a composition answer written per the brief is taken
- [x] T77 | FINISHED -- an explicit --verbatim is read by check, not mark | c3a088cd | Correct
      reviewer-brief.md:185's 'mark refuses exactly what the fold would refuse',
      false for an explicit --verbatim
        > 2026-11-22 Check (M69): the brief matches mark --verbatim with a wrong cite
- [x] T78 | FINISHED -- the condenser withdraws its query first | c3a088cd | Tell
      the condenser at compact.md:66 to withdraw its query before filing the
      answer's ruling
        > 2026-11-22 Check (M70): following compact.md, collate stops asking
- [x] T79 | FINISHED -- @path quoting and literal @ values stated | c3a088cd | Make
      reviewer-brief.md:279's @path guidance work in PowerShell for a literal
      value starting with @
        > 2026-11-22 Check (M71): a literal '@x' value is stored, not opened as a file
- [x] T80 | FINISHED -- only an add at an empty place leaves off --raw-text | c3a088cd | Correct
      reviewer-brief.md:177's '--raw-text is left off at an empty place', which
      mark refuses for a move
        > 2026-11-22 Check (M72): a move to an empty place per the brief is placed
- [x] T81 | FINISHED -- one agent per role per turn; a 2nd --answers replaces | c3a088cd | Reconcile
      SKILL.md:338's one answers file per role with a role split into several
      dispatches
        > 2026-11-22 Check (M73): two dispatches of one role can both answer a turn
- [x] T82 | FINISHED -- the second disposition round holds only new rulings | c3a088cd | Make
      SKILL.md:390's second disposition round accept the rulings round 1
      recorded
        > 2026-11-22 Check (M74): rerunning disposition with round 1's rulings exits 0
- [x] T83 | FINISHED -- a copy failing twice stops the stage | c3a088cd | Replace
      SKILL.md:250's fold without it with stopping the stage and reporting the
      role
        > 2026-11-22 Check: SKILL.md:250 stops the run; no short fold (#375)
- [x] T84 | FINISHED -- stage 1 records doctests; 7b runs them | c3a088cd | Add
      to write.md's stage 7b check a run of the project's doctests when the
      project has them
        > 2026-11-22 Check: write.md runs doctests at 7b where they exist (#381)
- [x] T85 | FINISHED -- the question is the text before ; ask it, | c3a088cd | State
      at SKILL.md:312 that the question is the text before the `;`
- [ ] T86 | Restate agent prose that takes an anchor to be one line of code,
      once #238 lands
        > 2026-11-22 Waits on one-reader-builder.md T11 and T12 (whole-unit anchor)
- [x] T87 | FINISHED -- each rule owner named by its path; all four exist | ef95e6d22e153904930ceaf1a74763dfff9d4f12 | Name
      each rule owner in limitations.md by its module path
        > 2026-11-22 Check: each named path exists under src/comment_review/
- [x] T88 | Replaced bare python across SKILL.md, references, ownership-context | 9b35bd2a | Replace
      the bare `python` in SKILL.md's commands
        > 2026-11-23 Other interpreter: every sheet refused, reading context differs
        > 2026-11-23 The 2026-11-23 run worked only with uv run
- [x] T89 | Added --diff-filter=d to Stage 1 git diff commands in SKILL.md | 9b35bd2a | Filter
      deleted paths out of Stage 1 git diff commands in SKILL.md
        > 2026-12-24 Check: SKILL.md passes --diff-filter=d on Stage 1 git diff
- [x] T90 | Added git ls-files --others --exclude-standard to Stage 1 scope | 9b35bd2a | Include
      untracked source files in Stage 1 default scope in SKILL.md
        > 2026-12-24 Check: SKILL.md lists git ls-files --others --exclude-standard
- [x] T91 | Filtered excluded directories and non-source suffixes before gather | 9b35bd2a | Filter
      unsupported extensions before Stage 2 gather in SKILL.md
        > 2026-12-24 Check: SKILL.md drops excluded suffixes before first gather
- [x] T92 | Mandated temporary worktree removal on every exit in SKILL.md, write.md | 9b35bd2a | Remove
      temporary stage worktrees on early stop in SKILL.md
        > 2026-12-24 Check: SKILL.md, write.md remove root worktrees on every exit
- [x] T93 | Separated approved and declined f-place matter edits from query hand-backs | 632b3cd7 | Separate
      f-place approvals from query hand-backs in SKILL.md
        > 2026-12-24 Check: approved f-place copies skip query withdrawal
- [x] T94 | Passed complete VOCABULARY packets in Stage 5 turns, Stage 6, Stage 8 | 632b3cd7 | Pass
      complete vocabulary packets in Stages 5, 6, 8 of SKILL.md
        > 2026-12-24 Check: Turn, Stage 6, Stage 8 dispatches include vocabulary
- [x] T95 | Updated vocabulary.toml header comment, series f definition, and roles | 632b3cd7 | Update
      vocabulary.toml header comment, series f definition
        > 2026-12-24 Check: vocabulary.toml drops scripts/vocabulary.py, names f
- [x] T96 | Probed Python >= 3.11 and quoted paths across shipped prose and gate | 9b35bd2a | Update
      shipped prose commands to quote resolved Python 3.11 paths
        > 2026-12-24 Check: SKILL.md probes Python >= 3.11; commands quote paths
- [x] T97 | Placed run-dir outside checkout on repository drive and filesystem | 9b35bd2a | Put
      run-dir on the repository drive in SKILL.md per Process #431
        > 2026-12-24 Check: SKILL.md creates run-dir on the repository filesystem
- [x] T98 | Used detached Stage 7 worktrees with manuscript overlay before checks | 9b35bd2a | Apply
      manuscript untracked files onto detached Stage 7 worktrees
        > 2026-12-24 Check: SKILL.md, write.md use --detach plus manuscript overlay
- [x] T99 | Skipped Stage 6 condenser dispatch when stage open reports 0 places | 632b3cd7 | Drop
      Stage 6 condenser dispatch when zero places exceed the cap
        > 2026-12-24 Check: SKILL.md closes Stage 6 with no agent on 0 places
- [x] T100 | Quoted <module>, <eof>, @file, and drop sentinels in SKILL.md, compact.md | 9b35bd2a | Update
      sentinel arguments in SKILL.md, compact.md with quotes
        > 2026-12-24 Check: <module>, <eof>, @file, drop flags are quoted
