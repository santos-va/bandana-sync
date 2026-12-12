"""Decode the native QR and exercise the real HTTPS/WebSocket mobile page in WebKit."""
from array import array
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

config_home = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = config_home.name

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")
from gi.repository import Gio, GLib, Gtk, WebKit2
from PIL import Image
import zxingcpp

adapter = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("apps/desktop/widget.py")
sys.path.insert(0, str(adapter.resolve().parent))
import widget
from audio_routes import AudioRoutes
AudioRoutes.refresh = lambda self: None  # The test supplies synthetic app samples.


def until(predicate, description):
    limit = time.monotonic() + 8
    while not predicate():
        if time.monotonic() >= limit:
            raise AssertionError(description)
        GLib.MainContext.default().iteration(False)
        time.sleep(0.003)


def script(view, code):
    results = []
    view.evaluate_javascript(code, -1, None, None, None,
                             lambda v, r: results.append(v.evaluate_javascript_finish(r).to_string()))
    until(lambda: results, "JavaScript callback")
    return results[0]


def rendered_directions(view, app):
    mobile = script(view, """[meter, pcMeter].map(element =>
        new DOMMatrix(getComputedStyle(element).transform).a > 0).join(',')""")
    desktop = tuple(bar.get_value() > 0 for bar in app.bars)
    return tuple(value == "true" for value in mobile.split(",")), desktop


def tap(app, text):
    next(b for b in app.actions.get_children() if (b.get_label() == text or b.get_accessible().get_name() == text)).clicked()


def scan(app):
    tap(app, "Показати QR-код")
    assert app.pairing and app.pairing.phase == "invite", app.detail.get_text()
    ok, raw = app.art.get_pixbuf().save_to_bufferv("png", [], [])
    assert ok
    return zxingcpp.read_barcode(Image.open(io.BytesIO(raw))).text


SYNTHETIC_MIC = """window.testDevices = navigator.mediaDevices; testDevices.getUserMedia = async () => {
            const ctx = capture.context, tone = ctx.createOscillator();
            tone.frequency.value = 600;
            const gain = ctx.createGain(); gain.gain.value = 0.1;
            const dest = ctx.createMediaStreamDestination();
            tone.connect(gain).connect(dest); tone.start();
            window.testTrack = dest.stream.getAudioTracks()[0];
            return dest.stream;
        }; true"""


def request(url, cert, grant=False):
    ctx = WebKit2.WebContext.new_ephemeral()
    ctx.allow_tls_certificate_for_host(cert, "127.0.0.1")
    view = WebKit2.WebView(web_context=ctx)
    view.get_settings().set_media_playback_requires_user_gesture(False)
    # WebKit defers real media playback in an unmapped web view.
    view.test_window = Gtk.Window()
    view.test_window.add(view)
    view.test_window.show_all()
    view.load_uri(url)
    until(lambda: not view.is_loading(), "TLS onboarding page")
    assert script(view, "document.querySelector('#action')?.hidden") == "false"
    script(view, """Object.defineProperty(navigator,'clipboard',{value:{
        writeText: async t => { window.savedClip=t; },
        write: async items => { window.savedClip=await (await items[0].getType("text/plain")).text(); },
        readText: async () => 'synthetic mobile text'
    }}); true""")
    script(view, SYNTHETIC_MIC if grant else """window.testDevices = navigator.mediaDevices; testDevices.getUserMedia = async () => {
        throw new DOMException('Denied', 'NotAllowedError');
    }; true""")
    script(view, "document.querySelector('#action').click(); true")
    return view


def mobile(view):
    return script(view, "statusLine.getAttribute('aria-label') || statusLine.textContent")


with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    # Override only this test process's config path.
    assert GLib.get_user_config_dir() == config_home.name
    config_dir = Path(config_home.name) / "bandana-sync"
    config_dir.mkdir()
    certfile, keyfile = root / "cert.pem", root / "key.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt",
                    "ec_paramgen_curve:prime256v1", "-nodes", "-days", "1",
                    "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1",
                    "-out", certfile, "-keyout", keyfile], check=True, stderr=subprocess.DEVNULL)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    (config_dir / "pairing.json").write_text(json.dumps({
        "address": "127.0.0.1", "port": port, "certificate": str(certfile), "key": str(keyfile)}))
    cert = Gio.TlsCertificate.new_from_file(str(certfile))
    app = widget.Desktop()
    app.set_application_id(None)
    # No test reads or writes the workstation clipboard.
    class TestClipboard:
        text = "synthetic desktop text"
        def request_text(self, callback, user_data):
            callback(self, self.text, user_data)
        def set_text(self, text, length):
            self.text = text
    test_clip = TestClipboard()
    app.clipboard = lambda: test_clip
    app.register(None)
    app.activate()
    try:
        # Verify the GTK card touches all four edges at different allocations.
        for width, height in [(360, 385), (485, 510)]:
            app.window.resize(width, height)
            until(lambda: app.window.get_child().get_allocated_width() == width, "resize")
            card = app.actions.get_parent()
            assert card.translate_coordinates(app.window.get_child(), 0, 0) == (0, 0)
            assert card.get_allocated_width() == width
            assert card.get_allocated_height() == app.window.get_child().get_allocated_height()

        url = scan(app)
        first = request(url, cert)
        until(lambda: app.pairing.phase == "pending", "request")
        assert app.pairing.code in mobile(first)
        assert script(first, "document.querySelector('dialog') === null") == "true"
        replay = request(url, cert)
        until(lambda: "новий QR" in mobile(replay), "single-use invitation")
        assert app.pairing.phase == "pending"
        tap(app, "Підтвердити")
        until(lambda: app.state_label.get_accessible().get_name() == "Підключено", "desktop RTT")
        until(lambda: "Підключено" in mobile(first), "phone RTT")
        until(lambda: script(first,"window.savedClip") == "synthetic desktop text", "initial clip")
        assert script(first,"sendButton.dataset.result") == "initial"
        script(first,"sendButton.click(); true")
        until(lambda: app.clip_dialog is not None, "mobile-to-desktop paste approval")
        app.clip_dialog.response(widget.Gtk.ResponseType.CANCEL)
        until(lambda: script(first,"clipStatus.textContent") == "Відхилено","paste declined")
        assert test_clip.text == "synthetic desktop text"
        script(first, "sendButton.click(); true")
        until(lambda: app.clip_dialog is not None, "second paste offer")
        app.clip_dialog.response(widget.Gtk.ResponseType.OK)
        until(lambda: script(first,"clipStatus.textContent") == "Скопійовано","paste accepted")
        assert test_clip.text == "synthetic mobile text"
        assert script(first, "sendButton.dataset.result") == "sent"
        test_clip.text = "fresh host text"
        script(first, "sendButton.click(); sendButton.click(); true")
        until(lambda: script(first, "sendButton.dataset.result") == "pulled", "double tap receives fresh text")
        assert script(first, "window.savedClip") == "fresh host text" and app.clip_dialog is None
        assert app.pairing.rtt >= 0
        # Inspect the real worklet and binary socket output with a silent playback double.
        output = root / "pcm"
        player = root / "pw-cat"
        player.write_text("#!/bin/sh\nexec cat > " + str(output) + "\n")
        player.chmod(0o755)
        os.environ["PATH"] = str(root) + os.pathsep + os.environ["PATH"]
        until(lambda: "не надав" in script(first, "voiceState.textContent"), "permission denied")
        assert app.pairing.player is None
        until(lambda: app.pairing.listening, "speaker starts despite denied microphone")
        script(first, "playbackButton.click(); true")
        until(lambda: not app.pairing.listening, "manual speaker off")
        assert script(first, "document.querySelector('dialog') === null") == "true"
        script(first, SYNTHETIC_MIC)
        script(first, "mic.click(); true")
        until(lambda: output.exists() and output.stat().st_size >= 8192, "browser audio PCM")
        assert max(array('h', output.read_bytes()[:8192])) > 500
        assert script(first, "meter.style.transform") != "scaleX(0)"
        # Input frames alone must never fill the reverse meter or the speaker.
        assert app.pairing.pc_level == 0 and not app.pairing.listening
        until(lambda: rendered_directions(first, app) == ((True, False), (True, False)),
              "phone-only levels on WebKit and GTK")
        script(first, "playbackButton.click(); true")
        until(lambda: app.pairing.listening, "independent phone speaker")
        assert app.pairing.player is not None
        app.pairing.pc_packet(array('h', [3000, -3000] * 480).tobytes())
        until(lambda: script(first, "playAt > 0") == "true", "return buffer scheduled")
        app.pairing.update_meters(True)
        until(lambda: script(first, "pcMeter.style.transform !== 'scaleX(0)'") == "true",
              "separate computer meter")
        assert script(first, """[mic, speakerButton, sendButton].every(b => {
            const glyph = b.querySelector('.glyph');
            return glyph && getComputedStyle(glyph).maskImage.includes('/icons/') &&
                getComputedStyle(b, '::after').content === 'none' &&
                getComputedStyle(glyph.parentNode).filter.includes('drop-shadow');
        })""") == "true"
        until(lambda: rendered_directions(first, app) == ((True, True), (True, True)),
              "simultaneous levels on WebKit and GTK")
        assert app.bars[1].get_value() == app.pairing.pc_level
        assert script(first, "playbackReady && !returnPlayer.paused && returnPlayer.srcObject === returnStream.stream && capture.node.numberOfOutputs === 0") == "true"
        script(first, "window.renderTrack = returnStream.stream.getAudioTracks()[0]; true")
        script(first, """speakerButton.click(); true""")
        until(lambda: script(first, "directOutput && playbackReady && output !== capture.context") == "true",
              "tap-created direct speaker context")
        assert script(first, "renderTrack.readyState === 'ended' && !returnPlayer") == "true"
        script(first, """window.directContext = output;
            const connect = AudioNode.prototype.connect;
            AudioNode.prototype.connect = function(target, ...args) {
                if (this instanceof AudioBufferSourceNode && target === directContext.destination)
                    window.directSamples = Array.from(this.buffer.getChannelData(0).slice(0, 2));
                return connect.call(this, target, ...args);
            }; true""")
        until(lambda: app.pairing.listening, "return requested on direct speaker")
        app.pairing.pc_packet(array('h', [3000, -3000] * 480).tobytes())
        until(lambda: script(first, "window.directSamples?.[0] > 0 && directSamples[1] < 0") == "true",
              "received PCM connected to direct hardware destination")
        script(first, "mic.click(); true")
        until(lambda: app.pairing.player is None, "manual stop")
        assert script(first, "testTrack.readyState") == "ended"
        assert app.pairing.listening and script(first, "output.state") == "running"
        app.pairing.pc_packet(array('h', [3000, -3000] * 480).tobytes())
        app.pairing.update_meters(True)
        until(lambda: rendered_directions(first, app) == ((False, True), (False, True)),
              "return-only levels after microphone stop on WebKit and GTK")
        script(first, "speakerButton.click(); true")
        until(lambda: script(first, "directContext.state === 'closed' && !directOutput && playbackReady && !returnPlayer.paused") == "true",
              "switch back to automatic playback")
        script(first, "playbackButton.click(); true")
        until(lambda: not app.pairing.listening, "independent speaker stop")
        assert script(first, "renderTrack.readyState === 'ended' && !returnPlayer") == "true"
        script(first, "mic.click(); true")
        until(lambda: app.pairing.player is not None, "second audio start")
        app.pairing.audio_seen -= 61
        app.pairing.tick()
        assert app.pairing.player is not None
        assert script(first, "testTrack.readyState") == "live"
        script(first, "mic.click(); true")
        until(lambda: app.pairing.player is None, "explicit stop after silence")
        print("PASS denied capture, synthetic Web Audio -> worklet -> WSS -> playback stdin,"
              " real meter, manual stop and persistence through silence")
        tap(app, "Від’єднати")
        until(lambda: "відкликано" in mobile(first), "revoked")

        second = request(scan(app), cert)
        until(lambda: app.pairing.phase == "pending", "new invitation")
        tap(app, "Відхилити")
        until(lambda: "відхилено" in mobile(second), "denied")
        third = request(scan(app), cert)
        until(lambda: app.pairing.phase == "pending", "pending expiry")
        app.pairing.clock = lambda: app.pairing.deadline
        tap(app, "Підтвердити")
        assert app.pairing.phase == "expired"
        until(lambda: "минув" in mobile(third), "expired at approval boundary")
        scan(app)
        app.pairing.clock = lambda: app.pairing.deadline
        app.pairing.tick()
        assert app.pairing.phase == "expired"

        fourth = request(scan(app), cert, grant=True)
        until(lambda: app.pairing.phase == "pending", "reconnect request")
        assert app.pairing.player is None and not app.pairing.listening
        assert script(fourth, "capture.context === output") == "true"
        assert script(fourth, "clipPanel.closest('header') !== null") == "true"
        assert script(fourth, "button.children[1].src.endsWith('/arrow-right.svg')") == "true"
        tap(app, "Підтвердити")
        until(lambda: app.pairing.player and app.pairing.listening, "automatic duplex activation")
        until(lambda: script(fourth, "mic.getAttribute('aria-pressed')") == "true", "mic acknowledged")
        until(lambda: "Підключено" in mobile(fourth), "reconnected")
        script(fourth, "document.querySelector('#action').click(); true")
        until(lambda: app.pairing.phase == "disconnected", "peer disconnected")
        until(lambda: script(fourth, "testTrack.readyState === 'ended' && !duplexContext") == "true",
              "disconnect releases both channels and the shared context")
        stalled = request(scan(app), cert)
        until(lambda: app.pairing.phase == "pending", "stalled peer request")
        # Never dispatch the mobile echo between approval and the simulated timeout.
        tap(app, "Підтвердити")
        app.pairing.clock = lambda: app.pairing.sent + 12
        app.pairing.tick()
        assert app.pairing.phase == "disconnected"
        until(lambda: "новий QR" in mobile(stalled), "unresponsive peer")
        print("PASS native frame, QR decode, TLS/WSS, code match, approval, two-sided RTT,"
              " replay, revoke, deny, expiry, fresh-QR reconnect, peer disconnect and heartbeat timeout")
    finally:
        app.exit_widget()
