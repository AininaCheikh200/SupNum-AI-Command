# Networking & Resilience — how the hub serves workers, and what happens when things break

This is the operator guide for connecting worker laptops to the hub and keeping
the demo alive through outages. Read it before the event.

---

## 1. The rule that cannot be broken

**Workers connect outbound to the hub. The hub is never exposed to the public
internet.** No router port forwarding, no public DNS, no UPnP. Everything below
is a private network.

---

## 2. Ways to connect workers (ranked)

### Option A — Tailscale (recommended)

Works across different Wi-Fi networks, mobile hotspots and even different cities.
Each machine gets a private `100.x.y.z` address and a MagicDNS name.

```
Hub:     tailscale up         → hub.tailnet-name.ts.net
Worker:  tailscale up
Worker:  supnum-worker enroll --hub https://hub.tailnet-name.ts.net --token <token>
```

Pros: no firewall changes, encrypted, works on any network, stable name.
Cons: both machines must be logged into the same tailnet.

### Option B — Same Wi-Fi / LAN (simplest, event night)

```
# On the hub, bind to all interfaces (not 127.0.0.1):
uvicorn app.main:app --host 0.0.0.0 --port 8787

# Find the hub's LAN IP:
#   Windows: ipconfig  → IPv4 Address (e.g. 192.168.1.42)
#   Linux:   ip -4 addr show
#   macOS:   ipconfig getifaddr en0

# On the worker:
supnum-worker enroll --hub http://192.168.1.42:8787 --token <token> --allow-insecure-http
```

Windows firewall (run once, as Administrator):

```powershell
New-NetFirewallRule -DisplayName "SUPNUM Bridge 8787" -Direction Inbound `
  -Protocol TCP -LocalPort 8787 -Action Allow -Profile Private
```

Pros: no extra software, lowest latency.
Cons: same network only; guest Wi-Fi may isolate clients (AP isolation) — test
early; IP may change unless you reserve it.

### Option C — Phone hotspot

Same as LAN but the hub and workers join the hotspot. Turn off client isolation
if the phone allows it; otherwise use Tailscale over the hotspot.

### Option D — WSL2 (hub runs inside WSL2)

WSL2 has its own virtual network. Windows → WSL works by default, but **other
machines cannot reach WSL2 directly** unless you forward the port:

```powershell
# Run as Administrator. Replace 192.168.1.42 with the Windows LAN IP.
netsh interface portproxy add v4tov4 listenaddress=0.0.0.0 listenport=8787 `
  connectaddress=(wsl hostname -I).Trim() connectport=8787
New-NetFirewallRule -DisplayName "SUPNUM WSL 8787" -Direction Inbound `
  -Protocol TCP -LocalPort 8787 -Action Allow -Profile Private
```

WSL2's IP changes on reboot — re-run the portproxy after a restart, or use
Tailscale inside WSL2 (then no portproxy is needed).

### Option E — Offline / no network at all

For a stage demo with no network, run the hub and worker on the **same machine**:

```bash
# terminal 1
cd services/bridge
SUPNUM_BRIDGE_ADMIN_TOKEN=admin-test SUPNUM_ENROLLMENT_TOKEN=enroll-test \
  uvicorn app.main:app --host 127.0.0.1 --port 8787

# terminal 2
cd workers/daemon
python -m supnum_worker enroll --hub http://127.0.0.1:8787 \
  --token enroll-test --data-dir ./data --allow-insecure-http --write-config
python -m supnum_worker run --data-dir ./data --allow-insecure-http
```

This is the *guaranteed* demo path: no provider, no router, no Wi-Fi.

### Option F — TLS on the LAN (optional)

Put Caddy in front of the bridge and use its internal CA:

```
hub.tailnet-name.ts.net {
    reverse_proxy 127.0.0.1:8787
}
```

Install Caddy's root certificate on worker machines. With Tailscale, Caddy can
obtain a real certificate for the `*.ts.net` name.

---

## 3. Which URL do workers use?

| Situation | Hub URL | Flag |
|---|---|---|
| Same machine | `http://127.0.0.1:8787` | `--allow-insecure-http` |
| LAN + plain HTTP | `http://192.168.1.42:8787` | `--allow-insecure-http` |
| Tailscale + HTTP | `http://hub.tailnet.ts.net:8787` | `--allow-insecure-http` |
| Tailscale/Caddy + TLS | `https://hub.tailnet.ts.net` | none |

Never use `localhost` on a different machine — it points at the worker itself.

---

## 4. Outage playbook (every case)

| Failure | What breaks | What the system already does | What you do |
|---|---|---|---|
| **Provider down / rate-limited** | Model calls | Router cools the model down and picks the next candidate; free ladder first | Nothing if a fallback exists; or switch `model_alias` explicitly |
| **All providers down** | Real coding tasks | Jobs fail honestly with a failure code; nothing is faked | Demo the local execution path (Option E) |
| **Internet down, LAN up** | Provider + Tailscale | Bridge ↔ worker still works on the LAN | Switch workers to the LAN URL; demo local jobs |
| **Wi-Fi down entirely** | Everything distributed | Worker outbox keeps results; hub state is durable | Run the same-machine demo; reconnect and the outbox flushes |
| **Hub crashes** | Control plane | SQLite WAL + durable outbox; worker keeps retrying with backoff | Restart the bridge; workers reconnect automatically |
| **Worker crashes mid-job** | One job | Lease expires; hub marks the job recoverable; outbox survives | Restart worker; re-lease or retry the job |
| **Worker offline > lease** | Lease | Job lease expires; hub can re-queue it | `POST /v1/jobs/{id}/retry` |
| **Duplicate completion** | Job state | Completion is idempotent | Nothing |
| **Power loss** | Everything | State is on disk; outbox on disk | Restore power; start bridge then workers |
| **Disk full** | Bridge writes | Disk check on worker; SQLite errors surface | Free space; backups are small |
| **Clock skew** | Lease timestamps | Timestamps are UTC ISO-8601 | Sync NTP on hub and workers |
| **Token leak** | Auth | Tokens are hashed; revocation is immediate | Revoke the worker; rotate the admin token |
| **Wrong network (AP isolation)** | Workers can't reach hub | Enroll fails fast with a clear error | Use Tailscale or the hotspot |
| **Windows firewall blocks 8787** | Workers can't reach hub | Connection refused/timeout | Add the firewall rule above |
| **WSL2 IP changed** | Workers can't reach hub | n/a | Re-run portproxy or use Tailscale in WSL |

### Recovery order

1. Start the **bridge** (`/health` must be `ok`).
2. Start **workers** (`supnum-worker run`). They re-enroll only if credentials
   are missing; otherwise they reconnect.
3. Check `/ready` and `/v1/system`.
4. Flush is automatic: workers retry buffered results while idle.
5. If a job is stuck, `POST /v1/jobs/{id}/retry` or cancel it.

---

## 4b. Adding a second worker (the bootstrap token is single-use)

Mint a new token from the hub:

```bash
curl -X POST http://<hub-ip>:8787/v1/admin/enrollment-tokens \
  -H "Authorization: Bearer <SUPNUM_BRIDGE_ADMIN_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"label":"laptop-2"}'
```

The response contains `token` once; use it on the second laptop:

```bash
python -m supnum_worker enroll --hub http://<hub-ip>:8787 \
  --token <NEW_TOKEN> --data-dir ./data --allow-insecure-http --write-config
python -m supnum_worker run --data-dir ./data --allow-insecure-http
```

Both workers appear in `GET /v1/admin/workers` and can lease jobs independently.

## 5. Backups (do this hourly during the event)

SQLite is safe to copy with `VACUUM INTO` while the bridge runs:

```bash
python scripts/backup_bridge.py --db data/bridge.db --out backups/
```

- Keep the last N backups; copy one to a USB drive and one to another machine.
- Restore = stop bridge, replace `bridge.db`, start bridge. Test it once before
  the event and time it.
- Back up `.env` separately (it contains secrets) — never into Git.

---

## 6. Speed checklist

- Run the bridge and DB on the hub's local disk (WSL2 filesystem, not `/mnt/c`).
- Keep `SUPNUM_DATABASE_URL` unset (SQLite) unless you truly need Postgres.
- Use the **local execution mode** for the demo — zero network/model latency.
- Keep the router ladder free-first; the fastest healthy model wins (EWMA).
- Poll interval 5 s, heartbeat 20 s, lease 90 s (defaults) are tuned for ~30 workers.
- Reuse connections: the worker and OpenHands adapters keep a single HTTP client.
- Bound every call: bridge 30 s proxy timeout, worker HTTP timeout, job deadline.
- For 8–12 parallel jobs, watch RAM and SQLite write contention; SQLite WAL is
  fine for this scale. Add Postgres only if measured contention appears.

---

## 7. Pre-event network test (5 minutes)

```bash
# On the hub
curl http://127.0.0.1:8787/health
curl http://<hub-lan-ip>:8787/health          # from another machine

# On each worker
ping <hub-lan-ip>
curl http://<hub-lan-ip>:8787/health
supnum-worker enroll --hub http://<hub-lan-ip>:8787 --token <token> --allow-insecure-http
supnum-worker run --data-dir ./data --allow-insecure-http --once --json
```

If the last command reports `jobs_executed` or `stop_reason: once` with the hub
reachable, the network path is good.
