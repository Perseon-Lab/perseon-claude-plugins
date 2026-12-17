---
name: autonomous-project-management
description: "Set up, run and inspect autonomous project management for a tracked project: an unattended orchestrator that reads the live tracker, VISION.md and AUTONOMY.md, decides the one best next move, delegates to the project agents and, at execute level, updates PROGRESS.md with evidence. Use for a scheduled or cron-driven autonomy run, `/project-tracker:autonomous-project-management setup|run|status`, configuring a scheduled task, or reviewing what an unattended run did."
argument-hint: "setup | run | status [project slug or folder]"
disable-model-invocation: true
allowed-tools: Bash(bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" *), Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh *), Bash(date *), Read, Write, Edit, Glob, Grep
version: 1.0.0
author: Perseon Labs
license: MIT
tags:
  - project-tracker
  - autonomous
  - orchestration
  - scheduling
---

# Autonomous Project Management

The unattended orchestrator for one tracked project. Every run works out the
best next move from the project's live state, does it through the same project
agents a person would use, and leaves proof behind. Nothing is scripted per
project: the tracker, `VISION.md` and `AUTONOMY.md` decide what happens.

`$ARGUMENTS` picks the mode:

| Mode | What it does | Writes |
|---|---|---|
| `setup [project]` | Interactive. Writes `AUTONOMY.md`, checks `VISION.md`, prints the scheduler recipe. | `AUTONOMY.md` (and `VISION.md` only if the owner asks) |
| `run [project]` | One unattended pass. This is what a cron job or scheduled task calls. | run log; `PROGRESS.md` and agent files at `execute` level |
| `status [project]` | Read-only summary: level, shadow window, recent runs, readiness. | nothing |

Read `${CLAUDE_PLUGIN_ROOT}/docs/AUTONOMY.md` for the full configuration
reference and scheduler recipes.

## Calling tools in an unattended run

A scheduled run has no human at the keyboard, so anything not pre-approved
is denied instead of prompting. The pre-approval for the tracker matches a
Bash command that **starts with** `bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh"`.
So:

- Run each tracker call (`tracker.sh --report …`, `tracker.sh --validate …`)
  and each `date` call as its **own single-line Bash command**, exactly as
  written. Never chain another command in front of it (`cd … &&`, `date …;`)
  or attach a pipe or redirection — a chained command loses the pre-approval
  and the whole call is denied. Run `cd`-less commands and pass the project
  folder as an argument.
- Run commands listed in `Checks` the same way: one command per Bash call.
- Read files with the Read tool and list folders with Glob — not `ls`,
  `cat`, `head` or `find`. Write the lock, run log, tracker edits and other
  files with Write or Edit — never shell redirection (`>`). To clear a file,
  overwrite it with an empty string; never delete files with shell commands.

## The three files

- **`VISION.md`** — the owner's end goal: what finished looks like, success
  measures, out of scope, constraints. The yardstick for every choice.
- **`AUTONOMY.md`** — the owner's permission slip: level, budget, allowed
  agents, checks, write scope, owner gates.
- **`PROGRESS.md`** — the work. This skill is its only writer during a run,
  and only at `execute` level.

An autonomous run never edits `VISION.md`, `AUTONOMY.md`,
`planning/decisions.md` or the README. If it thinks one should change, it
says so in the run log and stops there — owners make those calls.

## Mode: run

### 1. Preflight — always, in this order

1. **Resolve the project.** The argument is a project slug or a folder path
   (`.` means this folder). A folder must contain `PROGRESS.md` — that folder
   is the project. A slug is matched against
   `bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --report`; if there is no
   argument, use the most recently active project in that report and say
   which one you picked. If nothing matches, stop with a plain sentence.
2. **Read `VISION.md` and `AUTONOMY.md`** from the project folder. If
   `AUTONOMY.md` is missing, stop: tell the owner to run
   `/project-tracker:autonomous-project-management setup`. No run before setup
   — write nothing in that case.
3. **Check VISION readiness.** Ready means the file exists, has no `{{...}}`
   marker, and its `## End goal` section contains real text (not a `<...>`
   prompt). If it is not ready, the run is **report-only**, whatever the
   level says, and the summary says why.
4. **Read the settings**, with these defaults when a key is absent:

   | Setting | Default | Meaning |
   |---|---|---|
   | Level | report | report, prepare or execute (below) |
   | Shadow ends | none | date the owner should review the shadow period |
   | Tasks per run | 1 | tasks this run may complete |
   | Run limit | 30 minutes | stop starting new work after this long |
   | Runs per day | 3 | cap on runs for one day (count the day's `*-autonomy.md` logs) |
   | Allowed agents | all five | researcher, writer, builder, reviewer, tracker-keeper |
   | Checks | none | the only shell commands the run and agents may run |
   | Write scope | research/, production/, review/, work-logs/ | where agents may write |

   The tracker report comes from `tracker.sh --report <folder>` — never from
   the dashboard's HTML.
5. **Daily cap.** Count `work-logs/YYYY-MM-DD-*-autonomy.md` for today (from
   `date +%F`). At or above `Runs per day`, stop with "daily cap reached" —
   write nothing, not even the lock or a log.
6. **Lock.** Your run id is the timestamp stem of the run log you will write,
   `YYYY-MM-DD-HHMM`. Read `work-logs/.autonomy-lock` if present. A missing
   or empty file means no lock. Otherwise it holds two lines — `run:
   <run-id>` and `started: <ISO time>`. Compare `started` with
   `date -Iseconds`: under two hours old → stop, "another autonomy run is
   active" (leave the lock alone). Two hours or older → it is stale from a
   dead run; note that in the run log and take over. Take the lock by writing
   those two lines with your own run id and start time using the Write tool
   before deciding anything. Release it by overwriting the file with an empty
   string — but only if its `run:` line still matches your run id: a newer
   run may have taken it over after you went stale. Never delete the file
   with a shell command. The lock is a best-effort guard against overlapping
   runs, not a guarantee.

### 2. Decide — the same for every level

Read the tracker report and `VISION.md`. Walk these rules in order and take
the first candidate that passes **eligibility**:

1. **Resume.** A `[~]` task whose line names `Autonomy (orchestrator)`, or a
   `[~]` task in progress for more than 7 days. (A fresh `[~]` line owned by a
   person or another agent is being worked on — leave it alone. Resuming a
   stale line owned by someone else keeps their name on it: see Claim in
   Act by level.)
2. **Verify.** A task claimed done whose evidence is thin — the validator's
   `done-no-evidence` warning, an `[x]` whose only proof is a word like
   "verified" with nothing named, or a `[~]` line that says review is pending.
   Candidate action: `project-tracker:reviewer` checks the claim. At `execute`
   level, if it verifies the claim, sharpen the evidence text with the
   reviewer's reference; if it rejects the claim, set the line back to
   `- [~] <task> — review rejected YYYY-MM-DD: <reason>` with a log entry —
   the work is not done.
3. **Next task.** The first `[ ]` task in the current phase (the first phase
   section that still has open tasks; "Later phases" is context only, never a
   candidate). Pick the agent the way `/project-tracker:next` does: research →
   `researcher`, words → `writer`, code → `builder`, verification →
   `reviewer`, tracker hygiene → `tracker-keeper`.
4. **Blockers.** For each `[-]` task whose stated condition can be checked
   (a dependency marked `[x]`, a referenced file that now exists, a date that
   has passed), check it. If the condition has cleared, the task counts as an
   eligible `[ ]` candidate under rule 3. Still blocked → leave it and list it
   in the summary. A blocker with no named owner is named in the summary as
   needing one; never invent an owner.
5. **No eligible task, phase not done → propose.** Draft 2–4 checkable tasks
   derived from `VISION.md` that would finish the current phase. At `report`
   level, record them in the run log only; at `prepare` and `execute` write
   them to `review/YYYY-MM-DD-HHMM-autonomy-plan.md` headed "Proposed — for
   owner approval" (at `execute`, also add one change-log entry pointing to
   it). If `review/` is not in `Write scope`, put the proposal in the run log
   instead. Do not edit any task line and do not start a phase. Stop after
   this.
6. **Nothing left.** If every task is `[x]` and `VISION.md`'s outcome is met,
   say so plainly and mark nothing — the owner closes the project. Otherwise
   report "nothing eligible" with the reason for each skipped candidate.

**Eligibility** — every candidate must pass all of these. If the first
candidate fails one, note why and move to the next:

- **Aligned with `VISION.md`.** A task that would move away from the end goal
  or into its "Out of scope" is not done: flag it as "does not match VISION"
  in the summary for the owner.
- **Not owner-gated.** Anything needing a commit, push, merge, deploy,
  publish, email or message, public post, money, an account change or
  accepting terms is a blocker with an owner, never an action. The list in
  `AUTONOMY.md` adds project-specific gates.
- **Doable by one allowed agent** inside `Write scope`. A task needing another
  scope, or an agent not in `Allowed agents`, is skipped and named in the
  summary.
- **Checkable.** "Done" must be something a reviewer can verify. If the best
  task is too vague, don't delegate it; note that it needs
  `/project-tracker:plan`.

### 3. Act by level

A run that reaches its `Run limit` finishes the step it is in, writes the
run log and stops.

**report** — change nothing except the run log. Record the chosen task, the
rule number that picked it, why it is next, which agent it would use, and any
owner gate it hits. This is the shadow mode: the owner reads these for a week
before promoting the level.

**prepare** — do the work, apply nothing to the tracker. Launch the chosen
agent with the standard `task-handoff` brief (`Write to` = the allowed
scope), collect its handoff, and record the **proposed** tracker changes
verbatim in the run log. No tracker edits, no `[~]` claim, no review gate.

**execute** — the full loop, one task at a time:

1. **Claim.** Change the task's line to
   `- [~] <task> — Autonomy (orchestrator), YYYY-MM-DD` and add a change-log
   entry `- YYYY-MM-DD HH:MM Autonomy (orchestrator) - started: <task>`. For
   a resumed task: if the line already names `Autonomy (orchestrator)`,
   update its date; if it names someone else, keep their name and mark the
   takeover `- [~] <task> — <original owner> (resumed by Autonomy (orchestrator)), YYYY-MM-DD`
   with the change-log entry
   `- YYYY-MM-DD HH:MM Autonomy (orchestrator) - resumed: <task> (started by <original owner>)`.
2. **Brief and launch.** Follow the `task-handoff` skill exactly: Project,
   Task (verbatim line), Phase, Done means, Write to, Context, Validator.
   In `Context:` say this is an unattended autonomy run: no questions to the
   owner, no shell commands outside `Checks`, no commits, pushes or
   publishing, stay inside `Write to`. Never put an owner-gated instruction
   in a brief: a task that needs one is a blocker, not delegated work. Launch
   the right agent with the Agent tool — `project-tracker:builder`, `writer`,
   `researcher`, `reviewer` or `tracker-keeper`. A handoff is a proposal:
   check its named evidence yourself before applying it.
3. **Review gate.** Builder or writer work goes to `project-tracker:reviewer`
   with the same task, done-means and handoff before it is marked `[x]` —
   always at `execute`, skipped only for `report`/`prepare`. Researcher
   output needs the reviewer only when it is publish-bound.
4. **Attempt cap.** If the same task already failed or came back blocked in
   two earlier autonomy run logs, do not try it a third time: mark it
   `- [-] <task> — two autonomous attempts failed. Owner: <name>. Details: <work-log path>`
   and stop. `<name>` is the project's `**Owner:**` from `README.md` unless
   the task names someone else.
5. **Apply the handoff** the way `task-handoff` says (tracker edits follow the
   `project-tracking-protocol` skill): `[x] <task> — verified: <evidence>`
   only with named evidence; partial work stays `[~]`; a genuine blocker
   becomes `[-]` with a named owner; one canonical change-log entry for the
   completion. Never mark `[x]` for a partial or blocked result.
6. **Follow-ups.** Append up to three new `[ ]` lines the work uncovered to
   the end of the current phase — only ones that pass eligibility — and name
   them in the run's closing change-log entry.
7. **Validate.** Run `tracker.sh --validate <project folder>`. Fix your own
   edits until clean; if it stays dirty, say so in the summary instead of
   hiding it.

When `Tasks per run` is more than 1, repeat (1)–(7) for the next task only if
the run limit allows; never start a task you cannot finish writing up.

### 4. Run log and reply — once the lock is taken

Write `work-logs/YYYY-MM-DD-HHMM-autonomy.md` (create the folder if an older
project lacks it) using the timestamp from `date`:

```markdown
# Autonomy run — <project> — YYYY-MM-DD HH:MM

- Level: <report | prepare | execute>
- Rule: <number> — <rule name>
- Task: <verbatim task text, or "none">
- Result: <report | done | partial | blocked | proposal | vision-complete | nothing-eligible | stopped>

## What happened

<plain sentences: what the run looked at and did>

## Tracker changes

- <exact lines changed, or "none">

## Follow-ups added

- <task text, or "none">

## Next

<one line: what the next run will do, or the owner action needed>
```

Then end your reply with this summary — it is the cron output the owner reads:

```text
## Autonomy run
Project: <slug>
Level: <level>
Task: <task, or none>
Result: <same as the run log>
What happened: <one to three plain sentences>
Files: <paths, or none>
Tracker: <changed | unchanged>
Next: <one line>
```

Release the lock by overwriting `work-logs/.autonomy-lock` with an empty
string before the final reply — only if its `run:` line still matches your
run id.

## Mode: setup

Interactive; the owner is present. Never install a schedule without being
asked.

1. Resolve the project and read its tracker report, `VISION.md` and any
   existing `AUTONOMY.md`.
2. If `AUTONOMY.md` exists, show its current settings and ask before changing
   anything.
3. Ask the owner, offering the defaults: level (recommend `report` with a
   one-week shadow), allowed agents, checks (the commands the project really
   runs — suggest its test command if obvious), write scope, runs per day.
   Keep it to one short round of questions.
4. Write `AUTONOMY.md` at the project root from
   `${CLAUDE_PLUGIN_ROOT}/skills/autonomous-project-management/assets/AUTONOMY.md`,
   filled with their answers. For `report`, set `Shadow ends` to today plus
   seven days.
5. Check `VISION.md` with the same readiness rule as `run`. If it is missing
   or unfilled, say so and offer to create it from
   `${CLAUDE_PLUGIN_ROOT}/template/scaffold/VISION.md` with the name, owner
   and date filled — the owner writes the End goal, not you. Runs stay
   report-only until then.
6. Ask which scheduler they use and print the matching recipe from
   `${CLAUDE_PLUGIN_ROOT}/docs/AUTONOMY.md` with this project's real paths
   filled in: Claude Code Desktop scheduled task (default), cron or systemd
   timer on the machine, or cloud scheduled task for a repository-backed
   project.
7. Confirm in plain words what will happen and what will not.

## Mode: status

Read-only. Report the level, whether the shadow window has ended (`Shadow
ends` in the past while the level is still `report` → the owner should read
the run logs and set `execute`), the last few runs from
`work-logs/*-autonomy.md` (date, task, result), VISION readiness, and what to
do next. Change nothing, including the lock.

## Hard rules

- **Never** change `VISION.md`, `AUTONOMY.md`, `planning/decisions.md`,
  `README.md` or the owner's level. Only the owner changes those.
- **Never** commit, push, merge, deploy, publish, send email or messages, post
  publicly, spend money, change an account or accept terms. A task that needs
  one becomes a blocker with an owner.
- **Never** run a shell command outside `Checks` — the only exceptions are the
  bundled `tracker.sh` (report, validate) and `date`. Never install packages,
  edit system settings or fetch tools.
- **Never** invent evidence, owners, dates or results. If something is not
  checkable, it is not done: use `blocked` and say what is missing.
- **Never** start a new phase or rewrite the tracker's plan. Follow-ups in
  the current phase are the most you add.
- **Stop and report** when permissions, missing files or ambiguity block the
  next step. A clean "stopped" beats an improvised workaround.
