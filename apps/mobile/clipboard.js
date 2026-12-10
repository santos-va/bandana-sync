const clipPanel = document.querySelector('#clipboard');
const copyButton = document.querySelector('#copy-in');
const sendButton = document.querySelector('#send-out');
const clipStatus = document.querySelector('#clip-status');
let receivedText = null;

function clearClipboardUI() {
  receivedText = null;
  clipPanel.hidden = copyButton.hidden = true;
  clipStatus.textContent = '';
}
async function copyReceived() {
  const text = receivedText;
  if (!text) return;
  try {
    await navigator.clipboard.writeText(text);
    if (receivedText === text) {
      receivedText = null;
      copyButton.hidden = true;
      clipStatus.textContent = 'Скопійовано';
    }
  } catch {
    if (receivedText === text) {
      copyButton.hidden = false;
      clipStatus.textContent = 'Текст отримано · натисніть копіювання';
    }
  }
}
copyButton.onclick = copyReceived;
sendButton.onclick = async () => {
  const peer = socket;
  try {
    const text = await navigator.clipboard.readText();
    if (clipPanel.hidden || socket !== peer || peer.readyState !== WebSocket.OPEN) return;
    if (!text || text.includes('\u0000') || new TextEncoder().encode(text).length > 32768) {
      clipStatus.textContent = 'Потрібен текст до 32 КіБ'; return;
    }
    peer.send(JSON.stringify({clipText:text}));
    clipStatus.textContent = 'Очікування підтвердження';
  } catch { clipStatus.textContent = 'Дозвольте вставлення з буфера'; }
};
