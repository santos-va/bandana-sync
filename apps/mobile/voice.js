// Capture is exclusively initiated by a tap after the host grants this capability.
const mic = document.querySelector('#mic'), meter = document.querySelector('#level');
const voiceState = document.querySelector('#voice-state');
let capture, allowed = false;

function stopVoice(label, notify = true) {
  const active = capture;
  capture = null;
  if (active) {
    active.stream?.getTracks().forEach(track => track.stop());
    active.node?.disconnect();
    active.context.close().catch(() => {});
    updateAudioRoute();
    if (notify && active.requested && socket?.readyState === WebSocket.OPEN)
      socket.send(JSON.stringify({audio:'stop'}));
  }
  meter.style.transform = 'scaleX(0)';
  mic.setAttribute('aria-pressed','false');
  mic.title = 'Увімкнути мікрофон'; mic.setAttribute('aria-label', mic.title);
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
    voiceState.textContent = '';
  } else if (reply === 'error' || reply === 'idle') {
    stopVoice(reply === 'idle' ? 'Пауза після 60 с тиші' : 'Вхід мікрофона на комп’ютері недоступний', false);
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
    mic.title = 'Зупинити мікрофон'; mic.setAttribute('aria-label', mic.title);
    voiceState.textContent = 'Очікування дозволу Safari…';
    const stream = await navigator.mediaDevices.getUserMedia({audio:{channelCount:1, echoCancellation:true}});
    if (capture !== active) { stream.getTracks().forEach(t => t.stop()); return; }
    active.stream = stream;
    updateAudioRoute();
    mic.setAttribute('aria-pressed','true');
    voiceState.textContent = 'Мікрофон увімкнено · підготовка звуку';
    stream.getAudioTracks()[0].onended = () => {
      if (capture === active) stopVoice('Мікрофон від’єднано');
    };
    await resumed;
    await active.context.audioWorklet.addModule('/voice-worklet.js');
    if (capture !== active) return;
    active.node = new AudioWorkletNode(active.context, 'bandana-voice');
    active.context.createMediaStreamSource(stream).connect(active.node);
    // The processor outputs silence locally; never monitor the mic on the handset.
    active.node.connect(active.context.destination);
    active.node.port.onmessage = ({data}) => {
      if (capture !== active) return;
      paintLevel(meter, Math.sqrt(data.rms) * 2.8, 145, 28);
      if (data.pcm && active.ready && socket.readyState === WebSocket.OPEN) {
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
window.addEventListener('pagehide', () => stopVoice('', false));
