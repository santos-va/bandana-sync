# Current state

**Milestone.** First Connection. Main carries the shared agent workflow. The Linux widget, portable session core, pairing and phone audio are on the First Connection feature branch. Check the [product PR](https://github.com/santos-va/bandana-sync/pull/2) for its current head and review status.

**Last product decision.** Dev13 preserved automatic return playback and restored the original tap-activated phone player to investigate quiet receiver output. The packaged WebKit and isolated Linux routing tests passed. See the [implementation journal at the tested revision](https://github.com/santos-va/bandana-sync/blob/f64535cb07d2d0f617f7f9305b60f2b7b6a5fc4d/docs/journal/2026-12-10-duplex.md#original-local-speaker-activation).

**Physical result, December 11.** The owner reported silence and inactive handset indicators. The host showed a connected session. Its microphone meter moved; the application-return meter stayed at zero during a short sample. Speech timing was unverified, so the failing boundary remains unknown.

The [module audit](docs/journal/2026-12-11-module-audit.md) maps the implemented boundaries and tests. Its packaged checks passed; physical return remains unresolved.

**Next.** During a known application reply, correlate the selected playback stream with the host return meter, delivered audio and the handset indicators. Verify audibility and physical output on the handset. Keep microphone and return results separate.
