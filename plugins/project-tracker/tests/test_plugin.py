"""Tests for the Claude Code plugin package: manifest, icon, the two bundled
skills and the repo-local skill symlinks. Stdlib only — catches packaging
drift without needing the Claude CLI (the authoritative check is
`claude plugin validate`).
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ICON = REPO / ".claude-plugin" / "icon.png"
MANIFEST = REPO / ".claude-plugin" / "plugin.json"
SKILLS = {
    "project-tracking-protocol": REPO / "skills" / "project-tracking-protocol" / "SKILL.md",
    "project-tracker-operations": REPO / "skills" / "project-tracker-operations" / "SKILL.md",
}
SYMLINKS = [REPO / ".claude" / "skills" / name for name in SKILLS]


class PluginPackageTests(unittest.TestCase):
    def test_manifest_is_valid_json_with_required_fields(self):
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(data["name"], "project-tracker")
        self.assertTrue(data.get("version"))
        self.assertTrue(data.get("description"))
        self.assertEqual(data.get("license"), "MIT")

    def test_icon_is_square_png_in_validator_range(self):
        raw = ICON.read_bytes()
        self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"), "icon.png is not a PNG")
        width = int.from_bytes(raw[16:20], "big")   # IHDR width/height follow the signature
        height = int.from_bytes(raw[20:24], "big")
        self.assertEqual(width, height, "icon must be square")
        self.assertTrue(512 <= width <= 2048, f"icon is {width}px; validator wants 512–2048")
        self.assertLessEqual(ICON.stat().st_size, 2_000_000, "icon must stay under 2 MB")

    def test_both_bundled_skills_exist_with_matching_frontmatter(self):
        for name, path in SKILLS.items():
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---"), f"{name}: SKILL.md must open with frontmatter")
            self.assertIn(f"name: {name}", text.split("---", 2)[1], f"{name}: frontmatter name mismatch")

    def test_repo_local_symlinks_resolve_to_bundled_skills(self):
        for name, link in zip(SKILLS, SYMLINKS):
            self.assertTrue(link.is_symlink(), f".claude/skills/{name} must stay a symlink")
            self.assertEqual(link.resolve(), SKILLS[name].resolve().parent)
            through = (link / "SKILL.md").read_text(encoding="utf-8")  # reads through the link
            self.assertTrue(through.startswith("---"))


if __name__ == "__main__":
    unittest.main()
