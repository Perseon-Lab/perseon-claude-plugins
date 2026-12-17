---
name: project-tracker-operations
description: "Use when working on the project tracker app in this repository (serve.py, static/, tests/, docs/, folder registry), when reading or updating PROGRESS.md trackers through the app, when viewing or editing VISION.md and AUTONOMY.md from the project page, when scaffolding new projects (--new-project), when setting or changing the projects folder (--set-default-root), when validating trackers (--validate), or when doing tracker browser QA."
version: 1.4.0
author: Perseon Labs
license: MIT
tags:
  - project-tracker
  - progress-md
  - dashboard
  - scaffold
---

# Project Tracker App

A live `PROGRESS.md` progress viewer, shipped as a Claude Code plugin. It parses every project's tracker straight from disk on every request and serves a small web app: projects, tasks, blockers, change logs, decision registers and artifact previews. `serve.py` is the stdlib server and parser in one file; `static/` is vanilla JS/CSS with no build step; `template/` is the project scaffold. Full user docs live in `docs/` (GUIDE, REFERENCE, TRACKER-FORMAT, SCAFFOLDING, PLUGIN, AUTONOMY, ALWAYS-ON); the coding-agent guide is `AGENTS.md`. For the project-side tracking protocol (scaffold, logging, phase close), see the `project-tracking-protocol` skill in this plugin — that skill owns the process; this skill covers the app.

## First run on one machine (do this before anything else)

The app needs to know where projects live. **Ask the user where their main project directory is** — an existing folder of projects, or where they want one — then:

```bash
python3 serve.py --set-default-root /path/to/projects   # created if missing; exits without serving
```

The setting is saved outside the plugin (`~/.config/project-tracker/roots.json` on Linux; the platform user-settings directory elsewhere) under the `default_root` key. It applies to every future start and becomes the default `--new-project` target. A legacy `roots.json` beside `serve.py` migrates once without being deleted; existing user settings always win. Change it any time by running the command again. Once the folder is set, verify the scan: start the server, confirm `GET /api/roots` reports the `default`, and check `GET /api/projects` lists what is on disk.

For a one-off session (demo, QA, screenshots) use `--root DIR` instead — it serves exactly the given roots and ignores the saved registry, so private folders never render.

## Golden rules

1. Zero dependencies: Python stdlib server, vanilla JS, inline SVG icons. No npm, no build step, no frameworks.
2. Tracker data is read-only. `PROGRESS.md` and every other project file are never written over HTTP except the two owner documents, `VISION.md` and `AUTONOMY.md`, through `POST /api/projects/<slug>/docs/<kind>` (fixed names, tracked project folder, regular file, atomic write, size cap, cross-origin refused). The only other writable HTTP surface is the folder registry (`POST /api/roots/add|remove` → user settings; validate absolute paths and `PROGRESS.md` presence, refuse cross-origin writes). `--new-project` and `--set-default-root` are CLI-only — never add another HTTP endpoint that writes trackers, projects or settings.
3. Re-parse from disk on every request. Never cache counts — the app's point is live tracker truth.
4. Display copy uses plain words, not protocol jargon: "in progress", never "wip" (see `LABEL` in `app.js`). Protocol marks (`[ ] [~] [x] [-]`) stay as data keys and task marks.
5. A change is not landed until the server restarted and the browser shows it — the running process serves stale code, and JS errors fail silently.
6. New project folders come from `template/` via `--new-project` (CLI only); the HTTP write surface stays the folder registry plus the two owner-document routes, and nothing more.

## Run, restart, verify

```bash
python3 -m py_compile serve.py
python3 -m unittest discover -s tests -v    # parser, registry, scaffold and lint contract; run before committing
node --check static/app.js                  # when the frontend changed
python3 serve.py --validate demo            # protocol lint over the shipped demo trackers; CI gates on this
```

Read trackers as data with `python3 serve.py --report [PATH]`: the same live parse the dashboard uses, as JSON (every task, blockers, full change log, absolute paths). It's read-only. The plugin's slash commands and agents use it instead of re-reading every tracker by hand.

Validate after editing any tracker: `python3 serve.py --validate PATH` (a `PROGRESS.md` file, or a folder of projects) checks named evidence on `[x]`, name + date on `[~]`, a decision owner on `[-]`, change-log shapes, frontmatter and title presence. Errors and warnings exit non-zero — safe to gate scripts and hooks on; info notes never fail.

Serve: `python3 serve.py` (loopback — answers only locally opened pages) or `python3 serve.py --host <address>` for a trusted network (there is no authentication; see SECURITY.md). Restart by killing the listener and starting again — a change is not landed until the restarted process serves it.

Verify: `curl http://<bound-address>:4720/api/health` (probe the address the server actually binds), then cross-check `GET /api/projects` counts against an independent grep of the tracker files on disk.

## Registry and scan roots

Scan set: the saved projects folder plus folders linked in the UI or `--add DIR` (session-only). Folders named `_template`, `_archived`, `_backup`, `public`, `.git` and `node_modules` are skipped. `--root DIR` (repeatable) serves exactly the given roots for that session, ignoring the saved registry. The registry persists in the platform user-settings directory and must survive restarts — test persistence by restarting and recounting projects before and after.

## Scaffolding new projects

`python3 serve.py --new-project <slug> [--into DIR] [--name N] [--owner W] [--mission T] [--kanban ID]` copies `template/scaffold/` into the target root, fills the supplied `{{PLACEHOLDER}}` values plus today's date, reports the markers still open, and exits without serving. `--into` defaults to the saved projects folder. Manual fallback: copy `template/scaffold/` yourself (see `template/README.md`).

## Tracker parse contract (load-bearing)

A project is any folder containing a `PROGRESS.md`. Task states: `[ ]` open, `[~]` in progress, `[x]` done only with named verification evidence, `[-]` blocked with a decision owner named. Owner and stage come from bold `**Label:**` lines in the project README; the status date comes from `PROJECT-STATUS.md`. No YAML frontmatter.

Change logs appear in TWO formats and the parser must read both: table rows (`| date | who | change |`) inside a change-log section, and dated bullet lines (`- YYYY-MM-DD Who: what changed`) anywhere in the file. An optional `HH:MM` time is supported in both; entries sort newest first. A two-line form also parses: a bare `YYYY-MM-DD HH:MM` line immediately followed by a `Name (role) - change` line. Section headings may be `##` or `###`. Any parser change needs tests for both formats — they are the app's contract with every tracker it serves.

## Artifacts

Project pages list output files (up to 24, newest first) from `production/`, `exports/`, `manuscript/` and the project root. Click a card to preview inline: html/svg in a sandboxed iframe, pdf in the browser viewer, images as `img`, csv as text; office files show a download card. Serving is traversal-proof (paths resolve inside the project folder) and type-restricted; HTML/SVG previews get an opaque origin and can never reach the app's endpoints.

## Interface notes

- Theming: dark theme by default with a light remap on `html.theme-light`; the sun/moon toggle persists in localStorage. Reuse existing token names when adding styles.
- Both panels collapse independently, persisted in localStorage (`tracker.nav`, `tracker.rail`); nav state applies pre-paint to avoid a flash. Icon-only buttons carry titles and aria-labels.

## Owner documents — VISION.md and AUTONOMY.md

Each project page carries two icon buttons in its header, before the Tasks / Artifacts toggle: an eye for `VISION.md` and sliders for `AUTONOMY.md` (`#doc-vision`, `#doc-autonomy`, each with `title` and `aria-label`). They open a dialog that shows the file as formatted markdown and edits it in place: **Edit** → textarea → **Save** (Ctrl/Cmd+Enter also saves), **Cancel**, close, Esc. A project without the file says so and offers **Create from template** — `VISION.md` from the scaffold template, `AUTONOMY.md` from the autonomy skill's config template (level `report`, shadow date one week out).

- `GET /api/projects/<slug>/docs/<kind>` — `kind` is `vision` or `autonomy`; returns `{kind, filename, exists, content}`, and when the file is missing `exists: false` with a filled `starter` template.
- `POST /api/projects/<slug>/docs/<kind>` — body `{content}`; writes that one file atomically in the project folder (appends a trailing newline if missing) and returns the saved text. Fixed filenames only, working on a regular file directly in a tracked project folder; symlinks and directories are refused; 200 KB cap; cross-origin refused; unknown project or any other kind is 404.
- `PROGRESS.md` and every other file stay read-only over HTTP — never widen these two routes into a generic file editor.
- Read view rendering: parse block structure (headings, blockquotes, lists, rules) on the raw text, then escape each text chunk before adding bold/code tags. Escaping the whole text first turns `>` into `&gt;` so blockquote lines never match; raw HTML in a file must never reach the DOM.
- UI pitfalls: an author `display` rule beats the `hidden` attribute (add `[hidden]{display:none!important}` and assert `getComputedStyle(el).display`); a `<dialog>`'s `close` event fires asynchronously (guard its listener so a close-then-reopen is not cleared); the detail hero only wraps its actions below ~900px once the title block takes a full row.

## Autonomous project management (bundled skill)

The `autonomous-project-management` skill (user-invoked only; modes `setup`, `run`, `status`) lets a scheduler run one unattended pass for a project. A run reads the project's `VISION.md`, its `AUTONOMY.md` permission slip (copied from the skill's `assets/AUTONOMY.md`: level, budget, allowed agents, check commands, write scope, owner gates) and the live tracker. Levels: `report` (run log only) → `prepare` (agent work, proposed tracker changes) → `execute` (claims one task, delegates, applies evidence-backed tracker updates, validates); owner-gated actions always become blockers. It writes `work-logs/YYYY-MM-DD-HHMM-autonomy.md` and never edits `VISION.md`, `AUTONOMY.md`, `decisions.md` or the README. See `docs/AUTONOMY.md`.

## Browser QA

- Probe page state with promise-free expressions — top-level `await` is unavailable in one-shot page evaluation.
- Navigating to the URL the tab is already on can skip navigation and `hashchange`, leaving the old view rendered — force a reload or click a sidebar link.
- After CSS/JS edits, assert the change with `getComputedStyle` values, not screenshots alone.
- A reused QA tab can sit on `about:blank` between calls — check `location.href` first and reopen before diagnosing the app.
- Assert layout at a real desktop viewport (~1440×900) and again at a phone width; a small default harness window sits under the app's mobile breakpoint and lies about width and stacking.
- Keep a dialog's open → edit → save → close sequence in one browser call; test saves only on a scratch copy of `demo/`, never on live project folders.
