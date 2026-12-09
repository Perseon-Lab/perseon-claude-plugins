# Contributing

Thanks for looking at the Perseon Labs plugin hub. It is a curated marketplace: it carries Perseon Labs plugins as vendored, validated copies. These rules keep it trustworthy.

## What belongs where

- **Plugin ideas and bug reports about a plugin** go to that plugin's own repository — each plugin folder links to its canonical home in its `README.md`. A pull request against a vendored copy here would be overwritten on the next plugin refresh.
- **Bug reports about the marketplace surface itself** (manifest, packaging, docs) are welcome here as issues or pull requests.
- **Plugin additions** are curated by Perseon Labs. Open an issue with the plugin name, what it does and why it fits; we take it from there.

## Ground rules

1. **Manifest and plugins must agree.** Every marketplace entry's `name` must match the plugin manifest's `name`, and every vendored plugin must carry `.claude-plugin/plugin.json`, a `README.md` and a `LICENSE`.
2. **No machine state, ever.** No `roots.json`, no caches (`__pycache__`, `.thumbs`), no credentials, no symlinks — a vendored copy must be a plain, self-contained tree. The test suite fails on any of these.
3. **Public-safe prose only.** Sweep new or edited text against the repo's sanitisation rules before committing; the test suite runs that sweep.
4. **Zero dependencies for the hub itself.** Stdlib Python and vanilla tooling only; no build step.

## Development

```bash
python3 -m json.tool .claude-plugin/marketplace.json   # manifest is valid JSON
python3 -m unittest discover -s tests -v               # hub test suite
```

## Pull requests

- One concern per PR. Keep diffs surgical and match the surrounding style.
- CI must pass: manifest check plus the hub test suite.
