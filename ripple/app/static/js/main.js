// Entry point: chooses live socket or demo simulator, keeps one immutable store,
// and renders every panel on the next animation frame after data changes.
import { createStore } from './store.js';
import { normalizeMessage } from './contract.js';
import { createSocket, socketUrl } from './socket.js';
import { createDemo } from './demo.js';
import { postJson } from './api.js';
import { createControls } from './controls.js';
import { createWaterfall } from './waterfall.js';
import { createPond } from './pond.js';
import { createBreath, isBreathClear } from './breath.js';
import { createVerdict, createGauges } from './verdict.js';
import { createDuel } from './duel.js';
import { createRivals } from './rivals.js';
import { createRoom, createLedger } from './ledger.js';
import { createStatus } from './status.js';
import { createAppliances } from './appliances.js';
import { byId, setData, setText } from './dom.js';

const FALLBACK_MS = 2000;
const STALE_MS = 3000;
const STALE_CHECK_MS = 1000;
const TOAST_MS = 5000;

const wantsDemo = new URLSearchParams(window.location.search).get('demo') === '1';

const store = createStore({
  mode: 'connecting',       // 'connecting' | 'live' | 'demo'
  demoReason: null,         // 'forced' | 'fallback' | null
  socket: 'connecting',
  stale: false,
  recording: false,
  label: null,
  msg: null,
  lastAt: 0,
});

let controls = null;
const view = Object.freeze({
  waterfall: createWaterfall(byId('waterfall-canvas'), (n) => setText(byId('sea-count'), n)),
  pond: createPond(byId('pond-canvas')),
  breath: createBreath(),
  verdict: createVerdict(),
  gauges: createGauges(),
  duel: createDuel({ onTimeoutChange: (s) => controls && controls.setPirTimeout(s) }),
  rivals: createRivals(),
  room: createRoom(),
  ledger: createLedger(),
  status: createStatus(),
  appliances: createAppliances({ send: (path, body) => send(path, body), notify: (t, k) => notify(t, k) }),
});

// The server's own record/label state wins over what this page last asked for.
function serverControls(msg) {
  return {
    ...(msg.recording !== null ? { recording: msg.recording } : {}),
    ...(msg.label !== undefined ? { label: msg.label } : {}),
  };
}

function accept(raw) {
  const msg = normalizeMessage(raw);
  if (!msg) return;
  view.waterfall.push(msg.delta);
  store.update(() => ({ msg, lastAt: performance.now(), stale: false, ...serverControls(msg) }));
}

const demo = createDemo({ onMessage: (raw) => { if (store.get().mode === 'demo') accept(raw); } });

function clearData() {
  view.waterfall.clear();
  store.update(() => ({ msg: null, lastAt: 0 }));
}

function startDemo(reason) {
  clearData();
  store.update(() => ({ mode: 'demo', demoReason: reason }));
  demo.start();
}

function stopDemo() {
  demo.stop();
  clearData();
  store.update((s) => ({ mode: s.socket === 'open' ? 'live' : 'connecting', demoReason: null }));
}

function goLiveIfAllowed() {
  const s = store.get();
  if (s.mode === 'connecting') store.update(() => ({ mode: 'live' }));
  if (s.mode === 'demo' && s.demoReason === 'fallback') {
    demo.stop();
    clearData();
    store.update(() => ({ mode: 'live', demoReason: null }));
  }
}

function onSocketStatus(status) {
  store.update(() => ({ socket: status }));
  if (status === 'open') goLiveIfAllowed();
  if (status === 'unavailable' && store.get().mode === 'connecting') startDemo('fallback');
}

function onSocketMessage(raw) {
  goLiveIfAllowed();
  if (store.get().mode === 'live') accept(raw);
}

let toastTimer = null;
function notify(text, kind) {
  const toast = byId('toast');
  setText(toast, text);
  setData(toast, 'kind', kind);
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => setText(toast, ''), TOAST_MS);
}

function send(path, body) {
  return store.get().mode === 'demo' ? demo.handle(path, body) : postJson(path, body);
}

function toggleDemo() {
  if (store.get().mode === 'demo') {
    stopDemo();
    notify('Demo off. Showing only real data from the server.', 'info');
  } else {
    startDemo('forced');
    notify('Demo on. Everything shown is simulated.', 'info');
  }
}

let frameQueued = false;
function render() {
  frameQueued = false;
  const s = store.get();
  const m = s.msg;
  view.verdict.render(m);
  view.gauges.render(m);
  view.duel.render(m);
  view.rivals.render(m);
  view.room.render(m);
  view.ledger.render(m);
  view.status.render(s, m);
  view.appliances.render(m);
  view.breath.render(m ? m.breath : null, m ? m.state : 'unknown');
  view.breath.draw();
  view.waterfall.draw();
  const clear = m && isBreathClear(m.breath, m.state);
  view.pond.set({ motion: m && m.motion !== null ? m.motion : 0, state: m ? m.state : 'unknown', bpm: clear ? m.breath.bpm : null });
}

function scheduleRender() {
  if (frameQueued) return;
  frameQueued = true;
  requestAnimationFrame(render);
}

function checkStale() {
  const s = store.get();
  const stale = s.mode === 'live' && s.lastAt > 0 && performance.now() - s.lastAt > STALE_MS;
  if (stale !== s.stale) store.update(() => ({ stale }));
}

function boot() {
  store.subscribe(scheduleRender);
  controls = createControls({ store, send, toggleDemo, notify, panel: view.appliances });
  controls.bind();
  createSocket({
    url: socketUrl(window.location),
    onMessage: onSocketMessage,
    onStatus: onSocketStatus,
    onError: (err) => notify(err.message, 'error'),
  });
  if (wantsDemo) startDemo('forced');
  setTimeout(() => { if (store.get().mode === 'connecting' && store.get().demoReason === null) startDemo('fallback'); }, FALLBACK_MS);
  setInterval(checkStale, STALE_CHECK_MS);
  scheduleRender();
}

boot();
