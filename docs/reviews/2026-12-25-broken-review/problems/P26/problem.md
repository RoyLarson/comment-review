# P26

- ID: P26
- Run record: [run-record.md](../../run-record.md)
- Statement: Text-carrying fields (`raw_text`, `change`, `prose`, `text`) invert before/after polarity, whole-paragraph vs substring granularity, and stripped vs delimiter-bearing representation across containers and layers.
- Consequence: Callers and subagents must track opposite meanings for the same field and flag names depending on instruction or layer (`raw_text` as pre-edit base on 5 marks vs post-edit destination paragraph on `add`/`move` vs composed candidate on `Slot`; `change` as whole updated paragraph vs moved/added substring; `prose` on `RecastRuling` as delimiter-bearing raw paragraph; and `Paragraph.text` stripped prose vs `Place.text`/`Alteration.text` raw source), forcing instruction-specific branching in `flows/human.py` and `flows/chief_copy.py` and contributing to divergent validation rules across `Mark`, `Rewrite`, and `RecastRuling`.
- Primary locations: docs/the-mark.md:37; docs/the-mark.md:42; docs/the-mark.md:56-64; docs/the-mark.md:139-150; docs/the-mark.md:273-274; src/comment_review/desk/proof/mark.py:148-151; src/comment_review/desk/proof/mark.py:369-380; src/comment_review/desk/proof/mark.py:531-536; src/comment_review/desk/proof/mark.py:574-579; src/comment_review/flows/bus.py:732; src/comment_review/flows/answers.py:63-92; src/comment_review/desk/proof/answer.py:187-195; src/comment_review/desk/proof/disposition.py:160-171; src/comment_review/reading/paragraph.py:139-174; src/comment_review/desk/proof/place.py:49-61; src/comment_review/docket/docket.py:56-70
- Parts:
  - N2 (rank 2; category: domain-model, secondary: terminology, contract; introduced) | `Row.carries_raw_text` (`desk/marks/table.py:156-159`) and `flows/on_the_page.py:held_at` prevent the fold from trusting `mark.raw_text` as `place.base`, isolating fold base-reading without shielding CLI users, `flows/human.py`, `flows/chief_copy.py`, or turn batch consumers from inverted field semantics.
- Sound contrasts: none
- Outcome: unchosen
