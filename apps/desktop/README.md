# Linux desktop widget

Bandana Sync opens a native GTK card with the original dark panel, blue accent and microphone orb. The static orb and status label show the disconnected state. Pairing is unavailable in this build.

## Run and build

On a graphical Linux desktop with Python 3, PyGObject, GTK 3 and SVG image loading:

```sh
/usr/bin/python3 apps/desktop/widget.py
python3 apps/desktop/build.py /tmp/bandana-sync.deb
dpkg-deb -x /tmp/bandana-sync.deb /tmp/bandana-preview
/tmp/bandana-preview/usr/bin/bandana-sync
```

The menu launcher opens the window. Installing the Debian package supplies an XDG autostart entry that runs bandana-sync --background at graphical login. A compatible status panel and the Ayatana indicator typelib provide the tray menu. Starting in the background without the typelib opens the window so controls remain accessible. Starting from the menu presents the existing instance.

Choose Show or Hide in the tray to open the card or release its window. Close and Ctrl+Q exit until the next launch. GNOME uses XWayland for optional always-on-top when DISPLAY is available. The pin control is disabled on native Wayland.

To turn off future login startup, disable Bandana Sync in your desktop startup settings or create a same-named entry under the user's XDG configuration directory, autostart/bandana-sync.desktop, with Hidden=true. Re-enable it in startup settings or remove the disable override to inherit the packaged default.

## Module contracts

- widget.py owns the GTK application, indicator, window and keyboard actions. Login startup initializes the tray only. Opening the card loads the shared local initial state and artwork. An unreadable or invalid state file displays an unavailable label. GTK redraws on demand. The desktop runtime has no browser engine, polling loop, transport or capture API.
- packages/core/initial-state.json supplies the initial session data to both the Linux card and session.mjs. The portable reducer's transition(state, event, now) computes state without platform I/O. Invalid events return the existing state. The caller supplies expiration events. Pending approval expires at the invitation deadline. An approved request still needs transport readiness.
- packages/widget holds the portable browser view, styles and shared SVG. The browser imports the core reducer's initial state. The desktop shares its data and artwork and uses native window controls. Authentication, per-device capabilities and routing belong to subsequent milestones.
- build.py takes an output path and requires dpkg-deb. It packages an explicit runtime file list, launcher and XDG entries and propagates build failures. The system-wide autostart file is a Debian conffile. There are no maintainer scripts to alter existing users' settings or start processes during installation.

## Verification and rollback

Run node --test tests/session.test.mjs and /usr/bin/python3 tests/desktop.py from the repository root. The latter requires a graphical desktop and xprop for the X11 stacking check. Supply an extracted widget.py path to exercise the packaged assets. The test reports unavailable tray or pin checks individually.

To revert the workstation migration, exit the new widget, disable its login entry, restore the saved legacy launcher and enable the saved legacy user unit. A private local rollback script records the workstation-specific paths. See the [verification journal](../../docs/journal/2026-12-10-first-connection.md).
