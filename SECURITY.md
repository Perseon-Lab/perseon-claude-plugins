# Security Policy

This repository is the Perseon Labs plugin marketplace for Claude Code: a manifest plus vendored, validated copies of our plugins. It is a distribution surface, not a development home — each plugin's canonical repository owns its own security posture, and vendored plugins carry their own `SECURITY.md` (see [plugins/project-tracker/SECURITY.md](plugins/project-tracker/SECURITY.md)).

## What this repository ships

- A marketplace manifest (`.claude-plugin/marketplace.json`).
- Vendored plugin copies refreshed from their canonical sources and re-validated on every release (`tests/test_hub.py` guards manifest integrity, packaging and public safety; CI enforces it).

No local machine state is ever committed: no `roots.json`, no caches, no credentials, no symlinks.

## Supported use

Install plugins from this marketplace into Claude Code and use them as documented by each plugin. Report problems with a plugin against that plugin's repository; report problems with the marketplace surface itself here.

## Reporting a vulnerability

Please do not open a public issue with sensitive details.

Contact Perseon Labs through the official Perseon AI contact path with:

- a short description of the issue
- reproduction steps
- affected plugin or file
- impact assessment
