"""Persist per-client WAN byte totals across polls (conntrack counters reset per flow)."""

from __future__ import annotations

import json
import time
from datetime import date
from pathlib import Path

from traffic_types import HostStats


class DailyTracker:
    def __init__(self, path: str = "/data/bytes_today.json") -> None:
        self._path = Path(path)
        self._last_wan: dict[str, tuple[int, int]] = {}
        self._data = self._load()

    def _load(self) -> dict:
        if not self._path.is_file():
            return {"date": date.today().isoformat(), "clients": {}}
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {"date": date.today().isoformat(), "clients": {}}
        if raw.get("date") != date.today().isoformat():
            return {"date": date.today().isoformat(), "clients": {}}
        if not isinstance(raw.get("clients"), dict):
            raw["clients"] = {}
        return raw

    def apply(self, hosts: list[HostStats], snapshot_wan: dict[str, tuple[int, int]]) -> None:
        """Update hosts with daily totals; snapshot_wan is current summed WAN bytes from table."""
        clients = self._data.setdefault("clients", {})
        for ip, (wan_up, wan_down) in snapshot_wan.items():
            prev = self._last_wan.get(ip)
            entry = clients.get(ip, {"up": 0, "down": 0})
            if prev is not None:
                if wan_up >= prev[0]:
                    entry["up"] = int(entry["up"]) + (wan_up - prev[0])
                if wan_down >= prev[1]:
                    entry["down"] = int(entry["down"]) + (wan_down - prev[1])
            else:
                entry["up"] = int(entry["up"]) + wan_up
                entry["down"] = int(entry["down"]) + wan_down
            clients[ip] = entry
            self._last_wan[ip] = (wan_up, wan_down)

        for host in hosts:
            entry = clients.get(host.ip, {"up": 0, "down": 0})
            host.bytes_sent_wan = int(entry["up"])
            host.bytes_rcvd_wan = int(entry["down"])

        self._save()

    def _save(self) -> None:
        self._data["date"] = date.today().isoformat()
        self._data["updated"] = int(time.time())
        try:
            self._path.write_text(
                json.dumps(self._data, indent=2), encoding="utf-8"
            )
        except OSError:
            pass
