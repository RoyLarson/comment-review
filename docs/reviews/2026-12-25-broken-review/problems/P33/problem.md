# P33

- ID: P33
- Run record: [run-record.md](../../run-record.md)
- Statement: `Source` / `source` homonymy across `desk`, `machine`, `Filed.source`, and `Unadmitted.source` collides inside `flows/` alongside `"sources"` vs `"source"` wire-key divergence on freeform findings.
- Consequence: Readers of `flows/` modules (which bridge `desk` and `machine`) must inspect imports to distinguish `desk.proof.source.Source` (`{cite, verbatim, ran}` evidence citation) from `machine.repo.Source` (`(text, sha, newline)` file snapshot), `Filed.source` (`(copy, sheet, mark)` index tuple), and `Unadmitted.source` (artifact label), while LLM agents switching between reader-backed commands (`"sources"`) and unvalidated freeform `findings.json` / `decided_<stage>.json` (`"source"`) face an arbitrary singular/plural JSON key flip.
- Primary locations: src/comment_review/desk/proof/source.py:11; src/comment_review/machine/repo.py:82; src/comment_review/desk/proof/place.py:40; src/comment_review/flows/reading_context.py:48; src/comment_review/flows/lost.py:26; src/comment_review/flows/lost.py:67; src/comment_review/flows/chief_copy.py:36; src/plugin/skills/comment-review/references/freeform.md:31; src/plugin/skills/comment-review/SKILL.md:647
- Parts:
  - N12 (rank 12; category: terminology, secondary: contract; introduced) | `tests/test_areas.py` and `uv run ty check` keep `TypedDict` `desk.proof.source.Source` and `NamedTuple` `machine.repo.Source` distinct to the Python type checker, preventing runtime type mix-ups in `flows/` without eliminating reader ambiguity in `flows/` or LLM key drift on freeform `findings.json`.
- Sound contrasts: none
- Outcome: unchosen
