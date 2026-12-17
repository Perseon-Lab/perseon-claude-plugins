<h1 align="center">Project Tracker</h1>

<h3 align="center">
  <strong>A live dashboard for the plain-text trackers you already keep</strong><br />
</h3>
<p align="center">
  Point it at a folder of <code>PROGRESS.md</code> files and get a fast, honest view of every project.<br />
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-78e2ff.svg"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-55a6ff.svg">
  <img alt="Zero dependencies" src="https://img.shields.io/badge/deps-zero-007a62.svg">
  <img alt="No build step" src="https://img.shields.io/badge/frontend-no%20build%20step-007a62.svg">
  <img alt="Read-only data" src="https://img.shields.io/badge/tracker%20data-read%20only-ffc857.svg">
  <a href="SECURITY.md"><img alt="Security: local-first" src="https://img.shields.io/badge/security-local%20first-ff5d7d.svg"></a>
</p>

<p align="center">
  <a href="https://perseon.ai/">Perseon AI</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="docs/GUIDE.md">Guide</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#the-tracker-format">Tracker format</a> ·
  <a href="#configuration">Configuration</a> ·
  <a href="#api">API</a> ·
  <a href="#security">Security</a> ·
  <a href="#development">Development</a>
</p>

<p align="center">
  <img alt="Project Tracker dashboard showing three demo projects with status badges" src="screenshots/dashboard-dark.webp" width="100%">
</p>

Project status lives in markdown trackers, which means it is either buried in files nobody opens or frozen into a report that is stale the moment it is exported. Project Tracker takes the second-best option off the table: it parses every tracker live from disk on every request, so the dashboard is always exactly what the files say right now.

No database, no sync, no build step. One Python file serves the app; the trackers stay where they are, owned by whoever edits them.

As a Claude Code plugin it ships nine slash commands and five project agents that do tracked work — plus autonomous project management: point a scheduler at a project and each unattended run reads its live tracker, `VISION.md` and `AUTONOMY.md`, then does the one best next move. See [docs/AUTONOMY.md](docs/AUTONOMY.md).

Each project page has two icon buttons in the header — an eye for `VISION.md` and sliders for `AUTONOMY.md` — to read and edit either owner document in place without leaving the dashboard.

<a id="screenshots"></a>

| Dashboard (dark) | Project detail |
|---|---|
| <img alt="Dark dashboard with project cards and status pills" src="screenshots/dashboard-dark.webp"> | <img alt="Project detail with tasks, blockers, decisions and a change log rail" src="screenshots/project-detail.webp"> |

| Artifacts view | Dashboard (light) |
|---|---|
| <img alt="Artifacts gallery with previews and sort controls" src="screenshots/project-artifacts.webp"> | <img alt="Light mode dashboard" src="screenshots/dashboard-light.webp"> |

All screenshots render the fictional projects shipped in [`demo/`](demo/). Nothing here shows real client work.

## Quick start

Install as a Claude Code plugin (one step on Claude Code 2.1.275 or later):

```text
/plugin install project-tracker --marketplace Perseon-Lab/perseon-claude-plugins
```

Or run it directly — [clone the repository](https://github.com/Perseon-Lab/project-tracker) from GitHub, then from the folder you cloned:

```bash
python3 serve.py --root demo        # instant tour with three sample projects
```

Open <http://127.0.0.1:4720/>. Then make it yours:

```bash
python3 serve.py --set-default-root ~/my-projects   # set your projects folder once (persisted)
python3 serve.py                                    # serve it
python3 serve.py --new-project my-next-thing        # scaffold a new project (tracker, agent guide, VISION.md)
python3 serve.py --add ~/side-quest                 # scan extra folders too
python3 serve.py --host 0.0.0.0                     # serve your tailnet/VPN, see Security
```

Requirements: Python 3.9+, nothing else. `pdftoppm` (poppler-utils) is optional and only used to render PDF thumbnail previews.

Prefer the dashboard as a permanent service — always up after a reboot, no Claude session needed — instead of a per-session start? Run it under systemd or Docker: [docs/ALWAYS-ON.md](docs/ALWAYS-ON.md).

## How it works

A project is any folder containing a `PROGRESS.md`. On every request the server:

1. Collects trackers from its scan roots: your saved projects folder (set once with `--set-default-root`, persisted in your user settings; falls back to a sibling `projects/` folder), folders you linked in the UI (the same registry), and `--root` / `--add` folders. A `--root` session serves exactly the given roots and ignores the machine's saved registry, so demos and CI runs stay isolated.
2. Parses each tracker live: task states, blockers, the change log (two formats, see below) and the decision register from `planning/decisions.md`.
3. Reads owner and stage from the project README's `**Owner:**` / `**Stage:**` lines, and the status date from `PROJECT-STATUS.md` when present.

Folders named `_template`, `_archived`, `_backup`, `public`, `.git` and `node_modules` are skipped. One broken tracker surfaces as an error card without sinking the list.

## The tracker format

The parser reads plain markdown. Four task states:

| Mark | Meaning |
|---|---|
| `[ ]` | open |
| `[~]` | in progress |
| `[x]` | done (only with named verification evidence) |
| `[-]` | blocked / awaiting a decision |

```markdown
# Harbor Studio Website Redesign

## Phase 1 — foundations

- [x] Audit the current site and analytics
- [~] Design tokens and type scale

### Blockers

- [-] Final brand assets from the client — decision owner: A. Rivera.

## Change log

| Date | Who | Change |
|---|---|---|
| 2026-12-08 | J. Doe | Case study copy outline complete. |

- 2026-12-06 A. Rivera: jobs-to-be-done writeup shared for review.
```

Change logs appear in two formats and the parser reads both: table rows (`| date | who | change |`) inside a "Change log" section, and dated bullet lines (`- YYYY-MM-DD Who: what changed`) anywhere in the file. The detail page shows the full log, newest first.

Tasks under a `Blockers` or `Open questions` heading are surfaced as blockers. `planning/decisions.md` tables (Open questions / Resolutions) render as a decision register. No YAML frontmatter, no lock-in: it is all just markdown your team can already write.

## Artifacts

Project pages list output files (up to 24, newest first): HTML, PDFs, images, CSV and office documents, from `production/`, `exports/`, `manuscript/` and the project root. Click a card to preview it inline; office files get a download card.

Serving is traversal-proof and type-restricted. HTML/SVG previews run in a CSP-sandboxed iframe with an opaque origin, so a previewed file can never call back into the app. PDF thumbnails need `pdftoppm`; without it the app degrades to an icon.

## Docs

| Doc | Contents |
|---|---|
| [docs/GUIDE.md](docs/GUIDE.md) | The walkthrough: first run, reading the dashboard, the daily loop |
| [docs/REFERENCE.md](docs/REFERENCE.md) | Every flag, the scan rules, settings location, the HTTP API, security model |
| [docs/TRACKER-FORMAT.md](docs/TRACKER-FORMAT.md) | The `PROGRESS.md` protocol: task states, change-log formats, validation rules |
| [docs/SCAFFOLDING.md](docs/SCAFFOLDING.md) | Starting projects: `--new-project`, placeholders, the template layout |
| [docs/PLUGIN.md](docs/PLUGIN.md) | The Claude Code plugin: skills, slash commands, the five project agents and their memory, how to load it |
| [docs/AUTONOMY.md](docs/AUTONOMY.md) | Autonomous project management: what a run reads, the three levels, the `AUTONOMY.md` reference, scheduler recipes |
| [docs/ALWAYS-ON.md](docs/ALWAYS-ON.md) | Running the dashboard as a permanent service: systemd or Docker, with the security defaults |

Coding agents: start with [AGENTS.md](AGENTS.md) — one file for every agent, with setup and contribution rules.

## Configuration

| Flag | What it does |
|---|---|
| `--host ADDR` | Bind address (default `127.0.0.1`) |
| `--port N` | Port (default `4720`) |
| `--set-default-root DIR` | Save your projects folder (created if needed) to the registry; scans it on every start; then exits |
| `--validate PATH` | Lint a `PROGRESS.md`, or every tracker in a folder, against the tracker protocol; exits non-zero on errors or warnings (CI-gated on `demo`) |
| `--report [PATH]` | Print the live parse (projects, tasks, blockers, full change log) as JSON for every tracked project, or one tracker/folder; read-only, then exits |
| `--new-project SLUG` | Build a new project folder from the bundled `template/scaffold/` — tracker, agent guide and owner-authored `VISION.md` — fill the placeholders given, then exit |
| `--into DIR` | Target root for `--new-project` (default: the saved projects folder) |
| `--name N` / `--owner W` / `--mission T` / `--kanban ID` / `--vision T` | Values for the scaffold's `{{PLACEHOLDER}}` slots (date is always filled) |
| `--root DIR` | Serve exactly this root this session; repeatable; disables the saved default and the saved registry |
| `--add DIR` | Add a scan root to the default scan; repeatable; session-only |

The sidebar **+** button links any absolute folder path permanently. The registry lives outside the plugin: `~/.config/project-tracker/roots.json` on Linux (or `$XDG_CONFIG_HOME/project-tracker/roots.json`), `~/Library/Application Support/project-tracker/roots.json` on macOS, and `%APPDATA%\project-tracker\roots.json` on Windows. On first run after upgrading, a legacy `roots.json` beside `serve.py` is copied there without deleting it; an existing user settings file always wins.

## API

| Endpoint | Returns |
|---|---|
| `GET /api/health` | `{ok, app}` |
| `GET /api/projects` | One summary row per project: title, folder, owner, stage, counts, blockers, next-task preview, last change |
| `GET /api/projects/<slug>` | Full detail: tasks in file order, blockers, full change log, decision register |
| `GET /api/projects/<slug>/artifacts` | Up to 24 artifact files, newest first |
| `GET /api/projects/<slug>/docs/<kind>` | Read `VISION.md` (`kind=vision`) or `AUTONOMY.md` (`kind=autonomy`); a missing file returns `exists: false` with a filled `starter` template |
| `POST /api/projects/<slug>/docs/<kind>` | `{content}`; saves that one document (the only project-file write surface); refuses cross-origin writes |
| `GET /api/roots` | `{saved, cli}` scan roots |
| `POST /api/roots/add` / `POST /api/roots/remove` | `{path}`; validates the folder holds a tracker; refuses cross-origin writes |

## Security

Tracker data is read-only. The only other writable surface is the folder registry and the two owner documents (`VISION.md`, `AUTONOMY.md`) inside a tracked project folder. Loopback binds answer only locally opened pages (Host/Origin checked). There is no authentication: bind beyond loopback only on networks you trust, and add your own TLS and access control. See [SECURITY.md](SECURITY.md).

## Development

```bash
python3 -m py_compile serve.py
python3 -m unittest discover -s tests -v   # parser and registry contract
node --check static/app.js                 # frontend syntax
```

Ground rules: Python stdlib server, vanilla JS, no frameworks, no build step; tracker data stays read-only (only `VISION.md` and `AUTONOMY.md` are editable, from their project page or API); trackers are re-parsed on every request with no caching; every string from a tracker file is escaped before it reaches `innerHTML`. See [CONTRIBUTING.md](CONTRIBUTING.md).

## About

Project Tracker is an open-source tool from [Perseon Labs](https://perseon.ai/), the team behind [Agent Console](https://github.com/Perseon-Lab/agent-console), a mission-control surface for AI agents. We build software that turns the files you already keep into surfaces you actually want to look at.

## License

[MIT](LICENSE)

