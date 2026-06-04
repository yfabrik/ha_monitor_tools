# Zabbix Full Monitor

This add-on runs a full Zabbix stack with persistent state under `/data/zabbix`.

## Components

- MariaDB (`127.0.0.1:3306`, internal only)
- Zabbix Server (`10051`)
- Zabbix Agent 2 (`10050`)
- Zabbix Web UI (`8080`, ingress)

## First start

1. Start add-on.
2. Open Web UI.
3. Login with default Zabbix credentials (`Admin` / `zabbix`) after initial setup.
4. Change credentials immediately.

## Agent checks

Use `custom_userparameters` for extra keys:

```text
UserParameter=ha.api.health,curl -fsS http://127.0.0.1:8123/ >/dev/null && echo 1 || echo 0
UserParameter=ap.monitor.health,curl -fsS http://127.0.0.1:3000/ >/dev/null && echo 1 || echo 0
```

## Notes

- This add-on is heavier than Telegraf/Prometheus.
- For external agents, point them to Home Assistant IP on port `10051`.
