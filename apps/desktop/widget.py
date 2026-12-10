#!/usr/bin/python3
"""Linux desktop adapter for the local Bandana Sync widget."""
import io
import json
import os
import sys
from pathlib import Path

if os.environ.get("DISPLAY"):
    os.environ.setdefault("GDK_BACKEND", "x11,wayland")

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk

try:
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import AyatanaAppIndicator3 as Indicator
except (ValueError, ImportError):
    Indicator = None

PACKAGES = Path(__file__).resolve().parents[2] / "packages"
CARD_STYLE = b"""
#surface { background: #14161a; }
#card { background-image: linear-gradient(135deg, #24272c, #14161a 60%);
        padding: 14px; }
#card label { color: #f8f8fb; }
levelbar trough { min-height: 5px; background: #373c43; }
levelbar block { min-height: 5px; min-width: 0; border: 0; }
#phone-level block.filled { background: #42bf86; }
#phone-level block.filled.high, #phone-level block.filled.full { background: #ff9555; }
#computer-level block.filled { background: #58cfe3; }
#computer-level block.filled.high, #computer-level block.filled.full { background: #b093ff; }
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
    heading = Gtk.Box(spacing=8)
    heading.pack_start(title, True, True, 0)
    icon = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(PACKAGES / "widget/mic.svg"), 18, 18, True)
    heading.pack_end(Gtk.Image.new_from_pixbuf(icon), False, False, 0)
    card.pack_start(heading, False, False, 0)
    orb = Gtk.Image()
    card.pack_start(orb, True, True, 0)
    try:
        initial = json.loads((PACKAGES / "core/initial-state.json").read_text())
        idle = isinstance(initial, dict) and initial.get("phase") == "IDLE"
    except (OSError, ValueError):
        idle = False
    state = Gtk.Label(label="Без з’єднання" if idle else "Стан недоступний")
    state.set_name("state")
    card.pack_start(state, False, False, 0)
    detail = Gtk.Label(label="Відскануйте QR-код на iPhone у тій самій Wi-Fi мережі.")
    detail.set_name("detail")
    detail.set_line_wrap(True)
    detail.set_max_width_chars(32)
    detail.set_justify(Gtk.Justification.CENTER)
    card.pack_start(detail, False, False, 0)
    return surface, card, orb, state, detail


class Desktop(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="io.github.santos_va.BandanaSync",
                         flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.add_main_option("background", 0, GLib.OptionFlags.NONE, GLib.OptionArg.NONE,
                             "Start in the notification area", None)
        self.pairing = None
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
        if self.pairing:
            self.pairing.stop("revoked")
        self.hide_window()
        self.quit()

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="Bandana Sync")
        self.window.set_default_size(360, 255)
        self.window.connect("delete-event", self.close_window)
        layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.window.add(layout)
        surface, card, self.art, self.state_label, self.detail = status_card()
        layout.pack_start(surface, True, True, 0)
        self.meters = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.meters.set_no_show_all(True)
        self.bars = []
        for name, label in [("phone-level", "Мікрофон iPhone → комп’ютер"),
                            ("computer-level", "Звук ChatGPT → iPhone")]:
            row = Gtk.Box(spacing=8)
            row.pack_start(Gtk.Label(label=label, xalign=0), False, False, 0)
            bar = Gtk.LevelBar.new_for_interval(0, 1)
            bar.set_name(name)
            bar.add_offset_value("high", .5)
            bar.set_valign(Gtk.Align.CENTER)
            bar.get_accessible().set_name(label)
            row.pack_end(bar, True, True, 0)
            self.meters.add(row)
            self.bars.append(bar)
            row.show_all()
        card.pack_start(self.meters, False, False, 0)
        self.actions = Gtk.Box(spacing=6, halign=Gtk.Align.CENTER)
        card.pack_start(self.actions, False, False, 0)
        controls = Gtk.ButtonBox(spacing=8, border_width=6)
        card.pack_end(controls, False, False, 0)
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
        self.render_pairing()

    def start_pairing(self):
        try:
            from pairing import Pairing
            import qrcode
            from gi.repository import GdkPixbuf
            config_dir = Path(GLib.get_user_config_dir()) / "bandana-sync"
            config = json.loads((config_dir / "pairing.json").read_text())
            self.pairing = Pairing(config, self.render_pairing)
            image = qrcode.QRCode(box_size=4, border=4)
            image.add_data(self.pairing.origin + "/#" + self.pairing.token)
            output = io.BytesIO()
            image.make_image().save(output, format="PNG")
            loader = GdkPixbuf.PixbufLoader.new_with_type("png")
            loader.write(output.getvalue())
            loader.close()
            self.qr = loader.get_pixbuf()
            self.render_pairing()
        except (ImportError, OSError, ValueError, TypeError, KeyError, GLib.Error):
            if self.pairing:
                self.pairing.stop("revoked")
            self.detail.set_text("QR недоступний. Перевірте налаштування HTTPS, адресу мережі та доступність порту.")

    def render_pairing(self):
        link = self.pairing
        phase = link.phase if link else "idle"
        if not self.window:
            if phase == "pending":
                self.activate()
            return
        self.meters.set_visible(phase == "connected")
        if phase == "connected":
            for bar, value in zip(self.bars, (link.mic_level, link.pc_level)):
                bar.set_value(value)
            connection = f"Телефон на зв’язку · {link.rtt} мс"
            if link.player:
                connection += " · Мікрофон увімкнено"
            if link.listening:
                connection += " · Динамік увімкнено"
        if phase == "connected" and self.state_label.get_text() == "Підключено":
            self.detail.set_text(connection)
            return
        for child in self.actions.get_children():
            child.destroy()

        def action(label, callback):
            button = Gtk.Button.new_with_label(label)
            button.connect("clicked", lambda *_: callback())
            self.actions.add(button)

        if phase == "invite":
            self.art.set_from_pixbuf(self.qr)
        else:
            self.qr = None
            self.art.clear()
        if phase in ("invite", "pending", "connecting", "connected"):
            if phase == "invite":
                title, detail = "Запрошення", "QR діє 2 хвилини. Відкрийте його камерою iPhone у тій самій мережі."
            elif phase == "pending":
                title, detail = "Підтвердити підключення?", f"Звірте код {link.code} з кодом на телефоні."
                if link.voice_allowed:
                    detail += " Дозволити вхід із мікрофона iPhone?"
                if link.return_allowed:
                    detail += " Дозволити індикатор і передачу звуку ChatGPT на телефон?"
                action("Підтвердити", link.approve)
            elif phase == "connecting":
                title, detail = "З’єднання…", "Очікування відповіді телефону."
            else:
                title, detail = "Підключено", connection
            label = {"pending": "Відхилити", "connected": "Від’єднати"}.get(phase, "Скасувати")
            action(label, lambda: link.stop("denied" if phase == "pending" else "revoked"))
        else:
            title = "Без з’єднання"
            detail = {"expired": "Час запрошення минув.", "denied": "Запит відхилено.",
                      "disconnected": "Телефон від’єднався.", "revoked": "Сеанс завершено."}.get(
                          phase, "Підключіть iPhone через ту саму Wi-Fi мережу.")
            action("Показати QR-код", self.start_pairing)
        self.state_label.set_text(title)
        self.detail.set_text(detail)
        self.actions.show_all()

    def close_window(self, window, event):
        self.exit_widget()
        return True

if __name__ == "__main__":
    raise SystemExit(Desktop().run(sys.argv))
