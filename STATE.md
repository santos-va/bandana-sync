# Current state

- BS-001 Stage A: Linux standalone widget built and launched on Ubuntu 26.04.1. Original source preserved. See the [desktop guide](apps/desktop/README.md) and [verification journal](docs/journal/2026-12-10-first-connection.md).
- Branch feature/first-connection contains the reconciled main governance and Stage A implementation e3576c3 and native GTK/login update ebb24ea. Shared core and view are independent of the Linux adapter. The widget opens disconnected.
- Owner confirmed seeing the preview and requested migration. Legacy tray is disabled with rollback saved. New widget is installed per user and starts in the tray by default. The generated login entry was exercised in the current session. A fresh-login check and independent PR review remain pending.
- Active claims: none after this session. [BS-001](https://github.com/santos-va/bandana-sync/issues/1) remains open.
- BS-001 Stage B implementation c8ace5a: dev3 is installed in the user prefix. An actual decoded QR, HTTPS/WSS, desktop approval and two-sided status passed on the workstation. The installed LAN listener also passed local CA and IP validation. See the [pairing journal](docs/journal/2026-12-10-pairing.md).
- Next: verify scanning, TLS trust and live status on the physical iPhone over Wi-Fi. Voice and other platforms follow the [roadmap](docs/ROADMAP.md).
