"""Integration probe. Run in an isolated PipeWire session with an empty audio graph."""
from array import array
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import ExitStack
from unittest.mock import patch

from gi.repository import GLib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps/desktop"))
from audio_routes import AudioRoutes, InvitationOutput, MIC_PROPS, ReturnLevel, amplitude


def graph():
    return json.loads(subprocess.check_output(["pw-dump"]))


def wait(check, description):
    end = time.monotonic() + 6
    while not check():
        if time.monotonic() > end:
            raise AssertionError(description)
        GLib.MainContext.default().iteration(False)
        time.sleep(.002)


def wave(hz):
    return array("h", [round(3000 * math.sin(2*math.pi*hz*i/24000)) for i in range(960)])


def feed(player, sample):
    while player.poll() is None:
        try:
            player.stdin.write(sample)
            player.stdin.flush()
        except (BrokenPipeError, OSError):
            return
        time.sleep(.04)


def frequency(data):
    a = array("h", data)
    start = next(i for i, v in enumerate(a) if v > 500) + 600
    a = a[start:start+4800]
    assert len(a) == 4800
    return sum(x <= 0 < y for x,y in zip(a,a[1:])) * 24000 / len(a)


def props(name, media):
    return '{ node.name='+name+' application.process.binary=ChatGPT media.class='+media+' }'


if sys.argv[1:] != ["--probe"]:
    # Replay successive graph snapshots without opening a host audio stream.
    def playback(serial, state, binary="ChatGPT"):
        return {"id": serial, "type": "PipeWire:Interface:Node",
                "info": {"state": state, "props": {"object.serial": serial,
                         "media.class": "Stream/Output/Audio", "application.process.binary": binary}}}

    routes = AudioRoutes(lambda data: None, lambda: None)
    with patch("audio_routes.subprocess.Popen") as spawn, patch("audio_routes.os.set_blocking"), \
            patch("audio_routes.GLib.unix_fd_add_full", return_value=0):
        spawn.return_value.poll.return_value = None
        routes.apply([playback(10, "idle"), playback(20, "running", "Other")])
        assert routes.serial == "10"
        routes.apply([playback(10, "idle"), playback(20, "running", "Other"), playback(30, "running")])
        assert routes.serial == "30", "return tap retained idle playback"
        routes.apply([playback(10, "running"), playback(30, "running")])
        assert routes.serial == "30" and spawn.call_count == 2
        routes.close()
    print("PASS running playback selection, application scope and stable active serial")
    level = ReturnLevel()
    quiet = wave(900).tobytes()
    for _ in range(50):
        boosted = level.process(quiet)
    ratio = max(array("h", boosted)) / max(array("h", quiet))
    assert 3.9 <= ratio <= 4 and amplitude(boosted) > amplitude(quiet)
    full = array("h", [-32768, 32767] * 480).tobytes()
    assert level.process(full) == full
    assert level.process(bytes(1920)) == bytes(1920)
    assert amplitude(array("h", [80] * 960).tobytes()) == 0
    assert 0 < amplitude(quiet) < amplitude(full)
    print(f"PASS quiet return gain {20 * math.log10(ratio):.1f} dB, full-scale transient and silence")
    # Use a private socket, session bus and policy state; suppress hardware discovery.
    with tempfile.TemporaryDirectory() as runtime:
        config = Path(runtime) / "config/wireplumber/wireplumber.conf.d"
        config.mkdir(parents=True)
        (config / "90-test.conf").write_text(
            "wireplumber.profiles = { main = { monitor.alsa = disabled "
            "monitor.bluez = disabled monitor.v4l2 = disabled monitor.libcamera = disabled } }")
        env = dict(os.environ, XDG_RUNTIME_DIR=runtime, XDG_CONFIG_HOME=runtime+"/config",
                   XDG_STATE_HOME=runtime+"/state", PIPEWIRE_RUNTIME_DIR=runtime,
                   PIPEWIRE_REMOTE="pipewire-0")
        with ExitStack() as services:
            daemon = services.enter_context(subprocess.Popen(["pipewire"], env=env,
                                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            services.callback(daemon.terminate)
            wait(lambda: (Path(runtime) / "pipewire-0").is_socket(), "private PipeWire daemon")
            subprocess.run(["dbus-run-session", "--", sys.executable, __file__, "--probe"],
                           env=env, check=True)
    sys.exit(0)

with ExitStack() as stack, tempfile.TemporaryDirectory() as work:
    def process(args, **kw):
        p = subprocess.Popen(args, **kw)
        def end():
            p.terminate()
            p.wait(timeout=2)
        stack.callback(end)
        return p

    policy = process(["wireplumber"], stdout=subprocess.DEVNULL)
    subprocess.run(["pw-cli", "create-node", "adapter",
                    '{ factory.name=support.null-audio-sink node.name=lab_sink media.class=Audio/Sink '
                    'object.linger=true audio.position=[ FL FR ] }'], check=True, stdout=subprocess.DEVNULL)
    fmt = ["--raw", "--rate", "24000", "--format", "s16", "--channels", "1"]
    mic = process(["pw-cat","-p",*fmt,"--target","0","-P",MIC_PROPS,"-"], stdin=subprocess.PIPE)
    threading.Thread(target=feed,args=(mic,wave(500)),daemon=True).start()
    captured = bytearray()
    routes = AudioRoutes(captured.extend, lambda: mic.pid)
    stack.callback(routes.close)
    routes.refresh()
    wait(lambda: routes.scan is None, "scan source only")
    assert not routes.recorder and not captured
    sink = Path(work) / "mic.pcm"
    with sink.open("wb") as file:
        proc = process(["pw-record",*fmt,"-P",props("lab_app_input","Stream/Input/Audio"),"-"],stdout=file)
        app = process(["pw-cat","-p",*fmt,"--target","lab_sink","-P",
                       props("lab_app_output","Stream/Output/Audio"),"-"], stdin=subprocess.PIPE)
        threading.Thread(target=feed,args=(app,wave(900)),daemon=True).start()
        def graph_ready():
            if routes.recorder and routes.targets:
                return True
            routes.refresh()
            return False
        wait(graph_ready, "scoped mic and return routes")
        wait(lambda: len(captured)>48000 and sink.stat().st_size>48000,"both PCM directions")
        mic_hz, app_hz = frequency(sink.read_bytes()), frequency(captured)
        assert abs(mic_hz-500)<=5 and abs(app_hz-900)<=5, (mic_hz,app_hz)
        def digital_levels(data):
            a = array("h", data)[-4800:]
            return [abs(sum(v*complex(math.cos(i*2*math.pi*f/24000),
                                      math.sin(i*2*math.pi*f/24000)) for i,v in enumerate(a)))
                    for f in (500,900)]
        up, down = digital_levels(sink.read_bytes()), digital_levels(captured)
        assert up[0]>10*up[1] and down[1]>10*down[0], (up,down)
        app.terminate()
        app.wait(timeout=2)
        def return_released():
            routes.refresh()
            return routes.recorder is None
        wait(return_released, "return app disappeared")
        count = len(captured)
        size = sink.stat().st_size
        wait(lambda: sink.stat().st_size > size + 9600, "mic still live")
        assert len(captured) == count
        print(f"PASS isolated directions: phone input {mic_hz:.0f} Hz, application return {app_hz:.0f} Hz")

    # Even an existing sink with no explicit priority must retain default status.
    def is_default(name="lab_sink"):
        status = subprocess.run(["wpctl", "inspect", "@DEFAULT_AUDIO_SINK@"],
                                capture_output=True, text=True)
        return f'node.name = "{name}"' in status.stdout

    wait(is_default, "original system output")
    with ExitStack() as session:
        output = InvitationOutput()
        session.callback(output.close)
        captured = bytearray()
        monitor = AudioRoutes(captured.extend, lambda: None, output_name=output.name)
        session.callback(monitor.close)
        monitor.apply(graph())
        playback = process(["pw-cat", "-p", *fmt, "--target", output.name, "-"],
                           stdin=subprocess.PIPE)
        threading.Thread(target=feed, args=(playback, wave(750)), daemon=True).start()
        wait(lambda: len(captured) > 96000, "named output PCM")
        assert abs(frequency(captured) - 750) <= 5
        assert is_default(), "invitation displaced the existing output"
        output_id = next(x["id"] for x in graph()
                         if (x.get("info") or {}).get("props", {}).get("node.name") == output.name)
        subprocess.run(["wpctl", "set-default", str(output_id)], check=True)
        wait(lambda: is_default(output.name), "explicitly selected Bandana Output")
        playback.terminate()
        playback.wait(timeout=2)
    wait(lambda: all((x.get("info") or {}).get("props", {}).get("node.name") != output.name
                     for x in graph()), "invitation output cleanup")
    wait(is_default, "original output after selected sink removal")
    print("PASS Bandana Output creation, manual playback, default preservation and cleanup")
