# Linux desktop widget

The dark panel, angled blue accent and microphone orb follow the preserved HTML prototype. The static orb represents an inactive microphone. The view imports the shared core's idle state. Pairing is unavailable in this build.

## Run and build

On a graphical Linux desktop with Python 3, PyGObject, GTK 3 and WebKit2GTK 4.1 introspection:

```sh
/usr/bin/python3 apps/desktop/widget.py
python3 apps/desktop/build.py /tmp/bandana-sync.deb
dpkg-deb -x /tmp/bandana-sync.deb /tmp/bandana-preview
/tmp/bandana-preview/usr/bin/bandana-sync
```

The dpkg-deb builder packages an explicit file list plus a command and desktop menu entry. The tray uses gir1.2-ayatanaappindicator3-0.1 and a compatible desktop panel. Source launches without that typelib still have window controls. Closing exits the application. Reopening starts disconnected. Keyboard controls include native button mnemonics and Ctrl+Q. GNOME uses XWayland for optional always-on-top when DISPLAY is available. Set GDK_BACKEND=wayland for native Wayland, where the pin control is disabled.

## Module contracts

- widget.py owns the window, tray, native actions and ephemeral WebKit context. Its in-process URI handler serves four named, read-only assets with explicit MIME types. The view restricts navigation, denies permission requests and has no network transport. A failed page load changes the window title. A module failure leaves the unavailable-state label visible.
- packages/widget holds portable HTML, CSS visual tokens and a view module reading initialState from packages/core/session.mjs. A future adapter can host the same view.
- The core's transition(state, event, now) computes session state without platform I/O. Invalid events return the existing state. The caller supplies expiration events. Pending approval expires at the invitation deadline. An approved request still needs transport readiness. Authentication, per-device capabilities and routing belong to subsequent milestones.
- build.py takes an output path and requires dpkg-deb. It stages files in a temporary directory, propagates build failures and creates no autostart entries or installation scripts.

## Verification and rollback

Run node --test tests/session.test.mjs and /usr/bin/python3 tests/desktop.py from the repository root. The latter requires a graphical desktop and xprop for the X11 stacking check. Supply an extracted widget.py path to exercise the packaged assets. The test reports unavailable tray or pin checks individually.

Close the preview to roll back. The separate legacy widget keeps its startup configuration. See the [verification journal](../../docs/journal/2026-12-10-first-connection.md).
