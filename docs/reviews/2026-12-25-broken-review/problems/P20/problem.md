# P20

- ID: P20
- Run record: [run-record.md](../../run-record.md)
- Statement: `differences.diff3` omits line-break and final-newline normalization on unterminated `Paragraph.raw_text` inputs, corrupting conflict markers in `proof_views.py`.
- Consequence: Because `Paragraph.raw_text` and `@path` inputs carry no trailing `\n` and `differences.diff3` (unlike `differences.compose`) neither normalizes `\r\n` nor temporarily terminates unterminated lines, `flows/proof_views.py` renders malformed `.diff3` comparison files with `======= <side>` and `>>>>>>> end` markers glued directly onto the end of paragraph lines and produces false whole-paragraph conflicts on mixed CRLF/LF inputs.
- Primary locations: src/comment_review/differences.py:80-140; src/comment_review/differences.py:209-218; src/comment_review/flows/proof_views.py:47-51; src/comment_review/flows/proof_views.py:64-67; src/comment_review/flows/proof_views.py:150-154; src/comment_review/flows/proof_views.py:207-211; src/comment_review/flows/bus.py:704-726
- Parts:
  - D10 (unranked isolated in raw `domain`, promoted to structural in collation) | Collator and checker reads of `src/comment_review/differences.py:80-140` vs `209-218` and `src/comment_review/flows/proof_views.py:64-67` confirmed `differences.diff3` itself lacks the EOL/termination contract `differences.compose` enforces, forcing caller-side `_terminated` workarounds in `flows/bus.py:704-725` that `proof_views.py` lacks.
  - I2 (rank 2; category: implementation, secondary: behavioral, contract; introduced), sites src/comment_review/differences.py:80-140; src/comment_review/differences.py:209-218; src/comment_review/flows/proof_views.py:47-51; src/comment_review/flows/proof_views.py:64-67; src/comment_review/flows/proof_views.py:150-154; src/comment_review/flows/proof_views.py:207-211; src/comment_review/flows/bus.py:704-726; src/comment_review/reading/paragraph.py:139-156 | `Paragraph.raw_text` never carries a trailing newline (`reading/paragraph.py:156`), and `flows/bus.py:704-725` already forces `_terminated` before calling `differences.diff3`, confirming no caller relies on unterminated marker concatenation.
- Sound contrasts: I18
- Outcome: unchosen
