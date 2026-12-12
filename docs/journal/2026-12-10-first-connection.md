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

## Owner-visible verification and login migration, 2026-12-10

After the owner confirmed seeing the Stage A preview and requested a handover, implementation ebb24eab2dbf0ec16c6c5eb87f2f5b3df9621ea6 replaced the desktop WebKit view with a native GTK card. The browser view remains available. Both share the initial session data and microphone artwork. The original HTML was retained. The dev2 package adds a default-on XDG autostart conffile. Login starts the tray, an ordinary launch shows the single running instance, and Quit exits.

Measured aggregate proportional set size (PSS) from /proc for the widget's cgroup. CPU is the change in cgroup cpu.stat usage over eight idle seconds, as a percentage of one logical CPU. These are local samples.

| Mode | Processes | PSS, MiB | Idle CPU |
| --- | ---: | ---: | ---: |
| dev1 open window | 3 | 157.2 | 0.029% |
| dev2 login, tray only | 1 | 25.0 | 0.000% |
| dev2 open window, settled | 1 | 28.5 | 0.001% |

An earlier sample just after opening the native window included transient helpers (35.5 MiB across four processes). A trial WebKit version and early background launches did not consistently reduce the footprint. The final package removes the engine and passes real command-line options to GTK.

Rebuilt and extracted dev2, validated both desktop files, inspected the manifest, ran apt-get -s install and exercised the extracted and source GTK adapters. Tray hide/reopen/quit, XWayland pin/unpin, visible disconnected status and both core tests passed. Native Wayland without the tray typelib passed status and close and skipped tray/pin. The retained browser card loaded the shared JSON and SVG in WebKit. Inspected an actual capture of the native window. dev2 package SHA-256: 6d5f6c71f7661fa790fba9ea2a25670e3bf3d36425cfdd25f865c684f723f2a2.

Installed the packaged runtime and tray dependency in a persistent user prefix. System package installation was unavailable without administrative privileges. Started the actual unit generated from the user's XDG entry, verified tray registration, relaunched via the desktop entry, checked the same main PID and invoked Hide via the registered tray menu. The owner session remained logged in; a fresh-login cycle is pending.

Backed up the identified legacy unit, enablement link and launcher before disabling the unit and hiding its launcher. Verified the legacy indicator disappeared from the panel watcher, the new one remained registered, and the separate LAN and reply-meter services stayed active. The private rollback script passed shell syntax validation. Re-enabling the old widget was not exercised on the migrated session. Unrelated launchers were retained. Physical phone pairing, independent PR review and hosted CI remain open.
