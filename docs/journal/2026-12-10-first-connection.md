# BS-001 — Linux widget verification, 2026-12-10

Codex session 20261210T200401Z tracked its claim in [issue 1](https://github.com/santos-va/bandana-sync/issues/1). A fresh checkout was required in the empty workspace. Main 8a3cc8f and feature a6d7f49 diverged from a39a4b6. Merge 09bbc0f brought governance into the feature branch. Implementation revision e3576c3a3cdcf45b94811f642f4d3cc2d3a7ba0a preserves the HTML, reuses the existing reducer and adds the adapter, portable view, package builder and tests. See git show --stat e3576c3 for exact paths.

## Platform and decisions

Ubuntu 26.04.1 LTS, GNOME Wayland with XWayland, WebKitGTK 2.52.6 and Node 24.22.3. Cargo and rustc were absent from PATH and pkg-config could not resolve gtk+-3.0 or webkit2gtk-4.1. GTK 3 and WebKit2 4.1 were available through Python GI. Selected those runtimes. No Tauri build attempted. The separate legacy widget's user unit was active and enabled before and after the checks.

## Executed locally

- cmp against the source HTML succeeded. Preserved SHA-256: 00eca30fb26ab95152f1733b409ade884d23638ee0850e044f4d17a53842c5df.
- node --test tests/session.test.mjs passed both tests. Covered approval and transport sequence, rejection, disconnect and expiration boundaries including pending approval.
- Built and extracted the Debian package with the commands in the [desktop guide](../../apps/desktop/README.md). Inspected its file list and validated the desktop entry. apt-get -s install of the local package resolved both the widget and the missing tray typelib. Local package SHA-256: 622ad2709fe5cfe50c41c095e1767ca90b312201ac7b459348ad9d1614773982.
- Ran tests/desktop.py against source and the extracted adapter on XWayland. Checked Ukrainian status from the actual core module, native pin/unpin via the window manager's X property, tray show/close and ephemeral view. Used GI_TYPELIB_PATH with a temporarily extracted Ubuntu tray typelib. The indicator library issued a deprecation warning. The standalone launcher created a separate 360 × 385 client window and registered a StatusNotifier item. Inspected an actual window capture.
- Native Wayland smoke test without the tray typelib passed window/status/close. Pin and tray were skipped in that configuration.
- Initial smoke tests exposed a GTK major-version mismatch and sampled the loading state before ES modules finished. Pinned GDK 3, served allowlisted module resources in-process and waited for rendered state. The GTK state getter did not confirm the requested stacking change. X11 property readback confirmed both transitions. An initial capture failed to open the display by name and a shell-launched preview ended before the next capture. A transient user-session preview and explicit X display produced the inspected capture.

## Open acceptance

Owner visual acceptance, independent review, CI, an installed-package run on a clean host and physical phone pairing are pending. The GitHub Wiki setting was enabled but the wiki Git remote returned repository not found. Canonical documentation remains in docs/wiki. No system installation or legacy migration occurred. Next implement trusted HTTPS invitations, explicit approval and replay/revocation checks, then verify on two devices.
