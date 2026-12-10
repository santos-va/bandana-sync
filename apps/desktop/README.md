# Bandana Desktop

Target: Linux first, then macOS and Windows. Evaluate Tauri 2 as native shell; shared frontend and protocol remain independent of it.

## First launch acceptance
- Compact standalone window, optional always-on-top, explicit close and tray controls.
- Visible disconnected state; no simulated latency or connection.
- QR invitation UI enabled only when a real pairing service is available.
- No microphone or clipboard access at startup without user authorization.
- Keep existing widget until new build is installed and tested. Disable old autostart only after identifying its actual entry; preserve rollback.

## Status
Implementation pending. No installer or running desktop process is available yet.
