# Autonomous project management

The `autonomous-project-management` skill turns a tracked project into one an
unattended agent can keep moving. You point a scheduler at it; each wake-up
reads the project's live state, decides the one best next move, does it
through the plugin's own agents, and leaves proof in the tracker and the run
log.

It is the same loop `/project-tracker:delegate` runs with you in the chair.
What changes is that the choice is made from `PROGRESS.md`, `VISION.md` and
`AUTONOMY.md` rather than from a conversation.

## What it reads, and what it never touches

| File | Owner | Role |
|---|---|---|
| `VISION.md` | the project owner | The end goal: what finished looks like, success measures, out of scope, constraints. Autonomy's yardstick. |
| `AUTONOMY.md` | the project owner | The permission slip: level, budget, allowed agents, checks, write scope, owner gates. |
| `PROGRESS.md` | the orchestrator during an `execute` run | The work. One task per run by default. |

An autonomous run never edits `VISION.md`, `AUTONOMY.md`,
`planning/decisions.md` or `README.md`, never changes its own level, and
never commits, pushes, deploys, publishes, sends anything, spends money or
changes an account. Anything in that list becomes a blocker with a named
owner.

The owner can read and edit both owner files from the dashboard: on a project
page the eye button in the header opens `VISION.md` and the sliders button
opens `AUTONOMY.md`. A save writes the same file the next run reads.

`--new-project` writes `VISION.md` into every new project. Pass
`--vision "one sentence"` to seed the End goal, then refine the rest with the
owner.

## Three levels

| Level | Does | Writes |
|---|---|---|
| `report` | Decides and records the move it would make: task, agent, why, owner gates. | the run log only |
| `prepare` | Runs the agent on the chosen task and records the tracker changes it would apply. | agent files in write scope + run log |
| `execute` | Claims the task, runs the agent, passes the review gate, applies the handoff with evidence, validates. | `PROGRESS.md` + agent files + run log |

New setups start at `report` with a seven-day shadow. Read a few run logs,
then set `Level: execute` in `AUTONOMY.md` — or run setup again. The run
itself never promotes itself.

If `VISION.md` is missing, still a template, or has no real End goal, runs
stay report-only whatever the level says.

## What a run decides

In order, first eligible candidate wins:

1. **Resume** an in-progress task the orchestrator started, or one stale for
   more than seven days.
2. **Verify** a done task whose evidence is thin (reviewer checks it).
3. **Take the next open task** in the current phase, matched to an agent.
4. **Re-test blockers** whose condition can be checked; a cleared one becomes
   a candidate.
5. **Propose** tasks from `VISION.md` that would finish the current phase
   when nothing is eligible — a proposal under `review/`
   (`YYYY-MM-DD-HHMM-autonomy-plan.md`), never executed.
6. **Report** when everything is done.

A task is skipped and named in the summary when it is not aligned with
`VISION.md`, needs an owner-gated action, needs an agent or folder the
settings don't allow, or is too vague to check when done.

Each run writes `work-logs/YYYY-MM-DD-HHMM-autonomy.md` and prints an
`Autonomy run` summary. It takes a lock file (`work-logs/.autonomy-lock`,
holding the run id and start time) so two fires of the same schedule do not
overlap; a lock older than two hours is treated as stale and taken over, and
releasing it checks that the lock is still the run's own. The lock is a
best-effort guard, not a database transaction.

## AUTONOMY.md reference

Written by setup, edited by the owner. Every key has a safe default when
absent.

| Key | Default | Notes |
|---|---|---|
| `Level` | `report` | `report`, `prepare` or `execute` |
| `Shadow ends` | none | Date you should review the shadow logs and decide |
| `Tasks per run` | `1` | Keep at 1 until you trust it |
| `Run limit` | `30 minutes` | The run stops starting new work after this |
| `Runs per day` | `3` | Counted from that day's `*-autonomy.md` logs |
| `Allowed agents` | all five | researcher, writer, builder, reviewer, tracker-keeper |
| `Checks` | none | The only shell commands the run and its agents may execute |
| `Write scope` | `research/`, `production/`, `review/` | Where agents may write; `PROGRESS.md` and `work-logs/` are always the orchestrator's own |
| `Owner-gated` | standing list | Add project-specific gates |
| `Follow-up tasks` | append | Up to three `[ ]` tasks a run may add to the current phase |
| `New phases` | propose only | Proposals land in `review/` |

The template lives at `skills/autonomous-project-management/assets/AUTONOMY.md`.
`python3 serve.py --validate <project>` reports an info line when `VISION.md`
is missing or unfinished.

## Setting it up

Run setup in a Claude Code session inside the project folder (or pass the
slug):

```text
/project-tracker:autonomous-project-management setup
```

It asks for the level, allowed agents, check commands, write scope and daily
run cap; writes `AUTONOMY.md`; checks `VISION.md`; and prints the scheduler
recipe you pick with your paths filled in. It installs nothing on its own.

`/project-tracker:autonomous-project-management run <project>` runs one pass
by hand — useful to test after setup and to read the summary.
`/project-tracker:autonomous-project-management status <project>` is
read-only: level, shadow window, recent runs, VISION readiness.

## Scheduling the wake

The skill is scheduler-agnostic: one run command, four ways to fire it. The
run needs the `project-tracker` plugin installed and enabled in Claude Code,
and the working directory set to the project folder (or the project passed as
an argument).

### 1. Claude Code Desktop scheduled task (default)

1. In the Claude Desktop app, open the **Code** tab → **Scheduled** → **New
   task**.
2. Name it (for example `project-tracker-my-project`), and in **Advanced
   settings** turn on **Only on this computer**.
3. **Local folder**: the project folder (the one holding `PROGRESS.md`).
4. **Instructions**: `/project-tracker:autonomous-project-management run .`
5. **Schedule**: pick the cadence (for example weekdays at 09:00).
6. **Permission mode**: `Accept edits` — then click **Run now** once and
   choose "always allow" for the project's check commands and the plugin's
   `tracker.sh` when asked. The skill pre-approves its own report and
   validate calls; agent handoffs run the validator too, so the plugin
   script's folder may need an allow rule (the task's "Always allowed"
   panel lists saved approvals).

A Desktop task runs only while the app is open and the machine is awake; a
missed run catches up when it next can.

### 2. Host cron (Linux or macOS)

Use the absolute path of the `claude` binary (`command -v claude`). Add one
line with `crontab -e`; this runs weekdays at 09:00:

```cron
0 9 * * 1-5 cd /path/to/my-project && /path/to/claude -p "/project-tracker:autonomous-project-management run ." --permission-mode acceptEdits --permission-prompts none --allowedTools "Bash(python3 -m unittest discover -s tests *),Bash(bash /path/to/project-tracker/scripts/tracker.sh *)" --max-budget-usd 2 >> /path/to/my-project/work-logs/autonomy-cron.log 2>&1
```

- `--permission-prompts none` makes anything not pre-approved be denied
  instead of waiting for a human — the safe failure for an unattended run.
- `--allowedTools` grants exactly the project's `Checks` commands (this
  example: the test suite), one `Bash(...)` pattern per check, kept matching
  `AUTONOMY.md`. Also include the plugin's `tracker.sh` (replace
  `/path/to/project-tracker` with this plugin's folder — the checkout you
  pass to `--plugin-dir`, or the installed copy under
  `~/.claude/plugins/cache/<marketplace>/project-tracker/<version>/`): the
  orchestrator's own report and validate calls are pre-approved by the skill,
  but the agent handoffs run the validator too, and that allowance has to
  come from the session. `date` is pre-approved by the skill.
- `--max-budget-usd` is an optional ceiling on API spend for the run.
- On Linux, `timeout 45m` in front of `claude` caps wall-clock time if you
  want a hard stop beyond the skill's own `Run limit`.
- `--permission-mode acceptEdits` lets the run edit files under the project
  folder; it does not allow shell commands outside `--allowedTools`.

### 3. systemd user timer (Linux)

Unit `~/.config/systemd/user/project-tracker-autonomy-my-project.service`:

```ini
[Unit]
Description=Project Tracker autonomy run for my-project

[Service]
Type=oneshot
WorkingDirectory=/path/to/my-project
ExecStart=/path/to/claude -p "/project-tracker:autonomous-project-management run ." --permission-mode acceptEdits --permission-prompts none --allowedTools "Bash(python3 -m unittest discover -s tests *),Bash(bash /path/to/project-tracker/scripts/tracker.sh *)" --max-budget-usd 2
```

Timer `~/.config/systemd/user/project-tracker-autonomy-my-project.timer`:

```ini
[Unit]
Description=Weekday autonomy run for my-project

[Timer]
OnCalendar=Mon..Fri 09:00
Persistent=true

[Install]
WantedBy=timers.target
```

Then `systemctl --user daemon-reload`, `systemctl --user enable --now
project-tracker-autonomy-my-project.timer`, and check
`journalctl --user -u project-tracker-autonomy-my-project.service`.

### 4. Cloud scheduled tasks and repository-backed projects

Cloud scheduled tasks (claude.ai/code/routines, or `/schedule`) run from a
fresh clone on Anthropic's infrastructure. They fit a project that lives in a
git repository and expect the run's work to come back as a branch or pull
request — which is an owner-gated action for this skill. Use them only when
the owner has decided that the pull request itself is their review gate, and
keep `Level: report` for the first runs. GitHub Actions can invoke the same
`claude -p` command inside a checkout for the same kind of repository-backed
project.

For plain-file projects that do not live in a repository — the usual case —
use a Desktop task or host cron on the machine that holds the files.

### Manual test before scheduling

Run a single pass from a terminal in the project folder, with normal
permissions so you can watch it, before you hand it to a scheduler:

```text
/project-tracker:autonomous-project-management run .
```

Read the `Autonomy run` summary it prints and the run log it wrote. With
`Level: report` nothing else changes; promote to `execute` when the choices
look right.

## Troubleshooting

- **"setup" message in a run** — `AUTONOMY.md` is missing. Run setup.
- **Run says report-only** — `VISION.md` is missing or its End goal is still a
  template placeholder. Fill it in.
- **"another autonomy run is active"** — a lock under two hours old exists.
  Wait; if you are sure no run is live, the lock is stale after two hours.
- **"daily cap reached"** — that day's cap of `*-autonomy.md` logs is used up.
- **A check command was denied** — it is missing from the run's permission
  setup. Add it to `AUTONOMY.md` under `Checks` and to `--allowedTools` in the
  scheduler command (or allow it once in the Desktop task).
- **An agent handoff says the validator was denied** — the plugin's
  `tracker.sh` is not in the session's allow rules. Add
  `Bash(bash <plugin folder>/scripts/tracker.sh *)` to `--allowedTools` (see
  Host cron above), or allow it once in the Desktop task.
- **The scheduler fired but nothing happened** — confirm the plugin is
  installed and enabled in the same Claude Code account the scheduler uses,
  and that the command's working directory is the project folder.
