"""Exercise the actual GTK window from a source or extracted package tree."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import time

adapter = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("apps/desktop/widget.py")
sys.path.insert(0, str(adapter.resolve().parent))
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
assert app.window is None and "gi.repository.WebKit2" not in sys.modules
app.activate()
try:
    assert app.state_label.get_accessible().get_name() == "Без з’єднання"
    assert "gi.repository.WebKit2" not in sys.modules
    assert app.get_accels_for_action("app.quit") == ["<Primary>q"] or (
        "<Control>q" in app.get_accels_for_action("app.quit"))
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
        show, hide, close = app.indicator.get_menu().get_children()
        hide.activate()
        assert app.window is None and not app.get_windows()
        show.activate()
        wait(app.window.get_visible, "tray show")
        close.activate()
        print("PASS tray hide/reopen/quit")
    else:
        print("SKIP tray (Ayatana introspection unavailable)")
        app.window.close()
    wait(lambda: not app.get_windows(), "window closed")
    print("PASS native window, shared session status and close")
finally:
    for window in app.get_windows():
        window.destroy()
