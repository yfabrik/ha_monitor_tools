# Zabbix Full Monitor

Home Assistant add-on running a full **Zabbix stack**:

- Zabbix Server
- Zabbix Web UI
- MariaDB (embedded)
- Zabbix Agent 2

## Features

- Web UI on port **8080** (ingress enabled)
- Zabbix Server listener on **10051**
- Zabbix Agent 2 listener on **10050**
- Embedded MariaDB auto-initialized on first start
- Optional agent active checks (`server_active`)
- Optional `UserParameter` metrics (`custom_userparameters`)

## Requirements

- Home Assistant OS or Supervised
- No external database needed

## Port

| Service | Port |
|---------|------|
| Zabbix Web UI | **8080** |
| Zabbix Server | **10051** |
| Zabbix Agent 2 | **10050** |

## Key options

| Option | Default | Description |
|--------|---------|-------------|
| `db_name` | `zabbix` | MariaDB database name |
| `db_user` | `zabbix` | MariaDB user for Zabbix |
| `db_password` | `zabbix` | MariaDB password for Zabbix user |
| `db_root_password` | `root` | MariaDB root password |
| `zabbix_server_port` | `10051` | Zabbix server trapper/listen port |
| `listen_ip` | `0.0.0.0` | Bind address for passive checks |
| `server` | `127.0.0.1,0.0.0.0/0` | Allowed passive pollers for agent |
| `server_active` | empty | Active check target(s), e.g. `192.168.1.10:10051` |
| `hostname` | `homeassistant` | Must match host in Zabbix frontend |
| `listen_port` | `10050` | Agent listen port |
| `custom_userparameters` | empty | Add `UserParameter=` lines |
| `custom_config` | empty | Extra Zabbix Agent 2 directives |

## Install

1. Reload add-on store.
2. Install **Zabbix Full Monitor**.
3. Set DB credentials if you don't want defaults.
4. Start add-on and open **Open Web UI**.
5. Complete Zabbix frontend setup (defaults already generated).

## Architectures

`aarch64` and `amd64`.
