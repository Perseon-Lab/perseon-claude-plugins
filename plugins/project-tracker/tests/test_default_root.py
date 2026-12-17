"""Tests for the saved projects folder registry: loading, migration, saving,
scan-root selection and the --set-default-root state contract.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import serve  # noqa: E402  (module import only — main() never runs)


class DefaultRootTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.config = tmp / "settings" / "roots.json"
        self.legacy_config = tmp / "plugin" / "roots.json"
        self.config.parent.mkdir()
        self.saved = tmp / "saved-projects"
        self.saved.mkdir()
        self._old = (serve.CONFIG_FILE, serve.LEGACY_CONFIG_FILE,
                     serve.SAVED_ROOTS, serve.SAVED_DEFAULT_ROOT)
        serve.CONFIG_FILE = self.config
        serve.LEGACY_CONFIG_FILE = self.legacy_config
        serve.SAVED_ROOTS = []
        serve.SAVED_DEFAULT_ROOT = None
        self.addCleanup(self._restore)

    def _restore(self):
        (serve.CONFIG_FILE, serve.LEGACY_CONFIG_FILE,
         serve.SAVED_ROOTS, serve.SAVED_DEFAULT_ROOT) = self._old

    def test_defaults_when_no_config(self):
        serve.load_saved_roots()
        self.assertIsNone(serve.SAVED_DEFAULT_ROOT)
        self.assertEqual(serve.default_scan_root(), serve.DEFAULT_ROOT)
        self.assertEqual(serve.scan_roots(), [serve.DEFAULT_ROOT])

    def test_user_settings_file_uses_xdg_config_home(self):
        with patch.dict(serve.os.environ, {"XDG_CONFIG_HOME": str(self.config.parent)}, clear=False):
            self.assertEqual(serve.user_settings_file(), self.config.parent / "project-tracker" / "roots.json")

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

    def test_migrates_legacy_registry_to_stable_settings_without_deleting_source(self):
        extra = self.saved / "extra"
        extra.mkdir()
        legacy_data = {"default_root": str(self.saved), "extra_roots": [str(extra)]}
        self.legacy_config.parent.mkdir()
        self.legacy_config.write_text(json.dumps(legacy_data), encoding="utf-8")

        serve.load_saved_roots()

        self.assertEqual(serve.SAVED_DEFAULT_ROOT, self.saved.resolve())
        self.assertEqual(serve.SAVED_ROOTS, [extra.resolve()])
        self.assertTrue(self.legacy_config.exists(), "migration must retain the legacy registry")
        self.assertEqual(json.loads(self.legacy_config.read_text(encoding="utf-8")), legacy_data)
        self.assertEqual(json.loads(self.config.read_text(encoding="utf-8")), legacy_data)

    def test_stable_registry_is_not_overwritten_by_legacy_registry(self):
        stable_extra = self.saved / "stable-extra"
        legacy_extra = self.saved / "legacy-extra"
        stable_extra.mkdir()
        legacy_extra.mkdir()
        stable_data = {"default_root": str(self.saved), "extra_roots": [str(stable_extra)]}
        legacy_data = {"default_root": str(legacy_extra), "extra_roots": [str(legacy_extra)]}
        self.config.write_text(json.dumps(stable_data), encoding="utf-8")
        self.legacy_config.parent.mkdir()
        self.legacy_config.write_text(json.dumps(legacy_data), encoding="utf-8")

        serve.load_saved_roots()

        self.assertEqual(serve.SAVED_DEFAULT_ROOT, self.saved.resolve())
        self.assertEqual(serve.SAVED_ROOTS, [stable_extra.resolve()])
        self.assertEqual(json.loads(self.config.read_text(encoding="utf-8")), stable_data)


if __name__ == "__main__":
    unittest.main()
