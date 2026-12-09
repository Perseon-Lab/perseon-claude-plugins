# Contributing

Thanks for looking at Project Tracker. The project is deliberately small; these rules keep it that way.

## Ground rules

1. **Zero dependencies.** Python stdlib server, vanilla JS/CSS/SVG frontend. No npm, no build step, no frameworks, no runtime installs.
2. **Tracker data is read-only.** The only writable surface is the folder registry. Never add an endpoint that writes to trackers or projects.
3. **Live truth.** Trackers are re-parsed from disk on every request. Do not add caching of counts or statuses.
4. **Escape before `innerHTML`.** Every value derived from tracker files passes through `esc()`; the only raw interpolations are code constants.

## Development

```bash
python3 -m py_compile serve.py
python3 -m unittest discover -s tests -v
node --check static/app.js        # if you touched the frontend
```

Run the app against a scratch folder while developing so you never point it at real project data:

```bash
python3 serve.py --root /path/to/demo-projects
```

A change is not landed until the server was restarted, the page was reloaded and the browser shows it — the running process serves stale code, and JS errors fail silently.

## Pull requests

- One concern per PR. Keep diffs surgical; match the surrounding style.
- Add or update tests for any parser change — both change-log formats (table rows and dated bullets) are load-bearing.
- Update the README if you change the CLI, the API surface or the tracker format.
