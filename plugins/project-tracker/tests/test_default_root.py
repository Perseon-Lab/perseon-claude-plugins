"""Tests for the saved projects folder (roots.json "default_root"): loading,
saving, scan-root selection and the --set-default-root state contract.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import serve  # noqa: E402  (module import only — main() never runs)


class DefaultRootTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.config = tmp / "roots.json"
        self.saved = tmp / "saved-projects"
        self.saved.mkdir()
        self._old = (serve.CONFIG_FILE, serve.SAVED_ROOTS, serve.SAVED_DEFAULT_ROOT)
        serve.CONFIG_FILE = self.config
        serve.SAVED_ROOTS = []
        serve.SAVED_DEFAULT_ROOT = None
        self.addCleanup(self._restore)

    def _restore(self):
        serve.CONFIG_FILE, serve.SAVED_ROOTS, serve.SAVED_DEFAULT_ROOT = self._old

    def test_defaults_when_no_config(self):
        serve.load_saved_roots()
        self.assertIsNone(serve.SAVED_DEFAULT_ROOT)
        self.assertEqual(serve.default_scan_root(), serve.DEFAULT_ROOT)
        self.assertEqual(serve.scan_roots(), [serve.DEFAULT_ROOT])

    def test_loads_saved_default_and_scans_it_first(self):
        self.config.write_text(json.dumps({"default_root": str(self.saved)}), encoding="utf-8")
        serve.load_saved_roots()
        self.assertEqual(serve.SAVED_DEFAULT_ROOT, self.saved.resolve())
        self.assertEqual(serve.default_scan_root(), self.saved.resolve())
        self.assertEqual(serve.scan_roots()[0], self.saved.resolve())

    def test_save_preserves_default_and_extra_roots(self):
        serve.SAVED_ROOTS = [self.saved]
        serve.SAVED_DEFAULT_ROOT = self.saved
        serve.save_roots()
        data = json.loads(self.config.read_text(encoding="utf-8"))
        self.assertEqual(data["default_root"], str(self.saved))
        self.assertIn(str(self.saved), data["extra_roots"])

    def test_save_without_default_omits_key(self):
        serve.SAVED_ROOTS = [self.saved]
        serve.save_roots()
        data = json.loads(self.config.read_text(encoding="utf-8"))
        self.assertNotIn("default_root", data)

    def test_bad_config_falls_back_cleanly(self):
        self.config.write_text("{not json", encoding="utf-8")
        serve.load_saved_roots()
        self.assertIsNone(serve.SAVED_DEFAULT_ROOT)
        self.assertEqual(serve.SAVED_ROOTS, [])


if __name__ == "__main__":
    unittest.main()
