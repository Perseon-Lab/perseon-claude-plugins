# Always-on mode

The normal way to run Project Tracker is a session: you (or your coding agent) start `python3 serve.py`, use the dashboard, and the server goes away when the session ends. The data never goes stale — every browser refresh re-reads your trackers from disk — but the server process itself only lives as long as whatever started it.

If you want the dashboard as a permanent fixture — always up after a reboot, in a browser tab you never think about — run it as a service instead. Two supported ways, both the same `serve.py`:

| | Session start (default) | systemd service | Docker |
|---|---|---|---|
| Survives reboot | no | yes | yes (`restart: unless-stopped`) |
| Needs Docker | no | no | yes |
| Best for | working alongside a coding agent | a personal machine you keep on | a home server or NAS |

## Option A — systemd (Linux)

1. Clone this repository somewhere stable, for example `/opt/project-tracker`.
2. Open `deploy/project-tracker.service` and edit the `ExecStart` path to point at your copy of `serve.py`.
3. Install and start it:

   ```bash
   mkdir -p ~/.config/systemd/user
   cp deploy/project-tracker.service ~/.config/systemd/user/
   systemctl --user daemon-reload
   systemctl --user enable --now project-tracker
   ```

4. To keep it running after you log out or the machine reboots, enable lingering for your user (one time):

   ```bash
   loginctl enable-linger "$USER"
   ```

The dashboard is now at <http://127.0.0.1:4720>. Logs: `journalctl --user -u project-tracker -f`.

After updating the code (`git pull`), restart it: `systemctl --user restart project-tracker`.

Your projects folder and linked folders live in your user settings (`~/.config/project-tracker/roots.json` on Linux), outside the checkout, so code and plugin-cache updates do not reset them.

## Option B — Docker

With the compose file (recommended):

```bash
# 1. Edit the volumes path in deploy/docker-compose.yml to your projects folder
cd deploy && docker compose up -d
```

Or by hand:

```bash
docker build -t project-tracker -f deploy/Dockerfile .
docker run -d --name project-tracker \
  -p 127.0.0.1:4720:4720 \
  -v /absolute/path/to/your/projects:/projects \
  project-tracker
```

Notes:

- The container mounts your projects folder at `/projects` and serves exactly that root (`--root /projects`), so your real trackers stay on your machine and the image holds no data.
- The host-side port mapping is `127.0.0.1:4720:4720`, which keeps the dashboard loopback-only on your machine even though the server inside the container binds `0.0.0.0` (it must, to be reachable through the mapping). Change the mapping only after reading the security note below.
- Linking extra folders with the sidebar **+** writes the registry inside the container's user settings directory, which does not survive a container replacement. On Docker, prefer declaring roots in the compose `command` — `--root` and `--add` are repeatable.
- Update: `git pull && docker compose build && docker compose up -d`.

A quick look without mounting anything: `docker run --rm -p 127.0.0.1:4720:4720 project-tracker python3 serve.py --root demo` serves the three fictional demo projects.

## Security

Nothing changes about the model: there is no authentication, and tracker data is read-only except the folder registry. Loopback is the safe default, and every default here stays on loopback:

- The systemd unit binds `127.0.0.1`.
- Docker publishes `127.0.0.1:4720:4720` on the host.

To use the dashboard from other devices you trust — a tailnet/VPN or a home LAN you control — bind or publish more broadly *and* put authentication and TLS in front of it (your tailnet's access controls, a reverse proxy, or similar). Do not expose it directly to the public internet. See [SECURITY.md](../SECURITY.md).

## Uninstalling

- systemd: `systemctl --user disable --now project-tracker`, delete `~/.config/systemd/user/project-tracker.service`, and `loginctl disable-linger "$USER"` if you enabled it.
- Docker: `docker compose down` in `deploy/` (add `--rmi local` to drop the built image). Your trackers were only mounted, never copied.
