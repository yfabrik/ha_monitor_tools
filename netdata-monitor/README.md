# Netdata Monitor Add-on

Real-time dashboards for CPU, memory, disk, network, and containers on your Home Assistant host. Complements **AP Traffic Monitor** (per Wi‑Fi client WAN) and **Monitoring Stack** (Prometheus/Grafana).

## Access

| Item | Value |
|------|--------|
| Web UI (ingress) | Port **19999** |
| Default URL | Add-on **Open Web UI** |

## Configuration

| Option | Default | Description |
|--------|---------|-------------|
| `netdata_port` | `19999` | HTTP port (`host_network`) |
| `allow_from` | `127.0.0.1 *` | Who may open the dashboard |
| `memory_mode` | `dbengine` | Netdata DB mode |
| `retention_mb` | `256` | DB size cap (Pi: keep low) |
| `update_every` | `1` | Seconds between samples |
| `enable_cloud_claim` | `false` | Link node to Netdata Cloud |
| `claim_token` / `claim_rooms` | empty | From Netdata Cloud → Nodes → Add |

## Ports in this repository

| Add-on | Port |
|--------|------|
| AP Traffic Monitor | 3000 |
| Monitoring Stack (Grafana) | 3001 |
| Prometheus | 9090 |
| Blackbox | 9115 |
| **Netdata** | **19999** |

## Host metrics on HA OS

- **`host_pid: true`** — `/proc` is the host’s process list (required for stable monitoring)
- **`host_network: true`** — real interface traffic
- Disable **Protection mode** on this add-on if it still restarts or graphs are empty

If **`Starting Netdata on port 19999`** repeats every second, rebuild **v1.0.3+** (Netdata must run with `-D` so it stays in the foreground for s6).

If logs show `Cannot change directory to '/usr/share/netdata/web'`, rebuild **v1.0.2+** (Alpine installs the dashboard under `/usr/share/webapps/netdata`).

## Architectures

`aarch64` and `amd64` (Netdata from Alpine `edge/community`).
