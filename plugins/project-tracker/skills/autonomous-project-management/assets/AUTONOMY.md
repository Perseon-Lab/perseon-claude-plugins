# {{PROJECT_NAME}} — Autonomy

> **Owner:** {{OWNER}}
> **Created:** {{CREATED_DATE}}
>
> Settings for `/project-tracker:autonomous-project-management`. The skill
> reads this file before every run. An unattended run never edits it — only
> the owner changes the level, budget or permissions, by hand or through
> `setup`.

## Level

- **Level:** report
- **Shadow ends:** YYYY-MM-DD

`report` looks at the project and records the move it would make — it changes
nothing else. `prepare` does the work into drafts and records the tracker
changes it would apply. `execute` does the work and applies evidence-backed
tracker updates. Start at `report`, read a week of run logs, then set
`execute` (see `/project-tracker:autonomous-project-management status`).

## Budget

- **Tasks per run:** 1
- **Run limit:** 30 minutes
- **Runs per day:** 3

## Allowed agents

- researcher
- writer
- builder
- reviewer
- tracker-keeper

## Checks

Commands the run and its agents may execute. List only what the project
really needs — nothing else runs. (The tracker report and validator are
always allowed.) Add one `- command` bullet per check when setup asks.

<!-- Example: - python3 -m unittest discover -s tests -->

## Write scope

Folders the agents may create or change. `PROGRESS.md` and `work-logs/` are
the orchestrator's own and are never in this list.

- research/
- production/
- review/

## Owner-gated — never done autonomously

A task that needs any of these becomes a blocker with an owner:

- commit, push, merge, deploy or publish
- send email or messages, post anywhere public
- spend money, change an account, accept terms
- change `VISION.md`, `AUTONOMY.md` or `planning/decisions.md`

Add project-specific gates here.

## Task rules

- **Follow-up tasks:** append as `[ ]` to the current phase, up to three per run, with a log entry.
- **New phases:** propose only — write the proposal to `review/` and never start one.
