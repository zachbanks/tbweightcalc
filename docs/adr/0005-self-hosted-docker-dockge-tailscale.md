# Self-hosted with Docker, Dockge and Tailscale

The app runs on the owner's homelab, not on a cloud host. It ships as one
Docker image (`ghcr.io/zachbanks/tbweightcalc`, amd64 and arm64): FastAPI
serves the API and the built web app. The homelab runs it as a Dockge stack
with a Tailscale sidecar, at `tbcalc.<tailnet>.ts.net`. It is not exposed to
the public internet.

The repo ships an example `compose.yaml` and an optional
`compose.tailscale.yaml` overlay, so other people can self-host the same way.

## Considered Options

- A cloud host (Fly.io, Render and similar). Rejected: monthly cost and
  public exposure for a one-user app; the homelab already runs and backs up
  similar services.
- Separate images for the API and the web app. Rejected: two things to deploy
  and version for no gain; the web app is static files.

## Consequences

- HTTPS and identity come from Tailscale (see ADR 0004).
- The SQLite volume must be in the homelab nightly backup.
- Deploys to the homelab need the owner's explicit go-ahead.
