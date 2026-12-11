---
name: log
description: "Add one change-log entry to a project's PROGRESS.md in the canonical timed format, optionally updating the matching task. Use when the user says to log, note or record something they or an agent did on a project."
argument-hint: "<what was done> [project slug]"
disable-model-invocation: true
allowed-tools: Bash(bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" *), Bash(date *)
version: 1.0.0
author: Perseon Labs
license: MIT
tags:
  - project-tracker
  - change-log
---

# Log to a tracker

Arguments: `$ARGUMENTS`.

1. **Find the project.** Use the slug or path in the arguments, or the project the conversation is about. If it's ambiguous, run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --report` and ask which one.
2. **Find who did it.** If the user is recording their own work, use their name; ask once if you don't know it. For work done in this session by Claude, use `Claude (coordinator)`. For an agent's work, use its handoff name, for example `Builder (coding)`. The role in parentheses is part of the canonical format.
3. **Write the entry** with the current local time (`date '+%Y-%m-%d %H:%M'`), in the form the change log already uses:
   - bullet: `- YYYY-MM-DD HH:MM Name (role) - what was done`
   - table row: `| YYYY-MM-DD HH:MM | Name (role) | what was done |`

   Keep it to one line in plain language. The owner's summary only shows the last three entries.
4. **Update the task if this finishes or starts one.** For finished work, mark it `[x]` only if the user names the evidence (a file, a check that passed, a link); otherwise ask for it. For started work, mark it `[~]` with the name and date. Never mark `[x]` without evidence.
5. Run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --validate <project folder>` and confirm it's clean. Then show the entry you added.
