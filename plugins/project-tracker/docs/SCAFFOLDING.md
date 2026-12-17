# Scaffolding

New projects come from the bundled template, so every tracker starts with the
same shape and the dashboard always has something honest to render. The
template lives in `template/` — see [template/README.md](../template/README.md)
for its own tour.

## What the template gives you

```text
template/
├── README.md              # how to use the template
├── scaffold/              # copied as the new project root
│   ├── AGENTS.md          # agent operating guide (mission, boundaries, tracker protocol)
│   ├── VISION.md          # the owner's end goal — what finished looks like
│   ├── README.md          # status header — the app reads Owner/Stage from it
│   ├── PROGRESS.md        # the live tracker, protocol header included
│   ├── planning/decisions.md
│   ├── work-logs/
│   ├── production/exports/
│   ├── research/evidence/
│   └── review/
└── optional-modules/
    ├── PROJECT-STATUS.md  # add when the project ships releases
    └── sanitisation-ledger.md  # add when any output is public-bound
```

## The fast way: `--new-project`

```bash
python3 serve.py --new-project my-next-thing \
  --name "My Next Thing" --owner "A. Rivera" \
  --mission "One sentence of mission." --kanban TASK-123 \
  --vision "What finished looks like, in one sentence."
```

- Copies `template/scaffold/` into the target root. Default target: your saved
  projects folder (set once with `--set-default-root`); override with
  `--into DIR`, which is created if missing.
- Fills `{{CREATED_DATE}}` with today's date always, plus every slot you
  passed a value for. Slots left without a value stay as visible
  `{{PLACEHOLDER}}` markers; the command prints which are still open.
- Exits without serving.

## The manual way

Copy `template/scaffold/` yourself and fill the six placeholders with your
editor or a `sed` pass (the template README shows the exact command). Same
result; the app just does the copy and the date for you.

## Placeholders

| Slot | Filled by | Default when omitted |
|---|---|---|
| `{{PROJECT_NAME}}` | `--name` | the slug |
| `{{OWNER}}` | `--owner` | stays a marker |
| `{{CREATED_DATE}}` | always today | — |
| `{{ONE_LINE_MISSION}}` | `--mission` | stays a marker |
| `{{KANBAN_ID}}` | `--kanban` | stays a marker |
| `{{VISION}}` | `--vision` | stays a marker |

`{{VISION}}` fills the End goal line of the scaffold's `VISION.md`; the owner
writes the rest of that file.

## After scaffolding

1. Write the real mission into `AGENTS.md` and `README.md`.
2. Write the End goal in `VISION.md` — what finished looks like. `--vision`
   seeds it; the owner finishes the rest.
3. Open a task for Phase 1 on your board and put its id in `PROGRESS.md`.
4. Replace the placeholder tasks with the real opening task set, stated so
   "done" is checkable; log the instantiation in the change log.
5. Copy optional modules in if the project needs them, then list them in
   `AGENTS.md`.
6. Run `python3 serve.py --validate <folder>` — a fresh scaffold passes clean.
   A missing or unfinished `VISION.md` is reported as an info line, never a
   failure.
