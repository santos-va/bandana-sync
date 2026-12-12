# Current state

**First Connection.** The [product PR](https://github.com/santos-va/bandana-sync/pull/2) carries dev15. The owner reported no audible return and no handset meter movement with the previous direct application tap. Connected Linux measurements showed zero return. The cause of the earlier silence is unresolved.

**Decision and evidence.** QR invitations now expose a manually selectable Bandana Output. The user-installed widget created and removed it while the existing DisplayPort output remained default. An isolated tone reached the new monitor. The packaged GTK/WebKit checks passed. See the [verification journal](docs/journal/2026-12-11-bandana-output.md) and [source contract](apps/desktop/README.md#bandana-output).

**Next.** Scan a fresh QR, approve the named return source, direct the test player's output to Bandana Output, then compare the desktop meter, handset meter and audible sound during the same passage. The owner heard the direct synthetic phrase clearly from the iPhone and saw the phone indicator respond. Normal Chromium voice remains inaudible. A second playback stream opened after the initial stream was routed. Verify every new stream during the next real reply.
