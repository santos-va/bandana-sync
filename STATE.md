# Current state

- BS-001 Stage A: Linux standalone widget built and launched on Ubuntu 26.04.1. Original source preserved. See the [desktop guide](apps/desktop/README.md) and [verification journal](docs/journal/2026-12-10-first-connection.md).
- Branch feature/first-connection contains the reconciled main governance and Stage A implementation e3576c3 and native GTK/login update ebb24ea. Shared core and view are independent of the Linux adapter. The widget opens disconnected.
- Owner confirmed seeing the preview and requested migration. Legacy tray is disabled with rollback saved. New widget is installed per user and starts in the tray by default. The generated login entry was exercised in the current session. A fresh-login check and independent PR review remain pending.
- Active claims: none after this session. [BS-001](https://github.com/santos-va/bandana-sync/issues/1) remains open.
- BS-001 Stage B implementation c8ace5a: dev3 introduced QR pairing. An actual decoded QR, HTTPS/WSS, desktop approval and two-sided status passed on the workstation. The installed LAN listener also passed local CA and IP validation. See the [pairing journal](docs/journal/2026-12-10-pairing.md).
- Physical QR and status acceptance: desktop reached connected and the owner confirmed the connected label in iPhone Safari.
- Dev11 (a72365e) is installed per user. Owner reported weak return level and early microphone meter saturation on dev10. Quiet return PCM now receives bounded gain, both meters use the same -48 to 0 dBFS scale, and mobile controls use outlined colored icons. Synthetic levels and packaged duplex passed. Live loudness and the physical iPhone output route remain open. See the [level audit](docs/journal/2026-12-10-duplex.md#return-level-and-meter-audit).

- Latest physical dev11 report: the same directional meter appeared to react to both speakers, and playback remained at the upper receiver. The source of the cross-response is unknown. Next session starts with the [duplex handoff and isolation checks](docs/wiki/duplex-handoff.md). Owner requested documentation before further fixes.

- Dev12 is installed per user. Fixed reproducible retention of an idle playback stream when the approved program has a running alternative. Both screens passed isolated directional meter checks. See the [dev12 evidence](docs/journal/2026-12-10-duplex.md#multiple-playback-streams). Physical attribution and iPhone loudspeaker acceptance remain open.

- Dev13 mobile assets installed per user for the next fresh QR. Automatic authorized return remains available; tapping the speaker uses the original 1.0.2 direct player, and manual stop is separate. Packaged WebKit and isolated routing passed. Owner reports silence on the preceding configuration. Physical loudness and route are pending. [Original player evidence](docs/journal/2026-12-10-duplex.md#original-local-speaker-activation).
