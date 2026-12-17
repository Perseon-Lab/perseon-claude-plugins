# {{PROJECT_NAME}} — Agent Operating Guide

> **Owner:** {{OWNER}}
> **Created:** {{CREATED_DATE}} · **Last verified:** {{CREATED_DATE}} (scaffold opened)
> **Review trigger:** scope change, phase change, {{OWNER}} decision on any open question

## Mission

{{ONE_LINE_MISSION}}

## Read first

1. `VISION.md` — the owner's end goal and what finished looks like; keep work pointed at it
2. `README.md` — status, folder map, boundaries
3. `PROGRESS.md` — the live tracker; read before working, update while working
4. `planning/decisions.md` — the decision register: open questions and resolutions
5. <Add project-specific sources here in priority order.>

## Scaffold map

| Path | Contents |
|---|---|
| [VISION.md](VISION.md) | The owner's end goal: what finished looks like, success measures, out of scope |
| [README.md](README.md) | Status, folder map, boundaries |
| [PROGRESS.md](PROGRESS.md) | Single live task tracker — read before working, update while working |
| [planning/](planning/) | Scope, milestones, outline, decision records (`planning/decisions.md`) |
| [research/](research/) | Dated research notes; `research/evidence/` holds captured sources and citations |
| [production/](production/) | Build and design work |
| [production/exports/](production/exports/) | Rendered deliverables land here — never working-source files |
| [review/](review/) | Independent QA and audit evidence |
| [work-logs/](work-logs/) | Dated logs of work completed by any agent |

## Optional modules

Copy in from the app's bundled `template/optional-modules/` only when this project needs them, then list each here and in Read-first:

- `planning/sanitisation-ledger.md` — required as soon as any output is public-bound: the never-appear list, the explicitly-kept list, open questions, and the law that every public-bound file is written as if it publishes tomorrow.
- `PROJECT-STATUS.md` — required when the project ships releases that must be distinguished from candidate work: the status narrative lives there, work items stay in `PROGRESS.md`, and the two must never disagree.

## Core Guidelines

- **Plain markdown** — no mandatory YAML frontmatter; add metadata fields only when a machine consumer (a search index, a report generator) actually reads them

- **Local first** — check `planning/`, `research/`, `production/` before external searches
- **Write findings down** — research that only supports this project is saved in `research/`; shared research belongs in the team's shared research home
- **Cite sources** — no claim without a path, link or reference; dated where it matters
- **Don't overwrite** — append or create new files; don't silently clobber existing work
- **Scratch work is disposable** — task scratch belongs in a scratch folder outside this project, never inside it
- **Stay on task** — only touch files relevant to the current work

## Tracker Protocol (mandatory)

`PROGRESS.md` is the single live task tracker, for agents and humans. Keeping it current is part of the work, not admin afterwards.

1. **Read before working.** If a task you are about to do is already listed, work it there; if not, add it first.
2. **Update while working, at every checkpoint:** starting a task → `[~]` with your name and the date; discovering new work, a risk or a blocker → add a line immediately with an owner, do not hold it; finishing → `[x]` only when verification evidence exists and is named (file path, check output, audit record); blocked or awaiting a decision → `[-]` with the decision owner named.
3. **Plain language.** {{OWNER}} reads this tracker directly. Blockers open with one plain sentence — what is actually stuck and who can unblock it — followed by a `Details:` tail carrying the technical references (task ids, ledger sections, file paths). Tasks and change-log entries lead with the outcome, not the mechanism.
4. **Every change is dated and attributed** in the tracker's change log, in the canonical entry format: `- YYYY-MM-DD HH:MM <name> (<role>) - <what was done>` (the tracker app sorts timed entries by time within a day and shows the stamp in its rail).
5. **One tracker.** No side lists, no per-agent TODO files, no chat-only task promises. Your cross-project board is the system of record; this file is the project's working detail layer and must not contradict it.
6. **Status docs stay honest.** If `PROJECT-STATUS.md` (when present) and the tracker ever disagree, fix both in the same change.

## Boundaries

- No git commit or push, no purchasing, no publishing, nothing leaves the workspace without {{OWNER}}'s explicit approval; commit never implies push or any outward action.
- No external changes (sending, publishing, deploying, deleting) without explicit scope.
- Personal data stays in the owner's private workspace, never inside this project.

## Approval gates

1. **{{OWNER}}:** final content, commercial and publication decisions.
2. **Research:** every external claim carries a dated source before the related work is marked ready.
3. **Review:** independent QA before a deliverable is marked final.

Keep the gates this project needs and delete the rest; the owner gate is never optional.
