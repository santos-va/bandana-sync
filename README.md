# Bandana Sync

A permission-driven multi-device interface for humans, software and AI agents.

Status: planning; the original voice widget is a local HTML prototype. Network pairing and native clients are not implemented.

## Architecture
A shared versioned protocol and core manage device identities, sessions, routing and capability policies. Web, Linux, Windows, macOS, Android and iOS clients use platform adapters. SDK and Agent Bridge integrate software and BMCP. The Zero Touch Interface minimizes manual interaction after explicit authorization.

## First milestone
Desktop widget displays a short-lived single-use QR invitation; phone opens HTTPS onboarding; desktop approves pairing; both show verified connection state and measured round-trip latency.

## Principles
Local-first where practical; explicit permissions, visible capture state, revocable trust, selected recipients, no fake telemetry, no secrets in Git.

See [Roadmap](docs/ROADMAP.md).
