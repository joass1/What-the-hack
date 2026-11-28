// The list of smart devices in the drawer. Rows are keyed by device id and updated
// in place, so a focused checkbox or button survives the 10 Hz data stream.
import { makeEl, setAttr, setData, setHidden, setText } from './dom.js';

const CATEGORY_NAMES = Object.freeze({ light: 'light', aircon: 'air-con' });
const KIND_NAMES = Object.freeze({ wiz: 'WiZ', yeelight: 'Yeelight', daikin: 'Daikin' });
const MS_PER_S = 1000;

function powerText(d) {
  if (!d.online) return 'not seen in last scan';
  if (d.is_on === null) return 'state unknown';
  return d.is_on ? 'on' : 'off';
}

function lastText(last) {
  if (!last || !last.action) return 'No action yet.';
  const when = last.at ? new Date(last.at * MS_PER_S).toLocaleTimeString() : '';
  const why = last.reason === 'auto' ? 'automatic' : (last.reason || 'manual');
  const result = last.ok === null ? 'sending…' : (last.ok ? 'done' : 'FAILED');
  return `Last: switched ${last.action} ${when} (${why}) · ${result}`;
}

function buildRow(device, handlers) {
  const li = makeEl('li', 'dev');
  const icon = document.getElementById(device.category === 'aircon' ? 'icon-aircon' : 'icon-light');
  const main = makeEl('div', 'dev-main');
  const refs = {
    name: makeEl('span', 'dev-name'),
    meta: makeEl('span', 'dev-meta num'),
    power: makeEl('span', 'dev-power'),
    check: makeEl('input'),
    actions: makeEl('div', 'dev-actions'),
    off: makeEl('button', 'btn btn-small', 'Test off'),
    on: makeEl('button', 'btn btn-small', 'Test on'),
    last: makeEl('p', 'dev-last'),
  };
  refs.check.type = 'checkbox';
  refs.off.type = 'button';
  refs.on.type = 'button';
  const enroll = makeEl('label', 'dev-enroll');
  enroll.append(refs.check, makeEl('span', null, 'Ripple may control this'));
  main.append(refs.name, refs.meta, refs.power);
  refs.actions.append(refs.off, refs.on);
  li.append(icon.content.cloneNode(true), main, enroll, refs.actions, refs.last);
  refs.check.addEventListener('change', () => handlers.onEnroll(device.id, refs.check.checked));
  refs.off.addEventListener('click', () => handlers.onTest(device.id, false));
  refs.on.addEventListener('click', () => handlers.onTest(device.id, true));
  return Object.freeze({ li, refs });
}

function updateRow(row, d, busy) {
  const { li, refs } = row;
  setData(li, 'enrolled', d.enrolled);
  setData(li, 'on', d.is_on === true);
  setText(refs.name, d.name || KIND_NAMES[d.kind] || d.kind || d.id);
  const meta = [KIND_NAMES[d.kind] || d.kind, CATEGORY_NAMES[d.category], d.host, d.model].filter(Boolean);
  setText(refs.meta, meta.join(' · '));
  setText(refs.power, powerText(d));
  if (document.activeElement !== refs.check && !busy) refs.check.checked = d.enrolled;
  refs.check.disabled = busy;
  setAttr(refs.check, 'aria-label', `Ripple may control ${d.name || d.id}`);
  setHidden(refs.actions, !d.enrolled);
  refs.off.disabled = busy;
  refs.on.disabled = busy;
  setHidden(refs.last, !d.enrolled && !d.last);
  setText(refs.last, lastText(d.last));
  setData(refs.last, 'failed', Boolean(d.last && d.last.ok === false));
}

export function createDeviceList({ list, empty, onEnroll, onTest }) {
  let rows = new Map();
  let signature = '';

  const render = (devices, busyIds) => {
    const next = JSON.stringify([devices, busyIds]);
    if (next === signature) return;
    signature = next;
    const nextRows = new Map(devices.map((d) => [d.id, rows.get(d.id) ?? buildRow(d, { onEnroll, onTest })]));
    rows.forEach((row, id) => { if (!nextRows.has(id)) row.li.remove(); });
    devices.forEach((d, i) => {
      const row = nextRows.get(d.id);
      updateRow(row, d, busyIds.includes(d.id));
      // Move a row only when the order changed: moving a node drops its focus.
      if (list.children[i] !== row.li) list.insertBefore(row.li, list.children[i] ?? null);
    });
    rows = nextRows;
    setHidden(empty, devices.length > 0);
  };

  return Object.freeze({ render });
}
