---
name: task-handoff
description: "The contract between the coordinating session and the project-tracker subagents (researcher, writer, builder, reviewer, tracker-keeper): the task brief the coordinator sends, the handoff block every agent returns, and how the coordinator applies a handoff to PROGRESS.md. Use whenever delegating a tracked task, working as one of those agents, or applying an agent's results to a tracker."
user-invocable: false
version: 1.0.0
author: Perseon Labs
license: MIT
tags:
  - project-tracker
  - subagents
  - handoff
---

# Task Handoff

Tracked work moves between two roles:

- **The coordinator**: the main session the user is talking to. It picks tasks, briefs agents, and is the **only writer of `PROGRESS.md`**.
- **The agents**: `researcher`, `writer`, `builder`, `reviewer`, `tracker-keeper`. They do the work, write their own files and work log, and return a handoff. They never edit `PROGRESS.md`.

One writer per tracker means parallel agents never overwrite each other's tracker edits. It also means the tracker only changes when someone has read the evidence.

## The brief (coordinator → agent)

Send every agent a brief with these fields. An agent that is missing one asks for it in its handoff rather than guessing:

```text
Project: <slug> at <absolute project folder>
Task: <the exact task line from PROGRESS.md, verbatim>
Phase: <phase heading the task sits under>
Done means: <the checkable outcome — what must exist or pass>
Write to: <folder or files the agent may create or change>
Context: <files to read first; decisions already made; what was ruled out>
Validator: bash <plugin root>/scripts/tracker.sh --validate <project folder>
```

Copy the task line exactly — the coordinator matches it back to the tracker by text.

## The handoff (agent → coordinator)

Every agent ends its final message with this block, and nothing after it:

```text
## Handoff
Task: <the task line exactly as briefed>
Agent: <Name> (<role>)
Result: done | partial | blocked | verified | rejected
Evidence: <named, checkable proof: command + its result, file path, source URL — never "looks good">
Files: <every path created or changed, absolute or project-relative>
Work log: work-logs/YYYY-MM-DD-<agent>-<slug>.md
Tracker changes:
- <mark> <task text> — <evidence or owner>
Change-log entry: - YYYY-MM-DD HH:MM <Name> (<role>) - <what was done, one line>
Open questions: <none | plain-language questions for the owner>
Memory: <what was saved to agent memory, or "nothing new">
```

`Result` meanings: `done` / `partial` / `blocked` from workers; `verified` / `rejected` from the reviewer. `Tracker changes` lists proposed lines only — the coordinator decides. Use the protocol marks:

- `[x] <task> — verified: <evidence>`: only when the evidence is named. The validator accepts file paths and words like *verified, test, passed, review, report*. Evidence-free `[x]` gets rejected.
- `[~] <task> — <Name>, YYYY-MM-DD`: work started but not finished.
- `[-] <plain sentence: what is stuck and who can unblock it>. Details: <refs>. Decision owner: <name>.`: a blocker. Every blocker needs a named owner.
- `[ ] <new follow-up task, stated so "done" is checkable>`: a follow-up task the work uncovered.

Names for the change log: `Researcher (research)`, `Writer (copy)`, `Builder (coding)`, `Reviewer (review)`, `Tracker-keeper (hygiene)`, `Claude (coordinator)` for the coordinating session, and `Autonomy (orchestrator)` for an unattended autonomous run. These names follow the canonical `Name (role)` format.

## Applying a handoff (coordinator)

1. **Read the evidence before you mark anything.** Open at least one of the files or rerun the named check. If the evidence doesn't hold, mark the task `[~]` and add a follow-up task, not `[x]`.
2. Edit `PROGRESS.md` in place. Replace the task's line, matching the briefed text; never duplicate it. Follow-up tasks go in the task's phase. Every new `[-]` blocker or owner decision goes in the **Blockers and open questions** section, not the phase list, because that's where the dashboard and the owner look for them.
   - **Change only what the handoff covers.** Don't reformat existing entries (a change-log table stays a table), restructure sections, or add a tracker task for the delegation itself. A proposed restructure is the owner's call: list it as an open question instead.
3. Add the change-log entry in whatever form the tracker already uses: a table row `| YYYY-MM-DD HH:MM | Name (role) | change |` or the canonical bullet. Use the current local time.
4. If the agent's work closes a phase, run the `close-phase` checklist.
5. Run the validator on the project and fix anything you introduced.
6. Tell the user in plain words: what was done, the evidence, what the tracker now says, and any open questions.

A `rejected` or `blocked` handoff is a normal result, not a failure. Record it honestly. A tracker that says "blocked, owner: A. Rivera" is more useful than one that pretends.

## Agent memory: what belongs there

Each agent has project-scoped memory (`.claude/agent-memory/project-tracker-<agent>/` in the folder Claude Code was opened in). One session can touch several tracked projects, so every note opens with the project slug it applies to (`harbor-website:`). Learnings that apply to every project go under `all-projects:`.

Save things that will still be useful next time: the owner's preferences, a voice or style decision, a source that proved reliable or wrong, a test command that actually works, a convention the project follows. Don't save the task's results (they're in the tracker and work log) or anything that's already in the project's files.
