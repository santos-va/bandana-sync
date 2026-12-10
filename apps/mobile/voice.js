// Capture is exclusively initiated by a tap after the host grants this capability.
const mic = document.querySelector('#mic'), meter = document.querySelector('#level');
const voiceState = document.querySelector('#voice-state');
let capture, allowed = false;

function stopVoice(label, notify = true) {
  const active = capture;
  capture = null;
  if (active) {
    clearInterval(active.timeout);
    active.stream?.getTracks().forEach(track => track.stop());
    active.node?.disconnect();
    active.context.close().catch(() => {});
    if (notify && active.requested && socket?.readyState === WebSocket.OPEN)
      socket.send(JSON.stringify({audio:'stop'}));
  }
  meter.style.transform = 'scaleX(0)';
  mic.setAttribute('aria-pressed','false');
  mic.textContent = 'Увімкнути мікрофон';
  voiceState.textContent = label;
}
function enableVoice(enabled) {
  allowed = enabled;
  mic.hidden = !enabled;
  if (!enabled) stopVoice('', false);
}
function audioReply(reply) {
  if (reply === 'ready' && capture) {
    capture.ready = true;
    voiceState.textContent = 'Мікрофон увімкнено · голос на комп’ютер';
  } else if (reply === 'error' || reply === 'idle') {
    stopVoice(reply === 'idle' ? 'Пауза після 60 с тиші' : 'Відтворення на комп’ютері недоступне', false);
  }
}
mic.onclick = async () => {
  if (capture) { stopVoice('Мікрофон вимкнено'); return; }
  if (!allowed) return;
  let active;
  try {
    active = {context:new AudioContext()};
    capture = active;
    const resumed = active.context.resume();
    resumed.catch(() => {});
    mic.textContent = 'Зупинити мікрофон';
    voiceState.textContent = 'Очікування дозволу Safari…';
    const stream = await navigator.mediaDevices.getUserMedia({audio:{channelCount:1, echoCancellation:true}});
    if (capture !== active) { stream.getTracks().forEach(t => t.stop()); return; }
    active.stream = stream;
    mic.setAttribute('aria-pressed','true');
    voiceState.textContent = 'Мікрофон увімкнено · підготовка звуку';
    stream.getAudioTracks()[0].onended = () => {
      if (capture === active) stopVoice('Мікрофон від’єднано');
    };
    let lastVoice = performance.now();
    active.timeout = setInterval(() => {
      if (performance.now() - lastVoice >= 60000) stopVoice('Пауза після 60 с тиші');
    }, 500);
    await resumed;
    await active.context.audioWorklet.addModule('/voice-worklet.js');
    if (capture !== active) return;
    active.node = new AudioWorkletNode(active.context, 'bandana-voice');
    active.context.createMediaStreamSource(stream).connect(active.node);
    // The processor outputs silence locally; never monitor the mic on the handset.
    active.node.connect(active.context.destination);
    active.node.port.onmessage = ({data}) => {
      if (capture !== active) return;
      meter.style.transform = 'scaleX(' + Math.min(1, Math.sqrt(data.rms) * 2.8) + ')';
      if (data.pcm && active.ready && socket.readyState === WebSocket.OPEN) {
        lastVoice = performance.now();
        if (socket.bufferedAmount < 16384) socket.send(data.pcm);
      }
    };
    active.requested = true;
    socket.send(JSON.stringify({audio:'start',rate:active.context.sampleRate}));
  } catch (error) {
    if (capture === active || !active) stopVoice(error.name === 'NotAllowedError'
      ? 'Safari не надав доступ до мікрофона' : 'Не вдалося запустити мікрофон');
  }
};
document.addEventListener('visibilitychange', () => {
  if (document.hidden && capture) stopVoice('Мікрофон вимкнено');
});
window.addEventListener('pagehide', () => stopVoice('', false));
