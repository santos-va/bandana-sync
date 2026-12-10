#!/usr/bin/python3
"""Linux desktop adapter for the local Bandana Sync widget."""
import json
import os
import sys
from pathlib import Path

if os.environ.get("DISPLAY"):
    os.environ.setdefault("GDK_BACKEND", "x11,wayland")

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk

try:
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as Indicator
except (ValueError, ImportError):
    Indicator = None

PACKAGES = Path(__file__).resolve().parents[2] / "packages"
CARD_STYLE = b"""
#surface { background: #0c0d10; padding: 14px; }
#card { background-image: linear-gradient(135deg, #24272c, #14161a 60%);
        border: 1px solid #37393d; border-radius: 30px; padding: 20px; }
#card label { color: #f8f8fb; }
#accent { background: #aeeaff; }
#card #title { font-size: 23px; font-weight: bold; }
#card #state { font-size: 16px; font-weight: bold; }
#card #detail { color: #bec4cc; font-size: 14px; }
"""


def status_card():
    surface = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    surface.set_name("surface")
    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    card.set_name("card")
    surface.pack_start(card, True, True, 0)
    accent = Gtk.Box(halign=Gtk.Align.START)
    accent.set_name("accent")
    accent.set_size_request(35, 3)
    card.pack_start(accent, False, False, 0)
    title = Gtk.Label(label="Bandana Sync", xalign=0)
    title.set_name("title")
    card.pack_start(title, False, False, 0)
    orb = Gtk.Image.new_from_file(str(PACKAGES / "widget/mic.svg"))
    card.pack_start(orb, True, True, 0)
    try:
        initial = json.loads((PACKAGES / "core/initial-state.json").read_text())
        idle = isinstance(initial, dict) and initial.get("phase") == "IDLE"
    except (OSError, ValueError):
        idle = False
    state = Gtk.Label(label="Без з’єднання" if idle else "Стан недоступний")
    state.set_name("state")
    card.pack_start(state, False, False, 0)
    detail = Gtk.Label(label="Парування поки недоступне. Мікрофон вимкнено.")
    detail.set_name("detail")
    detail.set_line_wrap(True)
    detail.set_max_width_chars(32)
    detail.set_justify(Gtk.Justification.CENTER)
    card.pack_start(detail, False, False, 0)
    return surface, state


class Desktop(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="io.github.santos_va.BandanaSync",
                         flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.add_main_option("background", 0, GLib.OptionFlags.NONE, GLib.OptionArg.NONE,
                             "Start in the notification area", None)
        self.indicator = None
        self.window = None

    def do_startup(self):
        Gtk.Application.do_startup(self)
        style = Gtk.CssProvider()
        style.load_from_data(CARD_STYLE)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), style,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.set_accels_for_action("app.quit", ["<Primary>q"])
        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_: self.exit_widget())
        self.add_action(quit_action)
        if Indicator:
            self.indicator = Indicator.Indicator.new(
                "bandana-sync", "audio-input-microphone-symbolic",
                Indicator.IndicatorCategory.APPLICATION_STATUS)
            menu = Gtk.Menu()
            for title, action in [("Показати Bandana Sync", self.activate),
                                  ("Сховати вікно", self.hide_window),
                                  ("Вийти з Bandana Sync", self.exit_widget)]:
                item = Gtk.MenuItem(label=title)
                item.connect("activate", lambda _, callback=action: callback())
                menu.append(item)
            menu.show_all()
            self.indicator.set_menu(menu)
            self.indicator.set_status(Indicator.IndicatorStatus.ACTIVE)
            self.hold()

    def do_command_line(self, command):
        if not command.get_options_dict().contains("background") or not self.indicator:
            self.activate()
        return 0

    def hide_window(self):
        if self.window:
            self.window.destroy()
            self.window = self.state_label = self.pin = None

    def exit_widget(self):
        self.hide_window()
        self.quit()

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="Bandana Sync")
        self.window.set_default_size(360, 385)
        self.window.connect("delete-event", self.close_window)
        layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.window.add(layout)
        card, self.state_label = status_card()
        layout.pack_start(card, True, True, 0)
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
        self.window.show_all()

    def close_window(self, window, event):
        self.exit_widget()
        return True

if __name__ == "__main__":
    raise SystemExit(Desktop().run(sys.argv))
