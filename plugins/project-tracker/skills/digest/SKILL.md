---
name: digest
description: "Summarise what changed across tracked projects since a date, from the PROGRESS.md change logs: done, started, newly blocked. Use for a standup, a weekly review, 'what happened this week', or as raw material for a stakeholder update."
argument-hint: "[since: YYYY-MM-DD | 7d | yesterday] [project slug]"
allowed-tools: Bash(bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" *), Bash(date *)
version: 1.0.0
author: Perseon Labs
license: MIT
tags:
  - project-tracker
  - digest
  - standup
---

# Digest

Arguments: `$ARGUMENTS`. The default window is the last 7 days. `yesterday` means since yesterday at 00:00. A bare number with `d` counts back that many days.

1. Run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --report [<folder>]`. Each project's `changelog` comes newest first, with `date`, `time`, `who` and `change`. Keep the entries inside the window.
2. Read each kept entry together with the project's current `tasks` and `blockers`. Sort each change into one of these groups: **done** (it matches a task that is now `[x]`), **started**, **blocked or decided**, or **other**.
3. Write it up per project. Skip projects with no changes, but name them in one closing line ("Quiet: Fieldkit App, Newsletter Engine"). For example:

   ```text
   Since 2026-12-04 — 3 projects active

   Harbor Website
     Done: homepage wireframes approved (J. Doe, 12-05)
     Started: hero copy — Writer (copy), 12-09
     Blocked: brand colours — waiting on A. Rivera
   ```

4. Keep the owner's language plain. Credit work to whoever the change log names.

If the user wants a polished stakeholder update, offer to turn this digest into one. A stakeholder-update skill from another installed plugin can take it as input, so there's no need to build that from scratch here.
