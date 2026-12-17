# Claude Code plugin

This repository is packaged as a self-contained Claude Code plugin: the app,
its project template, skills that teach coding agents the tracker protocol,
slash commands for everyday project management, and five project agents that
do tracked work and remember what they learn. There is no MCP server and
nothing to sign into — the trackers are plain files and everything works on
them with the tools an agent already has.

## What the plugin contains

| Piece | What it does |
|---|---|
| `skills/project-tracking-protocol/` | The tracking-process skill: first-run onboarding (asks where your projects live, saves it), the daily loop, scaffolding, logging rules and phase-close duties. |
| `skills/project-tracker-operations/` | The app-operations skill: golden rules, run/restart/verify, the parse contract, the registry, artifacts, theming and browser QA. |
| `skills/task-handoff/` | The contract between your session and the agents: the brief it sends, the handoff block every agent returns, and how a handoff is applied to `PROGRESS.md`. Loaded by Claude and the agents, not typed. |
| `skills/<command>/` | The other eight slash commands below. |
| `skills/autonomous-project-management/` | The ninth: `setup`/`run`/`status` autonomous management, with its `AUTONOMY.md` config template under `assets/`. |
| `agents/` | The five project agents below. |
| `template/` | The project scaffold used by `--new-project` and by manual copies, including the owner-authored `VISION.md` end-goal file. |
| `serve.py`, `static/`, `tests/` | The app itself. |
| `.claude-plugin/plugin.json` | The plugin manifest, with the listing icon. |
| `deploy/` | Always-on deployment artifacts (systemd, Docker); see `docs/ALWAYS-ON.md`. |
| `.claude/skills/*` | Symlinks so sessions opened in this repository load the two protocol skills by default. The commands are not symlinked — bare names like `status` would collide with built-in commands. |

## Slash commands

All are namespaced as `/project-tracker:<name>`. They read trackers through
`serve.py --report`, the same live parse the dashboard uses.

| Command | What it does | Writes? |
|---|---|---|
| `status [project]` | Blockers and owners, work in progress, stale tasks and quiet projects | no |
| `next [project]` | The next task worth doing, why, and which agent fits it | no |
| `digest [since] [project]` | What changed since a date — for a standup or weekly review | no |
| `delegate <task \| next> [project]` | Briefs the right agent, runs it, then applies its handoff with evidence | yes |
| `plan <goal> [project]` | Turns a goal into a phase of checkable tasks, agreed before writing | yes |
| `log <what was done> [project]` | One canonical timed change-log entry | yes |
| `close-phase [project] [phase]` | The phase-close checklist, ending with a clean `--validate` | yes |
| `new-project <slug> [name]` | Scaffolds a project and fills its placeholders with you | yes |
| `autonomous-project-management <setup \| run \| status> [project]` | The unattended orchestrator: `setup` writes `AUTONOMY.md`, `run` is one pass a scheduler can call, `status` is read-only | yes — only at `execute` level |

Commands that write trackers only run when you type them; Claude can run the
read-only ones on its own when you ask "what's blocked?".
`autonomous-project-management` is typed by you or called by a scheduler —
Claude never starts it on its own.

## Project agents

| Agent | Does | Writes to |
|---|---|---|
| `researcher` | Sourced research for one task: options compared, every claim cited | `research/` |
| `writer` | Copy and docs in the project's voice, facts only from sources | `production/` |
| `builder` | One coding task, the project's checks run, exact evidence recorded | the brief's scope |
| `reviewer` | Independently checks a task claimed done really is; verdict with evidence | `review/` |
| `tracker-keeper` | Low-cost tracker hygiene: lint, stale work, thin evidence, stage drift | `review/` (audit report only) |

How they work together:

- **Your session coordinates; agents never edit `PROGRESS.md`.** Each agent
  writes its own files and a work log (`work-logs/YYYY-MM-DD-<agent>-<slug>.md`)
  and returns a handoff block. Your session checks the evidence and applies it
  to the tracker — one writer per tracker, so parallel agents cannot clobber
  each other.
- **Builder and writer output passes the reviewer before it is marked done**
  (skippable for quick, low-stakes tasks).
- **Agents do not start agents of their own.** `delegate` is the single place
  where work fans out.
- These agents add tracker discipline, not new abilities. For deep code
  exploration or line-by-line code review, use dedicated tools alongside them
  (for example Anthropic's `feature-dev` and `code-review` plugins).

### Agent memory

Every agent has persistent, project-scoped memory: a `MEMORY.md` under
`.claude/agent-memory/project-tracker-<agent>/` in the folder you open Claude
Code in (for example `.claude/agent-memory/project-tracker-builder/`). They
read it before starting and update it after finishing — the writer remembers
each project's voice and your corrections, the builder the test command that
actually works, the researcher which sources proved reliable. Notes are tagged
with the project's slug, so one memory serves several tracked projects.

- The folder can be committed to share what the agents learned with a team, or
  added to `.gitignore` to keep it private.
- Agent memory is part of Claude Code's auto memory: with auto memory turned
  off, the agents run without it.

## Autonomous project management

`autonomous-project-management` turns a tracked project into one an unattended
agent can keep moving. Three files decide everything:

- `VISION.md` — the owner's end goal: what finished looks like, success
  measures, out of scope. Written by the owner; `--new-project --vision`
  seeds it.
- `AUTONOMY.md` — the permission slip: level, budget, allowed agents, checks,
  write scope. Written by `setup`, edited by the owner.
- `PROGRESS.md` — the work, which a run updates only at `execute` level.

A run picks the one best next move from the live tracker, does it through the
project agents above and leaves a run log in `work-logs/`. It is
scheduler-agnostic — the same `run` invocation works from a Claude Code
Desktop scheduled task, host cron, a systemd timer or a cloud scheduled task.
New setups start at `report` level, which changes nothing but the run log.
Full reference and scheduler recipes: [AUTONOMY.md](AUTONOMY.md).

## Loading it

During development, load the plugin straight from a checkout:

```bash
claude --plugin-dir /path/to/project-tracker
```

Once the plugin is listed on a marketplace:

```bash
claude plugin marketplace add <owner>/<repo>
claude plugin install project-tracker@<marketplace-name>
```

The manifest validates independently: `claude plugin validate .` from the
repository root passes, and CI keeps the shipped demo trackers compliant with
the protocol the skills teach.

## For contributors

The two protocol skills are the public, sanitised variants of internal
canonical skills. Keep their content aligned with `docs/` when behavior
changes, and never edit them piecemeal against the app — if the parse contract
changes, the operations skill's "Tracker parse contract" section changes in the
same commit. The command skills, `task-handoff` and the agents are maintained
here directly; `tests/test_plugin.py` pins their frontmatter (memory scope, no
agent spawning, the preloaded handoff contract, which commands are user-only).
