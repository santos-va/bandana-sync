"""Exercise the actual GTK/WebKit window from a source or extracted package tree."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import time

adapter = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("apps/desktop/widget.py")
spec = importlib.util.spec_from_file_location("widget", adapter)
widget = importlib.util.module_from_spec(spec)
spec.loader.exec_module(widget)
from gi.repository import GLib


def wait(check, description):
    deadline = time.monotonic() + 15
    while not check():
        if time.monotonic() > deadline:
            raise AssertionError(description)
        GLib.MainContext.default().iteration(False)
        time.sleep(0.005)


app = widget.Desktop()
# Isolate the test instance from any normally launched widget.
app.set_application_id(None)
app.register(None)
app.activate()
try:
    wait(lambda: not app.view.is_loading(), "page load")
    def status_ready():
        result = []
        def evaluate_done(view, task):
            result.append(view.evaluate_javascript_finish(task).to_string())

        app.view.evaluate_javascript("document.querySelector('#state').textContent", -1,
                                     None, None, None, evaluate_done)
        wait(lambda: result, "status readback")
        return result == ["Без з’єднання"]

    wait(status_ready, "shared session module rendered disconnected state")
    assert app.get_accels_for_action("app.quit") == ["<Primary>q"] or (
        "<Control>q" in app.get_accels_for_action("app.quit"))
    assert app.view.is_ephemeral()
    assert not app.view.get_settings().get_enable_media_stream()
    assert app.window.get_visible()
    if app.pin.get_sensitive():
        def above():
            state = subprocess.check_output(
                ["xprop", "-id", hex(app.window.get_window().get_xid()), "_NET_WM_STATE"],
                text=True)
            return "_NET_WM_STATE_ABOVE" in state
        app.pin.clicked()
        wait(above, "window manager applied above")
        app.pin.clicked()
        wait(lambda: not above(), "window manager removed above")
        print("PASS window manager pin/unpin")
    else:
        print("SKIP above-window hint on this backend")
    if app.indicator:
        show, close = app.indicator.get_menu().get_children()
        app.window.hide()
        show.activate()
        wait(app.window.get_visible, "tray show")
        close.activate()
        print("PASS tray show/close")
    else:
        print("SKIP tray (Ayatana introspection unavailable)")
        app.window.close()
    wait(lambda: not app.get_windows(), "window closed")
    print("PASS native window, shared session status, ephemeral view and close")
finally:
    for window in app.get_windows():
        window.destroy()
