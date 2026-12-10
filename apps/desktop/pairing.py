"""One explicit status-only pairing over HTTPS and a versioned WebSocket."""
import hmac
import ipaddress
import json
from pathlib import Path
import secrets
import time

import gi
gi.require_version("Soup", "3.0")
from gi.repository import Gio, GLib, Soup

PAGE = Path(__file__).resolve().parents[1] / "mobile/pair.html"
TTL = 120
PROTOCOL = "bandana.status.v1"


class Pairing:
    def __init__(self, config, changed, clock=time.monotonic):
        self.clock = clock
        self.changed = changed
        address = str(ipaddress.IPv4Address(config["address"]))
        port = int(config["port"])
        if not 1 <= port <= 65535:
            raise ValueError("Invalid port")
        self.origin = f"https://{address}:{port}"
        self.page = PAGE.read_bytes()
        cert = Gio.TlsCertificate.new_from_files(config["certificate"], config["key"])
        self.server = Soup.Server()
        self.server.set_tls_certificate(cert)
        self.server.add_handler("/", self.http, None)
        self.server.add_websocket_handler("/status", self.origin, [PROTOCOL], self.opened, None)
        self.server.listen(Gio.InetSocketAddress.new_from_string(address, port),
                           Soup.ServerListenOptions.HTTPS)
        self.token = secrets.token_urlsafe(32)
        self.deadline = clock() + TTL
        self.phase = "invite"
        self.code = ""
        self.rtt = None
        self.peer = None
        self.clients = {}
        self.challenge = None
        self.sent = 0
        self.timer = GLib.timeout_add_seconds(1, self.tick)

    def http(self, server, message, path, query, data):
        if path != "/" or message.get_method() != "GET":
            message.set_status(404, None)
            return
        headers = message.get_response_headers()
        for name, value in {
            "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; "
            "style-src 'unsafe-inline'; connect-src " + self.origin.replace("https:", "wss:") +
            "; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        }.items():
            headers.replace(name, value)
        message.set_status(200, None)
        message.set_response("text/html; charset=utf-8", Soup.MemoryUse.COPY, self.page)

    def opened(self, server, message, path, ws, data):
        if path != "/status" or self.phase != "invite" or len(self.clients) >= 4:
            ws.close(1008, "unavailable")
            return
        ws.set_max_incoming_payload_size(512)
        self.clients[ws] = self.clock()
        ws.connect("message", self.message)
        ws.connect("closed", self.closed)

    def message(self, ws, kind, payload):
        if ws not in self.clients or kind != Soup.WebsocketDataType.TEXT:
            return
        try:
            msg = json.loads(payload.get_data())
        except (ValueError, UnicodeError):
            msg = None
        if not isinstance(msg, dict):
            ws.close(1008, "invalid")
            return
        if ws != self.peer:
            token = msg.get("invite")
            if (self.phase != "invite" or self.clock() >= self.deadline
                    or not isinstance(token, str) or not token.isascii()
                    or not hmac.compare_digest(token, self.token)):
                ws.close(1008, "unavailable")
                return
            self.token = ""
            self.peer = ws
            self.phase = "pending"
            self.code = f"{secrets.randbelow(1000000):06d}"
            ws.send_text(json.dumps({"confirm": self.code}))
            self.changed()
        elif self.phase in ("connecting", "connected") and self.challenge and msg.get("echo") == self.challenge:
            self.rtt = round((self.clock() - self.sent) * 1000)
            self.challenge = None
            self.phase = "connected"
            ws.send_text(json.dumps({"connected": True, "ms": self.rtt}))
            self.changed()

    def approve(self):
        if self.phase != "pending":
            return
        if self.clock() >= self.deadline:
            self.stop("expired")
            return
        self.phase = "connecting"
        self.probe()
        self.changed()

    def probe(self):
        self.sent = self.clock()
        self.challenge = secrets.token_hex(8)
        self.peer.send_text(json.dumps({"probe": self.challenge}))

    def closed(self, ws):
        self.clients.pop(ws, None)
        if ws == self.peer:
            self.stop("disconnected")

    def tick(self):
        now = self.clock()
        for ws, start in list(self.clients.items()):
            if ws != self.peer and now - start >= 5 and ws.get_state() == Soup.WebsocketState.OPEN:
                ws.close(1008, "timeout")
        if self.phase in ("invite", "pending") and now >= self.deadline:
            self.stop("expired")
        elif self.phase in ("connecting", "connected"):
            if self.challenge and now - self.sent >= 12:
                self.stop("disconnected")
            elif not self.challenge and now - self.sent >= 3:
                self.probe()
        return bool(self.timer)

    def stop(self, reason):
        if not self.timer:
            return
        GLib.source_remove(self.timer)
        self.timer = 0
        self.token = ""
        self.peer = None
        self.phase = reason
        self.server.disconnect()
        for ws in list(self.clients):
            if ws.get_state() == Soup.WebsocketState.OPEN:
                ws.close(1000, reason)
        self.clients.clear()
        self.changed()
