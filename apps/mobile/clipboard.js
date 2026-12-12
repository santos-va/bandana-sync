// Exchange scoped text through the approved peer and browser clipboard gestures.
const clipPanel = document.querySelector('#clipboard');
const sendButton = document.querySelector('#send-out');
const clipStatus = document.querySelector('#clip-status');
let tapTimer, pendingRead, readTimer, sequence = 0;
function clipFeedback(text, result = '') {
  sendButton.dataset.result = result;
  clipStatus.classList.toggle('quiet', Boolean(result));
  clipStatus.textContent = text;
}
function clearClipboardUI() {
  clearTimeout(tapTimer);
  clearTimeout(readTimer);
  tapTimer = null;
  pendingRead?.reject(new Error());
  pendingRead = null;
  clipPanel.hidden = true;
  clipFeedback('');
}
async function receiveClip(message) {
  if (message.clipRead) {
    if (message.clipRead !== pendingRead?.id) return;
    if (typeof message.clipText === 'string') pendingRead.resolve(message.clipText);
    else pendingRead.reject(new Error(message.clipStatus));
    return;
  }
  if (typeof message.clipText === 'string') {
    try {
      await navigator.clipboard.writeText(message.clipText);
      if (!clipPanel.hidden) clipFeedback('Скопійовано з комп’ютера', 'initial');
    } catch { if (!clipPanel.hidden) clipFeedback('Двічі торкніться буфера для копіювання'); }
  } else {
    const labels = {accepted:'Скопійовано', denied:'Відхилено', empty:'Буфер порожній', invalid:'Потрібен текст до 32 КіБ'};
    clipFeedback(labels[message.clipStatus] || '', message.clipStatus === 'accepted' ? 'sent' : '');
  }
}
async function pullClip() {
  if (pendingRead || clipPanel.hidden) return;
  const data = new Promise((resolve, reject) => { pendingRead = {resolve, reject, id:++sequence}; });
  data.catch(() => {});
  try {
    socket.send(JSON.stringify({clipRead:pendingRead.id}));
    readTimer = setTimeout(() => pendingRead?.reject(new Error('timeout')), 8000);
    if (window.ClipboardItem && navigator.clipboard.write) {
      const blob = data.then(text => new Blob([text], {type:'text/plain'}));
      blob.catch(() => {});
      await navigator.clipboard.write([new ClipboardItem({'text/plain':blob})]);
    } else await navigator.clipboard.writeText(await data);
    if (!clipPanel.hidden) clipFeedback('Скопійовано з комп’ютера', 'pulled');
  } catch (error) {
    if (!clipPanel.hidden) clipFeedback(error.message === 'empty' ? 'Буфер порожній' : 'Не вдалося скопіювати');
  } finally { clearTimeout(readTimer); pendingRead = null; }
}
async function sendClip() {
  tapTimer = null;
  const peer = socket;
  try {
    const text = await navigator.clipboard.readText();
    if (clipPanel.hidden || socket !== peer || peer.readyState !== WebSocket.OPEN) return;
    if (!text || text.includes('\u0000') || new TextEncoder().encode(text).length > 32768) {
      clipFeedback('Потрібен текст до 32 КіБ'); return;
    }
    peer.send(JSON.stringify({clipText:text}));
    clipFeedback('Очікування підтвердження');
  } catch { if (!clipPanel.hidden) clipFeedback('Дозвольте вставлення з буфера'); }
}
sendButton.onclick = () => {
  if (pendingRead) return;
  if (tapTimer) {
    clearTimeout(tapTimer);
    tapTimer = null;
    pullClip();
  } else tapTimer = setTimeout(sendClip, 320);
};
