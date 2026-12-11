# Current state

**Milestone.** First Connection. Main carries the shared agent workflow. The Linux widget, portable session core, pairing and phone audio are on the First Connection feature branch. Check the [product PR](https://github.com/santos-va/bandana-sync/pull/2) for its current head and review status.

**Last product decision.** Dev13 preserved automatic return playback and restored the original tap-activated phone player to investigate quiet receiver output. The packaged WebKit and isolated Linux routing tests passed. See the [implementation journal at the tested revision](https://github.com/santos-va/bandana-sync/blob/f64535cb07d2d0f617f7f9305b60f2b7b6a5fc4d/docs/journal/2026-12-10-duplex.md#original-local-speaker-activation).

**Physical result, December 11.** The owner reported silence and inactive handset indicators. The host showed a connected session. Its microphone meter moved; the application-return meter stayed at zero during a short sample. Speech timing was unverified, so the failing boundary remains unknown.

**Start the next session here.**
1. Fetch origin, verify the product PR head and worktree, then open the [module audit](https://github.com/santos-va/bandana-sync/blob/c69824d1d1d7950074413a69d3758e1a8f3e9fc4/docs/journal/2026-12-11-module-audit.md) and its linked contracts. The packaged checks passed; the handset outcome remains open.
2. For the audio investigation, confirm an approved peer, selected application and running playback streams. During one identifiable reply compare stream selection, host return level, delivery and the phone indicator. Collect levels and timing without recording the conversation.
3. Record what each screen actually showed and what the owner heard. Choose the smallest change justified by the first failing boundary. For another owner request, use its scope and acceptance checks instead.
