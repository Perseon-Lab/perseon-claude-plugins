# Reference

Complete flags, scan rules, state file and HTTP API. For the narrative version
see [GUIDE.md](GUIDE.md); for the file format see [TRACKER-FORMAT.md](TRACKER-FORMAT.md).

Requirements: Python 3.9+, nothing else. `pdftoppm` (poppler-utils) is
optional and only used for PDF thumbnail previews.

## Command line

Every mode except serving performs its action and exits.

| Flag | Semantics |
|---|---|
| `--host ADDR` | Bind address. Default `127.0.0.1`, which answers only locally opened pages (Host/Origin checks). Use `0.0.0.0` or a trusted-network address to share; there is no authentication. |
| `--port N` | Port. Default `4720`. |
| `--set-default-root DIR` | Save DIR as the saved projects folder in the user settings registry (`default_root`). Created if missing. Exits without serving. |
| `--new-project SLUG` | Build a project folder from the bundled `template/scaffold/` into the target root (see `--into`), fill supplied placeholders plus today's date, report unfilled markers, exit. Refuses an invalid slug or an existing target. |
| `--into DIR` | Target root for `--new-project`. Default: the saved projects folder (fallback: a sibling `projects/` folder). Created if missing. |
| `--name N` `--owner W` `--mission T` `--kanban ID` `--vision T` | Values for the scaffold's `{{PROJECT_NAME}}`, `{{OWNER}}`, `{{ONE_LINE_MISSION}}`, `{{KANBAN_ID}}`, `{{VISION}}` slots. `{{PROJECT_NAME}}` falls back to the slug; unfilled slots stay as visible markers. `{{VISION}}` seeds the End goal line of the scaffold's `VISION.md`. |
| `--validate PATH` | Lint a `PROGRESS.md`, or every tracker in a folder (skip list applies). Prints findings and a summary. Two informational findings never fail the exit: `vision-missing` (no `VISION.md`) and `vision-unfilled` (the file exists but its End goal is still a template placeholder). Exit `0` clean or info only; `1` on any error or warning. See [TRACKER-FORMAT.md](TRACKER-FORMAT.md) for the rule table. |
| `--report [PATH]` | Print the live parse as JSON — `{"projects": [...]}` with each project's summary row plus absolute `path`/`tracker`, every task (`state`, `text`, `section`) and the full change log, newest first. No PATH: every project in the scan roots (honours `--root`/`--add`); PATH: one `PROGRESS.md` or a folder of projects. Read-only; exits. The plugin's commands and agents read trackers through it. |
| `--root DIR` | Serve exactly these roots this session — no saved default, no linked folders, no machine registry. Repeatable. Use for demos and CI. |
| `--add DIR` | Extra scan root for this session, on top of the default scan. Repeatable. |

### Scan set

Serving collects trackers from: the saved projects folder (user settings
`default_root`; fallback: the sibling `projects/` folder), folders linked in
the UI (persisted as `extra_roots`), and `--add` folders. `--root` replaces
all of that for the session. A project is any folder containing a
`PROGRESS.md`; folders named `_template`, `_archived`, `_backup`, `public`,
`.git` and `node_modules` are skipped.

### State on disk

`roots.json` is the only state the app writes. It lives outside the replaceable
plugin checkout: `~/.config/project-tracker/roots.json` on Linux (or
`$XDG_CONFIG_HOME/project-tracker/roots.json`), `~/Library/Application Support/project-tracker/roots.json`
on macOS, and `%APPDATA%\project-tracker\roots.json` on Windows. A legacy
`roots.json` beside `serve.py` is copied to that location on first run after
upgrading; the source is retained, and an existing user settings file is never
overwritten.

```json
{
  "default_root": "/absolute/path/to/projects",
  "extra_roots": ["/absolute/path/to/another-root"]
}
```

## HTTP API

All endpoints are read-only JSON except the two registry writes and the two
owner-document saves. Cross-origin writes are refused; registry bodies are
capped at 4000 bytes and document saves at 200 KB.

| Endpoint | Method | Returns |
|---|---|---|
| `/api/health` | GET | `{"ok": true, "app": "project-tracker"}` |
| `/api/projects` | GET | `{"projects": [...]}` — every tracked project: slug, title, owner, stage, status date, task counts, blockers, next-task preview, last change. Parsed live on every request; never cached. The change-log summary per project is capped at the last three rows. |
| `/api/projects/<slug>` | GET | One project in full: sections, tasks, complete change log (newest first), blockers, decisions, README metadata. `404` for an unknown slug. |
| `/api/projects/<slug>/artifacts` | GET | `{"artifacts": [...]}` — up to 24 output files, newest first (path, size, mtime). |
| `/api/projects/<slug>/docs/<kind>` | GET | `{"kind", "filename", "exists", "content"}` for `kind` = `vision` (`VISION.md`) or `autonomy` (`AUTONOMY.md`). A missing file returns `exists: false`, empty `content` and a filled `starter` template. |
| `/api/projects/<slug>/docs/<kind>` | POST | Body `{"content": "..."}`; saves that one document in the project folder (atomic replace; refuses symlinks and directories; 200 KB cap) and returns the saved text. |
| `/api/roots` | GET | `{"default": str, "saved": [...], "cli": [...]}` — the saved default projects folder, folders linked in the UI, and session-only `--add` roots. |
| `/api/roots/add` | POST | Body `{"path": "/absolute/folder"}`. The folder must exist and contain a `PROGRESS.md` itself or in a direct subfolder. Adds to `extra_roots` and persists. Returns the updated root lists. |
| `/api/roots/remove` | POST | Body `{"path": "/absolute/folder"}`. Only folders linked in the app can be removed (never the saved default or `--add` roots, which are not registry state). |

Preview routes (`/artifact-thumb/<slug>/<file>` and the artifact preview
routes) serve project output files to the app's own pages: traversal-proof,
type-restricted, and html/svg previews run in a CSP-sandboxed iframe with an
opaque origin so a previewed file can never call back into the app.

## Security model

- Default bind is loopback; a loopbound server answers only local pages.
- There is no authentication. Only bind non-loopback addresses on networks
  where every device is trusted (see [SECURITY.md](../SECURITY.md)).
- Serving is traversal-proof: requested paths must resolve inside the project
  folder or `static/`.
- The writable HTTP surface is the folder registry and the two fixed
  owner-document routes: only `VISION.md` and `AUTONOMY.md`, as regular files
  directly in a tracked project folder, symlinks refused, atomic writes, 200 KB
  cap. `PROGRESS.md`, other project files and settings are never written over
  HTTP — project scaffolding and validation are CLI-only.
