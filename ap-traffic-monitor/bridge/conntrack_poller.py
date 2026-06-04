"""Poll kernel connection tracking for per-client WAN/LAN traffic (Alpine-friendly)."""

from __future__ import annotations

import logging
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from traffic_types import FlowSnapshot, HostStats
from wan import WanClassifier

LOG = logging.getLogger("conntrack_poller")

KV_RE = re.compile(r"(\w+)=([^\s\]]+)")


@dataclass
class _Tuple:
    src_ip: str
    dst_ip: str
    sport: int
    dport: int
    bytes: int
    packets: int


@dataclass
class _Conn:
    protocol: str
    orig: _Tuple | None = None
    reply: _Tuple | None = None


class ConntrackPoller:
    """Read conntrack table and aggregate per AP client."""

    def __init__(
        self,
        classifier: WanClassifier,
        poll_interval_sec: int = 30,
        max_flows: int = 5000,
    ) -> None:
        self._classifier = classifier
        self._poll_interval = max(poll_interval_sec, 5)
        self._max_flows = max_flows
        self._prev_wan_bytes: dict[str, tuple[int, int]] = {}
        self._last_hosts: list[HostStats] = []
        self._last_flows: list[FlowSnapshot] = []

    @property
    def last_hosts(self) -> list[HostStats]:
        return self._last_hosts

    def poll(self) -> tuple[list[HostStats], list[FlowSnapshot]]:
        connections = self._read_connections()[: self._max_flows]
        flows: list[FlowSnapshot] = []
        host_data: dict[str, dict[str, int | float | str]] = {}

        for conn in connections:
            for direction, tup in (("orig", conn.orig), ("reply", conn.reply)):
                if tup is None or not tup.src_ip or not tup.dst_ip:
                    continue

                kind = self._classifier.classify_flow(tup.src_ip, tup.dst_ip)
                if kind == "ignore":
                    continue

                client_ip = self._classifier.client_ip_for_flow(tup.src_ip, tup.dst_ip)
                if not client_ip:
                    continue

                remote_ip = self._classifier.remote_ip_for_flow(tup.src_ip, tup.dst_ip)
                if not remote_ip:
                    continue

                nbytes = tup.bytes
                if nbytes <= 0:
                    continue

                if client_ip not in host_data:
                    host_data[client_ip] = {
                        "wan_up": 0,
                        "wan_down": 0,
                        "lan_up": 0,
                        "lan_down": 0,
                        "wan_flows": 0,
                        "lan_flows": 0,
                    }

                entry = host_data[client_ip]
                remote_port = tup.dst_port if kind == "wan_up" else tup.src_port

                if kind == "wan_up":
                    entry["wan_up"] = int(entry["wan_up"]) + nbytes
                    entry["wan_flows"] = int(entry["wan_flows"]) + 1
                elif kind == "wan_down":
                    entry["wan_down"] = int(entry["wan_down"]) + nbytes
                    entry["wan_flows"] = int(entry["wan_flows"]) + 1
                elif kind == "lan":
                    if tup.src_ip == client_ip:
                        entry["lan_up"] = int(entry["lan_up"]) + nbytes
                    else:
                        entry["lan_down"] = int(entry["lan_down"]) + nbytes
                    entry["lan_flows"] = int(entry["lan_flows"]) + 1
                    continue
                else:
                    continue

                flows.append(
                    FlowSnapshot(
                        src_ip=tup.src_ip,
                        dst_ip=tup.dst_ip,
                        src_port=tup.sport,
                        dst_port=tup.dport,
                        protocol=conn.protocol,
                        bytes=nbytes,
                    )
                )

        hosts: list[HostStats] = []
        for ip, entry in host_data.items():
            wan_up = int(entry["wan_up"])
            wan_down = int(entry["wan_down"])
            prev = self._prev_wan_bytes.get(ip, (0, 0))
            delta_up = max(0, wan_up - prev[0]) if wan_up >= prev[0] else wan_up
            delta_down = max(0, wan_down - prev[1]) if wan_down >= prev[1] else wan_down
            self._prev_wan_bytes[ip] = (wan_up, wan_down)

            bps_up = (delta_up * 8) / self._poll_interval
            bps_down = (delta_down * 8) / self._poll_interval

            hosts.append(
                HostStats(
                    ip=ip,
                    name=ip,
                    bytes_sent=wan_up + int(entry["lan_up"]),
                    bytes_rcvd=wan_down + int(entry["lan_down"]),
                    bytes_sent_wan=wan_up,
                    bytes_rcvd_wan=wan_down,
                    bytes_sent_lan=int(entry["lan_up"]),
                    bytes_rcvd_lan=int(entry["lan_down"]),
                    throughput_bps_up=bps_up,
                    throughput_bps_down=bps_down,
                    active_flows=int(entry["wan_flows"]),
                )
            )

        self._last_hosts = hosts
        self._last_flows = flows
        return hosts, flows

    def _read_connections(self) -> list[_Conn]:
        proc = Path("/proc/net/nf_conntrack")
        if proc.is_file():
            try:
                lines = proc.read_text(encoding="utf-8", errors="replace").splitlines()
                return self._parse_nf_conntrack(lines)
            except OSError as exc:
                LOG.debug("nf_conntrack read failed: %s", exc)

        try:
            result = subprocess.run(
                ["conntrack", "-L", "-o", "extended"],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
        except OSError as exc:
            LOG.error("conntrack command failed: %s", exc)
            return []

        if result.returncode != 0:
            LOG.warning(
                "conntrack -L failed (code %s): %s",
                result.returncode,
                (result.stderr or "").strip()[:200],
            )
            return []

        return self._parse_extended(result.stdout.splitlines())

    def _parse_nf_conntrack(self, lines: list[str]) -> list[_Conn]:
        connections: list[_Conn] = []
        for line in lines:
            if "src=" not in line:
                continue
            proto_match = re.search(r"^\w+\s+\d+\s+(\w+)\s", line)
            proto = proto_match.group(1) if proto_match else "unknown"
            tuples = self._extract_tuples(line)
            if not tuples:
                continue
            conn = _Conn(protocol=proto)
            conn.orig = tuples[0]
            if len(tuples) > 1:
                conn.reply = tuples[1]
            connections.append(conn)
        return connections

    def _parse_extended(self, lines: list[str]) -> list[_Conn]:
        connections: list[_Conn] = []
        for line in lines:
            line = line.strip()
            if not line or line.startswith("conntrack"):
                continue
            parts = line.split()
            proto = parts[0] if parts else "unknown"
            tuples = self._extract_tuples(line)
            if not tuples:
                continue
            conn = _Conn(protocol=proto)
            conn.orig = tuples[0]
            if len(tuples) > 1:
                conn.reply = tuples[1]
            connections.append(conn)
        return connections

    def _extract_tuples(self, line: str) -> list[_Tuple]:
        srcs = re.findall(r"\bsrc=([\d.]+)", line)
        dsts = re.findall(r"\bdst=([\d.]+)", line)
        if not srcs or not dsts:
            return []

        sports = [int(x) for x in re.findall(r"\bsport=(\d+)", line)]
        dports = [int(x) for x in re.findall(r"\bdport=(\d+)", line)]
        bytes_list = [int(x) for x in re.findall(r"\bbytes=(\d+)", line)]
        packets_list = [int(x) for x in re.findall(r"\bpackets=(\d+)", line)]

        tuples: list[_Tuple] = []
        count = min(len(srcs), len(dsts))
        for i in range(count):
            sport = sports[i] if i < len(sports) else 0
            dport = dports[i] if i < len(dports) else 0
            nbytes = bytes_list[i] if i < len(bytes_list) else 0
            packets = packets_list[i] if i < len(packets_list) else 0
            if nbytes == 0 and packets > 0:
                nbytes = packets * 400
            tuples.append(
                _Tuple(
                    src_ip=srcs[i],
                    dst_ip=dsts[i],
                    sport=sport,
                    dport=dport,
                    bytes=nbytes,
                    packets=packets,
                )
            )
        return tuples
