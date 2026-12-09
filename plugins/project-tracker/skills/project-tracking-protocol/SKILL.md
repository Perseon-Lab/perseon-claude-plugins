---
name: project-tracking-protocol
description: "Use when creating a new project for the project tracker app, opening or updating a PROGRESS.md tracker, logging project work while coding, closing a phase, or registering a project folder with the app. Covers the scaffold, task states, evidence rules, change-log discipline and phase-close duties."
version: 1.0.0
author: Perseon Labs
license: MIT
tags:
  - project-tracking-protocol
  - progress-md
  - scaffold
  - project-tracker-app
related_skills:
  - project-tracker-operations
---

# Project Tracking Protocol

**Use for any tracking work around the project tracker app**: opening a new project folder, logging work inside a tracked project, closing a phase, or touching the app's project registry. The app's internals live in the `project-tracker-operations` skill — this skill owns the scaffold, the logging protocol and the process rules that connect them.

## The one model

- Each project folder carries **one** `PROGRESS.md` — the single live tracker for agents and humans.
- If your team runs a separate task system, `PROGRESS.md` is the project's detail layer and must not contradict it.
- The **project tracker app** (port 4720) parses every registered `PROGRESS.md` live from disk and serves projects, tasks, blockers, change logs and decision registers.

## Creating a project (the scaffold)

Copy from the app's `template/scaffold/` — do not invent a different shape:

```text
<project>/
├── README.md      # status header, overview, folder map, boundaries — the app reads Owner/Stage from the **bold labels** here
├── PROGRESS.md    # the single live tracker: protocol header, phase sections, blockers, change log
└── work-logs/
    └── README.md  # one dated log per work session, per agent
```

The app scaffolds it for you:

```bash
python3 serve.py --new-project <slug> --into <root> --name N --owner W --mission T
```

It copies the scaffold, fills the placeholders you pass plus today's date, and lists the markers still open. Manual fallback: copy `template/scaffold/` yourself (see `template/README.md`).

- Add `planning/`, `research/`, `production/`, `review/` only when the project needs them.
- **No YAML frontmatter** in tracker or docs files (the parser reads plain markdown).
- **Register the project** when it lives outside the app's saved projects folder: `POST /api/roots/add` with the absolute path (`PROGRESS.md` must exist); the registry persists in `roots.json`. Verify `GET /api/projects` lists it, cross-checked against a grep of the file on disk.

## Logging rules (while working, not afterwards)

- Start a task `[~]` with name + date; mark `[x]` only with named verification evidence; `[-]` only with a named decision owner.
- **Canonical change-log entry format:** `- YYYY-MM-DD HH:MM Name (role) - what was done` — e.g. `- 2026-12-09 16:19 Astra (researcher) - research pack drafted: 12 sources, 3 blockers resolved`. Time is required (24h, zero-padded), the agent name carries its role in parentheses, and who/change split at the first ` - ` or `: `. The app sorts timed entries by time within a day; date-only legacy entries still parse.
- **Plain language first.** The project owner reads the app directly — blockers especially. Every blocker opens with one plain sentence a non-technical reader understands: what is actually stuck and who can unblock it. A `Details:` tail then carries the technical references (task ids, file paths) for the agents. Jargon never leads; the same shape applies to tasks and change-log entries.
- **Change-log discipline:** one canonical-format entry when a task opens and one when it completes (who + task reference). The app's summary shows only the last three rows — stale rows literally vanish from the owner's summary view.
- One session work log per agent per work session: `work-logs/YYYY-MM-DD-<slug>.md`.
- Roll the README `**Stage:**` label and `**Status:**` line forward at every phase close.
- Phase headers cite their task-tracker reference where one exists; never let `PROGRESS.md` contradict the team's task system.

## Phase close

At the end of every phase-closing task: every task resolved or explicitly carried, evidence present on `[x]`, the README stage/status labels rolled forward, the change log complete, and `python3 serve.py --validate <project>` clean. A tracker that informs and one that misleads differ by exactly this checklist being run, not remembered.

## The tracker app (essentials)

- Port 4720; plain `python3 serve.py` answers only locally opened pages, `--host <address>` serves a trusted network (no authentication — see SECURITY.md). Health: `GET /api/health`. Live parse on every request — never cache counts.
- Tracker data is read-only; the only writable surface is the folder registry (`/api/roots/add|remove`).
- Restart the listener after code changes — a change is not landed until the browser shows it.
- Internals (parse contract, registry, artifacts, theming, QA): the `project-tracker-operations` skill.
