# Changelog

## 1.0.3

- Fix log spam / s6 restart loop: run Netdata with `-D` (foreground; do not fork)

## 1.0.2

- Fix startup failure on Alpine: web UI at `/usr/share/webapps/netdata` (not `/usr/share/netdata/web`)
- Symlink legacy web path in image; AppArmor allows webapps directory

## 1.0.1

- Add `host_pid` and `host_ipc` for real host metrics on HA OS
- Run as root; disable cgroup/tc plugins (often crash on HA OS)

## 1.0.0

- Initial release: Netdata from Alpine edge/community
- Persistent config under `/data/netdata`
- Optional Netdata Cloud claim
- Ingress on port 19999
