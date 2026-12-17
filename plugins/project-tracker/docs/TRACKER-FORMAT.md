# The tracker format

A project is any folder containing a `PROGRESS.md`. The parser reads plain
markdown — no YAML frontmatter, no lock-in — and one broken tracker surfaces
as an error card without sinking the rest of the list. This page is the full
format; everything on it is enforced by `python3 serve.py --validate`.

## Anatomy

```markdown
# Project Name — Progress Tracker        ← the title the app shows

## Phase 1 — a named phase               ← sections group tasks

- [ ] A task that is open
- [~] A task in progress — A. Rivera, 2026-12-08
- [x] A done task — verified: tests pass, see tests/test_tracker.py
- [-] A blocked task — decision owner: A. Rivera.

### Blockers                             ← "Blockers" / "Open questions"
                                         ← headings surface as blockers
- [-] Waiting on brand assets — decision owner: A. Rivera.

## Change log

| Date | Who | Change |
|---|---|---|
| 2026-12-08 16:19 | A. Rivera | Case study copy outline complete. |

- 2026-12-06 J. Doe: jobs-to-be-done writeup shared for review.
```

## Task states

| Mark | Meaning | Rule the validator enforces |
|---|---|---|
| `[ ]` | open | — |
| `[~]` | in progress | carries a start date and who started it |
| `[x]` | done | carries named verification evidence — a file path, a check that ran, a record someone can open ("verified: tests pass", "run log archived") |
| `[-]` | blocked / awaiting a decision | names the decision owner |

Tasks under a `Blockers` or `Open questions` heading are surfaced as blockers;
otherwise `[~]`/`[-]` tasks anywhere count as their state.

## Owner, stage and status date

The project card reads **`**Owner:**`** and **`**Stage:**`** bold-label lines
from the project `README.md`, and the status date from a `PROJECT-STATUS.md`
file when one exists. Roll the stage label forward at every phase close — the
dashboard shows exactly what the files say, including a stale label.

## The change log

Two formats parse, and both may appear in one file:

- **Canonical (new entries):** `- YYYY-MM-DD HH:MM Name (role) - what changed`.
  The time sorts entries within a day; the rail shows the stamp.
- **Table rows** inside a `Change log` section: `| date | who | change |`, with
  an optional `HH:MM` in the date cell.
- **Legacy date-only bullets** (`- YYYY-MM-DD Who: what`) still parse — the
  validator notes them as info, never fails them. New entries carry the time.
- **Two-line form:** a bare `YYYY-MM-DD HH:MM` stamp line hands its time to the
  `Name (role) - change` line under it.

The detail page shows the full log newest first; the sidebar summary shows the
last three rows, so stale rows literally vanish from the summary — log as you
work, not afterwards.

## Decisions and artifacts

- `planning/decisions.md` tables (`Open questions` / `Resolutions`) render as
  the project's decision register.
- Output files (up to 24, newest first) are listed from `production/`,
  `exports/`, `manuscript/` and the project root: html, pdf, images, csv and
  office documents. Previews are sandboxed; see README §Artifacts.

## Validation

```bash
python3 serve.py --validate path/to/PROGRESS.md   # or a folder of projects
```

Exit codes: `0` clean or info notes only; `1` at least one error or warning;
usage errors (missing path) also exit non-zero.

| Severity | Code | Meaning |
|---|---|---|
| error | `parse-failed` | the file does not parse |
| warn | `frontmatter` | YAML frontmatter — convention withdrawn; plain markdown only |
| warn | `no-title` | no `# Title` heading; the app falls back to the folder name |
| warn | `done-no-evidence` | `[x]` without named verification evidence |
| warn | `wip-no-date` | `[~]` without a start date |
| warn | `blocked-no-owner` | `[-]` without a decision owner |
| warn | `entry-no-split` | changelog entry with no ` - ` or `: ` who/change split |
| warn | `row-too-short` | table row that is not `\| date \| who \| change \|` |
| warn | `no-tasks` | no tasks at all |
| info | `legacy-no-time` | date-only entry (parses; new entries carry HH:MM) |
| info | `no-changelog` | no change-log entries found |
| info | `vision-missing` | the project has no `VISION.md` (the owner's end goal) |
| info | `vision-unfilled` | `VISION.md` exists but its End goal is still a template placeholder |

The shipped demo trackers pass, and CI runs `--validate demo` on every push —
the demo projects always model the current protocol.
