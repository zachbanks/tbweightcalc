# One auth interface, selected by AUTH_MODE

The app runs on a private tailnet for one user now, and may be open-sourced
for others to self-host later. Auth sits behind one interface. The
`AUTH_MODE` environment variable picks the implementation:

- `single`: one implicit user, no login. For local use and tests.
- `tailscale`: the user comes from the Tailscale identity headers that
  `tailscale serve` adds. The API trusts these headers only when the request
  comes from the configured trusted proxy (the Tailscale sidecar).
- `local` (email or passkeys): reserved for a later version.

Every table that holds user data has a user id from the start, so a move to
more users needs no data migration.

## Considered Options

- No auth at all (tailnet is the boundary). Rejected: an open-source release
  would then need a rewrite of every query.
- Build login now. Rejected: no v1 user needs it, and it adds password and
  session code to secure.

## Consequences

- Header trust is the main risk: a request that reaches the API without the
  sidecar could forge the headers. The trusted-proxy check and a deploy-time
  header test (#25) cover this.
- The trusted proxy is on loopback, so nothing else may reach the app from a
  loopback address. In the Tailscale overlay (userspace networking),
  tailscaled forwards direct tailnet connections to any port by dialing
  127.0.0.1:<port>. The app therefore listens on 127.0.0.2 only
  (`UVICORN_HOST`), `tailscale serve` proxies there, and the tailnet policy
  should allow only tcp:443 to the node. CI checks that spoofed identity and
  `X-Forwarded-For: 127.0.0.1` headers from a non-loopback peer get 401.
- The CLI in `tailscale` mode reaches the API by tailnet hostname and needs
  no token. API tokens wait until `local` exists.
