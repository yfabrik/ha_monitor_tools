# Changelog

## 1.0.2

- Add **conntrack_exporter** (rickraven v0.3.0) on port `9095`
- Prometheus scrape job `conntrack` when `scrape_conntrack` is enabled
- `host_pid: true` so exporter reads host `/proc/net/nf_conntrack`

## 1.0.1

- Optional Prometheus scrape job for **Telegraf Monitor** (`scrape_telegraf`, port `9273`)

## 1.0.0

- Initial release: Prometheus, Blackbox Exporter, Grafana (s6 services)
- Pre-provisioned Prometheus datasource in Grafana
- Blackbox HTTP/ICMP probes; optional AP Traffic Monitor URL probe
