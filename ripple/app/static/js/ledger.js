// Room card (lights, air-con) and the energy ledger.
import { byId, setData, setHidden, setText } from './dom.js';
import { formatDuration, formatEnergy, formatEnergyText, isNum } from './format.js';

const NBSP = '\u00a0';

function createAppliance(id) {
  const root = byId(id);
  const state = root.querySelector('[data-role="state"]');
  return (on) => {
    setData(root, 'on', on === true);
    setText(state, on === null || on === undefined ? '—' : (on ? 'ON' : 'OFF'));
  };
}

function envText(env) {
  const parts = [
    isNum(env.temp_c) ? `${env.temp_c.toFixed(1)} °C` : null,
    isNum(env.humidity) ? `${Math.round(env.humidity)} % RH` : null,
    isNum(env.light) ? `light ${Math.round(env.light)}` : null,
  ];
  // Non-breaking spaces inside each reading so lines only break between readings.
  return parts.filter(Boolean).map((p) => p.replace(/ /g, NBSP)).join(' · ');
}

export function createRoom() {
  const lights = createAppliance('room-lights');
  const aircon = createAppliance('room-aircon');
  const envBox = byId('env');
  const envLine = byId('env-line');
  const render = (m) => {
    const room = m ? m.room : null;
    lights(room ? room.lights : null);
    aircon(room ? room.aircon : null);
    const env = m ? m.env : null;
    setHidden(envBox, !env);
    if (env) setText(envLine, envText(env));
  };
  return Object.freeze({ render });
}

export function createLedger() {
  const els = Object.freeze({
    session: byId('ledger-session'),
    saved: byId('ledger-saved'),
    savedUnit: byId('ledger-saved-unit'),
    empty: byId('ledger-empty'),
    pirWasted: byId('ledger-pir-wasted'),
    falseOffs: byId('ledger-falseoffs'),
    falseRow: byId('ledger-falseoffs-row'),
    load: byId('ledger-load'),
  });

  const render = (m) => {
    const l = m ? m.ledger : null;
    const saved = formatEnergy(l ? l.saved_wh : null);
    setText(els.saved, saved.value);
    setText(els.savedUnit, saved.unit);
    setText(els.session, formatDuration(l ? l.session_s : null));
    setText(els.empty, formatDuration(l ? l.empty_s : null));
    setText(els.pirWasted, formatEnergyText(l ? l.pir_wasted_wh : null));
    const offs = l ? l.false_offs : null;
    setText(els.falseOffs, isNum(offs) ? `${offs} ${offs === 1 ? 'time' : 'times'}` : '—');
    setData(els.falseRow, 'bad', isNum(offs) && offs > 0);
    setText(els.load, l && isNum(l.assumed_load_w) ? String(Math.round(l.assumed_load_w)) : '—');
  };

  return Object.freeze({ render });
}
