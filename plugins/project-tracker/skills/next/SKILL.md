---
name: next
description: "Pick the next task worth doing in a tracked project and say which project-tracker agent fits it (researcher, writer, builder, reviewer). Use when the user asks what to work on next, what's the next step on a project, or wants a recommendation before delegating."
argument-hint: "[project slug or folder]"
allowed-tools: Bash(bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" *)
version: 1.0.0
author: Perseon Labs
license: MIT
tags:
  - project-tracker
  - planning
---

# Next task

Read the project live:

```bash
bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --report [<folder>]
```

Arguments: `$ARGUMENTS` (a project slug or folder). With none, use the project the conversation is about. If that's unclear, use the most recently active project (`last_change`) and say which one you picked. If the report is empty, ask the user where their projects live.

## Choosing

Go through the tasks in file order. The tracker's order is the owner's priority.

1. Skip `[x]` (done) and `[-]` (blocked) tasks. Also skip any task that clearly depends on an open blocker.
2. Prefer finishing over starting. A `[~]` task that has gone stale (started more than 7 days ago) usually comes before a fresh `[ ]`.
3. Stay in the current phase, the first phase section that still has open tasks. Tasks under "Later phases" are context, not candidates.
4. If the best candidate is too vague to check when done, say so. Offer `/project-tracker:plan` to sharpen it, instead of recommending it as-is.

## Matching an agent

| The task is mostly… | Agent |
|---|---|
| finding things out, comparing options, sourcing facts | `researcher` |
| words for people: copy, docs, emails, pages | `writer` |
| code, config, scripts, anything with a test | `builder` |
| checking that something claimed done really is | `reviewer` |
| tracker upkeep: hygiene, stale entries, evidence gaps | `tracker-keeper` |

## Reply

Give the task verbatim, why it's next (one sentence), the suggested agent, and what "done" would look like. Then offer `/project-tracker:delegate` to hand it off, or to do it here in the main session if it's small.
