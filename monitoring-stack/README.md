# Monitoring Stack Add-on

Grafana + Prometheus + Blackbox Exporter + **conntrack_exporter** in one Home Assistant add-on. Pairs with **AP Traffic Monitor** in this repository.

## Services

| Component | Port | UI |
|-----------|------|-----|
| Grafana | 3001 (ingress) | Add-on **Open Web UI** |
| Prometheus | 9090 | `http://<ha-host>:9090` |
| Blackbox Exporter | 9115 | `http://<ha-host>:9115/metrics` |
| Conntrack exporter | 9095 | `http://<ha-host>:9095/metrics` |

## Configuration

| Option | Default | Description |
|--------|---------|-------------|
| `grafana_admin_password` | `admin` | Change on first install |
| `blackbox_http_targets` | `https://www.google.com` | URLs probed via Blackbox (HTTP 2xx) |
| `blackbox_icmp_targets` | `[]` | Hosts for ICMP probes |
| `scrape_ap_traffic` | `true` | Add AP Traffic Monitor URL to HTTP probes |
| `ap_traffic_monitor_url` | `http://127.0.0.1:3000` | AP add-on status page |
| `scrape_telegraf` | `false` | Scrape Telegraf Monitor (`127.0.0.1:9273/metrics`) |
| `telegraf_prometheus_port` | `9273` | Must match Telegraf add-on `prometheus_port` |
| `scrape_conntrack` | `true` | Scrape conntrack_exporter (`127.0.0.1:9095`) |
| `conntrack_port` | `9095` | conntrack_exporter listen port |
| `conntrack_scrape_interval` | `60` | How often exporter reads `/proc/net/nf_conntrack` (seconds) |
| `prometheus_retention_time` | `15d` | TSDB retention |
| `custom_prometheus_jobs` | empty | Extra YAML appended to `prometheus.yml` |

## Grafana

- Login: `grafana_admin_user` / `grafana_admin_password`
- **Prometheus** datasource is auto-provisioned (`http://127.0.0.1:9090`)
- Import dashboards from [grafana.com](https://grafana.com/grafana/dashboards/) (e.g. Blackbox Exporter **7587**, Prometheus **3662**)

## Example Prometheus queries

```promql
probe_success{job="blackbox_http"}
probe_http_duration_seconds{job="blackbox_http"}
```

Conntrack (flow table; complements AP Traffic Monitor per-client MQTT):

```promql
{job="conntrack"}
```

Use **Explore** in Grafana and filter metric names containing `conntrack` or `nf_conntrack` after the first scrape.

## Architectures

**aarch64** and **amd64** only (Grafana/Alpine package availability).
