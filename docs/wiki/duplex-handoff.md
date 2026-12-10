# BS-001 duplex audio handoff

Start from feature/first-connection. The inspected runtime baseline is dev11, implementation a72365e and repository revision 3069dad. Read [agent rules](../../AGENTS.md), [current state](../../STATE.md), [first connection](../tasks/FIRST-CONNECTION.md) and [the verification journal](../journal/2026-12-10-duplex.md). This handoff records the owner's correction and the investigation on 2026-12-10. Further runtime fixes belong to the next session.

## What failed on the physical test

- **Directional meters.** The owner reported that both their speech and the computer's spoken reply lit the meter they understood to mean phone microphone input. They want independent phone-to-computer and computer-to-phone indicators, each responding to its own signal. The exact screen or combination of screens exhibiting the symptom was not independently established.
- **Physical output.** The owner heard return speech only through the upper receiver of the iPhone. The requested outcome is audible speakerphone playback during simultaneous phone microphone capture. The owner previously reported automatic connection and audible return. The dev11 desktop gain test measures digital amplitude. It does not identify a phone output port.
- **Observed on the host.** While GTK reported connected, one accessibility sample read approximately 0.58 on the device microphone bar and 0.00 on program return. PipeWire showed running input and output streams for the selected program. No time-aligned labeled speech or handset reading accompanied that sample. The live comparison did not identify which voice was active. Source selection, acoustic pickup, digital routing and UI mapping are investigation points, not established causes.

## Verified paths and signal ownership

| Boundary | Producer and consumer | What to inspect |
| --- | --- | --- |
| Phone capture | [voice.js](../../apps/mobile/voice.js) acquires the track in prepareVoice. The [worklet](../../apps/mobile/voice-worklet.js) computes RMS and gated PCM. | Local RMS drives mobile level. Approved binary frames reach Pairing.message in [pairing.py](../../apps/desktop/pairing.py), which sets mic_level and feeds the virtual source. |
| Desktop return | AudioRoutes.apply in [audio_routes.py](../../apps/desktop/audio_routes.py) selects a program playback stream by serial. Pairing.pc_packet applies ReturnLevel, computes pc_level and sends remote PCM when listening. | Check the selected stream and links while the program actually speaks. Multiple streams for the same program can exist. Meter updates and audio delivery have separate conditions. |
| Phone return | [pair.html](../../apps/mobile/pair.html) maps pcLevel to pcMeter. [speaker.js](../../apps/mobile/speaker.js) binds pcMeter to pc-level and receiveSound schedules the PCM into the media element's stream. | The return meter shows host sample level. It cannot confirm sound pressure or which speaker played it. Check prepareSpeaker, updateAudioRoute and the real microphone track state together. |
| Desktop view | Desktop.render_pairing in [widget.py](../../apps/desktop/widget.py) writes mic_level to the first GTK bar and pc_level to the second. | Compare both bar labels, arrows and readings with the handset's two ribbons. The colored buttons represent channel state, separately from these ribbons. |

## Previous workstation implementation

The disabled legacy widget unit pointed to the existing per-user directory `~/.local/share/iphone-mic/lan/`. These are local files outside this repository. Inspected `mic.js` (startMic and audioUnlocked), `speaker.js` (updateAudioMode, unlockSpeaker, fillReplyBuffer and attachSpeaker), `speaker.py` (route and stream), and identified `reply_meter.py` (levels and meter). The phone enabled the speaker action after successful microphone startup. A separate tap primed a separate playback context. Quiet replies received bounded makeup gain. On Linux, return audio used a temporary virtual sink and scoped stream routing. These are comparison points. Neither source inspection nor the older test notes establish the transducer used on this phone in the present session. Preserve the legacy runtime, launcher, configuration, pairing credentials and rollback. Use a separate comparison session if needed.

## Next session acceptance sequence

1. Recheck the branch, installed revision, open claims and live peer state. Record device/browser version if supplied, active audio accessory, selected desktop program and its playback stream. Use level readings and scoped graph metadata; no conversation recording is necessary.
2. With the phone microphone active and the selected program silent, speak into the phone. Record both meter readings on each screen and whether incoming speech reaches the selected program.
3. With the phone microphone manually stopped, play an identifiable passage in the selected program. Verify return activity on both devices, no ongoing phone-input signal after meter decay, and actual handset audibility. Inspect the selected playback serial and links if the host return stays at zero. Repeat with the phone mic enabled. A change only after enabling the mic warrants an acoustic pickup or OS route check.
4. Compare the old and new startup sequence and routing on the same handset, at the same system volume, one session at a time. Record which speaker the owner hears during duplex operation. Keep the two meter outcomes and the speakerphone outcome as independent acceptance items.
5. Apply the smallest change supported by that evidence. Exercise [pairing tests](../../tests/pairing.py) and [isolated route tests](../../tests/routes.py) before repeating the physical test. Preserve existing QR approval, independent stop and clipboard behavior. Document exact results and unresolved conditions in the [journal](../journal/2026-12-10-duplex.md).

## Handoff verification

Inspected the dev11 source, legacy source locations and one live GTK and PipeWire snapshot. The hosted Wiki setting was enabled but its Git remote returned repository not found. Use the [repository wiki index](index.md). No runtime change or new physical acceptance occurred during this documentation step.

## Follow-up on playback stream selection

See the [multiple-stream investigation](../journal/2026-12-10-duplex.md#multiple-playback-streams) for the Linux selection change and isolated checks. Resume physical steps 2–4 with the tested build and a connected handset. Record both directions on each screen and the heard output with capture on and off.

Dev13 provides an on-handset comparison of automatic and original tap-created playback. Scan a fresh QR, keep capture and volume fixed, and listen before and after pressing the speaker icon. Record each audible output and level separately. See [the verified original player and dev13 tests](../journal/2026-12-10-duplex.md#original-local-speaker-activation).
