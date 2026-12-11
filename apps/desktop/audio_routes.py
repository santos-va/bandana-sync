"""Private virtual microphone and a strictly application-scoped return tap."""
from array import array
import json
import math
import os
import secrets
import subprocess
import time

from gi.repository import Gio, GLib

APP = "ChatGPT"
MIC = "bandana_phone_microphone"
MIC_PROPS = ("{ media.class=Audio/Source node.name=" + MIC +
             ' node.description="Bandana Microphone" node.autoconnect=false '
             'node.dont-fallback=true node.dont-move=true priority.session=1 }')


def amplitude(data):
    samples = array("h", data)
    rms = math.sqrt(sum(x * x for x in samples) / max(1, len(samples))) / 32768
    # Meter scale shared with the mobile microphone: -48 to 0 dBFS.
    return max(0.0, min(1.0, 1 + 20 * math.log10(max(rms, 1e-10)) / 48))


class ReturnLevel:
    """Lift quiet application playback while preserving silence and peak headroom."""
    def __init__(self):
        self.gain = 1.0

    def process(self, data):
        values = array("h", data)
        peak = max(map(abs, values), default=0)
        if not peak:
            return data
        # Never reduce an existing full-level signal. Add at most 12 dB.
        safe_gain = max(1.0, 29000 / peak)
        target = min(4.0, safe_gain) if peak >= 128 else 1.0
        alpha = -math.expm1(-len(values) / (24000 * .20))
        self.gain = min(safe_gain, self.gain + (target - self.gain) * alpha)
        return array("h", (round(x * self.gain) for x in values)).tobytes()


class InvitationOutput:
    """Own a manually selectable stereo sink for one invitation and its session."""
    def __init__(self):
        # A fresh name avoids inheriting a previous session's stored default.
        self.name = "bandana_output_" + secrets.token_hex(8)
        self.process = subprocess.Popen([
            "setpriv", "--pdeathsig", "TERM", "pw-loopback", "-n", self.name + "_bridge",
            "-c", "2", "-m", "[ FL FR ]", "-i",
            f'media.class=Audio/Sink node.name={self.name} node.description="Bandana Output" '
            'priority.session=-2147483648',
            "-o", f"node.name={self.name}_unused node.autoconnect=false node.passive=true",
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            deadline = time.monotonic() + 2
            while self.process.poll() is None and time.monotonic() < deadline:
                graph = json.loads(subprocess.check_output(["pw-dump"], timeout=1))
                if any((obj.get("info") or {}).get("props", {}).get("node.name") == self.name
                       for obj in graph):
                    return
                time.sleep(.025)
            raise OSError("Bandana Output unavailable")
        except (OSError, ValueError, subprocess.SubprocessError):
            self.close()
            raise

    def close(self):
        self.process.terminate()
        try:
            self.process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()


class AudioRoutes:
    def __init__(self, packet, mic_pid, app=APP, output_name=None):
        self.app = app
        self.output_name = output_name
        self.packet = packet
        self.mic_pid = mic_pid
        self.closed = False
        self.scan = None
        self.recorder = None
        self.serial = None
        self.watch = 0
        self.targets = {}

    def refresh(self):
        if self.closed or self.scan:
            return
        try:
            self.scan = Gio.Subprocess.new(["pw-dump"], Gio.SubprocessFlags.STDOUT_PIPE |
                                           Gio.SubprocessFlags.STDERR_SILENCE)
            self.scan.communicate_utf8_async(None, None, self.scanned)
        except GLib.Error:
            self.scan = None

    def scanned(self, proc, result):
        self.scan = None
        try:
            _, output, _ = proc.communicate_utf8_finish(result)
            if not self.closed and proc.get_successful():
                self.apply(json.loads(output))
        except (GLib.Error, ValueError, OSError, subprocess.SubprocessError):
            self.stop_recorder()

    def apply(self, graph):
        nodes = {x["id"]: x["info"]["props"] for x in graph
                 if x["type"].endswith(":Node") and x.get("info")}
        clients = {x["id"]: x["info"]["props"] for x in graph
                   if x["type"].endswith(":Client") and x.get("info")}

        def owner(props, key):
            return props.get(key, clients.get(props.get("client.id"), {}).get(key))

        # Select a playback stream, never the default sink, a microphone, or a monitor.
        streams = []
        running = []
        for obj in graph:
            p = nodes.get(obj["id"])
            if (p and owner(p, "application.process.binary") == self.app
                    and p.get("media.class") == "Stream/Output/Audio"):
                serial = str(p["object.serial"])
                streams.append(serial)
                if obj["info"].get("state") == "running":
                    running.append(serial)
        candidates = running or streams
        serial = self.serial if self.serial in candidates else next(iter(candidates), None)
        if self.output_name:
            serial = next((str(p["object.serial"]) for p in nodes.values()
                           if p.get("node.name") == self.output_name
                           and p.get("media.class") == "Audio/Sink"), None)
        if self.closed:
            serial = None
        if serial != self.serial or (self.recorder and self.recorder.poll() is not None):
            self.stop_recorder()
            if serial:
                self.recorder = subprocess.Popen(
                    ["pw-record", "--target", serial, "--raw", "--rate", "24000", "--format", "s16",
                     "--channels", "1", "--latency", "40ms", "-P",
                     "{ stream.capture.sink=true node.dont-fallback=true node.dont-move=true }", "-"],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
                self.serial = serial
                os.set_blocking(self.recorder.stdout.fileno(), False)
                self.watch = GLib.unix_fd_add_full(GLib.PRIORITY_DEFAULT, self.recorder.stdout.fileno(),
                                                   GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, self.read)
        metadata = next((x.get("metadata", []) for x in graph if
                         x.get("props", {}).get("metadata.name") == "default"), [])
        current = {x["subject"]: x for x in metadata if x["key"] == "target.object"}
        pid = self.mic_pid()
        source = next((str(p["object.serial"]) for p in nodes.values()
                       if pid and str(owner(p, "application.process.id")) == str(pid)
                       and p.get("node.name") == MIC and p.get("media.class") == "Audio/Source"), None)
        for node, (instance, assigned, previous) in list(self.targets.items()):
            if nodes.get(node, {}).get("object.serial") != instance:
                del self.targets[node]
            elif source != assigned:
                if str(current.get(node, {}).get("value")) == assigned:
                    self.set_target(node, previous)
                del self.targets[node]
        if source:
            for node, p in nodes.items():
                if (node not in self.targets and owner(p, "application.process.binary") == self.app
                        and p.get("media.class") == "Stream/Input/Audio"):
                    if self.set_target(node, {"type": "Spa:Id", "value": source}):
                        self.targets[node] = (p["object.serial"], source, current.get(node))

    @staticmethod
    def set_target(node, value):
        args = ["pw-metadata", "-n", "default", str(node), "target.object"]
        if value:
            args += [str(value["value"]), value["type"]]
        return subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=1).returncode == 0

    def read(self, fd, condition):
        try:
            data = os.read(fd, 1920)
        except BlockingIOError:
            return True
        except OSError:
            data = b""
        if not data:
            self.watch = 0
            self.stop_recorder()
            return False
        self.packet(data)
        return True

    def stop_recorder(self):
        if self.watch:
            GLib.source_remove(self.watch)
            self.watch = 0
        if self.recorder:
            self.recorder.terminate()
            self.recorder.stdout.close()
            try:
                self.recorder.wait(timeout=.25)
            except subprocess.TimeoutExpired:
                self.recorder.kill()
                self.recorder.wait()
            self.recorder = None
        self.serial = None

    def close(self):
        self.closed = True
        if self.scan:
            self.scan.force_exit()
        self.stop_recorder()
        if self.targets:
            # Restore only metadata still owned by this session on the same stream.
            try:
                graph = json.loads(subprocess.check_output(["pw-dump"], timeout=1))
                self.mic_pid = lambda: None
                self.apply([x for x in graph if x.get("info", {}).get("props", {}).get("media.class")
                            != "Stream/Output/Audio"])
            except (OSError, ValueError, subprocess.SubprocessError):
                pass
