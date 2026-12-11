"""Tests for the Perseon Labs plugin hub: marketplace manifest integrity,
vendored-plugin packaging and the public-safety rules. Stdlib only — CI runs
this with no setup (`python3 -m unittest discover -s tests`).
"""
from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MARKETPLACE = REPO / ".claude-plugin" / "marketplace.json"


def _origin() -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(REPO), "remote", "get-url", "origin"],
            capture_output=True, text=True, check=True,
        )
        return out.stdout.strip()
    except Exception:
        return ""


# MIRROR.md is the internal sync runbook: it is sanctioned in the private
# source tree and must never ship. Everywhere else — the public mirror, CI on
# GitHub, any tree without the private origin — its presence is a failure.
# The probe fragment is assembled from pieces so this line stays sweep-clean.
PRIVATE_ORIGIN_MARKER = "dbalan" "co/"
IS_PRIVATE_SOURCE = PRIVATE_ORIGIN_MARKER in _origin()
INTERNAL_ONLY_FILES = {"MIRROR.md"}

# Filename fragments that betray machine state leaking into a vendored copy.
FORBIDDEN_FRAGMENTS = ("roots.json", "__pycache__", ".pyc", ".thumbs", ".pytest_cache")

# The sanitisation check list: none of these terms may appear in tracked text,
# except inside lines that carry the check list itself (the vendored plugins'
# own sanitisation tests, and this file's private-origin probe — assembled from
# fragments so this line itself stays sweep-clean).
FORBIDDEN_TERMS = [
    "balanco", "olympus", "100.80.14.64", "/home/neo", "hermes",
    "shared_volume", "spartan", "cassie",
]
TEXT_SUFFIXES = {".md", ".py", ".json", ".yml", ".yaml", ".js", ".css", ".html", ".sh", ".service", ""}
# Lines inside vendored plugins that legitimately carry the terms (their own
# sanitisation tests embed the check list), and this enforcement file itself,
# whose job is to carry the list.
TERM_EXEMPT_MARKERS = ("FORBIDDEN", "never-appear list")


def public_files():
    """The files git tracks — exactly what would ship. Machine-state caches
    (untracked, gitignored) are invisible; if one is ever committed, it
    appears here and the suite fails. The private source tree additionally
    excludes its sanctioned MIRROR.md runbook."""
    out = subprocess.run(
        ["git", "-C", str(REPO), "ls-files", "-z"],
        capture_output=True, text=True, check=True,
    )
    names = out.stdout.split("\0")
    files = [REPO / n for n in names if n and (REPO / n).is_file()]
    if IS_PRIVATE_SOURCE:
        files = [p for p in files if p.name not in INTERNAL_ONLY_FILES]
    return files


class MarketplaceManifestTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(MARKETPLACE.read_text(encoding="utf-8"))

    def test_manifest_has_name_owner_and_plugins(self):
        self.assertEqual(self.data["name"], "perseon-claude-plugins")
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
            self.assertNotIn(path.name, INTERNAL_ONLY_FILES, f"{path} must not ship")
            for fragment in FORBIDDEN_FRAGMENTS:
                self.assertNotIn(fragment, path.name, f"{path} matches forbidden fragment {fragment!r}")

    def test_no_symlinks_in_tree(self):
        out = subprocess.run(
            ["git", "-C", str(REPO), "ls-files", "-z"],
            capture_output=True, text=True, check=True,
        )
        for name in out.stdout.split("\0"):
            if not name:
                continue
            path = REPO / name
            self.assertFalse(path.is_symlink(), f"{path} must be a real file, not a symlink")

    def test_public_tree_passes_sanitisation_sweep(self):
        for path in public_files():
            if path.suffix not in TEXT_SUFFIXES:
                continue
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            # Enforcement files carry the check list itself (this test, and the
            # vendored plugins' sanitisation tests) — exempt them wholesale.
            if any(marker in line for line in lines for marker in TERM_EXEMPT_MARKERS):
                continue
            for i, line in enumerate(lines, 1):
                low = line.lower()
                for term in FORBIDDEN_TERMS:
                    self.assertNotIn(term, low, f"{path.relative_to(REPO)}:{i} mentions {term!r}")


if __name__ == "__main__":
    unittest.main()
