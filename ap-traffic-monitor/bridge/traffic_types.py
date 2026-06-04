"""Shared types for traffic polling backends."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class HostStats:
    ip: str
    name: str
    mac: str = ""
    bytes_sent: int = 0
    bytes_rcvd: int = 0
    bytes_sent_wan: int = 0
    bytes_rcvd_wan: int = 0
    bytes_sent_lan: int = 0
    bytes_rcvd_lan: int = 0
    throughput_bps_up: float = 0.0
    throughput_bps_down: float = 0.0
    active_flows: int = 0
    top_sni: str = ""


@dataclass
class FlowSnapshot:
    src_ip: str
    dst_ip: str
    src_port: int
    dst_port: int
    protocol: str
    bytes: int
    sni: str = ""
