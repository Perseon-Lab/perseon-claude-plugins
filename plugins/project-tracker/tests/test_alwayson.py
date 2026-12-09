"""Tests for the always-on deployment artifacts: the systemd unit, the
Dockerfile, the compose file and docs/ALWAYS-ON.md. Stdlib only — checks the
structure docs and users rely on, the security defaults (loopback binds), and
the sanitisation rules for new public-bound files.
"""
from __future__ import annotations

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
UNIT = REPO / "deploy" / "project-tracker.service"
DOCKERFILE = REPO / "deploy" / "Dockerfile"
COMPOSE = REPO / "deploy" / "docker-compose.yml"
DOC = REPO / "docs" / "ALWAYS-ON.md"

# The never-appear list (planning/sanitisation-ledger.md) for public-bound files.
FORBIDDEN = [
    "balanco", "olympus", "100.80.14.64", "/home/neo", "hermes",
    "shared_volume", "spartan", "cassie",
]


class SystemdUnitTests(unittest.TestCase):
    def setUp(self):
        self.text = UNIT.read_text(encoding="utf-8")

    def test_unit_has_service_block_with_restart_always(self):
        self.assertIn("[Service]", self.text)
        self.assertIn("Restart=always", self.text)

    def test_execstart_runs_serve_on_loopback(self):
        line = next(l for l in self.text.splitlines() if l.startswith("ExecStart="))
        self.assertIn("serve.py", line)
        self.assertIn("--host 127.0.0.1", line)
        self.assertIn("--port 4720", line)

    def test_install_instructions_present(self):
        self.assertIn("systemctl --user daemon-reload", self.text)
        self.assertIn("enable-linger", self.text)


class DockerfileTests(unittest.TestCase):
    def setUp(self):
        self.text = DOCKERFILE.read_text(encoding="utf-8")

    def test_base_image_is_digest_pinned(self):
        from_line = next(l for l in self.text.splitlines() if l.startswith("FROM "))
        self.assertRegex(from_line, r"^FROM python:3\.12-slim@sha256:[0-9a-f]{64}$")

    def test_image_carries_app_and_demo(self):
        for part in ("COPY serve.py", "COPY static/", "COPY template/", "COPY demo/"):
            self.assertIn(part, self.text)

    def test_exposes_4720(self):
        self.assertTrue(
            any(line.strip() == "EXPOSE 4720" for line in self.text.splitlines()),
            "Dockerfile must EXPOSE 4720",
        )


class ComposeTests(unittest.TestCase):
    def setUp(self):
        self.text = COMPOSE.read_text(encoding="utf-8")

    def test_publishes_loopback_only(self):
        self.assertIn('"127.0.0.1:4720:4720"', self.text)

    def test_restarts_unless_stopped(self):
        self.assertIn("restart: unless-stopped", self.text)

    def test_mounts_projects_and_serves_that_root(self):
        self.assertIn(":/projects", self.text)
        self.assertIn('"--root"', self.text)
        self.assertIn('"/projects"', self.text)

    def test_build_uses_repo_root_context(self):
        self.assertIn("context: ..", self.text)
        self.assertIn("deploy/Dockerfile", self.text)


class AlwaysOnDocTests(unittest.TestCase):
    def setUp(self):
        self.text = DOC.read_text(encoding="utf-8")

    def test_doc_covers_both_options_and_security(self):
        for needle in ("systemd", "Docker", "SECURITY.md", "enable-linger"):
            self.assertIn(needle, self.text)

    def test_doc_states_the_session_default_honestly(self):
        self.assertIn("session", self.text.lower())

    def test_new_public_files_pass_sanitisation_sweep(self):
        for path in (UNIT, DOCKERFILE, COMPOSE, DOC):
            body = path.read_text(encoding="utf-8").lower()
            for term in FORBIDDEN:
                self.assertNotIn(term, body, f"{path.name} must not contain {term!r}")


if __name__ == "__main__":
    unittest.main()
