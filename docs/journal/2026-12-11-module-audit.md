# First Connection module audit

Starting revision 469d988 on feature/first-connection. The [issue claim](https://github.com/santos-va/bandana-sync/issues/1#issuecomment-7605025654) covers source comments, the desktop guide, wiki contracts, navigation and state. Inventory came from tracked files under apps, packages, tests and prototypes. Compare each producer to its consumer and map the checks actually exercising that interface. Preserve the existing transport, audio controls and original prototype. [Contract index](../wiki/module-contracts.md).

## Findings

- **Capability coupling.** [Pairing.message](../../apps/desktop/pairing.py) constructs AudioRoutes only for a peer that requested the return capability. [AudioRoutes.apply](../../apps/desktop/audio_routes.py) owns both the selected program's microphone target and its playback tap. A microphone-only peer can publish its virtual source but misses automatic per-program targeting. This follows from the branch condition; the shipped mobile page requests both capabilities. Add a microphone-only negotiation regression before decoupling the paths. This does not explain the reported duplex silence.
- **Legacy status.** [audioReply](../../apps/mobile/voice.js) still handles an idle reply mentioning a 60-second pause. The current host keeps capture across silence. Keep the compatibility distinction explicit before changing protocol behavior.
- **Coverage.** The portable reducer has its own tests; GTK pairing uses a separate state machine. Passing one suite alone cannot establish equivalent transitions. The static browser view has no dedicated DOM regression test. The pairing suite injects return packets and explicitly flushes the meter. The isolated route suite checks selection and PCM separately. A time-aligned application reply on the handset remains the next physical check.
- **Documentation repairs.** Consolidated the previous desktop contract section into one indexed wiki page, documented individual browser scripts, packaging, shipped test boundaries and the preserved prototype, and added purpose comments to the mobile entry page and clipboard script. No runtime logic changed.

## Executed checks

- Python AST parse for adapter and test sources; Node syntax checks for mobile scripts and portable modules. Three Node tests passed with `node --test tests/*.mjs`.
- `/usr/bin/python3 tests/routes.py` passed selection, bounded gain and separate 500/900 Hz paths. The isolated session emitted a nonfatal mount warning.
- Built and extracted the Debian package with build.py and dpkg-deb. Both desktop entries passed desktop-file-validate. In independent D-Bus sessions, tests/desktop.py against the extracted widget passed pin, tray, window and close; tests/pairing.py against the same widget passed the GTK/WebKit integration. Used the previously extracted QR and tray dependencies. Optional media/portal and bus teardown warnings occurred.
- Checked relative Markdown file and section links, source coverage and diff whitespace. Hosted Wiki Git lookup returned repository not found. The linked wiki is available in the repository. No handset acceptance, fresh-login test, system installation or external review was performed in this audit.
