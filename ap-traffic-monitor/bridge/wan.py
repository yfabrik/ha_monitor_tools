"""Classify flows and hosts as WAN vs LAN relative to the AP subnet."""

from __future__ import annotations

import ipaddress
from typing import Literal

TrafficKind = Literal["wan_up", "wan_down", "lan", "ignore"]


class WanClassifier:
    def __init__(self, subnet_cidr: str, ignore_ips: set[str] | None = None) -> None:
        self._network = ipaddress.ip_network(subnet_cidr, strict=False)
        self._ignore = ignore_ips or set()

    def in_subnet(self, ip: str) -> bool:
        if not ip or ip in self._ignore:
            return False
        try:
            return ipaddress.ip_address(ip) in self._network
        except ValueError:
            return False

    def classify_flow(self, src_ip: str, dst_ip: str) -> TrafficKind:
        src_local = self.in_subnet(src_ip)
        dst_local = self.in_subnet(dst_ip)

        if not src_local and not dst_local:
            return "ignore"
        if src_local and not dst_local:
            return "wan_up"
        if dst_local and not src_local:
            return "wan_down"
        return "lan"

    def client_ip_for_flow(self, src_ip: str, dst_ip: str) -> str | None:
        kind = self.classify_flow(src_ip, dst_ip)
        if kind == "wan_up":
            return src_ip
        if kind == "wan_down":
            return dst_ip
        if kind == "lan" and self.in_subnet(src_ip):
            return src_ip
        return None

    def remote_ip_for_flow(self, src_ip: str, dst_ip: str) -> str | None:
        kind = self.classify_flow(src_ip, dst_ip)
        if kind == "wan_up":
            return dst_ip
        if kind == "wan_down":
            return src_ip
        return None
