#!/usr/bin/python3
"""Linux desktop adapter for the local Bandana Sync widget."""
import os
from pathlib import Path

if os.environ.get("DISPLAY"):
    os.environ.setdefault("GDK_BACKEND", "x11,wayland")

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")
from gi.repository import Gdk, Gio, GLib, Gtk, WebKit2

try:
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as Indicator
except (ValueError, ImportError):
    Indicator = None

PACKAGES = Path(__file__).resolve().parents[2] / "packages"
ORIGIN = "bandana://widget/"
PAGE = ORIGIN + "widget/index.html"
ASSETS = {
    "widget/index.html": "text/html",
    "widget/widget.css": "text/css",
    "widget/view.mjs": "text/javascript",
    "core/session.mjs": "text/javascript",
}


def serve_asset(request, _data):
    uri = request.get_uri()
    name = uri.removeprefix(ORIGIN)
    try:
        if uri != ORIGIN + name or name not in ASSETS:
            raise FileNotFoundError(name)
        data = (PACKAGES / name).read_bytes()
    except OSError:
        request.finish_error(GLib.Error.new_literal(
            Gio.io_error_quark(), "Widget resource unavailable", Gio.IOErrorEnum.NOT_FOUND))
        return
    stream = Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(data))
    request.finish(stream, len(data), ASSETS[name])


class Desktop(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="io.github.santos_va.BandanaSync")
        self.indicator = None
        self.window = None

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="Bandana Sync")
        self.window.set_default_size(360, 385)
        self.window.connect("destroy", lambda *_: self.quit())
        layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.window.add(layout)
        context = WebKit2.WebContext.new_ephemeral()
        context.register_uri_scheme("bandana", serve_asset, None)
        context.get_security_manager().register_uri_scheme_as_cors_enabled("bandana")
        self.view = WebKit2.WebView(web_context=context)
        settings = self.view.get_settings()
        settings.set_enable_media_stream(False)
        settings.set_javascript_can_access_clipboard(False)
        self.view.connect("permission-request", self.deny_permission)
        self.view.connect("decide-policy", self.check_navigation)
        self.view.connect("load-failed", self.load_failed)
        layout.pack_start(self.view, True, True, 0)
        controls = Gtk.ButtonBox(spacing=8, border_width=6)
        layout.pack_end(controls, False, False, 0)
        self.pin = Gtk.ToggleButton.new_with_mnemonic("_Поверх вікон")
        self.pin.set_sensitive("X11" in type(Gdk.Display.get_default()).__name__)
        if not self.pin.get_sensitive():
            self.pin.set_tooltip_text("Для закріплення потрібен X11 або XWayland")
        self.pin.connect("toggled", lambda button: self.window.set_keep_above(button.get_active()))
        controls.add(self.pin)
        close = Gtk.Button.new_with_mnemonic("_Закрити")
        close.connect("clicked", lambda *_: self.window.close())
        controls.add(close)
        self.set_accels_for_action("app.quit", ["<Primary>q"])
        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_: self.window.close())
        self.add_action(quit_action)
        if Indicator:
            self.indicator = Indicator.Indicator.new(
                "bandana-sync", "audio-input-microphone-symbolic",
                Indicator.IndicatorCategory.APPLICATION_STATUS)
            menu = Gtk.Menu()
            for title, action in [("Показати Bandana Sync", self.window.present),
                                  ("Закрити Bandana Sync", self.window.close)]:
                item = Gtk.MenuItem(label=title)
                item.connect("activate", lambda _, callback=action: callback())
                menu.append(item)
            menu.show_all()
            self.indicator.set_menu(menu)
            self.indicator.set_status(Indicator.IndicatorStatus.ACTIVE)
        self.view.load_uri(PAGE)
        self.window.show_all()

    def check_navigation(self, view, decision, kind):
        if kind in (WebKit2.PolicyDecisionType.NAVIGATION_ACTION,
                    WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION):
            uri = decision.get_navigation_action().get_request().get_uri()
            if uri != PAGE or kind == WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION:
                decision.ignore()
                return True
        return False

    def deny_permission(self, view, request):
        request.deny()
        return True

    def load_failed(self, view, event, uri, error):
        self.window.set_title("Bandana Sync — помилка завантаження")
        return False


if __name__ == "__main__":
    raise SystemExit(Desktop().run())
