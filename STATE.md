# Current state

- BS-001 Stage A: Linux standalone widget built and launched on Ubuntu 26.04.1. Original source preserved. See the [desktop guide](apps/desktop/README.md) and [verification journal](docs/journal/2026-12-10-first-connection.md).
- Branch feature/first-connection contains the reconciled main governance and Stage A implementation e3576c3 and native GTK/login update ebb24ea. Shared core and view are independent of the Linux adapter. The widget opens disconnected.
- Owner confirmed seeing the preview and requested migration. Legacy tray is disabled with rollback saved. New widget is installed per user and starts in the tray by default. The generated login entry was exercised in the current session. A fresh-login check and independent PR review remain pending.
- Active claims: none after this session. [BS-001](https://github.com/santos-va/bandana-sync/issues/1) remains open.
- Next: trusted HTTPS onboarding, expiring one-use invitations, approval, revocation and live transport. Two-device verification is outstanding. Voice and other platforms follow the [roadmap](docs/ROADMAP.md).
