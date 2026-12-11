# QR-scoped Linux output

Starting revision 9d3bf3c. [First Connection claim](https://github.com/santos-va/bandana-sync/issues/1#issuecomment-7621662813). The owner requested a manually selectable Bandana Output at QR creation with DisplayPort retained as default. The older scoped virtual sink and the current direct app tap motivated a selectable return source. An exploratory priority-1 sink displaced an unprioritized baseline in a private graph. The implementation uses a fresh internal name and minimum session priority and never calls set-default. Platform policy still elects a default if none exists.

Changed the Linux route, pairing, approval and packaging modules and the isolated route regression. See the [desktop contract](../../apps/desktop/README.md#bandana-output) and [test guide](../../tests/README.md). Input targeting and the existing per-app return remain available. No return reader is opened on invitation alone.

Verified the private graph with tests/routes.py: 500/900 Hz separation, independent stop, existing selection/gain, and 750 Hz through the named output with default and teardown checks. All three Node tests passed. Built dev14 with build.py and exercised extracted GTK and WebKit adapters with tests/desktop.py and tests/pairing.py. WebKit initially lacked extracted ZXing and QR dependencies; after applying their paths the packaged tests passed, including denial, expiry, disconnect, replay, and reconnect. Optional desktop portal and mount warnings occurred.

Updated the local user installation with a private rollback copy and gracefully closed the previous test session. Verified via GTK accessibility and PipeWire that Show QR created one Bandana Output, cancellation removed it, and the same DisplayPort/HDMI audio node remained default before, during and after. The isolated test measures digital output; physical iPhone playback and transducer selection remain open.

## Manual selection correction

At 300d31f, the owner heard a direct test phrase clearly through the iPhone and observed the return indicator. Normal voice playback was inaudible. On Linux the first Chromium stream was linked to Bandana Output, then a second stream appeared on another output. The link samples contain no synchronized voice amplitude measurement.

The dev14 priority also prevented explicit system output selection: the installed WirePlumber default selection script adds 30000 to the chosen node's priority. The isolated test failed at explicitly selecting the dev14 sink. Dev15 uses −1, below the unprioritized baseline but within reach of the selection bonus. The same test passed with the original default retained on creation, explicit selection honored, and restoration on removal. No live system default was changed. The Linux user installation has a rollback copy. Next verify actual Chromium voice with all playback streams routed during one connected session.
