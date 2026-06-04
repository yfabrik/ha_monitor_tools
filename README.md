# AP & Monitoring — Home Assistant Add-on Repository

Five add-ons in one repo:

| Add-on | Purpose |
|--------|---------|
| **AP Traffic Monitor** | WAN bytes / flows for Wi‑Fi AP clients (conntrack + MQTT) |
| **Monitoring Stack** | Grafana + Prometheus + Blackbox + Conntrack exporter |
| **Netdata Monitor** | Real-time host/network dashboards (Netdata) |
| **Telegraf Monitor** | Metrics agent (Prometheus / InfluxDB / MQTT) |
| **Zabbix Full Monitor** | Full Zabbix stack (web UI + server + DB + agent) |

DNS / domain history stays on **Pi-hole**; AP Traffic Monitor covers bandwidth and flow logs.

---

## AP Traffic Monitor

Monitor **WAN traffic** for devices on your **Hassio Access Point** Wi‑Fi.
## Requirements

- Home Assistant OS (or Supervised) with the Add-on store
- [Hassio Access Point](https://github.com/ex-ml/hassio-access-point) running on `wlan0` (or your chosen interface)
- AP clients with **internet access** (`client_internet_access: true` and working NAT to your uplink)
- **`client_dns_override`** pointing to Pi-hole (DNS is not duplicated here)
- **Mosquitto** add-on and the **MQTT** integration enabled in Home Assistant
- Raspberry Pi 4 / HA Yellow with **4 GB RAM** recommended

## Build base image

This add-on is built on the community Alpine base [`ghcr.io/hassio-addons/base/{arch}`](https://github.com/hassio-addons/addon-base) (not the Home Assistant Python image).

**ntopng is not used** — it is not packaged for Alpine on the Pi. Traffic is accounted via the kernel **conntrack** table (`conntrack-tools` + `/proc/net/nf_conntrack`), which works well for NAT’d AP clients with WAN access.

## Install

1. Copy or clone this folder to your machine, or publish the repo to GitHub.
2. In Home Assistant: **Settings → Add-ons → Add-on store → ⋮ → Repositories**
3. Add the repository URL (or use a local Samba share path for development builds).
4. Install any of: **AP Traffic Monitor**, **Monitoring Stack**, **Netdata Monitor**, **Telegraf Monitor**, **Zabbix Full Monitor**.
5. Start **Hassio Access Point** first, then **AP Traffic Monitor**; other add-ons are optional.

### Local repository (Samba / dev)

Place this repository on the HA host (e.g. `/addons/ha-ap-traffic-monitor/`) and add that path as a local add-on repository in Supervisor.

## Configuration

| Option | Default | Description |
|--------|---------|-------------|
| `ap_interface` | `wlan0` | Same as Access Point `interface` |
| `ap_subnet_cidr` | `192.168.99.0/24` | AP LAN CIDR — used to classify WAN vs local |
| `ap_gateway_ip` | `192.168.99.1` | Excluded from client stats |
| `dhcp_leases_file` | `/var/lib/misc/dnsmasq.leases` | dnsmasq leases for MAC / hostname |
| `poll_interval_sec` | `30` | MQTT / ntopng poll interval |
| `flow_log_retention_days` | `7` | WAN flow SQLite retention |
| `web_port` | `3000` | Built-in status page (ingress) |
| `max_tracked_flows` | `5000` | Max conntrack entries processed per poll |
| `enable_sni_sensors` | `false` | Not available with conntrack backend (use Pi-hole for names) |
| `mqtt_broker` | `homeassistant.local` | Mosquitto hostname |
| `mqtt_topic_prefix` | `ap_traffic` | Topic prefix |

### Friendly device names

Create `/data/device_map.json` on the add-on (Supervisor → AP Traffic Monitor → Open Web UI / Samba `addon_data`):

```json
{
  "aa:bb:cc:dd:ee:ff": "Living Room Tablet",
  "192.168.99.12": "Guest Phone"
}
```

## Home Assistant entities

Per Wi‑Fi client (MQTT discovery):

- WAN download / upload (Mbit/s)
- WAN bytes today (down / up)
- WAN active flows
- Optional: WAN top SNI (hostname from TLS, not DNS)

Global:

- AP active clients
- AP WAN total download / upload

Sensor attributes include `wan_top_remotes` and `last_wan_remote` from the flow log.

## Pi-hole + this add-on

| Question | Use |
|----------|-----|
| Which domain did a device query? | Pi-hole (HA integration) |
| How much data did it use on the internet? | AP Traffic Monitor |
| Which remote IP / SNI? | AP Traffic Monitor (flow log / optional SNI sensor) |

Use the same client IP or MAC to correlate dashboards.

## Ingress / web UI

Open the add-on **Open Web UI** for a simple live table (per-client WAN speeds and bytes). Ingress uses port `3000`. Full flow history is in `/data/flows.db` on the add-on.

## AppArmor

The add-on ships `apparmor.txt` with `apparmor: true`. If something fails after install:

1. Check **Settings → System → Logs** for `apparmor="DENIED"`.
2. Temporarily add `complain` to subprofile lines in `apparmor.txt`, rebuild, reproduce, then add missing paths.
3. Do **not** disable AppArmor in production unless debugging.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| Interface not ready | Start **Hassio Access Point** before this add-on |
| No MQTT entities | Enable Mosquitto + MQTT integration; check broker host/password |
| Zero WAN bytes | Confirm `client_internet_access` and NAT; verify `ap_subnet_cidr` matches AP |
| No hostnames | Check `dhcp_leases_file` path; add `device_map.json` |
| No clients / zero bytes | Confirm `client_internet_access` and that `nf_conntrack` is enabled on the host |
| `conntrack -L` permission errors | Add-on needs `NET_ADMIN`/`NET_RAW`; check AppArmor denials in logs |
| `unable to exec bashio` / `bashio\r` | Rebuild **v1.0.2+** (CRLF + s6 `services.d` fix); do not use old `CMD /run.sh` image |

## Security

- Uses `host_network`, `NET_ADMIN`, and `NET_RAW` for capture.
- Do not expose ingress to the public internet.
- Flow database and stats may contain remote IPs and SNI hostnames.

## Monitoring Stack

Grafana (**ingress port 3001**), Prometheus (`9090`), Blackbox Exporter (`9115`), and Conntrack exporter (`9095`) on `host_network`.

- **Grafana**: Open Web UI → login with `grafana_admin_user` / `grafana_admin_password` (change default `admin`)
- **Prometheus** datasource is pre-provisioned
- **Blackbox** probes URLs/IPs from add-on options; enable **Probe AP Traffic Monitor** to watch `http://127.0.0.1:3000`

See [monitoring-stack/README.md](monitoring-stack/README.md) for options and example PromQL.

**RAM:** allow ~512 MB–1 GB extra beyond Home Assistant for this stack on a Pi.

**Port note:** AP Traffic Monitor uses **3000**; Grafana uses **3001** so both can run together.

---

## Netdata Monitor

Live system and network charts via **Netdata** on port **19999** (ingress).

- No extra database setup — open **Open Web UI** after start
- Optional **Netdata Cloud** claim (`enable_cloud_claim` + token/rooms)
- On Pi, keep `retention_mb` at **256** or lower if memory is tight

See [netdata-monitor/README.md](netdata-monitor/README.md).

---

## Telegraf Monitor

**Telegraf** collects host metrics and HTTP probe stats, exposed on **`http://<host>:9273/metrics`** for Prometheus.

- Enable **Scrape Telegraf** in **Monitoring Stack** (v1.0.1+) to auto-add the scrape job
- Optional InfluxDB v2 or MQTT output
- Default HTTP probe: AP Traffic Monitor on port 3000

See [telegraf-monitor/README.md](telegraf-monitor/README.md).

---

## Zabbix Full Monitor

Runs **Zabbix Web UI + Server + MariaDB + Agent 2** in one add-on.

- Web UI on **8080** (ingress)
- Zabbix server on **10051**
- Agent passive checks on **10050**

See [zabbix-monitor/README.md](zabbix-monitor/README.md).

| Add-on | Port |
|--------|------|
| AP Traffic Monitor | 3000 |
| Grafana | 3001 |
| Prometheus | 9090 |
| Blackbox | 9115 |
| Conntrack exporter | 9095 |
| Telegraf (metrics) | 9273 |
| Zabbix Web UI | 8080 |
| Zabbix Server | 10051 |
| Zabbix Agent 2 | 10050 |
| Netdata | 19999 |

---

## License

MIT (see [LICENSE](LICENSE)).