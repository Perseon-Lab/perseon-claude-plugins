"""Tests for the Claude Code plugin package: manifest, icon, the two bundled
skills and the repo-local skill symlinks. Stdlib only — catches packaging
drift without needing the Claude CLI (the authoritative check is
`claude plugin validate`).
"""
from __future__ import annotations

import json
import subprocess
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
# Repo-local exposure: EVERY bundled skill is symlinked into .claude/skills and every
# plugin agent into .claude/agents, so sessions opened in a checkout auto-load them
# (owner decision 2026-12-11; before that only the two big skills were exposed, to
# keep bare command names like `status` out of the session). Hub copies exclude
# .claude/ wholesale — this is repo-local only and never ships to the plugin.
COMMANDS = ["status", "next", "delegate", "plan", "log", "close-phase", "new-project", "digest",
            "autonomous-project-management"]
WRITING_COMMANDS = {"delegate", "plan", "log", "close-phase", "new-project",
                    "autonomous-project-management"}
AGENTS = ["researcher", "writer", "builder", "reviewer", "tracker-keeper"]
AGENT_LINKS = [REPO / ".claude" / "agents" / f"{name}.md" for name in AGENTS]
# Repo-local exposure (.claude/) exists only in the source checkout; the vendored
# marketplace copy ships without it, so these tests skip there by design.
REPO_LOCAL_EXPOSURE = (REPO / ".claude" / "skills").is_dir()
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

    @unittest.skipUnless(REPO_LOCAL_EXPOSURE, "source checkout only; vendored copies ship no .claude/")
    def test_repo_local_symlinks_resolve_to_bundled_skills(self):
        for name, link in zip(SKILLS, SYMLINKS):
            self.assertTrue(link.is_symlink(), f".claude/skills/{name} must stay a symlink")
            self.assertEqual(link.resolve(), SKILLS[name].resolve().parent)
            through = (link / "SKILL.md").read_text(encoding="utf-8")  # reads through the link
            self.assertTrue(through.startswith("---"))

    @unittest.skipUnless(REPO_LOCAL_EXPOSURE, "source checkout only; vendored copies ship no .claude/")
    def test_all_bundled_skills_exposed_repo_locally(self):
        exposed = sorted(p.name for p in (REPO / ".claude" / "skills").iterdir())
        bundled = sorted(p.name for p in (REPO / "skills").iterdir())
        self.assertEqual(exposed, bundled, ".claude/skills must mirror skills/ exactly")
        for link in (REPO / ".claude" / "skills").iterdir():
            through = (link / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(through.startswith("---"), f"{link.name}: link does not resolve to a SKILL.md")

    @unittest.skipUnless(REPO_LOCAL_EXPOSURE, "source checkout only; vendored copies ship no .claude/")
    def test_all_plugin_agents_exposed_repo_locally(self):
        for name, link in zip(AGENTS, AGENT_LINKS):
            self.assertTrue(link.is_symlink(), f".claude/agents/{name}.md must stay a symlink")
            self.assertEqual(link.resolve(), (REPO / "agents" / f"{name}.md").resolve())

    def test_command_skills_exist_and_writers_are_user_only(self):
        for name in COMMANDS:
            fm = frontmatter(REPO / "skills" / name / "SKILL.md")
            self.assertIn(f"name: {name}", fm)
            self.assertIn("description:", fm)
            self.assertIn('${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh', fm, f"{name}: allowed-tools must pin the bundled tracker.sh wrapper")
            user_only = "disable-model-invocation: true" in fm
            self.assertEqual(user_only, name in WRITING_COMMANDS,
                             f"{name}: only commands that write trackers are user-only")

    def test_autonomous_project_management_skill_contract(self):
        fm = frontmatter(REPO / "skills" / "autonomous-project-management" / "SKILL.md")
        self.assertIn('argument-hint: "setup | run | status [project slug or folder]"', fm)
        self.assertIn('Bash(bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" *)', fm)
        self.assertIn("Bash(date *)", fm, "the unattended pre-approval also covers the date tool")
        asset = REPO / "skills" / "autonomous-project-management" / "assets" / "AUTONOMY.md"
        self.assertTrue(asset.is_file(), "the skill must ship assets/AUTONOMY.md")
        text = asset.read_text(encoding="utf-8")
        for label in ("Level", "Shadow ends", "Tasks per run", "Run limit", "Runs per day",
                      "Allowed agents", "Checks", "Write scope", "Owner-gated",
                      "Follow-up tasks", "New phases"):
            self.assertIn(label, text, f"assets/AUTONOMY.md is missing the '{label}' label")
        self.assertTrue((REPO / "docs" / "AUTONOMY.md").is_file(), "docs/AUTONOMY.md must exist")

    def test_tracker_wrapper_serves_report_and_validate(self):
        wrapper = REPO / "scripts" / "tracker.sh"
        report = subprocess.run(["bash", str(wrapper), "--report", str(REPO / "demo" / "harbor-website")],
                                capture_output=True, text=True, check=True)
        data = json.loads(report.stdout)
        self.assertEqual(data["projects"][0]["slug"], "harbor-website")
        self.assertIn("tasks", data["projects"][0])
        validate = subprocess.run(["bash", str(wrapper), "--validate", str(REPO / "demo")],
                                  capture_output=True, text=True)
        self.assertEqual(validate.returncode, 0, validate.stdout + validate.stderr)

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
