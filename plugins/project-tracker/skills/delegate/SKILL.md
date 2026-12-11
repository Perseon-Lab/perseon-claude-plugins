---
name: delegate
description: "Hand a tracked task to the right project-tracker agent (researcher, writer, builder, reviewer, tracker-keeper), then apply its handoff to PROGRESS.md with evidence. Use when the user wants a task delegated, worked on by an agent, or several independent tasks run in parallel."
argument-hint: "<task text, or 'next'> [project slug]"
disable-model-invocation: true
allowed-tools: Bash(bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" *)
version: 1.0.0
author: Perseon Labs
license: MIT
tags:
  - project-tracker
  - subagents
  - delegation
related_skills:
  - task-handoff
  - next
---

# Delegate a tracked task

You are the coordinator. Follow the `task-handoff` contract: you brief the agent, the agent does the work, and you are the only one who edits `PROGRESS.md`.

Arguments: `$ARGUMENTS`.

## 1. Resolve the task

Run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --report [<folder>]` and find the project and the exact task line.

- If the argument is `next` or empty, choose the task the way `/project-tracker:next` does.
- If several tasks are named and they're independent (different files, no ordering between them), plan to run their agents in parallel.

If the task can't be checked when done, sharpen it with the user first. A vague brief gets vague work back.

## 2. Pick the agent

Use the agents in this plugin: `project-tracker:researcher`, `project-tracker:writer`, `project-tracker:builder`, `project-tracker:reviewer` and `project-tracker:tracker-keeper`. Match them to the task the way `/project-tracker:next` does. Some tasks are really two jobs, for example "research then write". Run those as two delegations in sequence, and feed the first handoff into the second brief.

## 3. Open the task in the tracker

Before launching, mark the line `[~] … — <Agent name>, YYYY-MM-DD` and add a change-log entry as `Claude (coordinator)` saying the agent started. Opening the task like this is protocol. It also stops a second session from picking up the same task.

## 4. Brief and launch

Write the brief exactly as `task-handoff` defines it, with absolute paths. Set the `Validator:` field to `bash ${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh --validate <project folder>`. Point `Context:` at the files the agent should read first. Launch with the Agent tool, one call per task. Put independent tasks in the same message so they run in parallel.

## 5. Apply each handoff

Follow "Applying a handoff" in `task-handoff`: check the evidence, update the line, add follow-up tasks and blockers, add the change-log entry, and run the validator. When several agents ran, apply their handoffs one at a time.

**Review gate:** builder work, and anything the user will publish, goes to `project-tracker:reviewer` before the task is marked `[x]`. Brief the reviewer with the same task, the same "done means", and the builder's or writer's handoff. Skip this only when the user says the task is quick or low-stakes.

## 6. Report

In plain words: what each agent did, the evidence, what the tracker says now, and any open questions or blockers for the owner. Don't paste the raw handoff blocks unless the user asks for them.
