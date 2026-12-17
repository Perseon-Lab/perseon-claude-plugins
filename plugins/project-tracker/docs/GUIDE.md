# Guide

How Project Tracker fits into a working day, from first run to daily use. For
the complete flag and HTTP reference see [REFERENCE.md](REFERENCE.md); for the
tracker file format and its rules see [TRACKER-FORMAT.md](TRACKER-FORMAT.md);
for starting new projects see [SCAFFOLDING.md](SCAFFOLDING.md).

## The one idea

Progress lives in a plain `PROGRESS.md` file inside each project folder — a
file you and your team can read, edit and version with nothing new to learn.
Project Tracker parses those files live from disk on every request and renders
them as a fast web dashboard. There is no database, no sync, no import step
and no build. When you save the file, the dashboard already shows it.

The files stay yours. The app reads every tracker live and edits nothing but the
two owner documents — `VISION.md` and `AUTONOMY.md` — when you ask it to.

## First run

Requirements: Python 3.9+, nothing else.

Get the source by [cloning the repository](https://github.com/Perseon-Lab/project-tracker) from GitHub, then from the folder you cloned:

```bash
python3 serve.py --set-default-root ~/my-projects   # where your projects live (asked once)
python3 serve.py                                     # serves it at http://127.0.0.1:4720
```

`--set-default-root` accepts an existing folder or creates one, saves it in your
user settings (`~/.config/project-tracker/roots.json` on Linux), and exits.
Every later start scans it. Take
the guided tour first if you like: `python3 serve.py --root demo` serves three
fictional sample projects and touches nothing of yours.

## Reading the dashboard

- **Sidebar** — every tracked project, a search box, and the **+** button that
  links any absolute folder path into the scan permanently.
- **Project cards** — title, owner, stage, task counts by state, open
  blockers, and the most recent change-log date.
- **Project detail** — the tracker itself: task sections with their state
  marks, a blockers rail, the change log newest-first (the sidebar summary
  shows the last three rows; the detail page shows everything), the decision
  register from `planning/decisions.md`, and an artifacts gallery of output
  files from the project's `production/`, `exports/`, `manuscript/` folders
  and project root.
- **Document buttons** — in the project header, an eye icon opens `VISION.md`
  and a sliders icon opens `AUTONOMY.md`. Read either one in a formatted view
  and press **Edit** to change it in place (Save writes the same file the
  dashboard and autonomy runs read). A project without the file offers
  **Create from template**.
- Dark theme by default with a light toggle; both panels collapse. Choices
  persist in your browser's local storage.

## The daily loop

1. Do the work; update `PROGRESS.md` while you go — task states, a change-log
   line when a task opens and when it completes. The full protocol, including
   what counts as done, is in [TRACKER-FORMAT.md](TRACKER-FORMAT.md).
2. Save the file. There is no refresh step, no import, no sync.
3. Keep yourself honest:

   ```bash
   python3 serve.py --validate ~/my-projects
   ```

   It lints evidence on done tasks, dates on in-progress tasks, owners on
   blocked tasks and change-log shapes, and exits non-zero when something
   needs fixing — safe to wire into CI or an editor hook.

## Starting new projects

```bash
python3 serve.py --new-project my-next-thing --name "My Next Thing" --owner "A. Rivera" \
  --vision "What finished looks like, in one sentence."
```

builds a folder from the bundled `template/scaffold/` into your saved projects
root, fills the placeholders you pass plus today's date, and tells you which
placeholders are still open. The scaffold includes `VISION.md`, the owner's
end goal — `--vision` seeds its End goal line. Details in
[SCAFFOLDING.md](SCAFFOLDING.md).

## Sharing beyond your machine

```bash
python3 serve.py --host 0.0.0.0
```

serves your tailnet, VPN or LAN. There is no authentication — read
[SECURITY.md](../SECURITY.md) first and only bind to networks where every
device is trusted. A loopback bind (the default) answers only pages opened
locally.

## Where data lives

- Trackers: your project folders, any layout, owned by whoever edits them.
- `roots.json` in your user settings (`~/.config/project-tracker/roots.json`
  on Linux): only the folder registry — the saved default projects folder and
  folders linked in the UI. A legacy file beside `serve.py` migrates once, is
  retained, and never replaces existing user settings.
- Nothing else. No cache, no database, no state outside that one file.
