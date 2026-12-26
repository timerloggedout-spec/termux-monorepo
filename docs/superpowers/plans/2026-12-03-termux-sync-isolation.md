# Termux sync isolation and Origin bridge role enforcement

**Item:** THUB-019  
**Issue:** #5532  
**Base:** `master`  
**Branch:** `fix/termux-sync-isolation-r2-20261203`

## Outcome

Restore the Origin transport recovery path with two safeguards: queue `git-sync` refreshes a bare mirror outside the active checkout, and the Pinggy publisher/connector enforce the documented Origin bridge identity.

## Verified baseline

- `ops/termux-bridge/current.json` is stale, observed 2026-10-22T08:55:44.014778Z, with a sync-overwrite pause reason.
- The configured `device-heartbeat` ref is absent from the current branch census; the public heartbeat paths return ref-not-found.
- `scripts/termux/devices/queue-poll.sh` previously ran `git pull --ff-only` in `TERMUX_MONOREPO_ROOT` for `git-sync` and created task scratch beneath `TMX_STATE_DIR`.
- `scripts/termux/publish-pinggy-endpoint.sh` previously defaulted missing identity fields to the Origin ID and bridge role.
- `scripts/termux/connect-live-bridge.sh` previously trusted `status=active` and a non-empty expiry field without checking the TTL or Origin role.
- Issue #5532 defines Origin as bridge/session owner, secondary as observer/controller, and QUE/QDesk as the sole dispatch authority.

## Implementation

1. Resolve the configured checkout with `git rev-parse --show-toplevel`.
2. Place the bare mirror at `$PREFIX/var/lib/tmx-device-sync/termux-monorepo.git` and task scratch under its `tmp/` child.
3. Resolve both paths and require them outside the tracked checkout before the poller claims work.
4. Change `git-sync` to clone/fetch remote refs into the bare mirror. Preserve the active checkout HEAD and working tree.
5. Require the provisioned identity file, Origin device ID, and `bridge` role in the Pinggy publisher.
6. Validate Origin ID, bridge role, endpoint host, numeric port, SSH user, and future `expires_at` in the collaborator connector before SSH.
7. Add offline integration tests with a local bare remote and command stubs; document the role and sync contracts.

## Acceptance

- A remote update advances the sidecar mirror while the active checkout HEAD remains byte-for-byte stable.
- Sync and scratch roots resolve outside the active checkout; a path overlap defers task claim.
- The observer/controller identity receives a publisher rejection before any GitHub API call.
- The connector rejects expired and secondary-role manifests and invokes pinned SSH for a valid Origin manifest.
- Device queue receipt shape, QUE/QDesk authority, SSH host-key pinning, and reserved Termux job IDs remain unchanged.
- Fresh heartbeat and live transport proof remain pending until Muse/operator device evidence arrives.

## Explicit exclusions

- Direct device installation, package/service changes, tunnel restart, or credential mutation.
- QUE/QDesk dispatch changes or a parallel scheduler.
- Public hardware fingerprints, model strings, serials, or endpoint credentials.
