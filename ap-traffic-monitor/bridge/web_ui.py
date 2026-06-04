"""Minimal web dashboard for ingress (replaces ntopng UI on Alpine)."""

from __future__ import annotations

import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from traffic_types import HostStats

LOG = logging.getLogger("web_ui")

_STATE: dict[str, Any] = {
    "hosts": [],
    "flow_count": 0,
    "backend": "conntrack",
}


def update_state(hosts: list[HostStats], flow_count: int) -> None:
    _STATE["hosts"] = [
        {
            "ip": h.ip,
            "wan_up_mbps": round(h.throughput_bps_up / 1_000_000, 3),
            "wan_down_mbps": round(h.throughput_bps_down / 1_000_000, 3),
            "wan_bytes_up": h.bytes_sent_wan,
            "wan_bytes_down": h.bytes_rcvd_wan,
            "active_wan_flows": h.active_flows,
        }
        for h in hosts
    ]
    _STATE["flow_count"] = flow_count


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: object) -> None:
        LOG.debug("HTTP " + fmt, *args)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self._html()
        elif self.path == "/api/status":
            self._json(_STATE)
        else:
            self.send_error(404)

    def _json(self, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _html(self) -> None:
        rows = ""
        for h in _STATE.get("hosts", []):
            rows += (
                f"<tr><td>{h['ip']}</td>"
                f"<td>{h['wan_down_mbps']}</td><td>{h['wan_up_mbps']}</td>"
                f"<td>{h['wan_bytes_down']}</td><td>{h['wan_bytes_up']}</td>"
                f"<td>{h['active_wan_flows']}</td></tr>"
            )
        html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>AP Traffic Monitor</title>
<style>body{{font-family:sans-serif;margin:1rem}}table{{border-collapse:collapse}}
th,td{{border:1px solid #ccc;padding:6px 10px}}th{{background:#eee}}</style>
<meta http-equiv="refresh" content="30"></head>
<body>
<h1>AP Traffic Monitor</h1>
<p>Backend: conntrack (Alpine). DNS history: use Pi-hole. Auto-refresh 30s.</p>
<table>
<tr><th>Client IP</th><th>WAN down Mbit/s</th><th>WAN up Mbit/s</th>
<th>WAN bytes down (session)</th><th>WAN bytes up (session)</th><th>Active WAN flows</th></tr>
{rows or '<tr><td colspan="6">No clients yet</td></tr>'}
</table>
<p><a href="/api/status">JSON status</a></p>
</body></html>"""
        body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def start_web_ui(port: int) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("0.0.0.0", port), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True, name="web_ui")
    thread.start()
    LOG.info("Web UI listening on port %s", port)
    return server
