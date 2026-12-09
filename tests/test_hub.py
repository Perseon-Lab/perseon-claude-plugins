"""Tests for the Perseon Labs plugin hub: marketplace manifest integrity,
vendored-plugin packaging and the public-safety rules. Stdlib only — CI runs
this with no setup (`python3 -m unittest discover -s tests`).
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MARKETPLACE = REPO / ".claude-plugin" / "marketplace.json"

# Files that must never exist in the public tree, and filename fragments that
# betray machine state leaking into a vendored copy.
FORBIDDEN_FILENAMES = {"MIRROR.md"}
FORBIDDEN_FRAGMENTS = ("roots.json", "__pycache__", ".pyc", ".thumbs", ".pytest_cache")

# The sanitisation check list: none of these terms may appear in tracked text,
# except inside lines that carry the check list itself (the vendored plugins'
# own sanitisation tests).
FORBIDDEN_TERMS = [
    "balanco", "olympus", "100.80.14.64", "/home/neo", "hermes",
    "shared_volume", "spartan", "cassie",
]
TERM_EXEMPT_MARKERS = ("FORBIDDEN", "never-appear list")
TEXT_SUFFIXES = {".md", ".py", ".json", ".yml", ".yaml", ".js", ".css", ".html", ".sh", ".service", ""}


def public_files():
    """Every real file in the tree, excluding Git internals."""
    return [p for p in REPO.rglob("*")
            if p.is_file() and ".git" not in p.parts and not p.is_symlink()]


class MarketplaceManifestTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(MARKETPLACE.read_text(encoding="utf-8"))

    def test_manifest_has_name_owner_and_plugins(self):
        self.assertEqual(self.data["name"], "perseon-labs")
        self.assertTrue(self.data.get("owner", {}).get("name"))
        self.assertIsInstance(self.data["plugins"], list)
        self.assertGreaterEqual(len(self.data["plugins"]), 1)

    def test_every_plugin_source_exists_and_matches_its_manifest(self):
        for entry in self.data["plugins"]:
            src = REPO / entry["source"]
            self.assertTrue(src.is_dir(), f"{entry['name']}: vendored source dir missing")
            manifest = json.loads((src / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["name"], entry["name"], "marketplace/plugin name mismatch")
            self.assertTrue(manifest.get("version"), f"{entry['name']}: plugin version missing")
            self.assertTrue(manifest.get("description"), f"{entry['name']}: plugin description missing")

    def test_every_plugin_carries_readme_and_license(self):
        for entry in self.data["plugins"]:
            src = REPO / entry["source"]
            self.assertTrue((src / "README.md").is_file(), f"{entry['name']}: README missing")
            self.assertTrue((src / "LICENSE").is_file(), f"{entry['name']}: LICENSE missing")


class PublicSafetyTests(unittest.TestCase):
    def test_no_internal_only_files_in_tree(self):
        for path in public_files():
            self.assertNotIn(path.name, FORBIDDEN_FILENAMES, f"{path} must not ship")
            for fragment in FORBIDDEN_FRAGMENTS:
                self.assertNotIn(fragment, path.name, f"{path} matches forbidden fragment {fragment!r}")

    def test_no_symlinks_in_tree(self):
        for path in REPO.rglob("*"):
            if ".git" in path.parts:
                continue
            self.assertFalse(path.is_symlink(), f"{path} must be a real file, not a symlink")

    def test_public_tree_passes_sanitisation_sweep(self):
        for path in public_files():
            if path.suffix not in TEXT_SUFFIXES:
                continue
            for i, line in enumerate(
                path.read_text(encoding="utf-8", errors="replace").splitlines(), 1
            ):
                if any(marker in line for marker in TERM_EXEMPT_MARKERS):
                    continue
                low = line.lower()
                for term in FORBIDDEN_TERMS:
                    self.assertNotIn(term, low, f"{path.relative_to(REPO)}:{i} mentions {term!r}")


if __name__ == "__main__":
    unittest.main()
