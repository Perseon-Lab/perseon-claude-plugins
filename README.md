<h1 align="center">Perseon Claude Plugins</h1>

<h3 align="center">
  <strong>A Claude Code plugin marketplace from Perseon Labs</strong><br />
</h3>
<p align="center">
  Add it once, install any plugin in it — starting with <strong>Project Tracker</strong>,<br />
  the live dashboard for the plain-text <code>PROGRESS.md</code> trackers you already keep.<br />
</p>

<p align="center">
  <a href="https://github.com/Perseon-Lab/perseon-claude-plugins/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Perseon-Lab/perseon-claude-plugins/CI?branch=main"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-78e2ff.svg"></a>
  <img alt="Plugins: 1" src="https://img.shields.io/badge/plugins-1-55a6ff.svg">
  <a href="https://perseon.ai/"><img alt="Perseon Labs" src="https://img.shields.io/badge/by-Perseon_Labs-007a62.svg"></a>
</p>

<p align="center">
  <a href="https://perseon.ai/">Perseon Labs</a> ·
  <a href="#install">Install</a> ·
  <a href="#plugins">Plugins</a> ·
  <a href="#updating">Updating</a> ·
  <a href="CONTRIBUTING.md">Contributing</a>
</p>

A Claude Code plugin marketplace is a small manifest plus the plugin folders themselves. Add the marketplace once and Claude Code knows where to find every plugin in it — no hunting for repos, no manual copying.

## Install

```bash
claude plugin marketplace add Perseon-Lab/perseon-claude-plugins
claude plugin install project-tracker@perseon-claude-plugins
```

The first command registers this repository as a marketplace named `perseon-claude-plugins`. The second installs Project Tracker from it. Requirement: the Claude Code CLI.

## Plugins

| Plugin | What it does | Docs |
|---|---|---|
| [Project Tracker](plugins/project-tracker/) | A live dashboard for the plain-text `PROGRESS.md` trackers you already keep — tasks, blockers, change logs and decision registers, parsed live from disk on every request. A Claude Code plugin too: the tracking protocol and app-operations skills, nine slash commands, five project agents with memory, a `VISION.md` scaffold, scheduled autonomous project management, and buttons on each project page to read and edit `VISION.md` and `AUTONOMY.md`. | [README](plugins/project-tracker/README.md) · [Autonomy](plugins/project-tracker/docs/AUTONOMY.md) · [Security](plugins/project-tracker/SECURITY.md) |

![Project Tracker dashboard (dark)](plugins/project-tracker/screenshots/dashboard-dark.webp)

Every plugin in this marketplace renders its own demo data for screenshots — nothing here shows real client work.

## Updating

Plugin copies are vendored in this repository and refreshed from their canonical sources with each plugin release, then re-validated before pushing. To pick up updates:

```bash
claude plugin marketplace update perseon-claude-plugins
claude plugin update project-tracker
```

## What this marketplace is — and is not

- It **is** the distribution surface: a marketplace manifest plus validated, self-contained plugin copies, guarded by a stdlib test suite ([`tests/test_hub.py`](tests/test_hub.py)) that checks manifest integrity, packaging and public safety.
- It is **not** the development home. Each plugin links to its canonical repository; changes to a plugin belong there, and refreshed copies flow back into this marketplace.

## Contributing

Plugin ideas, marketplace bug reports and doc fixes are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## About

Perseon Claude Plugins and Project Tracker are open-source tools from [Perseon Labs](https://perseon.ai/), the team behind [Agent Console](https://github.com/Perseon-Lab/agent-console), a mission-control surface for AI agents. We build software that turns the files you already keep into surfaces you actually want to look at — see what we're building at [perseon.ai](https://perseon.ai/).

## License

[MIT](LICENSE). Each plugin carries its own license — see the plugin folders.
