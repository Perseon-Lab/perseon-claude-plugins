# Project Tracker — instructions for coding agents

This file is for every coding agent working in this repository. `CLAUDE.md`
only imports it, so there is one source.

It has two parts, for two different jobs:

- **Part 1, "Set me up"**: the user cloned this repository and wants it
  running. Do it for them.
- **Part 2, "Contributing"**: you are changing this repository's code or docs.

If the user says "set me up", "get this running" or "open my dashboard", you
are in Part 1 and do not need Part 2 for that.

---

# Part 1: "Set me up" (the user wants to run it)

The app needs Python 3.9+ and nothing else — no account, no database, no
build step. Run things for the user; never hand a beginner a bare command
without one plain sentence saying what it does.

1. **Find the folder.** If the current folder is this repository (it contains
   `serve.py` and `template/`), use it. Otherwise clone it where the user
   keeps their projects.
2. **Check Python**: `python3 --version` (3.9 or newer). `pdftoppm` is
   optional (PDF thumbnails only) — mention it only if the user cares about
   pdf previews.
3. **Ask where their projects live** — an existing folder of `PROGRESS.md`
   projects, or where they want one. Then run
   `python3 serve.py --set-default-root <that folder>` and say in one
   sentence that this is remembered for every future start. Skip the question
   only if the user already said to use the demo: `python3 serve.py --root
   demo` serves three fictional sample projects and touches nothing of theirs.
4. **Run `python3 serve.py` in the background** and wait until the app's health endpoint at `http://127.0.0.1:4720/api/health` answers `{"ok": true, ...}` (any HTTP client works).
5. **Tell the user**: it is ready at <http://127.0.0.1:4720>; their projects
   are listed, and they can ask you to update trackers, scaffold new projects
   (`python3 serve.py --new-project <slug>`) or check tracker hygiene
   (`python3 serve.py --validate <folder>`) any time.

If the port is taken, `serve.py` fails to bind: report the port and offer
`--port`. Never delete the user settings registry (normally
`~/.config/project-tracker/roots.json` on Linux) to "start clean" without
asking — it holds the user's saved projects folder and linked folders.

---

# Part 2: Contributing

## The map

```text
serve.py            # everything: HTTP server, parser, protocol lint, scaffold, registry
static/             # vanilla JS/CSS dashboard (no build step; inline SVG icons)
tests/              # stdlib unittests: parse contract, registry, scaffold, lint
template/           # the project scaffold (--new-project copies template/scaffold/, incl. VISION.md)
demo/               # three fictional projects behind --root demo; must pass --validate
docs/               # GUIDE, REFERENCE, TRACKER-FORMAT, SCAFFOLDING, PLUGIN, AUTONOMY, ALWAYS-ON
deploy/             # always-on artifacts: systemd unit, digest-pinned Dockerfile, compose
skills/                  # bundled Claude Code skills — project-tracking-protocol (process) +
                         # project-tracker-operations (app ops), sanitised public variants;
                         # task-handoff (agent contract) + 9 slash commands (status, next, …,
                         # autonomous-project-management with its AUTONOMY.md config template)
agents/                  # five plugin subagents (researcher, writer, builder, reviewer,
                         # tracker-keeper); project memory, never edit PROGRESS.md themselves
.claude/            # repo-local exposure only (never shipped): .claude/skills/ and
                    # .claude/agents/ symlink EVERY bundled skill and agent so sessions
                    # opened in a checkout auto-load them
.claude-plugin/     # plugin manifest and the listing icon
planning/           # sanitisation ledger — the only place internal specifics may live
screenshots/        # webp captures of demo data only; see its README
```

`CLAUDE.md` imports this file. `README.md` is the buyer-facing front page.

## Golden rules

1. **Zero dependencies.** Python stdlib server, vanilla JS, inline SVG icons.
   No npm, no build step, no frameworks.
2. **Tracker data is read-only.** `PROGRESS.md` and every other project file
   are never written over HTTP except the two owner documents: `VISION.md`
   and `AUTONOMY.md`, through `POST /api/projects/<slug>/docs/<kind>` only
   (fixed file names, tracked project folder, regular file, atomic write,
   size cap, cross-origin refused). The only other writable HTTP surface is
   the folder registry (`POST /api/roots/add|remove` → user settings).
   `--new-project`, `--set-default-root` and `--validate` are CLI-only —
   never add another HTTP endpoint that writes trackers, projects or settings.
3. **Parse live, never cache counts.** The app's whole point is that the
   dashboard is exactly what the files say right now.
4. **Display copy uses plain words** ("in progress", never "wip" — see `LABEL`
   in `static/app.js`). Protocol marks (`[ ] [~] [x] [-]`) stay as data keys.
5. **A change is not landed until the listener restarted and the browser shows
   it.** The running process serves stale code, and JS errors fail silently.
6. **Write as if it publishes tomorrow.** `planning/sanitisation-ledger.md`
   holds the never-appear list; sweep every new or edited public-bound file
   against it. The ledger itself is the only sanctioned home for internal
   specifics and is excluded from any release export.

## Commands

```bash
python3 -m py_compile serve.py
python3 -m unittest discover -s tests -v    # parser, registry, scaffold, lint and plugin contract
node --check static/app.js                  # when the frontend changed
python3 serve.py --validate demo            # protocol lint; CI gates on this
claude plugin validate .                    # authoritative plugin check; passes with the known root-CLAUDE.md warning
```

CI (`.github/workflows/`): `ci.yml` (Python 3.9–3.13 matrix + node + demo lint), `plugin.yml` (`claude plugin validate` headless on a runner), `docs.yml` (lychee link check; Perseon-Lab GitHub URLs excluded until the mirror is public), `release.yml` (`v*` tags → tests, demo lint, plugin zip, GitHub release).

Serve locally with `python3 serve.py`; restart by killing the listener and
starting again. Verify a served change through the real path: probe the
address the server actually binds, and cross-check `GET /api/projects` counts
against an independent grep of the tracker files on disk.

## Change classes and what they require

- **Parser (`parse_tracker`)** — the load-bearing contract. Both change-log
  formats (table rows and dated bullets, optional HH:MM) must keep parsing;
  add tests for both, run the suite, and re-read `docs/TRACKER-FORMAT.md` —
  if the contract changed, the docs and the bundled skill's parse-contract
  section change in the same commit.
- **Registry / roots** — persistence is part of the feature: restart and
  recount projects before and after; `test_default_root.py` covers the file
  shape.
- **Frontend** — `node --check static/app.js`, then assert the change with
  computed styles in a real browser, not screenshots alone. Reuse existing
  design tokens; icon-only buttons carry titles and aria-labels.
- **Template or scaffold** — the scaffolded tracker must still parse and
  validate clean (`test_scaffold.py` covers this); placeholders are a fixed
  set — now including `{{VISION}}` for the scaffold's `VISION.md` —
  coordinate any change with `docs/SCAFFOLDING.md`.
- **Docs and README** — behavior changes update `docs/` and `README.md` in the
  same commit. Sweep new prose against the sanitisation ledger.

## Gates

- No `git commit` without the owner's explicit direction; commit never implies
  push or any outward action.
- Making the repository public or listing the plugin on a marketplace is a
  separate, explicit decision — see `planning/sanitisation-ledger.md` for the
  open questions that gate it.
- The bundled skills (`skills/project-tracking-protocol/` and
  `skills/project-tracker-operations/`) are the sanitised public
  variants of internal canonical skills. Refresh them deliberately by hand,
  never by blind copy, and keep them consistent with `docs/`.
