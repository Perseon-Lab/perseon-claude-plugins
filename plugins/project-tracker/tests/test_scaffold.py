"""Tests for the template scaffold (--new-project): folder shape, placeholder
filling, refusal rules and the parse contract the scaffolded tracker must satisfy.
"""
from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import serve  # noqa: E402  (module import only — main() never runs)


class ScaffoldTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.into = Path(self._tmp.name) / "roots"
        self.addCleanup(self._tmp.cleanup)

    def scaffold(self, slug="test-project", **kw):
        return serve.scaffold_project(slug, self.into, **kw)

    def test_creates_expected_shape(self):
        target = self.scaffold()
        for rel in ("README.md", "PROGRESS.md", "AGENTS.md", "VISION.md", "planning/decisions.md",
                    "work-logs/README.md", "production/exports/.gitkeep",
                    "research/evidence/.gitkeep", "review/.gitkeep"):
            self.assertTrue((target / rel).is_file(), rel)

    def test_fills_supplied_values_and_date(self):
        target = self.scaffold(name="Test Project", owner="A. Rivera",
                               mission="Test the scaffold.", kanban="kb-1")
        self.assertEqual(serve.remaining_markers(target), ["{{VISION}}"])  # the one slot not supplied
        readme = (target / "README.md").read_text(encoding="utf-8")
        self.assertIn("Test Project", readme)
        self.assertIn(date.today().isoformat(), readme)

    def test_vision_supplied_fills_end_goal_and_completes_scaffold(self):
        target = self.scaffold(name="Test Project", owner="A. Rivera",
                               mission="Test the scaffold.", kanban="kb-1",
                               vision="A tracker every owner can trust without double-checking.")
        text = (target / "VISION.md").read_text(encoding="utf-8")
        self.assertIn("A tracker every owner can trust without double-checking.", text)
        self.assertNotIn("{{VISION}}", text)
        self.assertEqual(serve.remaining_markers(target), [])
        self.assertEqual(serve.vision_state(target), "ready")

    def test_leaves_unsupplied_markers_and_defaults_name_to_slug(self):
        target = self.scaffold()
        readme = (target / "README.md").read_text(encoding="utf-8")
        self.assertIn(date.today().isoformat(), readme)          # date always filled
        self.assertNotIn("{{PROJECT_NAME}}", readme)             # name falls back to the slug
        self.assertIn("test-project", readme)
        self.assertIn("{{OWNER}}", (target / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertIn("{{KANBAN_ID}}", (target / "PROGRESS.md").read_text(encoding="utf-8"))
        self.assertIn("{{VISION}}", (target / "VISION.md").read_text(encoding="utf-8"))
        self.assertEqual(serve.remaining_markers(target),
                         ["{{KANBAN_ID}}", "{{ONE_LINE_MISSION}}", "{{OWNER}}", "{{VISION}}"])

    def test_vision_state_missing_without_file(self):
        folder = self.into / "no-vision"
        folder.mkdir(parents=True)
        self.assertEqual(serve.vision_state(folder), "missing")

    def test_vision_state_template_with_markers_is_unfilled(self):
        # a fresh scaffold still carries {{OWNER}}/{{VISION}} markers in VISION.md
        self.assertEqual(serve.vision_state(self.scaffold()), "unfilled")

    def test_vision_state_angle_bracket_end_goal_is_unfilled(self):
        folder = self.into / "prompted"
        folder.mkdir(parents=True)
        (folder / "VISION.md").write_text(
            "# Prompted — Vision\n\n> **Owner:** A. Rivera\n\n## End goal\n\n"
            "<One paragraph: what finished looks like, in the owner's words.>\n",
            encoding="utf-8")
        self.assertEqual(serve.vision_state(folder), "unfilled")

    def test_vision_state_real_end_goal_is_ready(self):
        folder = self.into / "ready"
        folder.mkdir(parents=True)
        (folder / "VISION.md").write_text(
            "# Ready — Vision\n\n> **Owner:** A. Rivera\n\n## End goal\n\n"
            "A finished tracker the fleet reads daily without double-checking it.\n",
            encoding="utf-8")
        self.assertEqual(serve.vision_state(folder), "ready")

    def test_vision_state_bullet_and_multiline_prompts_are_unfilled(self):
        folder = self.into / "prompted-bullet"
        folder.mkdir(parents=True)
        vision = folder / "VISION.md"
        vision.write_text(
            "# Prompted — Vision\n\n> **Owner:** A. Rivera\n\n## End goal\n\n"
            "- <One paragraph: what finished looks like.>\n", encoding="utf-8")
        self.assertEqual(serve.vision_state(folder), "unfilled")
        vision.write_text(
            "# Prompted — Vision\n\n> **Owner:** A. Rivera\n\n## End goal\n\n"
            "<A prompt that wraps\nacross two lines.>\n", encoding="utf-8")
        self.assertEqual(serve.vision_state(folder), "unfilled")

    def test_vision_state_without_end_goal_heading_is_unfilled(self):
        folder = self.into / "no-heading"
        folder.mkdir(parents=True)
        (folder / "VISION.md").write_text(
            "# No Heading — Vision\n\n> **Owner:** A. Rivera\n\n"
            "This project finishes when the tracker is trusted.\n", encoding="utf-8")
        self.assertEqual(serve.vision_state(folder), "unfilled")

    def test_rejects_bad_slug(self):
        with self.assertRaises(ValueError):
            self.scaffold(slug="Bad_Slug")

    def test_refuses_existing_target(self):
        self.scaffold()
        with self.assertRaises(ValueError):
            self.scaffold()

    def test_scaffolded_tracker_parses(self):
        target = self.scaffold(name="Aurora Website")
        parsed = serve.parse_tracker(target / "PROGRESS.md")
        self.assertEqual(parsed["counts"]["open"], 5)  # the template's opening task set
        self.assertTrue(parsed["title"].startswith("Aurora Website"))
        self.assertEqual(len(parsed["changelog"]), 1)  # the scaffold-entry row parses
        self.assertEqual(parsed["changelog"][0]["date"], date.today().isoformat())


if __name__ == "__main__":
    unittest.main()
