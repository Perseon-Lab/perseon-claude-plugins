---
name: plan
description: "Turn a goal into a phase of checkable tasks in a project's PROGRESS.md, agreed with the user before anything is written. Use when the user wants to plan a phase, break down a goal, add a batch of tasks, or sharpen vague tasks into ones whose 'done' can be checked."
argument-hint: "<goal> [project slug]"
disable-model-invocation: true
allowed-tools: Bash(bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" *)
version: 1.0.0
author: Perseon Labs
license: MIT
tags:
  - project-tracker
  - planning
---

# Plan a phase

Arguments: `$ARGUMENTS`: the goal and, optionally, the project.

1. **Read first.** Run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --report <project folder>`. Then read the project's `README.md`, `AGENTS.md` and `planning/decisions.md` if they exist. The plan has to fit what's already decided and what's already tracked. Don't duplicate open tasks.
2. **Ask only what blocks the plan.** That's usually the scope boundary, the deadline, and who owns decisions. One short round of questions at most. Use sensible defaults for everything else and say what you assumed.
3. **Draft the phase:**

   ```markdown
   ## Phase N — <outcome in a few words>

   - [ ] <task whose done-state anyone could check>
   - [ ] …
   ```

   - Write each task so "done" can be checked: "Publish the pricing page with the three tiers", not "work on pricing".
   - Keep tasks small enough for one work session, or one agent delegation. Usually that's 4–10 tasks per phase.
   - Order them by dependency, because the tracker order is the priority. Research comes before writing, and writing before review.
   - Add anything already known to be stuck as a `[-]` blocker, with a plain sentence and a decision owner.
4. **Show the draft and wait for a yes.** The owner reads this tracker directly, so the wording is theirs to approve.
5. **Write it.** Put the phase after the last active phase and above "Later phases". Promote a matching "Later phases" placeholder line instead of duplicating it. Add a change-log entry, run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --validate <project folder>`, and fix anything it flags.
6. Offer `/project-tracker:delegate next` to start the first task.
