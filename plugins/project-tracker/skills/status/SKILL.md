---
name: status
description: "Show where tracked projects stand: blockers and who owns them, work in progress, stale tasks and quiet projects, read live from every PROGRESS.md. Use when the user asks for project status, what's blocked, what's in flight, how a project is going, or for a morning overview of their projects."
argument-hint: "[project slug or folder]"
allowed-tools: Bash(bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" *)
version: 1.0.0
author: Perseon Labs
license: MIT
tags:
  - project-tracker
  - status
---

# Project status

Get the live parse. It's the same data the dashboard shows, read from disk right now:

```bash
bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --report            # every tracked project
bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --report <folder>   # one project, or a folder of projects
```

Arguments: `$ARGUMENTS`. If it names a project slug, report all projects and keep only that one. If it's a path, pass it to `--report`.

If the report lists no projects, the app doesn't know where the user's projects live yet. Ask, pass their folder to `--report`, and offer `bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --set-default-root <folder>` so it's remembered.

## What to report

Work it out from each project's `tasks`, `blockers`, `changelog` and `last_change`. Today's date is the reference.

- **Blocked**: every blocker in one plain sentence, with its decision owner. This comes first, because it's what the owner can act on.
- **In progress**: `[~]` tasks, with who started them and when (the name + date in the task text).
- **Stale**: in-progress tasks started more than 7 days ago, and projects whose last change-log entry is more than 14 days old.
- **Progress**: done / total per project, plus the stage from the README.

## Shape

One line of headline first: how many projects, how many blocked, the single most urgent thing. Then one short block per project, most urgent first: blocked, then stale, then active, then quiet. For example:

```text
3 projects · 2 blocked · most urgent: Harbor Website is waiting on brand assets from A. Rivera.

Harbor Website — Build stage, 2 of 9 done
  Blocked: brand colours not supplied yet — A. Rivera can unblock.
  In progress: hero section copy (J. Doe, since 2026-12-02 — 9 days, stale)
```

Use plain words: "in progress", never "wip". Don't paste raw JSON.

Offer one obvious next step: `/project-tracker:next <slug>` to pick up work, or `/project-tracker:delegate` for a stale task.
