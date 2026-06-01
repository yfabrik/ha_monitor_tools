#!/usr/bin/env python3
"""AP Traffic Monitor — conntrack polling, WAN flow log, MQTT, web UI."""

from __future__ import annotations

import logging
import signal
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import Config
from conntrack_poller import ConntrackPoller
from daily_tracker import DailyTracker
from flow_log import FlowLog, FlowRecord
from leases import LeaseStore
from mqtt_publisher import ClientMeta, MqttPublisher
from traffic_types import FlowSnapshot
from wan import WanClassifier
from web_ui import start_web_ui, update_state

LOG = logging.getLogger("ap_traffic_monitor")
RUNNING = True


def setup_logging(debug: bool) -> None:
    level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def handle_signal(signum: int, _frame: object) -> None:
    global RUNNING
    LOG.info("Received signal %s, shutting down", signum)
    RUNNING = False


def resolve_meta(
    host_ip: str,
    host_mac: str,
    host_name: str,
    leases: dict,
    device_map: dict[str, str],
) -> ClientMeta:
    lease = leases.get(host_ip)
    mac = host_mac or (lease.mac if lease else "")
    hostname = lease.hostname if lease else host_name
    friendly = device_map.get(mac) or device_map.get(host_ip) or hostname or host_ip
    return ClientMeta(ip=host_ip, mac=mac, hostname=hostname, friendly_name=friendly)


def record_wan_flows(
    flow_log: FlowLog,
    classifier: WanClassifier,
    flows: list[FlowSnapshot],
    leases: dict,
    now: int,
) -> None:
    for flow in flows:
        client_ip = classifier.client_ip_for_flow(flow.src_ip, flow.dst_ip)
        if not client_ip:
            continue
        remote = classifier.remote_ip_for_flow(flow.src_ip, flow.dst_ip)
        if not remote:
            continue
        kind = classifier.classify_flow(flow.src_ip, flow.dst_ip)
        if kind not in ("wan_up", "wan_down"):
            continue
        direction = "up" if kind == "wan_up" else "down"
        lease = leases.get(client_ip)
        mac = lease.mac if lease else ""
        remote_port = flow.dst_port if kind == "wan_up" else flow.src_port
        flow_log.upsert_flow(
            FlowRecord(
                client_ip=client_ip,
                mac=mac,
                remote_ip=remote,
                remote_port=remote_port,
                protocol=flow.protocol,
                bytes_total=flow.bytes,
                direction=direction,
            ),
            now=now,
        )


def snapshot_wan_bytes(
    classifier: WanClassifier, flows: list[FlowSnapshot]
) -> dict[str, tuple[int, int]]:
    totals: dict[str, tuple[int, int]] = {}
    for flow in flows:
        client_ip = classifier.client_ip_for_flow(flow.src_ip, flow.dst_ip)
        if not client_ip:
            continue
        kind = classifier.classify_flow(flow.src_ip, flow.dst_ip)
        up, down = totals.get(client_ip, (0, 0))
        if kind == "wan_up":
            totals[client_ip] = (up + flow.bytes, down)
        elif kind == "wan_down":
            totals[client_ip] = (up, down + flow.bytes)
    return totals


def main() -> int:
    cfg = Config.from_env_file()
    setup_logging(cfg.debug)
    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    classifier = WanClassifier(cfg.ap_subnet_cidr, cfg.ignore_ips)
    poller = ConntrackPoller(
        classifier,
        poll_interval_sec=cfg.poll_interval_sec,
        max_flows=cfg.max_tracked_flows,
    )
    leases_store = LeaseStore(cfg.dhcp_leases_file)
    flow_log = FlowLog(retention_days=cfg.flow_log_retention_days)
    daily = DailyTracker()

    LOG.info(
        "Bridge started (backend=conntrack, subnet=%s, mqtt=%s:%s)",
        cfg.ap_subnet_cidr,
        cfg.mqtt_broker,
        cfg.mqtt_port,
    )

    if cfg.enable_sni_sensors:
        LOG.warning(
            "SNI sensors are enabled but not available with the conntrack backend "
            "(use Pi-hole for domain names)"
        )

    web_server = start_web_ui(cfg.web_port)

    mqtt_pub = MqttPublisher(
        cfg.mqtt_broker,
        cfg.mqtt_port,
        cfg.mqtt_username,
        cfg.mqtt_password,
        cfg.mqtt_topic_prefix,
    )

    last_flow_log = 0

    try:
        while RUNNING:
            loop_start = int(time.time())
            leases = leases_store.load()
            device_map = leases_store.load_device_map()

            try:
                hosts, flows = poller.poll()
                wan_snap = snapshot_wan_bytes(classifier, flows)
                daily.apply(hosts, wan_snap)
            except Exception as exc:  # noqa: BLE001
                LOG.error("conntrack poll failed: %s", exc)
                time.sleep(cfg.poll_interval_sec)
                continue

            update_state(hosts, len(flows))

            if loop_start - last_flow_log >= cfg.flow_log_interval_sec:
                record_wan_flows(flow_log, classifier, flows, leases, loop_start)
                flow_log.prune(loop_start)
                last_flow_log = loop_start

            mqtt_pub.publish_globals(hosts)

            for host in hosts:
                if host.ip in cfg.ignore_ips:
                    continue
                lease = leases.get(host.ip)
                mac = host.mac or (lease.mac if lease else "")
                meta = resolve_meta(host.ip, mac, host.name, leases, device_map)

                extra = {
                    "wan_top_remotes": flow_log.top_remotes(
                        host.ip, since_seconds=3600, limit=5
                    ),
                    "last_wan_remote": flow_log.last_remote(host.ip),
                }

                mqtt_pub.publish_client(
                    meta,
                    host,
                    enable_sni=False,
                    extra_attributes=extra,
                )

            elapsed = int(time.time()) - loop_start
            sleep_for = max(5, cfg.poll_interval_sec - elapsed)
            LOG.debug("Poll complete in %ss, sleeping %ss", elapsed, sleep_for)
            time.sleep(sleep_for)

    finally:
        mqtt_pub.close()
        web_server.shutdown()
        LOG.info("Bridge stopped")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
