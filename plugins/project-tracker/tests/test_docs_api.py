"""HTTP contract for the owner-editable project docs (VISION.md, AUTONOMY.md).

A real stdlib server on an ephemeral localhost port serves one temp root, so
the tests exercise the same routing, origin checks and file writes the browser
uses.
"""
from __future__ import annotations

import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from datetime import date, timedelta
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import serve  # noqa: E402

TRACKER = """# Demo Project — Progress Tracker

## Phase 1 — work

- [ ] Something open

## Change log

- 2026-12-17 09:00 A. Rivera (owner) - Opened the tracker.
"""

README = """# Demo Project

> **Owner:** A. Rivera
> **Stage:** Build
"""

VISION = """# Demo Project — Vision

> **Owner:** A. Rivera

## End goal

A finished demo.
"""


class DocsApiTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self._old = (list(serve.ROOT_OVERRIDE), list(serve.CLI_ROOTS), serve.LOCAL_ONLY)
        serve.ROOT_OVERRIDE[:] = [self.root]
        serve.CLI_ROOTS[:] = []
        serve.LOCAL_ONLY = True
        self.addCleanup(self._restore)

        self.with_docs = self.root / "with-docs"
        self.no_docs = self.root / "no-docs"
        for folder in (self.with_docs, self.no_docs):
            folder.mkdir()
            (folder / "PROGRESS.md").write_text(TRACKER.replace("Demo Project", folder.name.title()), encoding="utf-8")
            (folder / "README.md").write_text(README.replace("Demo Project", folder.name.title()), encoding="utf-8")
        (self.with_docs / "VISION.md").write_text(VISION, encoding="utf-8")

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), serve.Handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.httpd.server_close)
        self.addCleanup(self.httpd.shutdown)

    def _restore(self):
        serve.ROOT_OVERRIDE[:] = self._old[0]
        serve.CLI_ROOTS[:] = self._old[1]
        serve.LOCAL_ONLY = self._old[2]

    def request(self, method: str, path: str, body=None, headers: dict | None = None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        hdrs = dict(headers or {})
        data = None
        if body is not None:
            data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json")
        conn.request(method, path, body=data, headers=hdrs)
        resp = conn.getresponse()
        raw = resp.read()
        conn.close()
        try:
            parsed = json.loads(raw) if raw else None
        except Exception:
            parsed = raw
        return resp.status, parsed

    def test_get_existing_vision_returns_content(self):
        status, data = self.request("GET", "/api/projects/with-docs/docs/vision")
        self.assertEqual(status, 200)
        self.assertEqual(data["kind"], "vision")
        self.assertEqual(data["filename"], "VISION.md")
        self.assertTrue(data["exists"])
        self.assertEqual(data["content"], VISION)

    def test_get_missing_doc_returns_a_filled_starter(self):
        status, data = self.request("GET", "/api/projects/no-docs/docs/autonomy")
        self.assertEqual(status, 200)
        self.assertFalse(data["exists"])
        self.assertEqual(data["filename"], "AUTONOMY.md")
        self.assertEqual(data["content"], "")
        starter = data["starter"]
        self.assertIn("# No-Docs — Autonomy", starter)
        self.assertIn("**Owner:** A. Rivera", starter)
        self.assertIn("**Level:** report", starter)
        shadow = (date.today() + timedelta(days=7)).isoformat()
        self.assertIn(f"**Shadow ends:** {shadow}", starter)
        self.assertNotIn("{{PROJECT_NAME}}", starter)
        self.assertNotIn("{{OWNER}}", starter)

    def test_get_missing_vision_starter_uses_the_scaffold_template(self):
        status, data = self.request("GET", "/api/projects/no-docs/docs/vision")
        self.assertEqual(status, 200)
        self.assertFalse(data["exists"])
        self.assertEqual(data["filename"], "VISION.md")
        self.assertIn("No-Docs — Vision", data["starter"])
        self.assertIn("## End goal", data["starter"])

    def test_post_saves_vision_to_disk_and_get_reads_it_back(self):
        body = "# Demo Project — Vision\n\n## End goal\n\nShip the thing."
        status, data = self.request("POST", "/api/projects/with-docs/docs/vision", {"content": body})
        self.assertEqual(status, 200)
        self.assertEqual(data["filename"], "VISION.md")
        self.assertEqual(data["content"], body + "\n")
        self.assertEqual(data["bytes"], len((body + "\n").encode("utf-8")))
        on_disk = (self.with_docs / "VISION.md").read_text(encoding="utf-8")
        self.assertEqual(on_disk, body + "\n")
        status, got = self.request("GET", "/api/projects/with-docs/docs/vision")
        self.assertEqual(status, 200)
        self.assertEqual(got["content"], body + "\n")

    def test_post_creates_a_missing_doc(self):
        status, data = self.request("POST", "/api/projects/no-docs/docs/autonomy",
                                    {"content": "# No-Docs — Autonomy\n\n- **Level:** report\n"})
        self.assertEqual(status, 200)
        self.assertTrue(data["exists"])
        self.assertTrue((self.no_docs / "AUTONOMY.md").is_file())

    def test_tracker_is_not_writable_through_the_doc_route(self):
        before = (self.with_docs / "PROGRESS.md").read_bytes()
        status, _ = self.request("POST", "/api/projects/with-docs/docs/vision", {"content": "changed\n"})
        self.assertEqual(status, 200)
        self.assertEqual((self.with_docs / "PROGRESS.md").read_bytes(), before)
        for kind in ("progress", "tracker", "readme", "decisions"):
            status, _ = self.request("POST", f"/api/projects/with-docs/docs/{kind}", {"content": "x"})
            self.assertEqual(status, 404, kind)

    def test_cross_origin_post_is_refused(self):
        before = (self.with_docs / "VISION.md").read_text(encoding="utf-8")
        status, data = self.request("POST", "/api/projects/with-docs/docs/vision",
                                    {"content": "evil\n"}, headers={"Origin": "https://evil.example"})
        self.assertEqual(status, 403)
        self.assertIn("Cross-origin", data["error"])
        self.assertEqual((self.with_docs / "VISION.md").read_text(encoding="utf-8"), before)

    def test_bad_bodies_are_rejected(self):
        status, _ = self.request("POST", "/api/projects/with-docs/docs/vision", {"content": 7})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/api/projects/with-docs/docs/vision", ["not", "an", "object"])
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/api/projects/with-docs/docs/vision", b"{not json")
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/api/projects/with-docs/docs/vision", {})
        self.assertEqual(status, 400)

    def test_oversized_content_is_rejected(self):
        big = "a" * (serve.MAX_DOC_BYTES + 1)
        status, _ = self.request("POST", "/api/projects/with-docs/docs/vision", {"content": big})
        self.assertEqual(status, 413)
        self.assertEqual((self.with_docs / "VISION.md").read_text(encoding="utf-8"), VISION)

    def test_unknown_project_is_404(self):
        status, _ = self.request("GET", "/api/projects/nope/docs/vision")
        self.assertEqual(status, 404)
        status, _ = self.request("POST", "/api/projects/nope/docs/vision", {"content": "x"})
        self.assertEqual(status, 404)

    def test_invalid_slug_is_404(self):
        status, _ = self.request("GET", "/api/projects/..%2Fwith-docs/docs/vision")
        self.assertEqual(status, 404)

    def test_symlinked_doc_is_refused(self):
        target = self.root / "outside.txt"
        target.write_text("outside\n", encoding="utf-8")
        link = self.no_docs / "VISION.md"
        try:
            link.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are not available on this platform")
        status, _ = self.request("GET", "/api/projects/no-docs/docs/vision")
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/api/projects/no-docs/docs/vision", {"content": "overwrite\n"})
        self.assertEqual(status, 400)
        self.assertEqual(target.read_text(encoding="utf-8"), "outside\n")

    def test_directory_in_place_of_doc_is_refused(self):
        (self.no_docs / "AUTONOMY.md").mkdir()
        status, _ = self.request("GET", "/api/projects/no-docs/docs/autonomy")
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
