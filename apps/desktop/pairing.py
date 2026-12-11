"""One approved status and optional microphone session over HTTPS and a versioned WebSocket."""
import hmac
import ipaddress
import json
import os
import subprocess
from pathlib import Path
import secrets
import time

from audio_routes import APP, AudioRoutes, InvitationOutput, MIC_PROPS, ReturnLevel, amplitude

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
        self.assets = {"/": ("text/html; charset=utf-8", PAGE.read_bytes())}
        for name in ("voice.js", "voice-worklet.js", "speaker.js", "clipboard.js"):
            self.assets["/" + name] = ("text/javascript", PAGE.with_name(name).read_bytes())
        icons = PAGE.parents[2] / "packages/widget/icons"
        for svg in icons.glob("*.svg"):
            self.assets["/icons/" + svg.name] = ("image/svg+xml", svg.read_bytes())
        self.app_name = config.get("audio_app") or APP
        self.clip_requested = self.clip_allowed = False
        self.on_connected = self.on_clip = None
        self.routes = None
        self.return_allowed = self.listening = False
        self.in_flight = 0
        self.return_level = ReturnLevel()
        self.mic_level = self.pc_level = self.pc_seen = self.meter_sent = 0
        self.player = None
        self.voice_allowed = False
        self.audio_seen = 0
        cert = Gio.TlsCertificate.new_from_files(config["certificate"], config["key"])
        self.server = Soup.Server()
        self.server.set_tls_certificate(cert)
        self.server.add_handler("/", self.http, None)
        self.server.add_websocket_handler("/status", self.origin, [PROTOCOL], self.opened, None)
        self.server.listen(Gio.InetSocketAddress.new_from_string(address, port),
                           Soup.ServerListenOptions.HTTPS)
        try:
            self.output = InvitationOutput()
        except (OSError, ValueError, subprocess.SubprocessError):
            self.output = None
        self.use_output = self.output is not None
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
        if path not in self.assets or message.get_method() != "GET":
            message.set_status(404, None)
            return
        headers = message.get_response_headers()
        for name, value in {
            "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'none'; media-src blob: mediastream:; img-src 'self'; script-src 'self' 'unsafe-inline'; "
            "style-src 'unsafe-inline'; connect-src " + self.origin.replace("https:", "wss:") +
            "; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        }.items():
            headers.replace(name, value)
        message.set_status(200, None)
        mime, data = self.assets[path]
        message.set_response(mime, Soup.MemoryUse.COPY, data)

    def opened(self, server, message, path, ws, data):
        if path != "/status" or self.phase != "invite" or len(self.clients) >= 4:
            ws.close(1008, "unavailable")
            return
        ws.set_max_incoming_payload_size(512)
        self.clients[ws] = self.clock()
        ws.connect("message", self.message)
        ws.connect("closed", self.closed)

    def message(self, ws, kind, payload):
        if ws not in self.clients:
            return
        if kind == Soup.WebsocketDataType.BINARY:
            if self.phase == "connected" and ws == self.peer and self.player:
                data = payload.get_data()
                if 0 < len(data) <= 4096 and len(data) % 2 == 0:
                    try:
                        os.write(self.player.stdin.fileno(), data)
                        self.audio_seen = self.clock()
                        self.mic_level = amplitude(data)
                        self.update_meters()
                    except BlockingIOError:
                        pass  # Drop late audio instead of buffering it.
                    except OSError:
                        self.stop_audio("error")
            return
        if kind != Soup.WebsocketDataType.TEXT:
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
            self.voice_allowed = msg.get("voice") == "pcm16.v1"
            self.return_allowed = msg.get("speaker") == "app-pcm.v1"
            self.clip_requested = msg.get("clip") == "text.v1"
            self.peer = ws
            self.phase = "pending"
            self.code = f"{secrets.randbelow(1000000):06d}"
            ws.send_text(json.dumps({"confirm": self.code}))
            self.changed()
        elif self.phase == "connected" and self.clip_allowed and type(msg.get("clipRead")) is int:
            if self.on_connected and 0 < msg["clipRead"] <= 2147483647:
                self.on_connected(self, requested=msg["clipRead"])
        elif self.phase == "connected" and self.clip_allowed and "clipText" in msg:
            text = msg["clipText"]
            try:
                valid = isinstance(text, str) and text and "\x00" not in text and len(text.encode()) <= 32768
            except UnicodeError:
                valid = False
            if valid and self.on_clip:
                self.on_clip(self, text)
            else:
                ws.send_text(json.dumps({"clipStatus": "invalid"}))
        elif self.phase == "connected" and self.return_allowed and "speaker" in msg:
            if msg["speaker"] in ("on", "off"):
                self.listening = msg["speaker"] == "on"
                self.in_flight = 0
                ws.send_text(json.dumps({"speaker": "on" if self.listening else "off"}))
            elif msg["speaker"] == "ack":
                self.in_flight = max(0, self.in_flight - 1)
        elif self.phase == "connected" and self.voice_allowed and "audio" in msg:
            if msg["audio"] == "start" and not self.player:
                self.start_audio(msg.get("rate"))
            elif msg["audio"] == "stop" and self.player:
                self.stop_audio("stopped")
        elif self.phase in ("connecting", "connected") and self.challenge and msg.get("echo") == self.challenge:
            self.rtt = round((self.clock() - self.sent) * 1000)
            self.challenge = None
            first = self.phase != "connected"
            self.phase = "connected"
            if self.return_allowed and not self.routes:
                self.routes = AudioRoutes(self.pc_packet, lambda: self.player.pid if self.player else None,
                                          self.app_name, self.output.name if self.use_output else None)
                self.routes.refresh()
            ws.send_text(json.dumps({"connected": True, "ms": self.rtt, "voice": self.voice_allowed, "speakerCap": self.return_allowed, "clipCap": self.clip_allowed}))
            if first and self.clip_allowed:
                self.peer.set_max_incoming_payload_size(200000)
                if self.on_connected:
                    self.on_connected(self)
            self.changed()

    def update_meters(self, force=False):
        now = self.clock()
        if self.phase != "connected" or not self.peer:
            return
        if force or now - self.meter_sent >= .09:
            self.meter_sent = now
            if self.return_allowed:
                self.peer.send_text(json.dumps({"pcLevel": round(self.pc_level, 2)}))
            self.changed()

    def pc_packet(self, data):
        if self.phase != "connected" or not self.peer or not self.return_allowed:
            return
        self.pc_seen = self.clock()
        data = self.return_level.process(data)
        self.pc_level = amplitude(data)
        self.update_meters()
        if self.listening and self.in_flight < 8:
            self.peer.send_binary(data)
            self.in_flight += 1

    def start_audio(self, rate):
        if type(rate) is not int or rate not in (16000, 24000, 32000, 44100, 48000, 96000):
            self.peer.send_text('{"audio":"error"}')
            return
        try:
            self.player = subprocess.Popen(
                ["pw-cat", "--playback", "--raw", "--rate", str(rate), "--format", "s16",
                 "--channels", "1", "--latency", "80ms", "--target", "0", "-P", MIC_PROPS, "-"],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                bufsize=0)
            os.set_blocking(self.player.stdin.fileno(), False)
        except OSError:
            self.stop_audio("error")
            return
        self.audio_seen = self.clock()
        self.peer.set_max_incoming_payload_size(200000 if self.clip_allowed else 4096)
        self.peer.send_text('{"audio":"ready"}')
        self.changed()

    def stop_audio(self, reason=None):
        if self.player:
            self.player.stdin.close()
            self.player.terminate()
            try:
                self.player.wait(timeout=0.25)
            except subprocess.TimeoutExpired:
                self.player.kill()
                self.player.wait()
            self.player = None
        self.mic_level = 0
        if reason and self.peer and self.peer.get_state() == Soup.WebsocketState.OPEN:
            self.peer.send_text(json.dumps({"audio": reason}))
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
        if self.routes:
            self.routes.refresh()
        if now - self.pc_seen >= .3 or now - self.audio_seen >= .3:
            old = (self.mic_level, self.pc_level)
            if now - self.pc_seen >= .3:
                self.pc_level = 0
            if now - self.audio_seen >= .3:
                self.mic_level = 0
            if old != (self.mic_level, self.pc_level):
                self.update_meters(True)
        if self.player:
            if self.player.poll() is not None:
                self.stop_audio("error")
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
        if self.routes:
            self.routes.close()
            self.routes = None
        self.stop_audio()
        if self.output:
            self.output.close()
            self.output = None
        self.server.disconnect()
        for ws in list(self.clients):
            if ws.get_state() == Soup.WebsocketState.OPEN:
                ws.close(1000, reason)
        self.clients.clear()
        self.changed()
