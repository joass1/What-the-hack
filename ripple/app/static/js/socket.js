// WebSocket client with automatic reconnect and capped exponential backoff.

const RECONNECT_MIN_MS = 500;
const RECONNECT_MAX_MS = 5000;
const BACKOFF_FACTOR = 1.7;

export function socketUrl(loc) {
  if (!loc.host) return null;
  const scheme = loc.protocol === 'https:' ? 'wss' : 'ws';
  return `${scheme}://${loc.host}/ws`;
}

// onStatus receives 'connecting' | 'open' | 'closed' | 'unavailable'.
// onMessage receives parsed JSON; onError receives an Error for bad frames.
export function createSocket({ url, onMessage, onStatus, onError }) {
  let ws = null;
  let retryMs = RECONNECT_MIN_MS;
  let timer = null;
  let stopped = false;

  const schedule = () => {
    if (stopped || timer) return;
    timer = setTimeout(() => { timer = null; open(); }, retryMs);
    retryMs = Math.min(RECONNECT_MAX_MS, retryMs * BACKOFF_FACTOR);
  };

  const handleFrame = (data) => {
    try {
      onMessage(JSON.parse(data));
    } catch (err) {
      onError(new Error(`Unreadable message from server: ${err.message}`));
    }
  };

  const open = () => {
    if (stopped) return;
    if (!url) { onStatus('unavailable'); return; }
    onStatus('connecting');
    try {
      ws = new WebSocket(url);
    } catch (err) {
      onError(new Error(`Cannot open socket: ${err.message}`));
      schedule();
      return;
    }
    ws.addEventListener('open', () => { retryMs = RECONNECT_MIN_MS; onStatus('open'); });
    ws.addEventListener('message', (ev) => handleFrame(ev.data));
    ws.addEventListener('close', () => { ws = null; onStatus('closed'); schedule(); });
  };

  const stop = () => {
    stopped = true;
    if (timer) clearTimeout(timer);
    if (ws) ws.close();
  };

  open();
  return Object.freeze({ stop });
}
