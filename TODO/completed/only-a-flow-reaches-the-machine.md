# Route every machine read and write through a flow

```
Status:   closed
Progress: 12 of 12 tasks closed
Owner:    backend
Requires-Roy: false
Raised:   2026-09-03 (systems)
```

## Objective

**Only a flow reaches the machine.** A piece that needs text written returns a
string; the flow hands it to `machine.repo`. `decision-log.md Process: #80`.

Roy, 2026-09-03, ruling `results.compositor.approve` deleted: *"that is not the
way it is acceptable to happen anymore. The flows get a string from things that
need to write and sends it to the machine to be written. Nothing in the
beginning, middle, end pieces gets to do that. It is all flow and only flow can
go to the machine and get text or send text to be written."*

    READ    a flow calls the machine, and hands the text down
    WORK    binder, desk, docket, results take and return VALUES
    WRITE   a piece returns a string; the FLOW gives it to the machine

! **IT EXTENDS `Process: #65` FROM CONTAINERS TO BYTES**, and it is the rule
`docs/conventions.md` already states one level up -- *"No direct coupling inside
of ends and middle, flows are neither they run the steps."* I/O is a coupling to
the checkout, and the ends were reaching it directly.

!! **THE RULING IS WIDER THAN THE FUNCTION IT WAS GIVEN ON.** MEASURED
2026-09-03, every call into `machine.repo` from outside `machine/` and outside
`flows/`:

| site | what it does | T |
| --- | --- | --- |
| `results/compositor.py:364 approve` | `write_raw` over the REAL file, no caller anywhere | T1 |
| `results/compositor.py:361 draft` | `write_raw` into a scratch path -- **live**, so a refactor | T2 |
| `results/compositor.py:404, :436` | `read_source` in `lossless` and the identity check | T3 |
| `results/prove_unchanged.py:245` | `read_raw` over a sibling | T4 |
| `desk/collator.py:239` | `read_raw` for a cited source | T5 |

! **ONLY T1 IS A DELETE.** The rest have callers, so each is a move: the piece
returns or receives text and the flow performs the I/O.

!! **`desk/collator.py` IS THE INTERESTING ONE.** `Process: #62`'s 2026-08-30
qualification PERMITS that read -- *the middle touches no PAGES; a cited
evidence file carries no `sha` and may be read.* **That permission was about
WHAT may be read, not about WHO reads it.** Under `#80` the read still happens;
the flow performs it and hands the text to `verify_report`.

**T6 is ruled: only a flow imports `machine`** (`decision-log.md Process:
#207`). A command is the command line alone: it passes its arguments into a
flow, and the flow turns them into what it needs. `machine` holds the checkout's
I/O and nothing else, so `differences`, `constants` and `exceptions` leave it
for leaves of their own.

## Tasks

- [x] T1 | compositor.approve deleted | 6a9322ea | Delete
      results.compositor.approve, which has no caller and writes the real file
        > 2026-11-23 comment-review 2026-11-23: approve() has no caller in src or tests
- [x] T2 | Deleted compositor.draft; flows/proof_setter writes set_page output via write_raw | 70773901 | Move
      the write in results.compositor.draft out to the flow that calls it
        > 2026-12-25 2026-12-25 broken review P23: compositor.draft write_raw
- [x] T3 | lossless and identity take strings; read_source left the compositor | 9ae8fd94 | Move
      read_source out of results.compositor lossless and the identity check
- [x] T4 | results/prove_unchanged holds only dominant_ending | d8946e97 | Move
      read_raw out of results.prove_unchanged
- [x] T5 | Moved cited-source reads to flows.source.line_reader injected as LineReader | 70773901 | Move
      the cited-source read out of desk.collator into the flow
        > 2026-12-25 2026-12-25 broken review P23: collator cited-source read
- [x] T6 | Ruled: only flows import machine; recorded as Process #207 | 2150eafe | Decide
      whether commands may reach the machine, or only flows
        > 2026-09-28 Roy: only flows; commands pass strings to flows (#207)
- [x] T7 | Three pure helpers relocated with imports and boundary checks | 0fa50229d32ab835ed324e6d9b9d2949185211aa | Move
      differences, constants and exceptions out of machine into top-level leaves
      (Process 207); machine keeps repo and json_object
- [x] T8 | Verified zero commands modules import machine and enforced in test_areas.py | 70773901 | Route
      every command's machine import through a flow (Process 207); grep finds no
      commands module importing machine
        > 2026-11-23 comment-review 2026-11-23: commands/mark.py imports read_raw
- [x] T9 | concordance imports no machine; the gather flow walks and reads | 034a5fec | Move
      concordance's machine reads, walk_files and git, into the flow that calls
      it; grep finds no concordance import of machine
- [x] T10 | results/prove_unchanged imports nothing from machine and runs no git | d8946e97 | Move
      the git call out of results.prove_unchanged into the flow; grep finds no
      results import of machine.repo
        > 2026-11-04 Process #104 removes the git call; see lexical-code-identity T16
- [x] T11 | Enforced full 8-area ALLOWED matrix and pure-area I/O ban in test_areas.py | 70773901 | Make
      tests/test_areas.py refuse a `machine` import outside `flows/`
        > 2026-11-22 Check: results/compositor.py's machine import fails the area test
        > 2026-12-25 2026-12-25 broken review P23: area gate machine rule
- [x] T12 | Ruled: flow-helpers-placement settles where they go | 0ae9cbb99461eeae2b3f7e5b5932918a6269e958 | Decide
      where the flows modules that decide no order belong
        > 2026-11-23 source, proof_io, reading_context, read_diagnostics, referrers
        > 2026-11-23 human: they decide no order; in flows only to import machine
        > 2026-11-23 Options: move them out of flows, or restate the flows/__init__ rule
        > 2026-11-23 Outcome: a TODO settles where the helpers go; #384
