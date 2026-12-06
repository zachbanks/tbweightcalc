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

Do not add an `AllowFunnel` key to `serve.json`, even set to `false`. Any
`AllowFunnel` entry makes Tailscale publish a public DNS record for the
node. iPhones then reach the Funnel relay instead of the tailnet, and fail.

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
- From another tailnet device, a direct connection to the app port must
  fail to connect (the app listens on 127.0.0.2 only, so tailscaled's
  forward to 127.0.0.1:8000 is refused):

      curl -m5 -H 'Tailscale-User-Login: x@y' http://tbcalc.<tailnet>.ts.net:8000/api/v1/me

  If this returns anything, even a 401, stop the stack: the identity
  headers can be forged. Check that `UVICORN_HOST=127.0.0.2` reached the app
  (`docker compose exec app env | grep UVICORN`).
- From the homelab itself, `docker compose exec app python -c ...` against
  `http://127.0.0.2:8000/api/v1/me` without headers returns 401.

## Tailnet access policy

Only `tailscale serve` on port 443 should be reachable. Allow only
`tcp:443` to the node in the tailnet policy file, so other ports are
blocked even if something listens on them. For example, with the node
tagged `tag:tbcalc`:

    "grants": [
      {"src": ["autogroup:member"], "dst": ["tag:tbcalc"], "ip": ["tcp:443"]}
    ]

(or the ACL form: `{"action": "accept", "src": ["autogroup:member"], "dst": ["tag:tbcalc:443"]}`).
Remove any broader rule (such as `*:*`) that also matches the node.

## Backups

`backup.sh` makes a consistent copy of the database every night (online
SQLite backup inside the container) in `~/backups/tbweightcalc`, and keeps
30 days. The launchd job logs to `~/backups/tbweightcalc/backup.log`, and
launchd opens that file before the script runs, so create the directory
first. Install the launchd job:

    mkdir -p ~/backups/tbweightcalc
    cp deploy/homelab/com.zachbanks.tbweightcalc-backup.plist ~/Library/LaunchAgents/
    launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.zachbanks.tbweightcalc-backup.plist

Restore: stop the stack, then copy the unzipped file into the `data` volume
as `tbweightcalc.db` (for example with `docker compose cp`), and start it.

## Update

    docker compose pull && docker compose up -d
