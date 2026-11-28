// Demo mode: two simulated smart devices and an infrared node. Pure functions;
// every change returns a new state object. Shapes match the server's device rows.

const DEMO_DEVICES = Object.freeze([
  Object.freeze({
    id: 'wiz:a8bb50d2e1f0', kind: 'wiz', category: 'light', name: 'WiZ desk lamp',
    host: '192.168.1.42', model: 'ESP03_SHRGB1W_01', port: 0,
  }),
  Object.freeze({
    id: 'daikin:d0c5d3a1b2c3', kind: 'daikin', category: 'aircon', name: 'Daikin air-con',
    host: '192.168.1.57', model: 'BRP069B41', port: 0,
  }),
]);
const IR_ACTIONS = Object.freeze(['learn_off', 'learn_on', 'send_off', 'send_on', 'clear_off', 'clear_on']);

const ok = (data) => Object.freeze({ success: true, data: data ?? null, error: null });
const fail = (error, data) => Object.freeze({ success: false, data: data ?? null, error });
const known = (id) => DEMO_DEVICES.some((d) => d.id === id);

export function initialDevices() {
  return Object.freeze({
    found: false,
    enrolled: Object.freeze({}),
    power: Object.freeze({}),
    last: Object.freeze({}),
    enabled: false,
    roomOn: null,
    learned: Object.freeze({ off: false, on: false }),
  });
}

export function devicesOut(state) {
  const rows = DEMO_DEVICES.filter((d) => state.found || state.enrolled[d.id]).map((d) => ({
    ...d,
    is_on: state.power[d.id] ?? false,
    enrolled: Boolean(state.enrolled[d.id]),
    online: true,
    last: state.last[d.id] ?? null,
  }));
  return rows.sort((a, b) => Number(b.enrolled) - Number(a.enrolled));
}

export function markScanned(state) {
  return Object.freeze({ ...state, found: true });
}

export function enroll(state, id, on) {
  if (!known(id) || !state.found) return { state, result: fail('unknown device id (scan first)') };
  const next = Object.freeze({ ...state, enrolled: Object.freeze({ ...state.enrolled, [id]: on }) });
  return { state: next, result: ok({ id, enrolled: on }) };
}

function switched(state, ids, on, reason, at) {
  const entry = (id) => [id, Object.freeze({ action: on ? 'on' : 'off', ok: true, reason, at })];
  return Object.freeze({
    ...state,
    power: Object.freeze({ ...state.power, ...Object.fromEntries(ids.map((id) => [id, on])) }),
    last: Object.freeze({ ...state.last, ...Object.fromEntries(ids.map(entry)) }),
  });
}

export function testPower(state, id, on, at) {
  if (!state.enrolled[id]) return { state, result: fail('device is not enrolled; only enrolled devices are ever switched') };
  const next = switched(state, [id], on, 'test', at);
  return { state: next, result: ok(devicesOut(next).find((d) => d.id === id)) };
}

export function setEnabled(state, on) {
  return Object.freeze({ ...state, enabled: on });
}

// Like the server: act only when the room changes, only when armed, only on enrolled devices.
export function followRoom(state, roomOn, at) {
  const previous = state.roomOn;
  const base = Object.freeze({ ...state, roomOn });
  if (previous === null || previous === roomOn || !state.enabled) return base;
  const ids = Object.keys(state.enrolled).filter((id) => state.enrolled[id]);
  return ids.length ? switched(base, ids, roomOn, 'auto', at) : base;
}

export function infrared(state, action) {
  if (!IR_ACTIONS.includes(action)) return { state, result: fail('unknown infrared action') };
  const [verb, button] = action.split('_');
  const line = `ir ${verb} ${button}`;
  if (verb === 'send' && !state.learned[button]) {
    return { state, result: fail(`nothing learned for ${button.toUpperCase()} yet: press Learn first`, { line }) };
  }
  const learned = verb === 'send' ? state.learned : Object.freeze({ ...state.learned, [button]: verb === 'learn' });
  return { state: Object.freeze({ ...state, learned }), result: ok({ line }) };
}
