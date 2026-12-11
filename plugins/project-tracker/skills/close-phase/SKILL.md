---
name: close-phase
description: "Run the phase-close checklist on a tracked project: every task resolved or carried, evidence on every [x], README stage and status rolled forward, change log complete, validator clean. Use when the user says a phase is finished, wants to wrap up a milestone, or asks whether a phase can be closed."
argument-hint: "[project slug] [phase name]"
disable-model-invocation: true
allowed-tools: Bash(bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" *)
version: 1.0.0
author: Perseon Labs
license: MIT
tags:
  - project-tracker
  - phase-close
related_skills:
  - project-tracking-protocol
---

# Close a phase

A tracker that informs and one that misleads differ by whether this checklist is run, not remembered. Run every step and report each one.

Arguments: `$ARGUMENTS`. With no phase named, use the first phase that still has unresolved tasks.

1. **Read.** Run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --report <project folder>`, then the phase section of `PROGRESS.md` and the project `README.md`.
2. **Resolve every task.** Each line in the phase ends up in one of these states:
   - `[x]` with named evidence. Spot-check that the evidence exists: open the file, or check the link or the command result. If it doesn't hold, the task isn't done.
   - `[-]` with a plain-sentence blocker and a decision owner.
   - Carried into the next phase. Move the line, and add `(carried from Phase N)`.
   - Dropped. Only on the owner's say-so, and recorded in the change log with the reason.

   Ask the user about anything you can't resolve from the files. Don't guess.
3. **Optional independent check.** For a phase with a lot of claimed-done work, offer to run `project-tracker:reviewer` over the `[x]` items first.
4. **Roll the README forward.** Update the `**Stage:**` label to the next stage and the `**Status:**` line to one plain sentence about where the project now stands.
5. **Write the change log.** Add one entry: `- YYYY-MM-DD HH:MM Name (role) - Phase N closed: <n> done, <n> carried, <n> blocked`.
6. **Validate.** Run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --validate <project folder>`. It has to come back with no errors and no warnings. Fix and re-run until it does.
7. **Report.** Give the checklist with one line per step, then what the next phase starts with. Offer `/project-tracker:plan` if the next phase is still only a placeholder.
