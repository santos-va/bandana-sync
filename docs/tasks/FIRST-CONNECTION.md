# BS-001 — First Connection

Status: Stage A built and exercised on Ubuntu. Owner confirmed viewing the first preview and authorized legacy tray retirement. The lightweight replacement and default login entry were exercised locally. A fresh-login check and independent review remain pending. See the [verification journal](../journal/2026-12-10-first-connection.md). Stage B physical connection confirmed by the owner on iPhone Safari and observed on the desktop. See the [pairing verification](../journal/2026-12-10-pairing.md). Stage C now includes an opt-in LAN voice path; physical audio acceptance and roadmap WebRTC transport remain open. See the [voice journal](../journal/2026-12-10-voice.md) and [duplex routing verification](../journal/2026-12-10-duplex.md).

## Stage A: desktop widget
Inspect local Ubuntu environment and existing widget/autostart without modifying it. Preserve owner HTML if available; otherwise report missing source rather than reconstructing it as original. Reuse shared visual design and core. Evaluate Tauri 2 and actual platform prerequisites. Implement standalone compact window, optional always-on-top, explicit close, disconnected state and accessible controls. No fake telemetry. Build and launch locally; record actual results. Only after owner-visible verification, disable identified old autostart entry with reversible backup; do not uninstall unrelated software.

## Stage B: QR pairing
Use real short-lived single-use invitations (proposed 120 seconds), trusted HTTPS onboarding, explicit desktop approval, replay rejection and revocation. Show accurate connection state and measured round-trip latency. Test expiry including pending approval, denial, disconnect and reconnect. Do not expose unauthenticated control APIs. Test on a physical phone and desktop.

## Stage C: voice (after pairing)
Explicit microphone permission, visible capture, manual stop and VAD. The 2026-12-10 owner decision supersedes the inactivity stop: keep enabled channels until manual stop or disconnect where the OS allows it. Browser restrictions apply. Files and clipboard follow separate milestones.

## Acceptance
Record build commands, platform/version, exact revision, automated test output, physical-device results and rollback method. Unavailable device tests remain pending. No claim of release readiness from a mockup or source commit alone.
