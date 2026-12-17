"""Tests for the Project Tracker app (stdlib only: python3 -m unittest discover -s tests).

Covers the parse contract the app serves: task states, section tracking,
both change-log formats and their sort order, blockers, decision registers,
root collection, slug validation and artifact listing.
"""
from __future__ import annotations

import io
import json
import contextlib
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import serve  # noqa: E402  (module import only — main() never runs)


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


TRACKER = """# Aurora Website

## Phase 1 — foundations
- [x] Set up repo
- [~] Design tokens
- [ ] Draft homepage copy

### Blockers
- [-] Waiting on brand assets from client

## Change log
| Date | Who | Change |
|---|---|---|
| 2026-12-01 | A. Rivera | kicked off redesign |
| 2026-12-03 | A. Rivera | shipped design tokens draft |
| 2026-12-02 | J. Doe | repo scaffolded |

- 2026-12-04 A. Rivera: cut homepage copy scope
- 2026-12-04 J. Doe: fixed nav overlap
"""


class TempRootTestCase(unittest.TestCase):
    """Base: a temp scan root with one tracked project."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.old = (list(serve.CLI_ROOTS), list(serve.ROOT_OVERRIDE), list(serve.SAVED_ROOTS))
        self.addCleanup(self.restore)

    def restore(self) -> None:
        serve.CLI_ROOTS[:] = self.old[0]
        serve.ROOT_OVERRIDE[:] = self.old[1]
        serve.SAVED_ROOTS[:] = self.old[2]

    def project(self, slug: str, tracker: str = TRACKER) -> Path:
        return write(self.root / slug / "PROGRESS.md", tracker)


class TestParseTracker(TempRootTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.md = self.project("aurora-website")
        self.p = serve.parse_tracker(self.md)

    def test_title_from_h1(self):
        self.assertEqual(self.p["title"], "Aurora Website")

    def test_task_states(self):
        states = [(t["state"], t["text"]) for t in self.p["tasks"]]
        self.assertIn(("done", "Set up repo"), states)
        self.assertIn(("wip", "Design tokens"), states)
        self.assertIn(("open", "Draft homepage copy"), states)
        self.assertIn(("blocked", "Waiting on brand assets from client"), states)
        self.assertEqual(self.p["counts"], {"done": 1, "wip": 1, "open": 1, "blocked": 1})

    def test_sections_tracked(self):
        sec = {t["text"]: t["section"] for t in self.p["tasks"]}
        self.assertEqual(sec["Set up repo"], "phase 1 — foundations")
        self.assertIn("blocker", sec["Waiting on brand assets from client"])

    def test_blockers_prefer_blocker_sections_over_state(self):
        # a non-blocked task inside a Blockers section still counts as a blocker
        texts = [b["text"] for b in self.p["blockers"]]
        self.assertIn("Waiting on brand assets from client", texts)

    def test_table_and_bullet_logs_merge_newest_first(self):
        dates = [r["date"] for r in self.p["changelog"]]
        self.assertEqual(dates, sorted(dates, reverse=True))
        self.assertEqual(dates[0], "2026-12-04")

    def test_latest_appended_entry_first_within_a_day(self):
        top = self.p["changelog"][0]
        self.assertEqual(top["who"], "J. Doe")
        self.assertEqual(top["change"], "fixed nav overlap")

    def test_name_role_dash_separator(self):
        # canonical agent format: "- YYYY-MM-DD HH:MM Name (role) - change"
        text = """# Role Dash

## Change log
- 2026-12-09 16:19 Perseon (ceo) - ceo verification of the R1 rebuild
- 2026-12-09 15:40 Forge (build): colon form still parses
- 2026-12-09 Nereus: note - with an internal dash stays in the change text
"""
        md = write(self.root / "role-dash/PROGRESS.md", text)
        p = serve.parse_tracker(md)
        top = p["changelog"][0]
        self.assertEqual(top["who"], "Perseon (ceo)")
        self.assertEqual(top["time"], "16:19")
        self.assertEqual(top["change"], "ceo verification of the R1 rebuild")
        colon = next(r for r in p["changelog"] if r["who"] == "Forge (build)")
        self.assertEqual(colon["change"], "colon form still parses")
        legacy = next(r for r in p["changelog"] if r["who"] == "Nereus")
        self.assertEqual(legacy["change"], "note - with an internal dash stays in the change text")

    def test_two_line_stamp_entry(self):
        # bare "YYYY-MM-DD HH:MM" line followed by "Name (role) - change" line
        text = """# Two Line

## Change log
2026-12-09 16:19
Perseon (ceo) - verification entry on its own line
"""
        md = write(self.root / "two-line/PROGRESS.md", text)
        p = serve.parse_tracker(md)
        self.assertEqual(len(p["changelog"]), 1)
        e = p["changelog"][0]
        self.assertEqual((e["date"], e["time"]), ("2026-12-09", "16:19"))
        self.assertEqual(e["who"], "Perseon (ceo)")
        self.assertEqual(e["change"], "verification entry on its own line")

    def test_log_times_parsed_and_normalized(self):
        text = """# Timed Log

## Change log
- 2026-12-09 9:05 Forge (build): timed bullet, single-digit hour
- 2026-12-09 14:37 Quill: later same day
- 2026-12-09 Astra: date-only entry
| Date | Who | Change |
|---|---|---|
| 2026-12-08 23:59 | Sentinel | timed table row |
| 2026-12-08 | Sentinel | date-only table row |
"""
        md = write(self.root / "timed-log/PROGRESS.md", text)
        p = serve.parse_tracker(md)
        entries = p["changelog"]
        self.assertEqual(entries[0]["time"], "14:37")  # newest first: later time on top
        self.assertEqual(entries[1]["time"], "09:05")  # zero-padded
        self.assertIsNone(entries[2]["time"])          # date-only bullet
        self.assertEqual(entries[3]["time"], "23:59")  # timed table row
        self.assertIsNone(entries[4]["time"])          # date-only table row
        self.assertEqual(p["last_change"], "2026-12-09 14:37")

    def test_bullet_rows_split_who_at_first_colon(self):
        row = next(r for r in self.p["changelog"] if r["date"] == "2026-12-01")
        self.assertEqual(row["who"], "A. Rivera")
        self.assertEqual(row["change"], "kicked off redesign")

    def test_summary_log_capped_detail_log_full(self):
        self.assertLessEqual(len(self.p["log"]), serve.MAX_LOG_ROWS)
        self.assertEqual(len(self.p["log"]), serve.MAX_LOG_ROWS)
        self.assertEqual(len(self.p["changelog"]), 5)
        self.assertEqual(self.p["last_change"], "2026-12-04")

    def test_no_log(self):
        p = serve.parse_tracker(self.project("empty", "# Bare\n- [x] only task\n"))
        self.assertEqual(p["changelog"], [])
        self.assertEqual(p["last_change"], "")


class TestCleanMeta(unittest.TestCase):
    def test_owner_line(self):
        line = "- **Owner:** A. Rivera · accountable for launch"
        self.assertEqual(serve.clean_meta(line, "Owner"), "A. Rivera")

    def test_missing_label(self):
        self.assertEqual(serve.clean_meta("no metadata here", "Owner"), "")


class TestReadmeMeta(TempRootTestCase):
    def test_owner_and_stage(self):
        folder = self.project("meta-project").parent
        write(folder / "README.md",
              "# Meta\n\n**Owner:** J. Doe\n**Stage:** Discovery · phase 1 of 3\n")
        meta = serve.parse_readme(folder / "README.md")
        self.assertEqual(meta["owner"], "J. Doe")
        self.assertEqual(meta["stage"], "Discovery")

    def test_missing_readme(self):
        meta = serve.parse_readme(self.root / "ghost" / "README.md")
        self.assertEqual(meta, {"owner": "", "stage": ""})

    def test_status_date(self):
        folder = self.project("stated").parent
        write(folder / "PROJECT-STATUS.md", "# Status\n**Status date:** 2026-12-05\n")
        self.assertEqual(serve.status_date(folder), "2026-12-05")


class TestCollectRoots(TempRootTestCase):
    def test_root_with_own_progress_md(self):
        md = write(self.root / "PROGRESS.md", "# Solo\n")
        self.assertEqual(serve.collect_roots([self.root]), [md])

    def test_subfolders_with_progress_md(self):
        a = self.project("alpha")
        b = self.project("beta")
        self.assertEqual(serve.collect_roots([self.root]), [a, b])  # sorted by name

    def test_skip_dirs(self):
        for name in ("_template", "_archived", "_backup", "public", "node_modules", ".git"):
            write(self.root / name / "PROGRESS.md", "# skip\n")
        self.assertEqual(serve.collect_roots([self.root]), [])

    def test_untracked_root_warns(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            out = serve.collect_roots([self.root / "nowhere"])
        self.assertEqual(out, [])
        self.assertIn("warning", err.getvalue())


class TestFindTracker(TempRootTestCase):
    def test_finds_by_slug(self):
        md = self.project("aurora-website")
        serve.ROOT_OVERRIDE.append(self.root)
        self.assertEqual(serve.find_tracker("aurora-website"), md)

    def test_rejects_bad_slugs(self):
        for slug in ("../escape", "", "Aurora", "a" * 65, "has space", "a/b"):
            self.assertIsNone(serve.find_tracker(slug), slug)


class TestDecisions(TempRootTestCase):
    def test_open_and_resolutions(self):
        folder = self.project("decided").parent
        write(folder / "planning" / "decisions.md", """# Decisions

## Open questions
| D-01 | hosted or self-host? | pricing depends on it |

## Resolutions
| D-02 | stdlib only | no dependencies to maintain |
""")
        d = serve.decisions_of(folder)
        self.assertEqual(d["open"], [["D-01", "hosted or self-host?", "pricing depends on it"]])
        self.assertEqual(d["resolutions"], [["D-02", "stdlib only", "no dependencies to maintain"]])

    def test_absent_file(self):
        self.assertIsNone(serve.decisions_of(self.project("plain").parent))


class TestArtifacts(TempRootTestCase):
    def test_listing_type_and_order(self):
        folder = self.project("seller").parent
        new = write(folder / "exports" / "report.pdf", "%PDF-1.4 fake")
        old = write(folder / "shot.png", "png")
        write(folder / "notes.md", "excluded type")
        pre = time.time() - 60
        import os
        os.utime(old, (pre, pre))
        arts = serve.list_artifacts(folder)
        self.assertEqual([a["path"] for a in arts], ["exports/report.pdf", "shot.png"])
        self.assertEqual(arts[0]["bytes"], len("%PDF-1.4 fake"))
        self.assertIn("bytes", json.dumps(arts))  # serialisable payload

    def test_skip_dirs_and_cap(self):
        folder = self.project("capped").parent
        for i in range(serve.MAX_ARTIFACTS + 5):
            write(folder / f"out-{i:02d}.pdf", "x")
        write(folder / ".hidden" / "junk.pdf", "x")
        write(folder / "node_modules" / "junk.pdf", "x")
        arts = serve.list_artifacts(folder)
        self.assertEqual(serve.MAX_ARTIFACTS, 36)
        self.assertEqual(len(arts), serve.MAX_ARTIFACTS)
        self.assertTrue(all(a["path"].startswith("out-") for a in arts))

    def test_true_outputs_rank_above_newer_qa_evidence_and_scratch(self):
        folder = self.project("ranked").parent
        older = time.time() - 60
        paths = [
            "production/volume-1.pdf",
            "production/gumroad-assets/final-cover.png",
            "exports/storefront.png",
            "manuscript/complete.pdf",
            "root-output.png",
        ]
        for item in paths:
            path = write(folder / item, "output")
            import os
            os.utime(path, (older, older))
        for item in ("production/gumroad-assets/qa/check.png",
                     "exports/evidence/proof.pdf", "review/_scratch/work.png"):
            write(folder / item, "support")

        arts = serve.list_artifacts(folder)
        listed = [a["path"] for a in arts]
        self.assertEqual(set(listed[:5]), set(paths))
        self.assertEqual(set(listed[5:]), {
            "production/gumroad-assets/qa/check.png",
            "exports/evidence/proof.pdf",
            "review/_scratch/work.png",
        })

    def test_review_and_research_rank_above_renderer_source(self):
        folder = self.project("support-order").parent
        oldest = time.time() - 120
        for item in ("review/sign-off.pdf", "research/source-image.png"):
            path = write(folder / item, "support")
            import os
            os.utime(path, (oldest, oldest))
        write(folder / "production/gumroad-assets/src/render.html", "renderer")

        paths = [a["path"] for a in serve.list_artifacts(folder)]
        self.assertLess(paths.index("review/sign-off.pdf"),
                        paths.index("production/gumroad-assets/src/render.html"))
        self.assertLess(paths.index("research/source-image.png"),
                        paths.index("production/gumroad-assets/src/render.html"))


class TestProjectRow(TempRootTestCase):
    def test_row_shape_and_next_preview_prefers_wip(self):
        folder = self.project("aurora-website").parent
        write(folder / "README.md", "# A\n**Owner:** A. Rivera\n**Stage:** Build · phase 2 of 3\n")
        row = serve.project_row(self.root / "aurora-website" / "PROGRESS.md")
        self.assertEqual(row["slug"], "aurora-website")
        self.assertEqual(row["owner"], "A. Rivera")
        self.assertEqual(row["stage"], "Build")
        self.assertEqual(row["next_preview"], "Design tokens")
        self.assertEqual(row["counts"]["done"], 1)

    def test_next_preview_truncated(self):
        p = serve.project_row(write(self.root / "long" / "PROGRESS.md",
                                    "# Long\n- [ ] " + "x" * 300 + "\n"))
        self.assertEqual(len(p["next_preview"]), 180)

    def test_rel_displays_scan_root_relative_outside_workspace(self):
        md = self.project("aurora-website")
        serve.ROOT_OVERRIDE.append(self.root)
        # Premise: a scan root outside BASE_DIR. Patch BASE_DIR so the test holds
        # even when TMPDIR sits inside it (e.g. the harness temp dir under $HOME).
        with mock.patch.object(serve, "BASE_DIR", Path("/__no_such_base__/nested")):
            self.assertEqual(serve._rel(md.parent), "aurora-website")

    def test_root_override_ignores_saved_registry(self):
        self.project("demo-only")
        serve.SAVED_ROOTS.append(self.root / "elsewhere")  # machine registry must not leak in
        serve.ROOT_OVERRIDE.append(self.root)
        slugs = {md.parent.name for md in serve.collect_roots(serve.scan_roots())}
        self.assertEqual(slugs, {"demo-only"})


if __name__ == "__main__":
    unittest.main()
