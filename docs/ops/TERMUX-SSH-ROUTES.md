# CLI SSH routes for the two BLU B160V phones

Implements: THUB-014. This is an access runbook, not a collaborator roster.

## Owner direction

**WAIT on collaborator-list evaluation and collaborator-role work.** The owner says everyone who needs access currently has it. Do not enumerate collaborators or change their permissions in this lane. Revisit only when the owner resumes that separate work.

## Devices and verified access

Read-only checks on 2026-10-22 established the following. Both phones are BLU B160V; do not distinguish them by model or their shared Google account.

| Endpoint | Route | Evidence and limit |
|---|---|---|
| Origin, `termux-hub` (broken screen) | `100.91.23.64:8022` over Tailscale | Controller and workspace received `SSH-2.0-OpenSSH_10.5`. Transport works; origin login is not established. |
| Origin, same device | `10.0.0.208:8022` on the local Wi-Fi | Controller received the same OpenSSH banner. LAN transport works; origin login is not established. |
| Controller, `b160v-1` | `100.101.176.63:8022` over Tailscale | Existing workspace profile `termux-device2` authenticated with its pinned host key and existing public-key credential. Remote commands returned `u0_a243`, `localhost`, `Linux`, and `B160V`. |
| Controller, current LAN address | `10.0.0.35:8022` | Address observed through its existing local ADB target. Inbound SSH over this LAN address was not separately tested; DHCP may change it. |

The workspace's Tailscale client is in userspace mode, using SOCKS5 at `127.0.0.1:1055`. Existing `~/.ssh/config` already applies its proxy to `termux-device2`. A first controller attempt failed, but the subsequent pinned-key login succeeded after peer pings. Both peers responded through DERP. A persistent local Tailscale network-down health warning remains; do not interpret a peer listing or pong alone as SSH authentication.

## Use the already-working workspace route

```sh
ssh termux-device2
ssh termux-device2 'id -un; hostname; uname -s'
```

The existing profile uses controller user `u0_a243`, port `8022`, strict host-key checking and a workspace-local identity. Keep that private key on the workspace; do not copy it onto either phone.

Controller Ed25519 host fingerprint, read through that pinned authenticated session:

```text
SHA256:n2lBZfTgzTDHK5RL7xU1Qp9nx31nSRVEouP4VW4p8LA
```

This is a server identity, not a client authorization credential.

## Phone-to-phone development routes

Preferred transport is Tailscale; LAN is the origin fallback while the controller is on the same Wi-Fi. These are normal Termux OpenSSH connections, not Tailscale SSH. No public listener, router forwarding, exit node, or tailnet policy change is needed.

On the controller, after verifying the origin's actual account and host key and provisioning a dedicated development key, use this template in `~/.ssh/config`. Replace `ORIGIN_TERMUX_USER` with trusted device output. The named key is a proposed path, not an existing key.

```sshconfig
Host termux-origin termux-origin-lan
    User ORIGIN_TERMUX_USER
    Port 8022
    IdentityFile ~/.ssh/dev-to-origin_ed25519
    IdentitiesOnly yes
    PubkeyAuthentication yes
    PasswordAuthentication no
    KbdInteractiveAuthentication no
    StrictHostKeyChecking yes
    HostKeyAlias termux-hub
    ForwardAgent no
    ConnectTimeout 10
    ServerAliveInterval 20
    ServerAliveCountMax 3

Host termux-origin
    HostName 100.91.23.64

Host termux-origin-lan
    HostName 10.0.0.208
```

Pin the trusted origin host key under alias `termux-hub` in this client's known-hosts file. Both routes must resolve to that independently verified key. Network `ssh-keyscan` output is only a candidate until compared with trusted console output; never disable host-key checking to complete bootstrap.

Once origin access exists, the reciprocal template on the origin is:

```sshconfig
Host termux-controller
    HostName 100.101.176.63
    User u0_a243
    Port 8022
    IdentityFile ~/.ssh/dev-to-controller_ed25519
    IdentitiesOnly yes
    PubkeyAuthentication yes
    PasswordAuthentication no
    KbdInteractiveAuthentication no
    StrictHostKeyChecking yes
    HostKeyAlias b160v-1
    ForwardAgent no
    ConnectTimeout 10
    ServerAliveInterval 20
    ServerAliveCountMax 3
```

Verify the controller fingerprint above through the established trusted route before pinning it on the origin. Each phone keeps its own private client key; only the corresponding public key is added to the destination's `~/.ssh/authorized_keys`. Preserve existing entries. Do not claim the reverse route works until tested from the origin itself.

## What still blocks origin authentication

The controller's `.ssh` directory currently contains only `authorized_keys`: no outbound client key, config or stored origin host key was present. The workspace has an authenticated controller profile only. We have not guessed the origin's `u0_a...` account from a screenshot or tried the controller identity against the origin.

Obtain these from the origin's trusted Termux session or an already-authorized recovery channel:

```sh
whoami
id
ssh-keygen -lf "$PREFIX/etc/ssh/ssh_host_ed25519_key.pub"
cat "$PREFIX/etc/ssh/ssh_host_ed25519_key.pub"
```

Then provision a dedicated client key on each initiating phone and authorize its public key on the other phone, preserving existing permissions and keys. Do not reuse the controller's restricted automation key for a development shell.

Existing ADB on the controller reports `emulator-5554`, but that target has the **same kernel boot ID as the controller** and LAN address `10.0.0.35`. It is the controller itself, **not** the broken-screen origin. It does not provide origin recovery. This ADB build also reports that mDNS discovery is unsupported. No pairing or new ADB connection was attempted.

A genuinely origin-connected, already-authorized USB or wireless ADB channel can forward a separate local port:

```sh
adb -s ORIGIN_ADB_SERIAL forward tcp:18022 tcp:8022
ssh -p 18022 ORIGIN_TERMUX_USER@127.0.0.1
```

Forwarding is transport only: it does not reveal a trusted SSH identity, authorize a client key, or grant access to Termux's private data. Do not assume `adb shell` or `run-as com.termux` can enter the Termux account on a stock phone. With a broken screen and no existing authenticated SSH/ADB path, a trusted device interaction or physical recovery is the remaining bootstrap edge.

## Development shell versus controller automation

[`provision-secondary.sh`](../../scripts/termux/devices/provision-secondary.sh) generates `tmx_controller_ed25519` for a forced-command origin entry. That entry invokes `tmx-ctl.sh`, disables PTY and forwarding, and is not an unrestricted collaborative development shell. Keep its restrictions intact; use a separate authorized development key if a real interactive shell is intended.

Do not rerun full secondary provisioning merely to add an SSH route: it also changes packages, SSH configuration, boot scripts and jobs. Do not republish or overwrite the origin bridge manifest. See [secondary provisioning](SECONDARY-NODE-PROVISIONING.md), [device identity](DEVICE-IDENTITY.md), and the [hub runbook](termux-b160v-hub-runbook.md).

## Acceptance check

From each initiating phone, run the relevant alias with `BatchMode=yes`, then confirm `id -un`, `uname -s`, and `getprop ro.product.model`. A banner proves only transport; an authenticated command proves login. Verify origin via Tailscale first and LAN second, then origin-to-controller separately. Record any forced-command response as restricted automation, not a full shell.

For file copy, `scp` uses uppercase `-P` for an explicit port and `sftp` uses `-P`; aliases above already supply port `8022`. Keep separate Git worktrees/branches for simultaneous development rather than concurrent writes into one checkout. These workflow recommendations do not change collaborator roles or repository permissions.

## Repository context

The owner referenced PRs #763 and #764. Their current contents/status and whether Antigravity Scout shared its material were not established by these device checks. No PR, comment, collaborator or role changes were made. The route record is local and does not claim upstream publication.
