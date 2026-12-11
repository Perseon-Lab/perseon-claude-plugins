"""Tests for the read-only JSON report (--report): the shape the bundled
commands and agents rely on, counts that agree with the task list, both
target forms (folder and single tracker) and the bad-path exit.
"""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEMO = REPO / "demo"


def report(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(REPO / "serve.py"), *args],
                          capture_output=True, text=True, timeout=60)


class ReportTests(unittest.TestCase):
    def test_folder_report_lists_every_demo_project_with_full_detail(self):
        out = report("--report", str(DEMO))
        self.assertEqual(out.returncode, 0, out.stderr)
        projects = json.loads(out.stdout)["projects"]
        self.assertEqual(sorted(p["slug"] for p in projects),
                         sorted(p.name for p in DEMO.iterdir() if (p / "PROGRESS.md").exists()))
        for p in projects:
            for key in ("title", "owner", "stage", "counts", "blockers", "tasks",
                        "changelog", "last_change", "path", "tracker"):
                self.assertIn(key, p, f"{p['slug']}: missing {key}")
            self.assertTrue(Path(p["tracker"]).is_file())
            tally = {s: sum(t["state"] == s for t in p["tasks"]) for s in p["counts"]}
            self.assertEqual(tally, p["counts"], f"{p['slug']}: counts disagree with tasks")

    def test_single_tracker_and_root_session_forms(self):
        one = json.loads(report("--report", str(DEMO / "harbor-website" / "PROGRESS.md")).stdout)
        self.assertEqual([p["slug"] for p in one["projects"]], ["harbor-website"])
        rooted = json.loads(report("--root", str(DEMO), "--report").stdout)
        self.assertEqual(len(rooted["projects"]), len(json.loads(report("--report", str(DEMO)).stdout)["projects"]))

    def test_changelog_is_newest_first(self):
        for p in json.loads(report("--report", str(DEMO)).stdout)["projects"]:
            stamps = [(e["date"], e["time"] or "") for e in p["changelog"]]
            self.assertEqual(stamps, sorted(stamps, reverse=True), p["slug"])

    def test_bad_path_exits_non_zero_without_output(self):
        out = report("--report", str(DEMO / "no-such-folder"))
        self.assertNotEqual(out.returncode, 0)
        self.assertEqual(out.stdout, "")


if __name__ == "__main__":
    unittest.main()
