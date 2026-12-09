# Claude Code plugin

This repository is packaged as a self-contained Claude Code plugin: the app,
its project template, and a bundled skill that teaches coding agents the
tracker protocol and the app's operation. There is no MCP server and nothing
to sign into — the trackers are plain files and the skill works on them with
the tools an agent already has.

## What the plugin contains

| Piece | What it does |
|---|---|
| `skills/project-tracking-protocol/` | The tracking-process skill Claude Code loads: first-run onboarding (asks where your projects live, saves it), the daily loop, scaffolding, logging rules and phase-close duties. |
| `skills/project-tracker-operations/` | The app-operations skill: how the app works — golden rules, run/restart/verify, the parse contract, the registry, artifacts, theming and browser QA. |
| `template/` | The project scaffold used by `--new-project` and by manual copies. |
| `serve.py`, `static/`, `tests/` | The app itself, unmodified. |
| `.claude-plugin/plugin.json` | The plugin manifest, with the listing icon. |
| `deploy/` | Always-on deployment artifacts: a user-level systemd unit, a digest-pinned Dockerfile and a compose file, with the how-to and security defaults in `docs/ALWAYS-ON.md`. |
| `.claude/skills/*` | Symlinks so Claude Code sessions opened in this repository load both bundled skills by default. |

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
the protocol the skill teaches.

## What the skill gives the agent

- **First run:** it asks where your projects live and runs
  `python3 serve.py --set-default-root` for you — asked once, saved going
  forward.
- **The daily loop:** serve, edit trackers in place, validate after editing.
- **The tracker protocol:** task states and their evidence rules, the
  canonical change-log entry format, blockers with owners — the same rules
  `--validate` enforces mechanically.
- **Scaffolding:** `--new-project` with the placeholder slots.

## For contributors

The bundled skill is maintained separately from the repository documentation:
it is the public, sanitised variant of an internal canonical skill. Keep its
content aligned with `docs/` when behavior changes, and never edit it
piecemeal against the app — if the parse contract changes, the skill's
"Tracker parse contract" section changes in the same commit.
