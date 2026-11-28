// Buttons and keyboard shortcuts -> REST actions. Local UI state (record, label)
// changes only after the server (or the demo simulator) accepts the request.
import { byId } from './dom.js';

const KEY_LABELS = Object.freeze({ e: 'empty', s: 'still', m: 'moving', 0: null });
const TYPING_TAGS = Object.freeze(['INPUT', 'SELECT', 'TEXTAREA']);

// panel = { toggle, isOpen } for the Real appliances drawer (key A).
export function createControls({ store, send, toggleDemo, notify, panel }) {
  const run = async (path, body, okText, failText) => {
    const result = await send(path, body);
    notify(result.success ? okText : `${failText}: ${result.error}`, result.success ? 'info' : 'error');
    return result;
  };

  const calibrate = () => run('/api/calibrate', {}, 'Calibrating: keep the room empty for 10 s.', 'Calibration not started');
  const reset = () => run('/api/reset', {}, 'Energy ledger reset to zero.', 'Ledger not reset');

  const setPirTimeout = (seconds) => {
    if (!Number.isFinite(seconds) || seconds <= 0) return Promise.resolve(null);
    return run('/api/pir', { timeout_s: seconds }, `Motion sensor timeout set to ${seconds} s.`, 'Timeout not changed');
  };

  const toggleRecord = async () => {
    const on = !store.get().recording;
    const result = await run('/api/record', { on }, on ? 'Recording started.' : 'Recording stopped.', 'Recording not changed');
    if (result.success) store.update(() => ({ recording: on }));
  };

  const setLabel = async (label) => {
    const text = label ?? 'none';
    const result = await run('/api/label', { label }, `Ground-truth label: ${text}.`, 'Label not set');
    if (result.success) store.update(() => ({ label }));
  };

  const onKey = (ev) => {
    if (ev.ctrlKey || ev.altKey || ev.metaKey || ev.repeat) return;
    if (ev.target && TYPING_TAGS.includes(ev.target.tagName)) return;
    const key = ev.key.toLowerCase();
    if (key === 'a') { ev.preventDefault(); panel.toggle(); return; }
    if (panel.isOpen()) return;   // no room shortcuts while the drawer is open
    const actions = { c: calibrate, r: reset, d: toggleDemo };
    if (actions[key]) { ev.preventDefault(); actions[key](); return; }
    if (key in KEY_LABELS) { ev.preventDefault(); setLabel(KEY_LABELS[key]); }
  };

  const bind = () => {
    byId('btn-calibrate').addEventListener('click', calibrate);
    byId('btn-reset').addEventListener('click', reset);
    byId('btn-record').addEventListener('click', toggleRecord);
    document.querySelectorAll('.chip[data-label]').forEach((chip) => {
      chip.addEventListener('click', () => setLabel(chip.dataset.label || null));
    });
    document.addEventListener('keydown', onKey);
  };

  return Object.freeze({ bind, setPirTimeout });
}
