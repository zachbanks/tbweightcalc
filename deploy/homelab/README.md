# Deploy on the homelab (Dockge + Tailscale)

The stack runs at `~/docker/tbweightcalc` on the homelab Mac mini. Dockge
shows it automatically. The app is only on the tailnet, at
`https://tbcalc.<tailnet>.ts.net`, in `AUTH_MODE=tailscale`.

## Files in the stack directory

| File | From |
| --- | --- |
| `compose.yaml`, `compose.tailscale.yaml` | repo root |
| `deploy/tailscale/serve.json` | repo |
| `backup.sh` | `deploy/homelab/backup.sh` |
| `.env` | `.env.example`, edited on the server |

Dockge edits `compose.yaml`; `docker compose` (also under Dockge) reads
`COMPOSE_FILE=compose.yaml:compose.tailscale.yaml` from `.env`, so every
start uses the overlay.

## First start

1. Copy the files. Set `TBCALC_TAG` (for example `edge`) and
   `COMPOSE_FILE` in `.env`.
2. `docker compose config -q`, then `docker compose pull`.
3. Sign the node in. Either put a fresh auth key in `TS_AUTHKEY`, or log in
   once by hand with a throwaway container on the state volume (its login URL
   stays valid):

       docker run -d --rm --name tbcalc-login -v tbweightcalc_tailscale-state:/var/lib/tailscale \
         --hostname tbcalc tailscale/tailscale \
         sh -c "tailscaled --tun=userspace-networking --statedir=/var/lib/tailscale --socket=/tmp/ts.sock"
       docker exec tbcalc-login tailscale --socket=/tmp/ts.sock up --hostname=tbcalc --timeout=0

   Open the printed URL. When `tailscale status` shows the node, stop the
   throwaway container.
4. `docker compose up -d`.

## Check it

- From a tailnet device: `curl https://tbcalc.<tailnet>.ts.net/api/v1/me`
  returns your Tailscale login. This proves the identity headers arrive
  through the sidecar.
- From the homelab itself, `docker compose exec app python -c ...` against
  `http://127.0.0.1:8000/api/v1/me` without headers returns 401.

## Backups

`backup.sh` makes a consistent copy of the database every night (online
SQLite backup inside the container) in `~/backups/tbweightcalc`, and keeps
30 days. Install the launchd job:

    cp deploy/homelab/com.zachbanks.tbweightcalc-backup.plist ~/Library/LaunchAgents/
    launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.zachbanks.tbweightcalc-backup.plist

Restore: stop the stack, then copy the unzipped file into the `data` volume
as `tbweightcalc.db` (for example with `docker compose cp`), and start it.

## Update

    docker compose pull && docker compose up -d
