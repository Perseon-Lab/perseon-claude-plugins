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
        for rel in ("README.md", "PROGRESS.md", "AGENTS.md", "planning/decisions.md",
                    "work-logs/README.md", "production/exports/.gitkeep",
                    "research/evidence/.gitkeep", "review/.gitkeep"):
            self.assertTrue((target / rel).is_file(), rel)

    def test_fills_supplied_values_and_date(self):
        target = self.scaffold(name="Test Project", owner="A. Rivera",
                               mission="Test the scaffold.", kanban="kb-1")
        self.assertEqual(serve.remaining_markers(target), [])
        readme = (target / "README.md").read_text(encoding="utf-8")
        self.assertIn("Test Project", readme)
        self.assertIn(date.today().isoformat(), readme)

    def test_leaves_unsupplied_markers_and_defaults_name_to_slug(self):
        target = self.scaffold()
        readme = (target / "README.md").read_text(encoding="utf-8")
        self.assertIn(date.today().isoformat(), readme)          # date always filled
        self.assertNotIn("{{PROJECT_NAME}}", readme)             # name falls back to the slug
        self.assertIn("test-project", readme)
        self.assertIn("{{OWNER}}", (target / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertIn("{{KANBAN_ID}}", (target / "PROGRESS.md").read_text(encoding="utf-8"))
        self.assertEqual(serve.remaining_markers(target),
                         ["{{KANBAN_ID}}", "{{ONE_LINE_MISSION}}", "{{OWNER}}"])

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
