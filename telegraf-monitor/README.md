# Telegraf Monitor

Home Assistant add-on that runs **Telegraf** on the host network to collect system metrics and optional HTTP probes, then exposes them for **Prometheus** scraping.

## Features

| Output | Default | Use case |
|--------|---------|----------|
| **Prometheus** | On (`:9273/metrics`) | Monitoring Stack / Grafana |
| **InfluxDB v2** | Off | Long-term TSDB |
| **MQTT** | Off | Custom automations |

| Input | Default | Use case |
|-------|---------|----------|
| **Host** | On | CPU, RAM, disk, network (needs `host_pid`) |
| **HTTP probes** | On | AP Traffic Monitor at `http://127.0.0.1:3000/` |

## Requirements

- Home Assistant OS or Supervised
- **host_network** — metrics and probes use localhost ports
- For host CPU/RAM: **`host_pid: true`** (enabled by default)
- Optional: **Monitoring Stack** add-on with **Scrape Telegraf** enabled

## Port

| Service | Port |
|---------|------|
| Prometheus metrics | **9273** |

Does not conflict with AP Traffic (`3000`), Grafana (`3001`), Prometheus (`9090`), Blackbox (`9115`), or Netdata (`19999`).

## Options

| Option | Default | Description |
|--------|---------|-------------|
| `prometheus_port` | `9273` | `prometheus_client` listen port |
| `collection_interval` | `10s` | Agent interval |
| `enable_host_metrics` | `true` | Kernel/host inputs |
| `enable_http_probes` | `true` | `http_response` plugin |
| `http_probe_urls` | AP `3000` | URLs to probe |
| `enable_influxdb` | `false` | InfluxDB v2 output |
| `enable_mqtt_output` | `false` | MQTT JSON output |
| `custom_config` | empty | Extra TOML appended |

## Install

1. Reload the add-on store (same repo as AP Traffic Monitor).
2. Install **Telegraf Monitor** and **Rebuild**.
3. If using **Monitoring Stack**, enable **Scrape Telegraf** and rebuild that add-on too.
4. In Grafana (Monitoring Stack), query Prometheus for `cpu_*`, `mem_*`, `http_response_*`.

## Architectures

`aarch64` and `amd64` (Telegraf from Alpine `edge/community`).

## RAM

Telegraf is lighter than Netdata; ~50–150 MB typical on a Pi depending on plugins.

See [DOCS.md](DOCS.md) for PromQL examples and custom plugins.
