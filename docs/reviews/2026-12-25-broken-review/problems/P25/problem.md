# P25

- ID: P25
- Run record: [run-record.md](../../run-record.md)
- Statement: Retired pre-0.2.4 reversal provenance (`Schedule.role` -> `flows/revise.py:_set_by` -> `Pulled.set_by`) remains wired across `docket`, `flows/transcribe.py`, and `flows/revise.py` with zero terminal consumers.
- Consequence: Maintainers and coding agents reading `Docket`, `transcribe_copy`, and `revise.pull` encounter active cross-area fields, docstrings, and aggregation helpers claiming live reversal-provenance responsibilities (`"the provenance a reversal pairs against"`) that no longer exist in production (while `copy-chief` synthesis stamps `"copy-chief"` onto every stage schedule anyway).
- Primary locations: src/comment_review/docket/docket.py:78-84; src/comment_review/docket/docket.py:94-96; src/comment_review/docket/docket.py:103; src/comment_review/flows/transcribe.py:125; src/comment_review/flows/transcribe.py:147; src/comment_review/flows/transcribe.py:309; src/comment_review/flows/revise.py:54-67; src/comment_review/flows/revise.py:162; src/comment_review/flows/revise.py:174; src/comment_review/flows/revise.py:294-311
- Parts:
  - A10 (rank 10; category: architectural, secondary: domain-model; introduced) | Checked `imprimatur.py`, `proof_views.py`, `prove_unchanged.py`, and `lost.py`: none reads `Pulled.set_by` or `Schedule.role`, and all three callers of `revise.pull` discard `pulled.set_by`.
  - I8 (rank 8; category: implementation, secondary: domain-model; introduced), sites src/comment_review/docket/docket.py:78-84; src/comment_review/docket/docket.py:94-96; src/comment_review/docket/docket.py:103; src/comment_review/flows/transcribe.py:125; src/comment_review/flows/transcribe.py:147; src/comment_review/flows/transcribe.py:309; src/comment_review/flows/revise.py:55-58; src/comment_review/flows/revise.py:67; src/comment_review/flows/revise.py:174; src/comment_review/flows/revise.py:294-311 | Checked all of `src/` and `scripts/`: zero references to `.set_by` exist outside unit tests after `compare` left `src/` in `05ed04c7`.
- Sound contrasts: none
- Outcome: unchosen
