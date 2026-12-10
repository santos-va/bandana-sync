# Bandana Sync

A permission-driven multi-device interface for humans, software and AI agents.

The [standalone Linux widget](apps/desktop/README.md) launches in a disconnected state. The [original HTML prototype](prototypes/Bandana-Sync.html) is preserved. Network pairing is the next BS-001 stage.

## Architecture
A shared versioned protocol and core manage device identities, sessions, routing and capability policies. Web, Linux, Windows, macOS, Android and iOS clients use platform adapters. SDK and Agent Bridge integrate software and BMCP. The Zero Touch Interface minimizes manual interaction after explicit authorization.

## First milestone
Desktop widget displays a short-lived single-use QR invitation; phone opens HTTPS onboarding; desktop approves pairing; both show verified connection state and measured round-trip latency.

## Principles
Local-first where practical; explicit permissions, visible capture state, revocable trust, selected recipients, no fake telemetry, no secrets in Git.

See [Roadmap](docs/ROADMAP.md).
