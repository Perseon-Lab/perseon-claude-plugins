# Perseon Labs Plugin Hub

A Claude Code plugin marketplace maintained by Perseon Labs. Add it once, install any plugin from it:

```bash
claude plugin marketplace add Perseon-Lab/perseon-plugin-hub
claude plugin install project-tracker@perseon-labs
```

## Plugins

| Plugin | What it does |
|---|---|
| [project-tracker](plugins/project-tracker/) | A live dashboard for the plain-text `PROGRESS.md` trackers you already keep — tasks, blockers, change logs and decision registers, parsed live from disk on every request. Ships the tracking-protocol and app-operations skills. |

## Updating

Plugin copies are vendored in this repository and refreshed with each plugin release. To pick up updates:

```bash
claude plugin marketplace update perseon-labs
claude plugin update project-tracker
```

## License

MIT. Each plugin carries its own license and documentation — see the plugin folders.
