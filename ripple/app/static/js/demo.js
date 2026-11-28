// Demo mode: a built-in simulator that emits contract-shaped messages at 10 Hz
// and answers the same REST calls as the real server.
import {
  initialSim, stepSim, toMessage, startCalibration, resetLedger, setPirTimeout, setRecording, setLabel,
} from './demo-sim.js';
import {
  initialDevices, devicesOut, markScanned, enroll, testPower, setEnabled, followRoom, infrared,
} from './demo-devices.js';
import { isNum } from './format.js';

const TICK_MS = 100;
const MAX_STEP_S = 0.5;
const MIN_TIMEOUT_S = 1;
const MAX_TIMEOUT_S = 3600;
const SCAN_DELAY_MS = 1800;
const LABELS = Object.freeze(['empty', 'still', 'moving', null]);

const ok = (data) => Object.freeze({ success: true, data: data ?? null, error: null });
const fail = (error) => Object.freeze({ success: false, data: null, error });
const isBool = (v) => typeof v === 'boolean';
const later = (ms, fn) => new Promise((resolve) => { setTimeout(() => resolve(fn()), ms); });

function simHandlers(store) {
  return {
    '/api/calibrate': () => { store.sim = startCalibration(store.sim); return ok(); },
    '/api/reset': () => { store.sim = resetLedger(store.sim); return ok(); },
    '/api/pir': (body) => {
      const t = body && body.timeout_s;
      if (!isNum(t) || t < MIN_TIMEOUT_S || t > MAX_TIMEOUT_S) return fail('timeout_s must be 1..3600');
      store.sim = setPirTimeout(store.sim, t);
      return ok({ timeout_s: t });
    },
    '/api/record': (body) => {
      if (!isBool(body && body.on)) return fail('on must be true or false');
      store.sim = setRecording(store.sim, body.on);
      return ok();
    },
    '/api/label': (body) => {
      if (!body || !LABELS.includes(body.label)) return fail('unknown label');
      store.sim = setLabel(store.sim, body.label);
      return ok({ label: body.label });
    },
  };
}

function deviceHandlers(store) {
  const apply = ({ state, result }) => { store.devices = state; return result; };
  return {
    '/api/devices/scan': () => later(SCAN_DELAY_MS, () => {
      store.devices = markScanned(store.devices);
      return ok(devicesOut(store.devices));
    }),
    '/api/devices/enroll': (body) => (body && isBool(body.enrolled)
      ? apply(enroll(store.devices, body.id, body.enrolled)) : fail('enrolled must be true or false')),
    '/api/devices/test': (body) => (body && isBool(body.on)
      ? apply(testPower(store.devices, body.id, body.on, Date.now() / 1000)) : fail('on must be true or false')),
    '/api/devices/enable': (body) => {
      if (!isBool(body && body.on)) return fail('on must be true or false');
      store.devices = setEnabled(store.devices, body.on);
      return ok({ enabled: body.on });
    },
    '/api/ir': (body) => apply(infrared(store.devices, body && body.action)),
  };
}

export function createDemo({ onMessage }) {
  // Mutable cell owned by this controller; every value placed in it is a new frozen object.
  const store = { sim: initialSim(), devices: initialDevices() };
  const handlers = { ...simHandlers(store), ...deviceHandlers(store) };
  let timer = null;
  let last = 0;

  const tick = () => {
    const now = performance.now();
    const dt = Math.min(MAX_STEP_S, (now - last) / 1000);
    last = now;
    store.sim = stepSim(store.sim, dt);
    const msg = toMessage(store.sim);
    store.devices = followRoom(store.devices, Boolean(msg.room.lights || msg.room.aircon), msg.t);
    onMessage({
      ...msg,
      room: { ...msg.room, follows: 'ripple' },
      devices: devicesOut(store.devices),
      devices_enabled: store.devices.enabled,
    });
  };

  const start = () => {
    if (timer) return;
    last = performance.now();
    timer = setInterval(tick, TICK_MS);
  };

  const stop = () => {
    if (timer) clearInterval(timer);
    timer = null;
  };

  const handle = (path, body) => {
    const fn = handlers[path];
    return Promise.resolve(fn ? fn(body) : fail(`unknown endpoint ${path}`));
  };

  return Object.freeze({ start, stop, handle, isRunning: () => timer !== null });
}
