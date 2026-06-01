#!/command/with-contenv bashio
# shellcheck shell=bash
# Legacy entrypoint — s6 runs rootfs/etc/services.d/ap-traffic/run instead.
exec /etc/services.d/ap-traffic/run "$@"