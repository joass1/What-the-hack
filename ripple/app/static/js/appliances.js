// "Real appliances": the status-strip button, the drawer's master switch, the
// smart-device list, the infrared remote, and the "obeying the motion sensor" badge.
import { byId, setAttr, setData, setHidden, setText } from './dom.js';
import { createDrawer } from './drawer.js';
import { createDeviceList } from './devices-view.js';
import { createInfrared } from './ir.js';

const ARMED_TEXT = 'ARMED: Ripple switches every ticked appliance when the room empties or fills.';
const SAFE_TEXT = 'Not armed. Nothing is switched automatically.';

function elements() {
  return Object.freeze({
    dialog: byId('appliances'),
    button: byId('btn-appliances'),
    close: byId('appl-close'),
    count: byId('appl-count'),
    armLabel: byId('appl-arm'),
    toggle: byId('arm-toggle'),
    armState: byId('arm-state'),
    scan: byId('dev-scan'),
    status: byId('dev-status'),
    list: byId('dev-list'),
    empty: byId('dev-empty'),
    follows: byId('follows-badge'),
  });
}

export function createAppliances({ send, notify }) {
  const els = elements();
  const drawer = createDrawer({ dialog: els.dialog, opener: els.button, closer: els.close });
  let busy = Object.freeze({ scan: false, arm: false, ids: Object.freeze([]) });
  let armExpect = null;   // what we asked for, until a message confirms it
  let lastMsg = null;
  let render = () => {};

  const setBusy = (patch) => { busy = Object.freeze({ ...busy, ...patch }); render(lastMsg); };
  const markId = (id, on) => Object.freeze(on ? [...busy.ids, id] : busy.ids.filter((x) => x !== id));
  const status = (text, kind) => { setText(els.status, text); setData(els.status, 'kind', kind); };

  const scan = async () => {
    if (busy.scan) return;
    setBusy({ scan: true });
    status('Looking for WiZ, Yeelight and Daikin devices…', 'wait');
    const r = await send('/api/devices/scan', {});
    setBusy({ scan: false });
    const n = Array.isArray(r.data) ? r.data.length : 0;
    status(r.success ? `Scan finished: ${n} device${n === 1 ? '' : 's'} listed.` : r.error, r.success ? 'info' : 'error');
  };

  const deviceCall = async (id, path, body, okText) => {
    setBusy({ ids: markId(id, true) });
    const r = await send(path, body);
    setBusy({ ids: markId(id, false) });
    status(r.success ? okText : r.error, r.success ? 'info' : 'error');
  };
  const enroll = (id, on) => deviceCall(id, '/api/devices/enroll', { id, enrolled: on },
    on ? 'Ticked: Ripple may now switch it.' : 'Unticked: Ripple will never switch it.');
  const test = (id, on) => deviceCall(id, '/api/devices/test', { id, on }, `Test ${on ? 'on' : 'off'}: device confirmed.`);

  const arm = async (on) => {
    setBusy({ arm: true });
    const r = await send('/api/devices/enable', { on });
    armExpect = r.success ? on : null;
    setBusy({ arm: false });
    notify(r.success ? (on ? 'ARMED: Ripple will switch ticked appliances.' : 'Disarmed: nothing is switched automatically.')
      : `Could not change automatic switching: ${r.error}`, r.success ? 'info' : 'error');
  };

  els.toggle.addEventListener('change', () => arm(els.toggle.checked));
  els.scan.addEventListener('click', scan);
  createInfrared(els.dialog, send);
  const list = createDeviceList({ list: els.list, empty: els.empty, onEnroll: enroll, onTest: test });

  const renderArm = (m) => {
    const reported = Boolean(m && m.devices_enabled);
    if (armExpect !== null && reported === armExpect) armExpect = null;
    const armed = armExpect ?? reported;
    setData(els.button, 'armed', armed);
    setData(els.dialog, 'armed', armed);
    setText(els.armLabel, armed ? 'ARMED' : 'not armed');
    setText(els.armState, armed ? ARMED_TEXT : SAFE_TEXT);
    if (!busy.arm) els.toggle.checked = armed;
    els.toggle.disabled = busy.arm || !m;
  };

  render = (m) => {
    lastMsg = m;
    const devices = m ? m.devices : [];
    setText(els.count, devices.filter((d) => d.enrolled).length);
    renderArm(m);
    els.scan.disabled = busy.scan;
    setText(els.scan, busy.scan ? 'Scanning…' : 'Scan');
    setAttr(els.scan, 'aria-busy', busy.scan);
    list.render(devices, busy.ids);
    setHidden(els.follows, !(m && m.room && m.room.follows === 'motion'));
  };

  return Object.freeze({ render: (m) => render(m), toggle: drawer.toggle, isOpen: drawer.isOpen });
}
