# Changelog

## 2.0.3

- Fix schema import for Alpine `zabbix-setup` layout (`.sql` files instead of only `.sql.gz`)
- Search multiple MySQL schema directories and support both split and single-file schema formats

## 2.0.0

- Convert add-on from agent-only to full stack:
  - MariaDB
  - Zabbix Server
  - Zabbix Web UI (nginx + php-fpm)
  - Zabbix Agent 2
- Ingress UI on port `8080`
- Embedded database initialization and automatic schema import

## 2.0.1

- Fix DB connectivity race/error `[2002] Can't connect to server on '127.0.0.1'`
- Use `localhost` for Zabbix DB host and ensure MariaDB TCP listener on `127.0.0.1:3306`

## 2.0.2

- Fix boot loop on empty DB: robust Zabbix schema import before server start
- Validate `users` table exists after import and fail fast with explicit log if schema files are missing

## 1.0.0

- Initial release: Zabbix Agent 2 from Alpine `edge/community`
- Passive checks on port `10050` with `host_network`
- Optional active checks via `server_active`
- Optional user parameters and custom config snippets
