# Sanitisation Ledger — {{PROJECT_NAME}}

> **Law:** this ledger is the single place internal specifics may be recorded. Every other file in this project is written as if it publishes tomorrow. If a public-bound file needs a term listed below, the answer is no — rewrite it.
> **How to use:** copy this module into `planning/` when any project output is public-bound, fill §A with the project's real specifics, then list it in `AGENTS.md` Read-first and the scaffold map.

## A. The never-appear list

| # | Class | Specifics (internal record) | Rationale |
|---|---|---|---|
| A1 | Company and brand identity | <company names, product lines, wordmarks not approved public> | Company identity stays private unless {{OWNER}} approves public use. |
| A2 | Host and infrastructure names | <hostnames, tailnet names, MagicDNS suffixes, service URLs, ports> | Naming private infrastructure advertises where it lives. |
| A3 | Internal workspace paths | <workspace paths, repo-internal relative paths> | Discloses the private layout; useless to the public reader. |
| A4 | Credentials and secret stores | <secret-manager mentions, tokens, keys, profile references> | Secret-store detail is never public. |
| A5 | Agent and automation internals | <agent fleet references, cron IDs, ntfy topics, watchdog names> | Public copy reads as written by a person, not an agent fleet. |
| A6 | Client or personal confidential material | <client names, personal records, private analysis> | Confidential material never becomes public. |
| A7 | Unannounced commercial decisions | <pricing strategy, roadmap, sourcing decisions> | Commercial posture stays private until {{OWNER}} announces it. |

## B. Explicitly keep (public-safe by design)

- <Names, concepts and facts that ARE approved public — listed so agents do not over-redact.>

## C. Open questions for {{OWNER}}

| # | Question | Context |
|---|---|---|
| Q1 | <question> | <what it gates> |

## C2. Resolutions

| # | Resolution | Effect |
|---|---|---|

## D. Defaults applied (veto-friendly — not questions)

1. <Default applied by an agent, dated; {{OWNER}} can veto. Nothing lands here that has not been stated to {{OWNER}}.>

## E. Ledger hygiene

- **Sanction rule:** §A specifics belong in this ledger and in dated internal research notes that must cite them as evidence — never in public-bound material, exports, or anything shared outside the workspace.
- New public-bound file? Sweep it against §A before it lands and note the sweep date here.
- A review gate re-runs this ledger against the final deliverable, line by line; evidence lands in `review/`.
- If an §A specific escapes into a public-bound file, fix the file first, then note the escape and cause here.
