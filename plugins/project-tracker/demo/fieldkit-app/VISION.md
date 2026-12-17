# Field Kit Mobile App — Vision

> **Owner:** J. Doe
> **Created:** 2026-11-18 · **Last reviewed:** 2026-12-08

The owner's document: what this project is for and what the finished thing
looks like. `PROGRESS.md` says what to do next; this file says why, and what
"finished" means.

## End goal

A pocket-ready Android and iOS app that lets field technicians check stock in
and out from a phone in under a minute, even with no signal, and syncs the
day's counts when a connection returns — replacing the paper sheets and the
evening spreadsheet re-entry.

## What done looks like

- An installable build of the app for Android and iOS with the check-in and
  check-out flows working offline and syncing on reconnect.
- A technician can complete one stock movement in under 60 seconds on a
  mid-range phone, measured on three of the twelve discovery sites.
- A team lead can see the day's movements on one screen without editing a
  spreadsheet.

## Success measures

- Twelve field sites onboarded and using the app for a full week without a
  paper fallback.
- Sync conflicts reconciled without a support call on 95% of days.

## Out of scope

- Warehouse stocktake or purchase orders — this is the field team's movement
  log, not a full inventory system.
- Web admin dashboards beyond the team lead view.

## Constraints and decisions already made

- Offline first: every core flow works with no connection.
- The discovery findings and site list are fixed as of 2026-12-01; a fifth
  build phase would need a new owner decision.
