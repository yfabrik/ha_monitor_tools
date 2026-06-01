"""Home Assistant MQTT discovery and state publishing."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Any

import paho.mqtt.client as mqtt

from traffic_types import HostStats

LOG = logging.getLogger("mqtt_publisher")

SLUG_RE = re.compile(r"[^a-zA-Z0-9_-]+")


def slugify(value: str) -> str:
    value = value.replace(".", "_").replace(":", "_").lower()
    return SLUG_RE.sub("_", value).strip("_") or "client"


@dataclass
class ClientMeta:
    ip: str
    mac: str
    hostname: str
    friendly_name: str


class MqttPublisher:
    def __init__(
        self,
        broker: str,
        port: int,
        username: str,
        password: str,
        topic_prefix: str,
    ) -> None:
        self._prefix = topic_prefix.rstrip("/")
        self._discovery_prefix = "homeassistant"
        self._published: set[str] = set()
        self._client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id="ap-traffic-monitor",
        )
        if username:
            self._client.username_pw_set(username, password or None)
        self._client.connect(broker, port, keepalive=60)
        self._client.loop_start()

    def close(self) -> None:
        self._client.loop_stop()
        self._client.disconnect()

    def _topic(self, *parts: str) -> str:
        return "/".join([self._prefix, *parts])

    def _publish_json(self, topic: str, payload: dict[str, Any], retain: bool = False) -> None:
        self._client.publish(topic, json.dumps(payload), retain=retain)

    def _device_block(self, meta: ClientMeta) -> dict[str, Any]:
        identifiers = [f"ap_traffic_{slugify(meta.ip)}"]
        if meta.mac:
            identifiers.append(f"ap_traffic_{slugify(meta.mac)}")
        return {
            "identifiers": identifiers,
            "name": meta.friendly_name,
            "connections": [["mac", meta.mac]] if meta.mac else [],
        }

    def _ensure_sensor(
        self,
        key: str,
        meta: ClientMeta,
        name: str,
        state_topic: str,
        unit: str | None,
        device_class: str | None,
        state_class: str | None = None,
        icon: str | None = None,
    ) -> None:
        if key in self._published:
            return
        payload: dict[str, Any] = {
            "name": name,
            "unique_id": key,
            "state_topic": state_topic,
            "device": self._device_block(meta),
        }
        if unit:
            payload["unit_of_measurement"] = unit
        if device_class:
            payload["device_class"] = device_class
        if state_class:
            payload["state_class"] = state_class
        if icon:
            payload["icon"] = icon

        config_topic = f"{self._discovery_prefix}/sensor/{key}/config"
        self._publish_json(config_topic, payload, retain=True)
        self._published.add(key)

    def ensure_client_sensors(self, meta: ClientMeta, enable_sni: bool) -> None:
        slug = slugify(meta.ip)
        base = self._topic("client", slug)
        key_base = f"ap_traffic_{slug}"
        sensors = [
            (
                f"{key_base}_wan_download_mbps",
                f"{meta.friendly_name} WAN Download",
                f"{base}/wan_download_mbps",
                "Mbit/s",
                "data_rate",
                "measurement",
            ),
            (
                f"{key_base}_wan_upload_mbps",
                f"{meta.friendly_name} WAN Upload",
                f"{base}/wan_upload_mbps",
                "Mbit/s",
                "data_rate",
                "measurement",
            ),
            (
                f"{key_base}_wan_bytes_today_down",
                f"{meta.friendly_name} WAN Bytes Today Down",
                f"{base}/wan_bytes_today_down",
                "B",
                "data_size",
                "total_increasing",
            ),
            (
                f"{key_base}_wan_bytes_today_up",
                f"{meta.friendly_name} WAN Bytes Today Up",
                f"{base}/wan_bytes_today_up",
                "B",
                "data_size",
                "total_increasing",
            ),
            (
                f"{key_base}_wan_active_flows",
                f"{meta.friendly_name} WAN Active Flows",
                f"{base}/wan_active_flows",
                None,
                None,
                "measurement",
            ),
        ]
        for unique, name, topic, unit, dclass, sclass in sensors:
            self._ensure_sensor(
                unique, meta, name, topic, unit, dclass, sclass, icon="mdi:wifi"
            )

        if enable_sni:
            self._ensure_sensor(
                f"{key_base}_wan_top_sni",
                meta,
                f"{meta.friendly_name} WAN Top SNI",
                f"{base}/wan_top_sni",
                None,
                None,
                None,
                icon="mdi:web",
            )

    def ensure_global_sensors(self) -> None:
        globals_meta = ClientMeta(
            ip="ap", mac="", hostname="ap", friendly_name="AP Traffic"
        )
        for key, name, subtopic, unit, dclass in (
            (
                "ap_traffic_active_clients",
                "AP Active Clients",
                "global/active_clients",
                None,
                None,
            ),
            (
                "ap_traffic_wan_total_download_mbps",
                "AP WAN Total Download",
                "global/wan_total_download_mbps",
                "Mbit/s",
                "data_rate",
            ),
            (
                "ap_traffic_wan_total_upload_mbps",
                "AP WAN Total Upload",
                "global/wan_total_upload_mbps",
                "Mbit/s",
                "data_rate",
            ),
        ):
            self._ensure_sensor(
                key,
                globals_meta,
                name,
                self._topic(*subtopic.split("/")),
                unit,
                dclass,
                "measurement",
                icon="mdi:access-point-network",
            )

    def publish_client(
        self,
        meta: ClientMeta,
        host: HostStats,
        enable_sni: bool,
        extra_attributes: dict[str, Any] | None = None,
    ) -> None:
        self.ensure_client_sensors(meta, enable_sni)
        slug = slugify(meta.ip)
        base = self._topic("client", slug)

        down_mbps = round(host.throughput_bps_down / 1_000_000, 3)
        up_mbps = round(host.throughput_bps_up / 1_000_000, 3)

        attrs = {
            "ip": meta.ip,
            "mac": meta.mac,
            "hostname": meta.hostname,
            "friendly_name": meta.friendly_name,
        }
        if extra_attributes:
            attrs.update(extra_attributes)

        self._client.publish(f"{base}/wan_download_mbps", down_mbps)
        self._client.publish(f"{base}/wan_upload_mbps", up_mbps)
        self._client.publish(f"{base}/wan_bytes_today_down", host.bytes_rcvd_wan)
        self._client.publish(f"{base}/wan_bytes_today_up", host.bytes_sent_wan)
        self._client.publish(f"{base}/wan_active_flows", host.active_flows)

        if enable_sni and host.top_sni:
            self._client.publish(f"{base}/wan_top_sni", host.top_sni)

        attr_topic = f"{base}/attributes"
        self._client.publish(attr_topic, json.dumps(attrs))

    def publish_globals(self, hosts: list[HostStats]) -> None:
        self.ensure_global_sensors()
        total_down = sum(h.throughput_bps_down for h in hosts) / 1_000_000
        total_up = sum(h.throughput_bps_up for h in hosts) / 1_000_000
        self._client.publish(
            self._topic("global", "active_clients"), len(hosts), retain=False
        )
        self._client.publish(
            self._topic("global", "wan_total_download_mbps"),
            round(total_down, 3),
        )
        self._client.publish(
            self._topic("global", "wan_total_upload_mbps"),
            round(total_up, 3),
        )
