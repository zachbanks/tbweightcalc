# Offline-first writes for Sessions

Sessions are logged at the gym, where the signal is often bad. They are the
first data the web app writes while offline. Until now, every write went to
the server (ADR 0003), and the PWA was read-only offline (#22). This ADR
changes both, for Sessions only.

- The client makes each Session's id, a UUID. A Session saved offline keeps
  the same id when it reaches the server, so a retry never makes a copy.
- `PUT /sessions/{id}` is an upsert. Each write carries `updated_at`, the
  client's edit time. The server keeps the write with the newer
  `updated_at` and ignores an older or repeated one (last write wins).
- `DELETE /sessions/{id}` sets a tombstone (`deleted_at`). The server ignores
  every later write to a deleted Session, so a delete beats an edit from
  another device.
- The server records `changed_at`, its own time of the last accepted write.
  `GET /sessions?since=<changed_at>` returns every Session changed after
  that point, tombstones included, so a device can catch up. Sync uses the
  server's clock, so a device with a wrong clock cannot hide changes.
- A Strength Session keeps a snapshot of the plan it was logged against,
  built by the client. Logging needs no server round trip, and a later
  regenerate or Block delete does not change old Sessions.

All other data (Blocks, Bars, settings, 1RM history) stays online-only.

## Considered Options

- Server ids and a queue of creates. Rejected: an offline edit of a Session
  that has no server id yet needs id remapping, and a lost response makes a
  copy on retry.
- Merge field by field. Rejected: one lifter on one or two devices rarely
  edits the same Session in two places, so whole-record last write wins is
  enough.
- Sync on the client's `updated_at`. Rejected: a device with a slow clock
  writes changes that look older than the last sync point and are missed.

## Consequences

- Two devices editing one Session offline: the later edit wins and the other
  is lost. This is accepted.
- `updated_at` comes from the client, so a device with a fast clock can win
  a conflict it should lose. This is accepted for a single user.
- Tombstones stay in the database. Export leaves them out.
- The offline store, its outbox, and the merge come in #99. #98 builds the
  API and an online form that already makes UUIDs and sends `updated_at`.
