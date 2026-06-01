"""Load runtime configuration from /data/bridge.env written by run.sh."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


def _env_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _env_int(value: str | None, default: int) -> int:
    if value is None or value == "":
        return default
    return int(value)


@dataclass
class Config:
    ap_interface: str = "wlan0"
    ap_subnet_cidr: str = "192.168.99.0/24"
    ap_gateway_ip: str = "192.168.99.1"
    dhcp_leases_file: str = "/var/lib/misc/dnsmasq.leases"
    web_port: int = 3000
    max_tracked_flows: int = 5000
    poll_interval_sec: int = 30
    flow_log_retention_days: int = 7
    flow_log_interval_sec: int = 60
    enable_sni_sensors: bool = False
    mqtt_broker: str = "homeassistant.local"
    mqtt_port: int = 1883
    mqtt_username: str = ""
    mqtt_password: str = ""
    mqtt_topic_prefix: str = "ap_traffic"
    ignore_ips: set[str] = field(default_factory=set)
    debug: bool = False
    supervisor_token: str = ""

    @classmethod
    def from_env_file(cls, path: str = "/data/bridge.env") -> "Config":
        data: dict[str, str] = {}
        env_path = Path(path)
        if env_path.is_file():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                data[key.strip()] = value.strip()

        ignore = {data.get("AP_GATEWAY_IP", "192.168.99.1")}
        extra = data.get("IGNORE_IPS", "")
        for ip in extra.split(","):
            ip = ip.strip()
            if ip:
                ignore.add(ip)

        return cls(
            ap_interface=data.get("AP_INTERFACE", cls.ap_interface),
            ap_subnet_cidr=data.get("AP_SUBNET_CIDR", cls.ap_subnet_cidr),
            ap_gateway_ip=data.get("AP_GATEWAY_IP", cls.ap_gateway_ip),
            dhcp_leases_file=data.get("DHCP_LEASES_FILE", cls.dhcp_leases_file),
            web_port=_env_int(data.get("WEB_PORT"), 3000),
            max_tracked_flows=_env_int(data.get("MAX_TRACKED_FLOWS"), 5000),
            poll_interval_sec=_env_int(data.get("POLL_INTERVAL_SEC"), 30),
            flow_log_retention_days=_env_int(
                data.get("FLOW_LOG_RETENTION_DAYS"), 7
            ),
            flow_log_interval_sec=_env_int(
                data.get("FLOW_LOG_INTERVAL_SEC"), 60
            ),
            enable_sni_sensors=_env_bool(data.get("ENABLE_SNI_SENSORS")),
            mqtt_broker=data.get("MQTT_BROKER", cls.mqtt_broker),
            mqtt_port=_env_int(data.get("MQTT_PORT"), 1883),
            mqtt_username=data.get("MQTT_USERNAME", ""),
            mqtt_password=data.get("MQTT_PASSWORD", ""),
            mqtt_topic_prefix=data.get("MQTT_TOPIC_PREFIX", cls.mqtt_topic_prefix),
            ignore_ips=ignore,
            debug=_env_bool(data.get("DEBUG")),
            supervisor_token=data.get("SUPERVISOR_TOKEN", ""),
        )
