# Linux desktop widget

Bandana Sync opens a native GTK card with the original dark panel, blue accent and microphone orb. The card fills the client frame. Show QR starts a single phone pairing session.

## Run and build

On a graphical Linux desktop with Python 3, PyGObject, GTK 3 and SVG image loading:

```sh
/usr/bin/python3 apps/desktop/widget.py
python3 apps/desktop/build.py /tmp/bandana-sync.deb
dpkg-deb -x /tmp/bandana-sync.deb /tmp/bandana-preview
/tmp/bandana-preview/usr/bin/bandana-sync
```

The menu launcher opens the window. Installing the Debian package supplies an XDG autostart entry that runs bandana-sync --background at graphical login. A compatible status panel and the Ayatana indicator typelib provide the tray menu. Starting in the background without the typelib opens the window so controls remain accessible. Starting from the menu presents the existing instance.

Choose Show or Hide in the tray to open the card or release its window. Close and Ctrl+Q exit until the next launch. GNOME uses XWayland for optional always-on-top when DISPLAY is available. The pin control is disabled on native Wayland.

To turn off future login startup, disable Bandana Sync in your desktop startup settings or create a same-named entry under the user's XDG configuration directory, autostart/bandana-sync.desktop, with Hidden=true. Re-enable it in startup settings or remove the disable override to inherit the packaged default.

## Pair a phone

Configure the host before requesting an invitation. Place pairing.json in the user's XDG configuration directory under bandana-sync. Supply an IPv4 address assigned to the computer's LAN interface, a free TCP port reachable by the phone, and absolute paths to a TLS server certificate and its private key. The certificate must cover that IP address and chain to a CA already trusted by the phone. Keep private keys and workstation configuration outside the repository. Example with documentation-only values:

```json
{"address":"192.0.2.10","port":8746,"certificate":"/path/to/server.pem","key":"/path/to/private-key.pem"}
```

Open the widget and choose Show QR. On the same LAN, scan with the phone camera, open the HTTPS page and request connection. Match the six-digit codes and approve on the computer. Both screens display connection status and measured round-trip time after a successful challenge and echo. Deny, revoke or close to end the session. A new connection requires a fresh scan. Use a valid, trusted certificate if the phone reports a TLS warning. If the page cannot open, check the selected interface and port reachability from the phone.

## Use the two audio directions

Pair with the current page and approve the microphone and selected program playback scopes on the desktop. On iPhone the microphone and speaker have separate switches. The phone microphone feeds a virtual PipeWire source named Bandana Microphone. The desktop adapter targets the selected program’s recording streams to that source while it exists. Other recording applications can explicitly select it. Speech is never written to the default playback sink.

The reverse meter samples the approved return source after host approval. Approved return playback starts automatically when the phone player is ready. Tapping the speaker icon switches to a dedicated playback context following the original local activation sequence. Tapping again restores the media player. The separate stop/resume control governs delivery while the return meter continues to show program levels. The original desktop application output route is preserved. If the application has no playback stream, the reverse tap is idle. Both meters map RMS from -48 to 0 dBFS. ReturnLevel applies up to 12 dB of gradually increasing gain to quiet desktop PCM, constrained by each frame’s peak. The return meter uses the processed samples. Incoming microphone PCM keeps its original gain. The mobile microphone, speaker and clipboard glyphs have white edges and change color with their states. Disconnect ends both channels. Silence gates packets. Manual stop, actual track loss, page teardown or disconnect releases capture. Ending a conversation in the selected application leaves the widget channel switches enabled while its socket remains connected.

Tap the phone–arrow–computer symbol to request microphone permission and prepare playback. Confirm the matching code and scopes on the desktop. Each channel starts as soon as the approved connection and its local audio context are ready. The microphone icon turns green on host acknowledgment. The speaker icon turns green when the tap-created playback context is running. The OS chooses the physical speaker. A pending connection can also be cancelled with the connection symbol. Denying microphone access permits listening. Where the Audio Session API is available, the page requests play-and-record before capture and playback once the microphone is acquired and the speaker is enabled. iOS controls the physical output route. Desktop approval includes an editable program selector (PipeWire application binary). The connected UI shows directional device icons and RTT.

## Text clipboard

The host can grant text clipboard exchange for the current session. On connection the desktop sends a snapshot. A successful phone write marks the clipboard icon purple. A single tap offers phone text to the desktop and turns green only after the desktop accepts it. Two taps within 320 ms cancel the single action and request the current desktop text. A successful phone write marks the icon yellow. The second gesture starts a deferred ClipboardItem write when supported. Permission errors stay visible and success messages remain accessible to screen readers. Disconnect cancels pending gestures and reads. Each transfer is limited to 32 KiB of UTF-8. There is no clipboard history. Shared icons include Feather v4.29.2 artwork under the bundled MIT license and project-drawn plug and QR symbols.

## Module contracts

See the [canonical module contracts](../../docs/wiki/module-contracts.md) for entry points, signal ownership, failure handling and coverage.

## Verification and rollback

Run node --test tests/session.test.mjs tests/voice.mjs and /usr/bin/python3 tests/desktop.py from the repository root. The latter requires a graphical desktop and xprop for the X11 stacking check. Supply an extracted widget.py path to exercise the packaged assets. The test reports unavailable tray or pin checks individually.

For the end-to-end test run /usr/bin/python3 tests/pairing.py. It requires a graphical desktop, openssl, the runtime dependencies, python3-zxing-cpp and gir1.2-webkit2-4.1. It creates temporary certificates and configuration, decodes the rendered QR, and exercises the mobile page via HTTPS and WSS. Supply a packaged widget.py path to test the extracted build. See the [pairing journal](../../docs/journal/2026-12-10-pairing.md).

Run /usr/bin/python3 tests/routes.py to exercise the two directions with separate tones in a private PipeWire/WirePlumber session (requires dbus-run-session). See the [duplex journal](../../docs/journal/2026-12-10-duplex.md).

To revert the workstation migration, exit the new widget, disable its login entry, restore the saved legacy launcher and enable the saved legacy user unit. A private local rollback script records the workstation-specific paths. See the [verification journal](../../docs/journal/2026-12-10-first-connection.md).

## Bandana Output

[InvitationOutput](audio_routes.py) creates a stereo PipeWire sink when [Pairing](pairing.py) opens an invitation. Each invitation has a fresh internal name, the visible description Bandana Output and a session priority of −1, below ordinary outputs while allowing an explicit WirePlumber default selection to win. No default-device or playback-stream metadata is written. When this is the only available sink, WirePlumber can select it. With an existing default such as DisplayPort, select Bandana Output manually for the desired player. Sound routed there before approval has no phone recipient.

[Desktop.start_pairing and render_pairing](widget.py) show the QR and an approval checkbox for Bandana Output. Leave it selected to monitor the sink, or clear it for the original selected-application tap. The application field still selects the microphone client. If the helper fails to start, the invitation reports the limitation and offers the existing route. After consent, AudioRoutes.apply resolves the sink serial and reads mono PCM with the existing no-fallback monitor. A missing sink yields no return; microphone routing stays separate. Pairing.stop closes the reader and terminates the owned loopback on expiry, cancellation, denial, disconnect or exit. The helper also receives a termination signal if its parent dies.

[build.py](build.py) packages this version as dev15 with pipewire-bin and util-linux. See [route tests](../../tests/routes.py), [packaged pairing checks](../../tests/pairing.py), and the [wiki](../../docs/wiki/index.md).
