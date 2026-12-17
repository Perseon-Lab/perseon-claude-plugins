#!/usr/bin/env python3
"""Project tracker app.

THE way to view project progress: parses every project's PROGRESS.md
(the bundled tracker protocol, [ ] / [~] / [x] / [-]) live
from disk and serves a small web app for browsing projects, tasks,
blockers, change logs and decision registers.

    python3 serve.py [--host 127.0.0.1] [--port 4720] [--root DIR]... [--add DIR]...
    python3 serve.py --set-default-root DIR
    python3 serve.py --validate PATH
    python3 serve.py --new-project SLUG [--into DIR] [--name N] [--owner W]
                     [--mission T] [--kanban ID]

Scan set: your projects folder — saved once with --set-default-root
(persisted in your user settings; fallback: the sibling projects/ folder) — plus
folders linked in the app (the same registry; the UI writes only this
registry) and --add folders. --root DIR (repeatable) serves exactly the
given roots for this session — no saved default, no linked folders — e.g.
for a demo or CI run. Bound to a loopback host the server answers only
local pages; bind to your tailnet/VPN address to reach it remotely.
Stdlib only.

Scaffold: --new-project builds a new project folder from the bundled
template/scaffold/, filling the placeholders passed on the command line
plus today's date, then exits without serving.

Validate: --validate lints one PROGRESS.md, or every tracker in a folder,
against the tracker protocol — named evidence on [x], name + date on [~],
a decision owner on [-], change-log shapes. Errors and warnings exit
non-zero so CI and hooks can gate on it; info notes never fail.
 """
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

APP_DIR = Path(__file__).resolve().parent
BASE_DIR = APP_DIR.parents[2]
STATIC_DIR = APP_DIR / "static"
DEFAULT_ROOT = BASE_DIR / "projects"   # fallback scan root: the sibling projects/ folder
TEMPLATE_DIR = APP_DIR / "template"   # the bundled project template (see template/README.md)
SCAFFOLD_DIR = TEMPLATE_DIR / "scaffold"
AUTONOMY_TEMPLATE = APP_DIR / "skills" / "autonomous-project-management" / "assets" / "AUTONOMY.md"
DOC_KINDS = {"vision": "VISION.md", "autonomy": "AUTONOMY.md"}
MAX_DOC_BYTES = 200_000            # cap on an owner-editable doc read or save
SKIP_DIRS = {".git", "_template", "_archived", "_backup", "public", "node_modules"}

CLI_ROOTS: list[Path] = []          # from --add, session-only
ROOT_OVERRIDE: list[Path] = []      # from --root, session-only
SAVED_ROOTS: list[Path] = []        # linked from the UI, persisted in user settings
SAVED_DEFAULT_ROOT: Path | None = None  # the saved projects folder (settings "default_root")


def user_settings_file() -> Path:
    """Return the platform's durable per-user location for app settings."""
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    elif os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "project-tracker" / "roots.json"


CONFIG_FILE = user_settings_file()
LEGACY_CONFIG_FILE = APP_DIR / "roots.json"
LOCAL_ONLY = True

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
TASK_RE = re.compile(r"^\s*-\s*\[( |x|~|-)\]\s*(.*)$")
H1_RE = re.compile(r"^#\s+(.+?)\s*$")
H_SECTION_RE = re.compile(r"^#{2,3}\s+(.+?)\s*$")
CHANGELOG_BULLET_RE = re.compile(r"^\s*-\s+(\d{4}-\d{2}-\d{2})(?:[T ]+(\d{1,2}):(\d{2}))?\s+(.*)$")
TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")
TS_ONLY_RE = re.compile(r"^\s*(\d{4}-\d{2}-\d{2})(?:[T ]+(\d{1,2}):(\d{2}))?\s*$")
NAME_DASH_RE = re.compile(r"^\s*-?\s*(.{1,60}?\([^)]{1,40}\))\s+-\s+(.+)$")


def norm_time(h: str | None, m: str | None) -> str | None:
    return None if h is None or m is None else f"{int(h):02d}:{m}"


def split_entry(rest: str) -> tuple[str, str]:
    """Split 'Name (role) - change' or 'Name: change' at whichever separator comes first."""
    ci, di = rest.find(": "), rest.find(" - ")
    if ci != -1 and (di == -1 or ci < di):
        return rest[:ci].strip(), rest[ci + 2:].strip()
    if di != -1:
        return rest[:di].strip(), rest[di + 3:].strip()
    return rest.strip(), rest.strip()
ROW_RE = re.compile(r"^\s*\|(.+)\|\s*$")
SEP_ROW_RE = re.compile(r"^[-:\s|]*$")
STATE_NAME = {"x": "done", "~": "wip", " ": "open", "-": "blocked"}
MAX_LOG_ROWS = 3

TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
         ".svg": "image/svg+xml", ".png": "image/png"}

# Project artifacts: previewable outputs (html/pdf/images) plus download-only office files.
ARTIFACT_TYPES = {".html": "text/html; charset=utf-8", ".htm": "text/html; charset=utf-8",
                  ".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg",
                  ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif",
                  ".svg": "image/svg+xml",
                  ".csv": "text/plain; charset=utf-8",
                  ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                  ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                  ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
                  ".ods": "application/vnd.oasis.opendocument.spreadsheet",
                  ".odt": "application/vnd.oasis.opendocument.text"}
ARTIFACT_SKIP_DIRS = {".git", "node_modules", "__pycache__"}
ARTIFACT_DEMOTED_DIRS = {"qa", "evidence", "_scratch"}
ARTIFACT_OUTPUT_DIRS = {"production", "exports", "manuscript"}
ARTIFACT_NON_OUTPUT_DIRS = {"images", "src"}
MAX_ARTIFACTS = 36


# ---------- tracker parsing (live, on every request) ----------

def clean_meta(line: str, label: str) -> str:
    idx = line.find(f"**{label}:**")
    if idx == -1:
        return ""
    text = line[idx + len(label) + 5:]
    text = text.replace("**", "").split("·")[0].strip(" >")
    # meta lines are one value, not the paragraph after it; an "X." initial does not end a sentence
    return re.split(r"(?<![A-Z])\. ", text)[0].rstrip(".").strip()


def parse_tracker(md: Path) -> dict:
    tasks: list[dict] = []
    changelog: list[dict] = []
    section = ""
    title = md.parent.name
    pending = None  # a bare "YYYY-MM-DD HH:MM" line hands its stamp to the next entry line
    for raw in md.read_text(encoding="utf-8", errors="replace").splitlines():
        h1 = H1_RE.match(raw)
        if h1:
            title = h1.group(1).strip()
            continue
        h = H_SECTION_RE.match(raw)
        if h:
            section = h.group(1).strip().lower()
            pending = None
            continue
        t = TASK_RE.match(raw)
        if t:
            tasks.append({"state": STATE_NAME[t.group(1)], "text": t.group(2).strip(), "section": section})
            continue
        t = TS_ONLY_RE.match(raw)
        if t:  # two-line form: bare stamp line, entry (with role parens) on the next line
            pending = (t.group(1), norm_time(t.group(2), t.group(3)))
            continue
        d = CHANGELOG_BULLET_RE.match(raw)
        if d:  # bullet-style log entry: "- 2026-12-09 16:42 Name (role) - what changed"
            who, change = split_entry(d.group(4).strip())
            changelog.append({"date": d.group(1), "time": norm_time(d.group(2), d.group(3)),
                              "who": who, "change": change})
            pending = None
            continue
        n = NAME_DASH_RE.match(raw) if pending else None
        if n:  # second line of the two-line form: stamp line above, "Name (role) - change" here
            changelog.append({"date": pending[0], "time": pending[1],
                              "who": n.group(1).strip(), "change": n.group(2).strip()})
            pending = None
            continue
        if "change log" in section:
            r = ROW_RE.match(raw)
            if r:
                cells = [c.strip() for c in r.group(1).split("|")]
                if len(cells) >= 3 and cells[0] and cells[0].lower() != "date" and not SEP_ROW_RE.match(cells[0]):
                    date_cell, *tail = cells[0].replace("T", " ").split(" ", 1)  # "2026-12-09 16:42" supported
                    tm = TIME_RE.match(tail[0].strip()) if tail else None
                    changelog.append({"date": date_cell, "time": norm_time(*tm.groups()) if tm else None,
                                      "who": cells[1], "change": cells[2]})
        if raw.strip():
            pending = None  # a bare stamp only carries to its immediately following entry line
    counts = {s: 0 for s in ("done", "wip", "open", "blocked")}
    for t in tasks:
        counts[t["state"]] += 1
    blocker_sec = [t for t in tasks if t["state"] != "done"
                   and ("blocker" in t["section"] or "open question" in t["section"])]
    if not blocker_sec:
        blocker_sec = [t for t in tasks if t["state"] == "blocked"]
    changelog.sort(key=lambda r: (r["date"], r["time"] or ""))  # oldest first, file order within a stamp...
    changelog.reverse()                      # ...then flip: newest on top, latest-appended first within the same stamp
    last_change = ""
    if changelog:
        last_change = f'{changelog[0]["date"]} {changelog[0]["time"]}' if changelog[0]["time"] else changelog[0]["date"]
    return {"title": title, "counts": counts, "tasks": tasks,
            "blockers": blocker_sec, "log": changelog[:MAX_LOG_ROWS],
            "changelog": changelog,
            "last_change": last_change}


# ---------- protocol lint (--validate) ----------

# Substrings that count as named verification evidence on a [x] line: a file path,
# a check that ran, or a record someone can open. Deliberately generous.
EVIDENCE_HINTS = (".md", ".py", ".json", ".csv", ".pdf", ".png", ".jpg", ".txt", ".html", ".sh",
                  "verified", "verification", "evidence", "test", "audit", "proof", "confirmed",
                  "screenshot", "output", "passed", "check", "log", "commit", "curl", "build",
                  "lint", "unit", "review", "diff", "report", "record")
DATE_LINT_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def lint_tracker(md: Path) -> list[dict]:
    """Lint one PROGRESS.md against the tracker protocol. Parse-contract failures
    are errors, protocol violations are warnings, legal-but-legacy shapes are info."""
    findings: list[dict] = []

    def add(sev: str, line_no: int, code: str, msg: str) -> None:
        findings.append({"severity": sev, "line": line_no, "code": code, "message": msg})

    try:
        parsed = parse_tracker(md)
    except Exception as err:
        add("error", 0, "parse-failed", f"tracker does not parse: {err}")
        return findings

    lines = md.read_text(encoding="utf-8", errors="replace").splitlines()
    if lines and lines[0].strip() == "---":
        add("warn", 1, "frontmatter", "YAML frontmatter — convention withdrawn; the parser reads plain markdown")
    if not any(H1_RE.match(raw) for raw in lines):
        add("warn", 0, "no-title", "no '# Title' heading; the app falls back to the folder name")

    section = ""
    for no, raw in enumerate(lines, 1):
        h = H_SECTION_RE.match(raw)
        if h:
            section = h.group(1).strip().lower()
            continue
        t = TASK_RE.match(raw)
        if t:
            mark, low = t.group(1), raw.lower()
            if mark == "x" and not any(hint in low for hint in EVIDENCE_HINTS):
                add("warn", no, "done-no-evidence", f"[x] without named verification evidence: {t.group(2).strip()[:60]}")
            elif mark == "~" and not DATE_LINT_RE.search(raw):
                add("warn", no, "wip-no-date", f"[~] without a start date (protocol: name + date): {t.group(2).strip()[:60]}")
            elif mark == "-" and "owner" not in low:
                add("warn", no, "blocked-no-owner", f"[-] without a decision owner named: {t.group(2).strip()[:60]}")
            continue
        d = CHANGELOG_BULLET_RE.match(raw)
        if d:
            if d.group(2) is None:
                add("info", no, "legacy-no-time",
                    "date-only entry parses, but new entries carry HH:MM (canonical: - YYYY-MM-DD HH:MM Name (role) - what)")
            rest = d.group(4).strip()
            if ": " not in rest and " - " not in rest:
                add("warn", no, "entry-no-split", "entry has no who/change split (use ' - ' or ': '); the app would show who and change as the same text")
            continue
        if "change log" in section:
            r = ROW_RE.match(raw)
            if r:
                cells = [c.strip() for c in r.group(1).split("|")]
                if cells and cells[0] and cells[0].lower() != "date" and not SEP_ROW_RE.match(cells[0]) and len(cells) < 3:
                    add("warn", no, "row-too-short", "change-log table row needs | date | who | change |")

    if not parsed["tasks"]:
        add("warn", 0, "no-tasks", "no tasks found; an empty task set cannot show progress")
    if not parsed["changelog"]:
        add("info", 0, "no-changelog", "no change-log entries found")
    state = vision_state(md.parent)
    if state == "missing":
        add("info", 0, "vision-missing",
            "no VISION.md — add the project's end goal so owners and autonomous runs can check the work against it")
    elif state == "unfilled":
        add("info", 0, "vision-unfilled",
            "VISION.md has no finished End goal yet — fill it before relying on autonomy (runs stay report-only until then)")
    return findings


def parse_readme(readme: Path) -> dict:
    meta = {"owner": "", "stage": ""}
    if not readme.exists():
        return meta
    for raw in readme.read_text(encoding="utf-8", errors="replace").splitlines():
        if not meta["owner"] and "**Owner:**" in raw:
            meta["owner"] = clean_meta(raw, "Owner")
        if not meta["stage"] and "**Stage:**" in raw:
            meta["stage"] = clean_meta(raw, "Stage")
    return meta


def status_date(folder: Path) -> str:
    ps = folder / "PROJECT-STATUS.md"
    if not ps.exists():
        return ""
    for raw in ps.read_text(encoding="utf-8", errors="replace").splitlines():
        if "**Status date:**" in raw:
            return clean_meta(raw, "Status date")
    return ""


def artifact_rank(rel: Path) -> int:
    """Rank true deliverables before support files, then QA evidence.

    A QA/evidence/scratch directory can appear anywhere below an output folder,
    so the entire relative path is inspected rather than its first segment.
    Renderer source files are support material, not a published output.
    """
    directories = rel.parts[:-1]
    in_review_or_research = bool(directories and directories[0] in {"review", "research"})
    if any(part in ARTIFACT_DEMOTED_DIRS for part in directories):
        return 1 if in_review_or_research else 3
    if in_review_or_research:
        return 1
    if not directories or (directories[0] in ARTIFACT_OUTPUT_DIRS
                           and not any(part in ARTIFACT_NON_OUTPUT_DIRS for part in directories)):
        return 0
    return 2


def list_artifacts(folder: Path) -> list[dict]:
    out: list[dict] = []
    for path in folder.rglob("*"):
        rel = path.relative_to(folder)
        if any(part in ARTIFACT_SKIP_DIRS or part.startswith(".") for part in rel.parts[:-1]):
            continue
        if not path.is_file() or path.suffix.lower() not in ARTIFACT_TYPES:
            continue
        try:
            st = path.stat()
        except OSError:
            continue
        out.append({"path": str(rel), "abs": str(path), "bytes": st.st_size,
                    "mtime": st.st_mtime, "rank": artifact_rank(rel)})
    # Keep newest-first ordering within each display group.
    out.sort(key=lambda a: (a["rank"], -a["mtime"]))
    return [{k: a[k] for k in ("path", "abs", "bytes")} for a in out[:MAX_ARTIFACTS]]


def default_scan_root() -> Path:
    """The saved projects folder (user settings) or fallback sibling projects/ root."""
    return SAVED_DEFAULT_ROOT or DEFAULT_ROOT


def scan_roots() -> list[Path]:
    if ROOT_OVERRIDE:  # --root serves exactly these roots for this session (demo/CI isolation)
        return ROOT_OVERRIDE + CLI_ROOTS
    return [default_scan_root()] + SAVED_ROOTS + CLI_ROOTS


def collect_roots(roots: list[Path]) -> list[Path]:
    trackers: list[Path] = []
    for root in roots:
        if (root / "PROGRESS.md").exists():
            trackers.append(root / "PROGRESS.md")
            continue
        if not root.is_dir():
            print(f"warning: {root} is not a folder with a PROGRESS.md; skipped", file=sys.stderr)
            continue
        for child in sorted(root.iterdir()):
            if child.is_dir() and child.name not in SKIP_DIRS and (child / "PROGRESS.md").exists():
                trackers.append(child / "PROGRESS.md")
    return trackers


# ---------- folder registry (the app's only write surface) ----------

def load_saved_roots() -> None:
    global SAVED_ROOTS, SAVED_DEFAULT_ROOT

    def load(path: Path) -> tuple[list[Path], Path | None]:
        data = json.loads(path.read_text(encoding="utf-8"))
        roots = [Path(p).resolve() for p in data.get("extra_roots", [])]
        saved_default = data.get("default_root")
        return roots, Path(saved_default).resolve() if saved_default else None

    # A stable registry always wins: never replace a user's newer settings with
    # the legacy file left in a replaceable plugin checkout/cache.
    if CONFIG_FILE.exists():
        try:
            SAVED_ROOTS, SAVED_DEFAULT_ROOT = load(CONFIG_FILE)
        except Exception:
            SAVED_ROOTS = []
            SAVED_DEFAULT_ROOT = None
        return
    try:
        SAVED_ROOTS, SAVED_DEFAULT_ROOT = load(LEGACY_CONFIG_FILE)
    except Exception:
        SAVED_ROOTS = []
        SAVED_DEFAULT_ROOT = None
        return
    try:
        save_roots()  # one-way migration; retain the legacy file for safety
    except OSError:
        pass  # the current session can still use the legacy registration


def save_roots() -> None:
    state: dict = {"extra_roots": sorted(str(p) for p in SAVED_ROOTS)}
    if SAVED_DEFAULT_ROOT:
        state["default_root"] = str(SAVED_DEFAULT_ROOT)
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(state, indent=2) + "\n")


# ---------- project scaffold (template/scaffold → a new project folder) ----------

def scaffold_project(slug: str, into: Path, name: str = "", owner: str = "",
                     mission: str = "", kanban: str = "", vision: str = "") -> Path:
    """Copy template/scaffold/ into <into>/<slug> and fill the {{PLACEHOLDER}}
    slots whose values were supplied; {{CREATED_DATE}} is always today. Slots
    left without a value stay as visible markers for the opening session."""
    if not SLUG_RE.match(slug):
        raise ValueError(f"Invalid project name '{slug}': use lowercase letters, digits and hyphens.")
    if not (SCAFFOLD_DIR / "PROGRESS.md").is_file():
        raise ValueError(f"Template missing at {SCAFFOLD_DIR}")
    into.mkdir(parents=True, exist_ok=True)
    target = into / slug
    if target.exists():
        raise ValueError(f"{target} already exists; pick another name or root.")
    fills = {"{{CREATED_DATE}}": date.today().isoformat(), "{{PROJECT_NAME}}": name or slug,
             "{{OWNER}}": owner, "{{ONE_LINE_MISSION}}": mission, "{{KANBAN_ID}}": kanban,
             "{{VISION}}": vision}
    shutil.copytree(SCAFFOLD_DIR, target)
    for md in target.rglob("*.md"):
        text = md.read_text(encoding="utf-8")
        filled = text
        for marker, value in fills.items():
            if value:
                filled = filled.replace(marker, value)
        if filled != text:
            md.write_text(filled, encoding="utf-8")
    return target


def remaining_markers(folder: Path) -> list[str]:
    """{{...}} placeholders still unfilled anywhere in a scaffolded folder."""
    marks: set[str] = set()
    for md in folder.rglob("*.md"):
        marks.update(re.findall(r"\{\{[A-Z_]+\}\}", md.read_text(encoding="utf-8")))
    return sorted(marks)


PLACEHOLDER_RE = re.compile(r"\{\{[A-Z_]+\}\}")


def vision_state(folder: Path) -> str:
    """Readiness of a project's VISION.md: 'ready', 'unfilled' or 'missing'.

    Ready means the file exists, carries no {{PLACEHOLDER}} marker, and its
    'End goal' section has at least one line of real text. A template prompt
    (a line that, after any list marker, starts with '<', and continues until
    a '>') does not count."""
    path = folder / "VISION.md"
    if not path.is_file():
        return "missing"
    text = path.read_text(encoding="utf-8", errors="replace")
    if PLACEHOLDER_RE.search(text):
        return "unfilled"
    in_goal = False
    in_prompt = False
    for raw in text.splitlines():
        if raw.startswith("#"):
            in_goal = bool(re.match(r"^#{2,3}\s+end goal\b", raw.strip(), re.IGNORECASE))
            in_prompt = False
            continue
        if in_goal:
            line = re.sub(r"^(?:[-*+>]\s+)+", "", raw.strip()).strip()
            if not line:
                continue
            if in_prompt:
                in_prompt = ">" not in line
                continue
            if line.startswith("<"):
                in_prompt = ">" not in line
                continue
            return "ready"
    return "unfilled"


def project_heading(folder: Path) -> str:
    """The project's display title: the README H1 when present, else the folder name."""
    readme = folder / "README.md"
    if readme.is_file():
        for raw in readme.read_text(encoding="utf-8", errors="replace").splitlines():
            if raw.startswith("# "):
                return raw[2:].strip()
    return folder.name


def project_doc_path(folder: Path, kind: str) -> Path | None:
    """Path of an owner-editable project doc (VISION.md or AUTONOMY.md).

    The file must sit directly in the project folder as a regular file (or not
    exist yet). A symlink or a directory in its place is refused so reading or
    saving a doc can never reach outside the project folder."""
    name = DOC_KINDS.get(kind)
    if not name:
        return None
    folder = folder.resolve()
    p = folder / name
    if p.is_symlink() or (p.exists() and not p.is_file()):
        return None
    try:
        p.resolve().relative_to(folder)
    except (OSError, ValueError):
        return None
    return p


def doc_starter(folder: Path, kind: str) -> str:
    """A filled template for a doc the project does not have yet."""
    template = SCAFFOLD_DIR / "VISION.md" if kind == "vision" else AUTONOMY_TEMPLATE
    try:
        text = template.read_text(encoding="utf-8")
    except OSError:
        return ""
    fills = {
        "{{PROJECT_NAME}}": project_heading(folder),
        "{{OWNER}}": parse_readme(folder / "README.md")["owner"],
        "{{CREATED_DATE}}": date.today().isoformat(),
    }
    if kind == "autonomy":
        fills["YYYY-MM-DD"] = (date.today() + timedelta(days=7)).isoformat()  # the shadow period
    for marker, value in fills.items():
        text = text.replace(marker, value)
    return text


# ---------- data shaping ----------

def _rel(folder: Path) -> str:
    for base in (BASE_DIR, BASE_DIR.parent):
        try:
            return str(folder.relative_to(base))
        except ValueError:
            continue
    for root in scan_roots():  # outside the workspace: display relative to its scan root
        try:
            return str(folder.relative_to(root))
        except ValueError:
            continue
    return str(folder)


def project_row(md: Path) -> dict:
    meta = parse_readme(md.parent / "README.md")
    p = parse_tracker(md)
    nxt = ([t["text"] for t in p["tasks"] if t["state"] == "wip"]
           + [t["text"] for t in p["tasks"] if t["state"] == "open"])
    return {"slug": md.parent.name, "folder": _rel(md.parent),
            "title": p["title"], "owner": meta["owner"], "stage": meta["stage"],
            "status_date": status_date(md.parent), "counts": p["counts"],
            "last_change": p["last_change"],
            "blockers": [{"state": b["state"], "text": b["text"]} for b in p["blockers"]],
            "next_preview": nxt[0][:180] if nxt else ""}


def projects_summary() -> list[dict]:
    rows = []
    for md in collect_roots(scan_roots()):
        try:
            rows.append(project_row(md))
        except Exception as err:  # one broken tracker must not sink the list
            rows.append({"slug": md.parent.name, "folder": _rel(md.parent),
                         "title": md.parent.name, "error": str(err),
                         "counts": {"done": 0, "wip": 0, "open": 0, "blocked": 0},
                         "blockers": [], "owner": "", "stage": "", "status_date": "",
                         "last_change": "", "next_preview": ""})
    return rows


def trackers_under(target: Path) -> list[Path]:
    """A PROGRESS.md file, or every tracker in a folder (skip list and dot-folders apply)."""
    if target.is_dir():
        return sorted(p for p in target.rglob("PROGRESS.md")
                      if not any(part in SKIP_DIRS or part.startswith(".")
                                 for part in p.relative_to(target).parts[:-1]))
    if target.is_file():
        return [target]
    raise FileNotFoundError(f"{target} is not a PROGRESS.md file or a folder of projects")


def project_report(md: Path) -> dict:
    """The live parse of one tracker for agents and scripts (--report): the summary row
    plus absolute paths, every task and the full change log. Read-only."""
    try:
        row = project_row(md)
        p = parse_tracker(md)
        row["tasks"] = p["tasks"]
        row["changelog"] = p["changelog"]
    except Exception as err:  # one broken tracker must not sink the report
        row = {"slug": md.parent.name, "title": md.parent.name, "error": str(err)}
    row["path"] = str(md.parent)
    row["tracker"] = str(md)
    return row


def find_tracker(slug: str) -> Path | None:
    if not SLUG_RE.match(slug):
        return None
    for md in collect_roots(scan_roots()):
        if md.parent.name == slug:
            return md
    return None


def decisions_of(folder: Path) -> dict | None:
    f = folder / "planning" / "decisions.md"
    if not f.exists():
        return None
    rows: dict[str, list] = {"open": [], "resolutions": []}
    section = None
    for raw in f.read_text(encoding="utf-8", errors="replace").splitlines():
        h = re.match(r"^##\s+(.+?)\s*$", raw)
        if h:
            label = h.group(1).lower()
            section = ("open" if "open question" in label
                       else "resolutions" if label.startswith("resolution") else None)
            continue
        if not section:
            continue
        r = ROW_RE.match(raw)
        if r:
            cells = [c.strip() for c in r.group(1).split("|")]
            if cells and cells[0] and cells[0][0].isalnum():
                rows[section].append(cells)
    return rows


def project_detail(slug: str) -> dict | None:
    md = find_tracker(slug)
    if not md:
        return None
    row = project_row(md)
    p = parse_tracker(md)
    row["tasks"] = p["tasks"]
    row["log"] = p["changelog"]  # detail page shows the full log in its rail
    row["decisions"] = decisions_of(md.parent)
    return row


# ---------- HTTP ----------

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # quiet
        pass

    def _send(self, code: int, body: bytes = b"", ctype: str = "text/plain; charset=utf-8",
              cache: str = "no-store") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", cache)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, data) -> None:
        self._send(code, json.dumps(data).encode(), TYPES[".json"])

    def _static(self, rel: str) -> None:
        f = (STATIC_DIR / rel).resolve()
        if not f.is_relative_to(STATIC_DIR) or not f.is_file():
            return self._json(404, {"error": "Not found"})
        self._send(200, f.read_bytes(), TYPES.get(f.suffix, "application/octet-stream"), cache="no-cache")

    def _artifact(self, slug: str, rel: str) -> None:
        """Stream one artefact file. Traversal-proof and type-restricted; HTML/SVG get an
        opaque-origin CSP sandbox so they can never touch the app's endpoints."""
        md = find_tracker(slug)
        if not md:
            return self._json(404, {"error": "No tracked project with that name"})
        base = md.parent.resolve()
        p = (base / Path(unquote(rel))).resolve()
        if not p.is_relative_to(base) or not p.is_file():
            return self._json(404, {"error": "Not found"})
        ctype = ARTIFACT_TYPES.get(p.suffix.lower())
        if not ctype:
            return self._json(404, {"error": "Type not served"})
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(p.stat().st_size))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        if p.suffix.lower() in {".html", ".htm", ".svg"}:
            self.send_header("Content-Security-Policy", "sandbox allow-scripts")
        self.end_headers()
        with p.open("rb") as f:
            shutil.copyfileobj(f, self.wfile)

    def _artifact_thumb(self, slug: str, rel: str) -> None:
        """Page-1 PNG thumbnail for a project PDF, rendered with pdftoppm and cached on disk."""
        md = find_tracker(slug)
        if not md:
            return self._json(404, {"error": "No tracked project with that name"})
        base = md.parent.resolve()
        p = (base / Path(unquote(rel))).resolve()
        if not p.is_relative_to(base) or not p.is_file() or p.suffix.lower() != ".pdf":
            return self._json(404, {"error": "Not found"})
        if not shutil.which("pdftoppm"):
            return self._json(404, {"error": "pdftoppm not installed"})
        st = p.stat()
        key = hashlib.sha1(f"{p}|{st.st_mtime_ns}|{st.st_size}".encode()).hexdigest()[:16]
        cache = APP_DIR / ".thumbs"
        cache.mkdir(exist_ok=True)
        out = cache / f"{key}.png"
        if not out.exists():
            try:
                r = subprocess.run(["pdftoppm", "-f", "1", "-singlefile", "-r", "60", "-png",
                                    str(p), str(out.with_suffix(""))],
                                   capture_output=True, timeout=30)
            except subprocess.TimeoutExpired:
                return self._json(404, {"error": "Thumbnail render timed out"})
            if r.returncode != 0 or not out.exists():
                return self._json(404, {"error": "Thumbnail render failed"})
        self._send(200, out.read_bytes(), "image/png")

    def do_GET(self) -> None:
        if LOCAL_ONLY:
            host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]").lower()
            origin_host = ""
            origin = self.headers.get("Origin")
            if origin and "://" in origin:
                origin_host = origin.split("://", 1)[1].rsplit(":", 1)[0].strip("[]").lower()
            if host not in {"localhost", "127.0.0.1", "::1"} or (
                    origin and origin_host not in {"localhost", "127.0.0.1", "::1"}):
                return self._json(403, {"error": "This server only answers pages opened locally."})
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            return self._static("index.html")
        if path == "/favicon.ico":
            return self._send(204)
        if path.startswith("/static/"):
            return self._static(path[len("/static/"):])
        if path == "/api/health":
            return self._json(200, {"ok": True, "app": "project-tracker"})
        if path == "/api/projects":
            try:
                return self._json(200, {"projects": projects_summary()})
            except Exception as err:
                return self._json(500, {"error": str(err)})
        if path == "/api/roots":
            return self._json(200, {"default": str(SAVED_DEFAULT_ROOT) if SAVED_DEFAULT_ROOT else "",
                                    "saved": [str(x) for x in SAVED_ROOTS], "cli": [str(x) for x in CLI_ROOTS]})
        m = re.match(r"^/api/projects/([^/]+)/artifacts$", path)
        if m:
            md = find_tracker(m.group(1))
            if not md:
                return self._json(404, {"error": "No tracked project with that name"})
            return self._json(200, {"artifacts": list_artifacts(md.parent)})
        m = re.match(r"^/api/projects/([^/]+)/docs/(vision|autonomy)$", path)
        if m:
            md = find_tracker(m.group(1))
            if not md:
                return self._json(404, {"error": "No tracked project with that name"})
            kind = m.group(2)
            p = project_doc_path(md.parent, kind)
            if p is None:
                return self._json(400, {"error": f"{DOC_KINDS[kind]} must be a regular file in the project folder"})
            if not p.exists():
                return self._json(200, {"kind": kind, "filename": p.name, "exists": False,
                                        "content": "", "starter": doc_starter(md.parent, kind)})
            if p.stat().st_size > MAX_DOC_BYTES:
                return self._json(413, {"error": f"{p.name} is too large to view or edit here"})
            return self._json(200, {"kind": kind, "filename": p.name, "exists": True,
                                    "content": p.read_text(encoding="utf-8", errors="replace")})
        m = re.match(r"^/artifact-thumb/([^/]+)/(.+)$", path)
        if m:
            return self._artifact_thumb(m.group(1), m.group(2))
        m = re.match(r"^/artifact/([^/]+)/(.+)$", path)
        if m:
            return self._artifact(m.group(1), m.group(2))
        m = re.match(r"^/api/projects/([^/]+)$", path)
        if m:
            detail = project_detail(m.group(1))
            return self._json(200, detail) if detail else self._json(404, {"error": "No tracked project with that name"})
        return self._json(404, {"error": "Not found"})

    def _origin_ok(self) -> bool:
        """A write must come from a page of this server (same host), or from a tool with no Origin at all."""
        origin = self.headers.get("Origin")
        if not origin:
            return True
        try:
            o = origin.split("://", 1)[1].rsplit(":", 1)[0].strip("[]").lower()
        except Exception:
            return False
        return o == (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]").lower()

    def _save_doc(self, slug: str, kind: str, data) -> None:
        """Save VISION.md or AUTONOMY.md in a tracked project folder, atomically."""
        md = find_tracker(slug)
        if not md:
            return self._json(404, {"error": "No tracked project with that name"})
        p = project_doc_path(md.parent, kind)
        if p is None:
            return self._json(400, {"error": f"{DOC_KINDS[kind]} must be a regular file in the project folder"})
        content = data.get("content") if isinstance(data, dict) else None
        if not isinstance(content, str):
            return self._json(400, {"error": "Send the file text as a JSON string in 'content'."})
        if len(content.encode("utf-8")) > MAX_DOC_BYTES:
            return self._json(413, {"error": f"{p.name} is too large to save here"})
        text = content if not content or content.endswith("\n") else content + "\n"
        tmp = None
        try:
            fd, tmp = tempfile.mkstemp(prefix=f".{p.name}.", suffix=".tmp", dir=str(p.parent))
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(text)
            os.replace(tmp, p)
            tmp = None
        except OSError as err:
            return self._json(500, {"error": f"Could not save {p.name}: {err}"})
        finally:
            if tmp:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
        return self._json(200, {"kind": kind, "filename": p.name, "exists": True,
                                "content": text, "bytes": len(text.encode("utf-8"))})

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        doc = re.match(r"^/api/projects/([^/]+)/docs/(vision|autonomy)$", path)
        if path not in ("/api/roots/add", "/api/roots/remove") and not doc:
            return self._json(404, {"error": "Not found"})
        if not self._origin_ok():
            return self._json(403, {"error": "Cross-origin writes are refused."})
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return self._json(400, {"error": "Invalid Content-Length"})
        if length > (MAX_DOC_BYTES + 4096 if doc else 4000):
            return self._json(413, {"error": "Request too large"})
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            return self._json(400, {"error": "Body must be JSON"})
        if not isinstance(data, dict):
            return self._json(400, {"error": "Body must be a JSON object"})
        if doc:
            return self._save_doc(doc.group(1), doc.group(2), data)
        p = Path(str(data.get("path") or "").strip()).expanduser()
        if not p.is_absolute():
            return self._json(400, {"error": "Use an absolute folder path."})
        p = p.resolve()
        if path == "/api/roots/add":
            if not p.is_dir():
                return self._json(400, {"error": f"{p} is not a folder."})
            tracked = (p / "PROGRESS.md").is_file() or any(
                c.is_dir() and (c / "PROGRESS.md").is_file() for c in p.iterdir())
            if not tracked:
                return self._json(400, {"error": f"No PROGRESS.md in {p} or its subfolders."})
            if p not in SAVED_ROOTS and p not in CLI_ROOTS:
                SAVED_ROOTS.append(p)
                save_roots()
        else:
            if p not in SAVED_ROOTS:
                return self._json(400, {"error": "Only folders linked in the app can be removed here."})
            SAVED_ROOTS.remove(p)
            save_roots()
        return self._json(200, {"saved": [str(x) for x in SAVED_ROOTS],
                                "cli": [str(x) for x in CLI_ROOTS]})


def main() -> None:
    global CLI_ROOTS, ROOT_OVERRIDE, LOCAL_ONLY, SAVED_DEFAULT_ROOT
    ap = argparse.ArgumentParser(description="Project tracker app (live from PROGRESS.md).")
    ap.add_argument("--host", default="127.0.0.1", help="bind address (default 127.0.0.1)")
    ap.add_argument("--port", type=int, default=4720)
    ap.add_argument("--root", action="append", default=[], metavar="DIR",
                    help="scan exactly this root this session, replacing the default projects/ "
                         "root and UI-linked folders; repeatable")
    ap.add_argument("--add", action="append", default=[], metavar="DIR",
                    help="extra scan root (folder of projects or one project folder); repeatable")
    ap.add_argument("--set-default-root", metavar="DIR",
                    help="save DIR (created if needed) as the projects folder the app scans "
                         "by default and the --new-project target; then exit without serving")
    ap.add_argument("--validate", metavar="PATH",
                    help="lint a PROGRESS.md file, or every tracker in a folder, against the "
                         "tracker protocol (evidence on [x], dates on [~], owners on [-], "
                         "change-log shapes); exits non-zero when errors or warnings are found")
    ap.add_argument("--report", nargs="?", const="", metavar="PATH",
                    help="print the live parse as JSON (projects, tasks, blockers, full change "
                         "log) for every tracked project, or for one PROGRESS.md or folder; "
                         "read-only, then exit without serving")
    ap.add_argument("--new-project", metavar="SLUG",
                    help="build a new project folder from the bundled template/scaffold/ "
                         "into the target root (see --into), fill the placeholders given "
                         "below plus today's date, then exit without serving")
    ap.add_argument("--into", metavar="DIR",
                    help="target root for --new-project (default: the saved projects folder)")
    ap.add_argument("--name", default="", metavar="NAME",
                    help="project display name ({{PROJECT_NAME}}; default: the slug)")
    ap.add_argument("--owner", default="", metavar="WHO", help="owner ({{OWNER}})")
    ap.add_argument("--mission", default="", metavar="TEXT", help="one-line mission ({{ONE_LINE_MISSION}})")
    ap.add_argument("--kanban", default="", metavar="ID", help="kanban task id ({{KANBAN_ID}})")
    ap.add_argument("--vision", default="", metavar="TEXT",
                    help="end goal for VISION.md ({{VISION}}); refine the rest of the file with the owner")
    args = ap.parse_args()
    CLI_ROOTS = [Path(p).expanduser().resolve() for p in args.add]
    ROOT_OVERRIDE.extend(Path(p).expanduser().resolve() for p in args.root)
    load_saved_roots()
    LOCAL_ONLY = args.host in {"127.0.0.1", "localhost", "::1"}
    if args.set_default_root:
        target_root = Path(args.set_default_root).expanduser().resolve()
        created = not target_root.exists()
        target_root.mkdir(parents=True, exist_ok=True)
        SAVED_DEFAULT_ROOT = target_root
        save_roots()
        print(f"Projects folder set to {target_root}" + (" (created)" if created else ""))
        print("The app scans it on every start; change it any time with --set-default-root.")
        return
    if args.validate:
        try:
            trackers = trackers_under(Path(args.validate).expanduser().resolve())
        except FileNotFoundError as err:
            sys.exit(f"error: {err}")
        errors = warns = 0
        for t in trackers:
            findings = lint_tracker(t)
            for f in findings:
                where = f"{t}:{f['line']}" if f["line"] else str(t)
                print(f"{where}: {f['severity'].upper()} {f['code']}: {f['message']}")
            errors += sum(f["severity"] == "error" for f in findings)
            warns += sum(f["severity"] == "warn" for f in findings)
        print(f"{len(trackers)} tracker(s) checked: {errors} error(s), {warns} warning(s)")
        sys.exit(1 if (errors or warns) else 0)
    if args.report is not None:
        try:
            trackers = (trackers_under(Path(args.report).expanduser().resolve()) if args.report
                        else collect_roots(scan_roots()))
        except FileNotFoundError as err:
            sys.exit(f"error: {err}")
        print(json.dumps({"projects": [project_report(t) for t in trackers]}, indent=1))
        return
    if args.new_project:
        into = Path(args.into).expanduser().resolve() if args.into else default_scan_root()
        try:
            target = scaffold_project(args.new_project, into, name=args.name, owner=args.owner,
                                      mission=args.mission, kanban=args.kanban, vision=args.vision)
        except ValueError as err:
            sys.exit(f"error: {err}")
        print(f"Scaffolded {target} ({sum(1 for p in target.rglob('*') if p.is_file())} files)")
        marks = remaining_markers(target)
        if marks:
            print("Placeholders left to fill: " + ", ".join(marks))
        if not ROOT_OVERRIDE and into not in scan_roots():
            print(f"Link it into the app: python3 serve.py --add {into}  (or POST /api/roots/add)")
        return
    n = len(projects_summary())
    print(f"Project tracker: http://{args.host}:{args.port}/  ({n} tracked project(s)); Ctrl+C to stop.")
    if not SAVED_DEFAULT_ROOT and not ROOT_OVERRIDE:
        print("Tip: set your projects folder once with --set-default-root DIR (or link folders in the UI).")
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
