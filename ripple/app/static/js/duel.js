// The duel: a motion-only sensor (countdown ring) versus Ripple (room on/off).
import { byId, makeEl, setAttr, setData, setText } from './dom.js';
import { clamp, isNum } from './format.js';

const RING_RADIUS = 42;
const RING_CIRCUMFERENCE = 2 * Math.PI * RING_RADIUS;
const SECONDS_PER_MINUTE = 60;

function formatCountdown(s) {
  if (!isNum(s)) return '—';
  const whole = Math.ceil(Math.max(0, s));
  if (whole < SECONDS_PER_MINUTE) return `${whole} s`;
  const m = Math.floor(whole / SECONDS_PER_MINUTE);
  return `${m}:${String(whole % SECONDS_PER_MINUTE).padStart(2, '0')}`;
}

function formatTimeout(s) {
  if (!isNum(s)) return '—';
  return s < SECONDS_PER_MINUTE ? `${Math.round(s)} s` : `${Math.round(s / SECONDS_PER_MINUTE)} min`;
}

function rippleLine(m, on) {
  if (!m || on === null) return 'Waiting for a reading.';
  if (m.state === 'still') return 'Holding the room: a still person is breathing here.';
  if (m.state === 'moving') return 'Holding the room: someone is moving.';
  if (m.state === 'empty') return on ? 'Last ripple faded. Releasing in seconds.' : 'Released. Nobody is here.';
  return 'Not sure yet. Keeping things as they are.';
}

function syncSelect(select, timeout) {
  if (!isNum(timeout) || document.activeElement === select) return;
  const value = String(Math.round(timeout));
  const exists = Array.from(select.options).some((o) => o.value === value);
  if (!exists) {
    const option = makeEl('option', null, formatTimeout(timeout));
    option.value = value;
    select.append(option);
  }
  if (select.value !== value) select.value = value;
}

export function createDuel({ onTimeoutChange }) {
  const els = Object.freeze({
    pir: byId('duel-pir'),
    arc: byId('pir-arc'),
    remaining: byId('pir-remaining'),
    pirOnOff: byId('pir-onoff'),
    timeout: byId('pir-timeout'),
    select: byId('pir-timeout-select'),
    ripple: byId('duel-ripple'),
    rippleOnOff: byId('ripple-onoff'),
    rippleNote: byId('ripple-note'),
  });
  setAttr(els.arc, 'stroke-dasharray', RING_CIRCUMFERENCE.toFixed(2));
  els.select.addEventListener('change', () => onTimeoutChange(Number(els.select.value)));

  const renderPir = (pir) => {
    const has = Boolean(pir);
    const frac = has && isNum(pir.remaining_s) && isNum(pir.timeout_s) && pir.timeout_s > 0
      ? clamp(pir.remaining_s / pir.timeout_s, 0, 1) : 0;
    setAttr(els.arc, 'stroke-dashoffset', (RING_CIRCUMFERENCE * (1 - frac)).toFixed(2));
    setText(els.remaining, has ? formatCountdown(pir.remaining_s) : '—');
    const on = has ? pir.on : null;
    setText(els.pirOnOff, on === null ? '—' : (on ? 'On' : 'Off'));
    setData(els.pir, 'on', on === true);
    setData(els.pir, 'wrong', has && pir.wrong);
    setText(els.timeout, has ? formatTimeout(pir.timeout_s) : '—');
    if (has) syncSelect(els.select, pir.timeout_s);
  };

  const renderRipple = (m) => {
    const room = m ? m.room : null;
    const on = room && (room.lights !== null || room.aircon !== null) ? Boolean(room.lights || room.aircon) : null;
    setText(els.rippleOnOff, on === null ? '—' : (on ? 'On' : 'Off'));
    setData(els.ripple, 'on', on === true);
    setText(els.rippleNote, rippleLine(m, on));
  };

  const render = (m) => {
    renderPir(m ? m.pir : null);
    renderRipple(m);
  };

  return Object.freeze({ render });
}
