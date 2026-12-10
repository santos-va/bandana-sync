// Play the approved application stream automatically or through a tap-created output context.
const speakerButton = document.querySelector('#speaker');
const playbackButton = document.querySelector('#playback');
const speakerState = document.querySelector('#speaker-state');
const pcMeter = document.querySelector('#pc-level');
let output = null, playAt = 0, speakerAllowed = false, speakerRequested = false;

let directOutput = false, playbackAttempt = 0;
let duplexContext, returnStream, silence, returnPlayer, playbackReady = false;
function audioContext() {
  if (!duplexContext) duplexContext = new AudioContext();
  return duplexContext;
}
function releaseContext() {
  if (capture || output || !duplexContext) return;
  duplexContext.close().catch(() => {});
  duplexContext = null;
}
function updateAudioRoute() {
  if (!navigator.audioSession) return;
  const type = directOutput || (capture && (!capture.stream || !output)) ? 'play-and-record' : output ? 'playback' : 'auto';
  try {
    if (navigator.audioSession.type !== type) navigator.audioSession.type = type;
  } catch { /* Routing remains under the OS when session hints are unavailable. */ }
}
function paintLevel(element, level, lowHue, highHue) {
  const value = Math.max(0, Math.min(1, Number(level) || 0));
  element.style.transform = 'scaleX(' + value + ')';
  element.style.backgroundColor = 'hsl(' + Math.round(lowHue + (highHue-lowHue)*value) + ' 84% 61%)';
}
function stopSpeaker(label, notify = true) {
  playbackAttempt++;
  if (output) {
    playbackReady = false;
    if (returnPlayer) {
      returnPlayer.onpause = returnPlayer.onerror = null;
      returnPlayer.pause();
      returnPlayer.srcObject = null;
      returnPlayer.remove();
      returnPlayer = null;
    }
    if (silence) {
      silence.stop();
      silence.disconnect();
      silence = null;
    }
    returnStream?.stream.getTracks().forEach(track => track.stop());
    returnStream = null;
    if (directOutput) output.close().catch(() => {});
    directOutput = false;
    output = null;
    releaseContext();
    updateAudioRoute();
    if (notify && socket?.readyState === WebSocket.OPEN)
      socket.send(JSON.stringify({speaker:'off'}));
  }
  speakerRequested = false;
  playAt = 0;
  speakerButton.setAttribute('aria-pressed','false');
  playbackButton.textContent = 'Відновити звук';
  speakerButton.title = 'Динамік'; speakerButton.setAttribute('aria-label', speakerButton.title);
  speakerState.textContent = label;
}
function enableSpeaker(enabled) {
  speakerAllowed = enabled;
  speakerButton.disabled = !enabled;
  playbackButton.hidden = !enabled;
  if (enabled) requestSpeakerTransport();
  if (!enabled) {
    stopSpeaker('', false);
    paintLevel(pcMeter, 0, 187, 265);
  }
}
function requestSpeakerTransport() {
  if (!speakerAllowed || !playbackReady || output?.state !== 'running' || speakerRequested || socket?.readyState !== WebSocket.OPEN) return;
  speakerRequested = true;
  socket.send(JSON.stringify({speaker:'on'}));
}
playbackButton.onclick = () => {
  if (output) stopSpeaker('Звук зупинено');
  else if (speakerAllowed) prepareSpeaker();
};
speakerButton.onclick = () => {
  if (!speakerAllowed) return;
  const direct = !directOutput;
  stopSpeaker('', true);
  prepareSpeaker(direct);
};
async function prepareSpeaker(direct = false) {
  const attempt = ++playbackAttempt;
  let ctx, startupTimer;
  try {
    ctx = direct ? new AudioContext() : audioContext();
    output = ctx;
    directOutput = direct;
    updateAudioRoute();
    startupTimer = setTimeout(() => {
      if (attempt === playbackAttempt) stopSpeaker('Відтворення не почалося. Торкніться динаміка для повтору.');
    }, 8000);
    if (direct) {
      // The first local speaker implementation resumed a dedicated context in the tap.
      await ctx.resume();
    } else {
      returnStream = ctx.createMediaStreamDestination();
      // A media player needs frames to start before the host is allowed to send.
      silence = ctx.createConstantSource();
      silence.offset.value = 0;
      silence.connect(returnStream);
      silence.start();
      const player = new Audio();
      returnPlayer = player;
      document.body.appendChild(player);
      player.srcObject = returnStream.stream;
      player.setAttribute('playsinline', '');
      await Promise.all([ctx.resume(), player.play()]);
      if (output !== ctx || returnPlayer !== player) return;
      if (player.paused) throw new Error();
      player.onpause = player.onerror = () => {
        if (returnPlayer === player) stopSpeaker('Звук призупинено. Увімкніть відтворення ще раз.');
      };
    }
    if (output !== ctx) return;
    if (ctx.state !== 'running') throw new Error();
    playbackReady = true;
    playbackButton.textContent = 'Зупинити звук';
    speakerButton.setAttribute('aria-pressed', String(direct));
    speakerButton.title = direct ? 'Повернути звичайне відтворення' : 'Динамік';
    speakerButton.setAttribute('aria-label', speakerButton.title);
    speakerState.textContent = '';
    requestSpeakerTransport();
  } catch {
    if (attempt === playbackAttempt) stopSpeaker('Не вдалося ввімкнути динамік');
  } finally { clearTimeout(startupTimer); }
};
function receiveSound(data) {
  if (socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify({speaker:'ack'}));
  if (!playbackReady || !output || !data.byteLength || data.byteLength % 2) return;
  if (output.state !== 'running') { stopSpeaker('Звук призупинено. Увімкніть динамік ще раз.'); return; }
  const now = output.currentTime;
  if (playAt - now > .25) return;
  const samples = new Int16Array(data);
  const buffer = output.createBuffer(1, samples.length, 24000);
  const channel = buffer.getChannelData(0);
  for (let i=0; i<samples.length; i++) channel[i] = samples[i] / 32768;
  const source = output.createBufferSource();
  source.buffer = buffer;
  source.connect(directOutput ? output.destination : returnStream);
  if (playAt <= now) playAt = now + .06;
  source.start(playAt);
  playAt += buffer.duration;
}
window.addEventListener('pagehide', () => stopSpeaker('', false));
