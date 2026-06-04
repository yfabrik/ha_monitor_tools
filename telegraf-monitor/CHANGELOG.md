# Changelog

## 1.0.0

- Initial release: Telegraf from Alpine `edge/community`
- Prometheus metrics endpoint (`prometheus_client` on port 9273)
- Host metrics (CPU, mem, disk, net, processes) with `host_pid`
- Optional InfluxDB v2 and MQTT outputs
- HTTP probes for AP Traffic Monitor and custom URLs
- `custom_config` for extra inputs/outputs
