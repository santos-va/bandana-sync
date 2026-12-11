# Shared agent workflow

On December 11, main at 8a3cc8f contained governance and planning files. First Connection at f64535c also contained packages/core/initial-state.json, the session reducer, Linux and phone adapters, tests and a more recent physical handoff. The local checkout tracked the feature branch. The historical local session path resolved to the same checkout.

[Workflow issue](https://github.com/santos-va/bandana-sync/issues/3): reconcile AGENTS.md and STATE.md, preserve the product draft, and use Git as the shared delivery channel. The core reducer owns invitation, authorization and connection transitions; workstation audio and installation are adapter concerns. Startup synchronization, validation, publication and merge responsibilities now live in the root instructions. The compact state records current product evidence and the next discriminating test. Review each against the actual branch at startup.

Verification covers tracked Markdown targets, safe fast-forward synchronization, remote PR heads and local/main/feature agreement. This governance change has no runtime implementation or deployment. Physical sound acceptance requires a separate device test.
