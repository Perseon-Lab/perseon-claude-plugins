# Project Template

Standard scaffold for new deliverable-oriented projects, bundled with the project-tracker app (this repository). It applies the tracker protocol — one `PROGRESS.md` per project, updated while working — at a deliberately light weight: structure and discipline without ceremony.

## What's here

- `scaffold/` — the project skeleton, including the owner's `VISION.md` end-goal file. Copy this whole folder as the new project root.
- `optional-modules/` — copy individual files in only when the project needs them:
  - `sanitisation-ledger.md` → `planning/` — required as soon as any output is public-bound.
  - `PROJECT-STATUS.md` → project root — required when the project ships releases that must be distinguished from candidate work.

## Starting a new project

Preferred — let the app build it. This copies `scaffold/`, fills `{{CREATED_DATE}}` and every value you pass, and reports the placeholders still open:

```bash
python3 serve.py --new-project <new-slug> \
  --into <target-root> \
  --name "New Project Name" --owner <owner> \
  --mission "One sentence of mission." --kanban <task-id> \
  --vision "What finished looks like, in one sentence."
```

`--into` defaults to your saved projects folder (`python3 serve.py --set-default-root DIR` sets it once). Manual fallback (from the app repo root; escape any `/` in replacement text):

```bash
cp -r template/scaffold <target-root>/<new-slug>
cd <target-root>/<new-slug>
grep -rl '{{' . | xargs sed -i \
  -e 's/{{PROJECT_NAME}}/New Project Name/g' \
  -e 's/{{OWNER}}/<owner>/g' \
  -e 's/{{CREATED_DATE}}/YYYY-MM-DD/g' \
  -e 's/{{ONE_LINE_MISSION}}/One sentence of mission./g' \
  -e 's/{{KANBAN_ID}}/<kanban-task-id>/g' \
  -e 's/{{VISION}}/What finished looks like, in one sentence./g'
```

Then:

1. Write the real mission into `AGENTS.md` and `README.md`.
2. Write the End goal in `VISION.md` — what finished looks like; `--vision` seeds it when passed.
3. Open a task for Phase 1 in your cross-project board and put its id in `PROGRESS.md`.
4. Replace the placeholder tasks in `PROGRESS.md` Phase 1 with the real opening task set, stated so "done" is checkable; log the instantiation in the change log.
5. Copy optional modules in if needed, then list them in `AGENTS.md` (Read-first + scaffold map).
6. If you keep a project registry (e.g. a `projects/README.md`), add the project to it.

## Conventions the template assumes

- **Plain markdown, no frontmatter** — files carry their metadata in the H1, the tracker and the change log. Add YAML fields only when a machine consumer (QMD index, report generator) actually reads them.
- **Full tracker discipline** — every `[x]` names its verification evidence; the change log is kept current; blockers get an owner. Your cross-project board is the system of record; `PROGRESS.md` is the project's working detail layer and must not contradict it.
- **Uniform tracker shape** — same `PROGRESS.md` structure in every project: protocol header, phase sections, blockers, change log. The tracker app (this repository) parses this shape to render live progress views.
- **Empty scaffold folders carry `.gitkeep`** so the structure survives git.
- No git commit or push without the owner's explicit direction; commit never implies push.
