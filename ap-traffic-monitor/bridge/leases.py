"""Parse dnsmasq DHCP lease files for MAC / hostname mapping."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class LeaseClient:
    mac: str
    ip: str
    hostname: str
    expires: int


class LeaseStore:
    def __init__(self, lease_file: str) -> None:
        self._path = Path(lease_file)

    def load(self) -> dict[str, LeaseClient]:
        clients: dict[str, LeaseClient] = {}
        if not self._path.is_file():
            return clients

        try:
            text = self._path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return clients

        for line in text.splitlines():
            parts = line.split()
            if len(parts) < 4:
                continue
            try:
                expires = int(parts[0])
            except ValueError:
                continue
            mac = parts[1].lower()
            ip = parts[2]
            hostname = parts[3] if parts[3] != "*" else ip
            clients[ip] = LeaseClient(
                mac=mac, ip=ip, hostname=hostname, expires=expires
            )
        return clients

    def load_device_map(self, path: str = "/data/device_map.json") -> dict[str, str]:
        """Optional friendly names keyed by MAC or IP."""
        import json

        p = Path(path)
        if not p.is_file():
            return {}
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        if not isinstance(raw, dict):
            return {}
        return {str(k): str(v) for k, v in raw.items()}

    @staticmethod
    def is_active(lease: LeaseClient) -> bool:
        return lease.expires == 0 or lease.expires > int(time.time())
