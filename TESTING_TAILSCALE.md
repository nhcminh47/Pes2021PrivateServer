# Testing the PES 2021 emulator over Tailscale

## Current scope and honest status

This patch makes the existing emulator configurable and reachable through a
Tailscale IPv4 address. Automated checks cover configuration, server-list IP
encoding, STUN response shape, container build, HTTP health, and TCP/UDP process
reachability. They do **not** prove PES login, Friendly Lobby, matchmaking, or
1v1 gameplay.

Upstream currently implements heuristic auth/EULA/server-list responses and a
minimal STUN responder. It has no room/lobby state model, opponent exchange, or
verified gameplay relay. Two licensed PES 2021 v1.07.02 clients are required to
find the next protocol blocker.

## Endpoint and port inventory

| Purpose | Transport | Default bind/port | Advertised or redirected |
| --- | --- | --- | --- |
| ConnectGate/auth/server list | TCP | container `BIND_HOST:TCP_PORT` (`0.0.0.0:10000`) | host `TCP_ADVERTISE_PORT` (`5739`) maps to it and is encoded in the server list |
| STUN binding | UDP | `BIND_HOST:UDP_PORT` (`0.0.0.0:5730`) | host mapping includes `pes21-x64-stun.cs.konami.net` |
| Development HTTP API/health | TCP HTTP | `BIND_HOST:HTTP_PORT` (`0.0.0.0:5000`) | `/healthz`, `/api/system/maintenance`, `/api/myclub/userdata`, `/api/myclub/squad` |
| Konami gate hostname | DNS/hosts | n/a | `pes21-x64-gate.cs.konami.net` -> server Tailscale IP |
| Konami PC service hostname | DNS/hosts | n/a | `pes21-pc.konamionline.com` -> server Tailscale IP |

The three hostnames above come from the current research setup, not a complete
packet capture. The upstream README also mentions UDP 5730-5739 or 3478, but
the code only implements UDP 5730. Compose exposes the game's expected TCP
5739 and maps it to the emulator's internal TCP 10000. Capture
DNS plus TCP/UDP traffic from a real client before adding more mappings or ports.

## Server setup on Windows

1. Install Tailscale and Docker Desktop. Invite both PCs to the same tailnet.
2. On the server PC, run `tailscale ip -4` and copy the `100.x.y.z` address.
3. Copy `.env.example` to `.env` and replace the example address. Explicit
   `TAILSCALE_ADVERTISE_IP` is recommended because a container cannot reliably
   enumerate the Windows host's Tailscale adapter.
4. Allow inbound TCP 5739, UDP 5730, and optionally TCP 5000 in Windows
   Firewall for the Tailscale network profile.
5. Start the stack with `docker compose up --build`.
6. From the server PC, run:

   ```powershell
   python scripts/diagnose.py --host 127.0.0.1
   ```

## Friend/client setup and rollback

On the friend PC, first verify the VPN path:

```powershell
tailscale ping 100.x.y.z
tailscale status
python scripts/diagnose.py --host 100.x.y.z
```

`tailscale ping` reports `direct` when a peer-to-peer path was established and
mentions a DERP region when traffic is relayed. DERP is functional but can add
latency. The diagnostic only confirms the emulator processes respond.

Open PowerShell as Administrator in the repository directory and install the
reversible hosts block:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/client-hosts.ps1 -ServerIp 100.x.y.z
```

Rollback is:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/client-hosts.ps1 -Rollback
```

The script only replaces the marked `PES2021-TAILSCALE` block and then flushes
the DNS cache. It does not alter the game executable.

## Two-client test flow

1. Confirm both client PCs can `tailscale ping` the server and each other.
2. Start the server stack and keep `docker compose logs -f` visible.
3. Apply the hosts override on both clients and verify each name with
   `Resolve-DnsName pes21-x64-gate.cs.konami.net`.
4. Start PES 2021 v1.07.02 and attempt online login on client A, then client B.
5. If both reach Friendly Match Lobby, create a room on A and try to join on B.
6. Record the exact last successful screen, timestamp, client IPs, and server
   log lines. Do not treat reaching the main menu as proof of lobby/gameplay.
7. If it fails, capture DNS, TCP 5739, UDP 5730, and any other new destination
   with Wireshark. A useful display filter is:

   ```text
   dns or tcp.port == 5739 or udp.port == 5730
   ```

8. Compare advertised addresses in decoded packets. Player endpoints should use
   each player's reachable Tailscale `100.64.0.0/10` address for this MVP, not a
   home-LAN `192.168.x.x` address. The current code only controls the central
   server address and the STUN-observed source; opponent endpoint exchange is a
   known unimplemented area.

## Expected evidence and likely blockers

- `docker compose ps` shows API healthy and all three long-running services up.
- `/healthz` means the API process is alive only.
- A successful STUN diagnostic means one binding request/response works only.
- Login may still fail because Steam ticket validation is placeholder logic and
  upstream packet handling is heuristic.
- Friendly Lobby create/join is expected to require additional protocol work.
- 1v1 is unverified until two real clients enter a match and exchange gameplay
  packets successfully.
