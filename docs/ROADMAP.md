# Roadmap

All items are planned until verified by tests.

## M0 — Widget and QR
- Preserve the original HTML prototype before refactoring.
- Create desktop and mobile views with shared visual tokens and explicit UI states.
- Implement HTTPS onboarding, short-lived one-use invitations (proposed TTL: 120 seconds), explicit host approval, and revocation.
- Verify QR expiry, replay rejection, denied permission, disconnection, reconnect and real round-trip latency.
- Test on a real phone and desktop before marking complete.

## M1 — Voice
- User-initiated microphone permission; visible capture indicator; local VAD; WebRTC audio.
- Pause transport during silence, stop microphone after 60 seconds of inactivity, allow manual stop at any time.

## M2 — Data
- User-selected files and explicitly approved clipboard sharing; recipient selection and transfer progress.
- Browser restrictions must be respected; native adapters may provide additional user-authorized capabilities.

## M3 — Multi-device
- Stable device identity separate from IP address; per-device trust and capabilities.
- One-to-many sessions with explicit routing, independent connection states and per-device revocation.
- LAN and internet transports; authenticated signaling; optional relay for connectivity.
- Never broadcast private data by default.

## M4 — Native and software integrations
- Linux desktop first; macOS and Windows next.
- Browser/PWA first on mobile; Android and iOS native adapters subsequently.
- Evaluate Tauri for desktop and native mobile wrappers before committing to a framework.
- Versioned SDK and scoped agent bridge, including BMCP.
- Voice commands require confirmation for sensitive actions.

## M5 — Release
- Cross-platform compatibility matrix, signed native packages, update and rollback policy, privacy documentation, security review, integration tests.

## Proposed repository layout
apps/{web,desktop,mobile}, packages/{core,protocol,widget,transport,sdk}, services/{signaling,relay}, adapters/{linux,macos,windows,android,ios,bmcp}, prototypes/, tests/, docs/.

Keep platform APIs out of shared core. Negotiate capabilities and protocol versions rather than assuming all devices support the same functions.
