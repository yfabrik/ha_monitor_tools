# Changelog

## 1.0.2

- Fix startup: use s6 `services.d` + `#!/command/with-contenv bashio` (fixes `bashio\r` / exec errors)
- Strip CRLF at image build; add `.gitattributes` for LF on shell scripts
- `startup: services` (hassio-addons base `/init` entrypoint)

## 1.0.1

- Replace ntopng (unavailable on Alpine) with **conntrack** backend + built-in web UI
- Base image: `ghcr.io/hassio-addons/base/{arch}`
- Config renames: `web_port`, `max_tracked_flows` (remove old `ntopng_*` options if upgrading)

## 1.0.0

- Initial release (ntopng-based; superseded on Alpine/Pi)
