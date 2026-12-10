// Received audio is only the approved desktop application's playback stream.
const speakerButton = document.querySelector('#speaker');
const speakerState = document.querySelector('#speaker-state');
const pcMeter = document.querySelector('#pc-level');
let output = null, playAt = 0, speakerAllowed = false, speakerRequested = false;

let duplexContext, outputGain;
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
  const type = capture && (!capture.stream || !output) ? 'play-and-record' : output ? 'playback' : 'auto';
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
  if (output) {
    outputGain?.disconnect();
    outputGain = null;
    output = null;
    releaseContext();
    updateAudioRoute();
    if (notify && socket?.readyState === WebSocket.OPEN)
      socket.send(JSON.stringify({speaker:'off'}));
  }
  speakerRequested = false;
  playAt = 0;
  speakerButton.setAttribute('aria-pressed','false');
  speakerButton.title = 'Увімкнути динамік'; speakerButton.setAttribute('aria-label', speakerButton.title);
  speakerState.textContent = label;
}
function enableSpeaker(enabled) {
  speakerAllowed = enabled;
  speakerButton.disabled = !enabled;
  if (enabled) requestSpeakerTransport();
  if (!enabled) {
    stopSpeaker('', false);
    paintLevel(pcMeter, 0, 187, 265);
  }
}
function requestSpeakerTransport() {
  if (!speakerAllowed || output?.state !== 'running' || speakerRequested || socket?.readyState !== WebSocket.OPEN) return;
  speakerRequested = true;
  socket.send(JSON.stringify({speaker:'on'}));
}
speakerButton.onclick = () => {
  if (output) stopSpeaker('Динамік вимкнено');
  else if (speakerAllowed) prepareSpeaker();
};
async function prepareSpeaker() {
  let ctx;
  try {
    ctx = audioContext();
    output = ctx;
    outputGain = ctx.createGain();
    outputGain.connect(ctx.destination);
    updateAudioRoute();
    await ctx.resume();
    if (output !== ctx) return;
    if (ctx.state !== 'running') throw new Error();
    speakerButton.title = 'Вимкнути динамік'; speakerButton.setAttribute('aria-label', speakerButton.title);

    speakerState.textContent = '';
    requestSpeakerTransport();
  } catch {
    if (output === ctx || !ctx) stopSpeaker('Не вдалося ввімкнути динамік');
  }
};
function receiveSound(data) {
  if (socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify({speaker:'ack'}));
  if (!output || !data.byteLength || data.byteLength % 2) return;
  if (output.state !== 'running') { stopSpeaker('Звук призупинено. Увімкніть динамік ще раз.'); return; }
  const now = output.currentTime;
  if (playAt - now > .25) return;
  const samples = new Int16Array(data);
  const buffer = output.createBuffer(1, samples.length, 24000);
  const channel = buffer.getChannelData(0);
  for (let i=0; i<samples.length; i++) channel[i] = samples[i] / 32768;
  const source = output.createBufferSource();
  source.buffer = buffer;
  source.connect(outputGain);
  if (playAt <= now) playAt = now + .06;
  source.start(playAt);
  playAt += buffer.duration;
}
window.addEventListener('pagehide', () => stopSpeaker('', false));
