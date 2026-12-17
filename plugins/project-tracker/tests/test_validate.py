"""Tests for the tracker protocol lint (--validate): finding severities per
rule, the clean-file pass and the CLI exit-code contract (file and folder).
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import serve  # noqa: E402  (module import only — main() never runs)

CLEAN = """# Clean Tracker

## Phase 1 — work

- [x] Ship the thing (verified: tests pass, see tests/test_tracker.py)
- [~] Polish the copy — A. Rivera 2026-12-09
- [ ] Something still open

### Blockers

- [-] Waiting on brand assets — decision owner: A. Rivera.

## Change log

| Date | Who | Change |
|---|---|---|
| 2026-12-09 16:19 | Perseon (ceo) | Opened the tracker with the full protocol shape. |
"""

DIRTY = """---
note: legacy frontmatter
---
## Work

- [x] Declare victory
- [~] Half done
- [-] Stuck here

## Change log

| 2026-12-09 | only two cells |
- 2026-12-08 date-only legacy entry
- 2026-12-07 10:00 no separator anywhere in here
"""


def write(tmp: Path, name: str, text: str) -> Path:
    path = tmp / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


class LintTrackerTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def codes(self, findings):
        return [f["code"] for f in findings]

    def test_clean_tracker_has_no_errors_or_warnings(self):
        findings = serve.lint_tracker(write(self.tmp, "clean/PROGRESS.md", CLEAN))
        bad = [f for f in findings if f["severity"] in ("error", "warn")]
        self.assertEqual(bad, [])

    def test_dirty_tracker_hits_every_rule(self):
        findings = serve.lint_tracker(write(self.tmp, "dirty/PROGRESS.md", DIRTY))
        codes = self.codes(findings)
        for expected in ("frontmatter", "no-title", "done-no-evidence", "wip-no-date",
                         "blocked-no-owner", "row-too-short", "entry-no-split"):
            self.assertIn(expected, codes)
        self.assertIn("legacy-no-time", codes)  # info-level, present but not failing
        self.assertTrue(any(f["severity"] == "warn" for f in findings))

    def test_empty_tracker_warns(self):
        findings = serve.lint_tracker(write(self.tmp, "empty/PROGRESS.md", "# Empty\n\nNothing yet.\n"))
        self.assertIn("no-tasks", self.codes(findings))
        self.assertIn("no-changelog", self.codes(findings))


class ValidateCliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.serve = HERE.parent / "serve.py"

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(self.serve), *args],
                              capture_output=True, text=True)

    def test_clean_file_exits_zero(self):
        path = write(self.tmp, "clean/PROGRESS.md", CLEAN)
        proc = self.run_cli("--validate", str(path))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("1 tracker(s) checked: 0 error(s), 0 warning(s)", proc.stdout)

    def test_dirty_file_exits_one_with_findings(self):
        path = write(self.tmp, "dirty/PROGRESS.md", DIRTY)
        proc = self.run_cli("--validate", str(path))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("done-no-evidence", proc.stdout)

    def test_missing_vision_is_info_only_and_exits_zero(self):
        path = write(self.tmp, "novision/PROGRESS.md", CLEAN)
        findings = serve.lint_tracker(path)
        self.assertEqual([f["severity"] for f in findings if f["code"] == "vision-missing"],
                         ["info"])
        proc = self.run_cli("--validate", str(path))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("INFO vision-missing", proc.stdout)
        self.assertIn("1 tracker(s) checked: 0 error(s), 0 warning(s)", proc.stdout)

    def test_unfilled_vision_is_info_only_and_exits_zero(self):
        path = write(self.tmp, "draft-vision/PROGRESS.md", CLEAN)
        write(self.tmp, "draft-vision/VISION.md",
              "# Draft — Vision\n\n> **Owner:** A. Rivera\n\n## End goal\n\n"
              "<What finished looks like, in the owner's words.>\n")
        findings = serve.lint_tracker(path)
        self.assertEqual([f["severity"] for f in findings if f["code"] == "vision-unfilled"],
                         ["info"])
        proc = self.run_cli("--validate", str(path))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("INFO vision-unfilled", proc.stdout)
        self.assertIn("1 tracker(s) checked: 0 error(s), 0 warning(s)", proc.stdout)

    def test_ready_vision_reports_no_vision_findings(self):
        path = write(self.tmp, "ready-vision/PROGRESS.md", CLEAN)
        write(self.tmp, "ready-vision/VISION.md",
              "# Ready — Vision\n\n> **Owner:** A. Rivera\n\n## End goal\n\n"
              "A finished tracker the owner trusts without double-checking it.\n")
        codes = [f["code"] for f in serve.lint_tracker(path)]
        self.assertNotIn("vision-missing", codes)
        self.assertNotIn("vision-unfilled", codes)

    def test_folder_mode_checks_every_tracker(self):
        write(self.tmp, "roots/good/PROGRESS.md", CLEAN)
        write(self.tmp, "roots/bad/PROGRESS.md", DIRTY)
        proc = self.run_cli("--validate", str(self.tmp / "roots"))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("2 tracker(s) checked", proc.stdout)

    def test_missing_path_is_a_usage_error(self):
        proc = self.run_cli("--validate", str(self.tmp / "nowhere"))
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("not a PROGRESS.md", proc.stderr)


if __name__ == "__main__":
    unittest.main()
