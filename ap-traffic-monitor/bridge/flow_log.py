"""Persist WAN flow snapshots to SQLite under /data."""

from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class FlowRecord:
    client_ip: str
    mac: str
    remote_ip: str
    remote_port: int
    protocol: str
    bytes_total: int
    direction: str


class FlowLog:
    def __init__(self, db_path: str = "/data/flows.db", retention_days: int = 7) -> None:
        self._path = Path(db_path)
        self._retention_days = retention_days
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self._path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS wan_flows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_ip TEXT NOT NULL,
                mac TEXT,
                remote_ip TEXT NOT NULL,
                remote_port INTEGER,
                protocol TEXT,
                bytes_total INTEGER DEFAULT 0,
                direction TEXT,
                first_seen INTEGER NOT NULL,
                last_seen INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_wan_flows_client
                ON wan_flows(client_ip, last_seen);
            CREATE INDEX IF NOT EXISTS idx_wan_flows_last_seen
                ON wan_flows(last_seen);
            """
        )
        self._conn.commit()

    def upsert_flow(self, record: FlowRecord, now: int | None = None) -> None:
        now = now or int(time.time())
        cur = self._conn.execute(
            """
            SELECT id, bytes_total, first_seen FROM wan_flows
            WHERE client_ip = ? AND remote_ip = ? AND remote_port = ?
              AND protocol = ? AND direction = ?
            ORDER BY last_seen DESC LIMIT 1
            """,
            (
                record.client_ip,
                record.remote_ip,
                record.remote_port,
                record.protocol,
                record.direction,
            ),
        )
        row = cur.fetchone()
        if row:
            new_bytes = max(int(row["bytes_total"]), record.bytes_total)
            self._conn.execute(
                """
                UPDATE wan_flows SET bytes_total = ?, last_seen = ?, mac = ?
                WHERE id = ?
                """,
                (new_bytes, now, record.mac, row["id"]),
            )
        else:
            self._conn.execute(
                """
                INSERT INTO wan_flows (
                    client_ip, mac, remote_ip, remote_port, protocol,
                    bytes_total, direction, first_seen, last_seen
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.client_ip,
                    record.mac,
                    record.remote_ip,
                    record.remote_port,
                    record.protocol,
                    record.bytes_total,
                    record.direction,
                    now,
                    now,
                ),
            )
        self._conn.commit()

    def prune(self, now: int | None = None) -> None:
        now = now or int(time.time())
        cutoff = now - (self._retention_days * 86400)
        self._conn.execute("DELETE FROM wan_flows WHERE last_seen < ?", (cutoff,))
        self._conn.commit()

    def top_remotes(
        self, client_ip: str, since_seconds: int = 3600, limit: int = 5
    ) -> list[dict[str, object]]:
        since = int(time.time()) - since_seconds
        cur = self._conn.execute(
            """
            SELECT remote_ip, remote_port, protocol, SUM(bytes_total) AS bytes_sum,
                   MAX(last_seen) AS last_seen
            FROM wan_flows
            WHERE client_ip = ? AND last_seen >= ?
            GROUP BY remote_ip, remote_port, protocol
            ORDER BY bytes_sum DESC
            LIMIT ?
            """,
            (client_ip, since, limit),
        )
        return [dict(row) for row in cur.fetchall()]

    def last_remote(self, client_ip: str) -> dict[str, object] | None:
        cur = self._conn.execute(
            """
            SELECT remote_ip, remote_port, protocol, bytes_total, last_seen
            FROM wan_flows
            WHERE client_ip = ?
            ORDER BY last_seen DESC
            LIMIT 1
            """,
            (client_ip,),
        )
        row = cur.fetchone()
        return dict(row) if row else None
