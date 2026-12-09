# Security Policy

Project Tracker is a local-first, read-only dashboard for plain-text project trackers. It reads whatever folders you point it at, so public packaging must be conservative.

## Supported use

The repository is intended for local development and self-hosted use on a private network (loopback or a tailnet/VPN). If you expose it beyond that, add your own authentication, TLS, network allowlisting and process supervision.

## Security boundaries

Project Tracker should preserve these defaults:

- Tracker data is read-only. The only writable endpoint surface is the folder registry (`POST /api/roots/add|remove`), which validates absolute paths and `PROGRESS.md` presence and refuses cross-origin writes.
- Loopback binds answer only locally opened pages (Host/Origin checked). A non-loopback bind exposes the read-only data to the network it serves — point it at a trusted network only.
- Artifact serving is traversal-proof (paths must resolve inside the tracked project folder) and type-restricted. HTML/SVG responses carry `Content-Security-Policy: sandbox allow-scripts` so previews get an opaque origin and can never reach the app's endpoints.
- Do not commit `roots.json` (it holds machine-specific absolute paths), `.thumbs/` render caches, logs, databases, credentials or keys.
- Redact screenshots before they reach GitHub, docs, issues or social previews: no private project names, client data, hostnames, IPs or absolute filesystem paths.

## Reporting a vulnerability

Please do not open a public issue with sensitive details.

Contact Perseon Labs through the official Perseon AI contact path with:

- a short description of the issue
- reproduction steps
- affected endpoint or file
- impact assessment
