# Telegraf Monitor

Collects host and probe metrics with [Telegraf](https://www.influxdata.com/time-series-platform/telegraf/) and exposes them for **Prometheus** (and optionally InfluxDB or MQTT).

## Prometheus

Metrics are served at:

`http://<host>:9273/metrics`

Add a scrape job in **Monitoring Stack** (enable **Scrape Telegraf**) or paste into `custom_prometheus_jobs`:

```yaml
  - job_name: telegraf
    static_configs:
      - targets: ['127.0.0.1:9273']
```

## Grafana

Use the Prometheus datasource from **Monitoring Stack**. Example queries:

- `rate(cpu_usage_idle[5m])`
- `mem_available_percent`
- `http_response_response_time`

## InfluxDB

Enable **Send to InfluxDB**, set URL/token/org/bucket. Works with the InfluxDB add-on or external InfluxDB 2.x.

## MQTT

Optional JSON publish to Mosquitto — not the same as AP Traffic Monitor’s per-client WAN sensors.

## Custom plugins

Append TOML in **Custom Telegraf config**, for example:

```toml
[[inputs.ping]]
  urls = ["192.168.99.1"]
```

Restart the add-on after changing options.
