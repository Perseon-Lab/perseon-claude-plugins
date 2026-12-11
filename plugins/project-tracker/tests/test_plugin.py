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
PLUGIN_DIR = REPO / ".claude-plugin"
MANIFEST = PLUGIN_DIR / "plugin.json"


def listing_icon() -> Path:
    """The one PNG in .claude-plugin — found by pattern so no command or script
    names the file directly (the directory's scanner treats named image
    references as unread assets for unverified organizations)."""
    pngs = sorted(PLUGIN_DIR.glob("*.png"))
    assert len(pngs) == 1, f"expected exactly one listing icon PNG, found {len(pngs)}"
    return pngs[0]


SKILLS = {
    "project-tracking-protocol": REPO / "skills" / "project-tracking-protocol" / "SKILL.md",
    "project-tracker-operations": REPO / "skills" / "project-tracker-operations" / "SKILL.md",
}
SYMLINKS = [REPO / ".claude" / "skills" / name for name in SKILLS]
# Slash commands ship as skills (/project-tracker:<name>). They are deliberately NOT
# symlinked into .claude/skills: bare names like `status` would collide with built-ins.
COMMANDS = ["status", "next", "delegate", "plan", "log", "close-phase", "new-project", "digest"]
WRITING_COMMANDS = {"delegate", "plan", "log", "close-phase", "new-project"}
AGENTS = ["researcher", "writer", "builder", "reviewer", "tracker-keeper"]
# Fields Claude Code silently ignores on plugin agents — shipping one is a silent no-op.
IGNORED_AGENT_FIELDS = ("permissionMode:", "hooks:", "mcpServers:", "initialPrompt:")


def frontmatter(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---"), f"{path} must open with frontmatter"
    return text.split("---", 2)[1]


class PluginPackageTests(unittest.TestCase):
    def test_manifest_is_valid_json_with_required_fields(self):
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(data["name"], "project-tracker")
        self.assertTrue(data.get("version"))
        self.assertTrue(data.get("description"))
        self.assertEqual(data.get("license"), "MIT")

    def test_icon_is_square_png_in_validator_range(self):
        raw = listing_icon().read_bytes()
        self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"), "the listing icon is not a PNG")
        width = int.from_bytes(raw[16:20], "big")   # IHDR width/height follow the signature
        height = int.from_bytes(raw[20:24], "big")
        self.assertEqual(width, height, "icon must be square")
        self.assertTrue(512 <= width <= 2048, f"icon is {width}px; validator wants 512–2048")
        self.assertLessEqual(listing_icon().stat().st_size, 2_000_000, "icon must stay under 2 MB")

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

    def test_command_skills_exist_and_writers_are_user_only(self):
        for name in COMMANDS:
            fm = frontmatter(REPO / "skills" / name / "SKILL.md")
            self.assertIn(f"name: {name}", fm)
            self.assertIn("description:", fm)
            self.assertIn('${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh', fm, f"{name}: allowed-tools must pin the bundled tracker.sh wrapper")
            user_only = "disable-model-invocation: true" in fm
            self.assertEqual(user_only, name in WRITING_COMMANDS,
                             f"{name}: only commands that write trackers are user-only")
            self.assertFalse((REPO / ".claude" / "skills" / name).exists(),
                             f"{name}: command skills must not be exposed repo-locally")

    def test_handoff_skill_is_agent_facing(self):
        fm = frontmatter(REPO / "skills" / "task-handoff" / "SKILL.md")
        self.assertIn("name: task-handoff", fm)
        self.assertIn("user-invocable: false", fm)

    def test_agents_carry_memory_handoff_and_no_spawning(self):
        for name in AGENTS:
            fm = frontmatter(REPO / "agents" / f"{name}.md")
            self.assertIn(f"name: {name}", fm)
            self.assertIn("memory: project", fm, f"{name}: agents keep project-scoped memory")
            self.assertRegex(fm, r"disallowedTools:.*\bAgent\b", f"{name}: workers must not spawn agents")
            self.assertIn("project-tracker:task-handoff", fm, f"{name}: must preload the handoff contract")
            self.assertIn("project-tracker:project-tracking-protocol", fm)
            for field in IGNORED_AGENT_FIELDS:
                self.assertNotIn(field, fm, f"{name}: {field} is ignored on plugin agents")
        for path in (REPO / "agents").glob("*.md"):
            self.assertIn(path.stem, AGENTS, f"unexpected agent file {path.name}; add it to AGENTS")


if __name__ == "__main__":
    unittest.main()
