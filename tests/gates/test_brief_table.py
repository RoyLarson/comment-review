"""The committed instruction table agrees with a fresh render.

! THE EXPECTATION IS THE COMMITTED BLOCK, never the generator's own idea of
itself -- a fresh render is checked AGAINST the file, not the other way
round, so a change to `scripts/render_brief.py` that moves the table must
also re-run `--write` and commit the result.

    uv run pytest -q tests/gates/test_brief_table.py
"""

import subprocess
import sys
import unittest

from conftest import ROOT

BRIEF_PATH = ROOT / "src/plugin/skills/comment-review/references/reviewer-brief.md"
RENDER_SCRIPT = ROOT / "scripts" / "render_brief.py"
BEGIN_PREFIX = "<!-- BEGIN GENERATED"
BEGIN_MARKER = "<!-- BEGIN GENERATED: instruction table -- scripts/render_brief.py -->"
END_PREFIX = "<!-- END GENERATED"
END_MARKER = "<!-- END GENERATED -->"


def _fresh_render() -> str:
    result = subprocess.run(
        [sys.executable, str(RENDER_SCRIPT), "--print"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        cwd=ROOT,
    )
    return result.stdout


def brief_table_errors(brief: str, fresh_table: str) -> list[str]:
    """Validate unique markers and exact generated inner block equality."""
    errors: list[str] = []
    if brief.count(BEGIN_PREFIX) != 1 or brief.count(BEGIN_MARKER) != 1:
        errors.append(
            f"expected exactly one `{BEGIN_MARKER}` marker "
            f"(found {brief.count(BEGIN_PREFIX)} `{BEGIN_PREFIX}`)"
        )
    if brief.count(END_PREFIX) != 1 or brief.count(END_MARKER) != 1:
        errors.append(
            f"expected exactly one `{END_MARKER}` marker "
            f"(found {brief.count(END_PREFIX)} `{END_PREFIX}`)"
        )
    if errors:
        return errors
    begin_idx = brief.index(BEGIN_MARKER)
    end_idx = brief.index(END_MARKER)
    if end_idx < begin_idx:
        return ["end GENERATED marker precedes begin GENERATED marker"]
    committed_inner = brief[begin_idx + len(BEGIN_MARKER) : end_idx]
    expected_inner = f"\n\n{fresh_table.strip()}\n\n"
    if committed_inner != expected_inner:
        return [
            "committed generated block does not match a fresh render exactly:\n"
            f"committed: {committed_inner!r}\n"
            f"expected:  {expected_inner!r}"
        ]
    return []


class TestBriefTableMatchesRender(unittest.TestCase):
    def test_the_committed_block_matches_a_fresh_render(self):
        brief = BRIEF_PATH.read_text(encoding="utf-8")
        self.assertEqual(brief_table_errors(brief, _fresh_render()), [])


class TestTheCheckItselfFires(unittest.TestCase):
    def test_extra_row_inside_markers_fails(self):
        fresh = "| instruction | `claim` keys |\n| --- | --- |"
        brief = f"{BEGIN_MARKER}\n\n{fresh}\n| `stale` | extra |\n\n{END_MARKER}\n"
        errors = brief_table_errors(brief, fresh)
        self.assertEqual(len(errors), 1)
        self.assertIn("does not match", errors[0])

    def test_stray_prose_inside_markers_fails(self):
        fresh = "| instruction | `claim` keys |"
        brief = f"{BEGIN_MARKER}\n\nnote\n{fresh}\n\n{END_MARKER}\n"
        self.assertTrue(brief_table_errors(brief, fresh))

    def test_duplicate_begin_marker_fails(self):
        fresh = "| a | b |"
        brief = f"{BEGIN_MARKER}\n{BEGIN_MARKER}\n\n{fresh}\n\n{END_MARKER}\n"
        self.assertTrue(brief_table_errors(brief, fresh))

    def test_duplicate_end_marker_fails(self):
        fresh = "| a | b |"
        brief = f"{BEGIN_MARKER}\n\n{fresh}\n\n{END_MARKER}\n{END_MARKER}\n"
        self.assertTrue(brief_table_errors(brief, fresh))

    def test_reversed_markers_fail(self):
        fresh = "| a | b |"
        brief = f"{END_MARKER}\n\n{fresh}\n\n{BEGIN_MARKER}\n"
        self.assertTrue(brief_table_errors(brief, fresh))

    def test_exact_match_passes(self):
        fresh = "| a | b |\n"
        brief = f"header\n{BEGIN_MARKER}\n\n{fresh.strip()}\n\n{END_MARKER}\nfooter\n"
        self.assertEqual(brief_table_errors(brief, fresh), [])
