# Monitoring Stack

See [README.md](README.md) in this folder and the [repository README](../README.md).

## Ports (host network)

| Service | Default port |
|---------|----------------|
| Grafana (ingress) | 3001 |
| Prometheus | 9090 |
| Blackbox Exporter | 9115 |
| Conntrack exporter | 9095 |

AP Traffic Monitor uses port **3000** for its web UI — Grafana is on **3001** to avoid a conflict.
