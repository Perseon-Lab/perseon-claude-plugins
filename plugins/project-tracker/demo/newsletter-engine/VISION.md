# Newsletter Engine — Vision

> **Owner:** A. Rivera
> **Created:** 2026-11-02 · **Last reviewed:** 2026-12-07

The owner's document: what this project is for and what the finished thing
looks like. `PROGRESS.md` says what to do next; this file says why, and what
"finished" means.

## End goal

A small, low-maintenance pipeline that turns an RSS feed into a weekly
drafted digest, ready for a human review before sending, and records how
each issue performed — replacing the hours spent assembling the newsletter by
hand.

## What done looks like

- A scheduled job that collects new feed items once a week, ranks them, and
  drafts a digest in the newsletter's voice into a review queue.
- One command that publishes a reviewed draft to the email list, with no
  manual copying between tools.
- A metrics snapshot stored after every send, ready to compare week by week.

## Success measures

- The week's digest ready for review in under 15 minutes of editor time.
- Eight consecutive issues sent with a metrics snapshot on each.

## Out of scope

- Paid subscription billing or paywalls.
- Sending any issue automatically without a human approving the draft.

## Constraints and decisions already made

- Drafting and review run on plain text files in this project; the email
  provider only ever sends what a person approved.
- No auto-send: the review step is fixed.
